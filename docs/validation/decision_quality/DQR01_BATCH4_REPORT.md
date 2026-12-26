# DQR-01 Batch 4 — Customer Preference Memory, Hard Exclusions & Request-Scoped Overrides Report

**Date:** 2026-12-26  
**Repository:** `/home/tony/projects/fansivibe_v1_backup`  
**Baseline HEAD:** `main @ 0b617fc3caf1098c144a09a9482cc2cd6c4826f4` (synced with `origin/main`; clean working tree before Batch 4 edits)  
**Overall Verdict:** **`DQR-01 Batch 4: PARTIAL`** (source-level contract, enforcement, API surface, and unit/benchmark suites pass; live PostgreSQL persistence verification is **BLOCKED** in this sandbox because no isolated PostgreSQL environment is provisioned or running)

> **Baseline note:** The prompt referenced uncommitted Batches 1–3 on `0b66b35dcb8365e23e96a3a5bc0436af1537c51d`. In the actual workspace, Batches 1–3 were already committed in `3324569f`, `11fd21ed`, and `0b617fc3` on top of `0b66b35d`. All Batch 1–3 work was preserved intact.

---

## 1. Per-Area Status

| Area | Status | Summary |
|---|---|---|
| Permanent aesthetic exclusions (`neverRecommendAesthetics` / `never_recommend_aesthetics`) | **PASS** | Distinct field added to `ExplicitStylePreferences`, `StylePreferencePatch`, `PersonalizationPreferences`, `PersonalizeForYou`, and `assemble_look_combinations`. Enforced strictly before scoring/ranking/assembly. |
| Temporary overrides (`override_disliked_aesthetics`) | **PASS** | Request-scoped only. Suspends matching ordinary `-10.0` dislike penalties for the current request, never mutates saved preferences, never loaded from storage, never overrides `never_recommend_aesthetics` or `excluded_garment_categories`. |
| Preference persistence (code path) | **PASS (unit)** / **BLOCKED (DB)** | Stored as an additive list key inside existing JSONB `UserState.preferences["explicit_style_preferences"]` — **no Alembic migration required**. Existing profiles without this key retain prior behavior. Live PostgreSQL round-trip test is **BLOCKED** (no isolated DB in sandbox). |
| Discover For You integration | **CONNECTED** | Loads saved `neverRecommendAesthetics`, filters before ranking, accepts optional `override_disliked_aesthetics` query parameter, exposes both in `appliedContext` (empty for guests). |
| Discover Complete Looks integration | **PARTIALLY CONNECTED** | `assemble_look_combinations` and `AssembleCompleteLooks` now enforce `never_recommend_aesthetics` before assembly, fallback, and diversity reranking. `GET /v1/discovery/looks/complete` does not yet inject `user_state_repo` to automatically load the owner's saved preferences. |
| AI Stylist integration | **PARTIALLY CONNECTED** | `home_outfit_guard` (`backend/app/application/assistant.py`) now withholds unverifiable outfits when `never_recommend_aesthetics` is set. `general_outfit` still calls `AssembleCompleteLooks` without passing saved `never_recommend_aesthetics` (exact integration gap noted below). |
| Wardrobe integration | **NOT CONNECTED (read-only gap)** | `wardrobe_composition.py` and `outfits.py` consume `explicit_style_preferences` colors/fits, not `never_recommend_aesthetics`. Left untouched to avoid unrelated refactoring. |
| Database verification | **BLOCKED** | No `DATABASE_URL`, `psql`, or `pg_isready` present in sandbox; no Docker containers started without authorization. |
| Regression tests | **PASS (non-DB)** | All unit, API, and benchmark suites pass; DB-backed tests skipped (`20` in core suite, `17` in style/discovery suite). |

---

## 2. Existing Preference Architecture & Dependency Map

1. **Persistence model:** `UserState.preferences` (JSONB on `user_state` table, `backend/app/infrastructure/db/models.py:136`). Sub-key: `explicit_style_preferences` (`STORAGE_KEY`).
   - Latest migration in repo: `0050_canonical_brown_color.py`.
   - **Migration plan:** **None required** — `neverRecommendAesthetics` is an additive key inside the existing JSONB object. Existing accounts without the key deserialize to `None` (no exclusions). Rollback requires no DDL.
2. **Domain model:** `backend/app/domain/style_preferences.py` (`ExplicitStylePreferences`, `catalog()`, `merge_preferences()`).
   - Validated against existing aesthetic catalog + `vibe_labels()`.
   - Kept out of `PAIRS` so the learning pilot cannot auto-suggest permanent exclusions.
3. **Profile API:** `backend/app/api/schemas/users.py` (`StylePreferencePatch`) → `backend/app/api/routers/users.py` (`PATCH /v1/users/me`) → `backend/app/application/users.py` (`UpdatePreferences`).
   - Supports add, update, and explicit clear (`[]` / `None`) with optimistic concurrency (`expectedVersion`).
4. **Scoring & ranking:** `backend/app/domain/services/personalization.py` (`PersonalizationPreferences`, `normalize_preferences`, `filter_excluded_candidates`, `score_product_candidate`, `rank_personalized_candidates`).
5. **For You use case & API:** `backend/app/application/for_you.py` (`PersonalizeForYou`) ← `backend/app/api/routers/discovery.py` (`GET /v1/discovery/for-you`) + `backend/app/api/schemas/discovery.py`.
6. **Complete Looks:** `backend/app/domain/services/outfit_compatibility.py` (`assemble_look_combinations`) ← `backend/app/application/complete_looks.py` (`AssembleCompleteLooks`).
7. **AI Stylist:** `backend/app/application/assistant.py` (`home_outfit_guard`, `general_outfit`).

---

