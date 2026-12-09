"""模板过滤器与全局变量注册。"""

from datetime import datetime

from flask import request, url_for

from app.utils import format_datetime, markdown_to_html, time_ago


def register_template_helpers(app):
    """注册 Jinja2 过滤器、全局函数与上下文处理器。"""

    @app.template_filter("datetime")
    def _datetime_filter(value, fmt="%Y年%m月%d日 %H:%M"):
        return format_datetime(value, fmt)

    @app.template_filter("date")
    def _date_filter(value):
        return format_datetime(value, "%Y-%m-%d")

    @app.template_filter("timeago")
    def _timeago_filter(value):
        return time_ago(value)

    @app.template_filter("markdown")
    def _markdown_filter(value):
        return markdown_to_html(value)

    @app.template_filter("initials")
    def _initials_filter(value):
        return (value or "?")[0].upper()

    @app.template_global()
    def page_url(page):
        """生成当前视图 + 当前查询参数的翻页链接。"""
        args = request.args.to_dict(flat=True)
        args["page"] = page
        args.pop("_", None)
        view_args = request.view_args or {}
        return url_for(request.endpoint, **view_args, **args)

    @app.template_global()
    def query_url(**overrides):
        """复制当前查询参数并覆盖指定项，生成筛选/排序链接。

        用法：{{ query_url(category='python') }}、{{ query_url(sort='popular') }}
        翻页参数会被清除，避免筛选后还停留在旧页码。
        """
        args = request.args.to_dict(flat=True)
        args.pop("page", None)
        for key, value in overrides.items():
            if value is None or value == "":
                args.pop(key, None)
            else:
                args[key] = value
        return url_for(request.endpoint, **(request.view_args or {}), **args)

    @app.template_global()
    def nav_active(prefix):
        endpoint = request.endpoint or ""
        return "is-active" if endpoint.startswith(prefix) else ""

    @app.context_processor
    def inject_layout_vars():
        return {
            "site_name": app.config["SITE_NAME"],
            "site_tagline": app.config["SITE_TAGLINE"],
            "site_description": app.config["SITE_DESCRIPTION"],
            "current_year": datetime.now().year,
        }
