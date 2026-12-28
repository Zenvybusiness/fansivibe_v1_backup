# IMP-05 — Shared Decision Engine Completion (M4)

Date: 2026-12-28  
Repository HEAD: `ae20b747` (all IMP-01–IMP-04 changes preserved; no commit, push, or deployment)  
Scope: M4.01–M4.12 (`D03 S11`, `D04 M4`) + mandatory carried-forward profile-retrieval-outage defect.  
Raw evidence: `/home/tony/.gemini/antigravity-cli/brain/3f346b54-2da3-4443-9c0c-290a401003d1/scratch/logs/imp05_m4_suite.log`, `imp05_m4_junit.xml`.

## 1. Mandatory Carried-Forward Defect Resolved (`backend/app/application/outfits.py`)

- **Defect:** `_derive_outfit` previously swallowed `user_state.get_profile()` exceptions and returned `(None, None)` / `{}`, continuing recommendation generation even when persisted mandatory customer exclusions could not be retrieved.
- **Fix (fail-closed, zero bypass):**
  - Added typed empty reason `PROFILE_CONTEXT_UNAVAILABLE = "profile_context_unavailable"`.
  - Added `_load_owner_mandatory_constraints(*, user_state, user_id)` returning `(ok, explicit_prefs, persisted_item_ids)`:
    - If `get_profile()` raises or returns non-dict/non-None `preferences` → `(False, None, ())` → `_derive_outfit` returns `(None, PROFILE_CONTEXT_UNAVAILABLE)`.
    - If `profile` is `None` or `preferences` is `None` (new user with no row yet) → `(True, None, ())`.
    - If `allow_shared_context` is `False` → `(True, None, item_ids)` (shared prefs disabled, persisted `recommendation_exclusions` still enforced).
  - Added optional `excluded_item_ids: object = None` to `GenerateOutfit.derive_with_reason()` and `_derive_outfit()` to enforce request-scoped exclusions without mutating persistent customer preferences.
  - Optional context (`feedback`, `preferred_occasions`, `learning`) continues to degrade safely when mandatory constraints are validly loaded.
- **Regression tests (`backend/tests/test_ct06_personalization.py`):** Reconciled `test_ct06_missing_context_falls_back_deterministically` (now verifies fail-closed `PROFILE_CONTEXT_UNAVAILABLE` + recovery when retrieval succeeds) and added `test_ct06_malformed_preferences_fail_closed`, `test_ct06_request_scoped_exclusions_do_not_mutate_profile`, and `test_ct06_optional_feedback_error_still_derives_when_profile_valid` → **8/8 passed**.

## 2. M4.01–M4.12 Completion Table

