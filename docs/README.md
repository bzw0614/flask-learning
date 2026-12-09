# Flask 学习实验室 · 中文教程

这里是本项目的**教程入口**。项目根目录的 [README.md](../README.md) 负责介绍项目本身与快速启动；`app/` 是一套可直接运行的完整示例；`docs/` 里的章节则按知识点拆解 `app/` 中的真实代码，解释"为什么这样写"。

教程中的文件路径、endpoint、字段名、命令和账号都与当前项目一致。建议先按本文档把项目跑起来，再按章节阅读和动手修改。

## 这套文档怎么用

每一章都采用统一结构：

| 小节 | 用途 |
| --- | --- |
| 本章目标 | 读完这一章应该掌握什么 |
| 核心概念 | 讲清原理和"为什么"，而不是只给结论 |
| 本项目的代码走读 | 对应到真实文件，边读代码边理解 |
| 关键代码片段 | 从项目中提取的代码片段，可简化但保持真实 |
| 动手练习 | 3–5 个练习，只给提示，不直接给答案 |
| 自测问题 | 检查是否真的理解，而不是背下来 |
| 延伸阅读 | 官方文档与权威资料 |

推荐的学习节奏是：**先跑，再读，再改，再测**。

1. 按"运行项目"一节启动应用，用内置账号把登录、写文章、评论、后台、API 都点一遍。
2. 读一章的"核心概念"，再打开"代码走读"里提到的文件，对照着看。
3. 关键代码片段不要复制粘贴，尽量手敲或改写一行再运行，观察报错和结果。
4. 至少完成每章的一个练习，并用 `pytest` 确认没有破坏已有功能。
5. 用"自测问题"检验自己，答不上来的回到对应代码再读一遍。

## 文档目录

| 章节 | 主题 | 主要代码与文件 |
| --- | --- | --- |
| [第 01 章](01-环境搭建与项目结构.md) | 环境搭建与项目结构：conda、依赖、应用工厂、扩展、配置分层、目录职责 | `app/__init__.py`、`app/config.py`、`app/extensions.py`、`wsgi.py` |
| [第 02 章](02-路由与请求响应.md) | 路由与请求响应：URL 规则、转换器、HTTP 方法、`request`、`url_for`、响应与错误处理 | `app/main/routes.py`、`app/blog/routes.py`、`app/errors.py` |
| [第 03 章](03-Jinja2模板.md) | Jinja2 模板：继承、include、宏、过滤器、自动转义、上下文处理器、`current_user` | `app/templates/`、`app/templating.py` |
| [第 04 章](04-表单与CSRF.md) | 表单与 CSRF：Flask-WTF、验证器、错误回显、CSRF 原理、API 为何豁免 | `app/forms.py`、`app/auth/routes.py`、`macros/forms.html` |
| [第 05 章](05-数据库与模型.md) | 数据库与模型：Flask-SQLAlchemy、一对多/多对多、查询、分页、N+1、索引、迁移 | `app/models.py`、`app/queries.py`、`migrations/` |
| [第 06 章](06-用户认证与权限.md) | 用户认证与权限：Flask-Login、密码哈希、注册登录退出、`next` 校验、角色与归属权限 | `app/auth/routes.py`、`app/decorators.py`、`app/models.py` |
| [第 07 章](07-蓝图与应用工厂.md) | 蓝图与应用工厂：业务拆分、endpoint 命名、URL 前缀、工厂与扩展的生命周期 | `app/*/routes.py`、`app/__init__.py` |
| [第 08 章](08-REST-API开发.md) | REST API 开发：资源设计、状态码、分页、Token 认证、统一错误格式 | `app/api/routes.py`、`tests/test_api.py` |
| [第 09 章](09-测试与调试.md) | 测试与调试：pytest 夹具、测试客户端、数据库隔离、覆盖率与调试技巧 | `tests/`、`pyproject.toml` |
| [第 10 章](10-配置日志与错误处理.md) | 配置、日志与错误处理：三套配置、日志轮转、安全响应头、HTML/JSON 错误页 | `app/config.py`、`app/logging_config.py`、`app/errors.py` |
| [第 11 章](11-CLI迁移与部署.md) | CLI、迁移与部署：自定义命令、Flask-Migrate、waitress 启动、上线检查 | `app/cli.py`、`migrations/`、`wsgi.py` |
| [第 12 章](12-练习题与检查清单.md) | 练习题与检查清单：跨章节综合练习、复习题、上线前检查项 | 全项目 |

如果时间有限，优先读 01–06 这六章，它们覆盖路由、模板、表单、数据库、认证这些日常开发的主干；07–12 更偏工程化与进阶主题，可以按需选读。

## 配套的单文件示例

除了完整项目，`lessons/` 里还有 6 个**单文件、可独立运行**的最小示例，适合在阅读某一章之前先建立直觉：

