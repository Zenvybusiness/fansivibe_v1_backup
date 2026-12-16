# D2.6 — Knowledge Eligibility and Classification Report

## 1. Three-Way Classification

- **`real` (`real_evaluation`):** Authoritative FFO corpus queries (`rule-body-to-garment-relationship`, `rule-size-physical-fit-evidence`, `rule-silhouette-and-proportion`) are all `draft` with `confidence: null` -> `customer_eligible=False`, `usage_eligible=False`, `explanation_eligible=False`, `POLICY_BLOCKED`.
- **`isolated_test_only` (`isolated_test_only_receipt`):** Mixed FFO pair with one test-only `TrustAnchor` receipt-backed rule and one draft rule preserves per-item eligibility (`test_only=True`, `customer_eligible=False`, `usage_eligible=False`, `explanation_eligible=False`).
- **`synthetic` (`isolated_synthetic_fixture`):** `SyntheticBodyGarmentConstraintSpec` verifies generic `candidate_garment_cm - body_cm` ease comparison mechanics in isolation (`customer_eligible=False`, `explanation_eligible=False`).

Direct `TrustedKnowledgeAuthorization`, missing snapshot binding, and mismatched purpose/revision all fail closed.
