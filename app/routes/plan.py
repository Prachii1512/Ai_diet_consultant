import json
from flask import Blueprint, render_template, redirect, url_for, flash
from flask_jwt_extended import jwt_required
from app.extensions import db
from app.models import DietPlan
from app.services import nutrition_calc as nc, safety
from app.services.llm_service import generate_plan, LLMError
from app.utils import get_current_user, utcnow_naive

plan_bp = Blueprint("plan", __name__)
COOLDOWN_SECONDS = 30


@plan_bp.route("/plan/generate", methods=["POST"])
@jwt_required()
def generate():
    user = get_current_user()
    if not user.profile:
        flash("Please complete your health profile first.", "warning")
        return redirect(url_for("profile.edit"))

    last = user.plans.order_by(DietPlan.created_at.desc()).first()
    if last and (utcnow_naive() - last.created_at).total_seconds() < COOLDOWN_SECONDS:
        flash("Please wait a few seconds before generating another plan.", "warning")
        return redirect(url_for("main.dashboard"))

    p = nc.profile_to_dict(user.profile)
    check = safety.check_profile(p)
    if not check.ok:
        for msg in check.errors:
            flash(msg, "danger")
        return redirect(url_for("profile.edit"))

    metrics = nc.build_metrics(p, check.effective_weeks)
    try:
        plan = generate_plan(p, metrics, check)
    except LLMError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("main.dashboard"))

    record = DietPlan(
        user_id=user.id, bmi=metrics["bmi"], target_bmi=metrics["target_bmi"],
        daily_calories=metrics["calories"], plan_json=json.dumps(plan),
        safety_notes="\n".join(check.warnings + check.notes),
    )
    db.session.add(record)
    db.session.commit()
    return redirect(url_for("plan.view", plan_id=record.id))


@plan_bp.route("/plan/<int:plan_id>")
@jwt_required()
def view(plan_id):
    user = get_current_user()
    record = DietPlan.query.filter_by(id=plan_id, user_id=user.id).first_or_404()  # ownership check
    return render_template("plan.html", record=record, plan=json.loads(record.plan_json),
                           notes=[n for n in record.safety_notes.split("\n") if n])