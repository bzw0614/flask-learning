"""WTForms 表单定义。

把「校验规则」和「HTML 渲染」放在一起，路由里只需要关注业务流程。
Flask-WTF 会自动为表单加上 CSRF token。
"""

import re

from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    PasswordField,
    SelectField,
    StringField,
    TextAreaField,
)
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    Optional,
    Regexp,
    ValidationError,
)

from app.extensions import db
from app.models import User


def _strip(value):
    return value.strip() if isinstance(value, str) else value


def _strip_lower(value):
    return value.strip().lower() if isinstance(value, str) else value


class RegistrationForm(FlaskForm):
    username = StringField(
        "用户名",
        filters=[_strip],
        description="3–20 位中文、字母、数字或下划线",
        validators=[
            DataRequired(message="请输入用户名"),
            Length(min=3, max=20, message="用户名长度需为 3–20 个字符"),
            Regexp(
                r"^[A-Za-z0-9_\u4e00-\u9fa5]+$",
                message="用户名只能包含中文、字母、数字和下划线",
            ),
        ],
    )
    email = StringField(
        "邮箱",
        filters=[_strip_lower],
        validators=[
            DataRequired(message="请输入邮箱"),
            Email(message="邮箱格式不正确"),
            Length(max=120, message="邮箱过长"),
        ],
    )
    password = PasswordField(
        "密码",
        description="至少 6 位，建议混合字母、数字与符号",
        validators=[
            DataRequired(message="请输入密码"),
            Length(min=6, max=64, message="密码长度需为 6–64 位"),
        ],
    )
    confirm_password = PasswordField(
        "确认密码",
        validators=[
            DataRequired(message="请再次输入密码"),
            EqualTo("password", message="两次输入的密码不一致"),
        ],
    )
    submit = StringField("注册")

    def validate_username(self, field):
        username = field.data
        if re.fullmatch(r"[0-9_]+", username):
            raise ValidationError("用户名不能只由数字或下划线组成")
        exists = db.session.scalar(db.select(User).where(User.username == username))
        if exists:
            raise ValidationError("该用户名已被使用")

    def validate_email(self, field):
        exists = db.session.scalar(db.select(User).where(User.email == field.data))
        if exists:
            raise ValidationError("该邮箱已被注册")


class LoginForm(FlaskForm):
    identifier = StringField(
        "用户名或邮箱",
        filters=[_strip],
        validators=[DataRequired(message="请输入用户名或邮箱")],
    )
    password = PasswordField("密码", validators=[DataRequired(message="请输入密码")])
    remember = BooleanField("记住我（14 天）")
    submit = StringField("登录")


class ProfileForm(FlaskForm):
    email = StringField(
        "邮箱",
        filters=[_strip_lower],
        validators=[DataRequired(message="请输入邮箱"), Email(message="邮箱格式不正确")],
    )
    bio = TextAreaField(
        "个人简介",
        description="最多 200 个字符，会显示在个人主页和文章作者信息中",
        validators=[Optional(), Length(max=200, message="个人简介最多 200 个字符")],
    )
    submit = StringField("保存资料")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user_id = None

    def validate_email(self, field):
        exists = db.session.scalar(
            db.select(User).where(User.email == field.data, User.id != self.user_id)
        )
        if exists:
            raise ValidationError("该邮箱已被其他账号使用")


class ChangePasswordForm(FlaskForm):
    old_password = PasswordField("当前密码", validators=[DataRequired(message="请输入当前密码")])
    new_password = PasswordField(
        "新密码",
        validators=[
            DataRequired(message="请输入新密码"),
            Length(min=6, max=64, message="密码长度需为 6–64 位"),
        ],
    )
    confirm_password = PasswordField(
        "确认新密码",
        validators=[
            DataRequired(message="请再次输入新密码"),
            EqualTo("new_password", message="两次输入的新密码不一致"),
        ],
    )
    submit = StringField("修改密码")

    def validate_new_password(self, field):
        if self.old_password.data and field.data == self.old_password.data:
            raise ValidationError("新密码不能与当前密码相同")


class PostForm(FlaskForm):
    title = StringField(
        "标题",
        filters=[_strip],
        validators=[
            DataRequired(message="请输入标题"),
            Length(min=3, max=120, message="标题长度需为 3–120 个字符"),
        ],
    )
    summary = StringField(
        "摘要",
        filters=[_strip],
        description="可选，留空时会自动截取正文开头",
        validators=[Optional(), Length(max=300, message="摘要最多 300 个字符")],
    )
    content = TextAreaField(
        "正文（支持 Markdown）",
        validators=[
            DataRequired(message="请输入正文"),
            Length(min=10, message="正文至少 10 个字符"),
        ],
    )
    category_id = SelectField("分类", coerce=int, default=0)
    tags = StringField(
        "标签",
        filters=[_strip],
        description="用逗号分隔，例如：Flask, Jinja2, 新手笔记（最多 8 个）",
        validators=[Optional(), Length(max=200, message="标签输入过长")],
    )
    published = BooleanField("立即发布", default=True)
    submit = StringField("保存文章")


class CommentForm(FlaskForm):
    body = TextAreaField(
        "评论内容",
        validators=[
            DataRequired(message="请输入评论内容"),
            Length(min=2, max=1000, message="评论长度需为 2–1000 个字符"),
        ],
    )
    submit = StringField("发表评论")


class CategoryForm(FlaskForm):
    name = StringField(
        "分类名称",
        filters=[_strip],
        validators=[
            DataRequired(message="请输入分类名称"),
            Length(min=2, max=40, message="分类名称长度需为 2–40 个字符"),
        ],
    )
    description = StringField(
        "分类描述",
        filters=[_strip],
        validators=[Optional(), Length(max=200, message="分类描述最多 200 个字符")],
    )
    submit = StringField("保存分类")


class TagForm(FlaskForm):
    name = StringField(
        "标签名称",
        filters=[_strip],
        validators=[
            DataRequired(message="请输入标签名称"),
            Length(min=1, max=30, message="标签长度需为 1–30 个字符"),
        ],
    )
    submit = StringField("保存标签")
