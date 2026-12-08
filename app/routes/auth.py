from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_jwt_extended import create_access_token, set_access_cookies, unset_jwt_cookies
from app.extensions import db
from app.models import User
from app.services.validators import RegisterSchema, validate, format_errors

auth_bp = Blueprint("auth", __name__)


def _login_response(user, target):
    resp = redirect(url_for(target))
    set_access_cookies(resp, create_access_token(identity=str(user.id)))
    return resp


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        data, errors = validate(RegisterSchema, request.form.to_dict())
        if errors:
            for msg in format_errors(errors):
                flash(msg, "danger")
            return render_template("auth/register.html", form=request.form)
        if User.query.filter_by(email=data.email).first():
            flash("An account with this email already exists.", "danger")
            return render_template("auth/register.html", form=request.form)

        user = User(name=data.name, email=data.email)
        user.set_password(data.password)
        db.session.add(user)
        db.session.commit()
        return _login_response(user, "profile.edit")
    return render_template("auth/register.html", form={})


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")   # same message for both cases
            return render_template("auth/login.html", form=request.form)
        return _login_response(user, "main.dashboard")
    return render_template("auth/login.html", form={})


@auth_bp.route("/logout", methods=["POST"])
def logout():
    resp = redirect(url_for("main.index"))
    unset_jwt_cookies(resp)
    return resp