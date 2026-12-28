# IMP-01 — Complete Fansivibe Customer Foundation

Date: 2026-12-28  
Repository HEAD: `ad1fc8ae` (pre-existing uncommitted visual catalogue/staging edits preserved untouched)  
Scope: S01 Identity & Account, S02 Customer Profile, S03 Appearance, S04 Intention & Context  
References: D01–D08 architecture, D03-R1.1 (`docs/expected_product/systems/01_CUSTOMER_FOUNDATION.md`), D06-R1.2 (`docs/expected_product/D06 DATA/02_CUSTOMER_FOUNDATION_DATA.md`), `EXPECTED_VS_ACTUAL_PRODUCT.md`, `FINAL_APPLICATION_IMPLEMENTATION_PLAN.md`, `FC_02_CUSTOMER_INTELLIGENCE_CLOSURE.md`, `DECISIONS.md` (DEC-054..DEC-065).

## 1. Implementation Readiness & Environment

- **Repository state:** `HEAD` at `ad1fc8ae`. Pre-existing uncommitted working-tree changes in `backend/.gitignore`, `backend/docker-compose.staging.yml`, Discover visual catalogue Flutter/test files, and `backend/tests/test_visual_catalogue_saves.py` were preserved untouched.
- **Backend environment:** `backend/.venv/bin/python` (`Python 3.12.3`, `pytest 9.1.1`) operational.
- **Database / Flutter environment:** PostgreSQL service / Docker daemon not running inside this sandbox; Flutter/Dart SDK not installed in this environment. DB-gated tests skipped honestly; no production DB accessed.
- **Baseline test run (25 focused S01–S04 and K13 suites):**
  - **306 passed, 47 skipped (DB-gated), 2 failed** (12.48s).
  - The 2 failures are the exact pre-existing stale published corpus digest assertion (`ebc7d76e...` vs `5cf27f67...`) already documented in `FC_02_CUSTOMER_INTELLIGENCE_CLOSURE.md` (assigned to B11, outside IMP-01 scope):
    - `backend/tests/test_k13_occasion_practical_access.py::test_corpus_integrity_and_published_digest_preserved`
    - `backend/tests/test_k13_occasion_practical_intelligence.py::test_eligibility_fail_closed_and_published_digest_preserved`

## 2. Expected vs Actual Responsibilities & Gaps

### S01 — Identity & Account

- **Expected:** Stable identity, auth/session lifecycle, idempotent registration, logout revocation, guest/authenticated boundary (fail closed on malformed/expired tokens), account isolation, safe account erasure without orphan storage/external references.
- **Existing implementation preserved:**
  - `backend/app/api/routers/auth.py` — `POST /v1/auth/register` (with `Idempotency-Key` replay & 409 conflict), `POST /v1/auth/login` (uniform 401 enumeration control), `POST /v1/auth/logout` (204 revoke), `POST /v1/auth/social` (honest 502 while external IdP unconfigured).
  - `backend/app/application/auth.py` — `RegisterAccount`, `SignIn`, `SignOut`, `DeleteAccount`, `EraseAccount` (deletes R2 objects & Genlook references before PostgreSQL row; rolls back cleanly on transient failure for safe idempotent retry), `issue_session`, `resolve_session`.
  - `backend/app/api/deps.py` — `get_current_user_id` and `get_optional_user_id` (fails closed with 401 on malformed/expired `Authorization` header instead of downgrading to guest).
- **Gaps identified:** No code defect found in inspected S01 backend auth/session/erasure paths. Remaining gap is live DB/Flutter runtime verification against isolated PostgreSQL and client apps (blocked by sandbox environment).

### S02 — Customer Profile

- **Expected:** Authoritative customer profile (`UserState`), confirmed vs inferred separation, FC-02 ordinary dislikes vs hard exclusions, versioned writes (`expectedVersion`), persistent practical constraints/lifestyle/goals, privacy/learning controls, accurate export scope disclosure.
- **Existing implementation preserved:**
  - `backend/app/domain/style_preferences.py` — canonical FFO/wardrobe vocabularies, distinct `dislikedColors`/`dislikedPatterns`/`dislikedAesthetics` vs `excludedColors`/`excludedMaterials`/`excludedGarmentCategories`/`neverRecommendAesthetics`, conflict checks across merged results.
  - `backend/app/application/users.py` — `UpdatePreferences` requires `expectedVersion`, raises `conflict("stale_profile")` on version mismatch, owner-validates `recommendationExclusions.wardrobeItemIds` and checks `catalogItemIds`, merges `lifestyle` and reconciles manual preference provenance.
  - `backend/app/infrastructure/db/personal_data_export.py` — owner-only single-statement export with redaction of credentials and temporary media URLs.
