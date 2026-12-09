"""02 · 路由与请求对象：转换器、多 HTTP 方法、request、url_for、redirect、abort。

学习目标
--------
1. 掌握常用路由转换器：`<int:user_id>`、默认 `<slug>`（string）、`<path:filepath>`。
2. 让一个路由同时接受 GET 与 POST，并从不同位置读取参数：
   `request.args`（查询串）、`request.form`（表单）、`request.get_json()`（JSON）。
3. 用 `url_for()` 反向生成 URL，避免把地址硬编码在模板里。
4. 理解 `redirect()` 与 `abort()`，并用 `errorhandler` 定制 404/403 错误页。

运行命令
--------
    python lessons/02_routing_request.py

访问地址
--------
    http://127.0.0.1:5002/

关键知识点
----------
- 路由转换器决定 URL 哪一段能匹配，并把字符串转换成 Python 类型。
- `request` 是「请求上下文」代理对象，只能在处理请求期间访问。
- `url_for("端点名", **参数)` 根据 url_map 生成 URL；`redirect()` 返回 302。
- `abort(404/403/...)` 立即中断，并触发对应的错误处理函数。

与主项目的对应文件
------------------
- app/main/routes.py、app/blog/routes.py  路由规则与 URL 参数
- app/auth/routes.py                       redirect + url_for 的登录跳转
- app/errors.py                            统一错误处理与自定义错误页
- app/api/routes.py                        request.get_json() 解析 JSON 请求体
"""

from flask import Flask, abort, jsonify, redirect, render_template_string, request, url_for

app = Flask(__name__)
# JSON 响应中的中文直接输出为 UTF-8，不转义成 \uXXXX，方便调试。
app.json.ensure_ascii = False

INDEX_HTML = """
<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>02 · 路由与请求</title></head>
<body style="font-family: system-ui; max-width: 780px; margin: 2rem auto; line-height: 1.8;">
  <h1>路由与请求对象</h1>
  <p>当前请求：<code>{{ request.method }} {{ request.path }}</code></p>
  <ul>
    <li><a href="{{ url_for('user_profile', user_id=42) }}">/user/42</a> — int 转换器</li>
    <li><a href="{{ url_for('post_detail', slug='flask-notes') }}">/post/flask-notes</a> — 默认 string 转换器</li>
    <li><a href="{{ url_for('read_file', filepath='docs/intro.txt') }}">/files/docs/intro.txt</a> — path 转换器</li>
    <li><a href="{{ url_for('echo', q='hello') }}">/echo?q=hello</a> — args / form / json</li>
    <li><a href="{{ url_for('go_home') }}">/go-home</a> — redirect + url_for</li>
    <li><a href="{{ url_for('secret') }}">/secret</a> — abort(403)</li>
    <li><a href="/no-such-page">/no-such-page</a> — 自定义 404</li>
  </ul>
  <h2>URL 规则（app.url_map）</h2>
  <table border="1" cellpadding="6" style="border-collapse: collapse;">
    <tr><th>规则</th><th>允许的方法</th></tr>
    {% for rule, methods in rules %}<tr><td><code>{{ rule }}</code></td><td>{{ methods }}</td></tr>{% endfor %}
  </table>
</body></html>
"""

ECHO_FORM_HTML = """
<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>02 · echo</title></head>
<body style="font-family: system-ui; max-width: 780px; margin: 2rem auto; line-height: 1.8;">
  <h1>request.args / request.form / request.get_json()</h1>
  <p>查询参数 request.args：{{ request.args }}</p>
  <form method="post" action="{{ url_for('echo') }}?from=form">
    <p>昵称：<input name="nickname" value="flask-lover"></p>
    <p>留言：<textarea name="message" rows="2">你好，Flask！</textarea></p>
    <p><button type="submit">提交 POST 表单</button></p>
  </form>
  <p>JSON 请求体（PowerShell）：<code>curl.exe -s -X POST "http://127.0.0.1:5002/echo?from=json" -H "Content-Type: application/json" -d '{"nickname":"flask"}'</code></p>
  <p><a href="{{ url_for('index') }}">返回首页</a></p>
</body></html>
"""

