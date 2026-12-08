from datetime import datetime, timezone, timedelta
from flask import abort
from flask_jwt_extended import get_jwt_identity
from .extensions import db

IST = timezone(timedelta(hours=5, minutes=30))


def get_current_user():
    from .models import User
    uid = get_jwt_identity()
    user = db.session.get(User, int(uid)) if uid else None
    if user is None:
        abort(401)
    return user


def utcnow_naive():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def ist_day_start_utc():
    """Start of today in India time, as naive UTC (matches DB timestamps)."""
    now = datetime.now(IST).replace(hour=0, minute=0, second=0, microsecond=0)
    return now.astimezone(timezone.utc).replace(tzinfo=None)


def to_ist(dt):
    if not dt:
        return ""
    return dt.replace(tzinfo=timezone.utc).astimezone(IST).strftime("%d %b, %I:%M %p")