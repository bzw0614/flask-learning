"""首页、页面框架、健康检查与安全响应头。"""


def test_home_page_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Flask 学习实验室" in html
    assert "最新文章" in html
    # 首页只展示已发布文章，不应出现草稿标题。
    assert "尚未发布的草稿" not in html


def test_about_page_renders(client):
    response = client.get("/about")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "四步跑起来" in html
    assert "十章学习路线" in html


def test_health_check(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    data = response.get_json()
    assert data == {"status": "ok", "database": "ok", "environment": "testing"}


def test_404_uses_custom_page(client):
    response = client.get("/this-page-does-not-exist")
    assert response.status_code == 404
    html = response.get_data(as_text=True)
    assert "这个页面走丢了" in html


def test_405_has_friendly_page(client):
    response = client.post("/")
    assert response.status_code == 405
    assert "这个请求方法不被支持" in response.get_data(as_text=True)


def test_security_headers(client):
    response = client.get("/")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_pagination(client):
    first = client.get("/?page=1")
    second = client.get("/?page=2")
    assert first.status_code == second.status_code == 200
    assert "page=2" in first.get_data(as_text=True)
    assert "page=2" in second.get_data(as_text=True) or "page=1" in second.get_data(as_text=True)


def test_navigation_requires_login(client):
    response = client.get("/auth/profile")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]
