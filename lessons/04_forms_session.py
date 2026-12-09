"""04 · Flask-WTF 表单校验、CSRF、flash 与 session 计数。

学习目标
--------
1. 用 FlaskForm + WTForms 校验器声明式地校验表单，路由里只处理业务逻辑。
2. 理解 CSRF：为什么需要令牌、SECRET_KEY 的作用、模板中如何正确输出 csrf_token。
3. 用 flash() + get_flashed_messages() 在重定向后显示一次性提示。
4. 用 session 保存少量状态（访问计数、上次提交），理解它其实是签名 Cookie。
5. 使用 PRG（Post/Redirect/Get）模式：POST 成功后重定向，避免刷新重复提交。

运行命令
--------
    python lessons/04_forms_session.py

访问地址
--------
    http://127.0.0.1:5004/

关键知识点
----------
- `app.config["SECRET_KEY"]` 必须设置：它用于签名 session Cookie、生成并校验 CSRF token。
- FlaskForm 对应的模板中要输出 `{{ form.csrf_token }}`（或 `{{ form.hidden_tag() }}`），
  否则 CSRFProtect 会拒绝 POST 请求并返回 400。
- `form.validate_on_submit()` 只有在「POST 请求 + 所有校验通过」时才返回 True。
- session 是客户端 Cookie：内容可读、有签名防篡改，但不要存放密码等敏感信息。
- flash 消息临时保存在 session 中，模板读取一次后就会被清除。

与主项目的对应文件
------------------
- app/forms.py          FlaskForm 表单与校验规则
- app/extensions.py     CSRFProtect() 扩展实例
- app/config.py         SECRET_KEY、WTF_CSRF_TIME_LIMIT 等配置
- app/auth/routes.py    validate_on_submit + flash + redirect 的登录注册流程
- app/errors.py         CSRFError 与统一错误处理
"""

from flask import Flask, flash, redirect, render_template_string, session, url_for
from flask_wtf import CSRFProtect, FlaskForm
from flask_wtf.csrf import CSRFError
from wtforms import BooleanField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length

app = Flask(__name__)

# 1) SECRET_KEY 必须设置，并且要足够随机、不能泄露。
#    本示例为了单文件运行写死在代码里；真实项目应从环境变量读取（见 app/config.py）。
app.config["SECRET_KEY"] = "dev-only-secret-key-change-me"

# 2) 全局 CSRF 保护：所有非 GET 请求都必须携带有效令牌。
#    FlaskForm 会自动生成令牌字段；非 FlaskForm 的表单可以用 csrf_token() 手动输出。
csrf = CSRFProtect(app)


# ---------------------------------------------------------------------------
# 表单定义：字段类型 + 校验器
# ---------------------------------------------------------------------------
class FeedbackForm(FlaskForm):
    nickname = StringField(
        "昵称",
        validators=[
            DataRequired(message="请输入昵称"),
            Length(min=2, max=20, message="昵称长度需为 2–20 个字符"),
        ],
    )
    email = StringField(
        "邮箱",
        validators=[DataRequired(message="请输入邮箱"), Email(message="邮箱格式不正确")],
    )
    message = TextAreaField(
        "留言",
        validators=[
            DataRequired(message="请输入留言"),
            Length(min=5, max=200, message="留言长度需为 5–200 个字符"),
        ],
    )
    agree = BooleanField("同意示例条款", validators=[DataRequired(message="必须勾选同意")])
    submit = SubmitField("提交")


