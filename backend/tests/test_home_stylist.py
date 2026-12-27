"""H05.6-R1. Real Assistant tools, controlled repositories and explicit identities."""
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.application.assistant import general_outfit, hairstyle_ideas, home_outfit_guard
from app.ai.adaptive_support import filter_excluded_wardrobe
from app.domain.ports.repositories import CatalogProductRecord
from app.models.schemas import FaceData, WardrobeItem
from tests.test_complete_looks import FakeCandidateRepository
from tests.test_authenticated_assistant_authority import test_setup


def test_no_guest_downgrade(test_setup):
    response = test_setup["client"].post("/v1/assistant/chat", json={
        "homeTask": "ask", "messages": [{"role": "user", "content": "private"}],
    })
    assert response.status_code == 401
    assert not test_setup["captured_handles"]


def test_hair_requires_confirmed_shape_and_limits_claim():
    profile = SimpleNamespace(style_profile={"face_shape": "oval"})
    face = FaceData(faceShape="oval")
    assert not hairstyle_ideas(profile, face).cards
    profile.style_profile["_provenance_face_shape"] = {
        "value": "oval", "confirmed_by_user": True, "confirmation_method": "explicit",
        "confirmed_at": "2026-12-16T00:00:00Z",
    }
    reply = hairstyle_ideas(profile, face)
    assert reply.cards and all(c.kind == "hairstyle" and c.score is None for c in reply.cards)
    assert "length" in reply.text


@pytest.mark.parametrize("field", ["excludedGarmentCategories", "excludedMaterials", "excludedColors"])
def test_exclusions_fail_closed(field):
    profile = SimpleNamespace(preferences={"explicit_style_preferences": {field: ["test"]}})
    for task in ("wardrobe", "outfit"):
        assert "exclusion" in home_outfit_guard(profile, task).text


@pytest.mark.parametrize("field", ["dislikedColors", "dislikedPatterns", "dislikedAesthetics"])
def test_ordinary_dislikes_do_not_block_stylist(field):
    profile = SimpleNamespace(preferences={"explicit_style_preferences": {field: ["test"]}})
    assert home_outfit_guard(profile, "outfit") is None


def test_adaptive_wardrobe_filter_applies_explicit_color_only():
    wardrobe = [
        WardrobeItem(id="1", name="Navy shirt", category="top", color="navy"),
        WardrobeItem(id="2", name="Red shirt", category="top", color="red"),
    ]
    assert [item.id for item in filter_excluded_wardrobe(wardrobe, disliked_colors=("navy",))] == ["1", "2"]
    assert [item.id for item in filter_excluded_wardrobe(wardrobe, excluded_colors=("navy",))] == ["2"]
    assert [item.id for item in filter_excluded_wardrobe(wardrobe, excluded_item_ids=("1",))] == ["2"]


def test_general_outfit_uses_catalog_identity_without_claiming_ownership():
    profile = SimpleNamespace(style_profile={"style_type": "classic"}, preferences={})
    products = [CatalogProductRecord(
        id=uuid4(), title=category, category=category, price=100, currency="INR",
        availability=True, image_urls=("https://example.com/a.jpg",),
        attributes={"color": "white", "material": "cotton"},
    ) for category in ("tops", "bottoms", "footwear")]
    reply = general_outfit(profile, "office", FakeCandidateRepository(products))
    assert reply.cards and reply.cards[0].referenceId
    assert set(reply.cards[0].componentIds) == {str(p.id) for p in products}
    assert reply.outfitIntelligence is None
    assert not general_outfit(profile, "office", FakeCandidateRepository()).cards

    profile.preferences = {"max_budget": 150, "budget_currency": "INR"}
    assert not general_outfit(profile, "office", FakeCandidateRepository(products)).cards
    profile.preferences["max_budget"] = 300
    assert general_outfit(profile, "office", FakeCandidateRepository(products)).cards
    profile.preferences["budget_currency"] = "USD"
    assert home_outfit_guard(profile, "outfit") is not None
    assert home_outfit_guard(profile, "wardrobe") is None
