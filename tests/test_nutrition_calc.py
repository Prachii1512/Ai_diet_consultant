import pytest
from app.services import nutrition_calc as nc
from app.services import safety

BASE = {"age": 30, "gender": "male", "height_cm": 175, "weight_kg": 90,
        "target_weight_kg": 80, "timeline_weeks": 4, "medical_conditions": ""}


def test_bmi():
    assert nc.calculate_bmi(70, 175) == 22.9


def test_bmi_category_uses_indian_cutoffs():
    assert nc.bmi_category(24) == "Overweight"
    assert nc.bmi_category(25.5) == "Obese"
    assert nc.bmi_category(18) == "Underweight"


def test_bmr_male():
    assert nc.calculate_bmr(70, 175, 25, "male") == pytest.approx(1673.75, abs=0.1)


def test_calorie_floor_protects_against_crash_diets():
    result = nc.calorie_target(2000, 80, 60, 4, "male")
    assert result["calories"] == 1500
    assert result["weekly_rate"] == -1.0


def test_macros_add_up_roughly():
    m = nc.macro_targets(2000, 70, "loss")
    kcal = m["protein_g"] * 4 + m["carbs_g"] * 4 + m["fat_g"] * 9
    assert abs(kcal - 2000) < 50


def test_safety_blocks_underweight_target():
    result = safety.check_profile({**BASE, "weight_kg": 55, "target_weight_kg": 45, "height_cm": 170})
    assert not result.ok


def test_safety_extends_unrealistic_timeline():
    result = safety.check_profile(BASE)   # 10 kg in 4 weeks
    assert result.ok and result.warnings
    assert result.effective_weeks == 10


def test_safety_blocks_weight_loss_when_pregnant():
    result = safety.check_profile({**BASE, "medical_conditions": "pregnant", "timeline_weeks": 20})
    assert not result.ok


def test_safety_adds_condition_notes():
    result = safety.check_profile({**BASE, "medical_conditions": "diabetes", "timeline_weeks": 20})
    assert any("Diabetes" in n for n in result.notes)