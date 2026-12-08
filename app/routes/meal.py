import json
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_jwt_extended import jwt_required
from app.extensions import db
from app.models import MealLog
from app.services import vision_service
from app.services.llm_service import LLMError
from app.services.vision_service import VisionError
from app.utils import get_current_user

meal_bp = Blueprint("meal", __name__)


@meal_bp.route("/meal/scan")
@jwt_required()
def scan():
    user = get_current_user()
    meals = user.meals.order_by(MealLog.created_at.desc()).limit(10).all()
    return render_template("meal_scan.html", meals=meals)


@meal_bp.route("/meal/analyze", methods=["POST"])
@jwt_required()
def analyze():
    user = get_current_user()
    file = request.files.get("image")
    if not file or not file.filename:
        return jsonify({"error": "No image uploaded."}), 400

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]:
        return jsonify({"error": "Only JPG, PNG or WEBP images are allowed."}), 400

    try:
        image_bytes = vision_service.prepare_image(file)
        result = vision_service.analyze_meal(image_bytes)
    except VisionError as exc:
        return jsonify({"error": str(exc)}), 422
    except LLMError as exc:
        return jsonify({"error": str(exc)}), 503

    filename = vision_service.save_image(image_bytes, current_app.config["UPLOAD_FOLDER"])
    t = result["totals"]
    db.session.add(MealLog(
        user_id=user.id, image_filename=filename, analysis_json=json.dumps(result),
        total_calories=t["calories"], protein_g=t["protein_g"], carbs_g=t["carbs_g"],
        fat_g=t["fat_g"], fiber_g=t["fiber_g"],
    ))
    db.session.commit()
    return jsonify(result)