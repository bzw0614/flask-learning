# 第 3 章 Jinja2 模板

视图负责"拿数据"，模板负责"把数据变成 HTML"。Jinja2 不是简单的字符串替换，它有继承、包含、宏、过滤器和自动转义一整套机制。本章沿着本项目 `app/templates/` 的真实结构，把页面复用和安全输出讲清楚。

## 本章目标

- 理解模板继承：`base.html` 定义骨架，子模板只覆盖 block。
- 用 `include` 抽取导航、闪存消息、页脚等重复片段。
- 用宏（macro）封装表单控件、分页、文章卡片。
- 掌握常用过滤器与自定义过滤器的注册方式。
- 理解自动转义和 `Markup` 的关系，知道何时可以输出 HTML。
- 会用上下文处理器和模板全局函数，理解 `current_user`、`csrf_token()` 从哪来。

## 核心概念

### 1. 模板查找与继承

Flask 默认从 `app/templates/` 查找模板。本项目没有给蓝图单独设置模板目录，所有模板统一放在这个目录下，按业务分子目录：`main/`、`blog/`、`auth/`、`admin/`、`components/`、`macros/`、`errors/`。

`base.html` 是继承的根。子模板第一行写 `{% extends "base.html" %}`，然后只覆盖需要变化的 block。本项目 `base.html` 定义了四个 block：`title`、`description`、`content`、`scripts`：

```jinja
{% extends "base.html" %}
{% block title %}文章 · {{ site_name }}{% endblock %}
{% block content %}
  <h1>文章列表</h1>
{% endblock %}
```

子模板不覆盖 `title` 时使用 `site_name`，不覆盖 `description` 时使用 `site_description`。错误页还演示了两级继承：`errors/404.html` 继承 `errors/error.html`，后者再继承 `base.html`；这种分层让错误页也能复用站点框架。

### 2. include：抽取重复片段

`base.html` 用 include 拼出公共区域：

```jinja
{% include "components/navbar.html" %}
{% include "components/flash.html" %}
{% include "components/footer.html" %}
```

include 把另一个模板的渲染结果原样嵌进来，适合导航、页脚、后台标签栏（`admin/_nav.html`）这种不需要复杂参数的片段。和继承的分工可以这样记：**继承解决"页面骨架相同"，include 解决"局部片段复用"**。

### 3. 宏（macro）：模板里的函数

宏用 `{% macro 名字(参数) %}` 定义，用 `{% from "路径" import 名字 %}` 导入。本项目有两组：

- `app/templates/macros/forms.html`：`render_field`、`csrf_field`、`submit_button`。
- `app/templates/macros/ui.html`：`avatar`、`post_card`、`render_pagination`、`empty_state`。

`render_field` 根据字段类型选择控件，并统一渲染标签、说明和错误。下面是简化版，实际文件还处理 `BooleanField` 和 `SelectField`：

```jinja
{% macro render_field(field, placeholder="", rows=8) %}
  <div class="form-field{% if field.errors %} has-error{% endif %}">
    {{ field.label(class="field-label") }}
    {% if field.type == "TextAreaField" %}
      {{ field(class="input textarea", rows=rows, placeholder=placeholder) }}
    {% else %}
      {{ field(class="input", placeholder=placeholder) }}
    {% endif %}
    {% for error in field.errors %}
      <p class="field-error">{{ error }}</p>
    {% endfor %}
  </div>
{% endmacro %}
```

`post_card` 被首页、文章列表、详情页的相关阅读复用；`render_pagination` 封装上一页、页码、下一页。宏让模板更短，也让样式改动能一处生效。

### 4. 过滤器：在输出前加工数据

过滤器用管道符调用。本项目在 `app/templating.py` 注册了五个：

