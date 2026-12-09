"""注册、登录、退出、资料修改与密码修改。"""

from sqlalchemy import select

from app.extensions import db
from app.models import User


def test_register_page(client):
    response = client.get("/auth/register")
    assert response.status_code == 200
    assert "创建你的账号" in response.get_data(as_text=True)


def test_register_creates_user_and_logs_in(app, client):
    response = client.post(
        "/auth/register",
        data={
            "username": "newbie",
            "email": "newbie@example.com",
            "password": "Secret123!",
            "confirm_password": "Secret123!",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "注册成功" in response.get_data(as_text=True)

    with app.app_context():
        user = db.session.scalar(select(User).where(User.username == "newbie"))
        assert user is not None
        assert user.check_password("Secret123!")
        assert user.role == User.ROLE_USER
        assert user.api_token


def test_register_duplicate_username(client):
    response = client.post(
        "/auth/register",
        data={
            "username": "alice",
            "email": "another@example.com",
            "password": "Secret123!",
            "confirm_password": "Secret123!",
        },
    )
    assert response.status_code == 200
    assert "该用户名已被使用" in response.get_data(as_text=True)


def test_register_password_mismatch(client):
    response = client.post(
        "/auth/register",
        data={
            "username": "newbie2",
            "email": "newbie2@example.com",
            "password": "Secret123!",
            "confirm_password": "Different123!",
        },
    )
    assert response.status_code == 200
    assert "两次输入的密码不一致" in response.get_data(as_text=True)


def test_login_success(client, login):
    response = login(follow_redirects=True)
    assert response.status_code == 200
    assert "欢迎回来" in response.get_data(as_text=True)
    profile = client.get("/auth/profile")
    assert profile.status_code == 200


def test_login_with_email(client):
    response = client.post(
        "/auth/login",
        data={"identifier": "alice@example.com", "password": "User123!"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "欢迎回来，alice" in response.get_data(as_text=True)


def test_login_wrong_password(client):
    response = client.post(
        "/auth/login",
        data={"identifier": "alice", "password": "wrong-password"},
    )
    assert response.status_code == 200
    assert "用户名/邮箱或密码错误" in response.get_data(as_text=True)


def test_logout_requires_post(client, login):
    login()
    assert client.get("/auth/logout").status_code == 405


def test_logout_clears_session(client, login):
    login()
    response = client.post("/auth/logout", follow_redirects=True)
    assert response.status_code == 200
    assert "你已安全退出登录" in response.get_data(as_text=True)
    assert client.get("/auth/profile").status_code == 302


def test_login_redirects_to_safe_next(client):
    response = client.post(
        "/auth/login?next=/auth/password",
        data={"identifier": "alice", "password": "User123!"},
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/password")


def test_login_ignores_external_next(client):
    response = client.post(
        "/auth/login?next=https://evil.example.com/phishing",
        data={"identifier": "alice", "password": "User123!"},
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_profile_update(app, auth_client):
    response = auth_client.post(
        "/auth/profile",
        data={"email": "alice-new@example.com", "bio": "更新后的简介"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "个人资料已更新" in response.get_data(as_text=True)

    with app.app_context():
        user = db.session.scalar(select(User).where(User.username == "alice"))
        assert user.email == "alice-new@example.com"
        assert user.bio == "更新后的简介"


def test_profile_email_must_be_unique(client, login):
    login()
    response = client.post(
        "/auth/profile",
        data={"email": "bob@example.com", "bio": ""},
    )
    assert response.status_code == 200
    assert "该邮箱已被其他账号使用" in response.get_data(as_text=True)


def test_change_password(app, auth_client):
    response = auth_client.post(
        "/auth/password",
        data={
            "old_password": "User123!",
            "new_password": "NewPassword123!",
            "confirm_password": "NewPassword123!",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "密码已修改" in response.get_data(as_text=True)

    with app.app_context():
        user = db.session.scalar(select(User).where(User.username == "alice"))
        assert user.check_password("NewPassword123!")


def test_change_password_rejects_wrong_old_password(auth_client):
    response = auth_client.post(
        "/auth/password",
        data={
            "old_password": "wrong",
            "new_password": "NewPassword123!",
            "confirm_password": "NewPassword123!",
        },
    )
    assert response.status_code == 200
    assert "当前密码不正确" in response.get_data(as_text=True)


def test_change_password_requires_login(client):
    response = client.get("/auth/password")
    assert response.status_code == 302
