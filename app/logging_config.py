"""日志与请求钩子：请求耗时日志、安全响应头。"""

import logging
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import g, request


def configure_logging(app):
    level = getattr(logging, app.config.get("LOG_LEVEL", "INFO").upper(), logging.INFO)
    app.logger.setLevel(level)

    if app.config.get("LOG_TO_FILE"):
        log_file = Path(app.instance_path) / app.config.get("LOG_FILE", "logs/app.log")
        log_file.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            log_file,
            maxBytes=1_000_000,
            backupCount=5,
            encoding="utf-8",
        )
        handler.setLevel(level)
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        app.logger.addHandler(handler)
        app.logger.propagate = False


def register_request_hooks(app):
    @app.before_request
    def start_timer():
        g.request_started_at = time.perf_counter()

    @app.after_request
    def log_request_and_set_headers(response):
        # 1) 请求耗时日志
        if not app.config.get("TESTING") and not app.debug:
            elapsed_ms = (
                time.perf_counter() - g.get("request_started_at", time.perf_counter())
            ) * 1000
            if request.endpoint != "static":
                app.logger.info(
                    "%s %s -> %s (%.1f ms)",
                    request.method,
                    request.full_path.rstrip("?"),
                    response.status_code,
                    elapsed_ms,
                )

        # 2) 常用安全响应头
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
        )
        if app.config.get("ENV_NAME") == "production":
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response
