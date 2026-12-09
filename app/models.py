"""数据模型：用户、分类、标签、文章、评论。

这里使用 Flask-SQLAlchemy 的经典声明式写法（db.Column），
对初学者而言比 SQLAlchemy 2.0 的 Mapped[] 注解更直观。
"""

import re

from flask import url_for
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.utils import generate_api_token, markdown_to_html, utcnow

# 文章与标签的多对多中间表。
post_tags = db.Table(
    "post_tags",
    db.Column(
        "post_id", db.Integer, db.ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True
    ),
    db.Column("tag_id", db.Integer, db.ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


def _iso(dt):
    """把朴素 UTC 时间序列化为带 Z 的 ISO 8601 字符串。"""
    return dt.isoformat(timespec="seconds") + "Z" if dt else None


class User(UserMixin, db.Model):
    __tablename__ = "users"

    ROLE_USER = "user"
    ROLE_ADMIN = "admin"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    bio = db.Column(db.Text, nullable=False, default="")
    role = db.Column(db.String(16), nullable=False, default=ROLE_USER)
    api_token = db.Column(db.String(64), unique=True, nullable=False, default=generate_api_token)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    last_login_at = db.Column(db.DateTime)

    posts = db.relationship(
        "Post", back_populates="author", cascade="all, delete-orphan", lazy="select"
    )
    comments = db.relationship(
        "Comment", back_populates="author", cascade="all, delete-orphan", lazy="select"
    )

    # ---------- 密码 ----------
    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    # ---------- 展示属性 ----------
    @property
    def is_admin(self) -> bool:
        return self.role == self.ROLE_ADMIN

    @property
    def avatar_initial(self) -> str:
        return (self.username or "?")[0].upper()

    @property
    def avatar_color(self) -> str:
        palette = ["#6366f1", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899"]
        return palette[sum(map(ord, self.username or "")) % len(palette)]

    def ensure_api_token(self) -> str:
        if not self.api_token:
            self.api_token = generate_api_token()
            db.session.commit()
        return self.api_token

    # ---------- 序列化 ----------
    def to_dict(self, include_email: bool = False, include_token: bool = False) -> dict:
        data = {
            "id": self.id,
            "username": self.username,
            "bio": self.bio,
            "role": self.role,
            "avatar_initial": self.avatar_initial,
            "created_at": _iso(self.created_at),
        }
        if include_email:
            data["email"] = self.email
        if include_token:
            data["api_token"] = self.api_token
        return data

    def __repr__(self) -> str:  # pragma: no cover - 调试辅助
        return f"<User {self.username}>"


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(40), unique=True, nullable=False)
    slug = db.Column(db.String(60), unique=True, nullable=False, index=True)
    description = db.Column(db.String(200), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    posts = db.relationship("Post", back_populates="category", lazy="select")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "post_count": len([p for p in self.posts if p.published]),
        }

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Category {self.name}>"


class Tag(db.Model):
    __tablename__ = "tags"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30), unique=True, nullable=False)
    slug = db.Column(db.String(60), unique=True, nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    posts = db.relationship("Post", secondary=post_tags, back_populates="tags", lazy="select")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "post_count": len([p for p in self.posts if p.published]),
        }

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Tag {self.name}>"


class Post(db.Model):
    __tablename__ = "posts"
    __table_args__ = (db.Index("ix_posts_published_created_at", "published", "created_at"),)

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    slug = db.Column(db.String(160), unique=True, nullable=False, index=True)
    summary = db.Column(db.String(300), nullable=False, default="")
    content = db.Column(db.Text, nullable=False)
    published = db.Column(db.Boolean, nullable=False, default=True)
    views = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=True, index=True)

    author = db.relationship("User", back_populates="posts")
    category = db.relationship("Category", back_populates="posts")
    tags = db.relationship("Tag", secondary=post_tags, back_populates="posts", lazy="select")
    comments = db.relationship(
        "Comment",
        back_populates="post",
        cascade="all, delete-orphan",
        order_by="Comment.created_at",
        lazy="select",
    )

    # ---------- 展示属性 ----------
    @property
    def display_summary(self) -> str:
        """优先使用手写摘要，否则从 Markdown 正文中提取纯文本。"""
        if self.summary:
            return self.summary
        text = re.sub(r"```.*?```", " ", self.content or "", flags=re.S)
        text = re.sub(r"[#>*_`~\[\]()!|\-]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text[:120] + ("…" if len(text) > 120 else "")

    @property
    def content_html(self):
        """Markdown 正文经清洗后渲染成安全 HTML。"""
        return markdown_to_html(self.content)

    @property
    def reading_minutes(self) -> int:
        # 中文阅读速度约每分钟 400 字，英文按字符粗略折算。
        return max(1, round(len(self.content or "") / 400))

    def can_be_edited_by(self, user) -> bool:
        return bool(
            user
            and getattr(user, "is_authenticated", False)
            and (user.is_admin or user.id == self.author_id)
        )

    # ---------- 序列化 ----------
    def to_dict(self, include_content: bool = False) -> dict:
        data = {
            "id": self.id,
            "title": self.title,
            "slug": self.slug,
            "summary": self.display_summary,
            "url": url_for("blog.detail", slug=self.slug),
            "published": self.published,
            "views": self.views,
            "comment_count": len(self.comments),
            "created_at": _iso(self.created_at),
            "updated_at": _iso(self.updated_at),
            "author": self.author.to_dict() if self.author else None,
            "category": self.category.to_dict() if self.category else None,
            "tags": [tag.to_dict() for tag in self.tags],
        }
        if include_content:
            data["content"] = self.content
            data["content_html"] = str(self.content_html)
        return data

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Post {self.title!r}>"


class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.id"), nullable=False, index=True)

    author = db.relationship("User", back_populates="comments")
    post = db.relationship("Post", back_populates="comments")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "body": self.body,
            "created_at": _iso(self.created_at),
            "author": self.author.to_dict() if self.author else None,
        }

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Comment {self.id}>"
