# 第 4 章 表单与 CSRF

表单是 Web 应用里最容易出安全问题的地方：校验漏一个边界、错误提示散落在路由里、POST 请求被第三方页面伪造。Flask-WTF 把"字段定义、校验规则、HTML 渲染、CSRF 防护"打包成一层，本章结合项目里的表单和路由说明它怎么工作。

## 本章目标

- 理解为什么把表单定义成类，而不是在视图里手写 `request.form` 判断。
- 掌握本项目用到的字段、过滤器、验证器和自定义校验方法。
- 看懂 `validate_on_submit()` 的三种结果以及错误如何回显到模板。
- 理解 CSRF 攻击原理，以及 Flask-WTF 的 token 校验流程。
- 说清楚本项目 API 为什么可以豁免 CSRF，以及为什么不能顺手全局关闭。

## 核心概念

### 1. 为什么用 FlaskForm

手写表单通常长这样：从 `request.form` 取字段、逐个判断非空和长度、把错误拼成字符串、再传回模板。字段一多就会出现重复代码，而且容易漏掉边界。Flask-WTF 的思路是声明式：

```python
class LoginForm(FlaskForm):
    identifier = StringField("用户名或邮箱", filters=[_strip], validators=[DataRequired(...)])
    password = PasswordField("密码", validators=[DataRequired(...)])
    remember = BooleanField("记住我（14 天）")
```

这段代码同时定义了三件事：字段类型、清洗函数、校验规则。模板可以用 `form.identifier` 渲染控件，用 `form.identifier.errors` 显示错误，路由只关心"校验是否通过"。

### 2. 字段、过滤器与验证器

本项目 `app/forms.py` 用到的字段：

| 字段类型 | 用途 | 项目中的例子 |
| --- | --- | --- |
| `StringField` | 单行文本 | 用户名、邮箱、标题、标签 |
| `PasswordField` | 密码输入框 | 登录密码、新密码 |
| `TextAreaField` | 多行文本 | 文章正文、简介、评论 |
| `BooleanField` | 复选框 | 记住我、立即发布 |
| `SelectField` | 下拉选择 | 文章分类，`coerce=int` |

字段的 `filters` 在验证前运行。项目定义了两个小函数：`_strip` 去首尾空白，`_strip_lower` 去空白并转小写，所以 `admin@example.com` 和 `Admin@Example.com` 会被当成同一个邮箱。

验证器是字段的规则清单：`DataRequired` 必填并拒绝纯空白；`Length` 限长度；`Email` 校验邮箱格式（需要 email-validator）；`EqualTo` 要求与另一个字段一致；`Regexp` 做正则匹配；`Optional` 允许留空。验证器可以带中文 `message`，例如 `Length(min=3, max=120, message="标题长度需为 3–120 个字符")`，这些消息最终会出现在 `field.errors` 里。

### 3. 自定义校验：`validate_<字段名>`

内置验证器覆盖不了"数据库里是否重名"这类业务规则。WTForms 的约定是：给表单类定义 `validate_字段名(self, field)` 方法，框架会在该字段的内置验证器之后自动调用它，抛 `ValidationError` 即视为失败。

本项目的例子：

- `RegistrationForm.validate_username()`：拒绝纯数字或下划线的用户名，并查询 `User.username` 是否已存在。
- `RegistrationForm.validate_email()`：检查邮箱是否已注册。
- `ProfileForm.validate_email()`：排除当前用户自己，避免"改成自己的邮箱"被误判为重复。
- `ChangePasswordForm.validate_new_password()`：新密码不能与当前密码相同。

`ProfileForm.__init__()` 里额外保存了 `self.user_id = None`，视图在渲染前用 `form.user_id = current_user.id` 赋值，自定义校验才能排除自己。

### 4. 视图里的三种状态

在 `app/auth/routes.py`、`app/blog/routes.py` 里，表单处理几乎都是同一个骨架：

```python
form = LoginForm()
if form.validate_on_submit():
    ...  # POST 且校验通过
return render_template("auth/login.html", form=form)
```

`validate_on_submit()` 只有在"请求方法是提交方法（通常是 POST）且所有验证器通过"时才返回 `True`。于是有三种状态：

1. **GET**：返回 `False`，渲染空表单。
2. **POST 校验失败**：返回 `False`，带着 `form.errors` 重新渲染，字段值和错误一起回显。
3. **POST 校验通过**：返回 `True`，执行写库、`flash` 提示、`redirect`。

注意第三种状态最后应该 `redirect` 而不是直接 `render_template`，否则用户刷新页面会重复提交（Post/Redirect/Get 模式）。

