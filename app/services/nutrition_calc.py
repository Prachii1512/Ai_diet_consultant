import math

ACTIVITY_FACTORS = {
    "sedentary": 1.2, "light": 1.375, "moderate": 1.55,
    "active": 1.725, "very_active": 1.9,
}
KCAL_PER_KG = 7700
MIN_CALORIES = {"male": 1500, "female": 1200}
MAX_LOSS_PER_WEEK = 1.0
MAX_GAIN_PER_WEEK = 0.5


def calculate_bmi(weight_kg, height_cm):
    h = height_cm / 100
    return round(weight_kg / (h * h), 1)


def bmi_category(bmi):
    """Asia-Pacific cut-offs, which are the ones used for Indian adults."""
    if bmi < 18.5:
        return "Underweight"
    if bmi < 23:
        return "Normal"
    if bmi < 25:
        return "Overweight"
    return "Obese"


def calculate_bmr(weight_kg, height_cm, age, gender):
    """Mifflin-St Jeor equation."""
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    return base + 5 if gender == "male" else base - 161


def calculate_tdee(bmr, activity_level):
    return bmr * ACTIVITY_FACTORS[activity_level]


def goal_type(weight, target):
    diff = target - weight
    if diff < -0.5:
        return "loss"
    if diff > 0.5:
        return "gain"
    return "maintain"


def calorie_target(tdee, weight, target_weight, weeks, gender):
    weekly_rate = (target_weight - weight) / max(weeks, 1)
    weekly_rate = max(-MAX_LOSS_PER_WEEK, min(MAX_GAIN_PER_WEEK, weekly_rate))
    daily_adjust = weekly_rate * KCAL_PER_KG / 7
    calories = max(MIN_CALORIES[gender], round(tdee + daily_adjust))
    return {"calories": int(calories), "weekly_rate": round(weekly_rate, 2)}


def macro_targets(calories, weight_kg, goal):
    protein_per_kg = {"loss": 1.4, "gain": 1.6, "maintain": 1.0}[goal]
    protein = round(weight_kg * protein_per_kg)
    fat = round(calories * 0.25 / 9)
    carbs = max(0, round((calories - protein * 4 - fat * 9) / 4))
    fiber = round(calories / 1000 * 14)
    return {"calories": calories, "protein_g": protein, "carbs_g": carbs,
            "fat_g": fat, "fiber_g": fiber}


def healthy_min_weight(height_cm):
    return math.ceil(18.5 * (height_cm / 100) ** 2)


PROFILE_FIELDS = ("age", "gender", "height_cm", "weight_kg", "target_weight_kg",
                  "activity_level", "diet_type", "region", "medical_conditions",
                  "allergies", "timeline_weeks")


def profile_to_dict(profile):
    return {f: getattr(profile, f) for f in PROFILE_FIELDS}


def build_metrics(p, weeks):
    bmr = calculate_bmr(p["weight_kg"], p["height_cm"], p["age"], p["gender"])
    tdee = calculate_tdee(bmr, p["activity_level"])
    goal = goal_type(p["weight_kg"], p["target_weight_kg"])
    target = calorie_target(tdee, p["weight_kg"], p["target_weight_kg"], weeks, p["gender"])
    bmi = calculate_bmi(p["weight_kg"], p["height_cm"])
    return {
        "bmi": bmi,
        "bmi_category": bmi_category(bmi),
        "target_bmi": calculate_bmi(p["target_weight_kg"], p["height_cm"]),
        "bmr": round(bmr), "tdee": round(tdee),
        "goal": goal, "weeks": weeks,
        "calories": target["calories"], "weekly_rate": target["weekly_rate"],
        "macros": macro_targets(target["calories"], p["weight_kg"], goal),
    }