# D1.4C — Wardrobe Ownership and Candidate Scope Report

## 1. Ownership Enforcement

- **Authenticated Context (`OwnerScope.authenticated(owner_id)`):**
  - Every `WardrobeItemRecord`, `FeedbackEventRecord`, `WearEventRecord`, and any owner-bearing `SavedLookRecord` is validated against `ctx.owner.owner_id` in `_validate_owner_scope_for_records`.
  - Any mismatch raises `OwnerIsolationError` (fail-closed).
- **Guest Context (`OwnerScope.guest()`):**
  - Ephemeral request-local items without `user_id` (`getattr(item, "user_id", None) is None`) are permitted, matching `tools.py` `EphemeralWardrobeItemRepository`.
  - Any owner-bound `WardrobeItemRecord` (`user_id is not None`), `FeedbackEventRecord`, `SavedLookRecord`, or `WearEventRecord` raises `OwnerIsolationError`.

## 2. Candidate Identity & Persistence Separation

- Pure-domain `evaluate_outfit_from_combined_input` performs zero repository or network I/O; wardrobe records are supplied at the boundary and never duplicated into `DecisionContext`.
- Product IDs, wardrobe item IDs (`WardrobeItemRecord.id`), saved outfit IDs (`SavedLookRecord.id`), and favorite flags (`is_favorite`) remain strictly distinct.
- Zero writes or mutations occur (`SaveOutfit` untouched).
