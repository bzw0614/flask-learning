"""应用配置。

优先级：create_app() 显式传入的参数 > 环境变量 > 这里的默认值。
敏感信息（SECRET_KEY、数据库账号）通过环境变量或 .env 注入。

数据库既可以用 DB_ENGINE/DB_HOST/... 这类分项变量配置，
也可以直接提供完整的 DATABASE_URL（优先级更高）。
本项目默认数据库是 MySQL 8，测试套件使用独立的 SQLite 临时库。
"""

import os
from datetime import timedelta
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _build_database_uri() -> str:
    """根据环境变量拼装 SQLAlchemy 数据库 URL。

    优先使用 DATABASE_URL；否则读取 DB_ENGINE、DB_NAME、DB_USER 等分项配置。
    URL 中的用户名、密码和库名用 quote() 编码，避免密码里的 +、@、/、
    # 等特殊字符破坏 URL 结构。
    """
    explicit_url = os.environ.get("DATABASE_URL")
    if explicit_url:
        return explicit_url

    engine = os.environ.get("DB_ENGINE", "mysql").lower()
    db_name = os.environ.get("DB_NAME", "flask_learning")

    if engine == "sqlite":
        db_path = Path(db_name)
        if not db_path.is_absolute():
            db_path = BASE_DIR / "instance" / f"{db_name}.sqlite3"
        return f"sqlite:///{db_path.as_posix()}"

    user = quote(os.environ.get("DB_USER", ""), safe="")
    password = quote(os.environ.get("DB_PASSWORD", ""), safe="")
    host = os.environ.get("DB_HOST", "127.0.0.1")
    port = os.environ.get("DB_PORT", "3306")
    database = quote(db_name, safe="")

    if engine in {"mysql", "mariadb"}:
        return f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}?charset=utf8mb4"
    if engine in {"postgres", "postgresql"}:
        return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{database}"

    raise ValueError(f"不支持的 DB_ENGINE={engine!r}，可选值：mysql、mariadb、sqlite、postgresql")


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

    # 数据库：默认 MySQL 8，连接信息见 .env.example
    SQLALCHEMY_DATABASE_URI = _build_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # pool_pre_ping 防止拿到失效连接；pool_recycle 避免云数据库主动断开空闲连接。
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}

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
    # 测试套件使用独立的 SQLite 临时库，不依赖本地或远程 MySQL。
    # 真正使用的临时文件路径由 tests/conftest.py 通过 test_config 覆盖。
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
