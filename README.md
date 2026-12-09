# Flask 学习实验室

一个**可以真实运行、可以随意改坏、可以自动测试**的 Flask 全栈学习项目。  
目标不是再写一个 “Hello World”，而是用一套完整代码把 Flask 的核心知识点串起来：路由、Jinja2 模板、表单与 CSRF、SQLAlchemy 建模、Flask-Login 认证、蓝图、应用工厂、REST API、pytest 测试、数据库迁移与生产部署。

![首页截图](docs/screenshots/home.png)

## 为什么用这个项目学 Flask

- **知识点都有真实落点**：每个概念都能在 `app/` 里找到对应实现，而不是孤立的小脚本。
- **工程结构完整**：应用工厂、配置分层、蓝图拆分、扩展初始化、CLI 命令、日志与错误处理一应俱全。
- **可以动手验证**：登录、发文章、评论、管理后台、调用 API，所有功能真实可用。
- **测试保护重构**：`tests/` 下有 89 个左右 pytest 测试，改代码后能立刻知道有没有破坏功能。
- **中文教程配套**：`docs/` 有十章详细讲解、练习题与学习检查清单，`lessons/` 有可独立运行的最小示例。

## 功能一览

| 模块 | 已经实现的能力 | 对应学习点 |
| --- | --- | --- |
| 首页 / 文章 | 首页精选、文章列表、搜索、分类、标签、排序、分页 | 路由、查询参数、Jinja2、SQLAlchemy 查询 |
| 博客 | Markdown 文章、文章详情、作者信息、相关文章、浏览计数 | 模板继承、Markdown 渲染、XSS 清洗、模型关系 |
| 评论 | 登录后评论、评论列表、表单校验 | Flask-WTF、CSRF、关联模型 |
| 用户 | 注册、登录、记住我、退出、个人资料、修改密码 | Flask-Login、密码哈希、Session、开放重定向防护 |
| 权限 | 普通用户 / 管理员、文章归属校验、后台权限装饰器 | 角色控制、`@login_required`、403 处理 |
| 管理后台 | 仪表盘、用户角色、文章发布/删除、分类与标签 CRUD | 蓝图、分页、聚合查询、后台表单 |
| REST API | Token 登录、文章 REST CRUD、分页、筛选、统一错误格式 | JSON API、HTTP 状态码、Bearer Token |
| 工程能力 | 应用工厂、配置、日志、错误页、CLI、Flask-Migrate、健康检查 | 可维护性与可运维性 |
| 质量保障 | pytest 夹具、临时数据库隔离、API 测试、覆盖率 | 测试驱动地理解 Flask |

## 快速开始

### 1. 环境

项目使用 conda 的 `python-learn` 环境，Python 3.13：

```powershell
conda activate python-learn
python --version
```

### 2. 安装依赖

```powershell
pip install -r requirements-dev.txt
```

如果只想运行、不跑测试，可安装 `requirements.txt`。

### 3. 配置并初始化 MySQL

项目默认使用 **MySQL 8**，通过 PyMySQL 驱动连接。先复制环境变量模板并填写数据库连接信息：

```powershell
Copy-Item .env.example .env
# 编辑 .env：DB_HOST、DB_PORT、DB_USER、DB_PASSWORD、DB_NAME
```

确保目标数据库已经创建（字符集必须支持中文）：

