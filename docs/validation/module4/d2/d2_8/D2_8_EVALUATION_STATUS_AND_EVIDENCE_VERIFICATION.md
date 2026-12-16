# D2.8 — Evaluation Status and Evidence Verification

## 1. Shared 12-Status Vocabulary (`VALID_DIMENSION_STATUSES`)

Verified in `backend/app/domain/services/appearance_evaluation.py` (12 exact statuses):

1. `supported_compatible` — Supported aesthetic/visual compatibility (synthetic or authorized test-only).
2. `supported_incompatible` — Supported incompatibility (synthetic or authorized test-only).
3. `supported_feasible` — Supported physical/construction/maintenance feasibility (synthetic or authorized test-only).
4. `supported_constraint` — Supported construction/maintenance constraint (synthetic or authorized test-only).
5. `conditional_feasibility` — Feasibility/compatibility conditional on styling or context (e.g. isolated test-only K6 receipt).
6. `information_available` — Personal attribute/proportion is resolved and available, **without** implying compatibility or feasibility (used in Skin D2.5 and Body D2.6).
7. `unknown` — Missing personal information or unknown growth capability (never treated as incompatibility).
8. `not_evaluated` — Unrequested domain/dimension or beard dimensions when `journey="grooming"` or `beard_present=False` (never treated as failure).
9. `unsupported_knowledge` — No FFO rule/formula/construction contract exists.
10. `ineligible_knowledge` — FFO document exists but is draft/unreviewed/ineligible under `DEC-032`/`DEC-033`/`DEC-034`.
11. `conflicting_information` — Unresolved conflict between sources preserved without silent overwrite.
12. `policy_blocked` — Blocked by unresolved `APP-01..08`, `POL-13..15`, `POL-17..19`, or structural non-medical scope allowlist (never a negative judgment about the user).

## 2. Information Quality & Evidence Semantics Verified

- **Source Precedence & Corrections:** Explicit user corrections override unconfirmed AI observations; `ResolutionTrace.raw_value` cannot override explicit clears or corrections.
- **Beard Atomic Clear:** `beard_present=False` atomically clears all 7 `BEARD_DETAILS` fields; stale legacy data does not revive them; clean-shaven state never implies permanent growth inability.
- **Tri-State & Zero vs Missing:** `cowlick_present` (`True`/`False`/`None`), `beard_present` (`True`/`False`/`None`), and `0` minutes/cm vs `None` are strictly preserved.
- **Skin & Body Safety:** `skin_tone` prefixes (`w`/`c`) never infer `skin_undertone`; `11` body measurements reject booleans, `NaN`, `inf`, and `<=0`; derived proportions (`manual_cm_ratio_v1`) preserve provenance and omit ratios when denominators are missing/invalid.
- **No Aggregate Scores:** Zero numerical attractiveness, body-quality, skin-quality, or combined harmony scores exist anywhere in D2.
