"""Adapt sufficiently complete scan observations to the existing look scorer.

The score is heuristic compatibility points, not AI confidence or a measurement.
The existing scorer weights completeness 25, colour 25, material/season 20,
style 15 and silhouette/formality 15. It uses neutral defaults for missing
evidence. We withhold the total unless a top, bottom and both colours are
observed without a review flag. Occasion and physical fit remain unavailable.
"""
from uuid import NAMESPACE_URL, uuid5

from app.ai.vision_garment_adapter import _normalize_color, _normalize_material
from app.domain.services.outfit_compatibility import LookItem, evaluate_look_compatibility


def scan_outfit_summary(garment: dict) -> dict:
    slots = {}
    candidates = garment.get("candidates") or []
    if not isinstance(candidates, list):
        candidates = []
    for candidate in candidates:
        if not isinstance(candidate, dict) or candidate.get("needs_review", True):
            continue
        category = candidate.get("category")
        slot = {"tops": "top", "bottoms": "bottom", "one_piece": "one_piece",
                "footwear": "footwear", "outerwear": "outerwear",
                "accessories": "accessories"}.get(category)
        raw_color = candidate.get("color")
        color = _normalize_color(raw_color) if isinstance(raw_color, str) else None
        raw_material = candidate.get("material")
        material = _normalize_material(raw_material) if isinstance(raw_material, str) else None
        if not slot or slot in slots or not color:
            continue
        slots[slot] = LookItem(
            item_id=uuid5(NAMESPACE_URL, f"scan-observation:{slot}"),
            source="scan", title=slot, category=category, color=color,
            material=material,
        )
    has_core = "one_piece" in slots or {"top", "bottom"} <= slots.keys()
    if garment.get("needs_review", True) or not has_core:
        return {"status": "insufficient_evidence", "reasons": [], "improvements": []}
    score = evaluate_look_compatibility(slots)
    # Category and colour rules are grounded in the observed pieces. Other
    # scorer reasons can depend on inferred category properties.
    reasons = [r for r in score.reasons if r in (
        "Complete top and bottom foundation",
        "Complete one-piece foundation",
        "Layered outerwear included",
        "Coordinated footwear included",
        "Finishing accessory included",
    ) or "color palette" in r or "color coordination" in r]
    improvements = []
    if "Contains contrasting bright colors without neutral anchor" in score.warnings:
        improvements.append("Try a neutral colour with one of the contrasting pieces.")
    return {
        "status": "rule_based", "source": "complete_look_rules",
        "points": score.total_score, "reasons": reasons, "improvements": improvements,
        "dimensions": {"colour": score.color_harmony},
        "limitations": ["Visual observations may be inaccurate.",
                        "Missing attributes use neutral defaults. Occasion and physical fit are not scored."],
    }
