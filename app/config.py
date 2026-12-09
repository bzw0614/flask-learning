"""应用配置。

优先级：create_app() 显式传入的参数 > 环境变量 > 这里的默认值。
敏感信息（SECRET_KEY、数据库地址）通过环境变量或 .env 注入。
"""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _default_database_uri() -> str:
    """开发环境默认使用 instance 目录下的 SQLite 文件。"""
    db_path = BASE_DIR / "instance" / "flask_learning.sqlite3"
    # Windows 路径需要转成正斜杠，SQLite URL 才能正确解析。
    return f"sqlite:///{db_path.as_posix()}"


class Config:
    """所有环境共享的基础配置。"""

    ENV_NAME = "development"
    SITE_NAME = "Flask 学习实验室"
    SITE_TAGLINE = "从一行代码，到一个完整应用"
    SITE_DESCRIPTION = "一个覆盖路由、模板、数据库、认证、API、测试与部署的 Flask 学习项目。"

    # 安全相关：生产环境必须通过环境变量覆盖 SECRET_KEY。
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-secret-key-change-me")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_DURATION = timedelta(days=14)
    WTF_CSRF_TIME_LIMIT = None
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 请求体最大 2 MB

    # 数据库
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or _default_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # 分页
    POSTS_PER_PAGE = 6
    API_POSTS_PER_PAGE = 10
    ADMIN_PAGE_SIZE = 12

    # 日志
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
    LOG_TO_FILE = True
    LOG_FILE = "logs/app.log"

    # 业务配置
    MAX_TAGS_PER_POST = 8
    MIN_PASSWORD_LENGTH = 6


class DevelopmentConfig(Config):
    ENV_NAME = "development"
    DEBUG = True


class TestingConfig(Config):
    ENV_NAME = "testing"
    TESTING = True
    DEBUG = False
    SECRET_KEY = "test-secret-key"
    # 真正的测试数据库由 tests/conftest.py 通过 test_config 覆盖成临时文件。
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    POSTS_PER_PAGE = 3
    API_POSTS_PER_PAGE = 2
    ADMIN_PAGE_SIZE = 5
    LOG_TO_FILE = False
    LOG_LEVEL = "WARNING"


class ProductionConfig(Config):
    ENV_NAME = "production"
    DEBUG = False
    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True
    PREFERRED_URL_SCHEME = "https"
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "WARNING")


config = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(name: str | None = None):
    """根据名称返回配置类；名称缺省时读取 FLASK_CONFIG。"""
    key = (name or os.environ.get("FLASK_CONFIG") or "development").lower()
    if key not in config:
        choices = ", ".join(config)
        raise ValueError(f"未知的配置名 {key!r}，可选值：{choices}")
    return config[key]
