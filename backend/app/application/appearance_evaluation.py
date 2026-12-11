"""Internal / Test-Only Application Composition for Appearance Evaluation Pilot (D2.1).

Connects `ContextBuildResult` (D1.2) + `resolve_domain_knowledge` (D1.3) +
`evaluate_hairstyle_feasibility_pilot` / `evaluate_grooming_feasibility_pilot` (D2.1).

IMPORTANT:
- Internal / test-only boundary.
- NOT wired to any FastAPI router or customer-facing endpoint.
- All 7 K8-K14 production gates remain dormant (`None`).
- K7 `hairstyle_pilot.py` and K8 `grooming_pilot.py` remain internal-only.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from app.application.grooming_consumer import DEFAULT_GROOMING_QUERIES
from app.application.hairstyle_consumer import DEFAULT_HAIRSTYLE_QUERIES
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services.appearance_evaluation import (
    AppearancePilotResult,
    SyntheticConstraintSpec,
    evaluate_grooming_feasibility_pilot,
    evaluate_hairstyle_feasibility_pilot,
)
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.grooming_consumer import GroomingJourney
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


def evaluate_hairstyle_pilot_internal(
    context_result: ContextBuildResult,
    *,
    queries: Sequence[KnowledgeQuery] = DEFAULT_HAIRSTYLE_QUERIES,
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    available_daily_minutes: int | None = None,
    available_weekly_minutes: int | None = None,
    synthetic_constraints: Mapping[str, SyntheticConstraintSpec] | None = None,
) -> AppearancePilotResult:
    """Internal-only application entry point for D2.1 hairstyle feasibility pilot."""
    source = operational_source if operational_source is not None else CatalogKnowledgeSource()
    combined_input = resolve_domain_knowledge(
        context_result,
        decision_task="hairstyle_recommendation",
        domain="hair",
        queries=queries,
        corpus_documents=corpus_documents,
        operational_source=source,
        receipt_bundle=receipt_bundle,
        allow_test_only=allow_test_only,
        isolated_inspection=isolated_inspection,
        expected_corpus_digest=expected_corpus_digest,
        expected_doc_version=expected_doc_version,
        usage_purpose=usage_purpose,
        evaluation_time=evaluation_time,
    )
    return evaluate_hairstyle_feasibility_pilot(
        combined_input,
        knowledge_source=source,
        saved_look_records=saved_look_records,
        available_daily_minutes=available_daily_minutes,
        available_weekly_minutes=available_weekly_minutes,
        synthetic_constraints=synthetic_constraints,
    )


def evaluate_grooming_pilot_internal(
    context_result: ContextBuildResult,
    *,
    journey: GroomingJourney = "beard",
    requested_beard_style: str = "",
    queries: Sequence[KnowledgeQuery] = DEFAULT_GROOMING_QUERIES,
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    available_daily_minutes: int | None = None,
    available_weekly_minutes: int | None = None,
    synthetic_constraints: Mapping[str, SyntheticConstraintSpec] | None = None,
) -> AppearancePilotResult:
    """Internal-only application entry point for D2.1 beard/grooming feasibility pilot."""
    source = operational_source if operational_source is not None else CatalogKnowledgeSource()
    decision_task = (
        "beard_recommendation" if journey == "beard" else "general_grooming_recommendation"
    )
    combined_input = resolve_domain_knowledge(
        context_result,
        decision_task=decision_task,
        domain="grooming",
        queries=queries,
        corpus_documents=corpus_documents,
        operational_source=source,
        receipt_bundle=receipt_bundle,
        allow_test_only=allow_test_only,
        isolated_inspection=isolated_inspection,
        expected_corpus_digest=expected_corpus_digest,
        expected_doc_version=expected_doc_version,
        usage_purpose=usage_purpose,
        evaluation_time=evaluation_time,
    )
    return evaluate_grooming_feasibility_pilot(
        combined_input,
        knowledge_source=source,
        journey=journey,
        requested_beard_style=requested_beard_style,
        saved_look_records=saved_look_records,
        available_daily_minutes=available_daily_minutes,
        available_weekly_minutes=available_weekly_minutes,
        synthetic_constraints=synthetic_constraints,
    )
