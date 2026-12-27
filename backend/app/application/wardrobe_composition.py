from app.api.errors import not_found, validation
from app.application.outfits import _preferred_occasions, _requested_weather
from app.domain.learning_controls import owner_learning_controls
from app.domain.services.analysis_rules import (
    build_feedback_context, score_outfit_candidate, _candidate_members,
    _color_points, _occasion_points,
)
from app.domain.value_objects import OutfitCandidate

SLOTS = {"tops": "top_ids", "bottoms": "bottom_ids", "one_piece": "one_piece_ids",
         "footwear": "footwear_ids", "outerwear": "outerwear_ids",
         "accessories": "accessory_ids"}


def evaluate_wardrobe_draft(*, user_id, item_ids, occasion, weather, wardrobe,
                            profiles, feedback=None, saved=None, wears=None, event=None,
                            reference=None, goal=None):
    """Evaluate an explicit selection without generating or replacing garments."""
    if len(set(item_ids)) != len(item_ids) or len(item_ids) > len(SLOTS):
        raise validation([{"field": "itemIds", "error": "Duplicate or excessive items"}])
    profile = profiles.get_profile(user_id=user_id)
    raw_exclusions = (getattr(profile, "preferences", {}) or {}).get("recommendation_exclusions", {}) if profile else {}
    excluded_ids = frozenset(raw_exclusions.get("wardrobe_item_ids", ())) if isinstance(raw_exclusions, dict) else frozenset()
    records = []
    slots = {}
    for item_id in item_ids:
        if str(item_id) in excluded_ids:
            raise validation([{"field": "itemIds", "error": "An explicitly excluded wardrobe item cannot be selected"}])
        item = wardrobe.get_by_id(user_id=user_id, item_id=item_id)
        if item is None:
            raise not_found()
        if item.category not in SLOTS or SLOTS[item.category] in slots:
            raise validation([{"field": "itemIds", "error": "One garment per supported slot"}])
        slots[SLOTS[item.category]] = (str(item.id),)
        records.append(item)
    missing = [] if "one_piece_ids" in slots else [
        c for c in ("tops", "bottoms") if SLOTS[c] not in slots
    ]
    if not records:
        return {"complete": False, "status": "incomplete", "missing": missing,
                "reasons": [], "snapshot": None}
    learning = owner_learning_controls(profiles, user_id)
    context = build_feedback_context(user_id=user_id, feedback=feedback, saved_looks=saved,
                                     wears=wears, learning=learning, profiles=profiles)
    occasions = [occasion] if occasion else []
    if occasion in ("interview", "workplace"):
        occasions.append("office")
    goal_palette = None
    if goal:
        from app.ai import intent
        detected = intent.detect_occasion(goal)
        if detected and not occasion:
            occasions.append(detected)
        # Match the existing ComposeOutfits query palette vocabulary.
        text = goal.lower()
        if "monochrome" in text or "black and white" in text:
            goal_palette = "monochrome"
        elif any(word in text for word in ("earth", "brown", "olive", "tan")):
            goal_palette = "earth tones"
        elif "pastel" in text:
            goal_palette = "pastel"
        elif "contrast" in text:
            goal_palette = "high contrast"
    if event is not None:
        event_code = {"business": "office", "casual": "casual", "date": "date",
                      "party": "party"}.get(event.event_type)
        if event_code and event_code not in occasions:
            occasions.append(event_code)
    occasions.extend(o for o in _preferred_occasions(user_state=profiles, user_id=user_id)
                     if isinstance(o, str) and o not in occasions)
    from types import SimpleNamespace
    lookup = {str(r.id): SimpleNamespace(id=str(r.id), category=r.category, color=r.color,
              material=r.material, fit=r.fit, fit_confidence=r.fit_confidence,
              is_favorite=learning.allows_undated and r.is_favorite) for r in records}
    resolved = None
    try:
        from app.domain.services.context_builder import ContextBuilder
        from app.domain.services.decision_context import OwnerScope
        if profile is not None:
            resolved = ContextBuilder.build(owner=OwnerScope.authenticated(str(user_id)),
                style_profile=getattr(profile, "style_profile", {}) or {},
                preferences=profile.preferences or {})
    except (AttributeError, TypeError, ValueError):
        pass
    candidate = OutfitCandidate(**slots)
    scored = score_outfit_candidate(candidate, lookup, frozenset(),
        occasions, preferred_fit=(resolved.context.preferences.preferred_fits or (None,))[0]
        if resolved else None, preferred_palette=goal_palette,
        feedback_context=context, weather_context=_requested_weather(weather))
    members = _candidate_members(candidate, lookup)
    reasons = ["Selected garments retained."]
    color_points = _color_points(members)
    if color_points > 0:
        reasons.append("Recorded colors meet the existing harmony rule.")
    elif color_points < 0:
        reasons.append("The recorded colors may need review under the harmony rule.")
    else:
        reasons.append("There is insufficient color information for a color comparison.")
    requested_codes = [occasion] if occasion else []
    if occasion == "interview":
        requested_codes.append("office")
    if _occasion_points(members, requested_codes) > 0:
        reasons.append("The selected categories support the requested occasion.")
    if resolved is not None:
        from dataclasses import replace
        from app.domain.services.analysis_rules import _usable_fit_evidence
        from app.domain.services.color_evaluation import (
            resolve_color_identities, evaluate_color_preference_alignment,
        )
        from app.domain.services.personalization_evaluation import (
            build_personalization_candidate_from_wardrobe_item, evaluate_personalization,
        )
        from app.domain.services.appearance_evaluation import (
            SUPPORTED_COMPATIBLE, SUPPORTED_INCOMPATIBLE,
        )
        explicit = resolved.context.preferences.explicit_style_preferences
        colors = evaluate_color_preference_alignment(
            resolve_color_identities([r.color for r in records], None),
            preferred_colors=explicit.preferred_colors or (), disliked_colors=explicit.disliked_colors or ())
        if colors.match_kind == "exact":
            reasons.append("Includes a color you explicitly prefer.")
        elif colors.match_kind in ("disliked_exact", "disliked_alias"):
            reasons.append("Includes a color you marked as disliked.")
        if explicit.never_recommend_aesthetics:
            from app.domain.style_preferences import item_matches_excluded_aesthetics
            for record in records:
                if item_matches_excluded_aesthetics(
                    style_tags=getattr(record, "style_tags", None),
                    ffo_concepts=getattr(record, "ffo_concepts", None),
                    excluded_aesthetics=explicit.never_recommend_aesthetics,
                ):
                    reasons.append(f"Review {record.name} against your never-recommend aesthetic preference.")
        for record in records:
            piece = build_personalization_candidate_from_wardrobe_item(record)
            if not _usable_fit_evidence(record.fit, record.fit_confidence):
                piece = replace(piece, fits=())
            piece = replace(piece, material_composition_verified=False)
            alignment = evaluate_personalization(resolved, piece)
            if (alignment.explicit_preference_alignment.status == SUPPORTED_COMPATIBLE
                    and piece.fits and {"preferred_fit", "preferred_fit_by_category"}.intersection(
                        alignment.explicit_preference_alignment.reasons)):
                reasons.append(f"{record.name} has recorded fit matching a preference.")
            if alignment.practical_preference_alignment.status == SUPPORTED_INCOMPATIBLE:
                reasons.append(f"Review {record.name} against your practical preferences.")
    if missing:
        reasons.append("Add the missing core pieces to complete this combination.")
    components = [{"id": str(r.id), "name": r.name, "category": r.category,
                   "color": r.color, "material": r.material} for r in records]
    snapshot = None if missing else {
        "title": "My outfit", "components": components,
        "selectedItemIds": [str(r.id) for r in records],
        "selectedOccasion": occasion or "", "weatherContext": weather,
        "reasons": reasons,
        **({"eventContext": {"id": str(event.id), "type": event.event_type,
                             "date": event.event_date.isoformat()}} if event else {}),
        **({"inspirationReference": reference} if reference else {}),
        **({"stylingGoal": goal} if goal else {}),
    }
    return {"complete": not missing, "status": "incomplete" if missing else "evaluated",
            "evaluationScore": scored.score,
            "missing": missing, "reasons": reasons,
            "snapshot": snapshot}


