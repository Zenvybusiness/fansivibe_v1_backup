# D1.4A — Authorization and Isolation Verification

## 1. D1.3 Contract Safety Verification (Task C)

Inspected `TrustedKnowledgeAuthorization`, `KnowledgeQuery`, `KnowledgeResolutionResult`, `CombinedDecisionInput`, `KnowledgeResolver`, and `backend/app/application/knowledge_resolution.py` against all 11 safety checks:

1. **Caller-provided metadata cannot grant eligibility:** Verified (`_inspect_non_authoritative_metadata` ignores `receipt_verified`, `customer_guidance_eligible`, `published_only_enforced`, emits warnings, and disables `gate_active` on digest mismatch).
2. **Directly constructed `TrustedKnowledgeAuthorization` cannot bypass trusted boundary (Defect Fixed):**
   - *Finding:* Previously, directly instantiating `TrustedKnowledgeAuthorization(domain=..., gate_active=True, receipt_bundle=...)` in pure domain bypassed `resolve_verified_domain_gate`.
   - *Minimal Fix:* Added module-private `_TRUSTED_AUTH_TOKEN` and `issue_verified_authorization(...)` in `knowledge_resolver.py`, wired from `knowledge_resolution.py` only when `verified_gate is not None`. `_bundle_is_usable` now rejects direct construction with `"unverified_direct_authorization"`.
3. **Customer inputs cannot activate `allow_test_only` or `isolated_inspection`:** Verified; `evaluate_hairstyle_internal` defaults both to `False` and customer endpoints are not wired.
4. **Actual loaded snapshot content used for digest binding:** Verified (`snapshot_digest = corpus.content_digest(docs)` in `knowledge_resolution.py`).
5. **Missing snapshot binding cannot enable receipt-backed eligibility (Defect Fixed):**
   - *Finding:* Previously, `_bundle_is_usable` only checked `expected_corpus_digest != snapshot_digest` when both were truthy, allowing `snapshot_digest=None` to pass.
   - *Minimal Fix:* Added `if not snapshot_digest: return False, "missing_snapshot_binding"` in `_bundle_is_usable`.
6. **Version-specific authorization:** Verified (`expected_doc_version` and `corpus.is_rankable` / `matching_diags` enforce exact version match).
7. **Purpose-specific authorization:** Verified (`auth.purpose != requested_purpose` returns `"usage_purpose_mismatch"`).
8. **Deprecated, draft, and reviewed-only records restricted:** Verified in `_evaluate_doc_eligibility`.
9. **Non-exact alias and related mappings not promoted to exact equivalence:** Verified (`textured_quiff` → `related`, `side_part` → unmapped).
10. **Unresolved relationship endpoints cannot become actionable compatibility knowledge:** Verified.
11. **Available claims remain distinct from eligible decision evidence:** Verified.

## 2. Domain-Count Discrepancy Reconciliation

- **Discrepancy:** D1.3 summary text (`CURRENT_STATE.md` line 9) stated "10 knowledge domains" while listing **11** domains (`face`, `hair`, `grooming`, `color`, `garment`, `footwear`, `accessory`, `outfit`, `aesthetic`, `occasion`, `trend`).
- **Verification:** `SUPPORTED_DOMAINS` in `knowledge_resolver.py` and `D1_3_DOMAIN_KNOWLEDGE_RESOLUTION_MATRIX.csv` both contain **11** domains. Documentation updated in `CURRENT_STATE.md` to state 11 domains accurately.
