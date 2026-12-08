import math
from dataclasses import dataclass, field
from . import nutrition_calc as nc

DISCLAIMER = ("This plan is general guidance, not medical advice. "
              "Please consult a doctor or registered dietitian before major diet changes.")

EATING_DISORDER = ("anorexia", "bulimia", "eating disorder", "binge")
PREGNANCY = ("pregnan", "breastfeeding", "lactating")
CONDITION_NOTES = {
    "diabetes": "Diabetes: plan favours low-glycaemic Indian foods. Confirm carbohydrate portions with your doctor.",
    "sugar": "Blood sugar: plan favours low-glycaemic foods. Confirm portions with your doctor.",
    "thyroid": "Thyroid: keep medicine timing consistent with meals as your doctor advised.",
    "pcos": "PCOS: plan emphasises fibre, protein and low-glycaemic carbs.",
    "hypertension": "Hypertension: plan keeps sodium low. Avoid pickles, papad and packaged snacks.",
    "blood pressure": "Blood pressure: plan keeps sodium low.",
    "bp": "Blood pressure: plan keeps sodium low.",
    "cholesterol": "Cholesterol: plan limits saturated fat and fried foods.",
    "heart": "Heart condition: plan is low in sodium and saturated fat. Follow your cardiologist's advice first.",
    "kidney": "Kidney condition: protein and potassium need medical supervision. Check this plan with your nephrologist.",
}


@dataclass
class SafetyResult:
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    effective_weeks: int = 12

    @property
    def ok(self):
        return not self.errors


def check_profile(p: dict) -> SafetyResult:
    result = SafetyResult(effective_weeks=p.get("timeline_weeks") or 12)
    weight, target, height = p["weight_kg"], p["target_weight_kg"], p["height_cm"]
    conditions = (p.get("medical_conditions") or "").lower()
    goal = nc.goal_type(weight, target)
    delta = abs(target - weight)

    # 1. Target must not be underweight
    target_bmi = nc.calculate_bmi(target, height)
    if target_bmi < 18.5:
        result.errors.append(
            f"A target of {target} kg gives a BMI of {target_bmi}, which is underweight. "
            f"Choose at least {nc.healthy_min_weight(height)} kg for your height.")

    # 2. Conditions we should not generate plans for
    if any(k in conditions for k in EATING_DISORDER):
        result.errors.append("Because of your medical history, please work with a doctor or "
                             "dietitian instead of an automated plan.")
    if goal == "loss" and any(k in conditions for k in PREGNANCY):
        result.errors.append("Weight-loss plans are not safe during pregnancy or breastfeeding. "
                             "Please ask your doctor for guidance.")
    if p["age"] < 18 and goal == "loss":
        result.errors.append("Weight-loss plans are not suitable under 18. "
                             "Please consult a paediatrician or dietitian.")

    # 3. Pace of change
    if goal != "maintain":
        limit = nc.MAX_LOSS_PER_WEEK if goal == "loss" else nc.MAX_GAIN_PER_WEEK
        rate = delta / result.effective_weeks
        if rate > limit:
            safe_weeks = math.ceil(delta / limit)
            result.warnings.append(
                f"Changing {delta:.1f} kg in {result.effective_weeks} weeks is {rate:.1f} kg/week, "
                f"faster than the safe limit of {limit} kg/week. "
                f"We extended your timeline to {safe_weeks} weeks.")
            result.effective_weeks = safe_weeks

    if goal == "gain" and nc.calculate_bmi(weight, height) >= 25:
        result.warnings.append("Your current BMI is already in the overweight range. "
                               "Consider a maintenance or fat-loss goal instead.")
    if p["age"] >= 60 and goal == "loss":
        result.warnings.append("At 60+, keep protein high and avoid rapid weight loss.")

    # 4. Condition-specific notes (also passed to the AI as constraints)
    seen = set()
    for key, note in CONDITION_NOTES.items():
        if key in conditions and note not in seen:
            seen.add(note)
            result.notes.append(note)

    result.notes.append(DISCLAIMER)
    return result