def match_reference(snapshot, items):
    """Compare recorded attributes only. No visual equivalence is inferred."""
    result = []
    for component in snapshot.get("components", []):
        if not isinstance(component, dict):
            continue
        category = component.get("category")
        matches = []
        for item in items:
            if category not in SLOTS or item.category != category:
                continue
            exact = bool(component.get("color") and component.get("material")
                         and item.color == component["color"]
                         and component["material"] != "unknown"
                         and item.material == component["material"])
            matches.append({"id": str(item.id), "kind": "recorded_match" if exact else "alternative"})
        matches.sort(key=lambda x: (x["kind"] != "recorded_match", x["id"]))
        result.append({"reference": component, "matches": matches,
                       "supported": category in SLOTS})
    return result


def resolve_discovery_reference(*, look_id, user_id, candidates, wardrobe, profiles=None):
    """Resolve only a currently eligible, non-synthetic Discovery catalog look."""
    from app.application.candidate_retrieval import RetrieveProductCandidates
    from app.application.complete_looks import AssembleCompleteLooks
    result = AssembleCompleteLooks(
        RetrieveProductCandidates(candidates), wardrobe, user_state_repo=profiles,
    )(
        user_id=user_id, allow_wardrobe=False, include_synthetic=False, limit=50)
    look = next((r for r in result.looks if r.look_id == look_id
                 and not r.contains_synthetic_fixtures
                 and all(i.source == "catalog" and not i.is_synthetic and not i.is_fixture
                         for i in r.slots.values())), None)
    if look is None:
        raise not_found()
    return {"id": look.look_id, "source": "discovery_complete_look",
            "components": [{"id": str(i.item_id), "name": i.title, "category": i.category,
                            "color": i.color, "material": i.material, "source": i.source}
                           for i in look.slots.values()]}


def recorded_outfit_usage(*, user_id, wears):
    """Count recorded multi-garment wear groups, retaining historical evidence."""
    groups = {}
    complete = False
    for page in range(1, 101):
        rows, total = wears.list_for_user(user_id=user_id, page=page, page_size=100)
        for row in rows:
            groups.setdefault(row.wear_group_id, set()).add(row.wardrobe_item_id)
        if page * 100 >= total or not rows:
            complete = page * 100 >= total
            break
    return {"outfitWearGroups": sum(len(ids) > 1 for ids in groups.values()),
            "complete": complete}
