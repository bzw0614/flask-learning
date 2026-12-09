"""pytest 共享夹具：每个测试使用独立的临时 SQLite 数据库。"""

from datetime import timedelta

import pytest
from sqlalchemy import select

from app import create_app
from app.extensions import db
from app.models import Category, Comment, Post, Tag, User
from app.utils import utcnow


def _seed_test_data():
    admin = User(
        username="admin",
        email="admin@example.com",
        bio="管理员",
        role=User.ROLE_ADMIN,
    )
    admin.set_password("Admin123!")
    alice = User(username="alice", email="alice@example.com", bio="Alice 的简介")
    alice.set_password("User123!")
    bob = User(username="bob", email="bob@example.com", bio="Bob 的简介")
    bob.set_password("User123!")
    db.session.add_all([admin, alice, bob])
    db.session.flush()

    web = Category(name="Web 开发", slug="web-development", description="Web 开发相关")
    database = Category(name="数据库", slug="database", description="数据库相关")
    db.session.add_all([web, database])
    db.session.flush()

    flask = Tag(name="Flask", slug="flask")
    sqlalchemy = Tag(name="SQLAlchemy", slug="sqlalchemy")
    testing = Tag(name="测试", slug="testing")
    db.session.add_all([flask, sqlalchemy, testing])
    db.session.flush()

    now = utcnow()
    posts = [
        {
            "title": "Flask 路由入门",
            "slug": "flask-routing",
            "author": alice,
            "category": web,
            "tags": [flask],
            "views": 10,
            "content": "# 路由\n\n这是路由示例。`@app.get('/')`",
        },
        {
            "title": "SQLAlchemy 关系实战",
            "slug": "sqlalchemy-relations",
            "author": alice,
            "category": database,
            "tags": [sqlalchemy],
            "views": 5,
            "content": "# 关系\n\n一对多与多对多。",
        },
        {
            "title": "Flask 测试指南",
            "slug": "flask-testing",
            "author": bob,
            "category": web,
            "tags": [testing, flask],
            "views": 30,
            "content": "# 测试\n\npytest 很好用。",
        },
        {
            "title": "安全文章：Markdown 清洗",
            "slug": "xss-safety",
            "author": bob,
            "category": web,
            "tags": [flask],
            "views": 3,
            "content": (
                "# 安全\n\n"
                '<script>alert("xss")</script>\n\n'
                '<img src="x" onerror="alert(1)">\n\n'
                "[危险链接](javascript:alert('xss'))"
            ),
        },
        {
            "title": "示例文章四",
            "slug": "sample-4",
            "author": bob,
            "category": None,
            "tags": [],
            "views": 1,
            "content": "示例正文内容四。",
        },
        {
            "title": "示例文章五",
            "slug": "sample-5",
            "author": bob,
            "category": None,
            "tags": [],
            "views": 2,
            "content": "示例正文内容五。",
        },
        {
            "title": "示例文章六",
            "slug": "sample-6",
            "author": bob,
            "category": None,
            "tags": [],
            "views": 4,
            "content": "示例正文内容六。",
        },
        {
            "title": "示例文章七",
            "slug": "sample-7",
            "author": bob,
            "category": None,
            "tags": [],
            "views": 6,
            "content": "示例正文内容七。",
        },
        {
            "title": "示例文章八",
            "slug": "sample-8",
            "author": bob,
            "category": None,
            "tags": [],
            "views": 8,
            "content": "示例正文内容八。",
        },
    ]

    for index, spec in enumerate(posts):
        created = now - timedelta(hours=index)
        post = Post(
            title=spec["title"],
            slug=spec["slug"],
            summary=f"{spec['title']} 的摘要",
            content=spec["content"],
            published=True,
            views=spec["views"],
            author=spec["author"],
            category=spec["category"],
            created_at=created,
            updated_at=created,
        )
        post.tags = spec["tags"]
        db.session.add(post)

    draft = Post(
        title="尚未发布的草稿",
        slug="draft-post",
        summary="草稿摘要",
        content="这是只有作者和管理员能看到的草稿内容。",
        published=False,
        author=alice,
        category=web,
        created_at=now,
        updated_at=now,
    )
    draft.tags = [flask]
    db.session.add(draft)
    db.session.flush()

    routing_post = db.session.scalar(select(Post).where(Post.slug == "flask-routing"))
    db.session.add(Comment(post=routing_post, author=bob, body="很清楚的入门文章。"))
    db.session.commit()


@pytest.fixture()
def app(tmp_path):
    db_path = tmp_path / "test.db"
    application = create_app(
        "testing",
        {
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_path.as_posix()}",
            "WTF_CSRF_ENABLED": False,
        },
    )
    with application.app_context():
        db.create_all()
        _seed_test_data()
        yield application
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def runner(app):
    return app.test_cli_runner()


@pytest.fixture()
def login(client):
    """返回一个登录辅助函数，默认登录 alice。"""

    def _login(username="alice", password="User123!", follow_redirects=False):
        return client.post(
            "/auth/login",
            data={"identifier": username, "password": password},
            follow_redirects=follow_redirects,
        )

    return _login


@pytest.fixture()
def auth_client(client, login):
    login()
    return client


@pytest.fixture()
def admin_client(client, login):
    login("admin", "Admin123!")
    return client


@pytest.fixture()
def alice_token(app):
    with app.app_context():
        user = db.session.scalar(select(User).where(User.username == "alice"))
        return user.api_token


@pytest.fixture()
def bob_token(app):
    with app.app_context():
        user = db.session.scalar(select(User).where(User.username == "bob"))
        return user.api_token
