# WD-CLOSE-02A-R1 — Garment Persistence and Classification Completion

**Batch:** Implementation with offline verification. **Baseline:** `3ca4482` (original Windows repository).
**Founder approvals applied:** DB-W01 (reference data), DB-W02 (attributes JSONB), DB-W03 (secondary classifications JSONB).
**Not authorized in this batch:** database migration execution, WD-CLOSE-02B, WD-CLOSE-03A.

---

## 1. Baseline and recovery checkpoint

- HEAD `3ca4482`; single Alembic head `0045` before this batch; no merge branches.
- Existing WD-CLOSE-02A changes and concurrent working-tree artifacts were preserved.
- Incremental recovery checkpoint (outside the repository):
  `C:\Users\user\AppData\Local\Temp\opencode\wd_close_02a_r1_checkpoint_20261221_170023`
  — 40 files, `wd_close_02a_r1_checkpoint.zip` (254,882 bytes) and `MANIFEST.sha256`.
- The earlier WD-CLOSE-02A checkpoint remains at
  `...\wd_close_02a_checkpoint_20261221_160033`.

## 2. S01–S11 completion status

| Stage | Status |
|---|---|
| S01 Resume | COMPLETE |
| S02 DB-W01 migration source | COMPLETE (not executed) |
| S03 DB-W02 migration source | COMPLETE (not executed) |
| S04 Backend attribute lifecycle | COMPLETE (offline verified) |
| S05 DB-W03 secondary classifications | COMPLETE (offline verified) |
| S06 Flutter persistence and controls | COMPLETE (offline verified) |
| S07 Downstream integration review | COMPLETE (no new scoring rules) |
| S08 Deployment compatibility / deletion review | COMPLETE (documented prerequisite; no new scoped defect) |
| S09 Focused verification | COMPLETE |
| S10 Linux handoff | COMPLETE (§13) |
| S11 Reconciliation | COMPLETE (this report) |

Implementation is complete. **Database enablement and runtime verification are not.**

## 3. Migration revision and exact changes

New source: `backend/alembic/versions/0046_wardrobe_close02a_r1.py`
- `revision = "0046"`, `down_revision = "0045"` (the single previous head).

Upgrade:
1. `INSERT INTO colors (code,label,sort_order,active) VALUES ('brown','Brown',0,true) ON CONFLICT (code) DO NOTHING`.
2. `INSERT INTO wardrobe_categories (...) VALUES ('one_piece','One-piece',0,true) ON CONFLICT (code) DO NOTHING`.
3. `ADD COLUMN wardrobe_items.attributes JSONB NULL`.
4. `ADD COLUMN wardrobe_items.secondary_categories JSONB NULL`.
5. CHECK `ck_wardrobe_items_attributes_v1`: `attributes IS NULL OR (jsonb_typeof(attributes)='object' AND attributes->>'version'='1')`.
6. CHECK `ck_wardrobe_items_secondary_categories`: `secondary_categories IS NULL OR (jsonb_typeof(...)='array' AND jsonb_array_length(...) <= 5)`.

Downgrade refuses (raises, transaction rolls back) while any row has `attributes` or `secondary_categories`, while any garment references `brown`, or while any garment references `one_piece`; it never deletes referenced vocabulary or remaps garments. Only unreferenced rows/columns are removed.

`sort_order = 0` matches the existing seeding convention in `0005`.

## 4. ORM and API contract changes

- ORM `WardrobeItems` adds nullable `attributes: JSONB` and `secondary_categories: JSONB` (`backend/app/infrastructure/db/models.py`).
- Port record `WardrobeItemRecord` adds trailing defaults `attributes=None`, `secondary_categories=None`.
- SQL repository create/update/read persist both columns; update uses `*_set` flags (omitted ≠ explicit null).
- API schemas: `GarmentAttributeValue`, `GarmentAttributes` (version 1; pattern, sleeve, neckline, length, condition, secondaryColors), and `WardrobeDeletionImpact`.
- `WardrobeItem` response adds `attributes`, `secondaryCategories`; `WardrobeItemCreate`/`WardrobeItemPatch` accept both (patch supports explicit null clears via field presence).

## 5. Attribute persistence implementation

- Domain rules: `backend/app/domain/garment_attributes.py` (version, keys, value types, sources, confidence range, merge precedence, extraction envelope).
- `AddWardrobeItem` validates the envelope and rejects client-claimed `ai_estimated` provenance unless it is the server extraction path; persists attributes and secondary classifications.
- `UpdateWardrobeItem` merges partial envelopes, preserves omitted attributes, supports per-attribute clear (`unknown` + null) and full clear (`attributes: null`), and prevents AI from overwriting customer-provided/confirmed values.
- Extraction save builds an AI-estimated envelope from reviewed observations (no per-attribute confidence is invented) and marks attributes the customer edited in review as `customer_confirmed`.
- Guest persistence extends `WardrobeEntry` JSON with optional keys; older records without them still load.

## 6. Secondary classification implementation

- `backend/app/domain/garment_classification.py`: canonical eligible categories, max 5, no duplicates, no primary repetition, empty → null, reconciliation on primary change.
- Stored in `secondary_categories`; primary category remains the FK authority and the only source of composition-slot eligibility.
- Physical totals and category counts stay primary-based and deduplicated; the collection filter can optionally include secondary membership without duplicating rows.

## 7. Deployment and rollback safeguards

Required order (mixed-version compatibility is **not** supported):
1. Back up the database (`pg_dump`).
2. Apply migration `0046` to PostgreSQL.
3. Deploy the backend (its ORM selects the new columns).
4. Deploy Flutter.

