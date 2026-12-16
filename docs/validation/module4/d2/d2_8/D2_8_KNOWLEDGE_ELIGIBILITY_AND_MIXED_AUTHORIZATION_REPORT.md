# D2.8 — Knowledge Eligibility and Mixed Authorization Report

## 1. Fail-Closed Knowledge Authorization (`KnowledgeResolver` & `TrustedKnowledgeAuthorization`)

- Direct construction of `TrustedKnowledgeAuthorization` without `_TRUSTED_AUTH_TOKEN` fails closed.
- Missing or mismatched `expected_corpus_digest`, `expected_doc_version`, `domain`, or `usage_purpose` fails closed.
- Expired or withdrawn receipts remain restricted; `test_only` receipts never grant `customer_eligible=True` or `explanation_eligible=True`.
- Synthetic fixtures (`is_synthetic=True`) never grant `usage_eligible=True`, `customer_eligible=True`, or `explanation_eligible=True`.
- Draft records (`414` of `489` authoritative docs) remain ineligible under `DEC-032`/`DEC-033`/`DEC-034`.

## 2. Mixed-Result & Optional-Domain Semantics (`CombinedAuthorizationSummary`)

Verified in `test_mixed_authorization_no_widening_and_six_consumer_parity` (`backend/tests/test_combined_appearance_evaluation.py`):

- **Mixed Authorized + Ineligible:** When `face` has an authorized isolated test-only receipt (`usage_eligible=True`, `test_only=True`, `customer_eligible=False`) and `skin` is ineligible (`usage_eligible=False`):
  - `per_domain_eligibility["face"]["usage_eligible"]` remains `True` (not falsely relabeled).
  - `per_domain_eligibility["face"]["customer_eligible"]` remains `False`.
  - `per_domain_eligibility["skin"]["usage_eligible"]` is `False`.
  - `combined_usage_eligible` is `False` (fail-closed for the combined conclusion).
  - `combined_customer_eligible` is `False`.
  - `combined_explanation_eligible` is `False`.
  - `any_test_only` is `True`, `any_ineligible` is `True`.
- **Unrequested Domains:** Domains not requested in `CombinedAppearanceRequest` are omitted from `per_domain_eligibility` and do not introduce artificial ineligibility.
