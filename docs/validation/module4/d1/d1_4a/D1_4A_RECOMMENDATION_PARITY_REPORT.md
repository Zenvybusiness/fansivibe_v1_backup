# D1.4A — Recommendation Parity Report

## 1. Parity Verification Summary

Compared `analysis_rules.recommend_hairstyle` (legacy path) against `evaluate_hairstyle_internal` (D1.4A integrated path) across equivalent supported synthetic inputs (`D1_4A_BASELINE_CANDIDATE_RESULTS.json` and `backend/tests/test_hairstyle_consumer.py`):

| Scenario | Candidate Set & Order | Scores | Reasons & Explanations | Confidence & `needs_more_data` | Status |
|---|---|---|---|---|---|
| `guest_oval` | Exact match (`textured_quiff` top) | Exact match | Exact match | Exact match (`1.0`, `False`) | Parity Verified |
| `guest_round` | Exact match (`classic_pompadour` top) | Exact match | Exact match | Exact match (`1.0`, `False`) | Parity Verified |
| `guest_square` | Exact match (`classic_pompadour` top) | Exact match | Exact match | Exact match (`1.0`, `False`) | Parity Verified |
| `guest_rectangular` | Exact match (`classic_pompadour` top) | Exact match | Exact match | Exact match (`1.0`, `False`) | Parity Verified |
| `guest_unknown_face` (`""`) | Exact match (`textured_quiff` top) | Exact match | Exact match | Exact match (`0.88`, `True`) | Parity Verified |
| `auth_preferred_excluded_saved` | Exact match (3 candidates; `brushed_up_undercut` excluded) | Exact match (`+0.03` preferred, `+0.03` saved) | Exact match | Exact match | Parity Verified |
| All looks excluded | Raises `KnowledgeError` | N/A | N/A | N/A | Parity Verified |

## 2. Classified Expected Differences (Non-Defects)

1. **Canonical Face-Shape Alias Normalization (`rectangle` → `rectangular`):**
   - **Classification:** Expected source resolution / normalization difference.
   - **Detail:** `ContextBuilder` normalizes `"rectangle"` to canonical `"rectangular"`, so `result.appearance.faceShape` is `"rectangular"` instead of echoing `"rectangle"`. Candidate set, scores, ranking, reasons, and confidence remain 100% identical because `analysis_rules._FACE_SHAPE_ALIASES` already maps `"rectangle"` → `"rectangular"`.
2. **Non-Canonical `skinTone` / `bodyType` Strings:**
   - **Classification:** Expected source resolution / normalization difference.
   - **Detail:** `ContextBuilder` normalizes `skin_tone` against `_STYLE_SCALARS` (`w00`–`w05`, `c00`–`c05`) and `body_type` against `{"slim", "average", "curvy", "plus"}`. Non-canonical legacy strings normalize to `None` (`""` in adapted `AppearanceProfile`), lowering `completeness` cleanly instead of fabricating canonical values.
3. **`saved_look_ids` Without Per-Item Timestamps Under E7C Cutoff:**
   - **Classification:** Expected unsupported-state limitation (`saved_look_ids_lack_per_item_timestamps_under_e7c_cutoff`).
   - **Detail:** `DecisionContext.history_learning.saved_look_ids` stores IDs without per-row timestamps; when `learning_controls.cutoff` is non-None, callers must pre-filter saved rows via `learning.allows(row.created_at)` (as `CreateHairstyleRun._saved_hairstyle_preferences` does).
