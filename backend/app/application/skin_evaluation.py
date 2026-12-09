"""Internal / Test-Only Application Composition for Skin Appearance Intelligence (D2.5).

Connects `ContextBuildResult` (D1.2) + `resolve_domain_knowledge` (D1.3) +
`evaluate_skin_appearance_intelligence` (D2.5).

IMPORTANT:
- Internal / test-only boundary.
- NOT wired to any FastAPI router or customer-facing endpoint.
- All 7 K8-K14 production gates remain dormant (`None`).
- K9 `color_guidance.py` and `color_intelligence.py` remain separate.
- `APP-08`, `POL-15`, and `POL-19` remain inactive/blocked.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.domain.services.skin_evaluation import (
    ColorCandidateQuery,
    SkinAppearanceResult,
    SyntheticSkinColorConstraintSpec,
    evaluate_skin_appearance_intelligence,
)
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

DEFAULT_D25_SKIN_COLOR_QUERIES: tuple[KnowledgeQuery, ...] = (
    KnowledgeQuery(
        domain="color",
        rule_id="rule-color-appearance-coordination",
        subject="skin_color_coordination",
    ),
    KnowledgeQuery(
        domain="color",
        rule_id="rule-color-personal-harmony",
        subject="personal_color_harmony",
    ),
)


def evaluate_skin_appearance_internal(
    context_result: ContextBuildResult,
    *,
    decision_task: str = "skin_appearance_evaluation",
    queries: Sequence[KnowledgeQuery] = DEFAULT_D25_SKIN_COLOR_QUERIES,
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
    color_queries: Sequence[ColorCandidateQuery] | None = None,
    synthetic_constraints: Mapping[str, SyntheticSkinColorConstraintSpec] | None = None,
) -> SkinAppearanceResult:
    """Internal-only application entry point for D2.5 Skin Appearance Intelligence."""
    source = operational_source if operational_source is not None else CatalogKnowledgeSource()
    combined_input = resolve_domain_knowledge(
        context_result,
        decision_task=decision_task,
        domain="color",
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
    authorized_test_k9 = bool(
        receipt_bundle is not None
        and receipt_bundle.bundle_status == "verified"
        and receipt_bundle.is_trusted
        and (not receipt_bundle.test_only or allow_test_only)
    )
    return evaluate_skin_appearance_intelligence(
        combined_input,
        color_queries=color_queries,
        synthetic_constraints=synthetic_constraints,
        allow_authorized_k9_test_eval=authorized_test_k9,
    )
