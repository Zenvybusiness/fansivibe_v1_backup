# D2.4 Knowledge Eligibility and Evaluation Classification Report

## 1. Preserved D2.3 Authorization Classification

`grooming_evaluation.py` reuses the D2.3 Task B environment classification (`_classify_environment`), separating:
- `knowledge_origin` (`ffo_corpus` | `operational_catalog` | `synthetic_fixture`)
- `evaluation_mode` (`authoritative` | `isolated_test_only` | `blocked_or_unavailable` | `synthetic`)
- `authorization_scope` (`authoritative_non_test` | `isolated_test_only_receipt` | `synthetic_only` | `none`)
- `test_only`, `usage_eligible`, `customer_eligible`
- `classification` (`real` | `isolated_test_only` | `synthetic`)
- `synthetic_classification` (`real_evaluation` | `isolated_test_only_receipt` | `isolated_synthetic_fixture`)

## 2. Verified Fail-Closed Safeguards

- Test-only receipt authorization (`TrustAnchor(..., test_only=True)`) forces `customer_eligible=False` and `explanation_eligible=False`.
- Direct `TrustedKnowledgeAuthorization` construction without `resolve_verified_domain_gate` fails closed (`unverified_direct_authorization`).
- Missing snapshot binding (`expected_corpus_digest=None`), mismatched `expected_doc_version`, and mismatched `usage_purpose` all fail closed.
- Mixed-result evaluations preserve per-item eligibility without widening.