| ID | Responsibility | Authoritative Existing Implementation | Gaps / Changes | Consumers | Evidence | Limitations | Verdict |
|---|---|---|---|---|---|---|---|
| **M4.01** | Problem Formulation | `RequestContext.from_k13_projection(...)`, `ContextBuilder.build`, `GenerateOutfit.derive_with_reason` | Added optional request-scoped `excluded_item_ids` param on `derive_with_reason` | `routers/outfits.py`, `ai/tools.py`, `decision_composition.py` | `test_k13_request_context_contract.py`, `test_ct06_personalization.py` | Request answers stay ephemeral | **COMPLETE** |
| **M4.02** | Candidate Retrieval | `candidate_retrieval.py`, `wardrobe_composition.py`, `outfits.py` | None confirmed | Home, Discover, Build Outfit, AI Stylist | `test_product_consumer.py`, `test_outfit_consumer.py`, `test_outfit_generation_e2e.py` | No fabricated prices/inventory | **COMPLETE** |
| **M4.03** | Candidate Generation | `generate_outfit_candidates` (`analysis_rules.py`), `outfit_consumer.py`, `hairstyle_consumer.py`, `grooming_consumer.py` | None confirmed | Outfits, Hairstyle, Grooming, Complete Looks | `test_outfit_consumer.py`, `test_hairstyle_consumer.py`, `test_grooming_consumer.py` | K11 substitutions review-gated | **COMPLETE** |
| **M4.04** | Constraint Evaluation | `_load_owner_mandatory_constraints`, `_filter_by_explicit_exclusions`, `filter_candidates_by_mandatory_occasion`, `candidate_filters.py` | **FIXED profile-outage fail-closed defect** (`PROFILE_CONTEXT_UNAVAILABLE`) + request-scoped exclusions | `routers/outfits.py`, `ai/tools.py`, `outfits.py` | `test_ct06_personalization.py` (8/8), `test_ct03_outfit_constraints.py` | None in executable scope | **COMPLETE** |
| **M4.05** | Compatibility Evaluation | `ffo_compatibility.py`, `outfit_compatibility.py`, `fashion_evaluation.py` | None confirmed | Outfits, Complete Looks, Decision Composition | `test_shared_decision_quality.py`, `test_imp04_fashion_comparison.py` | Draft rules stay non-ranking | **COMPLETE** |
| **M4.06** | Personal Suitability | `personalization_evaluation.py`, `combined_appearance_evaluation.py`, `appearance_evaluation.py` | None confirmed | Decision Composition, Discovery, Stylist | `test_decision_engine.py`, `test_e5b_preference_consumers.py` | DEC-054/056/062 fit & face limits intact | **COMPLETE** |
| **M4.07** | Context Suitability | `contextual_evaluation.py`, `RequestContext`, `_apply_weather_freshness` | None confirmed | Home, Discover, AI Stylist, Outfits | `test_contextual_evaluation.py`, `test_outfit_generation_e2e.py` | Live weather/trend providers off | **COMPLETE** |
| **M4.08** | Preference Evaluation | `personalization.py`, `ExplicitStylePreferences`, `build_feedback_context` (`current_outcome_signals` + wear), `wear_observations` | None confirmed | Outfits, For You, AI Stylist | `test_product_consumer.py` (DEC-058), `test_wear_observations_evidence.py` | DEC-061 no passive wear promotion | **COMPLETE** |
| **M4.09** | Ranking and Comparison | `rank_outfit_candidates`, `FashionEvaluationResult.compare` (IMP-04 M3.07), `CandidateComparison` | Consumes M3 non-scored comparison helper | Decision Engine, Explanations | `test_imp04_fashion_comparison.py`, `test_shared_decision_quality.py` | No arbitrary/invented scores | **COMPLETE** |
| **M4.10** | Recommendation Selection | `select_best_outfit_candidate`, `outfits.py`, `assistant_outfit_canonical_delegation` | Fail-closed empty reasons incl. `PROFILE_CONTEXT_UNAVAILABLE` | `routers/outfits.py`, `ai/tools.py`, `wardrobe_composition.py` | `test_c03_preferred_item_ids.py`, `test_assistant_response_harmonization.py` | No silent constraint relaxation | **COMPLETE** |
| **M4.11** | Decision Explanation | `explanation_intelligence.py`, `grounded_explanations.py`, `_occasion_explanation` | None confirmed | AI Stylist, Outfits, Decision Composition | `test_explanation_intelligence.py`, `test_grounded_explanations.py` | No invented citations | **COMPLETE** |
| **M4.12** | Decision Traceability | `DecisionContext` traces, `KnowledgeResolutionTraceEntry`, `FashionEvaluationTrace`, `ExplanationRun` | Preserves provenance & failure reason | M5 quality validation, explanations | `test_decision_engine.py`, `test_d11_knowledge_integration.py` | No PII leakage | **COMPLETE** |

## 3. Verification Results

- **19-suite M4 Decision Engine regression** ([imp05_m4_junit.xml](file:///home/tony/.gemini/antigravity-cli/brain/3f346b54-2da3-4443-9c0c-290a401003d1/scratch/logs/imp05_m4_junit.xml)): **`303 passed, 0 failed, 0 skipped in 136.55s`**.
- **DB-backed PG16 E2E suite** (`test_outfit_generation_e2e.py`, `test_wear_observations_evidence.py`, `test_d11_knowledge_integration.py`, isolated PG16.16, restricted role `fansivibe_test_user`, disposable container removed): **`22 passed, 0 failed, 0 skipped in 31.30s`**.
- **Combined IMP-05 verification:** **`325 / 325 passed, 0 failed, 0 skipped`**.
- **Guidance gates:** **7/7 K8–K14 `active=False reason=dormant_fail_closed`** verified inside `test_imp04_fashion_comparison.py`.

## 4. Governance, Blockers & IMP-06 Readiness

- **Preserved policies:** DEC-054, DEC-056/062, DEC-057/063, DEC-060, DEC-061, DEC-065, DEC-066–068, FD-DB02 (`0046` downgrade).
- **External blockers unchanged:** Live Ollama, R2, VTON, external IdP, physical iOS/Android devices.
- **Combined M4 (IMP-05) Verdict:** **COMPLETE** (including resolution of the carried-forward profile-retrieval-outage mandatory exclusion defect).
- **IMP-06 Readiness:** **READY** (not started; awaiting review). No commit, push, or deployment performed.
