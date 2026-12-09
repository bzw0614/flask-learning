# 第 8 章 REST API 开发

同一个 Flask 应用可以同时服务网页和 API。本项目把 API 挂在 `/api/v1` 蓝图下，用原生 `jsonify`、SQLAlchemy 2.0 风格的 `select()` 和 `db.paginate()` 实现了文章资源的增删改查，没有引入 Flask-RESTful 或 marshmallow。本章重点不是"多写几个接口"，而是理解一套 API 为什么这样设计：资源怎么命名、状态码怎么选、错误怎么返回、认证怎么落地、Windows 下怎么验证。

## 本章目标

- 用名词复数和 HTTP 方法设计路径，能解释为什么 URL 里不写动词。
- 掌握响应约定：集合返回 `data`/`meta`/`links`，详情返回 `data`，删除返回 204。
- 能按场景选对状态码，并说清 400、401、403、404、422 的边界。
- 理解 Bearer Token 认证流程，以及 API 蓝图为什么可以豁免 CSRF。
- 会调整分页、搜索、分类/标签筛选和排序参数。
- 会用 PowerShell `Invoke-RestMethod` 在 Windows 上完成一轮完整调用。
- 能说出这套教学实现与生产级 API 的差距。

## 核心概念

### 1. 用名词表示资源

REST 的核心是"URL 指向资源，HTTP 方法表达动作"。`app/api/routes.py` 中 `api_bp` 的全部规则：

| 方法与路径 | 含义 | 视图函数 |
| --- | --- | --- |
| `GET /api/v1/posts` | 已发布文章列表（分页、筛选） | `api.posts` |
| `POST /api/v1/posts` | 创建文章 | `api.create_post` |
| `GET /api/v1/posts/<int:post_id>` | 文章详情 | `api.post_detail` |
| `PUT/PATCH /api/v1/posts/<int:post_id>` | 更新文章 | `api.update_post` |
| `DELETE /api/v1/posts/<int:post_id>` | 删除文章 | `api.delete_post` |
| `POST /api/v1/auth/login` | 换取 API Token | `api.login` |
| `GET /api/v1/me` | 当前令牌对应的用户 | `api.me` |
| `GET /api/v1/categories` | 分类列表 | `api.categories` |
| `GET /api/v1/tags` | 标签列表 | `api.tags` |

不要写 `/getPosts`、`/deletePost`。动作交给 HTTP 方法，路径只描述"什么东西"。

### 2. 本项目的响应约定

- **集合**：`{"data": [...], "meta": {...}, "links": {...}}`；**详情**：`{"data": {...}}`
- **创建成功**：201，响应头带 `Location`；**删除成功**：204，无响应体
- **登录**：`{"token": "...", "token_type": "Bearer", "user": {...}}`，它不是资源，因此没有 `data` 包装

文章列表项来自 `Post.to_dict()`，含 `id`、`title`、`slug`、`summary`、`url`、`published`、`views`、`comment_count`、`created_at`、`updated_at`、`author`、`category`、`tags`，详情多出 `content` 和清洗后的 `content_html`；这些字段名是前后端契约，改名前先搜调用方。

### 3. HTTP 状态码约定

| 场景 | 状态码 | 本项目中的表现 |
| --- | --- | --- |
| 查询、登录成功 | 200 | JSON 响应体 |
| 创建成功 | 201 | `Location: /api/v1/posts/<id>` |
| 删除成功 | 204 | 空响应体 |
| 请求体不是 JSON 对象 / 分页参数非法 | 400 | `invalid_body` / `invalid_parameter` |
| 用户名密码错误 | 401 | `invalid_credentials` |
| 缺少或无效 Token | 401 | `WWW-Authenticate: Bearer realm="api"` |
| 不是作者也不是管理员 | 403 | `forbidden` |
| 资源不存在或草稿被隐藏 | 404 | `not_found` |
| 方法不允许 | 405 | 全局错误处理返回 JSON |
| 字段校验失败 | 422 | `validation_error` + `details` |
| 未捕获异常 | 500 | `internal_server_error` |

请求体超过 2 MB 时返回 413（`payload_too_large`）；429 已在 `http_code_name()` 映射表中预留，但项目没有实现限流。

### 4. 统一错误结构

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

`code` 给程序判断，`message` 给人看，`status` 方便客户端只保存响应体，`details` 是可选字段级错误。两个细节：`_unauthorized()` 返回的 401 只有 `code` 和 `message`，没有 `status`；未知的 `/api/` 路由会走 `HTTPException` handler，`message` 是 Werkzeug 的英文描述。写客户端时不要强依赖 `message` 的语言。

### 5. Bearer Token 认证流程

