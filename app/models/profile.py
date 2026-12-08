from datetime import datetime, timezone
from app.extensions import db


class HealthProfile(db.Model):
    __tablename__ = "health_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)

    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    height_cm = db.Column(db.Float, nullable=False)
    weight_kg = db.Column(db.Float, nullable=False)
    target_weight_kg = db.Column(db.Float, nullable=False)
    activity_level = db.Column(db.String(20), nullable=False)
    diet_type = db.Column(db.String(20), nullable=False)
    region = db.Column(db.String(30), default="any")
    medical_conditions = db.Column(db.String(300), default="")
    allergies = db.Column(db.String(200), default="")
    timeline_weeks = db.Column(db.Integer, default=12)

    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )