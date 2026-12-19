"""Internal FRA-03B replay. Use the guarded disposable runner, never customer data."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from uuid import UUID

from fastapi.testclient import TestClient
import pytest

from app.application import contextual_evaluation, recommendation_intelligence
from app.application.candidate_retrieval import CandidateRetrievalResult
from app.application.decision_composition import build_shared_decision_session
from app.application.knowledge_gates import inspect_guidance_gate_dormancy
from app.data.ffo import corpus
from app.domain.services.analysis_rules import candidate_item_ids
from app.domain.services.context_builder import OwnerIsolationError
from app.domain.services.fashion_evaluation import FashionCandidateInput
from app.domain.services.outfit_evaluation import OutfitComponentInput
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.infrastructure.auth import hash_password
from app.infrastructure.db.models import UserState, Users, WardrobeItems
from app.infrastructure.db.repositories import UserStateRepositorySQL, WardrobeItemRepositorySQL
from app.main import app
from tests.conftest import db
from tests.db_safety import verify_isolated_test_target

NOW = datetime(2026, 12, 12, tzinfo=timezone.utc)
OWNER, FOREIGN = UUID(int=301), UUID(int=302)
ITEMS = {
    "T1": (311, "tops", "navy", "cotton"),
    "T2": (312, "tops", "white", "cotton"),
    "B1": (313, "bottoms", "black", "cotton"),
    "B2": (314, "bottoms", "beige", "cotton"),
    "O1": (315, "outerwear", "charcoal", "wool"),
    "F1": (316, "footwear", "black", None),
}
SCENARIOS = {
    "office": ("office", ["office"], None),
    "travel": ("travel", [], None),
    "different_preference": ("travel", ["office"], None),
    "missing_bottom": ("office", [], None),
    "incomplete_garment": ("casual", [], None),
    "budget": ("office", [], 350),
    "incomplete_person": ("casual", None, None),
    "cleared": ("travel", [], None),
}
EMAIL = "fra03b-owner@example.invalid"
PASSWORD = "Synthetic-FRA03B-Test-Only!"

@pytest.fixture(scope="session")
def migrated_db():
    """Use the already installed head, without invoking Alembic upgrade."""
    raw = os.environ["FANSIVIBE_TEST_DATABASE_URL"]
    verify_isolated_test_target(raw)
    return raw


def _a(response):
    if response.status_code != 200:
        return {"http": response.status_code, "empty": response.headers.get("x-outfit-empty-reason"),
                "error": response.json().get("error", {}).get("code") if response.content else None}
    body = response.json()
    rows = body.get("candidates", [body])
    return {"http": 200, "total": body.get("totalCandidates"), "rows": [
        {"ids": sorted(x["id"] for x in row["components"]),
         "slots": sorted(x["category"] for x in row["components"]),
         "score": row.get("scoreSemantics"), "normalized": row["matchScore"],
         "breakdown": row.get("scoreBreakdown"), "occasion": row.get("occasionExplanation"),
         "reasons": row.get("reasons"), "missing": row.get("missingPieces", [])}
        for row in rows
    ]}


def test_fra03b_comparison(db, monkeypatch):
    assert not any(x.active for x in inspect_guidance_gate_dormancy())
    source_digest = corpus.content_digest(corpus.load_documents())
    assert source_digest == "6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98"
    empty_index = corpus.build_index([])
    monkeypatch.setattr(contextual_evaluation, "default_index", lambda: empty_index)
    original_convert = recommendation_intelligence.wardrobe_item_to_look_item
    # Preserve canonical operational attributes, remove bridge concept input from assembly.
    monkeypatch.setattr(recommendation_intelligence, "wardrobe_item_to_look_item",
                        lambda item, bridge: original_convert(item))
    calls = []

    def empty_catalog(criteria, *, page_size):
        calls.append(criteria.categories)
        return CandidateRetrievalResult((), 0, 1, page_size, 0, False, False)

    with db() as session:
        session.add_all([
            Users(id=OWNER, auth_provider="email", auth_subject=EMAIL, display_name="Synthetic",
                  password_hash=hash_password(PASSWORD)),
            Users(id=FOREIGN, auth_provider="email", auth_subject="fra03b-foreign@example.invalid",
                  display_name="Synthetic Other"),
        ])
        session.flush()
        session.add(UserState(user_id=OWNER))
        session.add(WardrobeItems(id=UUID(int=399), user_id=FOREIGN, name="Foreign top",
                                  category_id="tops", color_id="navy", created_at=NOW))
        session.commit()

    output = {}
    with TestClient(app, raise_server_exceptions=True) as client:
        token = client.post("/v1/auth/login", json={"email": EMAIL, "password": PASSWORD})
        assert token.status_code == 200, token.text
        headers = {"Authorization": "Bearer " + token.json()["accessToken"]}
        for name, (occasion, occasions, budget) in SCENARIOS.items():
            with db() as session:
                session.query(WardrobeItems).filter_by(user_id=OWNER).delete()
                session.query(UserState).filter_by(user_id=OWNER).delete()
                if occasions is not None:
                    session.add(UserState(user_id=OWNER, preferences={"preferred_occasions":
                                          ["office"] if name == "cleared" else occasions}))
                for label, (identity, category, color, material) in ITEMS.items():
                    if name == "missing_bottom" and category == "bottoms":
                        continue
                    session.add(WardrobeItems(id=UUID(int=identity), user_id=OWNER, name=label,
                        category_id=category, color_id=color,
                        material_id=None if name == "incomplete_garment" and label == "T1" else material,
                        created_at=NOW, updated_at=NOW))
                session.commit()
            if name == "cleared":
                assert client.patch("/v1/users/me", headers=headers,
                                    json={"preferredOccasions": None}).status_code == 200
            def inputs():
                with db() as s:
                    profile = UserStateRepositorySQL(s).get_profile(user_id=OWNER)
                    wardrobe, _ = WardrobeItemRepositorySQL(s).get_for_user(
                        user_id=OWNER, page=1, page_size=100)
                return ((profile.style_profile, profile.preferences, profile.version)
                        if profile else ({}, {}, None), tuple(sorted(wardrobe, key=lambda r: r.id)))
            state, wardrobe = inputs()
            request = {"occasion": occasion, "mood": "minimal", "fit": "regular", "colorPalette": "neutral"}
            a = {op: _a(client.post("/v1/outfits/" + op, headers=headers,
                                    json={**request, **({"limit": 10} if op == "compose" else {})}))
                 for op in ("generate", "compose")}
            req = RequestContext(occasion=occasion, request_budget_cap=budget,
                                 request_budget_currency="INR" if budget is not None else None,
                                 request_timestamp=NOW)
            shared = build_shared_decision_session(owner=OwnerScope.authenticated(str(OWNER)),
                preferences=state[1], style_profile=state[0], wardrobe_item_ids=[str(x.id) for x in wardrobe],
                wardrobe_item_count=len(wardrobe), feedback_signals=(), saved_look_ids=(),
                request_context=req, evaluation_time=NOW)
            def evaluate():
                result = shared.evaluate_outfit(wardrobe_items=wardrobe, explicit_occasion=occasion,
                    explicit_mood="minimal", explicit_fit="regular", explicit_color_palette="neutral",
                    corpus_documents=[], evaluation_time=NOW).consumer_result
                enhanced = recommendation_intelligence.recommend_outfits_internal(
                    shared, empty_catalog, wardrobe=wardrobe, request_context=req, evaluation_time=NOW)
                def item(row):
                    return {"ids": sorted(str(x.item_id) for x in row.look.slots.values()),
                            "slots": sorted(row.look.slots),
                            "score": row.look.compatibility_score,
                            "reasons": row.look.compatibility_breakdown.reasons,
                            "budget": row.assessment.contextual.dimensions["budget_feasibility"].status,
                            "findings": {k: {"status": v.status, "reasons": v.reasons} for k, v in row.assessment.contextual.dimensions.items()},
                            "holds": [v.status for v in row.assessment.holds]}
                return {"legacy_shared": {"occasion": result.resolved_occasions, "count": result.candidate_count,
                           "consumed": result.trace.consumed_fields, "limitations": result.trace.unresolved_limitations,
                           "ffo_consumed": result.trace.knowledge_consumed_by_evaluator,
                           "empty": result.empty_reason,
                           "ranked": [{"ids": sorted(str(x) for x in candidate_item_ids(row)),
                                       "points": row.score} for row in result.ranked_candidates]},
                        "contextual": {"status": enhanced.status, "ranked": [item(x) for x in enhanced.ranked],
                                       "evaluated": [item(x) for x in enhanced.evaluated]}}
            b = evaluate()
            assert b == evaluate()
            assert not b["legacy_shared"]["ffo_consumed"]
            assert inputs()[0] == state
            if name == "cleared":
                assert not state[1].get("preferred_occasions")
                assert "office" not in b["legacy_shared"]["occasion"]
            owned = {str(x.id) for x in wardrobe}
            for row in [*a["generate"].get("rows", []), *a["compose"].get("rows", []),
                        *b["legacy_shared"]["ranked"], *b["contextual"]["evaluated"]]:
                assert set(row["ids"]) <= owned
            by_id = {str(x.id): x for x in wardrobe}
            mounted = [
                FashionCandidateInput(
                    candidate_id=f"mounted-{i}", fashion_category="outfit",
                    source_kind="outfit_combination",
                    outfit_components=tuple(
                        OutfitComponentInput(
                            component_id=key, wardrobe_item_id=key,
                            source_kind="wardrobe_item", owner_id=str(OWNER),
                            slot={"tops": "top", "bottoms": "bottom"}.get(item.category, item.category),
                            category=item.category, color=item.color, material=item.material, fit=item.fit,
                        )
                        for key in row["ids"] for item in (by_id[key],)
                    ),
                )
                for i, row in enumerate(a["compose"].get("rows", []))
            ]
            _, exact = shared.evaluate_contextual_fashion(
                mounted, wardrobe_items=wardrobe, request_context=req, evaluation_time=NOW,
            )
            b["mounted_membership_evaluation"] = [
                {"ids": sorted(part.component_id for part in candidate.outfit_components),
                 "findings": {k: {"status": v.status, "reasons": v.reasons}
                              for k, v in finding.dimensions.items()}}
                for candidate, finding in zip(mounted, exact, strict=True)
            ]
            output[name] = {"A": a, "B": b, "catalog_requests_cumulative": len(calls), "personal": state[1]}
            if name == "office":
                repeated = _a(client.post("/v1/outfits/compose", headers=headers,
                                          json={**request, "limit": 10}))
                assert repeated == a["compose"]
                selected = a["generate"]["rows"][0]["ids"]
                foreign_id = str(UUID(int=399))
                foreign = client.post("/v1/outfits/swap-slot", headers=headers, json={
                    **request, "currentGarmentIds": selected, "slot": "tops",
                    "replacementGarmentId": foreign_id})
                assert foreign.status_code == 404
                with db() as s:
                    foreign_rows, _ = WardrobeItemRepositorySQL(s).get_for_user(
                        user_id=FOREIGN, page=1, page_size=100)
                with pytest.raises(OwnerIsolationError):
                    recommendation_intelligence.recommend_outfits_internal(
                        shared, empty_catalog, wardrobe=(*wardrobe, *foreign_rows), evaluation_time=NOW)
                output["foreign_and_repeat"] = {"A_foreign_swap": foreign.status_code,
                    "B_foreign_inventory": "OwnerIsolationError", "A_repeat": True, "B_repeat": True}
        request = {"occasion": "travel", "mood": "minimal", "fit": "regular", "colorPalette": "neutral"}
        generated = client.post("/v1/outfits/generate", headers=headers, json=request).json()
        garment_ids = [x["id"] for x in generated["components"]]
        candidates = client.post("/v1/outfits/candidates", headers=headers,
                                 json={"slot": "tops", "currentGarmentIds": garment_ids})
        assert candidates.status_code == 200
        replacement = candidates.json()["candidates"][0]["id"]
        swapped = client.post("/v1/outfits/swap-slot", headers=headers, json={
            **request, "currentGarmentIds": garment_ids, "slot": "tops",
            "replacementGarmentId": replacement,
        })
        assert swapped.status_code == 200
        snapshot = swapped.json()["outfit"]
        assert snapshot["occasionExplanation"] and snapshot["scoreSemantics"]
        persisted = client.post("/v1/outfits/saved",
            headers={**headers, "Idempotency-Key": "fra03b-baseline-save"}, json={
                "title": snapshot["title"], "sourceContext": "outfit", "snapshot": snapshot,
            })
        assert persisted.status_code == 201
        fresh = client.post("/v1/auth/login", json={"email": EMAIL, "password": PASSWORD})
        assert fresh.status_code == 200
        reopened = client.get("/v1/looks/saved/" + persisted.json()["id"],
                              headers={"Authorization": "Bearer " + fresh.json()["accessToken"]})
        assert reopened.status_code == 200
        assert reopened.json()["snapshot"]["occasionExplanation"] == snapshot["occasionExplanation"]
        assert reopened.json()["snapshot"]["scoreSemantics"] == snapshot["scoreSemantics"]
        rescored = client.post("/v1/outfits/generate", headers=headers, json=request)
        assert rescored.status_code == 200
        assert rescored.json()["scoreSemantics"] == generated["scoreSemantics"]
        output["mounted_operational_parity"] = {
            "candidates": candidates.status_code, "swap": swapped.status_code, "save": persisted.status_code,
            "reopen": reopened.status_code, "provenance_round_trip": True,
            "post_save_score_equal": True,
        }
    assert calls
    Path(os.environ.get("FRA03B_RESULT", "/tmp/fra03b-results.json")).write_text(
        json.dumps(output, indent=2, sort_keys=True) + "\n")