## 3. Files Modified

- `backend/app/domain/style_preferences.py` — Added `NEVER_RECOMMEND_AESTHETICS_FIELD = "neverRecommendAesthetics"`, `EXTRA_FIELDS`, `never_recommend_aesthetics` field on `ExplicitStylePreferences`, `_normalize_catalog_token` separator/case normalization, catalog entry, and `preferredAesthetics` contradiction check in `merge_preferences`.
- `backend/app/api/schemas/users.py` — Added `neverRecommendAesthetics: list[str] | None = Field(default=None, max_length=64)` to `StylePreferencePatch`.
- `backend/app/domain/services/personalization.py` — Added `never_recommend_aesthetics` and `override_disliked_aesthetics` to `PersonalizationPreferences` (never loads overrides from storage), added `_candidate_aesthetic_tokens` and `filter_excluded_candidates`, enforced hard exclusion gate inside `rank_personalized_candidates`, and updated `score_product_candidate` to suspend matching ordinary-dislike penalties when overridden (with explicit explanation text) while never overriding `never_recommend_aesthetics`.
- `backend/app/application/for_you.py` — Merged `never_recommend_aesthetics`, accepted request-scoped `override_disliked_aesthetics` without mutating profile storage, updated `has_saved_constraints`, and filtered excluded candidates before ranking.
- `backend/app/api/schemas/discovery.py` — Added `neverRecommendAesthetics` and `overrideDislikedAesthetics` to `UserPersonalizationContextSummarySchema`.
- `backend/app/api/routers/discovery.py` — Added optional `override_disliked_aesthetics` query parameter to `GET /v1/discovery/for-you` and wired summary fields (empty for guests).
- `backend/app/domain/services/outfit_compatibility.py` — Added optional `never_recommend_aesthetics` parameter to `assemble_look_combinations` and filtered excluded items before assembly, fallback cardinality reduction, and diversity reranking.
- `backend/app/application/complete_looks.py` — Threaded optional `never_recommend_aesthetics` into `assemble_look_combinations`.
- `backend/app/application/assistant.py` — Included `explicit.never_recommend_aesthetics` in `home_outfit_guard`.
- `backend/tests/test_dqr01_benchmark.py` — Extended benchmark from 66 → **86 engineer-proposed scenarios** (`DQR-67`..`DQR-86`).
- `docs/validation/decision_quality/DQR01_BATCH4_REPORT.md` — This report.

---

## 4. Benchmark Additions (`DQR-67`..`DQR-86`, all `engineer-proposed`)

- **Permanent exclusions:** `DQR-67` (add & dedup), `DQR-68` (alias separator normalization), `DQR-69` (invalid aesthetic rejected), `DQR-70` (conflict with `preferredAesthetics` rejected), `DQR-71` (removal restores eligibility), `DQR-72` (matching excluded / unrelated kept), `DQR-73` (missing candidate aesthetic handled conservatively), `DQR-74` (legacy account without field unchanged), `DQR-75` (Complete Looks fallback/reranking never reintroduces excluded item), `DQR-83` (`home_outfit_guard` blocks), `DQR-84` (keeps `dislikedAesthetics` distinct).
- **Temporary overrides:** `DQR-76` (suspends matching ordinary `-10.0` dislike), `DQR-77` (unrelated dislike keeps `-10.0`), `DQR-78` (cannot bypass `never_recommend_aesthetics`), `DQR-79` (request-scoped, never mutates profile, next call restores `-10.0`), `DQR-80` (cannot bypass `excluded_garment_categories`), `DQR-81` (`normalize_preferences` never loads persisted overrides).
- **Compatibility:** `DQR-82` (guest isolation), `DQR-85` (empty preferences backward compatible), `DQR-86` (deterministic ranking stability with exclusion + override).

---

## 5. Verification Executed

| Command | Exit | Result |
|---|---|---|
| `backend/.venv/bin/pytest -q backend/tests/test_dqr01_benchmark.py backend/tests/test_e5b_preference_consumers.py backend/tests/test_for_you_personalization.py backend/tests/test_analysis_rules.py backend/tests/test_c02_palette.py backend/tests/test_ffo_compatibility.py --tb=short` | `0` | **`189 passed, 20 skipped, 0 failed in 2.15s`** |
| `backend/.venv/bin/pytest -q backend/tests/test_style_preferences.py backend/tests/test_complete_looks.py backend/tests/test_discovery_api.py --tb=short` | `0` | **`42 passed, 17 skipped, 0 failed in 2.17s`** |
| `backend/.venv/bin/pytest -q backend/tests/test_recommendation_intelligence.py backend/tests/test_explanation_intelligence.py backend/tests/test_shared_decision_quality.py --tb=short` | `0` | **`21 passed, 0 failed in 75.67s`** |

**Combined verified DQR-01 Batch 4 total:** **`252 passed, 37 skipped, 0 failed`**.

---

## 6. Unverified Behavior & Remaining Risks

- **Live PostgreSQL persistence (`BLOCKED`):** Save/reload/remove persistence tests against a real disposable PostgreSQL instance could not run in this sandbox (`37` DB-backed tests skipped across the suites above).
- **Integration gaps to close in a follow-up:**
  - `GET /v1/discovery/looks/complete` and `assistant.general_outfit` should load the authenticated user's `neverRecommendAesthetics` via `user_state_repo` and pass it to `AssembleCompleteLooks`.
  - `wardrobe_composition.py` and `outfits.py` do not yet surface or enforce `never_recommend_aesthetics`.
- **Unverified environments:** Flutter UI, live PostgreSQL, and Ollama GPU were not tested.
- **No unauthorized actions:** No commit, push, merge, deploy, migration execution, or container startup performed.
