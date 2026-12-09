"""CLI 命令与 CSRF 防护。"""

import pytest
from sqlalchemy import select

from app import create_app
from app.extensions import db
from app.models import User


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def test_stats_command(runner):
    result = runner.invoke(args=["stats"])
    assert result.exit_code == 0
    assert "数据统计" in result.output


def test_init_db_no_seed(runner):
    result = runner.invoke(args=["init-db", "--no-seed"])
    assert result.exit_code == 0
    assert "数据表已创建" in result.output


def test_create_admin_command(app, runner):
    result = runner.invoke(
        args=["create-admin"],
        input="newadmin\nnewadmin@example.com\nNewPass123!\nNewPass123!\n",
    )
    assert result.exit_code == 0
    assert "创建成功" in result.output
    with app.app_context():
        user = db.session.scalar(select(User).where(User.username == "newadmin"))
        assert user is not None
        assert user.is_admin
        assert user.check_password("NewPass123!")


def test_create_admin_duplicate(runner):
    result = runner.invoke(
        args=["create-admin"],
        input="admin\nanother@example.com\nNewPass123!\nNewPass123!\n",
    )
    assert result.exit_code != 0
    assert "已存在" in result.output


def test_seed_force(runner):
    result = runner.invoke(args=["seed", "--force"])
    assert result.exit_code == 0
    assert "示例数据写入完成" in result.output


# ---------------------------------------------------------------------------
# CSRF：HTML 表单必须校验，API Token 接口豁免
# ---------------------------------------------------------------------------
@pytest.fixture()
def csrf_app(tmp_path):
    application = create_app(
        "testing",
        {
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'csrf.db').as_posix()}",
            "WTF_CSRF_ENABLED": True,
        },
    )
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


def test_form_post_without_csrf_is_rejected(csrf_app):
    client = csrf_app.test_client()
    response = client.post(
        "/auth/login",
        data={"identifier": "admin", "password": "Admin123!"},
    )
    assert response.status_code == 400
    assert "表单安全校验没有通过" in response.get_data(as_text=True)


def test_api_post_is_exempt_from_csrf(csrf_app):
    client = csrf_app.test_client()
    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": "admin", "password": "Admin123!"},
    )
    # 没有用户，所以返回 401 而不是 CSRF 的 400，说明蓝图已豁免。
    assert response.status_code == 401
    assert response.is_json
