"""自定义 Flask CLI 命令。

运行 `flask --help` 可以看到全部命令。
"""

import click
from flask.cli import with_appcontext
from sqlalchemy import func, select

from app.extensions import db


def _stamp_migrations():
    """把数据库标记到最新迁移版本。

    flask init-db / seed 使用 create_all 快速建表，如果不写 alembic_version，
    之后再执行 flask db upgrade 会重复建表。这里补一次 stamp，让两种工作流兼容。
    """
    try:
        from flask_migrate import stamp

        stamp()
    except Exception as exc:  # pragma: no cover - 仅在迁移目录缺失时触发
        click.secho(
            f"提示：未能标记迁移版本（{exc}）。可手动执行 flask db stamp head。", fg="yellow"
        )


def register_cli(app):
    @app.cli.command("init-db")
    @click.option("--reset", is_flag=True, help="先删除所有表再重建（会丢失数据）")
    @click.option("--no-seed", is_flag=True, help="只建表，不写入示例数据")
    @with_appcontext
    def init_db(reset, no_seed):
        """初始化数据库：建表，并可选写入示例数据。"""
        if reset:
            db.drop_all()
            click.secho("已删除旧表。", fg="yellow")
        db.create_all()
        click.secho("数据表已创建。", fg="green")
        _stamp_migrations()

        if no_seed:
            click.echo("已跳过示例数据。")
            return

        from app.seed import seed_database

        result = seed_database(force=False)
        if result:
            click.secho(
                "示例数据写入完成："
                f"{result['users']} 个用户、{result['posts']} 篇文章、"
                f"{result['comments']} 条评论。",
                fg="green",
            )
            click.echo("管理员账号：admin / Admin123!    普通账号：alice / User123!")
        else:
            click.echo("数据库中已有数据，跳过示例数据。使用 --reset 可清空重建。")

    @app.cli.command("seed")
    @click.option("--force", is_flag=True, help="清空数据库后重新写入示例数据")
    @with_appcontext
    def seed(force):
        """写入示例数据。"""
        from app.seed import seed_database

        result = seed_database(force=force)
        if result is None:
            click.secho("数据库中已有数据，未执行写入。可加 --force 强制重建。", fg="yellow")
            return
        _stamp_migrations()
        click.secho(f"示例数据写入完成：{result}", fg="green")
        click.echo("管理员账号：admin / Admin123!    普通账号：alice / User123!")

    @app.cli.command("create-admin")
    @click.option("--username", prompt="用户名")
    @click.option("--email", prompt="邮箱")
    @click.option(
        "--password",
        prompt="密码",
        hide_input=True,
        confirmation_prompt=True,
    )
    @with_appcontext
    def create_admin(username, email, password):
        """交互式创建一个管理员账号。"""
        from app.models import User

        if db.session.scalar(select(User).where(User.username == username)):
            raise click.ClickException(f"用户名 {username!r} 已存在")
        if db.session.scalar(select(User).where(User.email == email)):
            raise click.ClickException(f"邮箱 {email!r} 已被使用")
        if len(password) < 6:
            raise click.ClickException("密码至少需要 6 位")

        user = User(username=username, email=email, role=User.ROLE_ADMIN)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.secho(f"管理员 {username} 创建成功。", fg="green")

    @app.cli.command("stats")
    @with_appcontext
    def stats():
        """打印项目数据统计，方便快速了解当前数据库状态。"""
        from app.models import Comment, Post, User

        published = db.session.scalar(
            select(func.count()).select_from(Post).where(Post.published.is_(True))
        )
        drafts = db.session.scalar(
            select(func.count()).select_from(Post).where(Post.published.is_(False))
        )
        total_users = db.session.scalar(select(func.count()).select_from(User))
        total_comments = db.session.scalar(select(func.count()).select_from(Comment))

        click.echo("Flask 学习实验室 · 数据统计")
        click.echo("-" * 36)
        click.echo(f"用户：{total_users}    已发布文章：{published}    草稿：{drafts}")
        click.echo(f"评论：{total_comments}")

        top_posts = db.session.scalars(
            select(Post).where(Post.published.is_(True)).order_by(Post.views.desc()).limit(5)
        ).all()
        if top_posts:
            click.echo("\n浏览量最高的文章：")
            for index, post in enumerate(top_posts, start=1):
                click.echo(f"  {index}. {post.title}（{post.views} 次）")
