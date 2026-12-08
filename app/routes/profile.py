from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_jwt_extended import jwt_required
from app.extensions import db
from app.models import HealthProfile
from app.services import nutrition_calc as nc, safety
from app.services.validators import ProfileSchema, validate, format_errors
from app.utils import get_current_user

profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/profile", methods=["GET", "POST"])
@jwt_required()
def edit():
    user = get_current_user()

    if request.method == "POST":
        form = request.form.to_dict()
        data, errors = validate(ProfileSchema, form)           # layer 2: schema
        if errors:
            for msg in format_errors(errors):
                flash(msg, "danger")
            return render_template("profile_form.html", form=form)

        values = data.model_dump()
        check = safety.check_profile(values)                    # layer 3: safety
        if not check.ok:
            for msg in check.errors:
                flash(msg, "danger")
            return render_template("profile_form.html", form=form)

        profile = user.profile or HealthProfile(user_id=user.id)
        for key, value in values.items():
            setattr(profile, key, value)
        db.session.add(profile)
        db.session.commit()

        for msg in check.warnings:
            flash(msg, "warning")
        flash("Profile saved. You can now generate your diet plan.", "success")
        return redirect(url_for("main.dashboard"))

    form = nc.profile_to_dict(user.profile) if user.profile else {}
    return render_template("profile_form.html", form=form)