"""AS05-A — Actionable Solutions & Customer Continuity Verification."""

from __future__ import annotations

from app.ai import engine
from app.models.schemas import (
    AssistantRequest,
    ChatMessage,
    UserContext,
    WardrobeItem,
)

_SUPPORTED_ACTIONS = {
    "open_outfit",
    "open_wardrobe",
    "open_hairstyle",
    "open_grooming",
    "open_stylist",
    "open_daily",
    "open_discover",
    "open_reasoning",
    None,
}


def _wardrobe() -> list[WardrobeItem]:
    return [
        WardrobeItem(
            id="top-1",
            name="White Dress Shirt",
            category="tops",
            color="white",
            material="cotton",
        ),
        WardrobeItem(
            id="bot-1",
            name="Charcoal Trousers",
            category="bottoms",
            color="charcoal",
            material="wool",
        ),
        WardrobeItem(
            id="shoe-1",
            name="Black Oxfords",
            category="footwear",
            color="black",
            material="leather",
        ),
    ]


def test_wedding_unknown_dress_code_remains_provisional_with_wardrobe():
    reply = engine.handle(
        AssistantRequest(
            messages=[ChatMessage(role="user", content="What should I wear to a wedding?")],
            user=UserContext(wardrobe=_wardrobe()),
        )
    )
    assert "Provisional recommendation" in reply.text
    assert "without assuming black tie or cultural dress" in reply.text
    assert reply.outfitIntelligence is not None
    assert reply.outfitIntelligence.status == "success"
    for card in reply.cards:
        assert card.action in _SUPPORTED_ACTIONS


def test_all_three_journeys_emit_supported_actions_and_non_completed_checklists():
    for prompt in (
        "Corporate formal interview",
        "Cocktail wedding guest",
        "Smart casual dinner date",
    ):
        reply = engine.handle(
            AssistantRequest(
                messages=[ChatMessage(role="user", content=prompt)],
                user=UserContext(wardrobe=_wardrobe()),
            )
        )
        assert reply.outfitIntelligence is not None
        assert reply.outfitIntelligence.status == "success"
        for card in reply.cards:
            assert card.action in _SUPPORTED_ACTIONS
            assert "completed" not in (card.subtitle or "").lower()
