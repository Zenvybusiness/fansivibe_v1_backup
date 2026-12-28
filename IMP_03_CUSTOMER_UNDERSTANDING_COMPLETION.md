# IMP-03 — Complete Shared Customer Understanding (M2)

Date: 2026-12-28  
Repository HEAD: `ad1fc8ae` (all prior IMP-01, IMP-02, IMP-01/02-V, visual catalogue, and staging edits preserved untouched)  
Scope: M2.01–M2.10 (`D02`, `D03 S09`, `D04 M2`)  
References: `EXPECTED_VS_ACTUAL_PRODUCT.md`, `FINAL_APPLICATION_IMPLEMENTATION_PLAN.md`, `IMP_01_CUSTOMER_FOUNDATION_COMPLETION.md`, `IMP_02_APPEARANCE_FOUNDATION_COMPLETION.md`, `IMP_01_02_FULL_VERIFICATION_AND_DEFECT_REPORT.md`, `FC_02_CUSTOMER_INTELLIGENCE_CLOSURE.md`, `DECISIONS.md` (DEC-061).

## 1. M2.01–M2.10 Status Matrix

| ID | Responsibility | Authoritative Existing Implementation | Status |
|---|---|---|---|
| **M2.01** | Customer Retrieval | `ContextBuilder` (`context_builder.py`), `OwnerScope`, `_validate_owner_isolation`, `OwnerContext` | COMPLETE (preserved) |
| **M2.02** | Attribute Interpretation | `DecisionContext` (`decision_context.py`), `FieldResolutionTrace`, `current_hair_beard.py`, `skin_body_profile.py` | COMPLETE (preserved; DEC-054/056/062 limits intact) |
| **M2.03** | Preference Intelligence | `ExplicitStylePreferences` (`style_preferences.py`), FC-02 hard vs soft separation, `PreferenceSuggestions` | COMPLETE (preserved) |
| **M2.04** | Behavioral Intelligence | `BehavioralEvidence` (`domain/behavioral_evidence.py`), `BehavioralEvidenceReader` (`infrastructure/db/behavioral_evidence.py`), `build_feedback_context` (`analysis_rules.py:1335-1438`) | **COMPLETED (added DEC-061-bounded `wear_observations` projection)** |
| **M2.05** | Situational Intelligence | `RequestContext` + `RequestContext.from_k13_projection(...)` (IMP-01), `OwnerContext` | COMPLETE (preserved; M4 consumption deferred to IMP-05) |
| **M2.06** | Readiness Evaluation | `FieldResolutionTrace.is_unknown` / `is_explicitly_cleared` / `freshness_known`, K13 clarification questions | COMPLETE (preserved) |
| **M2.07** | Information Reliability | `FieldResolutionTrace` (`is_stale`, `freshness_known`, `has_conflict`), `_apply_weather_freshness`, `LearningControls` (`allows_undated`, `allows`), `PrivacyControls` | COMPLETE (preserved) |
| **M2.08** | Conflict Resolution | FC-02 hard-before-soft precedence, `merge_preferences` conflict checks, `current_outcome_signals` supersession | COMPLETE (preserved) |
| **M2.09** | Context Assembly | `ContextBuilder.build` called by `decision_composition.py:405`, `wardrobe_composition.py:80`, and `outfits.py:1327` | COMPLETE (preserved; no competing customer model created) |
| **M2.10** | Customer Learning | FC-02 reviewed favorite-suggestion loop (`preference_suggestions.py`), `current_outcome_signals` (`outcome_learning.py`), `LearningService` (`learning.py`, read-only summary math), `BehavioralEvidenceReader.wear_observations` | **PARTIAL — authorized observation infrastructure completed; passive promotion of wear into explicit preferences remains blocked by DEC-061** |

## 2. Exact Gap Found & Implemented (M2.04 / M2.10)

