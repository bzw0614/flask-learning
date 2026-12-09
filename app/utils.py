"""与具体业务无关的工具函数。

把「时间处理、slug 生成、Markdown 渲染、URL 安全检查」等逻辑集中在这里，
既能减少重复代码，也方便单独测试。
"""

import re
import secrets
import unicodedata
from datetime import UTC, datetime, timedelta, timezone
from urllib.parse import urljoin, urlsplit

import markdown as markdown_lib
import nh3
from markupsafe import Markup

# 项目主要面向中文用户，统一按北京时间展示；数据库内统一存 UTC 朴素时间。
CN_TZ = timezone(timedelta(hours=8))


def utcnow() -> datetime:
    """返回不带时区信息的 UTC 时间。

    SQLite 不会保存时区，统一使用「朴素 UTC」可以避免比较时出现
    offset-aware 与 offset-naive 混用的错误。
    """
    return datetime.now(UTC).replace(tzinfo=None)


def to_local(dt: datetime | None) -> datetime | None:
    """把数据库里的 UTC 时间转换成北京时间。"""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(CN_TZ)


def format_datetime(dt: datetime | None, fmt: str = "%Y年%m月%d日 %H:%M") -> str:
    local = to_local(dt)
    return local.strftime(fmt) if local else "—"


def time_ago(dt: datetime | None) -> str:
    """把时间显示成「3 分钟前」这类相对时间，超过 30 天显示日期。"""
    if not dt:
        return "—"
    delta = utcnow() - dt
    seconds = max(int(delta.total_seconds()), 0)
    if seconds < 60:
        return "刚刚"
    if seconds < 3600:
        return f"{seconds // 60} 分钟前"
    if seconds < 86400:
        return f"{seconds // 3600} 小时前"
    if seconds < 86400 * 30:
        return f"{seconds // 86400} 天前"
    return format_datetime(dt, "%Y-%m-%d")


def slugify(value: str) -> str:
    """把标题转成 URL 友好的 slug；纯中文标题会返回空字符串。"""
    normalized = unicodedata.normalize("NFKD", value or "")
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    ascii_text = re.sub(r"[^\w\s-]", "", ascii_text).strip().lower()
    return re.sub(r"[-\s]+", "-", ascii_text)


def unique_slug(model, value: str, fallback: str = "post") -> str:
    """为模型生成不重复的 slug，例如 post、post-2、post-3。"""
    from app.extensions import db

    base = slugify(value) or fallback
    slug = base
    suffix = 2
    while db.session.scalar(db.select(model).where(model.slug == slug)) is not None:
        slug = f"{base}-{suffix}"
        suffix += 1
    return slug


def parse_tag_names(raw: str, max_tags: int = 8) -> list[str]:
    """解析逗号分隔的标签输入，去重并保留原顺序。"""
    names: list[str] = []
    seen: set[str] = set()
    for item in re.split(r"[,，;；\s]+", raw or ""):
        name = item.strip()
        key = name.lower()
        if not name or key in seen:
            continue
        seen.add(key)
        names.append(name[:20])
        if len(names) >= max_tags:
            break
    return names


def sync_post_tags(post, raw: str, max_tags: int = 8) -> None:
    """解析标签输入，找到或创建 Tag，并同步到 post.tags。"""
    from app.extensions import db
    from app.models import Tag

    tags = []
    for name in parse_tag_names(raw, max_tags=max_tags):
        tag = db.session.scalar(db.select(Tag).where(db.func.lower(Tag.name) == name.lower()))
        if tag is None:
            tag = Tag(name=name, slug=unique_slug(Tag, name, fallback="tag"))
            db.session.add(tag)
            # flush 后，后续同名/同 slug 检查才能看到这个新标签。
            db.session.flush()
        tags.append(tag)
    post.tags = tags


def markdown_to_html(text: str) -> Markup:
    """Markdown → HTML，并用 nh3 清洗，防止文章内容注入 XSS。

    注意：不要把未经清洗的 HTML 直接交给 |safe 过滤器。
    """
    if not text:
        return Markup("")
    html = markdown_lib.markdown(
        text,
        extensions=["fenced_code", "tables", "sane_lists", "nl2br"],
        output_format="html",
    )
    cleaned = nh3.clean(html, link_rel="noopener noreferrer")
    return Markup(cleaned)


def generate_api_token() -> str:
    """生成 API 访问令牌。"""
    return secrets.token_urlsafe(32)


def is_safe_redirect_target(target: str | None) -> bool:
    """只允许跳回本站，防止开放重定向（open redirect）漏洞。"""
    if not target:
        return False
    from flask import request

    host = urlsplit(request.host_url)
    candidate = urlsplit(urljoin(request.host_url, target))
    return candidate.scheme in {"http", "https"} and candidate.netloc == host.netloc
