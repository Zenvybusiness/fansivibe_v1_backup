# D1.4B — Existing Beard & Grooming Decision Trace

## 1. Operational Customer Paths (Live)

1. **Authenticated Grooming Run (`POST /v1/analysis/grooming` → `CreateGroomingRun`):**
   - **Router:** `backend/app/api/routers/analysis.py::create_grooming_run` (`CreateGroomingRunRequest`, `user_id = Depends(get_current_user_id)`).
   - **Application:** `backend/app/application/analysis.py::CreateGroomingRun.__call__`:
     - Reads `style_profile` from `UserStateRepository.get_style_profile(user_id=user_id)` and builds `SharedFacialProfile`.
     - Resolves `requested_journey`: explicit `inputs["journey"]` if in `{"beard", "grooming"}`, else `"beard"` if any of `manual_beard`, `manual_density`, `manual_color` is non-empty, else `"grooming"`.
     - Grounding gate: requires `has_server_face` or `has_manual_face` or (`requested_journey == "beard"` and `has_manual_grooming`); otherwise raises `insufficient_user_data("face")`.
     - Precedence: confirmed server attributes (`face_shape`, `skin_tone`, `body_type`, `style_type`) take priority over manual inputs.
     - Saved looks: `_saved_grooming_preferences(user_id)` checks `owner_learning_controls(self._user_state, user_id)`, filters `SavedLookRepository.list_for_user` via `learning.allows(row.created_at)` and `knowledge.lookup_grooming_look(look_id) is not None`, and populates `HairstylePreferences.preferredLookIds`.
     - Beard journey preference: if `requested_journey == "beard"`, `_with_beard_style(self._knowledge, preferences, manual_beard)` maps `manual_beard` via `_BEARD_STYLE_LOOK_MAP` and adds it to `preferredLookIds`.
     - Evaluator: calls `grooming_rules.recommend_grooming(self._knowledge, appearance, preferences)`.
2. **Guest Ephemeral Grooming (`POST /v1/analysis/grooming/ephemeral` → `EphemeralGroomingAnalysis`):**
   - **Router:** `backend/app/api/routers/analysis.py::create_grooming_ephemeral` (`EphemeralGroomingProfile`).
   - **Application:** `backend/app/application/analysis.py::EphemeralGroomingAnalysis.__call__`:
     - Stateless, zero DB rows; requires non-empty `face_shape` (422 validation otherwise).
     - Maps `beard_style` via `_with_beard_style(self._knowledge, HairstylePreferences(), beard_style)`.
     - Calls `grooming_rules.recommend_grooming(self._knowledge, appearance, ...)`.
3. **AI Stylist Tool Wrapper (`backend/app/ai/tools.py::recommend_grooming`):**
   - Reads `UserContext.face` and `UserContext.savedLooks` → `grooming_rules.recommend_grooming`.

## 2. Legacy Deterministic Evaluator (`backend/app/domain/services/grooming_rules.py`)

- **`recommend_grooming(knowledge, appearance, preferences=None) -> GroomingResult`:**
  1. `build_grooming_context`: builds `grooming_rules.DecisionContext(appearance, preferences, completeness, knowledge_version)`.
  2. `generate_grooming_candidates`: `knowledge.retrieve_grooming_looks()` → 4 catalog looks (`structured_goatee`, `classic_stubble`, `full_beard`, `goatee_with_mustache`). Raises `KnowledgeError` if empty.
  3. `filter_grooming_candidates`: drops looks whose `id` is in `preferences.excludedLookIds`.
  4. `score_grooming_candidates`: `score = round(min(1.0, look.matchScore + face_boost + preference_boost), 2)` where `face_boost` comes from `_GROOMING_BOOSTS` and `preference_boost` is `+0.03` if `look.id in preferredLookIds`.
  5. `rank_grooming_candidates`: stable descending sort by `score`. Raises `KnowledgeError("no grooming looks after filtering")` if empty.
  6. `build_grooming_explanations`: prepends deterministic face-match reason if `face_boost > 0.0` to catalog `reasons`.
  7. `derive_grooming_confidence`: `round(0.5 * completeness + 0.5 * decisiveness, 2)`, `needs_more_data = completeness < 1.0`.

## 3. Separate / Dormant Paths (Not Conflated)

- **`analysis_rules.recommend_grooming`:** Marked `# ponytail: shadow copy, zero production callers`.
- **Internal K8 Evaluators (`grooming_pilot.py`, `grooming_eligible.py`, `grooming_access.py`):** FFO-backed internal/pilot evaluators; not used by live `recommend_grooming`.
- **Dormant K8 Customer Guidance (`grooming_guidance.py`, `grooming_customer.py`):** `get_grooming_admission()` returns `None` → 503 `knowledge_unavailable`.
