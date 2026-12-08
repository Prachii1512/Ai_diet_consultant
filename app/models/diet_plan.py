from datetime import datetime, timezone
from app.extensions import db


class DietPlan(db.Model):
    __tablename__ = "diet_plans"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)

    bmi = db.Column(db.Float)
    target_bmi = db.Column(db.Float)
    daily_calories = db.Column(db.Integer)
    plan_json = db.Column(db.Text, nullable=False)
    safety_notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))