ECHO_RESULT_HTML = """
<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>02 · echo 结果</title></head>
<body style="font-family: system-ui; max-width: 780px; margin: 2rem auto; line-height: 1.8;">
  <h1>POST 请求已到达 echo 视图</h1>
  <table border="1" cellpadding="6" style="border-collapse: collapse;">
    <tr><th>request.method</th><td>{{ method }}</td></tr>
    <tr><th>request.args</th><td>{{ args }}</td></tr>
    <tr><th>request.form</th><td>{{ form }}</td></tr>
  </table>
  <p><a href="{{ url_for('echo') }}">再来一次</a> · <a href="{{ url_for('index') }}">返回首页</a></p>
</body></html>
"""

ERROR_HTML = """
<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>{{ status }} · {{ title }}</title></head>
<body style="font-family: system-ui; max-width: 640px; margin: 3rem auto; line-height: 1.8;">
  <h1>{{ status }} · {{ title }}</h1>
  <p>{{ message }}</p>
  <p>请求路径：<code>{{ request.path }}</code> · <a href="{{ url_for('index') }}">返回首页</a></p>
</body></html>
"""


# ---------------------------------------------------------------------------
# 首页：用 url_for 生成所有示例链接，并从 app.url_map 读出路由规则
# ---------------------------------------------------------------------------
@app.get("/")
def index():
    rules = [
        (rule.rule, ", ".join(sorted(rule.methods - {"HEAD", "OPTIONS"})))
        for rule in app.url_map.iter_rules()
        if rule.endpoint not in {"static", "index"}
    ]
    return render_template_string(INDEX_HTML, rules=rules)


# ---------------------------------------------------------------------------
# 路由转换器：<转换器:变量名> 决定匹配规则与参数类型
# ---------------------------------------------------------------------------
@app.get("/user/<int:user_id>")
def user_profile(user_id):
    """int：只匹配整数，视图收到的 user_id 已经是 int 类型。"""
    return jsonify(converter="int", user_id=user_id, python_type=type(user_id).__name__)


@app.get("/post/<slug>")
def post_detail(slug):
    """不写转换器时默认为 string：匹配一段不含斜杠的文本。"""
    return jsonify(converter="string（默认）", slug=slug, url=url_for("post_detail", slug=slug))


@app.get("/files/<path:filepath>")
def read_file(filepath):
    """path：允许包含斜杠，因此能匹配多级文件路径。"""
    return jsonify(converter="path", filepath=filepath, url=url_for("read_file", filepath=filepath))


# ---------------------------------------------------------------------------
# 多 HTTP 方法：同一个视图根据 request.method 走不同分支
# ---------------------------------------------------------------------------
@app.route("/echo", methods=["GET", "POST"])
def echo():
    if request.method == "GET":
        return render_template_string(ECHO_FORM_HTML)

    # 根据 Content-Type 判断：JSON 请求体用 get_json()，普通表单用 form。
    # 也可以用 request.json 属性（内容类型不是 JSON 时返回 None）。
    if request.is_json:
        return jsonify(method=request.method, args=request.args.to_dict(), json=request.get_json(silent=True))

    # to_dict() 把 MultiDict 转成普通 dict，便于在模板中展示。
    return render_template_string(
        ECHO_RESULT_HTML,
        method=request.method,
        args=request.args.to_dict(),
        form=request.form.to_dict(),
    )


# ---------------------------------------------------------------------------
# redirect 与 abort
# ---------------------------------------------------------------------------
@app.get("/go-home")
def go_home():
    """redirect 返回 302；目标 URL 由 url_for 生成，路由改动后无需修改。"""
    return redirect(url_for("index"))


@app.get("/secret")
def secret():
    """abort 立即结束请求，把 403 交给下面的 errorhandler 处理。"""
    abort(403, description="这是演示用的受保护页面：当前用户没有权限。")


# ---------------------------------------------------------------------------
# 自定义错误处理：覆盖默认错误页
# ---------------------------------------------------------------------------
@app.errorhandler(404)
def page_not_found(error):
    html = render_template_string(
        ERROR_HTML, status=404, title="页面不存在", message="你访问的地址不存在，请检查 URL。"
    )
    return html, 404


@app.errorhandler(403)
def forbidden(error):
    html = render_template_string(ERROR_HTML, status=403, title="没有权限", message=error.description)
    return html, 403


if __name__ == "__main__":
    print("=" * 56)
    print("Flask 学习示例 02：路由与请求对象")
    print("访问地址：http://127.0.0.1:5002/")
    print("=" * 56)
    app.run(debug=True, port=5002)
