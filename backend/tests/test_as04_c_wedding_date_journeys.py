"""AS04-C — Adaptive Wedding/Formal & Date/Evening Journeys Verification."""

from __future__ import annotations

from app.ai import engine
from app.models.schemas import (
    AssistantRequest,
    ChatMessage,
    FaceData,
    ProfilePreferences,
    UserContext,
    WardrobeItem,
)


def _wardrobe() -> list[WardrobeItem]:
    return [
        WardrobeItem(
            id="top-shirt",
            name="Crisp White Shirt",
            category="tops",
            color="white",
            material="cotton",
        ),
        WardrobeItem(
            id="bottom-trousers",
            name="Charcoal Wool Trousers",
            category="bottoms",
            color="charcoal",
            material="wool",
        ),
        WardrobeItem(
            id="bottom-chinos",
            name="Navy Cotton Chinos",
            category="bottoms",
            color="navy",
            material="cotton",
        ),
        WardrobeItem(
            id="shoe-loafers",
            name="Brown Leather Loafers",
            category="footwear",
            color="brown",
            material="leather",
        ),
    ]


def test_wedding_empty_wardrobe_asks_one_question_and_skip_is_provisional():
    q_reply = engine.handle(
        AssistantRequest(
            messages=[ChatMessage(role="user", content="What should I wear to a wedding?")],
            user=UserContext(wardrobe=[]),
        )
    )
    assert q_reply.intent == "outfit"
    assert "dress code or setting" in q_reply.text.lower()
    values = [c.value for c in q_reply.clarifications]
    assert "black tie" in values
    assert "cocktail" in values
    assert "skip" in values

    skip_reply = engine.handle(
        AssistantRequest(
            messages=[
                ChatMessage(role="user", content="What should I wear to a wedding?"),
                ChatMessage(role="assistant", content=q_reply.text),
                ChatMessage(role="user", content="skip"),
            ],
            user=UserContext(wardrobe=[]),
        )
    )
    assert "without assuming black tie or cultural dress" in skip_reply.text
    titles = [c.title for c in skip_reply.cards]
    assert "Provisional Wedding / Formal Guide (Cocktail Default)" in titles
    assert "Grooming & Hair Basics" in titles
    assert "Event Preparation Checklist" in titles


def test_wedding_with_wardrobe_and_refinements_preserves_constraints():
    turn1 = engine.handle(
        AssistantRequest(
            messages=[
                ChatMessage(
                    role="user",
                    content="Cocktail wedding guest, outdoor venue, budget $180",
                )
            ],
            user=UserContext(
                wardrobe=_wardrobe(),
                face=FaceData(faceShape="oval", hairType="wavy"),
            ),
        )
    )
    assert turn1.outfitIntelligence is not None
    assert turn1.outfitIntelligence.status == "success"
    assert "180 (USD)" in turn1.text
    assert any(c.title.startswith("Event Hair:") for c in turn1.cards)

    # Multi-turn refinement: exclude wool, prefer loafers, rainy weather, no blazer
    turn2 = engine.handle(
        AssistantRequest(
            messages=[
                ChatMessage(
                    role="user",
                    content="Cocktail wedding guest, outdoor venue, budget $180",
                ),
                ChatMessage(role="assistant", content=turn1.text),
                ChatMessage(
                    role="user",
                    content="no wool, loafers, rainy weather, no blazer",
                ),
            ],
            user=UserContext(wardrobe=_wardrobe()),
        )
    )
    assert "bottom-trousers" not in turn2.outfitIntelligence.selectedItemIds
    assert "180 (USD)" in turn2.text
    checklist = next(c for c in turn2.cards if c.title == "Event Preparation Checklist")
    assert any("Weather & venue:" in item for item in checklist.items)
    alts = next(c for c in turn2.cards if c.title == "Practical Alternatives & Trade-offs")
    assert any("without a blazer" in item for item in alts.items)
    assert any("loafers" in item for item in alts.items)


def test_date_journey_empty_and_returning_with_cleared_face():
    # Empty wardrobe asks 1 vibe question
    q_reply = engine.handle(
        AssistantRequest(
            messages=[ChatMessage(role="user", content="Help me dress for a date night")],
            user=UserContext(wardrobe=[]),
        )
    )
    assert "vibe" in q_reply.text.lower()
    assert any(c.value == "skip" for c in q_reply.clarifications)

    # Returning user with cleared face attributes never invents face/hair
    reply = engine.handle(
        AssistantRequest(
            messages=[
                ChatMessage(role="user", content="Smart casual dinner date"),
            ],
            user=UserContext(
                wardrobe=_wardrobe(),
                face=FaceData(faceShape=None, hairType=None),
                profilePreferences=ProfilePreferences(excludedMaterials=["wool"]),
            ),
        )
    )
    assert reply.outfitIntelligence is not None
    assert "bottom-trousers" not in reply.outfitIntelligence.selectedItemIds
    titles = [c.title for c in reply.cards]
    assert "Grooming & Hair Basics" in titles
    assert not any(t.startswith("Date Hair:") for t in titles)
    assert "Date Preparation Checklist" in titles


def test_unsupported_constraint_is_acknowledged_honestly():
    reply = engine.handle(
        AssistantRequest(
            messages=[
                ChatMessage(
                    role="user",
                    content="Cocktail wedding with exact hemline 28.5 inches and vegan-certified dye",
                )
            ],
            user=UserContext(wardrobe=_wardrobe()),
        )
    )
    assert "cannot automatically verify or enforce" in reply.text
    assert "exact garment measurements" in reply.text
    assert "material/dye certifications" in reply.text


def test_unsupported_event_and_provider_unavailable_fallback(monkeypatch):
    monkeypatch.setenv("FANSIVIBE_DISABLE_LLM", "1")
    unsupported = engine.handle(
        AssistantRequest(
            messages=[ChatMessage(role="user", content="What should I wear to a marathon?")],
            user=UserContext(),
        )
    )
    assert unsupported.llmProvenance is not None
    assert unsupported.llmProvenance.status == "fallback"
    assert unsupported.llmProvenance.reason == "provider_unavailable"
