import json
from pathlib import Path
from flask import current_app
from google import genai
from google.genai import types

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "diet_plan_prompt.txt"


class LLMError(Exception):
    pass


def get_client():
    key = current_app.config.get("GEMINI_API_KEY")
    if not key:
        raise LLMError("GEMINI_API_KEY is not configured in .env")
    return genai.Client(api_key=key)


def parse_json(text):
    if not text:
        raise ValueError("Empty response")
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    return json.loads(text)


def generate_json(contents, validator=None, temperature=0.3, attempts=2):
    """Calls Gemini asking for JSON. Retries once if the output is invalid."""
    client = get_client()
    model = current_app.config["GEMINI_MODEL"]
    last = None
    for _ in range(attempts):
        try:
            resp = client.models.generate_content(
                model=model, contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json", temperature=temperature),
            )
            data = parse_json(resp.text)
            return validator(data) if validator else data
        except Exception as exc:  # network, quota, bad JSON, blocked content
            last = exc
            current_app.logger.warning("Gemini attempt failed: %s", exc)
    raise LLMError("The AI service could not produce a valid answer. "
                   "Please try again in a minute.") from last


def _validate_plan(plan):
    if not isinstance(plan, dict):
        raise ValueError("Plan is not an object")
    meals = plan.get("meals")
    if not isinstance(meals, list) or not meals:
        raise ValueError("Plan has no meals")
    for meal in meals:
        if not isinstance(meal.get("items"), list):
            raise ValueError("Meal without items")
    for key in ("seasonal_produce", "foods_to_avoid", "weekly_plan", "monthly_goals", "lifestyle_tips"):
        plan.setdefault(key, [])
    plan.setdefault("summary", "")
    return plan


def build_prompt(p, metrics, safety):
    text = PROMPT_PATH.read_text(encoding="utf-8")
    m = metrics["macros"]
    values = {
        "age": p["age"], "gender": p["gender"], "height": p["height_cm"],
        "weight": p["weight_kg"], "target_weight": p["target_weight_kg"],
        "bmi": metrics["bmi"], "target_bmi": metrics["target_bmi"],
        "diet_type": p["diet_type"], "region": p["region"],
        "conditions": p["medical_conditions"] or "None",
        "allergies": p["allergies"] or "None",
        "weeks": metrics["weeks"], "goal": metrics["goal"],
        "calories": m["calories"], "protein": m["protein_g"],
        "carbs": m["carbs_g"], "fat": m["fat_g"], "fiber": m["fiber_g"],
        "medical_notes": " ".join(n for n in safety.notes if "not medical advice" not in n) or "None",
    }
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", str(v))
    return text


def generate_plan(profile, metrics, safety):
    prompt = build_prompt(profile, metrics, safety)
    plan = generate_json(prompt, validator=_validate_plan, temperature=0.4)
    # Never trust the model with the maths: targets come from our own calculator.
    plan["daily_targets"] = metrics["macros"]
    return plan