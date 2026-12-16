# D2.5 — Knowledge Eligibility and Classification Report

## 1. Three-Way Evaluation Classification

| Classification | `knowledge_origin` | `evaluation_mode` | `authorization_scope` | `test_only` | `customer_eligible` | `explanation_eligible` |
|---|---|---|---|---|---|---|
| Real (blocked/draft) | `ffo_corpus` / `operational_catalog` | `blocked_or_unavailable` | `none` | `False` | `False` | `False` |
| Isolated test-only receipt | `ffo_corpus` | `isolated_test_only` | `isolated_test_only_receipt` | `True` | `False` | `False` |
| Synthetic fixture | `synthetic_fixture` | `synthetic` | `synthetic_only` | `False` | `False` | `False` |

## 2. Mixed-FFO & Authorization Safeguards

- Mixed-FFO (`1` test-only receipt-backed FFO rule + `1` draft FFO rule) keeps per-item `KnowledgeResolver` eligibility distinct and fails closed on aggregate `usage_eligible = False`, `customer_eligible = False`, `explanation_eligible = False`, `skin_color_relationship.status = INELIGIBLE_KNOWLEDGE`.
- Direct `TrustedKnowledgeAuthorization` construction fails closed (`unverified_direct_authorization`, `receipt_verified = False`, `customer_eligible = False`).
- Missing snapshot binding, wrong purpose, and wrong document revision fail closed.
- All 7 K8–K14 production gates remain dormant (`None`); no production `TrustAnchor` is configured.