- **Gap:** `WardrobeWearGroups` (with optional `saved_look_id` attribution from migration `0049`) had no read-only, consent- and cutoff-gated projection in `BehavioralEvidence` / `BehavioralEvidenceReader`. Meanwhile, `LearningService` (`learning.py`) is strictly read-only summary math (`base 60 + wardrobe_points + saved_points`, DEC-019 §B), and `build_feedback_context` (`analysis_rules.py:1419-1432`) already reads `wardrobe_wear_events` into `worn_combinations`.
- **Authorized implementation completed (zero schema changes, zero passive promotion, DEC-061 compliant):**
  1. `backend/app/domain/behavioral_evidence.py`:
     - Widened `BehavioralEvidence.source` literal to `Literal["discovery", "feedback", "saved_look", "wear"]`.
     - Added optional `saved_look_id: UUID | None = None` and `item_ids: tuple[str, ...] = ()` (backwards-compatible defaults).
  2. `backend/app/infrastructure/db/behavioral_evidence.py`:
     - Added `BehavioralEvidenceReader.wear_observations(*, owner_id, controls, since=None, limit=100) -> list[BehavioralEvidence]`.
     - Validates `owner_id` (UUID) and `limit` (`int` in `1..100`).
     - Short-circuits to `[]` without querying DB when `controls.enabled` is `False`.
     - Scopes SQL strictly to `WardrobeWearGroups.user_id == owner_id` (and optional `worn_at >= since`).
     - Filters every row through `controls.allows(worn_at, created_at)` so cutoffs/resets/withdrawals suppress pre-cutoff history.
     - Always classifies wear as `meaning="observation"` (`event_type="outfit_worn"` when `saved_look_id` is set, else `"items_worn"`) — never `explicit_feedback`, never `rating`, and never equates wearing an outfit with liking every garment.
  3. `backend/tests/test_wear_observations_evidence.py` (new): 3 focused unit tests covering disabled learning short-circuit, owner/limit validation, cutoff filtering, `outfit_worn` vs `items_worn` classification, and `meaning == "observation"`.

## 3. Verification Executed

| Suite / Command | Result |
|---|---|
| 10-suite M2 baseline (`test_context_builder`, `test_decision_context`, `test_personalization_evaluation`, `test_preference_suggestions`, `test_user_model_integration`, `test_learning_controls`, `test_outcome_learning`, `test_behavioral_evidence`, `test_e5b_preference_consumers`, `test_e6c_shared_context`) | **95 passed, 0 failed in 4.41s** |
| 10-suite post-change regression (`test_wear_observations_evidence`, `test_behavioral_evidence`, `test_learning_controls`, `test_outcome_learning`, `test_preference_suggestions`, `test_context_builder`, `test_decision_context`, `test_user_model_integration`, `test_k13_request_context_contract`, `test_m10b_learning_summary`) | **81 passed, 23 skipped (DB-gated), 0 failed in 2.83s** |
| `backend/.venv/bin/python -m compileall -q` on modified files | **PASS (exit 0)** |

## 4. Remaining Dependencies & Required Founder Decisions

1. **DEC-061 — Wear-to-preference promotion:** Decide whether/when saved-look wear observations (`outfit_worn` / `items_worn`) may generate customer-reviewed preference suggestions (analogous to FC-02's 3-distinct-product-saves rule). Until approved, wear remains `meaning="observation"` only and never mutates `explicit_style_preferences`.
2. **Downstream M4 decision consumption:** Deferred to **IMP-05**.
3. **Carry-forward verification:** 23 DB-gated tests in `test_m10b_learning_summary.py`, founder B11/DEC-054 re-freeze approval, and physical device/provider checks.

## 5. Final Completion Verdict

- **M2.01–M2.09:** **COMPLETE (preserved & verified; no competing customer model created)**
- **M2.10:** **PARTIAL (FC-02 reviewed loop + `current_outcome_signals` + new DEC-061-bounded `wear_observations` projection verified; passive/suggestion promotion of wear awaits founder DEC-061 policy decision)**
- **Combined M2 (IMP-03):** **COMPLETE FOR AUTHORIZED SCOPE — ready to proceed to IMP-04.**
