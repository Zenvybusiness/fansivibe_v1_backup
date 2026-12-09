# D1.2 — Learning Controls and Owner Isolation Report

## 1. Behavioral Learning & E7C Cutoff

- `ContextBuilder` reuses `LearningControls.from_preferences` (or an explicitly supplied `LearningControls`).
- When `learning_controls.enabled is False`: all `feedback_signals` are excluded (`reason="learning_disabled"`) from `DecisionContext.history_learning.feedback_signals`, while `saved_look_ids` and `favorite_product_ids` remain intact in the user's persistent collection.
- When `learning_controls.cutoff` is set:
  - Signals with missing or naive timestamps are excluded (`reason="missing_or_naive_timestamp_with_cutoff"`).
  - Signals with `timestamp <= cutoff` are excluded (`reason="at_or_before_cutoff"`).
  - Signals with `timestamp > cutoff` are eligible (`reason="eligible_under_learning_controls"`).
- Explicit style preferences (`ExplicitStylePreferences`) are never modified or overwritten by behavioral signals.

## 2. Owner & Guest Isolation

- `OwnerScope.guest()` (`is_authenticated=False`, `owner_id=None`) rejects persisted owner-specific inputs (`saved_look_ids`, `favorite_product_ids`, `wardrobe_item_ids`, `wardrobe_item_count`, `attribute_history_records`, `style_profile` with `version` or `owner_id`, or `preferences` with `owner_id`) with `OwnerIsolationError`.
- `OwnerScope.authenticated(owner_id)` verifies that any `owner_id` / `user_id` present in `style_profile`, `preferences`, `facial_profile`, or `feedback_signals` matches `owner.owner_id`, raising `OwnerIsolationError` on mismatch.
- Pure-domain scope validation complements, but does not replace, upstream authentication and repository authorization in application services.
