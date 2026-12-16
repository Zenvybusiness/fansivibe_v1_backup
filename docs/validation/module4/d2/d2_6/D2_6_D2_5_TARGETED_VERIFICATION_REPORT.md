# D2.6 — D2.5 Targeted Verification Report

## 1. Findings & Minimal Local Corrections

1. **O1 — Information-state semantics (`appearance_evaluation.py`, `skin_evaluation.py`, `test_skin_evaluation.py`):**
   - **Finding:** D2.5 used `SUPPORTED_FEASIBLE` for available non-medical skin attributes (`skin_tone_information`, `surface_appearance_information`, `visible_texture_information`, `tone_evenness_information`, `evidence_and_uncertainty`), which risked conflating information availability with physical feasibility.
   - **Fix:** Added `INFORMATION_AVAILABLE = "information_available"` to `VALID_DIMENSION_STATUSES` in `backend/app/domain/services/appearance_evaluation.py`, updated `skin_evaluation.py` (and `test_skin_evaluation.py`) to emit `INFORMATION_AVAILABLE` for available personal skin attributes, and applied the same semantics consistently in D2.6 `body_evaluation.py`.
2. **O2 — Unsupported raw legacy values (`skin_evaluation.py`):**
   - **Finding:** `build_skin_appearance_input` previously pulled `tr.raw_value` from `ResolutionTrace` even when `explicit_clr` or `explicit_corr` was `True`, and checked `not is_unsupported` before `"cleared"`, which could allow an unsupported legacy `raw_value` to override an explicit clear.
   - **Fix:** Restricted `tr.raw_value` fallback to `not explicit_clr and not explicit_corr`, and ensured `explicit_clr and norm_val is None` always resolves to `"cleared"`.
3. **O3 — Structural non-medical boundary (`skin_evaluation.py`, `test_skin_evaluation.py`):**
   - **Finding:** `_is_medical_scope_request` previously relied on `PROHIBITED_MEDICAL_TERMS` substring matching and `requested_medical_or_treatment`, allowing an unapproved scope string without prohibited keywords to pass in synthetic mode.
   - **Fix:** Added `ALLOWED_NON_MEDICAL_SCOPES` structural allowlist (`fashion_color_coordination`, `skin_color_coordination`, `personal_color_harmony`, `visual_appearance_only`, `non_medical_appearance_observation`) so any unapproved `requested_scope` fails closed as `POLICY_BLOCKED` (`APP-08`, `non_medical_boundary`).
4. **O4 — Consumer regression coverage:**
   - Reverified Complete Looks (`test_complete_looks.py`) and personalized look-feed (`test_for_you_personalization.py`, `test_m12_p1_for_you.py`, `test_cross_feature_consolidation.py`) in the 23-file combined suite (**273 passed, 31 DB-skipped, 0 failed**).
