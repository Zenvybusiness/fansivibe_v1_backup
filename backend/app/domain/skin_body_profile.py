"""Manual skin, body and contextual clothing profile contracts."""

import json
import math
import re
from pathlib import Path

FIELDS = {
    "skinUndertone": "skin_undertone",
    "skinSurfaceAppearance": "skin_surface_appearance",
    "skinVisibleTexture": "skin_visible_texture",
    "skinToneEvenness": "skin_tone_evenness",
    "bodyShape": "body_shape",
    "heightCm": "height_cm",
    "shoulderWidthCm": "shoulder_width_cm",
    "chestCircumferenceCm": "chest_circumference_cm",
    "waistCircumferenceCm": "waist_circumference_cm",
    "hipCircumferenceCm": "hip_circumference_cm",
    "neckCircumferenceCm": "neck_circumference_cm",
    "upperArmCircumferenceCm": "upper_arm_circumference_cm",
    "thighCircumferenceCm": "thigh_circumference_cm",
    "inseamCm": "inseam_cm",
    "armLengthCm": "arm_length_cm",
    "torsoLengthCm": "torso_length_cm",
    "footLengthCm": "foot_length_cm",
    "torsoLegProportion": "torso_leg_proportion",
    "shoulderSlope": "shoulder_slope",
    "usualPostureAppearance": "usual_posture_appearance",
}
CHOICES = {
    "skinUndertone": ("warm", "cool", "neutral"),
    "skinSurfaceAppearance": ("matte", "balanced", "shiny", "mixed", "other"),
    "skinVisibleTexture": ("mostly_smooth", "visibly_textured", "mixed", "other"),
    "skinToneEvenness": ("mostly_even", "varied", "other"),
    "bodyShape": ("rectangle", "triangle", "inverted_triangle", "hourglass", "oval"),
    "torsoLegProportion": (
        "relatively_longer_torso", "balanced", "relatively_longer_legs", "other",
    ),
    "shoulderSlope": (
        "relatively_level", "moderately_sloped", "noticeably_sloped", "other",
    ),
    "usualPostureAppearance": (
        "mostly_upright", "shoulders_forward", "variable", "other",
    ),
}
MEASUREMENTS = frozenset(FIELDS.values()) - {FIELDS[key] for key in CHOICES}
CATEGORIES = ("tops", "bottoms", "outerwear", "footwear", "accessories")
SIZE_SYSTEMS = ("alpha", "us", "uk", "eu")
ALPHA_SIZES = ("XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL")
_FIT_SCHEMA = Path(__file__).resolve().parents[1] / "data" / "ffo" / "schemas" / "fit.schema.json"
FITS = tuple(json.loads(_FIT_SCHEMA.read_text(encoding="utf-8"))["x-values"])


def positive_cm(value: object) -> float | None:
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) and number > 0 else None


def body_proportions(style: dict) -> dict:
    ratios = {}
    for key, numerator, denominator in (
        ("waistToHipCircumference", "waistCircumferenceCm", "hipCircumferenceCm"),
        ("chestToWaistCircumference", "chestCircumferenceCm", "waistCircumferenceCm"),
        ("shoulderWidthToHeight", "shoulderWidthCm", "heightCm"),
    ):
        top = positive_cm(style.get(FIELDS[numerator]))
        bottom = positive_cm(style.get(FIELDS[denominator]))
        if top is not None and bottom is not None:
            ratio = top / bottom
            if math.isfinite(ratio) and ratio > 0:
                ratios[key] = {
                    "value": ratio, "method": "manual_cm_ratio_v1",
                    "numerator": numerator, "denominator": denominator,
                }
    return ratios


def size_key(record: dict) -> tuple[str, str, str]:
    return record["category"], record["sizeSystem"], (record.get("brand") or "").casefold()


def normalize_size(record: dict) -> dict | None:
    category = record["category"].strip().lower()
    system = record["sizeSystem"].strip().lower()
    label = record["sizeLabel"]
    brand = " ".join((record.get("brand") or "").split()) or None
    if category not in CATEGORIES or system not in SIZE_SYSTEMS:
        return None
    if label is not None:
        label = label.strip().upper()
        if system == "alpha":
            if label not in ALPHA_SIZES:
                return None
        elif re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", label) is None:
            return None
    return {"category": category, "sizeSystem": system, "sizeLabel": label, "brand": brand}