有些错误是在视图里发现的，比如修改密码时旧密码不正确。项目直接把它追加到字段错误里：

```python
if not current_user.check_password(form.old_password.data):
    form.old_password.errors.append("当前密码不正确")
```

这样模板不需要为它写特殊分支，`render_field` 会照常显示。

### 5. CSRF 是什么

CSRF（跨站请求伪造）利用的是"浏览器会自动携带本站 Cookie"这一行为。假设你的站点用 Cookie 维持登录态，攻击者只要在自己的页面里放一个自动提交到你站点的表单，用户浏览器就会带上登录 Cookie 完成请求。攻击者看不到响应没关系，副作用已经发生。

防御的核心是：**让请求里带一个第三方页面拿不到的随机值。** Flask-WTF 的流程是：

1. 服务端在会话里保存一个 CSRF token。
2. 模板渲染表单时，通过 `csrf_token()` 或 `form.hidden_tag()` 把 token 放进隐藏字段。
3. 浏览器提交 POST/PUT/PATCH/DELETE 时，token 一起提交。
4. `CSRFProtect` 在校验阶段比较表单 token 和会话 token，不一致或缺失就返回 400。

第三方页面受同源策略限制，读不到你站点页面里的 token，因此无法构造合法请求。项目在 `create_app()` 里初始化 `csrf.init_app(app)`，并在 `app/errors.py` 里注册了 `CSRFError` 处理器：浏览器请求渲染 `errors/csrf.html`，API 请求返回 JSON。

配置上，`Config.WTF_CSRF_TIME_LIMIT = None` 表示不额外设置 token 的绝对过期时间；更严格的生产环境可以设置一个时间窗口。测试环境通过 `WTF_CSRF_ENABLED = False` 关闭校验，否则所有测试客户端 POST 都要先取 token。

### 6. 本项目 API 为什么豁免 CSRF

`create_app()` 在注册蓝图后有一行：

```python
csrf.exempt(api_bp)
```

这是有意设计，不是漏洞。CSRF 攻击成立的前提是浏览器会自动携带认证凭据（Cookie）。本项目的 API 认证走 `Authorization: Bearer <token>`，token 由客户端显式放进请求头，浏览器不会自动添加；API 的登录接口也是用 JSON 换 token，不依赖 Session Cookie。因此第三方页面无法让浏览器"自动带上"API 凭据。

但这不代表可以全局关闭 CSRF：HTML 表单、退出登录、后台操作仍然走 Cookie 会话，必须保留保护。退出登录用 POST 而不是 GET 链接，也是同一个原因——GET 请求更容易被图片地址、链接等方式诱导。

如果以后让 API 支持 Cookie 认证，就必须重新评估 `csrf.exempt(api_bp)`，两者不能同时假设"没有 CSRF 风险"。

### 7. 模板里的表单宏与隐藏字段

`app/templates/macros/forms.html` 的 `render_field` 统一渲染标签、控件、说明和错误；`form.hidden_tag()` 会输出 CSRF token 以及表单中其他隐藏字段。手写 `<form>` 时必须自己加：

```html
<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
```

项目在导航栏退出登录、文章删除、个人资料退出等手写表单里都加了这个字段；用 `FlaskForm` 的页面则统一调用 `{{ form.hidden_tag() }}`。模板里的 `<form novalidate>` 是有意关闭浏览器原生校验，让服务端校验结果成为唯一事实来源。

## 本项目的代码走读

### `app/forms.py`：八个表单

| 表单 | 用途 | 关键规则 |
| --- | --- | --- |
| `RegistrationForm` | 注册 | 用户名 3–20 位、邮箱唯一、两次密码一致 |
| `LoginForm` | 登录 | 用户名或邮箱 + 密码，支持记住我 |
| `ProfileForm` | 修改资料 | 邮箱唯一（排除自己）、简介最多 200 字 |
| `ChangePasswordForm` | 修改密码 | 校验旧密码、新密码不能与旧密码相同 |
| `PostForm` | 文章新建/编辑 | 标题 3–120 字、正文至少 10 字、标签逗号分隔 |
| `CommentForm` | 评论 | 2–1000 字 |
| `CategoryForm`、`TagForm` | 后台分类/标签 | 名称长度校验，重名在视图中额外检查 |

`PostForm.category_id` 是 `SelectField(coerce=int)`，选项由 `app/blog/routes.py` 的 `_set_category_choices()` 动态填充：第一项是 `(0, "未分类")`，后面是数据库里的分类。

