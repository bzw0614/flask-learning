"""05 · Flask-SQLAlchemy：内存 SQLite 的模型、建表与增删改查。

学习目标
--------
1. 用 Flask-SQLAlchemy 定义模型：db.Model、db.Column、外键与一对多关系。
2. 使用内存 SQLite：`sqlite://` 不落盘，配合 StaticPool 让所有连接共享同一个内存库。
3. 建表 `db.create_all()`；增删改查用 db.session 与 `select()`（SQLAlchemy 2.x 风格）。
4. 关系查询：`post.author`、`author.posts`，以及 join + group_by 聚合统计；
   启动前先在命令行打印 CRUD 结果，再提供简单页面查看数据库内容。

运行命令
--------
    python lessons/05_database.py

访问地址
--------
    http://127.0.0.1:5005/ 与 /api/posts   页面与 JSON 接口

关键知识点
----------
- db.session 是当前应用的数据库会话；写入后必须 commit，查询后无需手动关闭。
- 内存数据库随进程结束而消失；debug 自动重载后数据会重新初始化，属于正常现象。

与主项目的对应文件
------------------
- app/extensions.py、app/models.py、app/queries.py、app/seed.py
"""

from datetime import datetime

from flask import Flask, jsonify, render_template_string
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func, select
from sqlalchemy.pool import StaticPool

app = Flask(__name__)

# 1) 内存 SQLite：URI 写 "sqlite://"（没有文件路径）表示数据库只存在于内存中。
#    StaticPool 让所有连接复用同一个连接；check_same_thread=False 允许开发服务器多线程访问。
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite://"
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "poolclass": StaticPool, "connect_args": {"check_same_thread": False}
}
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.json.ensure_ascii = False

# 2) 本示例用 db = SQLAlchemy(app) 直接绑定应用；主项目用 init_app(app) 延迟绑定。
db = SQLAlchemy(app)


# ---------------------------------------------------------------------------
# 模型定义
# ---------------------------------------------------------------------------
class Author(db.Model):
    """作者：一个作者有多篇文章。"""

    __tablename__ = "authors"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30), nullable=False, unique=True)
    # back_populates 建立双向关系：author.posts ↔ post.author
    posts = db.relationship("Post", back_populates="author", cascade="all, delete-orphan")


class Post(db.Model):
    """文章：通过外键 author_id 关联到 Author。"""

    __tablename__ = "posts"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    body = db.Column(db.Text, nullable=False)
    published = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    author_id = db.Column(db.Integer, db.ForeignKey("authors.id"), nullable=False, index=True)
    author = db.relationship("Author", back_populates="posts")


# ---------------------------------------------------------------------------
# 建表 + 初始化数据
# ---------------------------------------------------------------------------
def prepare_database():
    """重建内存库并写入演示数据；每次启动都会执行。"""
    with app.app_context():
        db.drop_all()
        db.create_all()  # 根据模型定义创建表

        lu_xun = Author(name="鲁迅")
        lao_she = Author(name="老舍")
        # 通过关系挂载子对象，commit 时会一起插入。
        lu_xun.posts = [
            Post(title="狂人日记", body="第一篇白话小说。", created_at=datetime(1918, 5, 1)),
            Post(title="朝花夕拾", body="回忆性散文集。", created_at=datetime(1928, 9, 1)),
        ]
        lao_she.posts = [
            Post(title="骆驼祥子", body="人力车夫祥子的故事。", created_at=datetime(1939, 3, 1), published=False),
        ]
        db.session.add_all([lu_xun, lao_she])
        db.session.commit()