- **Exact gap identified:** `personal_data_export.py` already exported `user_state.preferences` as a JSONB blob, but `scope.embeddedFamilies["user_state.preferences"]` omitted `"recommendation_exclusions"` and `"privacy_controls"` from the disclosed scope list.

### S03 — Appearance

- **Expected:** Manual hair/beard/skin/body attributes with provenance/uncertainty/freshness, explicit correction semantics, safe media restrictions (DEC-054), no unauthorized face assessment or measurement inference.
- **Existing implementation preserved:**
  - `backend/app/domain/appearance_collection.py` — persistent appearance photo uploads fail closed with `503 APPEARANCE_PHOTO_UNAVAILABLE` until deletion is supported.
  - `backend/app/domain/current_hair_beard.py` — `prepare_manual_patch` reconciles against locked owner state, rejects beard details when `beard_present` is `False`, enforces `confirmBeardClear` before clearing existing beard details, and stamps `measurement_method: "self_reported_cm"` provenance for lengths/measurements.
  - `backend/app/domain/skin_body_profile.py` — positive finite cm validation, ratio derivations tagged `manual_cm_ratio_v1`, normalized size records.
- **Gaps identified:** No unauthorized inference or code defect found in inspected S03 foundation modules. Physical camera, approved photo acquisition, and live fit activation remain gated on DEC-054/DEC-056/DEC-062 and device testing.

### S04 — Intention & Context (including K13 Context Projection)

- **Expected:** Active task/occasion/budget/styling-minute context separate from persistent profile, signed continuation replay, temporary clarifications projected into request-scoped decision context with provenance, no silent write into persistent preferences.
- **Existing implementation preserved:**
  - `backend/app/domain/owner_context.py` — read-only `OwnerContext` view of lifestyle and practical constraints.
  - `backend/app/api/routers/occasion_guidance.py` — HS256-signed `_ContinuationState` replay, guards authoritative wardrobe/catalog/saved_look items against temporary field overwrites (allowing only `availability_state`), emits `decision_request_context`.
  - `backend/app/application/occasion_practical_intelligence.py` — `decision_request_context(request)` projects `occasion`, `activity`, `request_budget_cap`, `request_budget_currency`, `request_styling_minutes`, and `answer_provenance`.
- **Exact gap identified:** `RequestContext` (`backend/app/domain/services/decision_context.py`) lacked `answer_provenance` and a canonical consumer constructor to ingest `k13.decision_request_context(...)` into `ContextBuilder`, leaving the K13 producer-consumer contract disconnected from `DecisionContext` and its resolution trace.

## 3. Actual Implementation Completed

1. **S04 — K13 ↔ `RequestContext` Producer-Consumer Contract** (`backend/app/domain/services/decision_context.py`):
   - Added `answer_provenance: tuple[Mapping[str, Any], ...] = ()` to `RequestContext` with strict fail-closed validation in `__post_init__` (rejects non-sequence/non-mapping entries and empty `question_id`/`source`; stores immutable `MappingProxyType` entries).
   - Added `RequestContext.from_k13_projection(projection, ...)` classmethod to project K13 `decision_request_context` payloads into validated, request-scoped `RequestContext` instances without touching persistent profile state.
2. **S04 — Provenance Trace Integration** (`backend/app/domain/services/context_builder.py`):
   - Updated `_resolve_request_context` to emit `request.answer_provenance` in `trace_fields` (with `selected_source="request_context"` and `precedence_rule="temporary_clarification_provenance"`) only when non-empty.
3. **S02 / S23 — Export Scope Disclosure** (`backend/app/infrastructure/db/personal_data_export.py`):
   - Added `"recommendation_exclusions"` and `"privacy_controls"` to `scope.embeddedFamilies["user_state.preferences"]` so export metadata accurately reflects all embedded S02/S23 families.
4. **Contract Tests** (`backend/tests/test_k13_request_context_contract.py`):
   - Added 3 focused tests covering end-to-end K13 clarification → `decision_request_context` → `RequestContext.from_k13_projection` → `ContextBuilder.build`, empty provenance omission, permanent exclusion preservation with no profile mutation, and fail-closed validation of malformed projections/provenance.

