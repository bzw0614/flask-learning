"""管理后台：权限、用户角色、文章状态、分类与标签 CRUD。"""

from sqlalchemy import select

from app.extensions import db
from app.models import Category, Post, Tag, User


def test_admin_requires_login(client):
    response = client.get("/admin")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_admin_requires_admin_role(client, login):
    login("alice")
    assert client.get("/admin").status_code == 403


def test_admin_dashboard(app, admin_client):
    response = admin_client.get("/admin")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "管理概览" in html
    assert "注册用户" in html


def test_admin_users_page(admin_client):
    response = admin_client.get("/admin/users")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "alice@example.com" in html
    assert "admin@example.com" in html


def test_admin_toggle_user_role(app, admin_client):
    with app.app_context():
        bob_id = db.session.scalar(select(User.id).where(User.username == "bob"))

    response = admin_client.post(f"/admin/users/{bob_id}/toggle-role", follow_redirects=True)
    assert response.status_code == 200
    assert "role" in response.get_data(as_text=True) or "角色" in response.get_data(as_text=True)

    with app.app_context():
        bob = db.session.get(User, bob_id)
        assert bob.role == User.ROLE_ADMIN


def test_admin_cannot_change_own_role(app, admin_client):
    with app.app_context():
        admin_id = db.session.scalar(select(User.id).where(User.username == "admin"))
    response = admin_client.post(f"/admin/users/{admin_id}/toggle-role", follow_redirects=True)
    assert response.status_code == 200
    assert "不能修改自己" in response.get_data(as_text=True)

    with app.app_context():
        admin = db.session.get(User, admin_id)
        assert admin.role == User.ROLE_ADMIN


def test_admin_posts_page_shows_drafts(admin_client):
    html = admin_client.get("/admin/posts").get_data(as_text=True)
    assert "尚未发布的草稿" in html
    assert "草稿" in html


def test_admin_toggle_post_publish(app, admin_client):
    with app.app_context():
        draft_id = db.session.scalar(select(Post.id).where(Post.slug == "draft-post"))
    admin_client.post(f"/admin/posts/{draft_id}/toggle-publish")
    with app.app_context():
        assert db.session.get(Post, draft_id).published is True


def test_admin_delete_post(app, admin_client):
    with app.app_context():
        post_id = db.session.scalar(select(Post.id).where(Post.slug == "sample-8"))
    response = admin_client.post(f"/admin/posts/{post_id}/delete", follow_redirects=True)
    assert response.status_code == 200
    assert "已删除" in response.get_data(as_text=True)
    with app.app_context():
        assert db.session.get(Post, post_id) is None


def test_admin_create_category(app, admin_client):
    response = admin_client.post(
        "/admin/categories",
        data={"name": "DevOps", "description": "部署与运维"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "已创建" in response.get_data(as_text=True)
    with app.app_context():
        category = db.session.scalar(select(Category).where(Category.name == "DevOps"))
        assert category is not None
        assert category.slug == "devops"


def test_admin_duplicate_category(admin_client):
    response = admin_client.post(
        "/admin/categories",
        data={"name": "Web 开发", "description": ""},
    )
    assert response.status_code == 200
    assert "已存在同名分类" in response.get_data(as_text=True)


def test_admin_edit_category(app, admin_client):
    with app.app_context():
        category_id = db.session.scalar(select(Category.id).where(Category.slug == "database"))
    response = admin_client.post(
        f"/admin/categories/{category_id}/edit",
        data={"name": "数据库与存储", "description": "更新后的描述"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "分类已更新" in response.get_data(as_text=True)
    with app.app_context():
        assert db.session.get(Category, category_id).name == "数据库与存储"


def test_admin_delete_category_moves_posts_to_uncategorized(app, admin_client):
    with app.app_context():
        category_id = db.session.scalar(select(Category.id).where(Category.slug == "database"))
        post_id = db.session.scalar(select(Post.id).where(Post.slug == "sqlalchemy-relations"))

    admin_client.post(f"/admin/categories/{category_id}/delete")
    with app.app_context():
        assert db.session.get(Category, category_id) is None
        assert db.session.get(Post, post_id).category_id is None


def test_admin_create_tag(app, admin_client):
    admin_client.post("/admin/tags", data={"name": "新标签"})
    with app.app_context():
        assert db.session.scalar(select(Tag).where(Tag.name == "新标签")) is not None


def test_admin_edit_and_delete_tag(app, admin_client):
    with app.app_context():
        tag_id = db.session.scalar(select(Tag.id).where(Tag.name == "测试"))

    admin_client.post(f"/admin/tags/{tag_id}/edit", data={"name": "自动化测试"})
    with app.app_context():
        assert db.session.get(Tag, tag_id).name == "自动化测试"

    admin_client.post(f"/admin/tags/{tag_id}/delete")
    with app.app_context():
        assert db.session.get(Tag, tag_id) is None


def test_non_admin_cannot_use_admin_actions(app, client, login):
    login("alice")
    with app.app_context():
        bob_id = db.session.scalar(select(User.id).where(User.username == "bob"))
    response = client.post(f"/admin/users/{bob_id}/toggle-role")
    assert response.status_code == 403
