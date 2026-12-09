"""06 · 应用工厂 + 两个蓝图 + JSON API + 错误处理 + 请求钩子。

学习目标
--------
1. 应用工厂：用 create_app() 创建并配置应用，方便测试或多配置部署。
2. 蓝图（Blueprint）：web_bp 负责页面，api_bp 负责 /api/v1 下的 JSON 接口。
3. JSON API：用 jsonify 返回统一结构；写接口用 request.get_json() 读取请求体。
4. 错误处理：自定义 ApiError + errorhandler；API 返回 JSON，页面返回 HTML 错误页。
5. 请求钩子 + 内存 CRUD：before_request/after_request 加请求 ID 与耗时头。

运行命令
--------
    python lessons/06_blueprint_api.py

访问地址
--------
    http://127.0.0.1:5006/                首页（web 蓝图）
    http://127.0.0.1:5006/about           第二个 web 路由
    http://127.0.0.1:5006/api/v1/items    JSON 列表（api 蓝图）

关键知识点
----------
- create_app() 每次调用都会创建独立的应用实例，测试时互不干扰。
- 蓝图用 url_prefix 给一组路由加前缀；端点名是「蓝图名.函数名」，
  例如 url_for("api.item_detail", item_id=1)。
- 请求钩子在应用范围内生效（`g` 只在当前请求内有效）；API 错误建议统一结构：
  {"error": {"code", "message", "status"}}。

与主项目的对应文件
------------------
- app/__init__.py                     create_app()、注册蓝图、错误处理
- app/main/__init__.py 等             蓝图定义（url_prefix、视图函数）
- app/api/routes.py                   JSON API 与统一错误结构
- app/errors.py、app/logging_config.py   统一错误处理与请求钩子
- wsgi.py                             app = create_app() 的 WSGI 入口
"""

import time
import uuid
from itertools import count

from flask import Blueprint, Flask, g, jsonify, render_template_string, request, url_for
from werkzeug.exceptions import HTTPException

# 内存数据与业务异常（真实项目会分别放到 models / services）
ITEMS = [
    {"id": 1, "name": "学习 Flask 路由", "done": True},
    {"id": 2, "name": "理解 Jinja2 模板", "done": False},
    {"id": 3, "name": "完成 JSON API 练习", "done": False},
]
_id_seq = count(len(ITEMS) + 1)


class ApiError(Exception):
    """业务异常：由全局 errorhandler 转成统一的 JSON 错误响应。"""

    def __init__(self, message, status=400, code="bad_request"):
        super().__init__(message)
        self.message, self.status, self.code = message, status, code


def _find_item(item_id):
    item = next((item for item in ITEMS if item["id"] == item_id), None)
    if item is None:
        raise ApiError("条目不存在", 404, "not_found")
    return item


# 两个蓝图：页面与 JSON API 分开组织
web_bp = Blueprint("web", __name__)
api_bp = Blueprint("api", __name__, url_prefix="/api/v1")

HOME_PAGE = """
<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>06 · 应用工厂与蓝图</title></head>
<body style="font-family: system-ui; max-width: 760px; margin: 2rem auto; line-height: 1.8;">
  <h1>应用工厂 + 两个蓝图 + JSON API</h1>
  <p>页面由 <code>web_bp</code> 提供，数据接口由 <code>api_bp</code>（/api/v1）提供。</p>
  <ul>
    <li><a href="{{ url_for('api.list_items') }}">GET /api/v1/items</a> — 列表；<a href="{{ url_for('api.item_detail', item_id=1) }}">GET /api/v1/items/1</a> — 详情</li>
    <li>POST /api/v1/items — 新建；DELETE /api/v1/items/1 — 删除；<a href="{{ url_for('web.about') }}">/about</a> — 另一个 web 路由</li>
  </ul>
  <h2>当前内存数据</h2>
  <ul>{% for item in items %}<li>#{{ item.id }} {{ item.name }} {% if item.done %}✅ 已完成{% else %}⏳ 待办{% endif %}</li>{% endfor %}</ul>
  <p>POST 示例（PowerShell）：</p>
  <pre>curl.exe -s -X POST http://127.0.0.1:5006/api/v1/items -H "Content-Type: application/json" -d '{"name":"部署练习"}'</pre>
</body></html>
"""

