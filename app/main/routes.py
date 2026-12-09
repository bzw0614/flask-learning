"""主蓝图：首页、关于、健康检查。"""

from flask import Blueprint, current_app, jsonify, redirect, render_template, request, url_for
from sqlalchemy import func, select, text

from app.extensions import db
from app.models import Comment, Post, User
from app.queries import category_stats, post_options, tag_stats

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def home():
    page = request.args.get("page", 1, type=int)
    if page < 1:
        page = 1

    base_stmt = (
        select(Post)
        .where(Post.published.is_(True))
        .order_by(Post.created_at.desc())
        .options(*post_options())
    )
    pagination = db.paginate(
        base_stmt,
        page=page,
        per_page=current_app.config["POSTS_PER_PAGE"],
        error_out=False,
    )
    if pagination.pages and page > pagination.pages:
        return redirect(url_for("main.home", page=pagination.pages))

    posts = pagination.items
    featured = posts[0] if posts and page == 1 else None
    recent_posts = posts[1:] if featured else posts

    stats = {
        "posts": db.session.scalar(
            select(func.count()).select_from(Post).where(Post.published.is_(True))
        )
        or 0,
        "users": db.session.scalar(select(func.count()).select_from(User)) or 0,
        "comments": db.session.scalar(select(func.count()).select_from(Comment)) or 0,
    }
    popular_posts = db.session.scalars(
        select(Post)
        .where(Post.published.is_(True))
        .order_by(Post.views.desc(), Post.created_at.desc())
        .options(*post_options())
        .limit(3)
    ).all()

    return render_template(
        "main/home.html",
        featured=featured,
        recent_posts=recent_posts,
        pagination=pagination,
        popular_posts=popular_posts,
        stats=stats,
        categories=category_stats(6),
        tags=tag_stats(12),
    )


@main_bp.get("/about")
def about():
    stats = {
        "posts": db.session.scalar(
            select(func.count()).select_from(Post).where(Post.published.is_(True))
        )
        or 0,
        "users": db.session.scalar(select(func.count()).select_from(User)) or 0,
        "comments": db.session.scalar(select(func.count()).select_from(Comment)) or 0,
    }
    return render_template("main/about.html", stats=stats)


@main_bp.get("/healthz")
def healthz():
    """健康检查端点：部署时供负载均衡器 / 监控系统探测。"""
    try:
        db.session.execute(text("SELECT 1"))
        database_status = "ok"
        status_code = 200
    except Exception:  # pragma: no cover - 仅在数据库故障时触发
        current_app.logger.exception("健康检查失败：数据库不可用")
        db.session.rollback()
        database_status = "error"
        status_code = 503

    return (
        jsonify(
            status="ok" if database_status == "ok" else "degraded",
            database=database_status,
            environment=current_app.config["ENV_NAME"],
        ),
        status_code,
    )
