# DQR-01 Batch 3 — Customer Preference Enforcement & Budget Decision Correctness Report

**Date:** 2026-12-26  
**Repository:** `/home/tony/projects/fansivibe_v1_backup` (`main` @ `0b66b35dcb8365e23e96a3a5bc0436af1537c51d`, Batch 1 & 2 edits preserved uncommitted)  
**Overall Verdict:** **`DQR-01 Batch 3: PARTIAL`** (no commit, push, deploy, or DB mutation)

---

## 1. Per-Policy Implementation Matrix

| Policy Item | Status | Summary |
|---|---|---|
| Ordinary dislikes (`disliked_aesthetics`) | **PASS** | Implemented single bounded **`-10.0` pts** soft preference penalty in `personalization.py` (clamped `[0.0, 100.0]`, no duplicate/alias double-counting, explicit explanation text). |
| Hard exclusions ("never recommend" aesthetics) | **PARTIAL / BLOCKED** | Existing `excluded_garment_categories` works in D6. No distinct `never_recommend_aesthetics` field exists in `PersonalizationPreferences` or `ExplicitStylePreferences`. Did **not** overload `disliked_aesthetics` or run an unapproved migration. |
| Request-scoped aesthetic overrides | **BLOCKED** | No supported request-scoped override field exists on `/v1/discovery/for-you` or `PersonalizationPreferences`. |
| Unspecified budget (`POL-DQR-02`) | **PASS** | Removed free `+5.0` affordability bonus when `max_price is None`; `"budget_limit"` added to `neutral_dimensions`. Max attainable score without an explicit budget is now `95.0` (with explicit budget satisfied: `100.0`). |
| Explicit budget | **PASS** | Within-budget `+5.0`, over-budget `0.0`, missing price `0.0`, currency mismatch neutral, stock availability (`+5.0`) strictly separated. |
| Regression verification | **PASS** | `169 passed, 20 skipped, 0 failed in 2.46s` (exit 0). |

## 2. Files Modified
- `backend/app/domain/services/personalization.py` — `-10.0` ordinary dislike penalty + removed free `+5.0` no-budget bonus.
- `backend/tests/test_e5b_preference_consumers.py` — updated `test_disliked_and_excluded_values_do_not_add_new_ranking_effects` per `POL-DQR-01`.
- `backend/tests/test_for_you_personalization.py` — updated 4 no-budget baseline assertions (`15.0` → `10.0`, totals `-5.0`) per `POL-DQR-02`.
- `backend/tests/test_dqr01_benchmark.py` — updated `DQR-31`/`DQR-32`, added `DQR-61`..`DQR-66` (**66 cases total**, `engineer-proposed`).
- `docs/validation/decision_quality/DQR01_BATCH3_REPORT.md` — this report.

## 3. Exact Penalty Rationale
`-10.0` pts equals two-thirds of the existing `+15.0` aesthetic match bonus in `personalization.py`, strong enough to meaningfully reorder candidates while keeping scores clamped `[0.0, 100.0]`. It is a deterministic heuristic policy, **not** a calibrated probability.

## 4. Verification
- `backend/.venv/bin/pytest -q backend/tests/test_dqr01_benchmark.py backend/tests/test_for_you_personalization.py backend/tests/test_e5b_preference_consumers.py backend/tests/test_analysis_rules.py backend/tests/test_c02_palette.py backend/tests/test_ffo_compatibility.py --tb=short` → **`169 passed, 20 skipped, 0 failed in 2.46s`** (exit 0).
- **Not verified in sandbox:** Live PostgreSQL (20 DB tests skipped), Flutter SDK, Ollama GPU.

## 5. Remaining Schema / API Dependencies (Founder Approval Required)
1. Approve adding a distinct `never_recommend_aesthetics` field (or equivalent) to `ExplicitStylePreferences` / `PersonalizationPreferences` + migration if aesthetic hard exclusions are desired.
2. Approve a request-scoped `override_disliked_aesthetics` query/DTO parameter for `/v1/discovery/for-you` if users should temporarily override ordinary dislikes per request.
