from urllib.parse import urlparse
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, EqualTo, Length, Optional, Regexp

from extensions import db
from models import User

auth_bp = Blueprint("auth", __name__)


def is_safe_url(target: str) -> bool:
    """Allow redirects only to local relative paths."""
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc and target.startswith("/")


def redirect_to_role_dashboard(user: User):
    """Redirect authenticated user to their role-specific dashboard."""
    if user.role == "admin":
        return redirect(url_for("admin.dashboard"))
    if user.role == "worker":
        return redirect(url_for("worker.dashboard"))
    return redirect(url_for("citizen.dashboard"))


class RegisterForm(FlaskForm):
    full_name = StringField(
        "Full Name",
        validators=[DataRequired(), Length(min=2, max=120)],
    )
    email = StringField(
        "Email Address",
        validators=[
            DataRequired(),
            Length(max=150),
            Regexp(
                r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
                message="Please enter a valid email address.",
            ),
        ],
    )
    phone = StringField(
        "Contact Number",
        validators=[DataRequired(), Length(min=7, max=20)],
    )
    address = TextAreaField(
        "Address",
        validators=[DataRequired(), Length(min=5, max=255)],
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=6, max=128)],
    )
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match."),
        ],
    )
    submit = SubmitField("Create Citizen Account")


class LoginForm(FlaskForm):
    email = StringField(
        "Email Address",
        validators=[
            DataRequired(),
            Length(max=150),
            Regexp(
                r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
                message="Please enter a valid email address.",
            ),
        ],
    )
    password = PasswordField("Password", validators=[DataRequired()])
    remember_me = BooleanField("Remember Me")
    submit = SubmitField("Login")


class ProfileForm(FlaskForm):
    full_name = StringField(
        "Full Name",
        validators=[DataRequired(), Length(min=2, max=120)],
    )
    phone = StringField(
        "Contact Number",
        validators=[DataRequired(), Length(min=7, max=20)],
    )
    address = TextAreaField(
        "Address",
        validators=[DataRequired(), Length(min=5, max=255)],
    )
    current_password = PasswordField("Current Password", validators=[Optional()])
    new_password = PasswordField(
        "New Password",
        validators=[Optional(), Length(min=6, max=128)],
    )
    confirm_new_password = PasswordField(
        "Confirm New Password",
        validators=[
            Optional(),
            EqualTo("new_password", message="New passwords must match."),
        ],
    )
    submit = SubmitField("Update Profile")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect_to_role_dashboard(current_user)

    form = RegisterForm()
    if form.validate_on_submit():
        normalized_email = form.email.data.strip().lower()
        existing_user = User.query.filter_by(email=normalized_email).first()
        if existing_user:
            flash("An account with this email address already exists.", "danger")
            return render_template("auth/register.html", form=form)

        user = User(
            full_name=form.full_name.data.strip(),
            email=normalized_email,
            phone=form.phone.data.strip(),
            address=form.address.data.strip(),
            role="citizen",
            is_active=True,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        flash("Registration successful! You can now log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect_to_role_dashboard(current_user)

    form = LoginForm()
    if form.validate_on_submit():
        normalized_email = form.email.data.strip().lower()
        user = User.query.filter_by(email=normalized_email).first()

        if user is None or not user.check_password(form.password.data):
            flash("Invalid email address or password.", "danger")
            return render_template("auth/login.html", form=form)

        if not user.is_active:
            flash(
                "Your account has been deactivated. Please contact an administrator.",
                "warning",
            )
            return render_template("auth/login.html", form=form)

        login_user(user, remember=form.remember_me.data)
        flash(f"Welcome back, {user.full_name}!", "success")

        next_page = request.args.get("next")
        if is_safe_url(next_page):
            return redirect(next_page)
        return redirect_to_role_dashboard(user)

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out securely.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        if form.new_password.data:
            if not form.current_password.data or not current_user.check_password(
                form.current_password.data
            ):
                flash("Current password is incorrect.", "danger")
                return render_template("auth/profile.html", form=form)
            current_user.set_password(form.new_password.data)

        current_user.full_name = form.full_name.data.strip()
        current_user.phone = form.phone.data.strip()
        current_user.address = form.address.data.strip()
        db.session.commit()

        flash("Your profile has been updated.", "success")
        return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html", form=form)
