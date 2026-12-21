# WD-CLOSE-02A — Wardrobe Functional and Data Completion

**Batch:** Implementation and focused verification. **Baseline:** `3ca4482` (synchronized `main`).
**Founder decisions applied:** FD-W01 one-piece, FD-W02 brown, FD-W03 overlapping classification, FD-W04 extracted-attribute persistence.
**Scope:** GAP-03, GAP-04, GAP-05, GAP-06, GAP-07 and directly affected Wardrobe consumers.
**Not started:** protected cross-tab integration (WD-CLOSE-02B), database/live/native verification (WD-CLOSE-03A).

---

## 1. Implementation status S01–S10

| Stage | Status | Evidence |
|---|---|---|
| S01 Baseline and preservation | COMPLETE | HEAD `3ca4482`; no overlap change; recovery checkpoint `C:\Users\user\AppData\Local\Temp\opencode\wd_close_02a_checkpoint_20261221_160033` (50 files, SHA-256 manifest, zip outside the repository); consumers mapped before edits. |
| S02 One-piece garment support | IMPLEMENTED — VERIFICATION PENDING | Code complete across backend composition and Flutter surfaces; PostgreSQL reference row requires separate migration approval. |
| S03 Colour taxonomy completion | IMPLEMENTED — VERIFICATION PENDING | Brown is canonical in code and distinct from tan; silent conversion removed; PostgreSQL colour row requires separate migration approval. |
| S04 Overlapping classification | PARTIALLY IMPLEMENTED | Primary authority, single identity, deduplicated views and slot exclusivity are enforced and tested; persisted secondary classification needs an approved schema extension. |
| S05 Extracted-attribute persistence | BLOCKED | Exact schema proposal below awaits founder approval; extraction review already retains attributes in-session and never fabricates them. |
| S06 Downstream intelligence and composition | IMPLEMENTED — VERIFICATION PENDING | Existing generator, scorer, draft evaluator, ContextBuilder and personalization reuse the new taxonomy; no parallel intelligence added. |
| S07 Deletion impact and lifecycle | IMPLEMENTED — VERIFICATION PENDING | New owner-scoped `GET /v1/wardrobe/items/{item_id}/deletion-impact` plus Flutter confirmation preview; DB-backed route test recorded for WD-CLOSE-03A. |
| S08 UI/UX preservation | COMPLETE | WD-UI-03 preserved; only functional additions (one-piece option, brown enabled, impact text). No redesign; no GAP-23 work. |
| S09 Focused verification | COMPLETE for offline scope | Backend 65 passed; Flutter 92 passed; analysis 0 errors; `git diff --check` clean. |
| S10 Reconciliation and deliverables | COMPLETE | This report, `CURRENT_STATE.md`, `DECISIONS.md` FD-W01–FD-W04. |

---

## 2. GAP-03 to GAP-07 individually

| Gap | Result | What was implemented | What remains | Priority |
|---|---|---|---|---|
| GAP-03 One-piece | PARTIALLY IMPLEMENTED (code complete, data pending) | Canonical `one_piece` category in backend extraction/vision/generator/composition/draft evaluation/colour roles; Flutter model vocabulary, add/text entry config, collection filters and counts, overview core readiness, Studio slot and save gating, details and extraction-correction dropdowns, matching starter selection, illustration and icon. One-piece satisfies the core without separate top and bottom; separates regression preserved. | Approved reference-data migration for `wardrobe_categories`; native acceptance. | P1 |
| GAP-04 Brown | PARTIALLY IMPLEMENTED (code complete, data pending) | Brown added to backend canonical colour sets in extraction and vision; `brown`/`dark brown` normalize to `brown`, never tan; tan remains canonical; Flutter `supportedBrown` enabled with existing swatch; removed the "Brown unavailable" hint. Unknown colours are still not substituted. | Approved reference-data migration for `colors`; existing tan rows deliberately not rewritten; knowledge-layer brown compatibility rules not invented. | P1 |
| GAP-05 Overlap | PARTIALLY IMPLEMENTED | One authoritative primary category per stable garment ID; category strip totals each item once (`All = items.length`, category views filter the same list); combined filters operate on one deduplicated list; Studio keys selections by category and the backend rejects duplicate IDs / one garment per slot; wear, favourites, saved references and ownership stay on the same ID. Focused widget test covers count partitioning. | Persisted secondary classifications (schema proposal below); broader secondary views. | P2 |
| GAP-06 Attribute persistence | BLOCKED | Traced the lifecycle: extraction observes pattern/sleeve/neckline/length/condition/secondary colours on `GarmentCandidate`; review/correction retains them; save persists only name/category/colour/material/fit/fit confidence/provenance in `image_ref`. Customer corrections already take precedence during review; no confidence is fabricated. | Founder approval of the attribute envelope below, then backend + Flutter contract + tests. | P1 |
| GAP-07 Deletion impact | IMPLEMENTED — VERIFICATION PENDING | Owner-scoped use case scans saved-look snapshots (bounded, paginated) and wear rows; response distinguishes `null`/unavailable from zero; Flutter shows counts or an explicit unavailable message before confirmation; existing pop/parent refresh invalidates collection, overview, saved-outfit availability and insights; historical snapshots and wear rows are retained. | PostgreSQL-backed route test and account-switch runtime check (WD-CLOSE-03A). | P2 |

