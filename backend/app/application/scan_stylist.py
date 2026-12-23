"""Contextual outfit guidance. Answers describe this scan, never profile traits."""
from app.domain.style_preferences import ExplicitStylePreferences

OPTIONS = {
    "comfort": ("Too tight", "Just right", "Too loose", "Not sure"),
    "occasion": ("Daily", "Work", "Date", "Outing", "Event", "Travel", "Other"),
    "style": ("Casual", "Smart", "Street", "Minimal", "Classic", "Trendy"),
}
SKIPPED = "Skipped"


def scan_stylist_view(analysis: dict, answers: dict, preferences: dict | None = None) -> dict:
    """Only explicit answers and recognized explicit style preferences inform guidance."""
    effective = dict(answers)
    origins = {key: "answer" for key in answers if answers[key] != SKIPPED}
    explicit = ExplicitStylePreferences.from_preferences(preferences or {}).preferred_aesthetics
    if "style" not in effective and explicit:
        aliases = {"minimalist": "Minimal"}
        matches = list(dict.fromkeys(
            [v for v in OPTIONS["style"] if v.lower() in explicit]
            + [label for code, label in aliases.items() if code in explicit]
        ))
        if len(matches) == 1:
            effective["style"] = matches[0]
            origins["style"] = "profile"
    garment = analysis.get("garment") or {}
    candidates = garment.get("candidates") or []
    observations = [
        " ".join(str(c[k]) for k in ("color", "subcategory", "category") if isinstance(c.get(k), str) and c[k])
        for c in candidates if isinstance(c, dict) and not c.get("needs_review", True)
    ]
    suggestions = []
    comfort = effective.get("comfort")
    if comfort == "Too tight":
        suggestions.append("Try a roomier cut or a stretchier alternative to the uncomfortable piece.")
    elif comfort == "Too loose":
        suggestions.append("Try a more structured layer or a closer-fitting alternative.")
    occasion = effective.get("occasion")
    if occasion == "Work":
        suggestions.append("For work, consider a structured layer if it suits your workplace dress code.")
    elif occasion == "Travel":
        suggestions.append("For travel, consider comfortable footwear and a removable layer.")
    elif occasion in ("Date", "Event"):
        suggestions.append("For this occasion, consider one finishing accessory that fits the dress code.")
    style = effective.get("style")
    if style and style != SKIPPED:
        suggestions.append(f"Use your {style.lower()} preference when choosing any alternative pieces.")
    return {
        "answers": answers, "effectiveAnswers": effective, "answerSources": origins,
        "questions": [{"key": key, "options": list(values)} for key, values in OPTIONS.items()],
        "nextQuestion": next((key for key in OPTIONS if key not in effective), None),
        "observations": [v for v in observations if v],
        "suggestions": suggestions,
    }