- `datetime`：UTC 转北京时间并格式化，例如 `{{ post.created_at|datetime }}`。
- `date`：只显示日期，例如 `{{ post.created_at|date }}`。
- `timeago`：显示"3 分钟前"，例如 `{{ comment.created_at|timeago }}`。
- `markdown`：Markdown 转安全 HTML，例如 `{{ text|markdown }}`。
- `initials`：取首字符做头像文字，例如 `{{ user.username|initials }}`。

注册方式：

```python
@app.template_filter("date")
def _date_filter(value):
    return format_datetime(value, "%Y-%m-%d")
```

Jinja2 自带过滤器也常用：`|length` 取长度，`|default("暂无")` 给默认值，`|trim` 去空白。项目里 `{{ post.comments|length }}` 统计评论数，`{{ author.bio or "这位作者还没有填写简介。" }}` 用 `or` 兜底。

### 5. 自动转义与 `Markup`：安全输出的边界

Jinja2 默认对 `.html` 模板里的 `{{ 变量 }}` 做 HTML 转义。用户评论写 `<script>alert(1)</script>`，页面显示的是文本而不是可执行脚本，这是 XSS 防护的第一层。

文章正文必须渲染 Markdown 才能显示标题、列表和代码块，所以 `app/utils.py` 的 `markdown_to_html()` 做了三件事：Markdown 转 HTML、`nh3.clean()` 清洗、用 `Markup` 标记为安全。`Post.content_html` 返回这个对象，模板里直接输出：

```jinja
<div class="article-body">
  {{ post.content_html }}
</div>
```

红线：**只有经过清洗的可信 HTML 才能用 `Markup` 或 `|safe`，用户输入永远不要直接交给 `|safe`。** 项目测试用 `<script>`、`onerror`、`javascript:` 三种载荷验证了清洗效果。

### 6. 上下文处理器与模板全局函数

`site_name`、`site_description`、`current_year` 能直接使用，是因为 `app/templating.py` 注册了上下文处理器（下面只列两个字段）：

```python
@app.context_processor
def inject_layout_vars():
    return {
        "site_name": app.config["SITE_NAME"],
        "current_year": datetime.now().year,
    }
```

返回的字典会合并进每个模板上下文，适合放"全站都要用"的变量。此外还有三个模板全局函数，用来生成链接：

- `page_url(page)`：保留当前查询参数，只改 `page`，用于翻页。
- `query_url(**overrides)`：复制查询参数并覆盖指定项，同时清除 `page`；传 `None` 或空字符串会删除该参数。
- `nav_active(prefix)`：判断当前 endpoint 是否以某前缀开头，返回 `is-active` 样式类。

它们依赖 `request.args`、`request.view_args`，只能在请求期间调用，不能在应用启动时预计算。

### 7. 模板里的 `current_user` 与 `csrf_token`

这两个名字没有出现在任何 `render_template()` 参数里：

- `current_user` 由 Flask-Login 注入。未登录时是匿名用户，`is_authenticated` 为 `False`；登录后是 `User` 实例，可访问 `username`、`is_admin`、`avatar_initial`。
- `csrf_token()` 由 Flask-WTF 注入，返回当前会话的 CSRF token；`form.hidden_tag()` 会自动渲染隐藏字段，手写 `<form>` 时要自己加。

`request`、`url_for`、`get_flashed_messages()` 也是 Flask 默认提供的模板能力，不需要额外导入。

## 本项目的代码走读

### `base.html` 与 `components/`

`base.html` 定义四个 block 和三个 include 的位置；CSS、JS 通过 `url_for("static", filename=...)` 引入；主题切换脚本放在 `<head>`，避免刷新时闪白。

`components/navbar.html` 根据 `current_user` 决定显示内容：未登录显示"登录 / 免费注册"；登录后显示写文章入口、用户菜单、个人资料、修改密码、退出登录；管理员额外显示"管理后台"。退出登录是 POST 表单，里面手动放了 CSRF 隐藏字段。

### `blog/list.html`：宏、过滤器与筛选链接

