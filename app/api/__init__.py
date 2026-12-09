"""API 蓝图在应用工厂中创建，这里只做导出。

注意：CSRF 保护和 API 的 Token 认证是两套独立机制，
在 create_app() 中对 API 蓝图调用 csrf.exempt(api_bp)。
"""

from app.api.routes import api_bp

__all__ = ["api_bp"]
