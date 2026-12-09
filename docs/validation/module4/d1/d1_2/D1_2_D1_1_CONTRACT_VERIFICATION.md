# D1.2 — D1.1 Contract Verification Report

## Confirmed Findings & Minimal Local Fixes

1. **Confirmation vs Explicit Correction (`decision_context.py:866`):**
   - *Finding:* `DecisionContext.from_user_state` previously populated `explicit_corrections` whenever `confirmed_by_user is True` or `source in ("user", "manual_correction")`, conflating explicit confirmation of an estimate with an explicit correction event.
   - *Minimal Fix Applied:* Narrowed `explicit_corrections` population to `entry_method == "explicit_correction"`, `source == "manual_correction"`, or `event_kind == "correction"`.
2. **KnowledgeMetadataSnapshot Authorization Semantics (`decision_context.py:517`):**
   - *Finding:* `receipt_verified` is a caller-supplied `bool`; while fail-closed defaults prevent `customer_guidance_eligible=True` when `receipt_verified=False`, a caller could pass `receipt_verified=True` without a verified `ReceiptBundleResult`.
   - *Minimal Fix Applied:* Documented `KnowledgeMetadataSnapshot` explicitly as non-authoritative descriptive metadata; `ContextBuilder` logs a limitation note if any gate-relaxing flag is set and never treats it as production authorization.
3. **Guest Scope in Direct/Factory Construction (`decision_context.py` vs `context_builder.py`):**
   - *Finding:* `DecisionContext.guest()` is clean, whereas `DecisionContext(...)` and `from_user_state(is_authenticated=False, ...)` did not reject persisted owner fields.
   - *Handling:* `ContextBuilder` enforces `OwnerIsolationError` for any persisted owner-specific inputs under a guest `OwnerScope`.

## Preventive Checks Passed

- Deep immutability (`MappingProxyType`, `tuple`, `frozenset`, frozen `FacialAttributeEvidence`) verified.
- Reused contracts (`OwnerContext`, `ExplicitStylePreferences`, `AppearanceProfile`, `WeatherContext`, `LearningControls`) are all `@dataclass(frozen=True)`.
- Derived `body_proportions` preserves `method: "manual_cm_ratio_v1"` provenance.
- `False`, `0`, `0.0`, `()`, and `None` remain distinct.