## 4. Files Changed

- `backend/app/domain/services/decision_context.py`
- `backend/app/domain/services/context_builder.py`
- `backend/app/infrastructure/db/personal_data_export.py`
- `backend/tests/test_k13_request_context_contract.py` (new)
- `IMP_01_CUSTOMER_FOUNDATION_COMPLETION.md` (new)
- `CURRENT_STATE.md` (updated)

## 5. Verification Executed

| Command / Suite | Result |
|---|---|
| 25-suite S01–S04 & K13 baseline (`test_auth_*`, `test_delete_account_unit`, `test_privacy_controls`, `test_personal_data_export`, `test_style_preferences`, `test_profile_write_concurrency`, `test_wp_u2..u6`, `test_appearance_collection_gate`, `test_current_hair_beard`, `test_lifestyle`, `test_structured_goals`, `test_context_builder`, `test_decision_context`, `test_e5b_*`, `test_e6c_*`, `test_k13_*`) | **306 passed, 47 skipped, 2 failed** (both pre-existing B11 stale corpus digest `ebc7d76e...` vs `5cf27f67...`) |
| 6-suite post-change regression (`test_k13_request_context_contract`, `test_decision_context`, `test_context_builder`, `test_personal_data_export`, `test_k13_occasion_guidance_api`, `test_k13_occasion_practical_intelligence`) | **87 passed, 1 failed** (same pre-existing B11 stale corpus digest; initial draft of new test fixed for real API names) |
| Final `backend/tests/test_k13_request_context_contract.py -v` | **3 passed in 1.98s** |
| `backend/.venv/bin/python -m compileall -q` on modified backend modules | **Passed (exit 0)** |

## 6. Remaining Partial, Blocked, or Unverified Responsibilities & Later Dependencies

- **Blocked by sandbox environment (runtime/DB/client):**
  - 47 DB-gated pytest cases (isolated PostgreSQL 16/18 not running here).
  - Flutter/Dart client checks, account-switch UI isolation, and physical camera flows (Flutter SDK absent in sandbox).
- **Pre-existing failure outside IMP-01 scope:**
  - Stale published corpus digest assertion (`ebc7d76e...` vs `5cf27f67...`) in `test_k13_occasion_practical_access.py` and `test_k13_occasion_practical_intelligence.py` (tracked for B11 / knowledge closure).
- **Deferred to later stages:**
  - Decision-engine consumption of `RequestContext.answer_provenance` / expanded intelligence scoring and ranking rules → **IMP-05 / B6**.
  - Saved-look outfit wear consumer into `LearningService`/`UserModel` → **B5** (governed by DEC-061).
  - Live fit comparison / measurement activation → **DEC-056 / DEC-062**.
  - Persistent appearance photo acquisition/deletion → **DEC-054**.
  - External social IdP activation (`POST /v1/auth/social`) → founder provider approval.

## 7. Exact Founder Decisions Required

1. Approve/update the published corpus digest baseline or keep B11 tracking `5cf27f67...` vs `ebc7d76e...`.
2. Approve PostgreSQL/Flutter CI runner execution for DB-gated auth/isolation/erasure/export and client-side tests.
3. Keep DEC-054, DEC-056/062, and DEC-061 restrictions in force until their respective authorized stages.

## 8. Final Completion Verdict

- **S01 — Identity & Account:** **PARTIAL (backend unit/API preserved & passing; DB/Flutter live runtime verification pending)**
- **S02 — Customer Profile:** **PARTIAL (FC-02/versioning/owner-validation preserved, export scope disclosure completed; DB/Flutter live verification pending)**
- **S03 — Appearance:** **PARTIAL (DEC-054 upload gate and manual provenance preserved; device/camera & DEC-056/062 fit activation pending)**
- **S04 — Intention & Context:** **PARTIAL — K13 → `RequestContext` → `ContextBuilder` contract completed & tested (downstream decision-engine consumption deferred to IMP-05; DB/Flutter live verification pending)**
- **Combined Customer Foundation (IMP-01):** **COMPLETE FOR SANDBOX-AUTHORIZED BACKEND FOUNDATION SCOPE; live PostgreSQL/Flutter acceptance and later intelligence stages remain open.**