| 示例 | 对应主题 | 端口 |
| --- | --- | --- |
| [`01_hello.py`](../lessons/01_hello.py) | 最小应用、路由与 debug 模式 | 5001 |
| [`02_routing_request.py`](../lessons/02_routing_request.py) | 路由转换器、`request`、`url_for`、错误处理 | 5002 |
| [`03_templates.py`](../lessons/03_templates.py) | Jinja2 继承、宏、过滤器、自动转义 | 5003 |
| [`04_forms_session.py`](../lessons/04_forms_session.py) | Flask-WTF、CSRF、flash、session | 5004 |
| [`05_database.py`](../lessons/05_database.py) | Flask-SQLAlchemy、关系、CRUD | 5005 |
| [`06_blueprint_api.py`](../lessons/06_blueprint_api.py) | 应用工厂、蓝图、JSON API | 5006 |

运行与对照说明见 [lessons/README.md](../lessons/README.md)。

## 14 天学习计划

下表是一份可以直接照着执行的计划。每天留出至少 1–2 小时，其中一半时间读代码，一半时间动手。

| 天 | 章节 | 当天任务 |
| --- | --- | --- |
| 第 1 天 | 01 | 激活环境、安装依赖、运行项目；用三个账号各登录一次，逛一遍主要页面 |
| 第 2 天 | 01 | 读应用工厂、扩展、配置和目录结构；完成 01 的两个练习 |
| 第 3 天 | 02 | 读路由规则、转换器、HTTP 方法；用 `flask routes` 对照项目 URL |
| 第 4 天 | 02 | 读 `request`、`url_for`、响应和错误处理；完成 02 的练习 |
| 第 5 天 | 03 | 读模板继承、include、宏；把 `base.html` 和三个 include 看明白 |
| 第 6 天 | 03 | 读过滤器、自动转义、上下文处理器；完成 03 的练习 |
| 第 7 天 | 04 | 读 FlaskForm、验证器、自定义校验和错误回显；改一个表单验证规则 |
| 第 8 天 | 04 | 读 CSRF 原理与 API 豁免；尝试一次不带 token 的 POST，观察 400 |
| 第 9 天 | 05 | 读五个模型与一对多、多对多关系；用 `flask shell` 查询数据 |
| 第 10 天 | 05 | 读查询、分页、N+1 与迁移；完成 05 的查询和迁移练习 |
| 第 11 天 | 06 | 读 Flask-Login、密码哈希、注册登录退出；测试合法与非法的 `next` |
| 第 12 天 | 06 | 读 `admin_required`、`can_be_edited_by`；用 alice 越权访问后台观察 403 |
| 第 13 天 | 07、08 | 读蓝图拆分与 REST API；用 curl/Postman 调用 `/api/v1/posts` 的读写接口 |
| 第 14 天 | 09–12 | 跑完整测试，读测试夹具、日志、CLI、迁移与部署，完成总复习清单 |

如果第 13、14 天压力太大，可以把 07–12 顺延成"进阶周"，14 天计划先专注 01–06。

## 运行项目

项目使用 conda 环境 `python-learn`（Python 3.13）。在项目根目录打开 PowerShell：

```powershell
conda activate python-learn
python --version
pip install -r requirements-dev.txt
```

如果命令行里找不到 `python`，可以直接使用解释器路径：

```powershell
E:\SoftWare\miniconda3\envs\python-learn\python.exe -m pip install -r requirements-dev.txt
```

复制数据库配置模板，填写自己的 MySQL 连接信息：

```powershell
Copy-Item .env.example .env
# 编辑 .env：DB_HOST、DB_PORT、DB_USER、DB_PASSWORD、DB_NAME
```

在 MySQL 中创建数据库（字符集使用 utf8mb4）：

```sql
CREATE DATABASE flask_learning CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

执行迁移并写入示例数据。`flask init-db` 也可以在空库上完成建表 + 灌数据的快捷操作：

```powershell
flask db upgrade
flask seed
# 或者：flask init-db
flask stats
```

> `.env` 包含数据库密码，已被 `.gitignore` 忽略。当前开发环境的 MySQL 连接和示例数据已经配置完成；全新克隆项目时需要按上面的步骤填写 .env。

启动开发服务器：

```powershell
flask run --debug
```

打开 `http://127.0.0.1:5000`。项目根目录的 `.flaskenv` 已经设置 `FLASK_APP=wsgi:app` 与 `FLASK_DEBUG=1`，所以不需要每次手动加 `--app`。常用辅助命令：

| 命令 | 作用 |
| --- | --- |
| `flask routes` | 查看全部路由与 endpoint |
| `flask shell` | 进入应用上下文 REPL，可直接使用 `db` 和五个模型 |
| `flask seed --force` | 清空并重写示例数据 |
| `flask create-admin` | 交互式创建管理员 |
| `flask db upgrade` | 执行数据库迁移（初始迁移已生成） |
| `pytest` | 运行测试套件 |
| `pytest --cov=app --cov-report=term-missing` | 查看覆盖率 |

当前测试套件共 89 个用例，已在 `python-learn` 环境验证通过。测试使用独立的临时 SQLite 数据库，因此不依赖 MySQL；应用运行和手动验证使用 MySQL。如果控制台中文显示乱码，可先执行 `$env:PYTHONIOENCODING = "utf-8"` 再运行命令。