---

## 3. Affected F01–F14 requirements and J01–J14 journeys

### 3.1 Corrected closure inventory

At the WD-CLOSE-01 baseline the inventory is corrected to **eight partially implemented functional areas** and **six implemented areas awaiting verification**:

- **Partially implemented (8):** F01 Adaptive Overview (limited slot model), F05 Classification (taxonomy limits), F07 Item Management (secondary impact surfaces), F08 Clothing Matching (Stylist receiver), F10 AI Outfit Creation (partial handoff), F11 Outfit Recreation (catalog authority), F12 Occasion Preparation (partial handoff), F13 Saved Outfits (in-place edit/replay).
- **Implemented awaiting verification (6):** F02 Clothing Collection, F03 AI Clothing Extraction, F04 Text and Manual Entry, F06 Exploration, F09 Manual Outfit Studio, F14 Wardrobe Insights.

This batch touches all fourteen:

| ID | Change | Status after batch |
|---|---|---|
| F01 | One-piece considered ready; one-piece replaces top/bottom example slots | PARTIALLY IMPLEMENTED |
| F02 | Brown and one-piece entry paths; collection filters/counts | IMPLEMENTED — VERIFICATION PENDING |
| F03 | One-piece extraction category; brown normalization; review unchanged | IMPLEMENTED — VERIFICATION PENDING |
| F04 | Text parser recognizes dresses/jumpsuits; brown accepted | IMPLEMENTED — VERIFICATION PENDING |
| F05 | Sixth canonical category; brown canonical; primary authority documented | PARTIALLY IMPLEMENTED |
| F06 | One-piece/brown filter and count paths | IMPLEMENTED — VERIFICATION PENDING |
| F07 | Deletion impact preview; edit/correction accepts one-piece | PARTIALLY IMPLEMENTED |
| F08 | One-piece anchor reaches existing composition; matching reference slots include one-piece | PARTIALLY IMPLEMENTED |
| F09 | One-piece satisfies Studio core; saves without top+bottom | IMPLEMENTED — VERIFICATION PENDING |
| F10 | One-piece selection can be handed to the existing Builder receiver (single anchor contract unchanged) | PARTIALLY IMPLEMENTED |
| F11 | Recreation slot map supports one-piece references | PARTIALLY IMPLEMENTED |
| F12 | Occasion context unchanged; one-piece compositions eligible | PARTIALLY IMPLEMENTED |
| F13 | Saved snapshots/hydration support one-piece components | PARTIALLY IMPLEMENTED |
| F14 | Category and wear insights use primary categories and deduplicated totals | IMPLEMENTED — VERIFICATION PENDING |

Journeys: J02, J03, J04, J05, J06, J07, J08, J09, J10, J11, J12, J14 now have one-piece/brown paths or deletion-impact evidence at the offline level; J01 and J13 are unchanged (J01 blocked on Home integration; J13 remains tracked for runtime continuation verification). No journey is newly certified end-to-end.

---

## 4. Historical Phase B findings

No finding is declared closed. This batch adds scoped progress only:

| Finding | Effect |
|---|---|
| B01-03 Taxonomy/colour aliases | Brown no longer silently aliases to tan; one-piece category exists in code. Brown persistence still needs the reference row. |
| B01-09 Missing journeys | One-piece improves text/Studio/recreation coverage; the earlier text/Studio work remains the main evidence. |
| B01-11 Classification/count semantics | Primary-category authority and dedup are explicit; secondary classification persistence remains proposed. |
| B01-12 Deletion impact | Impact preview now exists; unified invalidation already existed. |
| B01-14 Regression baseline | Affected suites re-run and green offline; native regression remains open. |
| B03-03, B03-04, B03-07, B03-10 | Provisional; deletion impact adds read-only saved-look/wear reference evidence. No criterion text available. |
| B05-01 … B05-05 | Provisional; no closure. |

The 112 original A03–A07 acceptance criteria remain unavailable and were not invented.

---

## 5. Exact changed files

Backend (10 modified, 1 added):

