"""REST API：分页、筛选、Token 认证、CRUD 与错误格式。"""

from sqlalchemy import select

from app.extensions import db
from app.models import Post


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_api_list_posts(client):
    response = client.get("/api/v1/posts")
    assert response.status_code == 200
    payload = response.get_json()
    assert set(payload) == {"data", "meta", "links"}
    assert payload["meta"]["total"] == 9
    assert payload["meta"]["per_page"] == 2
    assert len(payload["data"]) == 2
    first = payload["data"][0]
    assert {"id", "title", "slug", "summary", "author", "tags", "published"} <= set(first)
    assert first["published"] is True


def test_api_pagination_links(client):
    payload = client.get("/api/v1/posts?per_page=2&page=2").get_json()
    assert payload["meta"]["page"] == 2
    assert payload["links"]["prev"] is not None
    assert payload["links"]["next"] is not None
    assert "page=3" in payload["links"]["next"]


def test_api_invalid_pagination(client):
    assert client.get("/api/v1/posts?page=abc").status_code == 400
    assert client.get("/api/v1/posts?page=0").status_code == 400
    payload = client.get("/api/v1/posts?per_page=999").get_json()
    assert payload["meta"]["per_page"] == 50


def test_api_filters(client):
    assert len(client.get("/api/v1/posts?q=SQLAlchemy").get_json()["data"]) == 1
    assert len(client.get("/api/v1/posts?category=database").get_json()["data"]) == 1
    assert len(client.get("/api/v1/posts?tag=testing").get_json()["data"]) == 1
    assert client.get("/api/v1/posts?category=nope").status_code == 404


def test_api_post_detail(client):
    payload = client.get("/api/v1/posts/1").get_json()
    assert "content" in payload["data"]
    assert "content_html" in payload["data"]


def test_api_post_detail_not_found_returns_json(client):
    response = client.get("/api/v1/posts/99999")
    assert response.status_code == 404
    assert response.is_json
    assert response.get_json()["error"]["code"] == "not_found"


def test_api_unknown_route_returns_json(client):
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    assert response.is_json


def test_api_login(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": "alice", "password": "User123!"},
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["token_type"] == "Bearer"
    assert payload["token"]
    assert payload["user"]["username"] == "alice"
    assert payload["user"]["email"] == "alice@example.com"


def test_api_login_accepts_username_field(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "bob@example.com", "password": "User123!"},
    )
    assert response.status_code == 200


def test_api_login_bad_credentials(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": "alice", "password": "wrong"},
    )
    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "invalid_credentials"


def test_api_login_validation(client):
    assert client.post("/api/v1/auth/login", json={}).status_code == 400
    assert (
        client.post(
            "/api/v1/auth/login", data="not-json", content_type="application/json"
        ).status_code
        == 400
    )


def test_api_me(client, alice_token):
    response = client.get("/api/v1/me", headers=auth(alice_token))
    assert response.status_code == 200
    assert response.get_json()["data"]["username"] == "alice"


def test_api_me_requires_token(client):
    response = client.get("/api/v1/me")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"].startswith("Bearer")
    assert response.get_json()["error"]["code"] == "unauthorized"


def test_api_create_requires_token(client):
    response = client.post(
        "/api/v1/posts", json={"title": "新的 API 文章", "content": "正文内容足够长。"}
    )
    assert response.status_code == 401


def test_api_create_post(app, client, alice_token):
    response = client.post(
        "/api/v1/posts",
        headers=auth(alice_token),
        json={
            "title": "通过 API 创建的文章",
            "content": "# 内容\n\n这是一篇由 API 创建的文章，内容足够。",
            "summary": "API 摘要",
            "tags": ["API", "Flask"],
        },
    )
    assert response.status_code == 201
    payload = response.get_json()["data"]
    assert payload["title"] == "通过 API 创建的文章"
    assert {tag["name"] for tag in payload["tags"]} == {"API", "Flask"}
    assert response.headers["Location"].endswith(f"/api/v1/posts/{payload['id']}")

    with app.app_context():
        post = db.session.scalar(select(Post).where(Post.id == payload["id"]))
        assert post.author.username == "alice"


def test_api_create_post_validation(client, alice_token):
    response = client.post(
        "/api/v1/posts",
        headers=auth(alice_token),
        json={"title": "x", "content": "short"},
    )
    assert response.status_code == 422
    error = response.get_json()["error"]
    assert error["code"] == "validation_error"
    assert "title" in error["details"]
    assert "content" in error["details"]


def test_api_update_post(app, client, alice_token):
    response = client.patch(
        "/api/v1/posts/1",
        headers=auth(alice_token),
        json={"title": "API 更新后的标题", "published": False},
    )
    assert response.status_code == 200
    assert response.get_json()["data"]["published"] is False

    with app.app_context():
        post = db.session.get(Post, 1)
        assert post.title == "API 更新后的标题"


def test_api_update_others_forbidden(client, bob_token):
    # 1 号文章属于 alice，bob 不能修改。
    response = client.patch(
        "/api/v1/posts/1",
        headers=auth(bob_token),
        json={"title": "越权修改"},
    )
    assert response.status_code == 403


def test_api_delete_post(app, client, alice_token):
    response = client.delete("/api/v1/posts/1", headers=auth(alice_token))
    assert response.status_code == 204
    assert client.get("/api/v1/posts/1").status_code == 404

    with app.app_context():
        assert db.session.get(Post, 1) is None


def test_api_categories_and_tags(client):
    categories = client.get("/api/v1/categories").get_json()["data"]
    tags = client.get("/api/v1/tags").get_json()["data"]
    assert {category["slug"] for category in categories} == {"web-development", "database"}
    assert {tag["name"] for tag in tags} >= {"Flask", "SQLAlchemy", "测试"}


def test_api_json_error_shape(client):
    response = client.get("/api/v1/posts/99999")
    error = response.get_json()["error"]
    assert {"code", "message", "status"} <= set(error)
    assert error["status"] == 404
