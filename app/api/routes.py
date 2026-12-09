"""REST API v1。

设计约定：
- 资源路径使用名词复数：/api/v1/posts
- 使用 HTTP 方法表达动作：GET/POST/PUT/PATCH/DELETE
- 错误统一为 {"error": {"code", "message", "details"}}
- 写操作通过 Authorization: Bearer <token> 认证（不用 Session Cookie，因此豁免 CSRF）
"""

from functools import wraps

from flask import Blueprint, current_app, g, jsonify, request, url_for
from sqlalchemy import or_, select

from app.extensions import db
from app.models import Category, Post, Tag, User
from app.queries import post_options
from app.utils import sync_post_tags, unique_slug, utcnow

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")


# ---------------------------------------------------------------------------
# 通用辅助
# ---------------------------------------------------------------------------
def json_error(message: str, status: int, code: str, details=None):
    payload = {"error": {"code": code, "message": message, "status": status}}
    if details:
        payload["error"]["details"] = details
    return jsonify(payload), status


def _json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def _bearer_token() -> str | None:
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def _unauthorized(message: str = "缺少或无效的 API 令牌"):
    response = jsonify(error={"code": "unauthorized", "message": message})
    response.status_code = 401
    response.headers["WWW-Authenticate"] = 'Bearer realm="api"'
    return response


def api_token_required(view):
    """要求请求头携带有效的 Bearer Token，并把用户放到 g.api_user。"""

    @wraps(view)
    def wrapped(*args, **kwargs):
        token = _bearer_token()
        user = db.session.scalar(select(User).where(User.api_token == token)) if token else None
        if user is None:
            return _unauthorized()
        g.api_user = user
        return view(*args, **kwargs)

    return wrapped


def _positive_int_arg(name: str, default: int, maximum: int | None = None) -> int:
    raw = request.args.get(name, str(default))
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"参数 {name} 必须是整数") from exc
    if value < 1:
        raise ValueError(f"参数 {name} 必须大于 0")
    return min(value, maximum) if maximum else value


def _pagination_links(endpoint: str, pagination) -> dict:
    def link(page):
        args = request.args.to_dict(flat=True)
        args["page"] = page
        return url_for(endpoint, **args)

    return {
        "self": link(pagination.page),
        "next": link(pagination.next_num) if pagination.has_next else None,
        "prev": link(pagination.prev_num) if pagination.has_prev else None,
    }


def _pagination_meta(pagination) -> dict:
    return {
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages,
        "total": pagination.total,
        "has_next": pagination.has_next,
        "has_prev": pagination.has_prev,
    }


def _resolve_category(value):
    """支持分类 id 或 slug；返回 (category, ok)。"""
    if value in (None, "", 0, "0"):
        return None, True
    if isinstance(value, int) or (isinstance(value, str) and value.isdigit()):
        category = db.session.get(Category, int(value))
    elif isinstance(value, str):
        category = db.session.scalar(select(Category).where(Category.slug == value))
    else:
        return None, False
    return category, category is not None


def _parse_tags_field(value):
    """API 标签既接受字符串，也接受字符串数组。"""
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return ", ".join(value)
    raise ValueError("tags 必须是字符串或字符串数组")


# ---------------------------------------------------------------------------
# 认证
# ---------------------------------------------------------------------------
@api_bp.post("/auth/login")
def login():
    data = _json_body()
    if data is None:
        return json_error("请求体必须是 JSON 对象", 400, "invalid_body")
    identifier = str(data.get("identifier") or data.get("username") or "").strip()
    password = data.get("password") or ""
    if not identifier or not isinstance(password, str):
        return json_error("请提供 identifier（用户名/邮箱）和 password", 400, "validation_error")

    user = db.session.scalar(
        select(User).where(or_(User.username == identifier, User.email == identifier))
    )
    if user is None or not user.check_password(password):
        return json_error("用户名/邮箱或密码错误", 401, "invalid_credentials")

    user.last_login_at = utcnow()
    db.session.commit()
    token = user.ensure_api_token()
    return jsonify(
        token=token,
        token_type="Bearer",
        user=user.to_dict(include_email=True),
    )


@api_bp.get("/me")
@api_token_required
def me():
    return jsonify(data=g.api_user.to_dict(include_email=True))


# ---------------------------------------------------------------------------
# 文章资源
# ---------------------------------------------------------------------------
@api_bp.get("/posts")
def posts():
    try:
        page = _positive_int_arg("page", 1)
        per_page = _positive_int_arg(
            "per_page", current_app.config["API_POSTS_PER_PAGE"], maximum=50
        )
    except ValueError as exc:
        return json_error(str(exc), 400, "invalid_parameter")

    q = request.args.get("q", "").strip()[:100]
    category_slug = request.args.get("category", "").strip()
    tag_slug = request.args.get("tag", "").strip()
    sort = request.args.get("sort", "latest")
    if sort not in {"latest", "popular"}:
        sort = "latest"

    stmt = select(Post).where(Post.published.is_(True))
    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            or_(Post.title.ilike(like), Post.summary.ilike(like), Post.content.ilike(like))
        )
    if category_slug:
        category = db.session.scalar(select(Category).where(Category.slug == category_slug))
        if category is None:
            return json_error("分类不存在", 404, "not_found")
        stmt = stmt.where(Post.category_id == category.id)
    if tag_slug:
        tag = db.session.scalar(select(Tag).where(Tag.slug == tag_slug))
        if tag is None:
            return json_error("标签不存在", 404, "not_found")
        stmt = stmt.join(Post.tags).where(Tag.id == tag.id)

    if sort == "popular":
        stmt = stmt.order_by(Post.views.desc(), Post.created_at.desc())
    else:
        stmt = stmt.order_by(Post.created_at.desc())

    stmt = stmt.options(*post_options())
    pagination = db.paginate(stmt, page=page, per_page=per_page, error_out=False)
    return jsonify(
        data=[post.to_dict() for post in pagination.items],
        meta=_pagination_meta(pagination),
        links=_pagination_links("api.posts", pagination),
    )