1. 客户端 `POST /api/v1/auth/login`，提交 `{"identifier": "alice", "password": "User123!"}`；`identifier` 可以是用户名或邮箱，也可以用 `username` 字段代替。
2. 服务端按用户名或邮箱查用户，用 `check_password()` 校验 Werkzeug 哈希。
3. 登录成功返回随机 Token 并保存到 `users.api_token`，由 `generate_api_token()` 生成（`secrets.token_urlsafe(32)`，实测 43 个字符）。
4. 后续请求带 `Authorization: Bearer <token>`，`api_token_required` 解析请求头、查出用户、放进 `g.api_user`；Token 缺失或无效时返回 401 和 `WWW-Authenticate: Bearer realm="api"`。

本项目把 Token 明文存库、永不过期，这是为了教学演示简单。生产系统应使用可过期、可撤销的签名 Token（如 JWT），或在服务端只存 Token 哈希，并配合限流和审计。

### 6. 为什么 API 可以豁免 CSRF

CSRF 利用的是"浏览器会自动带 Cookie"。本项目的 API 认证走 `Authorization` 头，不依赖 Cookie，第三方站点无法伪造这个头，因此 `create_app()` 里执行了 `csrf.exempt(api_bp)`。豁免的粒度是"这一个蓝图"，HTML 表单（登录、发帖、评论）仍受 Flask-WTF 保护。新增使用 Cookie 认证的蓝图时，不要顺手豁免它。

### 7. 分页、筛选与排序

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `page` | 1 | 必须为正整数，否则 400 |
| `per_page` | `API_POSTS_PER_PAGE`（开发 10、测试 2） | 上限 50，超过按 50 处理 |
| `q` | 空 | 在标题、摘要、正文中做模糊搜索，截断到 100 字符 |
| `category` | 空 | 分类 slug，不存在返回 404 |
| `tag` | 空 | 标签 slug，不存在返回 404 |
| `sort` | `latest` | 只接受 `latest` 和 `popular`，其他值静默回退为 `latest` |

`meta` 含 `page`、`per_page`、`pages`、`total`、`has_next`、`has_prev`；`links` 含 `self`、`next`、`prev`，链接会保留筛选参数。页码超过总页数时返回 200 和空 `data`，不报错。列表永远只包含已发布文章。

### 8. 安全注意事项

- **必须走 HTTPS**：Bearer Token 在请求头里明文传输；也不要把 Token 写进日志或 URL，日志、Referer、浏览器历史都可能泄露。
- **校验归属**：更新/删除前调用 `post.can_be_edited_by(g.api_user)`，管理员可以操作所有文章；请求体上限 2 MB，且只接受白名单字段，没有把请求 JSON 直接赋给模型。
- **限流与 Token 过期尚未实现**，这是生产化第一优先级；CORS 也未配置，属于扩展方向。

## 本项目的代码走读

### 1. `app/api/routes.py` 的骨架

先定义 `api_bp = Blueprint("api", __name__, url_prefix="/api/v1")`，然后是一组私有辅助：`json_error()` 构造统一错误；`_json_body()` 只接受 JSON 对象；`_bearer_token()` 解析 Authorization 头（scheme 不区分大小写）；`_unauthorized()` 构造 401；`api_token_required()` 做 Token 校验并写 `g.api_user`；`_positive_int_arg()` 解析分页参数；`_pagination_links()` 和 `_pagination_meta()` 生成分页信息；`_resolve_category()` 支持 id 或 slug；`_parse_tags_field()` 支持字符串和字符串数组。

### 2. 认证与文章资源

`login()` 校验 JSON、查用户、写 `last_login_at`、返回 Token；`me()` 受 `@api_token_required` 保护。`posts()` 只查已发布文章，按 `q`/`category`/`tag` 过滤、排序、`db.paginate(..., error_out=False)`，并用 `post_options()` 预加载关联对象避免 N+1；`post_detail()` 对草稿返回 404；`create_post()` 逐字段校验、汇总错误返回 422，成功时生成唯一 slug、同步标签、返回 201 + `Location`；`update_post()` 同一视图处理 PUT/PATCH，只更新出现的字段，修改标题不会改 slug；`delete_post()` 校验归属后删除，返回 204。`categories()`、`tags()` 按名称排序，`to_dict()` 的 `post_count` 只统计已发布文章。

### 3. 错误与测试对照

API 视图内的错误用 `json_error()` 显式返回；404、405 这类框架级错误由 `app/errors.py` 的 `HTTPException` handler 处理，`wants_json_response()` 发现路径以 `/api/` 开头就返回统一 JSON；未登录的 API 请求经过 `create_app()` 里的 `unauthorized_handler`，得到 401 JSON 而不是 302 跳转。`tests/test_api.py` 有 21 个用例覆盖这些契约，`tests/conftest.py` 的 `alice_token`、`bob_token` 夹具直接读测试用户表，读测试是理解接口最快的路径。