ERROR_PAGE = """
<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>{{ status }} · 出错了</title></head>
<body style="font-family: system-ui; max-width: 640px; margin: 3rem auto; line-height: 1.8;">
  <h1>{{ status }} · 请求失败</h1>
  <p>{{ description }}</p>
  <p>试试访问 <a href="{{ url_for('web.home') }}">首页</a>，或访问不存在的
     <a href="{{ url_for('api.item_detail', item_id=999) }}">/api/v1/items/999</a> 查看 JSON 错误。</p>
</body></html>
"""


@web_bp.get("/")
def home():
    return render_template_string(HOME_PAGE, items=ITEMS)


@web_bp.get("/about")
def about():
    """web 蓝图的第二个路由，用来对比蓝图的路由分组。"""
    return "<p>这是 web 蓝图的 /about 路由，和 /api/v1 下的 JSON 接口互不影响。</p>"


# JSON API：GET 列表/详情、POST 新建、DELETE 删除
@api_bp.get("/items")
def list_items():
    # 可选过滤：/api/v1/items?done=true
    done = request.args.get("done")
    want = None if done is None else done.lower() in {"1", "true", "yes"}
    items = ITEMS if want is None else [item for item in ITEMS if item["done"] is want]
    return jsonify(data=items, count=len(items))


@api_bp.get("/items/<int:item_id>")
def item_detail(item_id):
    return jsonify(data=_find_item(item_id))


@api_bp.post("/items")
def create_item():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("请求体必须是 JSON 对象", 400, "invalid_body")
    name = str(payload.get("name", "")).strip()
    if not 2 <= len(name) <= 50:
        raise ApiError("name 长度需为 2–50 个字符", 422, "validation_error")
    item = {"id": next(_id_seq), "name": name, "done": bool(payload.get("done", False))}
    ITEMS.append(item)
    response = jsonify(data=item)
    response.status_code = 201
    response.headers["Location"] = url_for("api.item_detail", item_id=item["id"])
    return response


@api_bp.delete("/items/<int:item_id>")
def delete_item(item_id):
    ITEMS.remove(_find_item(item_id))
    return "", 204


# 应用工厂：把配置、钩子、错误处理、蓝图都装进应用
def create_app(test_config=None):
    """创建应用；传入 test_config 可覆盖配置（测试常用）。"""
    app = Flask(__name__)
    if test_config:
        app.config.update(test_config)
    app.json.ensure_ascii = False

    # 1) 请求钩子 ---------------------------------------------------------
    @app.before_request
    def start_timer():
        # g 是「请求级别」的命名空间，本次请求内的所有函数共享它。
        g.request_id = uuid.uuid4().hex[:8]
        g.started_at = time.perf_counter()

    @app.after_request
    def add_timing_headers(response):
        elapsed_ms = (time.perf_counter() - g.get("started_at", time.perf_counter())) * 1000
        response.headers["X-Request-Id"] = g.get("request_id", "-")
        response.headers["X-Elapsed-Ms"] = f"{elapsed_ms:.2f}"
        app.logger.info("%s %s -> %s (%.2f ms) id=%s", request.method, request.path,
                        response.status_code, elapsed_ms, g.get("request_id", "-"))
        return response

    # 2) 错误处理 ---------------------------------------------------------
    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return jsonify(error={"code": error.code, "message": error.message, "status": error.status}), error.status

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        status = error.code or 500
        if request.path.startswith("/api/"):
            return jsonify(error={"code": "http_error", "message": error.description, "status": status}), status
        return render_template_string(ERROR_PAGE, status=status, description=error.description), status

    # 3) 注册蓝图 ---------------------------------------------------------
    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)
    return app


if __name__ == "__main__":
    app = create_app()
    print("=" * 56)
    print("Flask 学习示例 06：应用工厂、蓝图与 JSON API")
    print("页面：http://127.0.0.1:5006/  接口：http://127.0.0.1:5006/api/v1/items")
    print("=" * 56)
    app.run(debug=True, port=5006)
