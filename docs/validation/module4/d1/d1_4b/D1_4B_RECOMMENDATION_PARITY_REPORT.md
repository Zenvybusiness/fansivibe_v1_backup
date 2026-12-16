# D1.4B — Recommendation Parity Report

## 1. Parity Verification Summary

Compared `grooming_rules.recommend_grooming` (legacy path) against `evaluate_grooming_internal` (D1.4B integrated path) across equivalent supported synthetic inputs (`D1_4B_BASELINE_CANDIDATE_RESULTS.json` and `backend/tests/test_grooming_consumer.py`):

| Scenario | Candidate Set & Order | Scores | Reasons & Explanations | Confidence & `needs_more_data` | Status |
|---|---|---|---|---|---|
| `guest_oval` | Exact match (`structured_goatee` top 0.98) | Exact match | Exact match | Exact match (`0.9`, `False`) | Parity Verified |
| `guest_round` | Exact match (`structured_goatee` top 0.92) | Exact match | Exact match | Exact match (`0.65`, `False`) | Parity Verified |
| `guest_square` | Exact match (`structured_goatee` top 0.94) | Exact match | Exact match | Exact match (`0.7`, `False`) | Parity Verified |
| `guest_rectangular` | Exact match (`structured_goatee` top 0.92) | Exact match | Exact match | Exact match (`0.85`, `False`) | Parity Verified |
| `guest_rectangle` (alias) | Exact match (`structured_goatee` top 0.92) | Exact match | Exact match | Exact match (`0.85`, `False`) | Parity Verified (normalized `rectangular`) |
| `guest_unknown_face` (`""`) | Exact match (`structured_goatee` top 0.92) | Exact match | Exact match | Exact match (`0.73`, `True`) | Parity Verified |
| `auth_preferred_excluded_saved` | Exact match (`classic_stubble` top 0.90; `structured_goatee` excluded) | Exact match (`+0.03` preferred/saved) | Exact match | Exact match (`0.7`, `False`) | Parity Verified |
| `beard` vs `grooming` journey | Exact match with/without `requested_beard_style` | Exact match | Exact match | Exact match | Parity Verified |
| All looks excluded | Raises `KnowledgeError` | N/A | N/A | N/A | Parity Verified |

## 2. Classified Expected Differences (Non-Defects)

1. **Canonical Face-Shape Alias Normalization (`rectangle` → `rectangular`):**
   - `ContextBuilder` normalizes `"rectangle"` to `"rectangular"`, so `recommendation.appearance.faceShape` is `"rectangular"` instead of echoing `"rectangle"`. Candidate set, scores, ranking, reasons, and confidence remain 100% identical because `grooming_rules._FACE_SHAPE_ALIASES` already maps `"rectangle"` → `"rectangular"`.
2. **Identifier-Only `saved_look_ids` Under Active E7C Cutoff:**
   - When `learning_controls.cutoff` is non-None, identifier-only `saved_look_ids` (which lack per-item `created_at` timestamps) are excluded fail-closed rather than fabricating timestamps; callers with timestamped `SavedLookRecord`s pass `saved_look_records` which are filtered via `learning.allows(row.created_at)`.
