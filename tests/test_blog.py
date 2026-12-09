"""博客列表、详情、权限、CRUD、评论与 Markdown 安全。"""

from sqlalchemy import func, select

from app.extensions import db
from app.models import Category, Comment, Post, Tag


def _post(app, slug):
    with app.app_context():
        return db.session.scalar(select(Post).where(Post.slug == slug))


def test_blog_list_only_published(client):
    response = client.get("/blog")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Flask 路由入门" in html
    assert "尚未发布的草稿" not in html


def test_blog_search(client):
    response = client.get("/blog?q=SQLAlchemy")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "SQLAlchemy 关系实战" in html
    assert "Flask 测试指南" not in html


def test_blog_filter_by_category(client):
    response = client.get("/blog?category=database")
    html = response.get_data(as_text=True)
    assert "SQLAlchemy 关系实战" in html
    assert "Flask 路由入门" not in html


def test_blog_filter_by_tag(client):
    response = client.get("/blog?tag=testing")
    html = response.get_data(as_text=True)
    assert "Flask 测试指南" in html
    assert "SQLAlchemy 关系实战" not in html


def test_blog_filter_by_author(client):
    response = client.get("/blog?author=alice")
    html = response.get_data(as_text=True)
    assert "Flask 路由入门" in html
    assert "Flask 测试指南" not in html


def test_blog_unknown_filter_returns_404(client):
    assert client.get("/blog?category=no-such-category").status_code == 404
    assert client.get("/blog?tag=no-such-tag").status_code == 404
    assert client.get("/blog?author=nobody").status_code == 404


def test_post_detail_and_view_counter(app, client):
    before = _post(app, "flask-routing").views
    response = client.get("/blog/flask-routing")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Flask 路由入门" in html
    assert "很清楚的入门文章" in html

    after = _post(app, "flask-routing").views
    assert after == before + 1


def test_draft_visibility(client, login):
    assert client.get("/blog/draft-post").status_code == 404
    login("alice")
    assert client.get("/blog/draft-post").status_code == 200

    client.post("/auth/logout")
    login("bob")
    assert client.get("/blog/draft-post").status_code == 404


def test_create_post_requires_login(client):
    response = client.get("/blog/new")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_create_post(app, auth_client):
    with app.app_context():
        category_id = db.session.scalar(
            select(Category.id).where(Category.slug == "web-development")
        )

    response = auth_client.post(
        "/blog/new",
        data={
            "title": "一篇新的 Flask 文章",
            "summary": "测试摘要",
            "content": "# 正文\n\n这是足够长的新文章正文内容。",
            "category_id": str(category_id),
            "tags": "Flask, 新标签",
            "published": "y",
        },
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert "/blog/" in response.headers["Location"]

    with app.app_context():
        post = db.session.scalar(select(Post).where(Post.title == "一篇新的 Flask 文章"))
        assert post is not None
        assert post.published is True
        assert post.author.username == "alice"
        assert set(tag.name for tag in post.tags) == {"Flask", "新标签"}
        new_tag = db.session.scalar(select(Tag).where(Tag.name == "新标签"))
        assert new_tag is not None


def test_create_post_validation_failure(app, auth_client):
    response = auth_client.post(
        "/blog/new",
        data={"title": "x", "content": "short", "tags": ""},
    )
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "标题长度需为 3–120 个字符" in html
    assert "正文至少 10 个字符" in html

    with app.app_context():
        count = db.session.scalar(select(func.count()).select_from(Post))
        assert count == 10  # 9 篇已发布 + 1 篇草稿


def test_edit_own_post(app, auth_client):
    response = auth_client.post(
        "/blog/flask-routing/edit",
        data={
            "title": "Flask 路由入门（修订版）",
            "summary": "修订摘要",
            "content": "# 修订\n\n更新后的正文内容，长度足够。",
            "category_id": "1",
            "tags": "Flask, 路由",
            "published": "y",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "文章已更新" in response.get_data(as_text=True)

    with app.app_context():
        post = db.session.scalar(select(Post).where(Post.slug == "flask-routing"))
        assert post.title == "Flask 路由入门（修订版）"
        assert {tag.name for tag in post.tags} == {"Flask", "路由"}


def test_edit_others_post_forbidden(client, login):
    login("alice")
    response = client.post(
        "/blog/flask-testing/edit",
        data={
            "title": "越权修改",
            "summary": "",
            "content": "越权修改的正文内容。",
            "category_id": "1",
            "tags": "",
            "published": "y",
        },
    )
    assert response.status_code == 403


def test_admin_can_edit_others_post(client, login):
    login("admin", "Admin123!")
    response = client.get("/blog/flask-testing/edit")
    assert response.status_code == 200
    assert "编辑文章" in response.get_data(as_text=True)


def test_delete_own_post(app, auth_client):
    response = auth_client.post("/blog/flask-routing/delete", follow_redirects=True)
    assert response.status_code == 200
    assert "已删除" in response.get_data(as_text=True)

    with app.app_context():
        assert db.session.scalar(select(Post).where(Post.slug == "flask-routing")) is None


def test_delete_others_post_forbidden(client, login):
    login("alice")
    assert client.post("/blog/flask-testing/delete").status_code == 403


def test_comment_requires_login(client):
    response = client.post("/blog/flask-routing/comments", data={"body": "匿名的评论"})
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_add_comment(app, auth_client):
    response = auth_client.post(
        "/blog/flask-routing/comments",
        data={"body": "这是一条新评论，内容足够。"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "评论已发布" in response.get_data(as_text=True)
    assert "这是一条新评论" in response.get_data(as_text=True)

    with app.app_context():
        count = db.session.scalar(
            select(func.count()).select_from(Comment).join(Post).where(Post.slug == "flask-routing")
        )
        assert count == 2


def test_comment_validation_error(auth_client):
    response = auth_client.post("/blog/flask-routing/comments", data={"body": "短"})
    assert response.status_code == 200
    assert "评论长度需为 2–1000 个字符" in response.get_data(as_text=True)


def test_markdown_is_sanitized(client):
    response = client.get("/blog/xss-safety")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    # 危险的标签/属性/协议必须被 nh3 清除。
    assert "<script>alert" not in html
    assert 'onerror="alert' not in html
    assert "javascript:alert" not in html
    # 正常 Markdown 结构仍然保留。
    assert "安全文章" in html


def test_unpublished_post_not_in_api(client):
    response = client.get("/api/v1/posts?q=草稿")
    assert response.status_code == 200
    assert response.get_json()["data"] == []