def run_queries_demo():
    """在应用上下文中演示增删改查，并把结果打印到命令行。"""
    with app.app_context():
        print("\n[1] 查询全部文章（按时间倒序）")
        for post in db.session.scalars(select(Post).order_by(Post.created_at.desc())).all():
            print(f"    {post.title} | 作者：{post.author.name} | 已发布：{post.published}")

        print("\n[2] 关系查询：作者 → 文章（author.posts）")
        for author in db.session.scalars(select(Author).order_by(Author.id)).all():
            titles = "、".join(post.title for post in author.posts)
            print(f"    {author.name} 写了 {len(author.posts)} 篇：{titles}")

        print("\n[3] 新增：给鲁迅加一篇文章")
        lu_xun = db.session.scalar(select(Author).where(Author.name == "鲁迅"))
        new_post = Post(title="阿Q正传", body="中篇小说。", created_at=datetime(1921, 12, 4), author=lu_xun)
        db.session.add(new_post)
        db.session.commit()
        print(f"    新增成功，id={new_post.id}，作者={new_post.author.name}")

        print("\n[4] 更新：把《骆驼祥子》标记为已发布")
        draft = db.session.scalar(select(Post).where(Post.title == "骆驼祥子"))
        draft.published = True
        db.session.commit()
        print(f"    更新后 published={draft.published}")

        print("\n[5] 聚合查询：每位作者的文章数（join + group_by）")
        rows = db.session.execute(
            select(Author.name, func.count(Post.id)).join(Post).group_by(Author.id).order_by(Author.id)
        ).all()
        for name, total in rows:
            print(f"    {name}：{total} 篇")

        print("\n[6] 删除：删掉《朝花夕拾》")
        db.session.delete(db.session.scalar(select(Post).where(Post.title == "朝花夕拾")))
        db.session.commit()
        print(f"    删除完成，剩余文章数：{db.session.scalar(select(func.count()).select_from(Post))}")


# ---------------------------------------------------------------------------
# 简单页面：把数据库里的数据渲染出来
# ---------------------------------------------------------------------------
PAGE = """
<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>05 · Flask-SQLAlchemy</title></head>
<body style="font-family: system-ui; max-width: 780px; margin: 2rem auto; line-height: 1.8;">
  <h1>Flask-SQLAlchemy 内存数据库</h1>
  <p>共 {{ stats }} 篇文章；作者信息通过 <code>post.author</code> 关系查询获得。</p>
  <h2>文章列表</h2>
  <ul>
  {% for post in posts %}
    <li><strong>{{ post.title }}</strong>（{{ post.created_at.strftime("%Y-%m-%d") }}）— {{ post.author.name }}
        {% if not post.published %}<span style="color:#b45309;">[草稿]</span>{% endif %}</li>
  {% endfor %}
  </ul>
  <h2>作者及其文章（author.posts）</h2>
  <ul>
  {% for author in authors %}
    <li>{{ author.name }}：{{ author.posts|length }} 篇
        <small>{% for post in author.posts %}{{ post.title }}{% if not loop.last %}、{% endif %}{% endfor %}</small></li>
  {% endfor %}
  </ul>
  <p><a href="{{ url_for('api_posts') }}">查看 JSON API</a></p>
</body></html>
"""


@app.get("/")
def home():
    authors = db.session.scalars(select(Author).order_by(Author.id)).all()
    posts = db.session.scalars(select(Post).order_by(Post.created_at.desc())).all()
    stats = db.session.scalar(select(func.count()).select_from(Post))
    return render_template_string(PAGE, authors=authors, posts=posts, stats=stats)


@app.get("/api/posts")
def api_posts():
    posts = db.session.scalars(select(Post).order_by(Post.created_at.desc())).all()
    return jsonify(
        data=[
            {
                "id": post.id,
                "title": post.title,
                "published": post.published,
                "author": post.author.name,
                "created_at": post.created_at.strftime("%Y-%m-%d"),
            }
            for post in posts
        ]
    )


if __name__ == "__main__":
    print("=" * 56)
    print("Flask 学习示例 05：Flask-SQLAlchemy 内存数据库")
    print("访问地址：http://127.0.0.1:5005/   JSON：http://127.0.0.1:5005/api/posts")
    print("=" * 56)
    prepare_database()
    run_queries_demo()
    # debug 自动重载会重新执行本文件：命令行会再次打印演示结果，内存数据也会重建。
    app.run(debug=True, port=5005)