- `backend/app/ai/vision_garment_adapter.py`
- `backend/app/api/routers/wardrobe.py`
- `backend/app/api/schemas/wardrobe.py`
- `backend/app/application/color_intelligence.py`
- `backend/app/application/garment_extraction.py`
- `backend/app/application/outfits.py`
- `backend/app/application/wardrobe.py`
- `backend/app/application/wardrobe_composition.py`
- `backend/app/domain/services/analysis_rules.py`
- `backend/app/domain/value_objects.py`
- `backend/tests/test_wardrobe_close02a.py` (new)

Flutter (12 modified, 2 test files changed/added):

- `lib/features/wardrobe/data/garment_models.dart`
- `lib/features/wardrobe/data/wardrobe_client.dart`
- `lib/features/wardrobe/data/wardrobe_mock_data.dart`
- `lib/features/wardrobe/data/wardrobe_repository.dart`
- `lib/features/wardrobe/presentation/add_wardrobe_item_screen.dart`
- `lib/features/wardrobe/presentation/wardrobe_experience_screen.dart`
- `lib/features/wardrobe/presentation/wardrobe_extraction_screen.dart`
- `lib/features/wardrobe/presentation/wardrobe_item_details_screen.dart`
- `lib/features/wardrobe/presentation/wardrobe_overview.dart`
- `lib/features/wardrobe/presentation/wardrobe_screen.dart`
- `lib/features/wardrobe/presentation/widgets/wardrobe_presentation.dart`
- `lib/features/wardrobe/presentation/widgets/wardrobe_widgets.dart`
- `test/wardrobe_d2_test.dart` (brown expectation corrected)
- `test/wardrobe_close02a_test.dart` (new)

Documentation: `CURRENT_STATE.md`, `DECISIONS.md`, this report.

Pre-existing dirty items were preserved: `docs/validation/outfit_builder_ui_rebuild/screen1_build_outfit_390x844.png` (modified), untracked INT-SYNC-FINAL evidence, two untracked Outfit Builder captures and `WD_CLOSE_01_REPORT.md`.

---

## 6. Data-contract and taxonomy changes

- Canonical categories: `tops, bottoms, one_piece, outerwear, footwear, accessories` (backend extraction/vision sets, `_GENERATOR_CATEGORIES`, `SLOTS`, `_SLOT_ATTRS`, `_OUTFIT_SLOT_ORDER`, Flutter `GarmentAnalysisResult.categories`, `AddItemConfig`).
- Category aliases: `dress/dresses/jumpsuit/jump_suit/one-piece/one-piece_garment → one_piece`; existing `shoes → footwear`, `layers → outerwear` retained.
- Canonical colours add `brown`; aliases now map brown-family observations to `brown`, never `tan`; tan remains canonical and unchanged.
- `OutfitCandidate.one_piece_ids` added (default empty tuple); `OutfitComposition.one_piece_ids` added (default empty list) so existing constructors remain valid.
- Candidate skeletons: five existing separates skeletons are unchanged and first; five one-piece skeletons are appended, preserving deterministic order for existing wardrobes.
- Core sufficiency: `_has_core_garment` = one-piece **or** (top **and** bottom), used by generation, derivation, swap validation and draft evaluation.
- New wire contract `WardrobeDeletionImpact` with independently nullable `savedOutfitCount`/`wearRecordCount` and availability flags; references are bounded to owner-scoped saved looks.
- No database schema was changed and no migration was created or executed.

---

## 7. Existing architecture reused

- `WardrobeItemRepository`, `SavedLookRepository`, `WearEventRepository`, existing router/dependency patterns and typed `ApiError`s.
- `OutfitCandidate`, `score_outfit_candidate`, `rank_outfit_candidates`, `generate_outfit_candidates` (no parallel scorer).
- `ContextBuilder`, personalization evaluation, privacy controls and eligible learning context.
- M2 User Model, M3 FFO knowledge and M4 Decision Intelligence untouched; no new knowledge store, provider or user model.
- Flutter `WardrobeRepository`/`WardrobeClient`, `LearningService` guest storage, Digital Atelier theme and WD-UI-03 components.

---

## 8. Proposed schema changes awaiting approval (not applied)

### 8.1 Reference-data migration (FD-W01 / FD-W02)

Exact change (illustrative revision name, `sort_order` after existing rows):

```python
op.execute("INSERT INTO colors (code, label, sort_order, active) VALUES ('brown', 'Brown', 18, true)")
op.execute("INSERT INTO wardrobe_categories (code, label, sort_order, active) VALUES ('one_piece', 'One-piece', 6, true)")
```

Compatibility: additive rows only; `wardrobe_items.color_id`/`category_id` FKs remain `RESTRICT`; existing rows unaffected. Downgrade must delete only when unreferenced (otherwise the FK blocks it). No backfill; no existing tan record is rewritten.

