from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql
from unittest.mock import Mock

from app.api.errors import ApiError
from app.application.preference_suggestions import PreferenceSuggestions
from app.application.for_you import PersonalizeForYou
from app.domain.ports.repositories import UserProfileRecord
from app.domain.preference_suggestions import (
    DISMISSALS_KEY, FRESHNESS, MAX_TRANSITIONS, FavoriteTransition, suggest,
)
from app.domain.style_preferences import STORAGE_KEY
from app.infrastructure.db.behavioral_evidence import BehavioralEvidenceReader


NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)


def favorite(**changes):
    return replace(FavoriteTransition(uuid4(), True, NOW, {
        "color": "navy", "material": "cotton", "style_tags": ["minimalist"],
    }), **changes)


def test_three_distinct_current_catalog_targets_and_deterministic_identity():
    owner = uuid4()
    rows = [favorite(observed_at=NOW - timedelta(days=day)) for day in (1, 2, 90)]
    assert suggest(owner, {}, [rows[0], rows[0], rows[1]], NOW) == []
    items = suggest(owner, {}, [rows[0], *rows], NOW)
    assert [item.value for item in items] == ["minimalist", "navy", "cotton"]
    assert all(item.distinctTargets == 3 and item.firstObservedAt == NOW - FRESHNESS
               for item in items)
    assert items == suggest(owner, {}, rows, NOW)
    assert {item.id for item in items}.isdisjoint(
        item.id for item in suggest(uuid4(), {}, rows, NOW)
    )


@pytest.mark.parametrize("change", [
    {"observed_at": None}, {"observed_at": "unknown"},
    {"active": False}, {"attributes": None}, {"attributes": {"color": "mostly navy"}},
    {"attributes": {"color": "navy", "fixture": True}},
    {"observed_at": NOW - FRESHNESS - timedelta(microseconds=1)},
    {"observed_at": NOW + timedelta(microseconds=1)}, {"observed_at": NOW.replace(tzinfo=None)},
])
def test_invalid_stale_reversed_and_unattributed_evidence_is_excluded(change):
    original = favorite()
    # The latest transition replaces the older save, including a reversal.
    rows = [replace(original, **change), original, favorite(), favorite()]
    assert suggest(uuid4(), {}, rows, NOW) == []


