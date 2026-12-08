from flask import Blueprint, render_template
from flask_jwt_extended import jwt_required
from sqlalchemy import func
from app.extensions import db
from app.models import DietPlan, MealLog
from app.services import nutrition_calc as nc, safety
from app.utils import get_current_user, ist_day_start_utc

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/dashboard")
@jwt_required()
def dashboard():
    user = get_current_user()
    profile = user.profile
    metrics, check = None, None
    if profile:
        p = nc.profile_to_dict(profile)
        check = safety.check_profile(p)
        metrics = nc.build_metrics(p, check.effective_weeks)

    latest_plan = user.plans.order_by(DietPlan.created_at.desc()).first()
    recent_meals = user.meals.order_by(MealLog.created_at.desc()).limit(5).all()
    row = db.session.query(
        func.coalesce(func.sum(MealLog.total_calories), 0),
        func.coalesce(func.sum(MealLog.protein_g), 0),
        func.coalesce(func.sum(MealLog.carbs_g), 0),
        func.coalesce(func.sum(MealLog.fat_g), 0),
    ).filter(MealLog.user_id == user.id, MealLog.created_at >= ist_day_start_utc()).one()
    today = {"calories": round(row[0]), "protein": round(row[1]),
             "carbs": round(row[2]), "fat": round(row[3])}

    return render_template("dashboard.html", user=user, profile=profile, metrics=metrics,
                           check=check, plan=latest_plan, meals=recent_meals, today=today)