import re
from typing import Literal
from pydantic import BaseModel, EmailStr, Field, ValidationError, field_validator, model_validator

SAFE_TEXT = re.compile(r"^[A-Za-z0-9 ,.\-()/]*$")


def _safe_text(value: str, label: str) -> str:
    value = (value or "").strip()
    if not SAFE_TEXT.match(value):
        raise ValueError(f"{label} may only contain letters, numbers, spaces and , . - ( ) /")
    return value


class RegisterSchema(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    email: EmailStr
    password: str
    confirm_password: str

    @field_validator("name")
    @classmethod
    def clean_name(cls, v):
        v = v.strip()
        if not re.match(r"^[A-Za-z .'-]{2,50}$", v):
            raise ValueError("Name may only contain letters and spaces.")
        return v

    @field_validator("email")
    @classmethod
    def lower_email(cls, v):
        return v.lower()

    @field_validator("password")
    @classmethod
    def strong_password(cls, v):
        if len(v) < 8 or len(v) > 64 or not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("Use 8-64 characters with at least one letter and one number.")
        return v

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class ProfileSchema(BaseModel):
    age: int = Field(ge=10, le=100)
    gender: Literal["male", "female"]
    height_cm: float = Field(ge=100, le=250)
    weight_kg: float = Field(ge=20, le=300)
    target_weight_kg: float = Field(ge=20, le=300)
    activity_level: Literal["sedentary", "light", "moderate", "active", "very_active"]
    diet_type: Literal["veg", "non_veg", "eggetarian", "vegan", "jain"]
    region: Literal["any", "north", "south", "east", "west"] = "any"
    medical_conditions: str = Field(default="", max_length=300)
    allergies: str = Field(default="", max_length=200)
    timeline_weeks: int = Field(default=12, ge=2, le=104)

    @field_validator("medical_conditions")
    @classmethod
    def clean_conditions(cls, v):
        return _safe_text(v, "Medical conditions")

    @field_validator("allergies")
    @classmethod
    def clean_allergies(cls, v):
        return _safe_text(v, "Allergies")

    @model_validator(mode="after")
    def plausible_body(self):
        bmi = self.weight_kg / (self.height_cm / 100) ** 2
        if not 12 <= bmi <= 60:
            raise ValueError("Your height and weight don't look consistent. Please re-check both.")
        return self


def validate(schema, data):
    """Returns (model, {}) on success or (None, {field: message}) on failure."""
    try:
        return schema(**data), {}
    except ValidationError as exc:
        errors = {}
        for err in exc.errors():
            field = str(err["loc"][0]) if err["loc"] else "form"
            errors.setdefault(field, err["msg"].removeprefix("Value error, "))
        return None, errors


def format_errors(errors):
    return [msg if field == "form" else f"{field.replace('_', ' ').capitalize()}: {msg}"
            for field, msg in errors.items()]