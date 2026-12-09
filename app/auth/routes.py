"""认证蓝图：注册、登录、退出、个人资料、修改密码。"""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import or_, select

from app.extensions import db
from app.forms import ChangePasswordForm, LoginForm, ProfileForm, RegistrationForm
from app.models import User
from app.utils import is_safe_redirect_target, utcnow

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
            bio="热爱 Flask，正在实践中成长。",
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        user.last_login_at = utcnow()
        db.session.commit()
        flash("注册成功，欢迎加入 Flask 学习实验室！", "success")
        return redirect(url_for("main.home"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = LoginForm()
    if form.validate_on_submit():
        # 支持用户名或邮箱登录。
        user = db.session.scalar(
            select(User).where(
                or_(
                    User.username == form.identifier.data,
                    User.email == form.identifier.data,
                )
            )
        )
        if user is None or not user.check_password(form.password.data):
            # 故意不区分「用户不存在」和「密码错误」，避免账号枚举。
            flash("用户名/邮箱或密码错误，请重试。", "danger")
        else:
            login_user(user, remember=form.remember.data)
            user.last_login_at = utcnow()
            db.session.commit()
            flash(f"欢迎回来，{user.username}！", "success")

            next_url = request.args.get("next")
            if is_safe_redirect_target(next_url):
                return redirect(next_url)
            return redirect(url_for("main.home"))

    return render_template("auth/login.html", form=form)


@auth_bp.post("/logout")
def logout():
    if current_user.is_authenticated:
        logout_user()
        flash("你已安全退出登录。", "info")
    return redirect(url_for("main.home"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    # 自定义校验需要知道当前用户 id，才能排除自己。
    form.user_id = current_user.id
    if form.validate_on_submit():
        current_user.email = form.email.data
        current_user.bio = form.bio.data or ""
        db.session.commit()
        flash("个人资料已更新。", "success")
        return redirect(url_for("auth.profile"))

    # 兼容早期数据：确保每个用户都有 API 令牌。
    current_user.ensure_api_token()
    return render_template("auth/profile.html", form=form)


@auth_bp.route("/password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.old_password.data):
            form.old_password.errors.append("当前密码不正确")
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash("密码已修改，下次登录请使用新密码。", "success")
            return redirect(url_for("auth.profile"))

    return render_template("auth/change_password.html", form=form)
