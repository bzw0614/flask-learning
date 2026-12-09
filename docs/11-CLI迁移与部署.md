# 第 11 章 CLI、迁移与部署

最后一章把应用从"开发机上能跑"推进到"服务器上能维护"。三件事缺一不可：用 Flask CLI 把初始化、造数据、建管理员这类重复劳动自动化；用 Flask-Migrate 把数据库结构变化记录成可审阅、可回滚的迁移脚本；用 waitress 这类 WSGI 服务器替代 `flask run`，让应用在 Windows 上稳定对外服务。本章的每个命令都在本项目环境里实际执行过。

## 本章目标

- 理解 Flask CLI 如何发现应用，以及 `.flaskenv`、`FLASK_APP` 在其中的作用。
- 能读懂并仿写 `@app.cli.command()` 自定义命令，知道 `@with_appcontext` 为什么必要。
- 掌握 `init-db`、`seed`、`create-admin`、`stats` 四个命令的行为和参数。
- 说清 `init-db` 里"建表 + stamp 迁移版本"的用意，避免两种建库方式打架。
- 独立完成一次迁移流程：改模型、生成脚本、审查、`upgrade`、验证。
- 会用 waitress 启动生产服务器，并用 PowerShell 验证健康检查；能列出上线前必须检查的环境变量、数据备份和运维事项。

## 核心概念

### 1. Flask CLI 如何找到应用

在项目根目录执行 `flask --help` 能看到命令列表。Flask 需要知道"应用在哪"，来源有三类：命令行 `--app wsgi:app`；环境变量 `FLASK_APP=wsgi:app`；当前目录存在 `wsgi.py` 或 `app.py` 时自动发现。本项目在 `.flaskenv` 里写好了 `FLASK_APP=wsgi:app` 和 `FLASK_DEBUG=1`，它由 Flask CLI 自动读取（依赖 python-dotenv），只影响 `flask` 命令，不影响 `waitress-serve wsgi:app`，生产环境也不会读它。

### 2. 自定义命令的结构

所有命令集中在 `app/cli.py`，由 `register_cli(app)` 注册。一个命令的最小结构：

```python
@app.cli.command("stats")
@with_appcontext
def stats():
    ...
```

- `@app.cli.command("stats")` 注册命令，`@click.option(...)` 声明参数，`@with_appcontext` 在执行前压入应用上下文（否则 `db.session`、`current_app` 不可用），`click.secho()`/`click.echo()` 输出，`raise click.ClickException("...")` 以非零退出码结束。

命令函数里才导入模型或种子模块，避免应用启动阶段加载整条依赖链，这也是工厂模式的一贯做法。

### 3. 本项目的四个命令

| 命令 | 参数 | 作用 | 实测输出 |
| --- | --- | --- | --- |
| `flask init-db` | `--reset` 先删所有表；`--no-seed` 只建表 | 建表 + 标记迁移版本 + 写示例数据 | "数据表已创建。"、"示例数据写入完成：3 个用户、10 篇文章、9 条评论。" |
| `flask seed` | `--force` 清空重建 | 补写示例数据；已有用户时默认跳过 | 已有数据时提示"数据库中已有数据，未执行写入。" |
| `flask create-admin` | 交互输入用户名、邮箱、密码 | 创建管理员，校验重名、邮箱与密码长度 | "管理员 xxx 创建成功。" |
| `flask stats` | 无 | 打印用户、已发布文章、草稿、评论数量及浏览量前 5 的文章 | "用户：3    已发布文章：10    草稿：1"、"评论：9" |

`flask --help` 里还能看到 Flask 自带命令：`run`、`shell`、`routes`、`db`。`flask db` 是 Flask-Migrate 注入的子命令组。

### 4. `init-db` 与迁移的衔接：为什么要 stamp

`db.create_all()` 直接按模型建表，**不会**写 Alembic 的版本表 `alembic_version`。如果先用 `init-db` 建库、再执行 `flask db upgrade`，Alembic 会认为数据库是空的，试图重新建表，报 "table already exists"。`app/cli.py` 里的 `_stamp_migrations()` 解决这个问题：

