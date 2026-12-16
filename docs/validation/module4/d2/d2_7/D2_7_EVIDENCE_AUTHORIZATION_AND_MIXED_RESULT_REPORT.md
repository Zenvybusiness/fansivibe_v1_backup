# D2.7 — Evidence, Authorization, and Mixed-Result Safeguards Report

## 1. Evidence & Provenance Preservation

- Preserves original `ResolutionTrace` evidence (`selected_source`, `source_evidence.confidence`, `is_stale`, `has_conflict`), explicit confirmations, explicit corrections, explicit clears, and `manual_cm_ratio_v1` body proportion provenance.
- Never averages unrelated confidence values or fabricates aggregate appearance confidence.
- Keeps experimental `facial_profile_subjects` separate from calibrated measurements (`APP-03`).

## 2. Mixed-Result Authorization Safeguards (`CombinedAuthorizationSummary`)

- Tracks per-domain `knowledge_origin`, `evaluation_mode`, `authorization_scope`, `test_only`, `usage_eligible`, `customer_eligible`, and `explanation_eligible`.
- **No Eligibility Widening:** `combined_customer_eligible` is `True` only if at least one domain is evaluated AND all evaluated domains/relationships are `customer_eligible`, non-`test_only`, non-`synthetic`, and `usage_eligible`.
- An isolated `test_only` receipt in one domain (e.g., `rule-hair-fringe-brow-coverage`) paired with draft/blocked `color` or `garment` keeps `any_test_only=True`, `combined_customer_eligible=False`, and `combined_usage_eligible=False`.
- Forged/unverified direct `TrustedKnowledgeAuthorization` or mismatched corpus digests fail closed in `KnowledgeResolver` and `evaluate_combined_appearance_harmony`.
