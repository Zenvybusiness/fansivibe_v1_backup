"""Cross-domain fail-closed guidance gate boundary (K15.3).

Provides a shared, fail-closed inspection and future-integration boundary
across the seven K8-K14 guidance domains without altering their distinct
domain semantics or activating any dormant production gate:

- K8  Grooming:  `get_grooming_admission()` -> `GroomingAdmission | None`
- K9  Color:     `get_color_guidance_gate()` -> `ColorKnowledgeGate | None`
- K10 Garment:   `get_garment_guidance_gate()` -> `GarmentKnowledgeGate | None`
- K11 Outfit:    `get_outfit_guidance_gate()` -> `KnowledgeEligibility | None`
- K12 Aesthetic: `get_aesthetic_guidance_gate()` -> `AestheticKnowledgeEligibility | None`
- K13 Occasion:  `get_occasion_guidance_gate()` -> `OccasionKnowledgeEligibility | None`
- K14 Trending:  `get_trend_evaluation_gate()` -> `TrendEvaluationGate | None`

All seven production gate providers remain `None` (HTTP 503 `knowledge_unavailable`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, TypeVar

from app.data.ffo.approval_receipts import ReceiptBundleResult

GateT = TypeVar("GateT")


@dataclass(frozen=True)
class DomainGateStatus:
    """Diagnostic status for one guidance domain gate."""

    domain: str
    provider_name: str
    active: bool
    reason: str


def resolve_verified_domain_gate(
    domain: str,
    *,
    receipt_bundle: ReceiptBundleResult | None = None,
    gate_factory: Callable[[ReceiptBundleResult], GateT] | None = None,
    allow_test_only: bool = False,
) -> GateT | None:
    """Fail-closed boundary for future receipt-backed domain gate resolution.

    Returns `None` unless:
    1. A `receipt_bundle` is explicitly supplied with `bundle_status == "verified"`
       and `is_trusted is True`.
    2. `receipt_bundle.test_only` is `False` (or `allow_test_only=True` in isolated tests).
    3. An explicit `gate_factory` is supplied.
    """
    if receipt_bundle is None or gate_factory is None:
        return None
    if receipt_bundle.bundle_status != "verified" or not receipt_bundle.is_trusted:
        return None
    if receipt_bundle.test_only and not allow_test_only:
        return None
    if not receipt_bundle.approvals:
        return None
    return gate_factory(receipt_bundle)


def inspect_guidance_gate_dormancy() -> tuple[DomainGateStatus, ...]:
    """Inspect all seven K8-K14 production gate providers to confirm dormancy."""
    from app.api.routers import (
        aesthetic_guidance,
        color_guidance,
        garment_guidance,
        grooming_guidance,
        occasion_guidance,
        outfit_guidance,
        trend_analysis,
    )

    providers: tuple[tuple[str, str, Callable[[], object | None]], ...] = (
        ("k8_grooming", "get_grooming_admission", grooming_guidance.get_grooming_admission),
        ("k9_color", "get_color_guidance_gate", color_guidance.get_color_guidance_gate),
        ("k10_garment", "get_garment_guidance_gate", garment_guidance.get_garment_guidance_gate),
        ("k11_outfit", "get_outfit_guidance_gate", outfit_guidance.get_outfit_guidance_gate),
        ("k12_aesthetic", "get_aesthetic_guidance_gate", aesthetic_guidance.get_aesthetic_guidance_gate),
        ("k13_occasion", "get_occasion_guidance_gate", occasion_guidance.get_occasion_guidance_gate),
        ("k14_trending", "get_trend_evaluation_gate", trend_analysis.get_trend_evaluation_gate),
    )
    statuses: list[DomainGateStatus] = []
    for domain, name, fn in providers:
        gate = fn()
        statuses.append(
            DomainGateStatus(
                domain=domain,
                provider_name=name,
                active=gate is not None,
                reason="active" if gate is not None else "dormant_fail_closed",
            )
        )
    return tuple(statuses)
