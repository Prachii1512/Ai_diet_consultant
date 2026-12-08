from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app.services import chat_service, nutrition_calc as nc
from app.services.llm_service import LLMError
from app.utils import get_current_user

chat_bp = Blueprint("chat", __name__)


@chat_bp.route("/chat", methods=["POST"])
@jwt_required()
def ask():
    user = get_current_user()
    body = request.get_json(silent=True) or {}
    message = str(body.get("message", "")).strip()
    if not message:
        return jsonify({"error": "Please type a question."}), 400
    if len(message) > chat_service.MAX_MESSAGE:
        return jsonify({"error": f"Please keep it under {chat_service.MAX_MESSAGE} characters."}), 400

    context = ""
    if user.profile:
        p = nc.profile_to_dict(user.profile)
        context = (f"{p['diet_type']} diet, BMI {nc.calculate_bmi(p['weight_kg'], p['height_cm'])}, "
                   f"conditions: {p['medical_conditions'] or 'none'}")
    try:
        reply = chat_service.get_reply(message, body.get("history"), context)
    except LLMError as exc:
        return jsonify({"error": str(exc)}), 503
    return jsonify({"reply": reply})