```sql
CREATE DATABASE flask_learning CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

然后初始化表结构与示例数据：

```powershell
flask db upgrade
flask seed
flask stats
```

也可以使用快捷命令 `flask init-db`：它会建表、写入示例数据，并把数据库标记到最新迁移版本。

> `.env` 含有数据库密码，已被 `.gitignore` 忽略，不要提交到 Git。当前开发环境的 `.env` 与 MySQL 数据库已经配置完成。

### 4. 启动开发服务器

```powershell
flask run --debug
```

浏览器打开 <http://127.0.0.1:5000>。

### 5. 登录体验

| 角色 | 用户名 | 密码 | 能做什么 |
| --- | --- | --- | --- |
| 管理员 | `admin` | `Admin123!` | 全部功能 + 管理后台 |
| 普通用户 | `alice` | `User123!` | 写文章、评论、调用自己的 API |
| 普通用户 | `bob` | `User123!` | 同上，用于测试越权场景 |

> 这些密码仅用于本地学习项目，请勿在真实环境使用。

## 学习路线

| 章节 | 主题 | 教程 | 重点代码 |
| --- | --- | --- | --- |
| 00 | 文档总览与 14 天计划 | [docs/README.md](docs/README.md) | — |
| 01 | 环境搭建与项目结构 | [01-环境搭建与项目结构.md](docs/01-环境搭建与项目结构.md) | `app/__init__.py`、`app/config.py` |
| 02 | 路由与请求响应 | [02-路由与请求响应.md](docs/02-路由与请求响应.md) | `app/blog/routes.py`、`app/main/routes.py` |
| 03 | Jinja2 模板 | [03-Jinja2模板.md](docs/03-Jinja2模板.md) | `app/templates/`、`app/templating.py` |
| 04 | 表单与 CSRF | [04-表单与CSRF.md](docs/04-表单与CSRF.md) | `app/forms.py`、`app/templates/macros/forms.html` |
| 05 | 数据库与模型 | [05-数据库与模型.md](docs/05-数据库与模型.md) | `app/models.py`、`app/queries.py` |
| 06 | 认证与权限 | [06-用户认证与权限.md](docs/06-用户认证与权限.md) | `app/auth/routes.py`、`app/decorators.py` |
| 07 | 蓝图与应用工厂 | [07-蓝图与应用工厂.md](docs/07-蓝图与应用工厂.md) | `app/__init__.py`、各蓝图 |
| 08 | REST API 开发 | [08-REST-API开发.md](docs/08-REST-API开发.md) | `app/api/routes.py` |
| 09 | 测试与调试 | [09-测试与调试.md](docs/09-测试与调试.md) | `tests/`、`pyproject.toml` |
| 10 | 配置、日志与错误处理 | [10-配置日志与错误处理.md](docs/10-配置日志与错误处理.md) | `app/logging_config.py`、`app/errors.py` |
| 11 | CLI、迁移与部署 | [11-CLI迁移与部署.md](docs/11-CLI迁移与部署.md) | `app/cli.py`、`migrations/`、`wsgi.py` |
| 12 | 练习题与检查清单 | [12-练习题与检查清单.md](docs/12-练习题与检查清单.md) | 全部 |

建议顺序：先跑通项目 → 按章节读文档和代码 → 完成每章练习 → 在 `tests/` 里补一个自己的测试。

## 项目结构

```text
flask-learning/
├── app/
│   ├── __init__.py          # 应用工厂：配置、扩展、蓝图、错误处理、Shell 上下文
│   ├── config.py            # 开发 / 测试 / 生产配置
│   ├── extensions.py        # db、migrate、login_manager、csrf
│   ├── models.py            # User / Category / Tag / Post / Comment
│   ├── forms.py             # Flask-WTF 表单与校验器
│   ├── queries.py           # selectinload 预加载与聚合统计
│   ├── utils.py             # slug、时间、Markdown 清洗、安全跳转
│   ├── templating.py        # 模板过滤器与全局函数
│   ├── errors.py            # HTML / JSON 双形态错误处理
│   ├── logging_config.py    # 日志轮转、请求日志、安全响应头
│   ├── cli.py               # init-db / seed / create-admin / stats
│   ├── seed.py              # 示例数据与教程文章
│   ├── main/ auth/ blog/ admin/ api/   # 五个业务蓝图
│   ├── templates/           # Jinja2 模板（含宏与组件）
│   └── static/              # 纯手写 CSS / JS / favicon
├── docs/                    # 十章中文教程 + 练习题 + 截图
├── lessons/                 # 可独立运行的最小示例（01-06）
├── migrations/              # Flask-Migrate / Alembic 迁移
├── tests/                   # pytest 测试套件
├── instance/                # 应用日志等本地文件（数据库在 MySQL，已 gitignore）
├── .env.example             # MySQL 连接与密钥模板（真正的 .env 不提交）
├── wsgi.py                  # WSGI 入口
├── requirements.txt         # 运行依赖
├── requirements-dev.txt     # 开发依赖（pytest、ruff）
└── pyproject.toml           # pytest / coverage / ruff 配置
```

## 六个可独立运行的最小示例

如果主项目信息量太大，可以先从 `lessons/` 里的单文件示例开始。每个脚本只依赖已安装的库，单独启动、互不影响：

| 示例 | 内容 | 端口 |
| --- | --- | --- |
| [lessons/01_hello.py](lessons/01_hello.py) | 最小应用：一个路由与 debug 模式 | 5001 |
| [lessons/02_routing_request.py](lessons/02_routing_request.py) | 路由转换器、请求对象、url_for、redirect、abort | 5002 |
| [lessons/03_templates.py](lessons/03_templates.py) | Jinja2 继承、宏、过滤器、自动转义 | 5003 |
| [lessons/04_forms_session.py](lessons/04_forms_session.py) | Flask-WTF 校验、CSRF、flash、session | 5004 |
| [lessons/05_database.py](lessons/05_database.py) | Flask-SQLAlchemy、模型关系、CRUD | 5005 |
| [lessons/06_blueprint_api.py](lessons/06_blueprint_api.py) | 应用工厂、蓝图、JSON API、错误处理 | 5006 |

运行方式见 [lessons/README.md](lessons/README.md)。建议顺序：先看 `01`，再读主项目的 `app/`，最后回到 `06` 对照蓝图与 API 结构。

## 常用命令

| 命令 | 作用 |
| --- | --- |
| `flask run --debug` | 启动开发服务器（自动重载 + 调试器） |
| `flask routes` | 列出所有路由与 endpoint |
| `flask init-db` | 建表 + 示例数据 + 标记迁移版本 |
| `flask init-db --reset` | 删表重建（会丢失数据） |
| `flask seed --force` | 重置示例数据 |
| `flask create-admin` | 交互式创建管理员 |
| `flask stats` | 查看数据统计 |
| `flask shell` | 已注入 db 与模型的 REPL |
| `flask db migrate -m "说明"` | 根据模型变化生成迁移 |
| `flask db upgrade` | 执行迁移 |
| `pytest -q` | 运行全部测试 |
| `pytest --cov=app --cov-report=term-missing` | 测试覆盖率 |
| `ruff check app tests` | 代码静态检查 |
| `python -m compileall app` | 快速检查语法 |

## pytest 测试

```powershell
pytest -q
pytest --cov=app --cov-report=term-missing
```

测试覆盖的主要场景：

- 首页、关于、健康检查、404/405 页面与安全响应头
- 注册、登录、邮箱登录、退出、资料修改、修改密码、开放重定向防护
- 文章列表、搜索、分类/标签/作者筛选、分页、Markdown XSS 清洗
- 文章创建/编辑/删除的登录与归属权限
- 评论权限、表单校验与评论入库
- API 分页、筛选、Token 认证、CRUD、错误结构
- 管理后台权限、用户角色、文章发布、分类与标签 CRUD
- CLI 命令与 CSRF 豁免策略

测试使用临时 SQLite 文件，每个测试独立建库、互不影响，因此跑测试不需要连接 MySQL。应用本身使用 MySQL，已通过实际启动后的页面、表单登录、API CRUD 和中文读写验证。

## 玩转 REST API

先登录获取 Token：

```powershell
$body = @{ identifier = "alice"; password = "User123!" } | ConvertTo-Json
$login = Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:5000/api/v1/auth/login" `
  -ContentType "application/json" -Body $body
