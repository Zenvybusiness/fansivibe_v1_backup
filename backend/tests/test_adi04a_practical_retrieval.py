from app.application.grooming_evaluation import evaluate_grooming_intelligence_internal
from app.application.hairstyle_evaluation import evaluate_hairstyle_intelligence_internal
from app.domain.services.context_builder import ContextBuilder
from app.infrastructure.external.knowledge import CatalogKnowledgeSource
from scripts import dev_knowledge as dk


def test_practical_rules_are_retrieved_only_for_isolated_inspection():
    _base, _overlay, docs, _index, _base_ids = dk.merged(dk.DEFAULT_ROOT)
    source = CatalogKnowledgeSource()
    hair = evaluate_hairstyle_intelligence_internal(
        ContextBuilder.build(style_profile={"hair_texture": "curly"}),
        corpus_documents=docs,
        operational_source=source,
        isolated_inspection=True,
        usage_purpose="internal_inspection",
    )
    beard = evaluate_grooming_intelligence_internal(
        ContextBuilder.build(style_profile={"beard_present": True}),
        requested_beard_style="full_beard",
        corpus_documents=docs,
        operational_source=source,
        isolated_inspection=True,
        usage_purpose="internal_inspection",
    )
    expected = {
        "rule-hairstyle-natural-texture-dry-shape",
        "rule-hairstyle-natural-wave-curl-drying-arrangement",
        "rule-hairstyle-feasibility-drying-tools-and-heat-budget",
        "rule-hairstyle-feasibility-daily-direction-reset-and-lift",
        "rule-hairstyle-lifted-style-dry-hold-check",
        "rule-hairstyle-feasibility-texture-aware-cleansing-and-refresh",
        "rule-grooming-beard-construction",
        "rule-grooming-maintenance-routine",
        "rule-grooming-growth-requirements",
        "rule-grooming-growth-uncertainty",
        "rule-grooming-constrained-alternatives",
        "rule-grooming-maintenance-practicality",
        "rule-grooming-trim-technique-and-tools",
    }
    for result, prefix, expected_ids in (
        (hair, "rule-hairstyle-", expected & {"rule-hairstyle-natural-texture-dry-shape", "rule-hairstyle-natural-wave-curl-drying-arrangement", "rule-hairstyle-feasibility-drying-tools-and-heat-budget", "rule-hairstyle-feasibility-daily-direction-reset-and-lift", "rule-hairstyle-lifted-style-dry-hold-check", "rule-hairstyle-feasibility-texture-aware-cleansing-and-refresh"}),
        (beard, "rule-grooming-", expected - {"rule-hairstyle-natural-texture-dry-shape", "rule-hairstyle-natural-wave-curl-drying-arrangement", "rule-hairstyle-feasibility-drying-tools-and-heat-budget", "rule-hairstyle-feasibility-daily-direction-reset-and-lift", "rule-hairstyle-lifted-style-dry-hold-check", "rule-hairstyle-feasibility-texture-aware-cleansing-and-refresh"}),
    ):
        entries = result.candidate_evaluations[0].trace.knowledge_resolution_trace
        practical = [entry for entry in entries if entry.requested_knowledge in expected_ids]
        assert {entry.requested_knowledge for entry in practical} == expected_ids
        assert all(entry.retrieval_result == "retrieved" for entry in practical)
        assert all(entry.eligibility_result == "isolated_inspection_allowed" for entry in practical)

    ordinary = evaluate_hairstyle_intelligence_internal(
        ContextBuilder.build(),
        corpus_documents=docs,
        operational_source=source,
    )
    assert not any(
        entry.requested_knowledge in expected
        for entry in ordinary.candidate_evaluations[0].trace.knowledge_resolution_trace
    )
    ordinary_beard = evaluate_grooming_intelligence_internal(
        ContextBuilder.build(),
        requested_beard_style="full_beard",
        corpus_documents=docs,
        operational_source=source,
    )
    assert not any(
        entry.requested_knowledge in expected
        for entry in ordinary_beard.candidate_evaluations[0].trace.knowledge_resolution_trace
    )
