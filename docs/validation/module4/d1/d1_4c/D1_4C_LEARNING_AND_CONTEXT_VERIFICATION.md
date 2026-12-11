# D1.4C — Learning and Context Verification

## 1. Learning Controls & Cutoff Safeguards (Task H)

- **`learning.enabled=False`:** Suppresses `wardrobe_item.is_favorite` (`favorite=0.0`), `FeedbackEventRecord` (`feedback=0.0`), and `WearEventRecord` (`wear=0.0`) via `analysis_rules.build_feedback_context` and `learning.allows_undated`.
- **Active Cutoff (`learning.cutoff`):**
  - Undated `wardrobe_item.is_favorite` is suppressed (`learning.allows_undated == False`).
  - Pre-cutoff `FeedbackEventRecord` (`occurred_at <= cutoff`) and `WearEventRecord` (`worn_at <= cutoff` or `created_at <= cutoff`) are excluded.
  - Post-cutoff `FeedbackEventRecord` and `WearEventRecord` are permitted.
  - Identifier-only `HistoryAndLearningSnapshot.saved_look_ids` are excluded fail-closed under active cutoff (`saved_look_ids_excluded_under_active_e7c_cutoff_without_timestamps`).
- **Explicit Preferences Unaffected:** Explicit `preferred_item_ids`, `explicit_fit`, `explicit_color_palette`, `preferred_occasions`, and `explicit_occasion` remain independent of `LearningControls`.
- **Raw Records Preserved:** Zero mutations or deletions of saved looks, favorites, feedback, or wear history.

## 2. Context & Counterfactual Verification (Tasks G & O)

- **Occasion (`casual`):** Increases `compatibility` (+5.0 `_occasion_points`).
- **Weather (`_make_weather`):** Adjusts `weather` sub-score (`-10..+10` advisory).
- **Preferred Item (`preferred_item_ids`):** Increases `preference` (+5.0 per distinct matched item, cap 15.0).
- **Explicit Clear:** Clearing `preferred_fits=[]` and `preferred_occasions=[]` yields `None` / `()`, never reviving legacy defaults.
- **Represented-but-Unused Attributes:** `explicit_style_preferences.preferred_colors`, `disliked_colors`, `request_budget_cap`, `skin_tone`, `body_type`, and `clothing_sizes` produce zero change in winner, candidate count, or score.