# ---------------------------------------------------------------------------
# 内联模板：不依赖 lessons/templates/ 目录，单文件即可运行
# ---------------------------------------------------------------------------
PAGE = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>04 · 表单、CSRF 与 Session</title>
</head>
<body style="font-family: system-ui; max-width: 680px; margin: 2rem auto; line-height: 1.8;">
  <h1>Flask-WTF 表单 + Flash + Session</h1>

  {% with messages = get_flashed_messages(with_categories=true) %}
    {% if messages %}
      <ul style="padding-left: 1.2rem;">
      {% for category, message in messages %}
        <li style="color: {{ '#15803d' if category == 'success' else '#b45309' }};">{{ message }}</li>
      {% endfor %}
      </ul>
    {% endif %}
  {% endwith %}

  <p>session 访问计数：<strong>{{ visits }}</strong> 次（每次请求 +1）</p>
  <p>上次提交保存在 session 中：{% if last_feedback %}{{ last_feedback.nickname }}：{{ last_feedback.message }}{% else %}暂无{% endif %}</p>

  <form method="post" novalidate>
    {# CSRF 隐藏字段：必须输出，否则 Flask-WTF 会拒绝这个 POST 请求 #}
    {{ form.csrf_token }}

    <p>{{ form.nickname.label }}<br>{{ form.nickname(size=30) }}
       {% for error in form.nickname.errors %}<span style="color:#dc2626;">{{ error }}</span>{% endfor %}</p>
    <p>{{ form.email.label }}<br>{{ form.email(size=30) }}
       {% for error in form.email.errors %}<span style="color:#dc2626;">{{ error }}</span>{% endfor %}</p>
    <p>{{ form.message.label }}<br>{{ form.message(rows=4, cols=42) }}
       {% for error in form.message.errors %}<span style="color:#dc2626;">{{ error }}</span>{% endfor %}</p>
    <p>{{ form.agree }} {{ form.agree.label }}
       {% for error in form.agree.errors %}<span style="color:#dc2626;">{{ error }}</span>{% endfor %}</p>
    <p>{{ form.submit }}</p>
  </form>

  <form method="post" action="{{ url_for('reset') }}">
    {# 非 FlaskForm 的 POST 表单：用 CSRFProtect 注册的 csrf_token() 全局函数手动输出令牌 #}
    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
    <button type="submit">清空 session</button>
  </form>
</body>
</html>
"""

CSRF_ERROR_HTML = """
<!doctype html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>400 · CSRF 校验失败</title></head>
<body style="font-family: system-ui; max-width: 640px; margin: 3rem auto; line-height: 1.8;">
  <h1>400 · CSRF 校验失败</h1>
  <p>{{ reason }}</p>
  <p>常见原因：表单里漏写 <code>form.csrf_token</code>、页面停留过久令牌过期，
     或者没有设置 SECRET_KEY。</p>
  <p><a href="{{ url_for('index') }}">返回表单页</a></p>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# 路由：GET 渲染表单，POST 校验并处理
# ---------------------------------------------------------------------------
@app.route("/", methods=["GET", "POST"])
def index():
    # session 计数：每次请求都写回，浏览器通过签名 Cookie 记住它。
    session["visits"] = session.get("visits", 0) + 1

    form = FeedbackForm()
    if form.validate_on_submit():
        # 演示：把提交结果存进 session（真实项目通常写入数据库）。
        session["last_feedback"] = {
            "nickname": form.nickname.data,
            "message": form.message.data,
        }
        flash("提交成功！留言已写入 session。", "success")
        # PRG 模式：处理完 POST 立即重定向，刷新页面不会重复提交。
        return redirect(url_for("index"))

    return render_template_string(
        PAGE,
        form=form,
        visits=session["visits"],
        last_feedback=session.get("last_feedback"),
    )


@app.post("/reset")
def reset():
    """清空 session，同时验证非 FlaskForm 表单的 CSRF 令牌。"""
    session.clear()
    flash("session 已清空，访问计数重新开始。", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# CSRF 错误处理：令牌缺失/无效时给出友好提示
# ---------------------------------------------------------------------------
@app.errorhandler(CSRFError)
def handle_csrf_error(error):
    return render_template_string(CSRF_ERROR_HTML, reason=error.description), 400


if __name__ == "__main__":
    print("=" * 56)
    print("Flask 学习示例 04：表单、CSRF、flash 与 session")
    print("访问地址：http://127.0.0.1:5004/")
    print("提示：去掉模板里的 {{ form.csrf_token }} 再提交，可以看到 400 错误页")
    print("=" * 56)
    app.run(debug=True, port=5004)