@api_bp.get("/posts/<int:post_id>")
def post_detail(post_id):
    post = db.session.scalar(
        select(Post).where(Post.id == post_id, Post.published.is_(True)).options(*post_options())
    )
    if post is None:
        return json_error("文章不存在", 404, "not_found")
    return jsonify(data=post.to_dict(include_content=True))


@api_bp.post("/posts")
@api_token_required
def create_post():
    data = _json_body()
    if data is None:
        return json_error("请求体必须是 JSON 对象", 400, "invalid_body")

    errors = {}
    title = data.get("title")
    content = data.get("content")
    summary = data.get("summary", "")
    published = data.get("published", True)

    if not isinstance(title, str) or not (3 <= len(title.strip()) <= 120):
        errors["title"] = "标题必须是 3–120 个字符的字符串"
    if not isinstance(content, str) or len(content.strip()) < 10:
        errors["content"] = "正文至少需要 10 个字符"
    if not isinstance(summary, str) or len(summary) > 300:
        errors["summary"] = "摘要必须是字符串且不超过 300 个字符"
    if not isinstance(published, bool):
        errors["published"] = "published 必须是布尔值"

    category = None
    if "category" in data:
        category, ok = _resolve_category(data.get("category"))
        if not ok:
            errors["category"] = "分类 id 或 slug 不存在"

    tags_raw = None
    if "tags" in data:
        try:
            tags_raw = _parse_tags_field(data.get("tags"))
        except ValueError as exc:
            errors["tags"] = str(exc)

    if errors:
        return json_error("请求数据校验失败", 422, "validation_error", errors)

    post = Post(
        title=title.strip(),
        slug=unique_slug(Post, title.strip()),
        summary=summary.strip(),
        content=content,
        published=published,
        author=g.api_user,
    )
    db.session.add(post)
    if category is not None:
        post.category = category
    if tags_raw is not None:
        sync_post_tags(post, tags_raw, current_app.config["MAX_TAGS_PER_POST"])
    db.session.commit()

    response = jsonify(data=post.to_dict(include_content=True))
    response.status_code = 201
    response.headers["Location"] = url_for("api.post_detail", post_id=post.id)
    return response


@api_bp.route("/posts/<int:post_id>", methods=["PUT", "PATCH"])
@api_token_required
def update_post(post_id):
    post = db.session.get(Post, post_id)
    if post is None:
        return json_error("文章不存在", 404, "not_found")
    if not post.can_be_edited_by(g.api_user):
        return json_error("只能修改自己的文章", 403, "forbidden")

    data = _json_body()
    if data is None:
        return json_error("请求体必须是 JSON 对象", 400, "invalid_body")
    if not data:
        return json_error("请求体不能为空", 400, "invalid_body")

    errors = {}
    if "title" in data:
        title = data["title"]
        if not isinstance(title, str) or not (3 <= len(title.strip()) <= 120):
            errors["title"] = "标题必须是 3–120 个字符的字符串"
        else:
            post.title = title.strip()
    if "content" in data:
        content = data["content"]
        if not isinstance(content, str) or len(content.strip()) < 10:
            errors["content"] = "正文至少需要 10 个字符"
        else:
            post.content = content
    if "summary" in data:
        summary = data["summary"]
        if not isinstance(summary, str) or len(summary) > 300:
            errors["summary"] = "摘要必须是字符串且不超过 300 个字符"
        else:
            post.summary = summary.strip()
    if "published" in data:
        if not isinstance(data["published"], bool):
            errors["published"] = "published 必须是布尔值"
        else:
            post.published = data["published"]
    if "category" in data:
        category, ok = _resolve_category(data.get("category"))
        if not ok:
            errors["category"] = "分类 id 或 slug 不存在"
        else:
            post.category = category
    tags_raw = None
    if "tags" in data:
        try:
            tags_raw = _parse_tags_field(data.get("tags"))
        except ValueError as exc:
            errors["tags"] = str(exc)

    if errors:
        return json_error("请求数据校验失败", 422, "validation_error", errors)

    if tags_raw is not None:
        sync_post_tags(post, tags_raw, current_app.config["MAX_TAGS_PER_POST"])
    post.updated_at = utcnow()
    db.session.commit()
    return jsonify(data=post.to_dict(include_content=True))


@api_bp.delete("/posts/<int:post_id>")
@api_token_required
def delete_post(post_id):
    post = db.session.get(Post, post_id)
    if post is None:
        return json_error("文章不存在", 404, "not_found")
    if not post.can_be_edited_by(g.api_user):
        return json_error("只能删除自己的文章", 403, "forbidden")
    db.session.delete(post)
    db.session.commit()
    return "", 204


# ---------------------------------------------------------------------------
# 分类与标签
# ---------------------------------------------------------------------------
@api_bp.get("/categories")
def categories():
    items = db.session.scalars(select(Category).order_by(Category.name)).all()
    return jsonify(data=[category.to_dict() for category in items])


@api_bp.get("/tags")
def tags():
    items = db.session.scalars(select(Tag).order_by(Tag.name)).all()
    return jsonify(data=[tag.to_dict() for tag in items])
