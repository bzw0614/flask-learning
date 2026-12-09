"""管理后台蓝图：仪表盘、用户、文章、分类、标签管理。"""

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func, or_, select

from app.decorators import admin_required
from app.extensions import db
from app.forms import CategoryForm, TagForm
from app.models import Category, Comment, Post, Tag, User
from app.queries import post_options
from app.utils import is_safe_redirect_target, unique_slug

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# ---------------------------------------------------------------------------
# 仪表盘
# ---------------------------------------------------------------------------
@admin_bp.get("")
@admin_required
def dashboard():
    stats = {
        "published": db.session.scalar(
            select(func.count()).select_from(Post).where(Post.published.is_(True))
        ),
        "drafts": db.session.scalar(
            select(func.count()).select_from(Post).where(Post.published.is_(False))
        ),
        "users": db.session.scalar(select(func.count()).select_from(User)),
        "comments": db.session.scalar(select(func.count()).select_from(Comment)),
        "categories": db.session.scalar(select(func.count()).select_from(Category)),
        "tags": db.session.scalar(select(func.count()).select_from(Tag)),
    }
    recent_posts = db.session.scalars(
        select(Post).order_by(Post.created_at.desc()).options(*post_options()).limit(5)
    ).all()
    recent_users = db.session.scalars(select(User).order_by(User.created_at.desc()).limit(5)).all()
    popular_posts = db.session.scalars(
        select(Post)
        .where(Post.published.is_(True))
        .order_by(Post.views.desc())
        .options(*post_options())
        .limit(5)
    ).all()
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_posts=recent_posts,
        recent_users=recent_users,
        popular_posts=popular_posts,
    )


# ---------------------------------------------------------------------------
# 用户管理
# ---------------------------------------------------------------------------
@admin_bp.get("/users")
@admin_required
def users():
    page = max(request.args.get("page", 1, type=int), 1)
    q = request.args.get("q", "").strip()[:100]
    stmt = select(User).order_by(User.created_at.desc())
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(User.username.ilike(like), User.email.ilike(like)))
    pagination = db.paginate(
        stmt,
        page=page,
        per_page=current_app.config["ADMIN_PAGE_SIZE"],
        error_out=False,
    )
    return render_template("admin/users.html", pagination=pagination, users=pagination.items, q=q)


@admin_bp.post("/users/<int:user_id>/toggle-role")
@admin_required
def toggle_user_role(user_id):
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id:
        flash("不能修改自己的角色，请让另一位管理员操作。", "warning")
    else:
        user.role = User.ROLE_USER if user.is_admin else User.ROLE_ADMIN
        db.session.commit()
        flash(f"{user.username} 现在的角色是：{user.role}。", "success")
    return redirect(url_for("admin.users"))


# ---------------------------------------------------------------------------
# 文章管理
# ---------------------------------------------------------------------------
@admin_bp.get("/posts")
@admin_required
def posts():
    page = max(request.args.get("page", 1, type=int), 1)
    q = request.args.get("q", "").strip()[:100]
    status = request.args.get("status", "")
    stmt = select(Post).order_by(Post.created_at.desc()).options(*post_options())
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Post.title.ilike(like), Post.slug.ilike(like)))
    if status == "published":
        stmt = stmt.where(Post.published.is_(True))
    elif status == "draft":
        stmt = stmt.where(Post.published.is_(False))
    pagination = db.paginate(
        stmt,
        page=page,
        per_page=current_app.config["ADMIN_PAGE_SIZE"],
        error_out=False,
    )
    return render_template(
        "admin/posts.html",
        pagination=pagination,
        posts=pagination.items,
        q=q,
        status=status,
    )


@admin_bp.post("/posts/<int:post_id>/toggle-publish")
@admin_required
def toggle_post_publish(post_id):
    post = db.get_or_404(Post, post_id)
    post.published = not post.published
    db.session.commit()
    flash(f"《{post.title}》已{'发布' if post.published else '转为草稿'}。", "success")
    # 只允许跳回本站，避免被恶意 Referer 利用成开放重定向。
    target = (
        request.referrer if is_safe_redirect_target(request.referrer) else url_for("admin.posts")
    )
    return redirect(target)


