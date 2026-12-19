"""AS04-B — Adaptive Decision Quality & Multi-Turn Verification Tests."""

from __future__ import annotations

from app.ai import engine
from app.models.schemas import (
    ChatMessage,
    AssistantRequest,
    FaceData,
    ProfilePreferences,
    UserContext,
    WardrobeItem,
)


def _wardrobe() -> list[WardrobeItem]:
    return [
        WardrobeItem(
            id="top-oxford",
            name="White Oxford Shirt",
            category="tops",
            color="white",
            material="cotton",
        ),
        WardrobeItem(
            id="bottom-wool",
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
            id="shoe-derbies",
            name="Black Leather Derbies",
            category="footwear",
            color="black",
            material="leather",
        ),
    ]


def test_skip_yields_provisional_then_confirmed_dress_code_clears_provisional():
    # Turn 1: skip -> provisional
    skipped_req = AssistantRequest(
        messages=[
            ChatMessage(role="user", content="Help me prepare for an interview"),
            ChatMessage(
                role="assistant",
                content="I don't see a complete wardrobe on file yet. What dress code fits the interview best?",
            ),
            ChatMessage(role="user", content="skip"),
        ],
        user=UserContext(),
    )
    skipped_reply = engine.handle(skipped_req)
    assert "Provisional recommendation" in skipped_reply.text
    assert any("Provisional" in c.title for c in skipped_reply.cards)

    # Turn 2: customer confirms corporate formal -> no longer provisional
    confirmed_req = AssistantRequest(
        messages=[
            *skipped_req.messages,
            ChatMessage(role="assistant", content=skipped_reply.text),
            ChatMessage(role="user", content="corporate formal"),
        ],
        user=UserContext(),
    )
    confirmed_reply = engine.handle(confirmed_req)
    assert "Provisional recommendation" not in confirmed_reply.text
    assert any(c.title == "Corporate Formal Interview Guide" for c in confirmed_reply.cards)


def test_corporate_formal_to_smart_casual_preserves_video_setting():
    req = AssistantRequest(
        messages=[
            ChatMessage(
                role="user",
                content="Corporate formal video interview",
            ),
            ChatMessage(role="assistant", content="From your wardrobe..."),
            ChatMessage(role="user", content="actually smart casual"),
        ],
        user=UserContext(wardrobe=_wardrobe()),
    )
    reply = engine.handle(req)
    assert "smart casual" in reply.text.lower()
    checklist = next(
        c for c in reply.cards if c.title == "Interview Preparation Checklist"
    )
    assert any("Video setup:" in item for item in checklist.items)


def test_budget_respects_unknown_currency_override_and_owned_items():
    # Unknown currency in profile
    req_unknown = AssistantRequest(
        messages=[
            ChatMessage(role="user", content="Corporate formal interview"),
        ],
        user=UserContext(
            wardrobe=[],
            profilePreferences=ProfilePreferences(maxBudget=250),
        ),
    )
    reply_unknown = engine.handle(req_unknown)
    assert "250 (currency unknown)" in reply_unknown.text

    # Task-local currency override with owned wardrobe
    req_override = AssistantRequest(
        messages=[
            ChatMessage(role="user", content="Corporate formal interview"),
            ChatMessage(role="assistant", content="From your wardrobe..."),
            ChatMessage(role="user", content="budget $120"),
        ],
        user=UserContext(
            wardrobe=_wardrobe(),
            profilePreferences=ProfilePreferences(maxBudget=250),
        ),
    )
    reply_override = engine.handle(req_override)
    assert "120 (USD)" in reply_override.text
    assert "owned wardrobe items require no new spend" in reply_override.text


def test_task_local_and_profile_material_exclusions_filter_wardrobe():
    req = AssistantRequest(
        messages=[
            ChatMessage(role="user", content="Corporate formal interview"),
            ChatMessage(role="assistant", content="From your wardrobe..."),
            ChatMessage(role="user", content="no wool"),
        ],
        user=UserContext(wardrobe=_wardrobe()),
    )
    reply = engine.handle(req)
    assert reply.outfitIntelligence is not None
    assert "bottom-wool" not in reply.outfitIntelligence.selectedItemIds
    assert "Charcoal Wool Trousers" not in reply.text
    assert "no wool" in reply.text or "excluding wool" in reply.text


def test_contradictory_corporate_formal_no_blazer_notes_tradeoff():
    req = AssistantRequest(
        messages=[
            ChatMessage(
                role="user",
                content="Corporate formal interview, no blazer",
            ),
        ],
        user=UserContext(wardrobe=_wardrobe()),
    )
    reply = engine.handle(req)
    alts = next(
        c for c in reply.cards if c.title == "Practical Alternatives & Gaps"
    )
    assert any("typically expect a blazer" in item for item in alts.items)


def test_non_interview_requests_remain_backward_compatible():
    wedding = engine.handle(
        AssistantRequest(
            messages=[ChatMessage(role="user", content="What should I wear to a wedding?")],
            user=UserContext(wardrobe=_wardrobe()),
        )
    )
    assert wedding.intent == "outfit"
    assert "Interview Preparation Checklist" not in [c.title for c in wedding.cards]

    greeting = engine.handle(
        AssistantRequest(
            messages=[ChatMessage(role="user", content="Hello")],
            user=UserContext(),
        )
    )
    assert greeting.intent == "greeting"
