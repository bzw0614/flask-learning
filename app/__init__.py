"""应用工厂。

create_app() 是 Flask 项目的推荐组织方式：
- 支持不同配置（开发 / 测试 / 生产）
- 避免扩展与应用在导入阶段互相绑定
- 测试时可以创建多个互不干扰的应用实例
"""

import os

from flask import Flask, flash, jsonify, redirect, request, url_for

from app.config import get_config
from app.errors import register_error_handlers
from app.extensions import csrf, db, login_manager, migrate
from app.logging_config import configure_logging, register_request_hooks
from app.models import Category, Comment, Post, Tag, User
from app.templating import register_template_helpers


def create_app(config_name=None, test_config=None):
    app = Flask(__name__, instance_relative_config=True)

    # 1) 加载配置。test_config 允许测试覆盖数据库地址等设置。
    app.config.from_object(get_config(config_name))
    if test_config:
        app.config.update(test_config)

    # 2) 必要目录与配置检查
    os.makedirs(app.instance_path, exist_ok=True)
    if app.config["ENV_NAME"] == "production":
        secret = app.config.get("SECRET_KEY") or ""
        if len(secret) < 32 or "change-me" in secret or "dev-only" in secret:
            raise RuntimeError("生产环境必须通过环境变量 SECRET_KEY 提供至少 32 位的随机密钥。")

    # 3) 让 JSON 响应直接输出中文而不是 \uXXXX，并保留字段顺序。
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    # 4) 初始化扩展
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "请先登录后再访问该页面。"
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    @login_manager.unauthorized_handler
    def unauthorized():
        if request.path.startswith("/api/"):
            return jsonify(error={"code": "unauthorized", "message": "请先登录"}), 401
        flash(login_manager.login_message, login_manager.login_message_category)
        next_url = request.full_path if request.query_string else request.path
        return redirect(url_for("auth.login", next=next_url))

    # 5) 注册蓝图
    from app.admin import admin_bp
    from app.api import api_bp
    from app.auth import auth_bp
    from app.blog import blog_bp
    from app.main import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(blog_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # API 使用 Bearer Token，不依赖 Cookie，因此不需要 CSRF 保护。
    csrf.exempt(api_bp)

    # 6) 模板过滤器、错误处理、日志与请求钩子
    register_template_helpers(app)
    register_error_handlers(app)
    configure_logging(app)
    register_request_hooks(app)

    # 7) CLI 命令
    from app.cli import register_cli

    register_cli(app)

    # 8) flask shell 的上下文：直接使用 python 对象调试数据库。
    @app.shell_context_processor
    def shell_context():
        return {
            "db": db,
            "User": User,
            "Post": Post,
            "Comment": Comment,
            "Category": Category,
            "Tag": Tag,
        }

    app.logger.info("Flask 学习实验室已创建（配置：%s）", app.config["ENV_NAME"])
    return app
