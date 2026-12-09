"""可复用的视图装饰器。"""

from functools import wraps

from flask import abort, jsonify, request
from flask_login import current_user, login_required


def admin_required(view):
    """要求当前用户是管理员。

    必须在 @login_required 之外使用：
        @admin_required
        def dashboard(): ...
    """

    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            if request.path.startswith("/api/"):
                return jsonify(error={"code": "forbidden", "message": "需要管理员权限"}), 403
            abort(403)
        return view(*args, **kwargs)

    return wrapped