### 8.2 Extracted-attribute envelope (FD-W04)

```python
op.add_column("wardrobe_items", sa.Column("attributes", postgresql.JSONB(), nullable=True))
```

Envelope v1:

```json
{
  "version": 1,
  "pattern": {"value": "striped", "source": "ai_estimated", "confidence": 0.72},
  "sleeve": {"value": "long", "source": "customer_confirmed", "confidence": null},
  "neckline": {"value": null, "source": "unknown", "confidence": null},
  "length": {"value": "maxi", "source": "customer_provided", "confidence": null},
  "condition": {"value": null, "source": "unknown", "confidence": null},
  "secondaryColors": {"value": ["cream"], "source": "ai_estimated", "confidence": 0.5}
}
```

Rules: `NULL` column = no information (never "none"); `source ∈ {ai_estimated, customer_provided, customer_confirmed, unknown}`; `confidence` only when the producer actually emitted one; customer-provided/confirmed values are never overwritten by AI; no backfill of historical rows; API fields optional and additive; rollback drops the column. No CHECK on individual keys (application-validated), optionally `CHECK (attributes IS NULL OR jsonb_typeof(attributes) = 'object')`.

### 8.3 Secondary classifications (FD-W03)

```python
op.add_column("wardrobe_items", sa.Column("secondary_categories", postgresql.JSONB(), nullable=True))
```

`NULL` or `[]` = none; array of canonical category codes; `category_id` remains the authoritative primary; application rejects the primary appearing as a secondary and rejects unknown codes; counts always use the primary, views may use secondaries but deduplicate by garment ID. Alternative considered and rejected: duplicating garment rows (violates stable identity).

---

## 9. Test commands, results and limitations

Executed on the current Windows repository:

```
cd backend
python -m pytest tests/test_wardrobe_close02a.py tests/test_garment_analysis.py \
  tests/test_wardrobe_d3_matching.py tests/test_wardrobe_d5_integration.py \
  tests/test_p1_1_outfit_swap.py -q
# 65 passed in 16.83s
```

```
cd newproject/flutter_application_1
flutter test --no-pub test/wardrobe_close02a_test.dart test/wardrobe_screen_test.dart \
  test/wardrobe_d2_test.dart test/wardrobe_d4_test.dart test/wardrobe_d5_integration_test.dart \
  test/wardrobe_item_details_screen_test.dart test/add_wardrobe_item_screen_test.dart \
  test/add_wardrobe_category_screen_test.dart test/wardrobe_garment_flow_test.dart
# 92 passed
```

```
flutter analyze --no-pub lib/features/wardrobe test/wardrobe_close02a_test.dart test/wardrobe_d2_test.dart
# 4 issues: 0 errors, 1 pre-existing warning (unused _buildGlassmorphicButton),
# 3 pre-existing infos (garment_client braces; two wardrobe_d2 interpolations)
git diff --check
# clean
```

Coverage added: one-piece manual/text/extraction vocabulary; one-piece composition without top+bottom; separates regression; brown vs tan distinct; unknown colour not substituted; primary count/dedupe; duplicate-slot rejection (backend); attribute correction precedence at review; deletion impact counts and unavailable-vs-zero; owner-scoped 404.

Limitations (not claimed as passing): PostgreSQL persistence of brown/one-piece, DB-backed deletion-impact route, concurrency/replay, live Ollama extraction quality, native Android/iOS. Existing saved-look historical compatibility and mandatory-anchor suites were included indirectly through D5/garment-flow runs; full-suite regression was deliberately not repeated.

---

## 10. Protected feature preservation and remaining dependencies

Preserved: Home, Discovery, Profile and AI Stylist receiver source (no changes); WD-UI-03 approved design; mandatory anchors; ownership/privacy; historical saved-look snapshots and wear records; guest storage; existing provider and knowledge state.

Remaining cross-tab dependencies (WD-CLOSE-02B):

1. AI Stylist/assistant chat receiver accepting a typed multi-anchor list plus occasion, event, weather, goal, Discovery reference and return destination.
2. Home structured daily-context handoff (J01).
3. Discovery-origin recreation sender.
4. GAP-12 guest-to-account continuation remains tracked for runtime verification.

Linux verification requirements (WD-CLOSE-03A): after reference-data and attribute migrations are approved, run DB-backed brown/one-piece save/retrieve/filter tests, deletion-impact route tests, saved-outfit replay/concurrency, and the previously skipped database suites against isolated PostgreSQL; then live Ollama and native Android/iOS acceptance.

**Final status:** WD-CLOSE-02A independent code work is complete; FD-W04 persistence and reference-data enablement await separate founder approval. Stopped for founder review.
