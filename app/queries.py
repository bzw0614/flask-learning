"""可复用的查询构造器。

把常用的 selectinload 预加载与聚合统计集中在这里：
- 避免列表页出现 N+1 查询；
- 让路由代码更专注于业务逻辑。
"""

from sqlalchemy import and_, func, select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import Category, Comment, Post, Tag, post_tags


def post_options():
    """一次性预加载文章列表需要的关联对象。"""
    return (
        selectinload(Post.author),
        selectinload(Post.category),
        selectinload(Post.tags),
        selectinload(Post.comments).selectinload(Comment.author),
    )


def category_stats(limit: int | None = None):
    """返回 [(分类, 已发布文章数), ...]，按文章数从多到少排序。"""
    stmt = (
        select(Category, func.count(Post.id).label("post_count"))
        .outerjoin(
            Post,
            and_(Post.category_id == Category.id, Post.published.is_(True)),
        )
        .group_by(Category.id)
        .order_by(func.count(Post.id).desc(), Category.name.asc())
    )
    if limit:
        stmt = stmt.limit(limit)
    return [{"category": row[0], "count": row[1]} for row in db.session.execute(stmt).all()]


def tag_stats(limit: int | None = None):
    """返回 [(标签, 已发布文章数), ...]。"""
    stmt = (
        select(Tag, func.count(Post.id).label("post_count"))
        .outerjoin(post_tags, post_tags.c.tag_id == Tag.id)
        .outerjoin(
            Post,
            and_(Post.id == post_tags.c.post_id, Post.published.is_(True)),
        )
        .group_by(Tag.id)
        .order_by(func.count(Post.id).desc(), Tag.name.asc())
    )
    if limit:
        stmt = stmt.limit(limit)
    return [{"tag": row[0], "count": row[1]} for row in db.session.execute(stmt).all()]
