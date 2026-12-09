"""01 · 最小 Flask 应用：一个路由，一个页面。

学习目标
--------
1. 认识 Flask 应用对象（app）以及「路由 → 视图函数 → 响应」的完整链路。
2. 理解 `@app.route` 如何把 URL 规则绑定到 Python 函数。
3. 学会用内置开发服务器启动应用，并理解 debug 模式的两个作用。

运行命令
--------
    python lessons/01_hello.py
（Windows 下也可以使用完整路径：
  E:\\SoftWare\\miniconda3\\envs\\python-learn\\python.exe lessons\\01_hello.py）

访问地址
--------
    http://127.0.0.1:5001/

关键知识点
----------
- `Flask(__name__)`：`__name__` 告诉 Flask 当前模块所在目录，用来定位模板与静态文件。
- `@app.route("/")`：装饰器把 URL 与视图函数绑定；端点名（endpoint）默认是函数名。
- 视图函数返回字符串时，Flask 自动设置 `Content-Type: text/html; charset=utf-8`。
- `app.run(debug=True, port=5001)`：启动开发服务器，debug 模式提供错误页与自动重载。
- 开发服务器只用于本地学习，生产环境应使用 WSGI 服务器（如项目依赖中的 waitress）。

与主项目的对应文件
------------------
- app/__init__.py      应用工厂 create_app() 的入口
- app/main/routes.py   main 蓝图中最接近本示例的首页路由
- wsgi.py              生产/测试环境加载应用的 WSGI 入口
"""

from flask import Flask

# 1) 创建 Flask 应用对象。
#    第二个参数 __name__ 决定了 app.root_path，Flask 默认会在根目录下找
#    templates/ 与 static/；本示例直接返回字符串，所以不需要这两个目录。
app = Flask(__name__)


# 2) 注册路由：GET 请求访问 "/" 时执行 index 视图函数。
#    methods 缺省为 ["GET"]，同时 Flask 会自动支持 HEAD/OPTIONS。
#    endpoint 缺省是函数名 "index"，可以用 url_for("index") 反向生成 URL。
@app.route("/")
def index():
    """首页视图：返回一段最普通的 HTML 字符串。"""
    return """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>01 · Hello Flask</title>
</head>
<body style="font-family: system-ui; max-width: 640px; margin: 3rem auto; line-height: 1.8;">
  <h1>Hello, Flask!</h1>
  <p>这是本实验室里最小的 Flask 应用：<strong>只有一个路由</strong>。</p>
  <ul>
    <li>请求方法：GET</li>
    <li>请求路径：<code>/</code></li>
    <li>响应类型：<code>text/html</code></li>
    <li>监听端口：<code>5001</code></li>
  </ul>
  <p>试着修改这段 HTML，保存文件后浏览器会自动刷新——
     这就是 debug 模式下的自动重载（reloader）。</p>
</body>
</html>
"""


# 3) 只有「直接运行本文件」时才启动服务器。
#    若被其他代码 import（例如自动化测试），下面的代码不会执行，
#    因此不会意外占用 5001 端口。
if __name__ == "__main__":
    print("=" * 56)
    print("Flask 学习示例 01：最小应用")
    print("访问地址：http://127.0.0.1:5001/")
    print("已注册的路由：")
    for rule in app.url_map.iter_rules():
        # 过滤掉 Flask 自动添加的 static 端点，只展示自己写的路由。
        if rule.endpoint != "static":
            print(f"  {rule.rule:<10} -> {rule.endpoint}")
    print("=" * 56)

    # 4) 启动内置开发服务器。
    #    - debug=True：出现异常时显示交互式调试页，并且修改代码后自动重启。
    #    - 方便学习的同时也意味着不要把调试信息暴露到公网，生产环境必须关闭。
    #    - 注意：调试重载会启动两个进程，控制台里可能看到两条启动日志。
    app.run(debug=True, port=5001)