$token = $login.token
$headers = @{ Authorization = "Bearer $token" }
```

读取当前用户、列出文章、创建文章：

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/v1/me" -Headers $headers

Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/v1/posts?per_page=3&page=1"

$post = @{
  title = "通过 API 创建的文章"
  content = "# API 练习`n`n这是一篇通过 REST API 创建的文章。"
  tags = @("API", "Flask")
  published = $true
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:5000/api/v1/posts" `
  -Headers $headers -ContentType "application/json" -Body $post
```

API 错误统一返回：

```json
{
  "error": {
    "code": "validation_error",
    "message": "请求数据校验失败",
    "status": 422,
    "details": {"title": "标题必须是 3–120 个字符的字符串"}
  }
}
```

完整说明见 [docs/08-REST-API开发.md](docs/08-REST-API开发.md)。

## 学习建议：改坏，再修好

1. 把 `POSTS_PER_PAGE` 改成 2，观察分页与“上一页/下一页”的变化。
2. 给 `Post` 增加一个 `is_featured` 字段，走一遍模型修改 → `flask db migrate` → `flask db upgrade` 的流程。
3. 尝试不登录直接 POST 评论，看看 Flask-Login 如何重定向、`next` 如何保留。
4. 故意在文章正文写 `<script>alert(1)</script>`，确认 Markdown 渲染后脚本被 nh3 清除。
5. 给 `/api/v1/posts` 增加 `author` 过滤参数，并补一个 API 测试。
6. 把 `flask run` 换成 waitress 启动，观察生产服务器与开发服务器的差异。

## 技术栈

| 组件 | 版本 | 用途 |
| --- | --- | --- |
| Python | 3.13 | 运行环境（python-learn conda 环境） |
| MySQL | 8.0 | 主数据库 |
| PyMySQL | 1.2 | MySQL 驱动 |
| Flask | 3.1.3 | Web 框架 |
| Flask-SQLAlchemy | 3.1.1 | ORM 集成 |
| Flask-Migrate | 4.1.0 | 数据库迁移 |
| Flask-Login | 0.6.3 | 登录态管理 |
| Flask-WTF | 1.3.0 | 表单与 CSRF |
| SQLAlchemy | 2.x | 数据库工具包 |
| Markdown + nh3 | 3.11 / 0.3 | Markdown 渲染与 HTML 清洗 |
| pytest + pytest-cov | 9.x / 7.x | 自动化测试与覆盖率 |
| waitress | 3.0 | Windows 友好的生产 WSGI 服务器 |

## 常见问题

**启动后提示 `no such table`？**  
检查 `.env` 中的 MySQL 连接是否正确，然后执行 `flask db upgrade`（或 `flask init-db`）。远程数据库还需要确认网络白名单和 `DB_PORT`。

**修改模型后数据库没变化？**  
开发阶段可 `flask init-db --reset`；规范做法是生成并执行迁移：`flask db migrate -m "..."`、`flask db upgrade`。

**端口 5000 被占用？**  
`flask run --port 5001`。

**API 返回 401？**  
确认请求头是 `Authorization: Bearer <token>`，Token 通过 `/api/v1/auth/login` 获取；不要用浏览器 Session 调用需要 Token 的写接口。

**如何完全重置数据？**  
停止服务器，执行 `flask init-db --reset`；它会删除并重建当前 `DB_*` 配置指向的 MySQL 数据库中的表。操作前请确认连的是学习库而不是正式库。

**如何备份 MySQL 数据？**<br>
使用 `mysqldump -h <host> -P <port> -u <user> -p <db_name> > backup.sql`，恢复时使用 `mysql ... < backup.sql`。备份前先确认目标库，避免覆盖正式数据。

**忘记管理员密码？**  
`flask shell` 中执行：

```python
from app.models import User
user = User.query.filter_by(username="admin").first()
user.set_password("新密码")
db.session.commit()
```

## 说明

- 本项目用于学习和本地演示，安全配置（Token 过期、限流、备份、密钥管理）在真实生产环境中需要进一步加强。
- 数据库里已有示例文章，可以直接体验，也可以清空后自己写。
- 更详细的每章讲解、练习题与自查清单，从 [docs/README.md](docs/README.md) 开始。

---

如果这个项目帮你理清了 Flask 的知识结构，下一步就是：**动手写一个属于你自己的 Flask 应用。**
