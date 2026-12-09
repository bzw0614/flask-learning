"""示例数据：让刚启动的项目立刻有内容可看。

flask init-db        # 建表 + 写入示例数据
flask seed           # 只补充示例数据（已有数据时跳过）
flask seed --force   # 清空数据库并重新写入
"""

from datetime import timedelta

from sqlalchemy import func, select

from app.extensions import db
from app.models import Category, Comment, Post, Tag, User
from app.utils import utcnow


def seed_database(force: bool = False) -> dict | None:
    """写入示例数据；已有用户且未指定 force 时返回 None。"""
    if force:
        db.drop_all()
        db.create_all()
    else:
        db.create_all()

    if db.session.scalar(select(func.count()).select_from(User)):
        return None

    # ------------------------------------------------------------------
    # 用户（密码哈希必须通过 set_password 生成）
    # ------------------------------------------------------------------
    admin = User(
        username="admin",
        email="admin@example.com",
        bio="Flask 学习实验室的维护者，喜欢把复杂问题讲简单。",
        role=User.ROLE_ADMIN,
    )
    admin.set_password("Admin123!")

    alice = User(
        username="alice",
        email="alice@example.com",
        bio="后端开发初学者，正在从 Django 转向 Flask。",
    )
    alice.set_password("User123!")

    bob = User(
        username="bob",
        email="bob@example.com",
        bio="喜欢折腾 API 和自动化测试的全栈工程师。",
    )
    bob.set_password("User123!")

    db.session.add_all([admin, alice, bob])
    db.session.flush()

    # ------------------------------------------------------------------
    # 分类
    # ------------------------------------------------------------------
    category_specs = [
        ("Python 基础", "python-basics", "语言基础、虚拟环境与项目工程化。"),
        ("Web 开发", "web-development", "路由、模板、表单、认证与 API 设计。"),
        ("数据库", "database", "SQLAlchemy 模型、关系、查询与迁移。"),
        ("工程实践", "engineering", "测试、配置、日志、部署与代码质量。"),
    ]
    categories = {}
    for name, slug, description in category_specs:
        category = Category(name=name, slug=slug, description=description)
        categories[name] = category
        db.session.add(category)
    db.session.flush()

    # ------------------------------------------------------------------
    # 标签
    # ------------------------------------------------------------------
    tag_names = [
        "Flask",
        "路由",
        "Jinja2",
        "模板",
        "表单",
        "认证",
        "SQLAlchemy",
        "数据库",
        "蓝图",
        "API",
        "测试",
        "部署",
        "迁移",
        "学习路线",
    ]
    tags = {}
    for index, name in enumerate(tag_names, start=1):
        tag = Tag(name=name, slug=f"tag-{index}")
        tags[name] = tag
        db.session.add(tag)
    db.session.flush()

    # ------------------------------------------------------------------
    # 文章
    # ------------------------------------------------------------------
    post_specs = [
        {
            "title": "学习 Flask 的完整路线：从入门到部署",
            "slug": "flask-learning-roadmap",
            "summary": "一份可以直接照着执行的 Flask 学习地图，涵盖路由、模板、数据库、认证、API、测试与部署。",
            "category": "Web 开发",
            "tags": ["Flask", "学习路线"],
            "author": admin,
            "views": 268,
            "days_ago": 0,
            "content": """# 学习 Flask 的完整路线

这个项目把 Flask 的核心知识拆成十个主题，每个主题都有可运行的代码、对应的教程章节和练习题。

## 第 0 步：准备环境

```bash
conda activate python-learn
pip install -r requirements-dev.txt
flask init-db
flask run
```

打开 http://127.0.0.1:5000 就能看到这个页面。默认账号：

| 角色 | 用户名 | 密码 |
| --- | --- | --- |
| 管理员 | admin | Admin123! |
| 普通用户 | alice | User123! |

## 推荐学习顺序

1. **路由与请求**：理解 URL 如何映射到函数，`request` 与 `url_for` 怎么用。
2. **Jinja2 模板**：掌握继承、宏、过滤器和自动转义。
3. **表单与 CSRF**：用 Flask-WTF 完成校验和防跨站请求伪造。
4. **数据库与模型**：用 Flask-SQLAlchemy 设计一对多、多对多关系。
5. **认证与权限**：Flask-Login、密码哈希、角色控制。
6. **蓝图与应用工厂**：把单文件应用拆成可维护的包。
7. **REST API**：资源设计、状态码、分页与 Token 认证。
8. **测试**：用 pytest 写测试夹具，覆盖关键业务路径。
9. **配置、日志与错误处理**：让应用可观测、可运维。
10. **CLI、迁移与部署**：从开发环境平滑走向生产环境。

> 小提示：每读完一章，回到这个项目里找到对应文件，把示例代码改坏再修好，是进步最快的方式。
""",
        },
        {
            "title": "路由与请求：一个 URL 是怎么变成响应的",
            "slug": "routing-and-request",
            "summary": "讲清楚 Flask 路由匹配、HTTP 方法、URL 变量、查询参数、请求对象与响应对象。",
            "category": "Python 基础",
            "tags": ["Flask", "路由"],
            "author": alice,
            "views": 186,
            "days_ago": 1,
            "content": """# 路由与请求

Flask 应用的核心循环可以概括为：**请求进来 → 匹配路由 → 调用视图函数 → 返回响应**。

## 定义路由

```python
from flask import Flask

app = Flask(__name__)

@app.get("/")
def index():
    return "Hello, Flask!"

@app.get("/posts/<int:post_id>")
def post_detail(post_id):
    return f"文章 id = {post_id}"
```

`<int:post_id>` 是转换器，常见的还有 `<string:name>`、`<uuid:id>`、`<path:filepath>`。

## 查看 url_map

执行 `flask routes`，或在 Python 中打印 `app.url_map`，可以直观看到每条规则绑定的 endpoint：

```text
Endpoint           Methods  Rule
-----------------  -------  ------------------------------
main.home          GET      /
blog.detail        GET      /blog/<slug>
api.post_detail    GET      /api/v1/posts/<int:post_id>
```

## 请求对象

- `request.args`：查询参数，例如 `?q=flask&page=2`
- `request.form`：表单字段
- `request.json` / `request.get_json()`：JSON 请求体
- `request.files`：上传的文件
- `request.headers`：请求头

## 为什么用 url_for

不要手写 URL。用 `url_for("blog.detail", slug="hello")` 生成地址，重构路由时不会漏改，而且会自动处理特殊字符和外部链接。

下一章我们把返回值从字符串换成 Jinja2 模板。""",
        },
        {
            "title": "Jinja2 模板：继承、宏和过滤器",
            "slug": "jinja2-templates",
            "summary": "用一个 base.html 统一页面骨架，用宏复用表单控件，并理解自动转义如何防止 XSS。",
            "category": "Web 开发",
            "tags": ["Jinja2", "模板"],
            "author": alice,
            "views": 154,
            "days_ago": 2,
            "content": """# Jinja2 模板

Flask 默认从 `app/templates/` 加载 Jinja2 模板。模板不是简单的字符串拼接，它有一套完整的继承与复用机制。

## 模板继承

`base.html` 定义页面骨架：

```jinja
<!doctype html>
<html lang="zh-CN">
<head><title>{% block title %}首页{% endblock %}</title></head>
<body>
  {% include "components/navbar.html" %}
  {% block content %}{% endblock %}
</body>
</html>
```

子模板只需要覆盖 block：

```jinja
{% extends "base.html" %}
{% block title %}{{ post.title }}{% endblock %}
{% block content %}
  <h1>{{ post.title }}</h1>
{% endblock %}
```

## 过滤器

`{{ post.created_at|datetime }}` 会调用注册过的 `datetime` 过滤器。Flask 允许用 `@app.template_filter` 注册自定义过滤器，例如本项目的 `markdown`、`timeago`。

## 自动转义

Jinja2 默认对 `{{ variable }}` 做 HTML 转义，所以下面的内容是安全的：

```jinja
{{ user_input }}
```

只有在你已经清洗过 HTML 时才使用 `|safe`。本项目对 Markdown 渲染结果用 nh3 清洗后再标记为安全，直接使用 `|safe` 是危险写法。

## 宏

宏就像模板里的函数：

```jinja
{% macro render_field(field) %}
  <label>{{ field.label.text }}</label>
  {{ field(class="input") }}
  {% for error in field.errors %}<p>{{ error }}</p>{% endfor %}
{% endmacro %}
```

本项目的 `app/templates/macros/forms.html` 和 `macros/ui.html` 就使用了这种模式。""",
        },
        {
            "title": "Flask-WTF：表单校验、CSRF 与用户体验",
            "slug": "forms-and-csrf",
            "summary": "从手写表单到 WTForms：字段校验、错误回显、CSRF Token 和文件上传的基本思路。",
            "category": "Web 开发",
            "tags": ["表单", "Flask"],
            "author": bob,
            "views": 132,
            "days_ago": 3,
            "content": """# Flask-WTF 表单

手写表单校验容易遗漏边界情况，而且错误信息散落在路由里。Flask-WTF 把**字段定义、校验规则、错误信息**封装成类。

## 定义表单

```python
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField
from wtforms.validators import DataRequired, Length, Email

class LoginForm(FlaskForm):
    email = StringField("邮箱", validators=[DataRequired(), Email()])
    password = PasswordField("密码", validators=[DataRequired(), Length(min=6)])
```

## 在视图中使用

```python
@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        ...
    return render_template("login.html", form=form)
```

- `GET`：渲染空表单
- `POST` 且校验通过：执行登录逻辑
- `POST` 但校验失败：带着错误信息重新渲染

## CSRF 是什么

CSRF（跨站请求伪造）利用浏览器会自动携带 Cookie 的特点，诱导已登录用户在不知情的情况下提交请求。Flask-WTF 的 `CSRFProtect` 会检查所有 POST/PUT/PATCH/DELETE 请求里的 `csrf_token`。

在模板中调用 `{{ csrf_token() }}` 输出隐藏字段；普通 HTML 表单必须手动加上：

```html
<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
```

API 如果使用 `Authorization: Bearer` 而不是 Cookie，就不需要 CSRF 保护。本项目的 `create_app()` 对 API 蓝图调用了 `csrf.exempt(api_bp)`，这是有意为之而不是漏洞。""",
        },
        {
            "title": "SQLAlchemy 建模：一对多与多对多",
            "slug": "sqlalchemy-relationships",
            "summary": "用 User、Post、Category、Tag、Comment 五个模型讲清关系映射、级联删除与 N+1 查询。",
            "category": "数据库",
            "tags": ["SQLAlchemy", "数据库"],
            "author": admin,
            "views": 211,
            "days_ago": 4,
            "content": """# SQLAlchemy 模型关系

本项目的模型位于 `app/models.py`，覆盖了三种最常见的关系：

1. **一对多**：一个用户有多篇文章 `User.posts` ↔ `Post.author`
2. **一对多**：一个分类下有多篇文章 `Category.posts` ↔ `Post.category`
3. **多对多**：文章和标签通过 `post_tags` 中间表关联

## 声明关系

```python
class User(UserMixin, db.Model):
    posts = db.relationship("Post", back_populates="author")

class Post(db.Model):
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    author = db.relationship("User", back_populates="posts")
    tags = db.relationship("Tag", secondary=post_tags, back_populates="posts")
```

`back_populates` 让两个方向自动同步；`cascade="all, delete-orphan"` 让父对象删除时一并删除子对象。

## 避免 N+1 查询

在循环中访问懒加载关系，会为每篇文章额外查询作者、分类和标签。列表页用 `selectinload` 一次性预加载：

```python
stmt = select(Post).options(
    selectinload(Post.author),
    selectinload(Post.category),
    selectinload(Post.tags),
)
```

## 索引与约束

- `unique=True`：用户名、邮箱、slug 的唯一性
- `index=True`：常用查询字段
- `nullable=False`：数据库层兜底，不只依赖表单校验

模型层是最值得反复阅读的一层，改一个字段之前先确认它影响哪些查询与模板。""",
        },
        {
            "title": "Flask-Login：注册、登录、退出与权限控制",
            "slug": "flask-login-auth",
            "summary": "不要自己管理 session。用 Flask-Login 的 current_user、login_required 和角色字段搭建认证体系。",
            "category": "Web 开发",
            "tags": ["认证", "Flask"],
            "author": bob,
            "views": 198,
            "days_ago": 5,
            "content": """# Flask-Login 认证

认证是所有 Web 应用都绕不开的话题。Flask-Login 负责会话管理，我们只需要提供用户加载逻辑和登录表单。

## 用户模型

```python
from flask_login import UserMixin

class User(UserMixin, db.Model):
    # UserMixin 提供 is_authenticated、get_id() 等属性
    ...
```

`UserMixin` 让 `current_user` 在任何视图、模板中都可以直接使用。

## 登录与退出

```python
from flask_login import login_user, logout_user, current_user

@auth_bp.post("/login")
def login():
    user = ...
    if user and user.check_password(password):
        login_user(user, remember=False)
    return redirect(url_for("main.home"))
```

退出必须用 POST + CSRF，而不是 GET 链接。否则第三方网站可以构造一个图片地址让你的用户被退出。

## 保护视图

```python
@blog_bp.get("/new")
@login_required
def create():
    ...
```

未登录访问时，Flask-Login 会重定向到 `login_manager.login_view`，并通过 `?next=` 记录原地址。**跳转前必须校验 next 只能指向本站**，否则会形成开放重定向漏洞。

本项目在 `app/utils.py` 中提供了 `is_safe_redirect_target()`，登录成功后会先检查再跳转。

## 管理员的额外限制

```python
if not current_user.is_admin:
    abort(403)
```

本项目把这段逻辑封装成 `@admin_required` 装饰器，并在 API 中返回 JSON 格式的 403。""",
        },
        {
            "title": "蓝图与应用工厂：把 Flask 项目拆成可维护的包",
            "slug": "blueprints-and-factory",
            "summary": "为什么单文件 Flask 项目走不远？用蓝图划分业务边界，用工厂函数管理扩展与配置。",
            "category": "工程实践",
            "tags": ["蓝图", "Flask"],
            "author": alice,
            "views": 167,
            "days_ago": 6,
            "content": """# 蓝图与应用工厂

## 单文件应用的问题

```python
app = Flask(__name__)
# 2000 行以后……
```

当项目变大时，单文件会带来：

- 所有路由共享一个命名空间，`endpoint` 容易重名
- 扩展在导入时绑定到唯一应用，测试时很难替换配置
- 无法按业务模块分工

## 蓝图

蓝图是一组路由的集合，有自己的前缀和模板目录：

```python
blog_bp = Blueprint("blog", __name__, url_prefix="/blog")

@blog_bp.get("")
def index():
    ...

app.register_blueprint(blog_bp)
```

`url_for("blog.index")` 中的 `blog.` 就是蓝图名称。

## 应用工厂

```python
def create_app(config_name=None, test_config=None):
    app = Flask(__name__)
    app.config.from_object(config[config_name or "development"])
    db.init_app(app)
    ...
    return app
```

`wsgi.py` 只负责调用工厂：

```python
from app import create_app
app = create_app()
```

好处是测试可以自由创建应用：

```python
app = create_app("testing", {"SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
```

## 循环导入

扩展放在 `app/extensions.py`，模型只导入扩展而不导入应用；蓝图在工厂内部才导入。这个约定能解决绝大多数循环导入问题。

看懂了这一章，你就具备把 Flask 小脚本重构成真实项目的能力。""",
        },
        {
            "title": "设计 RESTful API：资源、状态码和分页",
            "slug": "restful-api-design",
            "summary": "以 /api/v1/posts 为例，讲资源命名、HTTP 方法语义、统一错误格式、Token 认证和分页元数据。",
            "category": "Web 开发",
            "tags": ["API", "Flask"],
            "author": admin,
            "views": 243,
            "days_ago": 7,
            "content": """# RESTful API 设计

Flask 不强制你用 Flask-RESTful 之类的扩展。理解了 HTTP 语义，用原生 `jsonify` 就能写出干净的 API。

## 用名词表示资源

```text
GET    /api/v1/posts          文章列表
GET    /api/v1/posts/1        文章详情
POST   /api/v1/posts          创建文章
PATCH  /api/v1/posts/1        局部更新
DELETE /api/v1/posts/1        删除文章
```

不要在 URL 里写动词：`/getPosts`、`/deletePost` 都不符合 REST 风格。

## 状态码要准确

| 场景 | 状态码 |
| --- | --- |
| 创建成功 | 201 + Location 头 |
| 参数校验失败 | 422 |
| 未认证 | 401 + WWW-Authenticate |
| 无权限 | 403 |
| 资源不存在 | 404 |
| 删除成功 | 204 |

## 统一错误结构

```json
{
  "error": {
    "code": "validation_error",
    "message": "请求数据校验失败",
    "details": {"title": "标题必须是 3–120 个字符的字符串"}
  }
}
```

客户端可以用 `code` 做程序判断，用 `message` 展示给用户，用 `details` 定位字段。

## Token 认证

1. 客户端 `POST /api/v1/auth/login` 提交用户名和密码
2. 服务端返回随机 token
3. 后续请求带上 `Authorization: Bearer <token>`

本项目把 token 存在 `users.api_token` 字段，仅作教学演示。生产系统应使用带过期时间、可撤销的签名 Token（如 JWT）或专门的认证服务，并配合限流。

## 分页

列表接口返回 `data`、`meta`、`links` 三部分，客户端不需要猜总数或下一页地址。完整实现见 `app/api/routes.py`。""",
        },
        {
            "title": "用 pytest 测试 Flask：夹具、客户端与覆盖率",
            "slug": "testing-with-pytest",
            "summary": "测试数据库隔离、登录状态复用、API 断言与关键安全场景，让重构不再靠祈祷。",
            "category": "工程实践",
            "tags": ["测试", "Flask"],
            "author": bob,
            "views": 149,
            "days_ago": 8,
            "content": """# pytest 测试 Flask

测试不是额外工作，而是让你敢于修改代码的安全网。本项目使用 pytest 和 Flask 内置测试客户端。

## 应用与数据库夹具

```python
@pytest.fixture()
def app(tmp_path):
    app = create_app(
        "testing",
        {"SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}"},
    )
    with app.app_context():
        db.create_all()
        seed_test_data()
        yield app
        db.session.remove()
        db.drop_all()
```

每个测试使用独立的临时数据库，测试之间互不影响。

## 客户端与登录辅助

```python
@pytest.fixture()
def client(app):
    return app.test_client()

def login(client, username="alice", password="User123!"):
    return client.post("/auth/login", data={...}, follow_redirects=True)
```

## 断言内容

不要只检查 `status_code == 200`，还要检查：

- 重定向的 `Location`
- 闪存消息与页面关键文本
- 数据库是否真的写入
- 未登录、越权、非法参数是否分别得到正确响应

## 运行

```bash
pytest
pytest --cov=app --cov-report=term-missing
```

测试文件按功能拆分：`test_main.py`、`test_auth.py`、`test_blog.py`、`test_api.py`、`test_admin.py`。先从模仿现有测试写起，再补一个自己的边界场景。""",
        },
        {
            "title": "上线前检查清单：迁移、日志、服务器与备份",
            "slug": "deployment-checklist",
            "summary": "从 flask run 到生产服务器，需要处理哪些配置、数据库迁移、日志和运维问题。",
            "category": "工程实践",
            "tags": ["部署", "迁移"],
            "author": admin,
            "published": False,
            "views": 12,
            "days_ago": 9,
            "content": """# 上线前检查清单（草稿）

这篇是草稿，只有作者和管理员可见。登录后可以在文章右上角看到编辑入口。

## 配置

- [ ] `SECRET_KEY` 使用 32 位以上随机值，通过环境变量注入
- [ ] `FLASK_CONFIG=production`
- [ ] 数据库 URL、日志级别通过环境变量配置
- [ ] 关闭 Debug，设置 HTTPS 与安全 Cookie

## 数据库

- [ ] 用 Flask-Migrate 管理结构变更
- [ ] 上线前执行 `flask db upgrade`
- [ ] 有自动备份与恢复演练
- [ ] 迁移脚本纳入版本控制并经过代码审查

## 应用服务器

开发服务器 `flask run` 不能用于生产。Windows 可用 waitress，Linux 常用 gunicorn + nginx：

```bash
waitress-serve --listen=0.0.0.0:8000 wsgi:app
```

## 日志与监控

- 应用日志写入文件并轮转，或接入集中日志系统
- 配置 `/healthz` 健康检查
- 监控 5xx 比例、响应时间、数据库连接数
- 错误告警要带上 request id，便于定位

## 安全

- 全站 HTTPS，开启 HSTS
- 依赖定期升级并扫描漏洞
- 限制请求体大小、登录尝试频率
- API Token 可过期、可撤销

发布不是终点：可观测性和回滚能力，才是生产环境真正的底气。
""",
        },
    ]

    posts = {}
    for spec in post_specs:
        created = utcnow() - timedelta(days=spec["days_ago"])
        post = Post(
            title=spec["title"],
            slug=spec["slug"],
            summary=spec.get("summary", ""),
            content=spec["content"],
            published=spec.get("published", True),
            views=spec.get("views", 0),
            author=spec["author"],
            category=categories[spec["category"]],
            created_at=created,
            updated_at=created,
        )
        post.tags = [tags[name] for name in spec["tags"]]
        posts[spec["slug"]] = post
        db.session.add(post)
    db.session.flush()

    # ------------------------------------------------------------------
    # 评论
    # ------------------------------------------------------------------
    comment_specs = [
        ("flask-learning-roadmap", alice, "路线很清楚，准备从路由那一章开始刷。", 0),
        ("flask-learning-roadmap", bob, "建议补充一下 Docker 部署，其他都很完整。", 0),
        ("routing-and-request", bob, "url_for 这个点太重要了，之前一直手写 URL 踩过坑。", 1),
        ("jinja2-templates", alice, "宏那一段解决了我在多个表单里复制粘贴的问题。", 2),
        (
            "forms-and-csrf",
            admin,
            "补充一点：API 用 Token 时豁免 CSRF 是合理的，别直接全局关掉。",
            3,
        ),
        (
            "sqlalchemy-relationships",
            bob,
            "selectinload 的对比实验很有用，希望再多讲讲 joinedload。",
            4,
        ),
        ("flask-login-auth", alice, "开放重定向的例子能再展开一下吗？", 5),
        ("restful-api-design", bob, "统一错误结构对前端太友好了，已收藏。", 7),
        ("testing-with-pytest", admin, "测试夹具写得清楚，建议新同学先跑一遍 pytest。", 8),
    ]
    for slug, author, body, days_ago in comment_specs:
        db.session.add(
            Comment(
                post=posts[slug],
                author=author,
                body=body,
                created_at=utcnow() - timedelta(days=days_ago),
            )
        )

    db.session.commit()
    return {
        "users": 3,
        "categories": len(categories),
        "tags": len(tags),
        "posts": len(posts),
        "comments": len(comment_specs),
    }
