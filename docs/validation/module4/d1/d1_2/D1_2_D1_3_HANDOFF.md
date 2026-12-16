# D1.2 → D1.3 Handoff

**Prerequisite Complete:** D1.1 (`decision_context.py`) and D1.2 (`context_builder.py`) establish the immutable Stage-1 `DecisionContext` and pure-domain `ContextBuilder` + `ResolutionTrace`.
**D1 Status:** D1 is **not** complete yet; D1.3 (Knowledge Resolution) and D1.4 (Consumer Migration) remain.

---

## Exact Recommended Scope for D1.3 (Knowledge Resolution & Eligibility)

1. **Published-Only Knowledge Resolution:** Resolve applicable published FFO terms, rules, relationships, and operational catalog entries for a resolved `DecisionContext` without relaxing `published_only_enforced=True` or promoting staged drafts.
2. **Gate & Receipt Boundary:** Integrate with `application/knowledge_gates.py` (`resolve_verified_domain_gate`) so dormant K8–K14 gates remain fail-closed unless a verified, trusted `ReceiptBundleResult` is explicitly supplied.
3. **Explicit Exclusions for D1.3:** Do not migrate customer-facing recommendation endpoints, do not alter scoring/ranking weights, and do not enable disabled attribute history or production trust anchors.
