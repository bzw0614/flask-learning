"""博客蓝图：文章列表、详情、增删改、评论。"""

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_, select

from app.extensions import db
from app.forms import CommentForm, PostForm
from app.models import Category, Comment, Post, Tag, User
from app.queries import category_stats, post_options, tag_stats
from app.utils import sync_post_tags, unique_slug

blog_bp = Blueprint("blog", __name__, url_prefix="/blog")


# ---------------------------------------------------------------------------
# 内部辅助函数
# ---------------------------------------------------------------------------
def _set_category_choices(form):
    categories = db.session.scalars(select(Category).order_by(Category.name)).all()
    form.category_id.choices = [(0, "未分类")] + [(c.id, c.name) for c in categories]


def _get_post_or_404(slug, include_unpublished=False):
    post = db.session.scalar(select(Post).where(Post.slug == slug).options(*post_options()))
    if post is None:
        abort(404)
    if not include_unpublished and not post.published and not post.can_be_edited_by(current_user):
        # 对普通用户隐藏未发布文章，避免通过 URL 猜测内容。
        abort(404)
    return post


def _render_detail(post, form=None, status=200):
    comment_form = form or CommentForm()
    related_posts = []
    if post.category_id:
        related_posts = db.session.scalars(
            select(Post)
            .where(
                Post.published.is_(True),
                Post.id != post.id,
                Post.category_id == post.category_id,
            )
            .order_by(Post.created_at.desc())
            .options(*post_options())
            .limit(3)
        ).all()
    return (
        render_template(
            "blog/detail.html",
            post=post,
            form=comment_form,
            related_posts=related_posts,
            can_edit=post.can_be_edited_by(current_user),
        ),
        status,
    )


# ---------------------------------------------------------------------------
# 列表与详情
# ---------------------------------------------------------------------------
@blog_bp.get("")
def index():
    page = request.args.get("page", 1, type=int)
    if page < 1:
        page = 1

    q = request.args.get("q", "").strip()[:100]
    category_slug = request.args.get("category", "").strip()
    tag_slug = request.args.get("tag", "").strip()
    author_name = request.args.get("author", "").strip()
    sort = request.args.get("sort", "latest")
    if sort not in {"latest", "popular"}:
        sort = "latest"

    stmt = select(Post).where(Post.published.is_(True))
    active_category = None
    active_tag = None
    active_author = None

    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            or_(
                Post.title.ilike(like),
                Post.summary.ilike(like),
                Post.content.ilike(like),
            )
        )
    if category_slug:
        active_category = db.session.scalar(select(Category).where(Category.slug == category_slug))
        if active_category is None:
            abort(404)
        stmt = stmt.where(Post.category_id == active_category.id)
    if tag_slug:
        active_tag = db.session.scalar(select(Tag).where(Tag.slug == tag_slug))
        if active_tag is None:
            abort(404)
        stmt = stmt.join(Post.tags).where(Tag.id == active_tag.id)
    if author_name:
        active_author = db.session.scalar(select(User).where(User.username == author_name))
        if active_author is None:
            abort(404)
        stmt = stmt.where(Post.author_id == active_author.id)

    if sort == "popular":
        stmt = stmt.order_by(Post.views.desc(), Post.created_at.desc())
    else:
        stmt = stmt.order_by(Post.created_at.desc())

    stmt = stmt.options(*post_options())
    pagination = db.paginate(
        stmt,
        page=page,
        per_page=current_app.config["POSTS_PER_PAGE"],
        error_out=False,
    )

    filters = {
        "q": q,
        "category": category_slug,
        "tag": tag_slug,
        "author": author_name,
        "sort": sort,
    }
    has_filter = any([q, category_slug, tag_slug, author_name])

    return render_template(
        "blog/list.html",
        pagination=pagination,
        posts=pagination.items,
        q=q,
        sort=sort,
        active_category=active_category,
        active_tag=active_tag,
        active_author=active_author,
        has_filter=has_filter,
        filters=filters,
        categories=category_stats(),
        tags=tag_stats(20),
    )


@blog_bp.get("/<slug>")
def detail(slug):
    post = _get_post_or_404(slug)
    if post.published:
        # 教学项目用简单自增；高并发场景应改用 UPDATE ... SET views = views + 1。
        post.views += 1
        db.session.commit()
    return _render_detail(post)


# ---------------------------------------------------------------------------
# 文章增删改（需要登录）
# ---------------------------------------------------------------------------
@blog_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = PostForm()
    _set_category_choices(form)

    if form.validate_on_submit():
        post = Post(
            title=form.title.data,
            slug=unique_slug(Post, form.title.data),
            summary=form.summary.data or "",
            content=form.content.data,
            published=form.published.data,
            author=current_user,
        )
        # 先 add 再设置关系，避免自动 flush 时出现 "object not in session" 警告。
        db.session.add(post)
        if form.category_id.data:
            post.category = db.session.get(Category, form.category_id.data)
        sync_post_tags(post, form.tags.data, current_app.config["MAX_TAGS_PER_POST"])
        db.session.commit()

        flash("文章已保存。", "success")
        if not post.published:
            flash("当前文章处于草稿状态，仅你和管理员可见。", "info")
        return redirect(url_for("blog.detail", slug=post.slug))

    return render_template(
        "blog/form.html",
        form=form,
        post=None,
        page_title="写一篇新文章",
        submit_label="发布文章",
    )


@blog_bp.route("/<slug>/edit", methods=["GET", "POST"])
@login_required
def edit(slug):
    post = _get_post_or_404(slug, include_unpublished=True)
    if not post.can_be_edited_by(current_user):
        abort(403)

    form = PostForm(obj=post)
    _set_category_choices(form)
    if request.method == "GET":
        form.category_id.data = post.category_id or 0
        form.tags.data = ", ".join(tag.name for tag in post.tags)

    if form.validate_on_submit():
        post.title = form.title.data
        post.summary = form.summary.data or ""
        post.content = form.content.data
        post.published = form.published.data
        post.category = (
            db.session.get(Category, form.category_id.data) if form.category_id.data else None
        )
        sync_post_tags(post, form.tags.data, current_app.config["MAX_TAGS_PER_POST"])
        db.session.commit()

        flash("文章已更新。", "success")
        return redirect(url_for("blog.detail", slug=post.slug))

    return render_template(
        "blog/form.html",
        form=form,
        post=post,
        page_title="编辑文章",
        submit_label="保存修改",
    )


@blog_bp.post("/<slug>/delete")
@login_required
def delete(slug):
    post = _get_post_or_404(slug, include_unpublished=True)
    if not post.can_be_edited_by(current_user):
        abort(403)
    title = post.title
    db.session.delete(post)
    db.session.commit()
    flash(f"文章《{title}》已删除。", "info")
    return redirect(url_for("blog.index"))


# ---------------------------------------------------------------------------
# 评论
# ---------------------------------------------------------------------------
@blog_bp.post("/<slug>/comments")
@login_required
def add_comment(slug):
    post = _get_post_or_404(slug)
    form = CommentForm()
    if form.validate_on_submit():
        comment = Comment(
            body=form.body.data.strip(),
            author=current_user,
            post=post,
        )
        db.session.add(comment)
        db.session.commit()
        flash("评论已发布。", "success")
        return redirect(url_for("blog.detail", slug=post.slug, _anchor="comments"))
    # 校验失败时重新渲染详情页，让表单错误显示出来。
    return _render_detail(post, form)
