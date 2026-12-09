"""统一的错误处理。

- 浏览器请求：返回设计好的 HTML 错误页
- /api/ 下的请求或显式要求 JSON 的请求：返回统一的 JSON 错误结构
"""

from flask import current_app, jsonify, render_template, request
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException

from app.extensions import db


def wants_json_response() -> bool:
    if request.path.startswith("/api/"):
        return True
    accept = request.accept_mimetypes
    return accept["application/json"] > accept["text/html"] and accept["application/json"] > 0


def _json_payload(status: int, message: str, code: str | None = None):
    return jsonify(
        error={
            "code": code or http_code_name(status),
            "message": message,
            "status": status,
        }
    )


def http_code_name(status: int) -> str:
    names = {
        400: "bad_request",
        401: "unauthorized",
        403: "forbidden",
        404: "not_found",
        405: "method_not_allowed",
        413: "payload_too_large",
        429: "too_many_requests",
        500: "internal_server_error",
    }
    return names.get(status, "error")


def register_error_handlers(app):
    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        current_app.logger.warning("CSRF 校验失败：%s %s", request.method, request.path)
        if wants_json_response():
            return _json_payload(400, "CSRF 令牌缺失或已过期", "csrf_error"), 400
        return render_template("errors/csrf.html", error=error), 400

    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        status = error.code or 500
        if status >= 500:
            db.session.rollback()
            current_app.logger.error(
                "HTTP %s: %s %s", status, request.method, request.path, exc_info=error
            )
        else:
            current_app.logger.info("HTTP %s: %s %s", status, request.method, request.path)

        if wants_json_response():
            return _json_payload(status, error.description or error.name), status

        # 没有为某个状态码准备模板时，回退到通用错误页。
        template = f"errors/{status}.html"
        try:
            app.jinja_env.get_template(template)
        except Exception:
            template = "errors/error.html"
        return render_template(template, error=error), status

    @app.errorhandler(Exception)
    def handle_unexpected_exception(error):
        # 非 HTTP 异常一律按 500 处理；生产环境不把堆栈暴露给用户。
        db.session.rollback()
        current_app.logger.exception("未处理的异常：%s %s", request.method, request.path)
        if wants_json_response():
            return _json_payload(500, "服务器内部错误"), 500
        return render_template("errors/500.html", error=error), 500