```python
def _stamp_migrations():
    try:
        from flask_migrate import stamp
        stamp()
    except Exception as exc:
        click.secho(f"提示：未能标记迁移版本（{exc}）。可手动执行 flask db stamp head。", fg="yellow")
```

`init-db` 在 `create_all()` 之后调用它，`seed --force` 在重建后也会调用。这样"快速建库"和"迁移建库"两条路线能在版本表上对齐。旧数据库如果没有 `alembic_version`，手动执行一次 `flask db stamp head` 即可。

### 5. Flask-Migrate / Alembic 工作流

`migrations/` 目录由 `flask db init` 生成，本项目已完成，不需要再执行 init。关键文件：`alembic.ini` 管日志与配置，`env.py` 按 Flask-SQLAlchemy 3 的 `db.engine` 连接应用与数据库，`script.py.mako` 是脚本模板，`versions/b5f78319e009_initial_schema.py` 是初始迁移（创建 6 张表及索引）。

实测状态：

```text
$ flask db history
<base> -> b5f78319e009 (head), initial schema

$ flask db current
b5f78319e009 (head)

$ flask db check
No new upgrade operations detected.
```

日常改表流程：

```powershell
# 1. 修改 app/models.py，2. 生成迁移（先 review！）
& 'E:\SoftWare\miniconda3\envs\python-learn\python.exe' -m flask db migrate -m "add post subtitle"
# 3. 检查 migrations/versions/ 下新文件的 upgrade()/downgrade()
# 4. 应用迁移并验证
& 'E:\SoftWare\miniconda3\envs\python-learn\python.exe' -m flask db upgrade
& 'E:\SoftWare\miniconda3\envs\python-learn\python.exe' -m pytest -q
```

几个必须知道的限制：autogenerate 不是万能的，列改名、约束变化、数据迁移经常识别不出来，必须人工审查；MySQL 的 DDL 会隐式提交，失败的迁移可能留下"部分表已改"的状态，生产执行前必须备份并先在临时库演练；`downgrade` 能回退结构但删掉的列数据回不来，执行前先备份；已上线过的 revision 不要随手删。

### 6. 从 `flask run` 到 waitress

`flask run` 是开发服务器：单线程、有重载器、错误页面友好，但性能和安全性都不适合对外。Windows 上本项目选择 waitress（`requirements.txt` 固定为 `waitress==3.0.2`），入口就是 `wsgi.py` 里的 `app`：

```powershell
cd D:\Code\flask-learning
& 'E:\SoftWare\miniconda3\envs\python-learn\Scripts\waitress-serve.exe' --listen=0.0.0.0:8000 wsgi:app
```

实测启动后访问 `/healthz` 返回 200 和 `{"status":"ok","database":"ok","environment":"development"}`，API 调用正常；`--threads=8` 可以调整工作线程数。waitress 只负责"WSGI 服务器"这一层，生产环境通常还需要反向代理（IIS、nginx）处理 HTTPS、静态文件和域名，以及把进程注册成 Windows 服务。**本项目没有包含 Dockerfile、gunicorn 配置或 Windows 服务脚本**，这些都属于可以自行扩展的部分。

### 7. 生产环境变量

生产上不要依赖 `.flaskenv`，用系统环境变量显式传入：

```powershell
$env:FLASK_CONFIG = "production"
$env:SECRET_KEY = (& 'E:\SoftWare\miniconda3\envs\python-learn\python.exe' -c "import secrets; print(secrets.token_hex(32))")
$env:DB_ENGINE = "mysql"
$env:DB_HOST = "<你的 MySQL 地址>"
$env:DB_PORT = "3306"
$env:DB_NAME = "flask_learning"
$env:DB_USER = "<你的 MySQL 用户>"
$env:DB_PASSWORD = "<你的 MySQL 密码>"
# 也可以只设置完整的 DATABASE_URL（优先级更高）
# $env:DATABASE_URL = "mysql+pymysql://user:password@host:3306/flask_learning?charset=utf8mb4"
$env:LOG_LEVEL = "WARNING"
# 导入自检，确认密钥守卫通过；然后升级数据库并启动
& 'E:\SoftWare\miniconda3\envs\python-learn\python.exe' -c "from wsgi import app; print(app.config['ENV_NAME'])"
& 'E:\SoftWare\miniconda3\envs\python-learn\python.exe' -m flask db upgrade
& 'E:\SoftWare\miniconda3\envs\python-learn\Scripts\waitress-serve.exe' --listen=0.0.0.0:8000 wsgi:app
```

