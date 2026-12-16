# D1.4A — Existing Hairstyle Decision Trace

## 1. Customer Recommendation Path (Production)

- **API Entry Points (`backend/app/api/routers/analysis.py`):**
  - `POST /v1/analysis/hairstyle` (`create_hairstyle_run`): dispatches to `CreateHairstyleImageRun` (image upload via `OllamaVisionAppearanceAdapter`) or `CreateHairstyleRun` (profile-only pass using stored `style_profile` + `FacialProfileService`).
  - `POST /v1/analysis/hairstyle/ephemeral` (`create_hairstyle_ephemeral`): unauthenticated guest image pass via `EphemeralHairstyleAnalysis` (zero DB writes, empty preferences).
- **Application Use Cases (`backend/app/application/analysis.py`):**
  - `CreateHairstyleRun.__call__`: resolves `face_shape` from `user_state.get_style_profile` / `FacialProfileService`, builds `AppearanceProfile`, calls `_saved_hairstyle_preferences(user_id=user_id)` (checks `owner_learning_controls`, `SavedLookRepository.list_for_user`, `learning.allows(row.created_at)`, `CatalogKnowledgeSource.lookup_hairstyle_look`), invokes `analysis_rules.recommend_hairstyle(self._knowledge, appearance, preferences)`, then `enrich_hairstyle_result`.
  - `CreateHairstyleImageRun.__call__` & `EphemeralHairstyleAnalysis.__call__`: analyze image via `AppearanceAnalysisPort`, require non-empty `faceShape`, invoke `analysis_rules.recommend_hairstyle(self._knowledge, appearance_profile)`.
- **Domain Evaluator (`backend/app/domain/services/analysis_rules.py`):**
  1. `build_context(appearance, preferences, knowledge_version)` → `analysis_rules.DecisionContext`
  2. `generate_candidates(knowledge, context)` → `knowledge.retrieve_hairstyle_looks()` (`HAIRSTYLE_LOOKS` in `backend/app/data/catalog.py`: `textured_quiff`, `classic_pompadour`, `side_part`, `brushed_up_undercut`)
  3. `filter_candidates(candidates, context)` → drops `context.preferences.excludedLookIds`
  4. `score_candidates(filtered, context, saved_look_ids=...)` → `min(1.0, seed + face_shape_boost + preference_boost + saved_look_boost)` where `_BOOSTS` uses `_face_shape(context.appearance)` (`rectangle` aliased to `rectangular`), `_PREFERENCE_BOOST = 0.03`, `saved_look_boost = 0.03`
  5. `rank_candidates(scored)` → descending by `score`, stable sort preserving catalog order on ties
  6. `build_explanations(ranked, context)` → prepends `_face_match_reason` when `face_shape` boost > 0, plus catalog `reasons`
  7. `derive_confidence(context, ranked)` → `round(0.5 * completeness + 0.5 * decisiveness, 2)`, `needs_more_data = context.completeness < 1.0`
  8. Returns `HairstyleResult`.

## 2. Internal K7 Evaluator (Separate, Dormant)

- `backend/app/application/hairstyle_pilot.py` (`evaluate_hairstyles`) and `hairstyle_pilot_inspect.py` evaluate FFO `hair-*` profiles (`CatalogKnowledgeSource.retrieve_internal_hairstyle_profiles()`) without ranking, remain strictly internal-only, and are not invoked by any customer endpoint or by `D1.4A`.
