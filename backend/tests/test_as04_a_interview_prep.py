"""AS04-A — Adaptive Interview Appearance Preparation Journey Tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.ai import engine
from app.main import app
from app.models.schemas import (
    AssistantRequest,
    ChatMessage,
    FaceData,
    ProfilePreferences,
    UserContext,
    WardrobeItem,
)


def _sample_wardrobe() -> list[WardrobeItem]:
    return [
        WardrobeItem(
            id="top-oxford",
            name="White Oxford Shirt",
            category="tops",
            color="white",
            material="cotton",
        ),
        WardrobeItem(
            id="bottom-trousers",
            name="Charcoal Tailored Trousers",
            category="bottoms",
            color="charcoal",
            material="wool",
        ),
        WardrobeItem(
            id="shoe-derbies",
            name="Black Leather Derbies",
            category="footwear",
            color="black",
            material="leather",
        ),
    ]


def test_ambiguous_interview_asks_single_dress_code_question_with_skip():
    client = TestClient(app)
    res = client.post(
        "/v1/assistant/chat",
        json={
            "messages": [
                {"role": "user", "content": "Help me prepare for a job interview"}
            ]
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "outfit"
    assert "What dress code fits the interview" in body["text"]
    values = [c["value"] for c in body["clarifications"]]
    assert "corporate formal" in values
    assert "business casual" in values
    assert "smart casual" in values
    assert "skip" in values


def test_skip_proceeds_immediately_without_repeating_question():
    req = AssistantRequest(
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
    reply = engine.handle(req)
    assert "What dress code fits the interview" not in reply.text
    titles = [c.title for c in reply.cards]
    assert "Empty Wardrobe" in titles
    assert "Provisional Interview Guide (Business-Casual Default)" in titles
    assert "Grooming & Hair Basics" in titles
    assert "Interview Preparation Checklist" in titles
    # Never invents face shape or match %
    assert "% match" not in reply.text


def test_wardrobe_present_interview_reuses_owned_items_and_evidence():
    req = AssistantRequest(
        messages=[
            ChatMessage(
                role="user",
                content="What should I wear to a corporate interview?",
            ),
        ],
        user=UserContext(
            wardrobe=_sample_wardrobe(),
            face=FaceData(faceShape="oval", hairType="wavy"),
            profilePreferences=ProfilePreferences(
                excludedMaterials=["polyester"],
                maxBudget=250,
            ),
        ),
    )
    reply = engine.handle(req)
    assert reply.outfitIntelligence is not None
    assert reply.outfitIntelligence.status == "success"
    assert "White Oxford Shirt" in reply.text
    assert "face shape: oval" in reply.text
    assert "excluding polyester" in reply.text
    assert "250 (currency unknown)" in reply.text
    titles = [c.title for c in reply.cards]
    assert any(t.startswith("Interview Hair:") for t in titles)
    assert "Practical Alternatives & Gaps" in titles  # no blazer in sample wardrobe
    assert "Interview Preparation Checklist" in titles


def test_cleared_face_profile_never_invents_personalized_hair_claims():
    req = AssistantRequest(
        messages=[
            ChatMessage(
                role="user",
                content="I have a smart casual tech startup interview",
            ),
        ],
        user=UserContext(
            wardrobe=_sample_wardrobe(),
            face=FaceData(faceShape=None, hairType=None),
        ),
    )
    reply = engine.handle(req)
    titles = [c.title for c in reply.cards]
    assert "Grooming & Hair Basics" in titles
    assert not any(t.startswith("Interview Hair:") for t in titles)
    grooming_card = next(c for c in reply.cards if c.title == "Grooming & Hair Basics")
    assert grooming_card.action == "open_grooming"


def test_refinement_updates_constraints_video_and_no_blazer():
    req = AssistantRequest(
        messages=[
            ChatMessage(
                role="user",
                content="What should I wear to a corporate interview?",
            ),
            ChatMessage(role="assistant", content="From your wardrobe..."),
            ChatMessage(role="user", content="it is a video interview, no blazer"),
        ],
        user=UserContext(wardrobe=_sample_wardrobe()),
    )
    reply = engine.handle(req)
    checklist = next(
        c for c in reply.cards if c.title == "Interview Preparation Checklist"
    )
    assert any("Video setup:" in item for item in checklist.items)
    alts = next(
        c for c in reply.cards if c.title == "Practical Alternatives & Gaps"
    )
    assert any("without a blazer" in item for item in alts.items)
    clarification_values = [c.value for c in reply.clarifications]
    assert "it is a video interview" not in clarification_values
    assert "no blazer" not in clarification_values
