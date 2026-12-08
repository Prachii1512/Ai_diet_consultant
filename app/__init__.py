import os
from flask import Flask, request, jsonify, redirect, url_for, flash
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from .config import Config
from .extensions import db, jwt
from .utils import to_ist


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    jwt.init_app(app)
    app.add_template_filter(to_ist, "ist")

    from .routes.main import main_bp
    from .routes.auth import auth_bp
    from .routes.profile import profile_bp
    from .routes.plan import plan_bp
    from .routes.meal import meal_bp
    from .routes.chat import chat_bp

    for bp in (main_bp, auth_bp, profile_bp, plan_bp, meal_bp, chat_bp):
        app.register_blueprint(bp)

    # ---- JWT error handling: JSON for fetch() calls, redirect for pages ----
    def _auth_failure(message):
        if request.is_json or request.headers.get("X-Requested-With") == "fetch":
            return jsonify({"error": message}), 401
        flash(message, "warning")
        return redirect(url_for("auth.login"))

    @jwt.unauthorized_loader
    def missing_token(reason):
        return _auth_failure("Please log in to continue.")

    @jwt.expired_token_loader
    def expired_token(jwt_header, jwt_data):
        return _auth_failure("Your session expired. Please log in again.")

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return _auth_failure("Invalid session. Please log in again.")

    # ---- Template globals: CSRF token + logged-in user ----
    @app.context_processor
    def inject_globals():
        user = None
        try:
            verify_jwt_in_request(optional=True)
            uid = get_jwt_identity()
            if uid:
                from .models import User
                user = db.session.get(User, int(uid))
        except Exception:
            user = None
        return {"csrf_token": request.cookies.get("csrf_access_token", ""), "current_user": user}

    # ---- Global error handlers ----
    @app.errorhandler(413)
    def too_large(e):
        return jsonify({"error": "Image too large. Maximum size is 5 MB."}), 413

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Not found"}), 404

    with app.app_context():
        from . import models  # noqa: F401
        db.create_all()

    return app