If the backend is deployed before the migration, wardrobe reads fail on the missing columns (no silent data loss). If brown/one-piece are used before the reference rows exist, the FK produces a clear 422 vocabulary error. Rollback requires exporting populated metadata and explicitly reassigning brown/one-piece garments first; the downgrade otherwise fails safely.

## 8. GAP-03 to GAP-07 reconciliation

| Gap | Status |
|---|---|
| GAP-03 One-piece | IMPLEMENTED (code + migration source) — DATABASE ENABLEMENT PENDING |
| GAP-04 Brown | IMPLEMENTED (code + migration source) — DATABASE ENABLEMENT PENDING |
| GAP-05 Overlapping classification | IMPLEMENTED (code + migration source) — DATABASE ENABLEMENT PENDING |
| GAP-06 Attribute persistence | IMPLEMENTED (code + migration source) — DATABASE ENABLEMENT PENDING |
| GAP-07 Deletion impact | IMPLEMENTED — VERIFICATION PENDING (PostgreSQL route test) |

## 9. Affected F01–F14 and J01–J14

All F01–F14 consume the garment record or taxonomy; persistence changes affect F02–F14. Direct behavioral additions: F03/F04 (attributes and one-piece entry), F05 (brown/one-piece/secondary), F06 (secondary filter), F07 (details correction/clear, deletion impact), F09 (one-piece Studio), F14 (deduplicated insights). J02, J04, J06, J10, J11, J12, J13, J14 gain offline evidence; no journey is certified end-to-end. J01 remains blocked on Home integration. The WD-CLOSE-01 corrected inventory (eight partial, six awaiting verification) is unchanged at DB level.

## 10. Focused test results

Backend (from `backend/`):

```
python -m pytest tests/test_wardrobe_close02a.py tests/test_wardrobe_close02a_r1.py \
  tests/test_wardrobe_d3_matching.py tests/test_wardrobe_d5_integration.py \
  tests/test_p1_1_outfit_swap.py tests/test_garment_analysis.py -q
# 91 passed in 19.16s
```

New R1 coverage: migration head/model consistency, nullable compatibility, reference-data definitions, envelope validation (version/keys/sources/confidence/unknown/null/duplicates), AI-never-overwrites-customer merge, partial update preservation, explicit clear, secondary validation and primary-change reconciliation, owner-scoped 404.

Flutter (from `newproject/flutter_application_1`):

```
flutter test --no-pub test/wardrobe_close02a_test.dart test/wardrobe_d2_test.dart \
  test/wardrobe_screen_test.dart test/wardrobe_item_details_screen_test.dart \
  test/add_wardrobe_item_screen_test.dart test/local_wardrobe_repository_test.dart \
  test/wardrobe_api_models_test.dart test/wardrobe_client_test.dart \
  test/wardrobe_repository_test.dart
# 129 passed
flutter test --no-pub test/wardrobe_close02a_r1_test.dart
# 4 passed
flutter analyze --no-pub lib/features/wardrobe lib/features/learning/data/models.dart ...
# 4 issues: 0 errors, 1 pre-existing warning, 3 pre-existing infos
git diff --check
# clean
```

Not verified: PostgreSQL persistence, JSONB round-trip in a real database, concurrent partial updates, live extraction, native acceptance.

## 11. Protected feature preservation

No changes to Home, Discovery, Profile, AI Stylist receivers or Outfit Builder sources. No M2/M3/M4 rebuild, no provider activation, no knowledge publication, no UI redesign. WD-UI-03 remains intact.

## 12. Remaining cross-tab dependencies (WD-CLOSE-02B)

1. Stylist/assistant chat receiver must accept the typed multi-anchor list and be prepared for `one_piece` garments (its own slot logic is protected and unchanged here).
2. Home structured daily-context handoff (J01).
3. Discovery-origin recreation sender.
4. GAP-12 guest-to-account continuation remains tracked for runtime verification.

## 13. Exact Linux verification requirements (WD-CLOSE-03A)

Using the existing isolated PostgreSQL environment:

1. Run `alembic upgrade head` from `0045` to `0046`; confirm the two reference rows and both columns/CHECKs; confirm existing garments unchanged (counts and a sample of tan rows).
2. Downgrade safety: on a scratch copy, verify the downgrade fails with populated attributes, populated secondary classifications, brown references and one-piece references; verify it succeeds after explicit cleanup.
3. Save/retrieve/update brown and one-piece garments; confirm tan and brown remain distinct.
4. Attribute JSONB round-trip: create, partial update, per-attribute clear, full clear, customer-confirmed precedence over AI, malformed envelope → 422.
5. Secondary classification persistence, dedupe, primary-change reconciliation, unknown/duplicate rejection.
6. Concurrent partial updates do not lose unrelated attributes.
7. Ownership/privacy: foreign item 404 on read/update/deletion-impact; account switching.
8. Saved-look replay and concurrency; deletion-impact exact counts, unavailable vs zero, historical snapshot and wear retention, deleted garment excluded from new composition.
9. Guest-to-account continuation.
10. Live extraction → attribute persistence with the vision model.
11. Eligible personalized intelligence still works with the persisted attributes available but unused by unapproved rules.

## 14. Remaining blockers

- Migration execution and database enablement (not authorized here).
- Live Ollama, native Android/iOS, protected cross-tab receivers (WD-CLOSE-02B), guest continuation runtime.
- Historical acceptance-criterion and B02–B05 finding texts remain unavailable; no historical requirement was invented.
