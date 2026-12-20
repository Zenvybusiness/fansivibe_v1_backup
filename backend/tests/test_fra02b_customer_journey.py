"""Reproduce the FRA-02B synthetic journey with real mounted routes and guarded PostgreSQL."""

import json
from time import perf_counter
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.infrastructure.db.models import FeedbackEvents, LearningSignals, SavedLooks, UserState, WardrobeItems
from app.main import app

FIXTURE = {
    "T1": ("Navy cotton shirt", "tops", "navy", "cotton"),
    "T2": ("White cotton shirt", "tops", "white", "cotton"),
    "B1": ("Black cotton trousers", "bottoms", "black", "cotton"),
    "B2": ("Beige cotton trousers", "bottoms", "beige", "cotton"),
    "O1": ("Charcoal wool jacket", "outerwear", "charcoal", "wool"),
    "F1": ("Black shoes", "footwear", "black", None),
}
REQUEST = {"occasion": "travel", "mood": "minimal", "fit": "regular", "colorPalette": "neutral"}
PASSWORD = "Synthetic-FRA02B-Only-926!"
OWNER = "fra02b-owner@example.com"
OTHER = "fra02b-other@example.com"


def test_fra02b_mounted_customer_journey(db):
    timings = []
    report = {}

    def call(client, method, path, status, *, label=None, **kwargs):
        started = perf_counter()
        response = client.request(method, "/v1" + path, **kwargs)
        timings.append([label or f"{method} {path}", response.status_code, round((perf_counter() - started) * 1000, 1)])
        assert response.status_code == status, (path, response.status_code, response.json().get("error", {}).get("code"))
        return response

    def auth(client, email, register=False):
        body = {"email": email, "password": PASSWORD}
        if register:
            body["displayName"] = "Synthetic FRA-02B"
            call(client, "POST", "/auth/register", 201, json=body, headers={"Idempotency-Key": email})
        token = call(client, "POST", "/auth/login", 200, json={"email": email, "password": PASSWORD}).json()["accessToken"]
        return {"Authorization": f"Bearer {token}"}

    def add(client, headers, item):
        name, category, color, material = item
        return call(client, "POST", "/wardrobe/items", 201, headers=headers, json={
            "name": name, "category": category, "color": color, "material": material,
        }).json()["id"]

    def persistent_counts():
        with db() as session:
            return {
                model.__tablename__: session.scalar(select(func.count()).select_from(model))
                for model in (SavedLooks, WardrobeItems, UserState, LearningSignals, FeedbackEvents)
            }

    with TestClient(app) as client, TestClient(app) as fresh:
        owner = auth(client, OWNER, register=True)
        other = auth(client, OTHER, register=True)
        initial = call(client, "GET", "/users/me", 200, headers=owner).json()
        assert not initial["preferences"].get("preferredOccasions")
        first = call(client, "PATCH", "/users/me", 200, headers=owner,
                     json={"preferredOccasions": ["office"], "maxBudget": 140}).json()
        initial_reload = call(fresh, "GET", "/users/me", 200, headers=auth(fresh, OWNER)).json()
        assert initial_reload["preferences"] == first["preferences"]
        foreign = add(client, other, ("Other owner's shirt", "tops", "white", "cotton"))
        empty = call(client, "POST", "/outfits/generate", 204, headers=owner, json=REQUEST)
        assert empty.headers["x-outfit-empty-reason"] == "empty_wardrobe" and not empty.content
        ids = {"T1": add(client, owner, FIXTURE["T1"])}
        sparse = call(client, "POST", "/outfits/generate", 204, headers=owner, json=REQUEST)
        assert sparse.headers["x-outfit-empty-reason"] == "missing_required_category"
        for code, item in FIXTURE.items():
            if code not in ids:
                ids[code] = add(client, owner, item)
        codes = {item_id: code for code, item_id in ids.items()}
        wardrobe = call(client, "GET", "/wardrobe/items", 200, headers=owner).json()
        assert {item["id"] for item in wardrobe["items"]} == set(ids.values())
        detail = call(client, "GET", f"/wardrobe/items/{ids['T1']}", 200,
                      headers=owner, label="GET owned wardrobe detail").json()
        assert detail["id"] == ids["T1"] and detail["name"] == FIXTURE["T1"][0]

        def summarize(body):
            return {
                "items": [codes[item["id"]] for item in body["components"]],
                "score": body["matchScore"],
                "score_semantics": body.get("scoreSemantics"),
                "reasons": body["reasons"],
                "breakdown": body.get("scoreBreakdown"),
                "occasion_match": body.get("occasionMatch"),
                "occasion_evidence": body.get("occasionExplanation"),
            }

        comparisons = {}
        generated = None
        for phase, preference in (("office", ["office"]), ("date", ["date"]), ("clear", None)):
            if phase != "office":
                call(client, "PATCH", "/users/me", 200, headers=owner, json={"preferredOccasions": preference})
            profile = call(fresh, "GET", "/users/me", 200, headers=owner).json()
            assert (profile["preferences"].get("preferredOccasions") or []) == (preference or [])
            stable = lambda prefs: {key: value for key, value in prefs.items() if key != "preferredOccasions"}
            assert stable(profile["preferences"]) == stable(first["preferences"])
            assert profile["styleProfile"] == first["styleProfile"]
            generated = call(client, "POST", "/outfits/generate", 200, headers=owner,
                             json=REQUEST, label=f"generate:{phase}").json()
            composed = call(client, "POST", "/outfits/compose", 200, headers=owner,
                            json={**REQUEST, "limit": 10}, label=f"compose:{phase}").json()
            winner = composed["candidates"][0]
            score_semantics = generated["scoreSemantics"]
            assert score_semantics == winner["scoreSemantics"] == winner["snapshot"]["scoreSemantics"]
            assert score_semantics["rankingPoints"] == 43.0
            assert score_semantics["scale"] == "normalized_0_1"
            assert score_semantics["kind"] == "rule_based_compatibility"
            assert "500%" not in str(composed)
            evidence = generated["occasionExplanation"]
            assert evidence == winner["occasionExplanation"] == winner["snapshot"]["occasionExplanation"]
            assert evidence["confirmedPreferences"] == (preference or [])
            assert evidence["effectiveOccasion"] == "travel"
            assert evidence["disposition"] == "no_positive_support" and evidence["rawPoints"] == 0
            assert "Matched for Travel" not in generated["occasionMatch"]
            comparisons[phase] = {
                "generate": summarize(generated),
                "compose": [summarize(item) for item in composed["candidates"]],
                "total_candidates": composed["totalCandidates"],
                "version": profile["version"],
            }
        assert generated is not None
        winners = [(phase["generate"]["items"], phase["generate"]["score"]) for phase in comparisons.values()]
        assert winners[0] == winners[1] == winners[2]
        assert winners[0][1] == 0.43
        for phase, expected in (("office", (0.41, 5)), ("date", (0.36, 0)), ("clear", (0.36, 0))):
            alternative = next(item for item in comparisons[phase]["compose"]
                               if len(item["items"]) == 3 and "F1" in item["items"])
            assert (alternative["score"], alternative["breakdown"]["occasionMatch"]) == expected
            assert alternative["occasion_evidence"]["contributions"] == (
                [{"code": "office", "sources": ["confirmed_preference"]}] if phase == "office" else []
            )
        current = [item["id"] for item in generated["components"]]
        pool = call(client, "POST", "/outfits/candidates", 200, headers=owner,
                    json={"slot": "tops", "currentGarmentIds": current}).json()["candidates"]
        assert {item["id"] for item in pool} == {ids["T1"], ids["T2"]} - set(current)
        replacement = pool[0]["id"]
        swap_payload = {**REQUEST, "currentGarmentIds": current, "slot": "tops", "replacementGarmentId": replacement}
        swapped = call(client, "POST", "/outfits/swap-slot", 200, headers=owner, json=swap_payload).json()
        snapshot = swapped["outfit"]
        assert snapshot["occasionExplanation"] == generated["occasionExplanation"]
        assert snapshot["scoreSemantics"] == generated["scoreSemantics"]
        assert swapped["compatibilityScore"] == snapshot["matchScore"] == generated["matchScore"]
        assert {item["id"] for item in snapshot["components"]} == (set(current) - {swapped["previousGarmentId"]}) | {replacement}
        save = {"title": snapshot["title"], "sourceContext": "outfit", "snapshot": snapshot}
        saved = call(client, "POST", "/outfits/saved", 201, headers={**owner, "Idempotency-Key": "fra02b-save"}, json=save).json()
        saved_id = saved["id"]
        listed = call(client, "GET", "/looks/saved", 200, headers=owner).json()
        assert [item["id"] for item in listed["items"]] == [saved_id]
        detail = call(client, "GET", f"/looks/saved/{saved_id}", 200, headers=owner, label="GET saved/detail").json()
        logged_in_again = auth(fresh, OWNER)
        reopened = call(fresh, "GET", f"/looks/saved/{saved_id}", 200, headers=logged_in_again, label="GET saved/detail:fresh").json()
        assert reopened == detail and reopened["snapshot"]["components"] == snapshot["components"]
        assert reopened["sourceContext"] == "outfit"
        assert reopened["snapshot"]["occasionExplanation"] == snapshot["occasionExplanation"]
        assert reopened["snapshot"]["scoreSemantics"] == snapshot["scoreSemantics"]
        assert reopened["snapshot"]["matchScore"] == snapshot["matchScore"]
        assert not call(fresh, "GET", "/users/me", 200, headers=logged_in_again).json()["preferences"].get("preferredOccasions")
        with db() as session:
            row = session.get(SavedLooks, UUID(saved_id))
            garments = session.scalars(select(WardrobeItems).where(WardrobeItems.id.in_([UUID(i["id"]) for i in snapshot["components"]]))).all()
            assert row is not None and garments and all(garment.user_id == row.user_id for garment in garments)
            state = session.get(UserState, row.user_id)
            assert not state.preferences.get("preferred_occasions") and state.preferences["max_budget"] == 140
            assert session.scalar(select(func.count()).select_from(SavedLooks)) == 1

        counts_before_negatives = persistent_counts()
        unknown = "00000000-0000-4000-8000-000000000001"
        negatives = [
            ("GET", f"/wardrobe/items/{foreign}", 404, owner, None, "foreign wardrobe detail"),
            ("GET", f"/wardrobe/items/{unknown}", 404, owner, None, "unknown wardrobe detail"),
            ("GET", "/wardrobe/items/invalid", 422, owner, None, "malformed wardrobe detail"),
            ("POST", "/outfits/generate", 422, owner, {"occasion": "travel"}, "missing generation inputs"),
            ("POST", "/outfits/swap-slot", 404, owner, {**swap_payload, "replacementGarmentId": foreign}, "foreign swap"),
            ("POST", "/outfits/swap-slot", 422, owner, {**swap_payload, "replacementGarmentId": "invalid"}, "malformed swap"),
            ("GET", f"/looks/saved/{saved_id}", 404, other, None, "foreign saved detail"),
            ("DELETE", f"/looks/saved/{saved_id}", 404, other, None, "foreign saved delete"),
            ("POST", "/outfits/saved", 404, {**other, "Idempotency-Key": "fra02b-other-save"}, save, "foreign saved components"),
            ("POST", "/outfits/saved", 422, owner, save, "missing save key"),
            ("POST", "/outfits/generate", 401, {}, REQUEST, "guest generation"),
            ("POST", "/outfits/compose", 401, {}, REQUEST, "guest composition"),
            ("GET", "/wardrobe/items", 401, {}, None, "guest wardrobe"),
            ("GET", "/looks/saved", 401, {}, None, "guest saved list"),
        ]
        for method, path, status, headers, body, label in negatives:
            call(client, method, path, status, headers=headers, json=body, label=label)
        advisory = call(client, "POST", "/outfits/generate", 200, headers=owner,
                        json={**REQUEST, "preferredItemIds": [foreign, unknown]}, label="advisory foreign/unknown preference").json()
        # After a save, compare to a request made against the same persisted state.
        control = call(client, "POST", "/outfits/generate", 200, headers=owner, json=REQUEST, label="advisory control").json()
        assert advisory == control
        assert persistent_counts() == counts_before_negatives
        assert counts_before_negatives["saved_looks"] == 1
        assert counts_before_negatives["wardrobe_items"] == 7
        legacy_snapshot = {key: value for key, value in snapshot.items() if key not in {"occasionExplanation", "scoreSemantics"}}
        legacy_snapshot["occasionMatch"] = "Matched for Travel."
        legacy_saved = call(
            client, "POST", "/outfits/saved", 201, label="POST legacy snapshot",
            headers={**owner, "Idempotency-Key": "fra02c2-legacy"},
            json={**save, "snapshot": legacy_snapshot},
        ).json()
        legacy_reopened = call(
            fresh, "GET", f"/looks/saved/{legacy_saved['id']}", 200,
            headers=logged_in_again, label="GET legacy snapshot:fresh",
        ).json()
        assert "occasionExplanation" not in legacy_reopened["snapshot"]
        assert "scoreSemantics" not in legacy_reopened["snapshot"]
        assert legacy_reopened["snapshot"]["matchScore"] == snapshot["matchScore"]
        assert legacy_reopened["snapshot"]["occasionMatch"] == "Matched for Travel."

        report.update(
            comparisons=comparisons, candidates=[codes[item["id"]] for item in pool],
            swap={"previous": codes[swapped["previousGarmentId"]], "replacement": codes[replacement], **summarize(snapshot)},
            saved={"items": [codes[item["id"]] for item in reopened["snapshot"]["components"]],
                   "hydrated": [codes[item["id"]] for item in (reopened.get("items") or [])],
                   "fresh_payload_equal": True},
            timings=timings,
        )
        print("FRA02B_SANITIZED " + json.dumps(report, sort_keys=True))