## 关键代码片段

### Token 装饰器（`app/api/routes.py`）

```python
def _bearer_token() -> str | None:
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def api_token_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        token = _bearer_token()
        user = db.session.scalar(select(User).where(User.api_token == token)) if token else None
        if user is None:
            return _unauthorized()
        g.api_user = user
        return view(*args, **kwargs)

    return wrapped
```

### 列表分页（节选）

```python
stmt = select(Post).where(Post.published.is_(True))
# ... 按 q / category / tag 追加条件，按 sort 排序
stmt = stmt.options(*post_options())
pagination = db.paginate(stmt, page=page, per_page=per_page, error_out=False)
return jsonify(
    data=[post.to_dict() for post in pagination.items],
    meta=_pagination_meta(pagination),
    links=_pagination_links("api.posts", pagination),
)
```

### Windows PowerShell 调用示例

```powershell
$base = "http://127.0.0.1:8000"
$login = Invoke-RestMethod -Method Post -Uri "$base/api/v1/auth/login" `
  -ContentType "application/json" `
  -Body (@{ identifier = "alice"; password = "User123!" } | ConvertTo-Json)
$headers = @{ Authorization = "Bearer $($login.token)" }

(Invoke-RestMethod -Uri "$base/api/v1/me" -Headers $headers).data |
  Select-Object id, username, email, role

$list = Invoke-RestMethod -Uri "$base/api/v1/posts?per_page=3&page=2&sort=popular"
$list.meta | ConvertTo-Json -Compress
$list.links.next

$resp = Invoke-WebRequest -Method Post -Uri "$base/api/v1/posts" -Headers $headers `
  -ContentType "application/json" `
  -Body (@{ title = "PowerShell 创建的文章"; content = "这是一段足够长的正文内容。"; tags = @("PowerShell", "API") } | ConvertTo-Json)
$resp.StatusCode
$resp.Headers["Location"]
```

Windows PowerShell 5.1 的 `Invoke-RestMethod` 在 4xx/5xx 时会抛异常，错误体在 `$_.ErrorDetails.Message`；PowerShell 7 还可以用 `-SkipHttpErrorCheck` 直接拿响应。捕获 422 的写法：

```powershell
try {
    Invoke-RestMethod -Method Post -Uri "$base/api/v1/posts" -Headers $headers `
      -ContentType "application/json" -Body (@{ title = "x"; content = "short" } | ConvertTo-Json)
} catch {
    [int]$_.Exception.Response.StatusCode   # 422
    $_.ErrorDetails.Message                 # 含 code / message / details 的 JSON
}
```

## 动手练习

1. **跑通一轮 CRUD**：用登录拿到的 Token 创建文章并记下 id，再 GET 详情、PATCH 改标题、DELETE，检查状态码是否为 201、200、200、204。提示：PUT 和 PATCH 走同一个视图；删除后详情应返回 404。

2. **观察分页元数据**：请求 `?page=2&per_page=2`，记录 `meta` 的六个字段和 `links` 的三个字段；再请求 `?per_page=999` 和 `?page=999`。提示：`per_page` 会被压到 50；页码越界返回 200 空列表。

3. **验证越权保护**：用 bob 登录，`PATCH /api/v1/posts/1`（属于 alice），再用 admin 登录重试同一条。提示：对比 403 和 200；`post.can_be_edited_by()` 是唯一判断点。

4. **构造 422 错误**：提交 `{"title": "x", "content": "short"}`，保存响应体，再把字段改合法重试。提示：`details` 里应同时出现 `title` 和 `content`。

5. **设计一个扩展接口（不写代码）**：为 `GET /api/v1/posts/<id>/comments` 写出成功响应结构、分页方式、404 场景、权限要求和至少 3 个 pytest 用例名。提示：评论模型和关系已存在，只差路由；注意区分"文章不存在"和"文章存在但无评论"。

## 自测问题

1. 201 响应为什么必须带 `Location`？客户端可以怎么利用它？
2. 400、422 都表示"请求有问题"，本项目的边界怎么划？
3. 为什么 API 对草稿文章返回 404，而不是 403？
4. `Authorization: bearer <token>` 小写 scheme 能通过吗？`per_page` 上限 50 的意义是什么？

## 延伸阅读

- MDN：HTTP 响应状态码 <https://developer.mozilla.org/zh-CN/docs/Web/HTTP/Reference/Status>
- RFC 6750：Bearer Token 用法 <https://datatracker.ietf.org/doc/html/rfc6750>
- Flask-SQLAlchemy：`db.paginate` <https://flask-sqlalchemy.palletsprojects.com/en/stable/api/#flask_sqlalchemy.pagination.Pagination>
