"""Focused K9.2 tests for internal connected color intelligence."""

from copy import deepcopy
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.application import color_intelligence as ci
from app.data.ffo import corpus
from app.domain.ports.repositories import UserProfileRecord, WardrobeItemRecord

INDEX = ci.default_index()


def item(color: str, role: str = "base", item_id: str | None = None, **kwargs) -> ci.ColorWardrobeItem:
    return ci.ColorWardrobeItem(color=color, role=role, item_id=item_id, **kwargs)


def evaluate(request: ci.ColorRequest, context: ci.ColorUserContext | None = None, gate=None) -> ci.ColorEvaluation:
    return ci.evaluate(INDEX, request, context, gate)


def profile(preferences: dict | None = None, style_profile: dict | None = None) -> UserProfileRecord:
    return UserProfileRecord(
        user_id=uuid4(),
        display_name="Owner",
        style_profile=style_profile or {},
        preferences=preferences or {},
        settings={},
        flags={},
        version=1,
    )


def wardrobe_item(color: str, category: str = "tops", item_id=None) -> WardrobeItemRecord:
    now = datetime.now(timezone.utc)
    return WardrobeItemRecord(
        id=item_id or uuid4(),
        user_id=uuid4(),
        name=f"{color} item",
        category=category,
        color=color,
        material=None,
        is_favorite=False,
        image_ref=None,
        created_at=now,
        updated_at=now,
    )


def test_all_twelve_subjects_are_executable():
    evaluation = evaluate(ci.ColorRequest(items=(item("navy"), item("beige"))))
    assert set(evaluation.coverage) == set(ci.SUBJECTS)
    assert len(evaluation.coverage) == 12


def test_navy_beige_do_not_receive_automatic_clash():
    evaluation = evaluate(ci.ColorRequest(items=(item("navy"), item("beige"))))
    statements = " ".join(
        finding.statement for finding in evaluation.dimensions["relationships"].findings
    ).casefold()
    assert evaluation.status == "supported_with_conditions"
    assert evaluation.dimensions["relationships"].status == "supported"
    assert "pairing relationship" in statements or "neutral anchor" in statements
    assert "clash" not in statements
    assert "incompatible" not in statements


def test_olive_trousers_get_available_wardrobe_alternative():
    context = ci.ColorUserContext(
        wardrobe=(item("khaki", role="base", item_id="trousers-khaki", owned=True, available=True),)
    )
    evaluation = evaluate(
        ci.ColorRequest(
            items=(item("olive", item_id="trousers-olive"),),
            temporary_disliked_colors=("olive",),
            wants_alternatives=True,
        ),
        context,
    )
    assert evaluation.preferences["effects"]
    assert evaluation.alternatives
    alternative = evaluation.alternatives[0]
    assert alternative.alternative_canonical_id == "khaki"
    assert alternative.replaces_item_id == "trousers-olive"
    assert alternative.kind == "relationship_alternative"
    assert alternative.owned is True


def test_emerald_remains_distinct_and_ffo_only():
    evaluation = evaluate(ci.ColorRequest(items=(item("emerald"), item("olive"))))
    emerald = evaluation.resolved_items[0]
    olive = evaluation.resolved_items[1]
    assert emerald["canonical_id"] == "emerald"
    assert emerald["operational_status"] == "unsupported_operational"
    assert emerald["database_code"] is None
    assert olive["canonical_id"] == "olive"
    assert emerald["canonical_id"] != olive["canonical_id"]
    assert evaluation.status != "knowledge_unavailable"


def test_alias_and_canonical_identity_are_equivalent():
    alias = evaluate(ci.ColorRequest(items=(item("gray"), item("navy"))))
    canonical = evaluate(ci.ColorRequest(items=(item("grey"), item("navy"))))
    assert alias.resolved_items[0]["resolution"] == "alias"
    assert canonical.resolved_items[0]["resolution"] == "exact"
    assert alias.resolved_items[0]["canonical_id"] == "grey"
    assert canonical.resolved_items[0]["canonical_id"] == "grey"
    assert alias.dimensions["relationships"].status == canonical.dimensions["relationships"].status


def test_unknown_color_is_not_guessed_and_requests_clarification():
    evaluation = evaluate(ci.ColorRequest(items=(item("chartreuse"), item("navy"))))
    assert evaluation.status == "needs_information"
    assert evaluation.resolved_items[0]["canonical_id"] is None
    assert evaluation.questions
    assert evaluation.questions[0].kind == "color"