### 认证、博客、后台视图

- `app/auth/routes.py`：`register()` 用 `RegistrationForm`，成功后 `login_user` 并写 `last_login_at`；`login()` 用 `LoginForm`，支持用户名或邮箱；`profile()` 先给 `form.user_id` 赋值再校验；`change_password()` 手动追加旧密码错误。
- `app/blog/routes.py`：`create()`、`edit()` 用 `PostForm`，编辑时用 `PostForm(obj=post)` 回填；`add_comment()` 用 `CommentForm`，校验失败时带着表单重新渲染详情页。
- `app/admin/routes.py`：分类、标签用 `CategoryForm`、`TagForm`；重名检查在视图里完成，发现重复时用 `form.name.errors.append(...)` 回显。

### 测试里的 CSRF 验证

`tests/test_cli_and_security.py` 专门创建了一个 `WTF_CSRF_ENABLED = True` 的应用：不带 CSRF token 提交登录表单返回 400 和 CSRF 错误页；而 POST `/api/v1/auth/login` 不会因为 CSRF 被拦截（返回 401 是账号不存在，不是 400）。这组测试把"HTML 保护、API 豁免"的设计固定了下来。

## 关键代码片段

登录表单定义（来自 `app/forms.py`，省略 submit 字段）：

```python
class LoginForm(FlaskForm):
    identifier = StringField(
        "用户名或邮箱",
        filters=[_strip],
        validators=[DataRequired(message="请输入用户名或邮箱")],
    )
    password = PasswordField("密码", validators=[DataRequired(message="请输入密码")])
    remember = BooleanField("记住我（14 天）")
```

注册表单里的用户名业务校验：

```python
def validate_username(self, field):
    username = field.data
    if re.fullmatch(r"[0-9_]+", username):
        raise ValidationError("用户名不能只由数字或下划线组成")
    exists = db.session.scalar(db.select(User).where(User.username == username))
    if exists:
        raise ValidationError("该用户名已被使用")
```

登录视图的提交处理：

```python
if form.validate_on_submit():
    user = db.session.scalar(
        select(User).where(
            or_(User.username == form.identifier.data, User.email == form.identifier.data)
        )
    )
    if user is None or not user.check_password(form.password.data):
        flash("用户名/邮箱或密码错误，请重试。", "danger")
```

## 动手练习

1. **给注册表单加"邀请码"字段。** 只有填对某个配置值才能注册。提示：字段加在 `RegistrationForm`，业务判断放在 `validate_<字段名>` 或视图里；值从配置读，不要硬编码。

2. **体验 CSRF 失败。** 在开启 CSRF 的情况下，用 `curl` 或 Postman 直接 POST `/auth/login` 不带 token，观察状态码和错误页。提示：浏览器表单和 API 请求分别会得到什么？再对照 `tests/test_cli_and_security.py`。

3. **给文章表单加字段级帮助文本。** 通过 `description` 或宏参数控制提示显示。提示：`render_field` 已有 `hide_description` 参数，先读宏再决定改哪里。

4. **让后台分类重名校验前移到表单。** 把 `CategoryForm` 的重名检查改成 `validate_name`。提示：编辑分类时要排除自己，参考 `ProfileForm.validate_email` 的做法。

## 自测问题

1. 手写 `request.form` 校验和 FlaskForm 校验，各自的可维护性问题是什么？
2. `validate_on_submit()` 在 GET、POST 失败、POST 成功三种情况下各返回什么？成功时为什么必须重定向？
3. `filters` 和 `validators` 的执行顺序是什么？`_strip_lower` 对邮箱有什么实际影响？
4. CSRF 攻击为什么能成立？Flask-WTF 用哪几步阻断它？
5. 本项目的 API 为什么可以豁免 CSRF？如果 API 改用 Cookie 认证，这行豁免还安全吗？

## 延伸阅读

- [Flask-WTF：表单](https://flask-wtf.readthedocs.io/en/stable/form/)
- [Flask-WTF：CSRF 保护](https://flask-wtf.readthedocs.io/en/stable/csrf/)
- [WTForms：验证器](https://wtforms.readthedocs.io/en/stable/validators/)
- [OWASP：跨站请求伪造](https://owasp.org/www-community/attacks/csrf)
- [MDN：同源策略](https://developer.mozilla.org/zh-CN/docs/Web/Security/Same-origin_policy)

---

**上一章**：[03 Jinja2 模板](03-Jinja2模板.md)　|　**下一章**：[05 数据库与模型](05-数据库与模型.md)
