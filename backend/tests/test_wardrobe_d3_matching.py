from types import SimpleNamespace
from uuid import UUID, uuid4
from unittest.mock import patch
import asyncio

import pytest

from app.api.errors import ApiError
from app.application.outfits import ComposeOutfits
from app.domain.services.analysis_rules import generate_outfit_candidates, candidate_item_ids


class Wardrobe:
    def __init__(self, records):
        self.records = records

    def get_for_user(self, *, user_id, page, page_size):
        rows = [r for r in self.records if r.user_id == user_id]
        return rows[(page - 1) * page_size:page * page_size], len(rows)


class Profiles:
    def __init__(self, preferences):
        self.preferences = preferences

    def get_profile(self, *, user_id):
        return SimpleNamespace(preferences=self.preferences, style_profile={})


def garment(owner, n, category, **extra):
    return SimpleNamespace(id=UUID(int=n), user_id=owner, category=category,
                           name=f"Piece {n}", color="navy", material=None,
                           fit=None, fit_confidence=None, is_favorite=False,
                           image_ref=None, **extra)


def test_required_survives_limits_and_order():
    rows = [SimpleNamespace(id=str(i), category=cat)
            for cat, start in (("tops", 1), ("bottoms", 20), ("footwear", 40),
                               ("outerwear", 60), ("accessories", 80))
            for i in range(start, start + 10)]
    required = frozenset({"10", "49"})
    priority = {r.id: int(r.id) for r in rows}
    first = generate_outfit_candidates(rows, required_ids=required, priority=priority)
    second = generate_outfit_candidates(rows[::-1], required_ids=required, priority=priority)
    assert first == second and 0 < len(first) <= 25
    assert all(required <= set(candidate_item_ids(c)) for c in first)
    assert len({candidate_item_ids(c) for c in first}) == len(first)
    assert generate_outfit_candidates(rows, required_ids=frozenset({"1", "2"}), priority=priority) == []


def test_compose_ownership_missing_and_context():
    owner, other = uuid4(), uuid4()
    rows = [garment(owner, n, "tops") for n in range(1, 9)]
    rows += [garment(owner, 20, "bottoms"), garment(owner, 30, "footwear"),
             garment(other, 99, "tops")]
    use = ComposeOutfits(wardrobe_items=Wardrobe(rows), user_state=Profiles({}))
    async def run(ids, repo=use):
        return await repo.execute(user_id=owner, required_item_ids=ids,
                                  occasion="work", fit="relaxed", weather_context="cold")
    with patch("app.ai.llm_backend.is_available", side_effect=AssertionError("provider called")):
        result, reason = asyncio.run(run([UUID(int=8)]))
    assert reason is None and result.candidates
    assert all(str(UUID(int=8)) in c.snapshot["selectedItemIds"] for c in result.candidates)
    assert result.occasion == "work" and result.weatherContext == "cold"
    with pytest.raises(ApiError) as exc:
        asyncio.run(run([UUID(int=99)]))
    assert exc.value.status_code == 404
    sparse = ComposeOutfits(wardrobe_items=Wardrobe(rows[:1]), user_state=Profiles({}))
    assert asyncio.run(run([UUID(int=1)], sparse))[1] == "missing_required_category"


def test_privacy_disabled_profile_does_not_change_matching():
    owner = uuid4()
    rows = [garment(owner, 1, "tops"), garment(owner, 2, "bottoms")]
    def compose(prefs):
        return asyncio.run(ComposeOutfits(wardrobe_items=Wardrobe(rows),
            user_state=Profiles(prefs)).execute(user_id=owner,
                required_item_ids=[UUID(int=1)], occasion="work"))[0]
    baseline = compose({})
    disabled = compose({"privacy_controls": {"persistentPersonalization": False,
                         "crossTabPersonalization": False},
                         "preferred_occasions": ["formal"], "preferred_fits": ["slim"]})
    assert baseline.candidates[0].snapshot == disabled.candidates[0].snapshot

def test_saved_snapshot_replays_after_garment_deletion():
    from app.application.saved_looks import SaveRecommendation
    from unittest.mock import Mock
    owner, item = uuid4(), uuid4()
    wardrobe, saved, signals, knowledge = Mock(), Mock(), Mock(), Mock()
    wardrobe.get_by_id.return_value = object()
    saved.get_by_idempotency.return_value = None
    args = dict(user_id=owner, look_id=None, title="Work outfit",
                snapshot={"selectedItemIds": [str(item)], "components": [{"id": str(item), "name": "Original"}]},
                source_context="outfit", idempotency_key="save-1")
    record = SimpleNamespace(id=uuid4(), look_id=None, title=args["title"],
                             source_context="outfit", snapshot=args["snapshot"])
    saved.insert.return_value = record
    use = SaveRecommendation(saved_looks=saved, signals=signals,
                             knowledge=knowledge, wardrobe_items=wardrobe)
    original, created = use(**args)
    assert created
    wardrobe.get_by_id.return_value = None
    saved.get_by_idempotency.return_value = record
    replay, created = use(**args)
    assert not created and replay.id == original.id
    assert replay.snapshot["components"][0]["name"] == "Original"
    signals.insert_look_saved.assert_called_once()
    saved.get_by_idempotency.return_value = None
    with pytest.raises(ApiError) as exc:
        use(**{**args, "idempotency_key": "save-2"})
    assert exc.value.status_code == 404


