# Flask 学习示例（lessons/）

本目录是一组 **单文件、可独立运行** 的最小示例，用来配合主项目 `app/` 逐块学习 Flask。
每个脚本只依赖项目 `requirements.txt` 中已安装的库，不需要额外的模板目录、数据库文件
或任何外部服务，单独复制走一个 `.py` 文件也能运行。

> 这些文件是教学示例，不是真实项目结构。真实的工程组织、认证、测试与部署方案，
> 请查看项目根目录下的 `app/`、`tests/` 以及项目说明。

## 文件与端口

| 顺序 | 脚本 | 主题 | 端口 | 访问地址 |
| --- | --- | --- | --- | --- |
| 1 | [`01_hello.py`](01_hello.py) | 最小应用：一个路由、debug 模式 | 5001 | http://127.0.0.1:5001/ |
| 2 | [`02_routing_request.py`](02_routing_request.py) | 路由转换器、多 HTTP 方法、`request.args/form/json`、`url_for`、`redirect`、`abort`、自定义 404 | 5002 | http://127.0.0.1:5002/ |
| 3 | [`03_templates.py`](03_templates.py) | Jinja2 继承、宏、过滤器、自动转义、context processor（DictLoader，单文件） | 5003 | http://127.0.0.1:5003/ |
| 4 | [`04_forms_session.py`](04_forms_session.py) | Flask-WTF 校验、CSRF、flash、session 计数（内联模板） | 5004 | http://127.0.0.1:5004/ |
| 5 | [`05_database.py`](05_database.py) | Flask-SQLAlchemy + 内存 SQLite：建表、CRUD、关系查询 | 5005 | http://127.0.0.1:5005/ |
| 6 | [`06_blueprint_api.py`](06_blueprint_api.py) | 应用工厂、两个蓝图、JSON API、错误处理、请求钩子 | 5006 | http://127.0.0.1:5006/ |

端口 5001–5006 互不冲突，可以同时启动多个示例对比效果。

## 运行方式

每个脚本都是独立入口，**一次只启动一个示例** 即可。在项目根目录执行：

```powershell
E:\SoftWare\miniconda3\envs\python-learn\python.exe lessons\01_hello.py
```

也可以先激活 conda 环境，再用较短的命令运行：

```powershell
conda activate python-learn
python lessons\01_hello.py
```

启动后浏览器访问上表中对应地址，按 `Ctrl+C` 停止服务器。

## 推荐顺序

1. **`01_hello.py`**：先搞清楚「创建 app → 注册路由 → 启动服务器」的最短路径。
2. **`02_routing_request.py`**：路由匹配规则、请求对象、URL 生成与错误页。
3. **`03_templates.py`**：把 Python 数据安全地渲染成 HTML，理解继承与自动转义。
4. **`04_forms_session.py`**：处理用户输入，理解表单校验、CSRF 和 session。
5. **`05_database.py`**：把数据放进数据库，理解模型、会话与关系查询。
6. **`06_blueprint_api.py`**：用应用工厂 + 蓝图组织应用，写出结构化的 JSON API。

## 与主项目 app/ 的对应关系

| lessons 示例 | 主项目中的对应实现 |
| --- | --- |
| `01_hello.py` | `app/__init__.py` 的 `create_app()`、`app/main/routes.py`、`wsgi.py` |
| `02_routing_request.py` | `app/main/routes.py`、`app/blog/routes.py`、`app/auth/routes.py`、`app/errors.py` |
| `03_templates.py` | `app/templates/`、`app/templating.py`、`app/utils.py`（Markdown 清洗） |
| `04_forms_session.py` | `app/forms.py`、`app/auth/routes.py`、`app/extensions.py`、`app/config.py` |
| `05_database.py` | `app/models.py`、`app/extensions.py`、`app/queries.py`、`app/seed.py` |
| `06_blueprint_api.py` | `app/__init__.py`、`app/*/__init__.py`、`app/api/routes.py`、`app/logging_config.py` |

主项目在这些示例的基础上增加了：配置分环境、Flask-Login 认证、Flask-Migrate 迁移、
Markdown + nh3 内容清洗、分页与搜索、CLI 命令、日志与自动化测试。学完一个示例后，
建议对照阅读表中对应的文件，再运行主项目的测试加深理解。

## 注意事项

- 这些脚本是**教学示例**，为了保持单文件可运行做了简化，不要直接用于生产环境。
- `debug=True` 会暴露调试信息并自动重载，仅限本地学习；生产环境应关闭 debug，
  并使用 WSGI 服务器（项目依赖中已包含 `waitress`）和 `wsgi.py` 入口。
- 端口固定为 5001–5006；如果端口被占用，先停止旧的示例进程。临时实验可以改脚本里的
  端口，但请保持与本文档的约定一致，避免混淆。
- `04` 中的 `SECRET_KEY` 是写死在代码里的开发用密钥。真实项目必须通过环境变量提供
  随机密钥（见 `app/config.py` 中生产配置的检查逻辑）。
- `04` 的 session 本质是**签名 Cookie**：用户可以读取内容但不能篡改，因此不要往里面
  存放密码等敏感信息。
- `05` 使用内存 SQLite，数据随进程结束而消失；debug 自动重载时命令行会重新打印演示
  结果、数据也会重建，这是正常现象。
- `05` 启动时会先跑一遍数据初始化与 CRUD 演示，控制台输出可以当作学习参考。
- `03` 的模板放在 `DictLoader` 字典里，所以本目录**没有** `templates/` 子目录；
  真实项目请使用 `app/templates/`。
- 本目录的脚本彼此独立，也不导入 `app/` 包、不写 `instance/` 或数据库文件；
  修改 `app/` 不会影响这些示例，反之亦然。
- 如果同时启动多个示例，请分别打开各自的访问地址，不要混用端口。

## 语法与依赖检查

在项目根目录执行（`compileall` 只做语法检查，不会启动服务器）：

```powershell
E:\SoftWare\miniconda3\envs\python-learn\python.exe -m compileall -q lessons
```

没有输出、退出码为 0 表示六个脚本都通过语法检查。运行时会生成 `lessons/__pycache__/`，
可以随时删除。

依赖：Flask 3.1、Flask-SQLAlchemy 3.1、Flask-WTF 1.x（见项目根目录 `requirements.txt`）。