@admin_bp.post("/posts/<int:post_id>/delete")
@admin_required
def delete_post(post_id):
    post = db.get_or_404(Post, post_id)
    title = post.title
    db.session.delete(post)
    db.session.commit()
    flash(f"文章《{title}》已删除。", "info")
    return redirect(url_for("admin.posts"))


# ---------------------------------------------------------------------------
# 分类管理
# ---------------------------------------------------------------------------
@admin_bp.route("/categories", methods=["GET", "POST"])
@admin_required
def categories():
    form = CategoryForm()
    if form.validate_on_submit():
        exists = db.session.scalar(
            select(Category).where(func.lower(Category.name) == form.name.data.lower())
        )
        if exists:
            form.name.errors.append("已存在同名分类")
        else:
            category = Category(
                name=form.name.data,
                slug=unique_slug(Category, form.name.data, fallback="category"),
                description=form.description.data or "",
            )
            db.session.add(category)
            db.session.commit()
            flash(f"分类「{category.name}」已创建。", "success")
            return redirect(url_for("admin.categories"))

    all_categories = db.session.scalars(select(Category).order_by(Category.name)).all()
    return render_template("admin/categories.html", form=form, categories=all_categories)


@admin_bp.route("/categories/<int:category_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_category(category_id):
    category = db.get_or_404(Category, category_id)
    form = CategoryForm(obj=category)
    if form.validate_on_submit():
        duplicate = db.session.scalar(
            select(Category).where(
                func.lower(Category.name) == form.name.data.lower(),
                Category.id != category.id,
            )
        )
        if duplicate:
            form.name.errors.append("已存在同名分类")
        else:
            category.name = form.name.data
            category.description = form.description.data or ""
            db.session.commit()
            flash("分类已更新。", "success")
            return redirect(url_for("admin.categories"))
    return render_template(
        "admin/edit_taxonomy.html",
        form=form,
        kind="category",
        item=category,
        page_title="编辑分类",
    )


@admin_bp.post("/categories/<int:category_id>/delete")
@admin_required
def delete_category(category_id):
    category = db.get_or_404(Category, category_id)
    name = category.name
    # 先解除文章与分类的关联，再删除分类，避免悬挂外键。
    for post in list(category.posts):
        post.category = None
    db.session.delete(category)
    db.session.commit()
    flash(f"分类「{name}」已删除，原文章已归入「未分类」。", "info")
    return redirect(url_for("admin.categories"))


# ---------------------------------------------------------------------------
# 标签管理
# ---------------------------------------------------------------------------
@admin_bp.route("/tags", methods=["GET", "POST"])
@admin_required
def tags():
    form = TagForm()
    if form.validate_on_submit():
        exists = db.session.scalar(
            select(Tag).where(func.lower(Tag.name) == form.name.data.lower())
        )
        if exists:
            form.name.errors.append("已存在同名标签")
        else:
            tag = Tag(name=form.name.data, slug=unique_slug(Tag, form.name.data, fallback="tag"))
            db.session.add(tag)
            db.session.commit()
            flash(f"标签「{tag.name}」已创建。", "success")
            return redirect(url_for("admin.tags"))

    all_tags = db.session.scalars(select(Tag).order_by(Tag.name)).all()
    return render_template("admin/tags.html", form=form, tags=all_tags)


@admin_bp.route("/tags/<int:tag_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_tag(tag_id):
    tag = db.get_or_404(Tag, tag_id)
    form = TagForm(obj=tag)
    if form.validate_on_submit():
        duplicate = db.session.scalar(
            select(Tag).where(func.lower(Tag.name) == form.name.data.lower(), Tag.id != tag.id)
        )
        if duplicate:
            form.name.errors.append("已存在同名标签")
        else:
            tag.name = form.name.data
            db.session.commit()
            flash("标签已更新。", "success")
            return redirect(url_for("admin.tags"))
    return render_template(
        "admin/edit_taxonomy.html",
        form=form,
        kind="tag",
        item=tag,
        page_title="编辑标签",
    )


@admin_bp.post("/tags/<int:tag_id>/delete")
@admin_required
def delete_tag(tag_id):
    tag = db.get_or_404(Tag, tag_id)
    name = tag.name
    tag.posts.clear()
    db.session.delete(tag)
    db.session.commit()
    flash(f"标签「{name}」已删除。", "info")
    return redirect(url_for("admin.tags"))
