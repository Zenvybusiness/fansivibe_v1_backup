# D1.4B — Learning, Authorization, and Isolation Report

## 1. E7C Learning Cutoff Hardening (Task H)

- **Defect Closed:** In D1.4A (`hairstyle_consumer.py`), `HistoryAndLearningSnapshot.saved_look_ids` lacked per-item timestamps; when `learning_controls.cutoff` was active, D1.4A logged a limitation but still constructed `SavedLookRecord(..., created_at=_EPOCH_UTC)`, which could bypass an active cutoff.
- **Shared Compatibility Fix:** Both `hairstyle_consumer.py` (D1.4A) and `grooming_consumer.py` (D1.4B) now:
  1. Exclude identifier-only `saved_look_ids` fail-closed when `learning_controls.cutoff is not None`, recording `saved_look_ids_excluded_under_active_e7c_cutoff_without_timestamps` and `saved_look_ids_lack_per_item_timestamps_under_e7c_cutoff`.
  2. Support optional timestamped `saved_look_records: Sequence[SavedLookRecord] | None`, filtering via `learning.allows(row.created_at)` (reusing the exact E7C mechanism from `CreateHairstyleRun` / `CreateGroomingRun`).
  3. Preserve explicit `preferredLookIds` / `excludedLookIds` independently of `learning_controls`, and preserve `learning.enabled=False` exclusion.

## 2. Owner & Guest Isolation

- Guest contexts (`OwnerScope.guest()`) cannot carry `saved_look_ids` or `saved_look_records` (`OwnerIsolationError`).
- Cross-owner `user_id` mismatches in `style_profile` / `preferences` / `facial_profile` raise `OwnerIsolationError` in `ContextBuilder.build`.
- `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=False` preserved; zero DB/profile/wardrobe/feedback writes occur.

## 3. Knowledge Authorization & Dormancy

- Preserved D1.4A fixes in `knowledge_resolver.py` + `knowledge_resolution.py`: directly constructed `TrustedKnowledgeAuthorization` fails closed (`unverified_direct_authorization` or `missing_trusted_gate`), missing `snapshot_digest` fails closed (`missing_snapshot_binding`), and caller `KnowledgeMetadataSnapshot` flags cannot activate gates.
- All 7 K8–K14 production guidance gates (`inspect_guidance_gate_dormancy()`) remain dormant (`active=False`, `reason="dormant_fail_closed"`).