列表页从 `macros/ui.html` 导入 `post_card`、`avatar`、`render_pagination`、`empty_state`，然后循环渲染卡片、生成分页、用 `query_url(...)` 生成保留筛选条件的排序和清除链接、用 `{% else %}` 处理空列表、根据 `active_category` 等变量显示当前筛选状态。

### `blog/detail.html`：Markdown 输出与评论

详情页把 `post.content_html` 直接输出；评论用 `{{ comment.body }}` 输出，享受自动转义。评论表单用 `{{ form.hidden_tag() }}` 加 `render_field(form.body)`。未登录时页面渲染登录提示，而不是评论框。

### 宏文件

`macros/forms.html` 处理布尔字段、下拉框、文本域和普通输入框的差异，并统一显示 `field.errors`；`macros/ui.html` 处理头像颜色、文章卡片、分页和空状态。读模板时先看宏，再看页面，效率会高很多。

## 关键代码片段

最小的子模板结构：

```jinja
{% extends "base.html" %}
{% from "macros/ui.html" import post_card %}

{% block title %}文章 · {{ site_name }}{% endblock %}

{% block content %}
  {% for post in posts %}
    {{ post_card(post) }}
  {% else %}
    <p>暂时没有文章。</p>
  {% endfor %}
{% endblock %}
```

手写表单必须自己带 CSRF 隐藏字段：

```html
<form method="post" action="{{ url_for('auth.logout') }}">
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
  <button type="submit">退出登录</button>
</form>
```

用 FlaskForm 时交给 `hidden_tag()`，它会输出 CSRF token 和其他隐藏字段：

```jinja
<form method="post" novalidate>
  {{ form.hidden_tag() }}
  {{ render_field(form.email) }}
  {{ render_field(form.bio, rows=4) }}
</form>
```

## 动手练习

1. **给详情页加"上一篇 / 下一篇"。** 在 `blog/detail.html` 显示相邻文章标题并链接。提示：先在视图中查询相邻文章并传入模板，想清楚"相邻"按创建时间还是按 id。
2. **改造 `render_field`。** 让必填字段的标签后显示星号。提示：WTForms 字段有 `flags.required` 属性；只改宏，不碰视图。
3. **新增 `readtime` 过滤器。** 把阅读分钟数格式化成"约 3 分钟"。提示：仿照 `app/templating.py` 已有的过滤器注册；注意它和模型属性 `Post.reading_minutes` 的区别。
4. **验证自动转义。** 登录后发一条包含 `<b>粗体</b>` 的评论，观察页面显示。提示：评论模板没有使用 `|safe`；再对比文章正文的 Markdown 渲染路径。

## 自测问题

1. `{% extends %}` 和 `{% include %}` 分别解决什么问题？能互相替代吗？
2. `render_field` 为什么能同时处理输入框、文本域和复选框？
3. `{{ post.created_at|datetime }}` 的调用链是什么？过滤器注册在哪个文件？
4. 为什么 `{{ post.content_html }}` 不需要 `|safe`，而 `{{ user_input }}` 绝不能用 `|safe`？
5. `site_name` 和 `current_user` 分别是怎么进入模板上下文的？

## 延伸阅读

- [Jinja2：模板设计者视角](https://jinja.palletsprojects.com/en/stable/templates/)
- [Jinja2：内置过滤器](https://jinja.palletsprojects.com/en/stable/templates/#builtin-filters)
- [Flask：模板渲染](https://flask.palletsprojects.com/en/stable/quickstart/#rendering-templates)
- [Flask：上下文处理器](https://flask.palletsprojects.com/en/stable/appcontext/#context-processors)
- [Flask-Login：模板中的 current_user](https://flask-login.readthedocs.io/en/latest/#flask_login.current_user)

---

**上一章**：[02 路由与请求响应](02-路由与请求响应.md)　|　**下一章**：[04 表单与 CSRF](04-表单与CSRF.md)
