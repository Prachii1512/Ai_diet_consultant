import io
import json
import uuid
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageOps
from google.genai import types
from .llm_service import generate_json

BASE = Path(__file__).resolve().parent.parent
PROMPT_PATH = BASE / "prompts" / "meal_analysis_prompt.txt"
FOODS_PATH = BASE / "data" / "indian_foods.json"
MAX_SIDE = 1024
CONFIDENCE_THRESHOLD = 0.5


class VisionError(Exception):
    pass


@lru_cache(maxsize=1)
def _foods():
    return json.loads(FOODS_PATH.read_text(encoding="utf-8"))


def prepare_image(file_storage) -> bytes:
    """Verify it's a real image, fix rotation, strip EXIF (GPS), resize, re-encode."""
    try:
        Image.open(file_storage.stream).verify()
        file_storage.stream.seek(0)
        img = ImageOps.exif_transpose(Image.open(file_storage.stream)).convert("RGB")
        img.thumbnail((MAX_SIDE, MAX_SIDE))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=85)
        return buf.getvalue()
    except Exception:
        raise VisionError("That file is not a valid image. Please upload a JPG, PNG or WEBP photo.")


def save_image(image_bytes, folder) -> str:
    name = f"{uuid.uuid4().hex}.jpg"
    (Path(folder) / name).write_bytes(image_bytes)
    return name


def _num(value, lo, hi):
    try:
        return max(lo, min(hi, float(value)))
    except (TypeError, ValueError):
        return 0.0


def _reference(name):
    name = name.lower()
    matches = [k for k in _foods() if k.replace("_", " ") in name]
    if not matches:
        return None
    best = max(matches, key=len)
    return {"matched": best.replace("_", " "), **_foods()[best]}


def analyze_meal(image_bytes: bytes) -> dict:
    prompt = PROMPT_PATH.read_text(encoding="utf-8")
    data = generate_json(
        [types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"), prompt],
        temperature=0.2,
    )
    confidence = _num(data.get("confidence"), 0, 1) if isinstance(data, dict) else 0
    raw_items = data.get("items") if isinstance(data, dict) else None
    if not data.get("is_food") or not raw_items or confidence < CONFIDENCE_THRESHOLD:
        raise VisionError("I couldn't clearly identify food in this photo. "
                          "Please retake it in good light with the whole plate visible.")

    items = []
    for raw in raw_items[:12]:
        item = {
            "name": str(raw.get("name", "Unknown"))[:60],
            "portion": str(raw.get("portion", ""))[:60],
            "calories": _num(raw.get("calories"), 0, 2500),
            "protein_g": _num(raw.get("protein_g"), 0, 200),
            "carbs_g": _num(raw.get("carbs_g"), 0, 400),
            "fat_g": _num(raw.get("fat_g"), 0, 250),
            "fiber_g": _num(raw.get("fiber_g"), 0, 60),
        }
        # Consistency check: calories should roughly match 4P + 4C + 9F
        macro_kcal = 4 * item["protein_g"] + 4 * item["carbs_g"] + 9 * item["fat_g"]
        if macro_kcal > 0 and abs(item["calories"] - macro_kcal) / macro_kcal > 0.35:
            item["calories"] = macro_kcal
            item["adjusted"] = True
        item["reference"] = _reference(item["name"])
        items.append(item)

    totals = {k: round(sum(i[k] for i in items), 1)
              for k in ("calories", "protein_g", "carbs_g", "fat_g", "fiber_g")}
    return {"items": items, "totals": totals, "confidence": round(confidence, 2),
            "notes": str(data.get("notes", ""))[:300]}