def test_wear_replay_does_not_require_deleted_garments():
    from datetime import datetime, timezone
    from unittest.mock import Mock
    from app.application.wardrobe import LogWearEvents
    owner, item = uuid4(), uuid4()
    now = datetime.now(timezone.utc)
    group = SimpleNamespace(id=uuid4(), user_id=owner, idempotency_key="wear-1",
                            item_ids=[str(item)], worn_at=now, saved_look_id=None)
    event = SimpleNamespace(wear_group_id=group.id)
    groups, wears, wardrobe = Mock(), Mock(), Mock()
    groups.get_by_idempotency.return_value = group
    wears.get_by_idempotency.return_value = [event]
    use = LogWearEvents(wardrobe=wardrobe, wears=wears, groups=groups)
    rows, created = use(user_id=owner, item_ids=[item], worn_at=None, idempotency_key="wear-1")
    assert rows == [event] and not created
    wardrobe.get_by_id.assert_not_called()
    with pytest.raises(ApiError) as exc:
        use(user_id=owner, item_ids=[uuid4()], worn_at=None, idempotency_key="wear-1")
    assert exc.value.status_code == 409

def test_explicit_color_explanation_respects_privacy():
    owner = uuid4()
    rows = [garment(owner, 1, "tops"), garment(owner, 2, "bottoms")]
    prefs = {"explicit_style_preferences": {"preferredColors": ["navy"]}}
    def compose(p):
        result, _ = asyncio.run(ComposeOutfits(wardrobe_items=Wardrobe(rows),
            user_state=Profiles(p)).execute(user_id=owner, required_item_ids=[UUID(int=1)]))
        return result.candidates[0].reasons
    assert "Includes a color you explicitly prefer." in compose(prefs)
    assert "Includes a color you explicitly prefer." not in compose({
        **prefs, "privacy_controls": {"persistentPersonalization": False,
                                    "crossTabPersonalization": False}})

def test_fit_evidence_and_private_preferences():
    owner = uuid4()
    rows = [garment(owner, 1, "tops"), garment(owner, 2, "bottoms")]
    rows[0].fit, rows[0].fit_confidence = "slim", 0.9
    prefs = {"preferred_fits": ["slim"]}
    def reasons(p):
        result, _ = asyncio.run(ComposeOutfits(wardrobe_items=Wardrobe(rows),
            user_state=Profiles(p)).execute(user_id=owner, required_item_ids=[UUID(int=1)]))
        return result.candidates[0].reasons
    assert "Piece 1 has recorded fit matching a preference." in reasons(prefs)
    assert "Piece 1 has recorded fit matching a preference." not in reasons({
        **prefs, "privacy_controls": {"persistentPersonalization": False,
                                    "crossTabPersonalization": False}})
    rows[0].fit_confidence = None
    assert "Piece 1 has recorded fit matching a preference." not in reasons(prefs)

def test_practical_restrictions_remain_unconfirmed_without_verified_composition():
    from dataclasses import replace
    from app.domain.services.context_builder import ContextBuilder
    from app.domain.services.decision_context import OwnerScope
    from app.domain.services.personalization_evaluation import (
        build_personalization_candidate_from_wardrobe_item, evaluate_personalization,
    )
    from app.domain.services.appearance_evaluation import SUPPORTED_INCOMPATIBLE
    owner = uuid4()
    item = garment(owner, 1, "tops")
    item.material = "leather"
    candidate = replace(build_personalization_candidate_from_wardrobe_item(item),
                        material_composition_verified=False)
    def evaluate(prefs):
        context = ContextBuilder.build(owner=OwnerScope.authenticated(str(owner)),
                                       preferences=prefs)
        return evaluate_personalization(context, candidate).practical_preference_alignment
    visible = evaluate({"practical_restrictions": "no_leather"})
    assert "lifestyle.practical_restrictions" in visible.consumed_personal_fields
    assert visible.status != SUPPORTED_INCOMPATIBLE
    hidden = evaluate({"practical_restrictions": "no_leather",
                       "privacy_controls": {"persistentPersonalization": False,
                                            "crossTabPersonalization": False}})
    assert "lifestyle.practical_restrictions" not in hidden.consumed_personal_fields