@pytest.mark.parametrize(
    "palette, colors",
    (
        ("monochrome", ("navy", "navy")),
        ("warm", ("beige", "olive")),
        ("cool", ("navy", "light_blue")),
        ("earth tones", ("beige", "olive")),
        ("pastel", ("blush", "cream")),
        ("high contrast", ("black", "white")),
    ),
)
def test_all_supported_palette_requests_have_an_interpretation(palette, colors):
    evaluation = evaluate(ci.ColorRequest(items=tuple(item(color) for color in colors), palette=palette))
    assert evaluation.palette["status"] in {"supported", "supported_with_conditions"}
    assert evaluation.palette["claim_ref"]
    assert evaluation.palette["interpretation"]


def test_unsupported_palette_is_not_silently_accepted():
    evaluation = evaluate(ci.ColorRequest(items=(item("navy"), item("white")), palette="neon"))
    assert evaluation.palette["status"] == "unsupported"
    assert evaluation.palette["claim_ref"] is None


def test_preferred_color_is_used_as_positive_signal():
    context = ci.ColorUserContext(preferred_colors=("navy",))
    evaluation = evaluate(ci.ColorRequest(items=(item("navy"), item("beige"))), context)
    findings = " ".join(finding.statement for finding in evaluation.dimensions["preferences"].findings)
    assert "preferred" in findings.casefold()
    assert evaluation.dimensions["preferences"].status == "supported"


def test_disliked_color_is_not_ignored():
    context = ci.ColorUserContext(disliked_colors=("burgundy",))
    evaluation = evaluate(ci.ColorRequest(items=(item("burgundy"), item("beige"))), context)
    statuses = {finding.status for finding in evaluation.dimensions["preferences"].findings}
    assert "avoid" in statuses
    assert evaluation.dimensions["preferences"].status == "supported_with_conditions"


def test_explicit_exclusion_is_hard_and_alternative_respects_it():
    context = ci.ColorUserContext(wardrobe=(item("charcoal", role="base", item_id="top-charcoal", owned=True, available=True),))
    evaluation = evaluate(
        ci.ColorRequest(
            items=(item("black", item_id="top-black"),),
            exclusions=("black",),
            wants_alternatives=True,
        ),
        context,
    )
    assert evaluation.dimensions["preferences"].status == "blocked"
    assert evaluation.alternatives
    assert all(alternative.alternative_canonical_id != "black" for alternative in evaluation.alternatives)
    assert evaluation.alternatives[0].alternative_canonical_id == "charcoal"


def test_temporary_preference_conflict_is_exposed():
    context = ci.ColorUserContext(preferred_colors=("navy",))
    evaluation = evaluate(
        ci.ColorRequest(
            items=(item("navy"), item("beige")),
            temporary_disliked_colors=("navy",),
        ),
        context,
    )
    assert evaluation.status == "conflict"
    assert any(question.kind == "preference" for question in evaluation.questions)
    assert evaluation.learning["persisted"] is False


def test_returning_owner_information_changes_preference_assessment():
    owner = profile({"explicit_style_preferences": {"dislikedColors": ["burgundy"]}})
    guest = evaluate(ci.ColorRequest(items=(item("burgundy"), item("beige"))))
    returning = evaluate(
        ci.ColorRequest(items=(item("burgundy"), item("beige"))),
        ci.ColorUserContext.from_owner(owner),
    )
    assert guest.dimensions["preferences"].status == "supported"
    assert returning.dimensions["preferences"].status == "supported_with_conditions"
    assert any(finding.status == "avoid" for finding in returning.dimensions["preferences"].findings)


def test_guest_and_returning_owner_are_consistent_without_relevant_information():
    owner = profile()
    request = ci.ColorRequest(items=(item("navy"), item("beige")))
    guest = evaluate(request)
    returning = evaluate(request, ci.ColorUserContext.from_owner(owner))
    assert guest.status == returning.status
    assert guest.coverage == returning.coverage


def test_no_appearance_profile_is_required_for_ordinary_coordination():
    evaluation = evaluate(ci.ColorRequest(items=(item("navy"), item("beige"))))
    assert evaluation.dimensions["personal_harmony"].status == "not_assessed"
    assert evaluation.status == "supported_with_conditions"


def test_appearance_inputs_are_projected_but_suitability_is_withheld():
    context = ci.ColorUserContext(
        skin_tone="w04",
        skin_tone_source="user",
        skin_tone_confirmed=True,
        undertone="warm",
        undertone_source="user",
        undertone_confirmed=True,
        hair_color="black",
        hair_color_source="user",
        hair_color_confirmed=True,
    )
    evaluation = evaluate(ci.ColorRequest(items=(item("navy"), item("beige"))), context)
    assert evaluation.dimensions["personal_harmony"].status == "withheld"
    assert evaluation.dimensions["appearance_coordination"].status == "withheld"
    assert evaluation.information["user_model"]["personal_suitability_used"] is False
    statements = " ".join(finding.statement for finding in evaluation.dimensions["personal_harmony"].findings)
    assert "withheld" in statements.casefold()
    assert "score" not in statements.casefold()


