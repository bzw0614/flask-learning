"""03 · Jinja2 模板：继承、宏、过滤器、自动转义、context processor。

学习目标
--------
1. 用 `jinja2.DictLoader` 把模板放进字典，单文件演示模板能力，
   不依赖 `lessons/templates/` 目录（真实项目使用 app/templates/）。
2. 模板继承：base.html 定义页面骨架，子模板用 {% extends %} + {% block %} 填充。
3. 宏（macro）：把可复用的 HTML 片段封装成「模板里的函数」。
4. 过滤器：使用内置过滤器，并通过 @app.template_filter 注册自定义过滤器。
5. 自动转义（autoescape）：.html 模板默认转义变量，避免 XSS；
   只有完全信任的 HTML 才能用 `|safe` 输出。
6. context processor：向所有模板注入公共变量，视图无需逐个传参。

运行命令
--------
    python lessons/03_templates.py

访问地址
--------
    http://127.0.0.1:5003/

关键知识点
----------
- Flask 的 Jinja2 环境按模板名判断是否自动转义，.html 后缀默认开启。
- `render_template("index.html", **context)` 把 Python 数据交给模板渲染。
- 过滤器语法：`{{ value|filter_name(参数) }}`；`|safe` 会关闭转义，谨慎使用。
- context processor 返回 dict，其中的键在任意模板中直接可用。

与主项目的对应文件
------------------
- app/templates/          主项目的模板目录（base.html、macros 等）
- app/templating.py       自定义过滤器、模板全局函数与 context processor
- app/__init__.py         create_app() 中调用 register_template_helpers()
- app/utils.py            markdown_to_html() 返回受信任的 Markup，配合 |safe 使用
"""

from datetime import datetime

import jinja2
from flask import Flask, abort, render_template

app = Flask(__name__)

# ---------------------------------------------------------------------------
# 所有模板都放在这个字典里：键是模板名，值是模板源码。
# 这样可以保持单文件运行，同时完整演示 extends / import / macro。
# ---------------------------------------------------------------------------
TEMPLATES = {
    "base.html": """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>{{ title }} · {{ site_name }}</title>
</head>
<body style="font-family: system-ui; max-width: 780px; margin: 2rem auto; line-height: 1.8;">
  <header>
    <h1>{{ site_name }}</h1>
    <p>{{ tagline }}</p>
    <nav>
      <a href="{{ url_for('index') }}">首页</a>
      {% block nav %}{% endblock %}
    </nav>
  </header>
  <main>{% block content %}{% endblock %}</main>
  <footer style="margin-top: 3rem; color: #666; font-size: .9rem;">
    © {{ current_year }} {{ site_name }} · current_year 来自 context processor
  </footer>
</body>
</html>
""",
    "macros.html": """
{% macro badge(text, tone="info") -%}
  <span style="padding: 2px 8px; border-radius: 999px; font-size: .8rem; background: {{ '#e0f2fe' if tone == 'info' else '#fef3c7' }};">{{ text }}</span>
{%- endmacro %}

{% macro post_link(post) -%}
  <a href="{{ url_for('post_detail', post_id=post.id) }}">{{ post.title }}</a>
{%- endmacro %}
""",
    "index.html": """
{% extends "base.html" %}
{% from "macros.html" import badge, post_link %}

{% block nav %} · <a href="{{ url_for('post_detail', post_id=1) }}">文章详情页（复用同一个 base.html）</a>{% endblock %}

{% block content %}
  <h2>模板继承：index.html extends base.html</h2>
  <p>自动转义 autoescape：{{ dangerous }}（浏览器只显示文本，不会执行脚本）</p>
  <p>只对可信 HTML 使用 |safe：{{ trusted_html|safe }}</p>

  <h3>过滤器</h3>
  <ul>
    <li>自定义 shortdate：{{ created_at|shortdate }}</li>
    <li>自定义 price：{{ 1299|price }}</li>
    <li>内置 truncate：{{ intro|truncate(24) }}</li>
    <li>内置 length：{{ posts|length }} 篇文章</li>
  </ul>

  <h3>for 循环 + 宏</h3>
  <ul>
  {% for post in posts %}
    <li>
      {{ post_link(post) }}
      {{ badge(post.tag, "warn" if post.views > 100 else "info") }}
      <small>浏览 {{ post.views }} 次{% if loop.first %} · 第一条{% endif %}</small>
    </li>
  {% else %}
    <li>暂无文章</li>
  {% endfor %}
  </ul>
  <p>context processor 注入的公共变量：{{ site_name }} / {{ current_year }}</p>
{% endblock %}
""",
    "post.html": """
{% extends "base.html" %}
{% from "macros.html" import badge %}
{% block content %}
  <h2>{{ post.title }} {{ badge(post.tag) }}</h2>
  <p>{{ post.body }}</p>
  <p><a href="{{ url_for('index') }}">← 返回首页</a></p>
{% endblock %}
""",
}

# 把 Jinja2 环境的加载器替换成 DictLoader；此后 render_template() 从字典取模板。
app.jinja_env.loader = jinja2.DictLoader(TEMPLATES)


# ---------------------------------------------------------------------------
# 自定义过滤器：模板中用 {{ value|过滤器名 }} 调用
# ---------------------------------------------------------------------------
@app.template_filter("price")
def price_filter(value):
    """把数字格式化成人民币金额。"""
    return f"￥{value:,.2f}"


@app.template_filter("shortdate")
def shortdate_filter(value):
    """把 datetime 格式化成 YYYY-MM-DD。"""
    return value.strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# context processor：返回值会合并进每个模板的上下文
# ---------------------------------------------------------------------------
@app.context_processor
def inject_layout_vars():
    return {
        "site_name": "Flask 模板示例",
        "tagline": "继承 · 宏 · 过滤器 · 自动转义 · context processor",
        "current_year": datetime.now().year,
    }


# 演示数据：用 dict 模拟从数据库查出来的对象（Jinja2 支持 post.title 这种访问方式）。
POSTS = [
    {"id": 1, "title": "Flask 路由入门", "body": "路由把 URL 映射到视图函数。", "tag": "路由", "views": 128},
    {"id": 2, "title": "Jinja2 模板基础", "body": "模板负责把数据渲染成 HTML。", "tag": "模板", "views": 96},
    {"id": 3, "title": "表单与 CSRF", "body": "表单提交前先校验，并验证 CSRF 令牌。", "tag": "表单", "views": 45},
]


@app.get("/")
def index():
    return render_template(
        "index.html",
        title="模板总览",
        # 模拟不可信的用户输入：autoescape 会把尖括号转义成实体。
        dangerous='<script>alert("XSS")</script>',
        # 模拟服务端明确信任的 HTML：只有它能用 |safe。
        trusted_html="<b>这是服务端生成、明确可信的 HTML</b>",
        created_at=datetime(2026, 1, 1, 9, 30),
        intro="模板把数据渲染成 HTML，而不是在 Python 里拼接 HTML 字符串。",
        posts=POSTS,
    )


@app.get("/post/<int:post_id>")
def post_detail(post_id):
    post = next((item for item in POSTS if item["id"] == post_id), None)
    if post is None:
        abort(404)
    return render_template("post.html", title=post["title"], post=post)


if __name__ == "__main__":
    print("=" * 56)
    print("Flask 学习示例 03：Jinja2 模板")
    print("访问地址：http://127.0.0.1:5003/")
    print("提示：模板源码都写在 lessons/03_templates.py 的 TEMPLATES 字典中")
    print("=" * 56)
    app.run(debug=True, port=5003)