## 内置账号与路由前缀

| 角色 | 用户名 | 密码 | 说明 |
| --- | --- | --- | --- |
| 管理员 | `admin` | `Admin123!` | 可使用全部前台功能，并进入 `/admin` |
| 普通用户 | `alice` | `User123!` | 写文章、评论、维护资料、调用 API |
| 普通用户 | `bob` | `User123!` | 用于演示越权拦截与资源归属 |

| 前缀 | 蓝图 | 说明 |
| --- | --- | --- |
| `/`、`/about`、`/healthz` | `main` | 首页、学习指南、健康检查 |
| `/blog` | `blog` | 文章列表、详情、增删改、评论 |
| `/auth` | `auth` | 注册、登录、退出、资料、改密 |
| `/admin` | `admin` | 管理后台，需要管理员角色 |
| `/api/v1` | `api` | REST API，写接口使用 Bearer Token |

示例数据包含 3 个用户、4 个分类、14 个标签、10 篇文章（其中 1 篇草稿）和 9 条评论。草稿只有作者本人和管理员可见，适合用来练习权限判断。

## 练习题说明

每章末尾有 3–5 个练习，只给方向与提示，不直接给完整答案。这样安排是因为：能照着抄的答案记不住，自己踩过坑的修改才真正属于你。

做练习时建议：

- 先在项目里搜索相关代码，例如 `grep` 或编辑器的全局搜索，找到最接近的现有实现。
- 每次只改一个点，改完立刻刷新页面或运行 `pytest`，观察行为变化。
- 涉及模型字段的练习要生成迁移，不要只改 `models.py` 就以为表会变。
- 涉及权限的练习，至少用 admin、alice、bob 三个身份各验证一次。
- 练习通常需要改业务代码；如果不想污染当前项目，可以先复制一份 `app/` 或在独立分支上尝试。
- 完成练习后对照该章"自测问题"检查概念是否清楚；如果只会改代码但讲不清原因，建议重读"核心概念"。

练习不要求全部完成。优先完成与当前工作最相关、或最让你困惑的那一个。

## 文档、代码与测试的对应关系

| 学习主题 | 教程章节 | 代码位置 | 相关测试 |
| --- | --- | --- | --- |
| 工厂、配置、扩展 | 01、07 | `app/__init__.py`、`app/config.py`、`app/extensions.py` | `tests/conftest.py` |
| 路由、请求、响应 | 02 | `app/main/routes.py`、`app/blog/routes.py` | `tests/test_main.py`、`tests/test_blog.py` |
| 模板与宏 | 03 | `app/templates/`、`app/templating.py` | 页面渲染相关测试 |
| 表单与 CSRF | 04 | `app/forms.py`、`app/templates/macros/forms.html` | `tests/test_auth.py`、`tests/test_cli_and_security.py` |
| 模型、关系、查询 | 05 | `app/models.py`、`app/queries.py` | `tests/test_blog.py`、`tests/test_api.py` |
| 登录与权限 | 06 | `app/auth/routes.py`、`app/decorators.py` | `tests/test_auth.py`、`tests/test_admin.py` |
| REST API | 08 | `app/api/routes.py` | `tests/test_api.py` |
| 配置、日志、错误 | 10 | `app/config.py`、`app/logging_config.py`、`app/errors.py` | `tests/test_main.py` |
| CLI 与迁移 | 11 | `app/cli.py`、`migrations/` | `tests/test_cli_and_security.py` |

读文档时如果发现代码对不上，以当前项目代码为准，并检查是否在练习中改过文件。教程中的代码片段为了讲解会省略无关部分，但关键的函数名、字段名和逻辑与项目一致。

## 项目边界

需要明确：这是一个用于学习的完整示例，不是生产系统。项目**没有**实现文件上传、邮件发送、缓存、JWT 认证、Docker 部署文件、登录限流、找回密码、二次验证等能力；这些都可以在现有结构上扩展，但文档不会把它们说成已有功能。

项目已有的能力包括：应用工厂与五个蓝图、注册登录与角色权限、文章 CRUD 与 Markdown 安全渲染、评论、分类与标签、搜索筛选与分页、REST API 与 Bearer Token、pytest 测试、Flask-Migrate 迁移、日志与统一错误处理、`/healthz` 健康检查。阅读时可以按这张清单逐一找到对应代码。

## 开始阅读

准备好了就从 [第 01 章 环境搭建与项目结构](01-环境搭建与项目结构.md) 开始。如果项目已经在运行，也可以直接跳到最感兴趣的主题；每章末尾都提供了上一章和下一章的链接，方便顺序学习。

---

文档基于 Flask 3.1.3、Flask-SQLAlchemy 3.1.1、Flask-Migrate 4.1.0、Flask-Login 0.6.3、Flask-WTF 1.3.0，运行于 Python 3.13 的 conda 环境 `python-learn`。