def test_material_and_lighting_uncertainty_is_preserved():
    evaluation = evaluate(ci.ColorRequest(items=(item("navy"), item("beige")), lighting=None))
    assert evaluation.dimensions["material_lighting"].status == "supported_with_conditions"
    joined = " ".join(evaluation.limitations).casefold()
    assert "material is missing" in joined
    assert "lighting is not supplied" in joined


def test_occasion_and_explicit_dress_requirements_affect_context():
    evaluation = evaluate(
        ci.ColorRequest(
            items=(item("navy"), item("beige")),
            occasion="office",
            dress_requirements=("business_casual",),
        )
    )
    assert evaluation.dimensions["context"].status == "supported_with_conditions"
    assert evaluation.context["occasion"]["value"] == "office"
    assert evaluation.context["dress_requirements"]["values"] == ["business_casual"]


def test_missing_wardrobe_availability_prevents_ownership_claims():
    evaluation = evaluate(
        ci.ColorRequest(
            items=(item("olive", item_id="trousers-olive"),),
            temporary_disliked_colors=("olive",),
            wants_alternatives=True,
        )
    )
    assert evaluation.alternatives == ()
    assert evaluation.dimensions["alternatives"].status == "no_alternative"
    assert any("no supported available alternative" in value.casefold() for value in evaluation.limitations)


def test_zero_budget_boundary_respects_no_purchase():
    context = ci.ColorUserContext(max_budget=0, no_purchase=True)
    evaluation = evaluate(
        ci.ColorRequest(
            items=(item("olive", item_id="trousers-olive"),),
            temporary_disliked_colors=("olive",),
            wants_alternatives=True,
        ),
        context,
    )
    assert evaluation.context["no_purchase"] is True
    assert evaluation.alternatives == ()
    assert evaluation.dimensions["context"].status == "supported_with_conditions"


def test_clarification_answer_and_correction_re_evaluate_without_persistence():
    interaction = ci.ColorInteraction.create(
        ci.ColorRequest(items=(item("chartreuse", item_id="top-chartreuse"), item("navy"))),
        index=INDEX,
    )
    question = next(question for question in interaction.evaluation.questions if question.kind == "color")
    corrected = interaction.answer(question.question_id, "navy")
    assert corrected.request.items[0].color == "navy"
    assert corrected.evaluation.status != "needs_information"
    assert corrected.evaluation.learning["temporary_answers_applied"] is True
    assert corrected.evaluation.learning["persisted"] is False


def test_missing_and_stale_palette_claims_withhold_the_conclusion():
    missing = ci.ColorKnowledgeGate(
        INDEX,
        unavailable_claim_ids=frozenset({("rule-color-palette-vocabulary", "palette-high-contrast")}),
    )
    missing_eval = evaluate(
        ci.ColorRequest(items=(item("black"), item("white")), palette="high contrast"),
        gate=missing,
    )
    assert missing_eval.palette["status"] == "knowledge_unavailable"
    assert missing_eval.status == "knowledge_unavailable"

    stale = ci.ColorKnowledgeGate(INDEX, unavailable_evidence_doc_ids=frozenset({"term-black"}))
    stale_eval = evaluate(
        ci.ColorRequest(items=(item("black"), item("white")), palette="high contrast"),
        gate=stale,
    )
    assert stale_eval.palette["status"] == "knowledge_unavailable"

    stale_revision = ci.ColorKnowledgeGate(INDEX, expected_revisions=(("term-black", 99),))
    stale_revision_eval = evaluate(
        ci.ColorRequest(items=(item("black"), item("white")), palette="high contrast"),
        gate=stale_revision,
    )
    assert stale_revision_eval.palette["status"] == "knowledge_unavailable"


def test_user_model_projection_is_not_mutated():
    owner = profile(
        {
            "explicit_style_preferences": {
                "preferredColors": ["navy"],
                "dislikedColors": ["burgundy"],
            },
            "appearance_goals": "a calmer look",
        },
        {"skin_tone": "w04", "skin_undertone": "warm"},
    )
    wardrobe = (wardrobe_item("navy", "tops"), wardrobe_item("beige", "bottoms"))
    profile_before = deepcopy(owner)
    wardrobe_before = deepcopy(wardrobe)
    context = ci.ColorUserContext.from_owner(owner, wardrobe)
    evaluate(ci.ColorRequest(items=(item("navy"), item("burgundy"))), context)
    assert owner == profile_before
    assert wardrobe == wardrobe_before


def test_knowledge_digests_match_current_baseline():
    documents = corpus.load_documents()
    published = [document for document in documents if document["status"] == "published"]
    assert corpus.content_digest(documents) == (
        "5b61d2a21263b88c17bd119f833d0d89adf26239fe26b770398188d96256b821"
    )
    assert corpus.content_digest(published) == (
        "88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083"
    )
