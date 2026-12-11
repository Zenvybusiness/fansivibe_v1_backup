"""Application composition for Module 4 Shared Knowledge Resolution (D1.3).

Wires `app.application.knowledge_gates.resolve_verified_domain_gate`,
`CatalogKnowledgeSource`, and FFO corpus loading into the pure-domain
`KnowledgeResolver` without altering dormant production gates or migrating
customer consumers.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any

from app.application.knowledge_gates import resolve_verified_domain_gate
from app.data.ffo import corpus
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    KnowledgeQuery,
    KnowledgeResolver,
    TrustedKnowledgeAuthorization,
    issue_verified_authorization,
)
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


def resolve_domain_knowledge(
    context_result: ContextBuildResult,
    *,
    decision_task: str,
    domain: str,
    queries: Sequence[KnowledgeQuery],
    corpus_documents: list[dict[str, Any]] | None = None,
    operational_source: KnowledgeSource | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
) -> CombinedDecisionInput:
    """Resolve knowledge for `context_result` using verified gate composition."""
    docs = corpus_documents if corpus_documents is not None else corpus.load_documents()
    corpus_index = corpus.build_index(docs)
    snapshot_digest = corpus.content_digest(docs)

    verified_gate = resolve_verified_domain_gate(
        domain,
        receipt_bundle=receipt_bundle,
        gate_factory=(lambda bundle: bundle) if receipt_bundle is not None else None,
        allow_test_only=allow_test_only,
    )

    if verified_gate is not None:
        authorization = issue_verified_authorization(
            domain=domain,
            purpose=usage_purpose,
            receipt_bundle=verified_gate,
            allow_test_only=allow_test_only,
            isolated_inspection=isolated_inspection,
            expected_corpus_digest=expected_corpus_digest,
            expected_doc_version=expected_doc_version,
        )
    else:
        authorization = TrustedKnowledgeAuthorization(
            domain=domain,
            purpose=usage_purpose,
            gate_active=False,
            receipt_bundle=receipt_bundle,
            allow_test_only=allow_test_only,
            isolated_inspection=isolated_inspection,
            expected_corpus_digest=expected_corpus_digest,
            expected_doc_version=expected_doc_version,
        )

    source = operational_source if operational_source is not None else CatalogKnowledgeSource()
    knowledge_result = KnowledgeResolver.resolve(
        context_result,
        decision_task=decision_task,
        queries=queries,
        corpus_index=corpus_index,
        operational_source=source,
        authorization=authorization,
        snapshot_digest=snapshot_digest,
        evaluation_time=evaluation_time,
    )
    return KnowledgeResolver.build_combined_input(context_result, knowledge_result)