def test_explicit_groups_legacy_and_dismissals_take_precedence():
    rows = [favorite() for _ in range(3)]
    owner = uuid4()
    assert suggest(owner, {
        STORAGE_KEY: {"preferredAesthetics": [], "dislikedColors": ["navy"],
                      "excludedMaterials": ["cotton"]},
    }, rows, NOW) == []
    assert suggest(owner, {
        STORAGE_KEY: {"preferredAesthetics": ["minimalist"], "preferredMaterials": ["cotton"]},
        DISMISSALS_KEY: {"preferredColors": ["navy"]},
    }, rows, NOW) == []
    assert "navy" not in {item.value for item in suggest(
        owner, {"preferred_colors": ["custom legacy value"]}, rows, NOW,
    )}
    assert suggest(owner, {}, rows * (MAX_TRANSITIONS // 3 + 1), NOW) == []


def test_sql_evidence_query_filters_authenticated_favorites_and_bounds_read():
    owner = uuid4()
    session = Mock()
    session.execute.return_value = []
    assert BehavioralEvidenceReader(session).favorite_transitions(owner_id=owner, since=NOW) == []
    query = session.execute.call_args.args[0].compile(dialect=postgresql.dialect())
    assert owner in query.params.values()
    assert ["product_save", "product_unsave"] in query.params.values()
    assert MAX_TRANSITIONS + 1 in query.params.values()
    assert "guest_session_id IS NULL" in str(query)
    assert "JOIN products" in str(query)
    assert "products.availability IS NOT false" in str(query)
    assert "client_occurred_at DESC" in str(query)
    assert "received_at DESC" in str(query)


@pytest.mark.parametrize("stamp", [None, "invalid", "2026-12-03T12:00:00"])
def test_favorite_ingress_requires_an_unambiguous_timestamp(stamp):
    from pydantic import ValidationError

    from app.api.schemas.discovery import DiscoveryEventIngestItemSchema

    event = {
        "eventId": str(uuid4()), "eventType": "product_save", "targetType": "product",
        "targetId": str(uuid4()), "surface": "for_you_hero",
    }
    with pytest.raises(ValidationError, match="occurredAt"):
        DiscoveryEventIngestItemSchema.model_validate(
            {**event, "occurredAt": stamp} if stamp is not None else event,
        )
    accepted = DiscoveryEventIngestItemSchema.model_validate({
        **event, "occurredAt": "2026-12-03T12:00:00+05:30",
    })
    assert accepted.occurredAt.astimezone(timezone.utc).hour == 6


class Profiles:
    def __init__(self, owner):
        self.profile = UserProfileRecord(
            user_id=owner, display_name="Fixture", style_profile={"face_shape": "oval"},
            preferences={
                "max_budget": 20, "preferred_colors": ["black"],
                STORAGE_KEY: {"preferredPatterns": ["stripe"],
                              "excludedGarmentCategories": ["footwear"]},
                "appearance_boundaries": "Keep natural color",
                "practical_restrictions": "Avoid dry cleaning",
                "structured_goals": [{
                    "goalId": str(uuid4()), "category": "hair", "status": "planned",
                    "desiredOutcome": "Try a new cut", "desiredChanges": "Change the shape",
                    "preserveCharacteristics": "Keep the length", "acceptableTradeoffs": "Longer prep",
                    "createdAt": NOW.isoformat(), "updatedAt": NOW.isoformat(), "source": "user",
                }],
            },
            settings={"theme": "dark"}, flags={}, version=4,
        )
        self.writes = 0
        self.locked = False

    def get_profile(self, *, user_id):
        return self.profile if user_id == self.profile.user_id else None

    def get_profile_for_update(self, *, user_id):
        self.locked = True
        return self.get_profile(user_id=user_id)

    def update_profile(self, *, user_id, preferences, expected_version):
        assert self.locked
        assert user_id == self.profile.user_id and expected_version == self.profile.version
        self.writes += 1
        self.profile = replace(self.profile, preferences={**self.profile.preferences, **preferences},
                               version=expected_version + 1)
        return True


def setup_review():
    owner = uuid4()
    profiles = Profiles(owner)
    evidence = Mock()
    evidence.favorite_transitions.return_value = [favorite() for _ in range(3)]
    service = PreferenceSuggestions(profiles, evidence, lambda: NOW)
    version, items, truncated = service.list(owner)
    assert profiles.writes == 0 and not truncated
    return owner, profiles, evidence, service, version, items


def test_accept_merges_existing_preference_and_preserves_unrelated_state():
    owner, profiles, evidence, service, version, items = setup_review()
    choice = next(item for item in items if item.group == "preferredColors")
    before = profiles.profile.preferences
    result = service.review(owner, choice.id, "accept", version)
    assert result.preferences[STORAGE_KEY]["preferredPatterns"] == ["stripe"]
    assert result.preferences[STORAGE_KEY]["excludedGarmentCategories"] == ["footwear"]
    for key in ("appearance_boundaries", "practical_restrictions", "structured_goals"):
        assert result.preferences[key] == before[key]
    assert result.preferences[STORAGE_KEY]["preferredColors"] == ["black", "navy"]
    assert result.preferences["max_budget"] == 20
    assert result.style_profile == {"face_shape": "oval"}
    assert result.settings == {"theme": "dark"}
    assert "navy" not in {item.value for item in service.list(owner)[1]}
    evidence.favorite_transitions.assert_called_with(owner_id=owner, since=NOW - FRESHNESS)
    with pytest.raises(ApiError) as error:
        service.review(owner, choice.id, "accept", version)
    assert error.value.status_code == 409 and profiles.writes == 1
    expired = PreferenceSuggestions(profiles, evidence, lambda: NOW + FRESHNESS + timedelta(days=1))
    assert expired.list(owner)[1] == []
    assert profiles.profile.preferences == result.preferences


def test_reviewed_behavioral_suggestion_reaches_next_for_you_context():
    owner, profiles, evidence, service, version, items = setup_review()
    choice = next(item for item in items if item.group == "preferredColors")
    service.review(owner, choice.id, "accept", version)
    next_context = PersonalizeForYou(Mock(), profiles)._resolve_context(
        owner, False, None,
    )
    assert "navy" in next_context.preferences.preferred_colors


def test_dismissal_is_durable_idempotent_and_blocks_acceptance():
    owner, profiles, evidence, service, version, items = setup_review()
    choice = items[0]
    result = service.review(owner, choice.id, "dismiss", version)
    assert result.preferences[STORAGE_KEY] == {
        "preferredPatterns": ["stripe"], "excludedGarmentCategories": ["footwear"],
    }
    assert result.preferences[DISMISSALS_KEY] == {choice.group: [choice.value]}
    fresh = PreferenceSuggestions(profiles, evidence, lambda: NOW)
    assert fresh.review(owner, choice.id, "dismiss", version) == result
    assert choice.id not in {item.id for item in fresh.list(owner)[1]}
    with pytest.raises(ApiError) as error:
        fresh.review(owner, choice.id, "accept", result.version)
    assert error.value.status_code == 409 and profiles.writes == 1


@pytest.mark.parametrize("change", ["evidence", "version", "opposite", "foreign"])
def test_changed_or_foreign_review_leaves_profile_untouched(change):
    owner, profiles, evidence, service, version, items = setup_review()
    choice = next(item for item in items if item.group == "preferredColors")
    if change == "evidence":
        evidence.favorite_transitions.return_value.pop()
    elif change == "version":
        profiles.profile = replace(profiles.profile, version=version + 1)
    elif change == "opposite":
        profiles.profile.preferences[STORAGE_KEY] = {"dislikedColors": ["navy"]}
    else:
        owner = uuid4()
    with pytest.raises(ApiError) as error:
        service.review(owner, choice.id, "accept", version)
    assert error.value.status_code == (404 if change == "foreign" else 409)
    assert profiles.writes == 0


def test_authenticated_api_returns_typed_review_and_rejects_client_values(monkeypatch):
    from fastapi.testclient import TestClient
    from app.api.routers import users
    from app.main import app

    owner, profiles, evidence, service, version, items = setup_review()
    app.dependency_overrides[users.get_current_user_id] = lambda: owner
    # Use the real route and application policy while substituting every DB read.
    app.dependency_overrides[users.get_db] = lambda: Mock()
    monkeypatch.setattr(users, "PreferenceSuggestions", lambda *_: service)
    client = TestClient(app)
    path = "/v1/users/me/preference-suggestions"
    response = client.get(path)
    assert response.status_code == 200 and response.headers["Cache-Control"] == "no-store"
    body = response.json()
    assert body["profileVersion"] == version and body["policyVersion"] == "e7b-v1"
    assert "owner" not in body["suggestions"][0]
    review = f"{path}/{items[0].id}/review"
    request = {"action": "accept", "expectedVersion": version}
    assert client.post(review, json={**request, "value": "navy"}).status_code == 422
    assert client.post(review, json={**request, "expectedVersion": True}).status_code == 422
    assert profiles.writes == 0
    accepted = client.post(review, json=request)
    assert accepted.status_code == 200, accepted.text
    body = accepted.json()
    assert body["preferences"]["stylePreferences"] == {
        "preferredPatterns": ["stripe"], "excludedGarmentCategories": ["footwear"],
        items[0].group: [items[0].value],
    }
    assert body["structuredGoals"][0]["desiredChanges"] == "Change the shape"