注意 `flask db upgrade` 也需要 `FLASK_CONFIG=production`，否则会连到开发库。若 `SECRET_KEY` 少于 32 位或仍是占位符，`create_app()` 会直接抛 `RuntimeError`，这是有意的。

### 8. 备份、恢复与上线检查

SQLite 只需要复制一个文件，而 MySQL 的数据在服务端，必须用逻辑备份。要点：迁移前必须备份，备份放到项目目录之外、最好放到另一台机器或对象存储；使用 `--single-transaction` 尽量拿到一致性快照；恢复前先确认目标库（尤其不要误连正式库）；`instance/` 只存放日志等本地文件，数据库备份不要依赖 Git。

```powershell
# mysqldump 通常在 MySQL 安装目录的 bin 下；先把路径加入当前会话
$env:Path += ";C:\Program Files\MySQL\MySQL Server 8.0\bin"

# 备份（-p 会交互式提示密码；生产可改用 --defaults-extra-file）
mysqldump -h <DB_HOST> -P <DB_PORT> -u <DB_USER> -p `
  --single-transaction --routines --triggers flask_learning > D:\backup\flask_learning-2026-12-09.sql

# 恢复前先创建空库（如果库不存在）
mysql -h <DB_HOST> -P <DB_PORT> -u <DB_USER> -p `
  -e "CREATE DATABASE IF NOT EXISTS flask_learning CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
mysql -h <DB_HOST> -P <DB_PORT> -u <DB_USER> -p flask_learning < D:\backup\flask_learning-2026-12-09.sql
```

备份完成后可以用 `SHOW TABLES;`、`SELECT COUNT(*) FROM posts;` 和 `flask db current` 做一次恢复演练，确认版本表和数据都在。

上线检查清单：

- [ ] `FLASK_CONFIG=production`，`DEBUG`、`TESTING` 均为假。
- [ ] `SECRET_KEY` 为 32 位以上随机值，未使用 `.env.example` 的占位符。
- [ ] 数据库已备份，迁移脚本已审查，`flask db current` 与 `flask db heads` 一致。
- [ ] `LOG_LEVEL`、日志目录和磁盘余量确认过。
- [ ] `/healthz` 可访问且返回 200。
- [ ] waitress 监听地址、端口、进程守护方式确定。
- [ ] HTTPS 与反向代理配置完成，HSTS 只在生产开启。
- [ ] 默认账号已处理：上线前修改 admin 密码或 `create-admin` 新建管理员。

## 本项目的代码走读

- `app/cli.py`：`_stamp_migrations()` 与 `register_cli(app)`，四个命令的选项和行为都在这里；`app/seed.py` 的 `seed_database(force=False)` 负责示例数据，`force=True` 时先 `drop_all()` + `create_all()`。
- `wsgi.py`：生产服务器与 `flask run` 的共同入口；`.flaskenv` 提供 CLI 开发默认值；`.env.example` 是环境变量模板。
- `migrations/env.py`：Flask-SQLAlchemy 3 下用 `db.engine` 取连接，`process_revision_directives` 在没有结构变化时阻止生成空迁移；`migrations/versions/b5f78319e009_initial_schema.py` 创建初始 6 张表。
- `app/config.py` 的 `ProductionConfig`：Cookie、HTTPS 与日志级别。

## 关键代码片段

### 一个完整的自定义命令（节选，`app/cli.py`）

```python
@app.cli.command("init-db")
@click.option("--reset", is_flag=True, help="先删除所有表再重建（会丢失数据）")
@click.option("--no-seed", is_flag=True, help="只建表，不写入示例数据")
@with_appcontext
def init_db(reset, no_seed):
    if reset:
        db.drop_all()
        click.secho("已删除旧表。", fg="yellow")
    db.create_all()
    click.secho("数据表已创建。", fg="green")
    _stamp_migrations()

    if no_seed:
        click.echo("已跳过示例数据。")
        return
    from app.seed import seed_database
    result = seed_database(force=False)
    if result:
        click.secho(f"示例数据写入完成：{result}", fg="green")
```

### 查看命令与迁移状态

```powershell
& 'E:\SoftWare\miniconda3\envs\python-learn\python.exe' -m flask --help
& 'E:\SoftWare\miniconda3\envs\python-learn\python.exe' -m flask db --help
& 'E:\SoftWare\miniconda3\envs\python-learn\python.exe' -m flask db history
& 'E:\SoftWare\miniconda3\envs\python-learn\python.exe' -m flask db current
& 'E:\SoftWare\miniconda3\envs\python-learn\python.exe' -m flask db check
```

### 验证 waitress 上的健康检查

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/healthz"
# status database environment
# ------ -------- -----------
# ok     ok       production
```

## 动手练习

1. **完整走一遍初始化**：在 MySQL 中新建一个临时库（例如 `flask_learning_scratch`），通过 `DB_NAME` 或 `DATABASE_URL` 指向它，依次执行 `flask db upgrade`、`flask seed`、`flask stats`、`flask db current`。提示：不要拿正式库做 `--reset` 练习；`flask db current` 应显示 `b5f78319e009 (head)`。

2. **练一次迁移**：给 `Post` 增加一个可空的 `subtitle` 列，生成迁移、审查文件、执行 `upgrade`，再用 `flask db current` 确认版本前进。提示：如果生成失败，先运行 `flask db check` 看环境是否正常。

3. **用 `create-admin` 创建账号**：执行 `flask create-admin`，故意先输入已存在的用户名，观察退出码和提示，再换一个用户名成功创建。提示：命令会提示两次密码，`ClickException` 会让退出码非零。

4. **模拟生产守卫**：设置 `$env:FLASK_CONFIG="production"`，故意不设 `SECRET_KEY` 或设成短字符串，执行 `python -c "from wsgi import app"`，再换成 32 位以上随机值重试。

5. **部署并验证**：按本章命令用 waitress 在 8000 端口启动应用，用 `Invoke-RestMethod` 验证 `/healthz`、文章列表、登录接口，停止进程后检查 `instance/logs/app.log`。

## 自测问题

1. `FLASK_APP` 有哪几种提供方式？`.flaskenv` 和 `waitress-serve` 各用什么？
2. 自定义命令为什么需要 `@with_appcontext`？不加会报什么错？
3. `_stamp_migrations()` 解决什么问题？旧库没有 `alembic_version` 时怎么补救？
4. `flask db migrate` 生成的脚本为什么必须人工审查？举两个 autogenerate 识别不到的场景。
5. `flask db upgrade` 和 `flask init-db` 都能建表，适用场景分别是什么？能混用吗？
6. `flask run` 为什么不能用于生产？waitress 在 Windows 上补的是哪一层？
7. 生产启动时 `.flaskenv` 不生效，哪些变量必须显式设置？

## 延伸阅读
- Flask 官方文档：命令行接口 <https://flask.palletsprojects.com/en/stable/cli/>
- Flask 官方文档：部署基础 <https://flask.palletsprojects.com/en/stable/deploying/>
- Flask 官方文档：waitress 部署 <https://flask.palletsprojects.com/en/stable/deploying/waitress/>
- Flask-Migrate 官方文档 <https://flask-migrate.readthedocs.io/en/latest/>
- Alembic 官方文档：自动生成迁移 <https://alembic.sqlalchemy.org/en/latest/autogenerate.html>
