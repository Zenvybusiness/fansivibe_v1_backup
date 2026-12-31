# Fansivibe Decisions

This file records accepted major product and architecture decisions.

Do not record trivial implementation choices.

## DEC-001 — Flutter Frontend

Status: Accepted

Fansivibe uses Flutter as its primary application frontend.

Changing frontend technology requires project-owner approval.

---

## DEC-002 — Feature-First Architecture

Status: Accepted

Major product capabilities are organized as independent features.

Example:

features/
├── home/
├── discover/
├── wardrobe/
├── outfit_scan/
└── hairstyle/

New features should be addable without restructuring unrelated features.

---

## DEC-003 — Backend Direction

Status: Accepted Direction

Python FastAPI is the intended backend technology.

Flutter must not directly depend on individual AI providers.

---

## DEC-004 — Database Direction

Status: Accepted Direction

PostgreSQL is the intended primary relational database.

---

## DEC-005 — Primary Navigation

Status: Accepted

Primary navigation:

- Home
- Discover
- Stylist
- Wardrobe
- Profile

---

## DEC-006 — Repository Memory

Status: Accepted

AI agents do not share chat history.

Repository documentation and actual code are the shared source of truth.

`CURRENT_STATE.md` tracks current development state.

---

## DEC-007 — Incremental Development

Status: Accepted

Fansivibe is built feature by feature.

Ordinary feature tasks must not perform unrelated architecture migrations.

---

## DEC-008 — Declarative Routing with go_router

Status: Accepted

Routes are declared centrally using `package:go_router` with
`StatefulShellRoute.indexedStack` for persistent tab navigation.

- All route name strings are centralized in `lib/app/router/route_names.dart`.
- The single `GoRouter` config lives in `lib/app/router/app_router.dart`.
- Cross-feature screen imports are eliminated — screens navigate by name only.
- Screen data is passed through `state.extra` as typed objects or `Map<String, String>`.
- Route builders null-check `state.extra` to handle GoRouter 17 eager evaluation.

This replaces raw `Navigator.push(MaterialPageRoute(...))` calls spread across
all screen files.

---

## DEC-009 — STEP 7 Hairstyle Vertical Slice: Mounting + Gating Decisions (D1–D5)

Status: Accepted

The first production vertical slice (hairstyle recommendation) is implemented
end-to-end (Flutter → FastAPI → PostgreSQL → rules engine → save → feedback
signal) per `docs/implementation/STEP_7_HAIRSTYLE_IMPLEMENTATION_PLAN.md`. The
five gating decisions were approved before implementation:

- **D1 — Dev auth seam.** Until D-AUTH-1 lands, `app/api/deps.py` maps a Bearer
  token (`FANSIVIBE_DEV_TOKEN`, default `dev`) to the seeded dev user. Owner
  scoping (404-not-403) is fully enforced; real auth swaps in additively behind
  the same seam.
- **D2 — Profile-only pass.** Analysis submits `faceProfileRef` only; face-image
  upload is deferred behind sealed MS10.3. No fake analysis: no stored face
  shape → `422 INSUFFICIENT_USER_DATA` (client falls back to the offline mock).
- **D3 — Database layer.** SQLAlchemy 2.0 + `psycopg` (binary) + Alembic; a
  `postgres` service was added to `docker-compose.yml`. Minimal STEP-4 table
  subset (8 models) with a server-side `complete_analysis_run` SQL function
  (TRX-5 write-once guard).
- **D4 — AI enrichment scope.** The rules-only decision engine is the
  deliverable; optional LLM wording enrichment of `description` reuses the
  `llm_backend.py` seam (never structure/scores) and degrades safely.
- **D5 — Save behavior.** "Save Style"/"Try This Style" POST `#23`
  (`POST /v1/looks/saved`) with an `Idempotency-Key` (replay → original/409);
  TRX-3 commits save + `look_saved` signal together; the existing snackbar
  confirmation is preserved.

Also accepted (documented deviations kept honest): mounting analysis before
D-AUTH-1/MS10.3 is a documented, dev-seam-only deviation (no fake 200s); the
analysis run contract, `{error:{code,message,details}}` taxonomy, and the
202-`{run_id}` never-idempotent submit follow
`docs/api/FANSIVIBE_API_CONTRACT_V1.md`.
## DEC-010 — Saved-Look Domain Discriminator (STEP 11.16)

Status: Accepted

`saved_looks.source_context` (`hairstyle`/`grooming`/`outfit`, CHECK-guarded,
NULL = legacy row written before the contract) is the authoritative
backend-owned answer to "is this save an outfit, hairstyle, or grooming
save". `look_id IS NULL`, title text, `learning_signals.context`, and
unvalidated snapshot inspection must never be used as domain discriminators.
Outfit `snapshot.selectedItemIds` is validated (UUID list), ownership-checked
against the owner's wardrobe via the existing owner-scoped lookup, and
persisted canonically (sorted unique UUID strings). Unknown/foreign item IDs
reject the save (404, nothing stored); malformed IDs are 422.

## DEC-011 — Wear-Action Durable Ledger (STEP 15.4B)

Status: Accepted

One `POST /v1/wardrobe/wears` is one logical wear action: flat item-level
`wardrobe_wear_events` rows persist the history, while a durable
`wardrobe_wear_groups` ledger row owns idempotency —
`UNIQUE(user_id, idempotency_key)` guarantees one user + one key = one
group, so concurrent same-key writers serialize instead of fusing groups.
The ledger row `id` is the `wear_group_id` shared by the action's event
rows; its `item_ids` JSONB plus the worn instant define replay equivalence
(canonical sorted-unique UUIDs; omitted `wornAt` excluded) and are never
intelligence input. The per-row `UNIQUE(user_id, idempotency_key,
wardrobe_item_id)` (migration 0013) remains as defense-in-depth.

## DEC-012 — Wear Intelligence Surfacing (STEP 17.2)

Status: Accepted

Wear intelligence reaches users through exactly two surfaces: single-item
capture on `WARDROBE-004` and one dedicated read-only summary route.
Nothing else changes: no new screen, no outfit-save behavior change, no
`GET /v1/wardrobe/insight` (W-7) shape change, no migration, no
`learning_signals` change.

- **Decision.** (1) Capture: one "I wore this" action on
  `WardrobeItemDetailsScreen` (WARDROBE-004) for a single item only —
  one tap is one `POST /v1/wardrobe/wears` with one `itemIds` entry,
  hence one ledger group of one row (DEC-011 unchanged). (2) Read: a
  dedicated `GET /v1/wardrobe/wear-summary` returning the `WearSummary`
  facts as data (counts, instants, ID lists) — W-7 keeps its frozen
  `{title, insight, action?, route?}` text shape and stays wear-free.
- **Rationale.** WARDROBE-004 is the only existing surface that can hold
  an authoritative backend wardrobe UUID (it loads backend-first via
  `WardrobeRepository.getItem`; the mock path is the fallback). HOME-002
  components carry mock-catalog IDs with no backend-UUID mapping
  (`daily_outfit_mock_data.dart`), and the assistant card's
  `selectedItemIds` are local-snapshot IDs echoed through the backend
  engine (`app/ai/engine.py`) that fail save validation with 422
  (`application/saved_looks.py`), so neither can supply `POST /wears`
  input. A dedicated route (not a W-7 extension) preserves the frozen
  insight contract, its verbatim text-only Flutter mapping, and its
  204-on-empty semantics — a summary of an empty wardrobe is a valid
  zero object, not "no insight".
- **Accepted API shape.** `GET /v1/wardrobe/wear-summary` → 200
  `WearSummary {totalWears, wearCounts{uuid:int}, lastWorn{uuid:ISO|null},
  mostWornItemIds[], leastWornItemIds[], unwornItemIds[],
  recentlyWornItemIds[], wearsByCategory{code:int}}`; auth + owner
  (OW-1); 401/429 only; never 204, never 404 for empty (empty wardrobe
  → zero object). Capture reuses the existing `POST /v1/wardrobe/wears`
  unchanged (required `Idempotency-Key`, 1–10 canonical IDs, `wornAt`
  omitted → server now, future → 422, unknown/foreign → 404, replay →
  201 `created=false`, changed payload → 409). Full wire contract:
  `docs/api/WARDROBE_API.md` §10.
- **Accepted semantics (promoted from 15.6 implementation convention to
  product/API contract).** Recent = last wear at/after `now − 30 days`
  (inclusive). Most-worn = max-count ties, `[]` when `total == 0`,
  last-worn desc + id asc. Least-worn = min-count ties over ALL current
  items (unworn included), `[]` only when the wardrobe is empty,
  None-first + last-worn asc + id asc. Unworn = zero-count items, id
  asc. Categories = current-item vocab codes only, code-sorted,
  zero-filled. Invariant `total == sum(counts) == sum(categories)`.
  Stale/deleted-item rows ignored everywhere. Grounded only in flat
  `wardrobe_wear_events` — never ledger payload, favorites, saves,
  recommendations, or timestamps.
- **Save ≠ wear rule.** Saving an outfit, favoriting an item, or saved-look
  presence never means worn and never logs wear. No automatic wear
  logging exists. "Wear This Look" (HOME-002) is not a wear action and
  stays as-is until that screen is bound to backend UUIDs.
- **UUID boundary.** Local `LearningService` IDs ("1"–"24") must never be
  sent to `POST /wears` (`WardrobeClient.logWear` contract). The capture
  control renders only for backend-loaded items; mock-fallback items
  hide it. The server stays authoritative (422 malformed, 404
  unknown/foreign).
- **Retention rule.** Wear history is append-only and retained
  indefinitely (history is the product). Account delete cascade-erases
  groups + rows (migrations 0012/0014, already implemented). Item delete
  preserves rows; stale refs are ignored at read (already implemented).
  No per-row delete/edit endpoint exists in v1. No token/image/snapshot
  logging (IDs only).
- **Consequences.** STEP 17.3 implements `GET /v1/wardrobe/wear-summary`
  exactly per §10 (no Flutter). STEP 17.4 builds the Flutter summary
  surface (DTO/client/repo/card, null-safe, no new screens). STEP 17.5
  wires the WARDROBE-004 capture control (no auto-logging). W-7,
  outfit generation, wardrobe CRUD, and the feedback/learning surfaces
  stay untouched.
- **Explicitly deferred.** Multi-item/outfit-level capture
  (`selectedItemIds` → one group); HOME-002 and assistant-card capture
  (blocked on the local-ID → backend-UUID sync repair); wear sentences
  inside W-7; per-row wear delete/edit; retention expiry; item-name
  rendering in wear copy (v1 copy uses counts only).
- **Supersession note.** `docs/api/FEEDBACK_LEARNING_API.md` §3/§4.3/§8
  ("WEAR NOT supported — no endpoint exists") predates the 15.x
  foundation and is superseded ONLY for capture/summary existence
  (`POST`/`GET /v1/wardrobe/wears` exist; W-9 is accepted). Its
  signal-model rules stand unchanged: no `worn` signal type, M10 is the
  sole writer of `learning_signals`, no client signal-submit, wear never
  becomes a preference write. That document is intentionally not edited
  here (frozen STEP-6 design record).

---

## DEC-013 — Saved Looks Completion (STEP 18.2)

Status: Accepted

Saved Looks completes with one owner-scoped physical delete plus one
authoritative Flutter list surface. No migration, no new endpoint family,
no save-behavior change, no signal-model change, no Discover/Home backend
wiring. DEC-010/DEC-011/DEC-012 untouched.

- **Backend delete (endpoint #25).** `DELETE
  /v1/looks/saved/{saved_look_id}`: auth via `Depends(get_current_user_id)`;
  path param is a UUID (`422 VALIDATION_ERROR` when malformed — wardrobe
  `{item_id}` precedent); owner-scoped read via the existing
  `SavedLookRepository.get_for_user` (unknown/foreign id → `404 NOT_FOUND`,
  never 403 — OW-1); success physically deletes the `SavedLooks` row and
  commits, returning `204` with an empty body; repeated DELETE of the same
  id → `404`. Single-row transaction following `DeleteWardrobeItem`
  (`get_by_id → delete → commit`); no learning-signal write on delete (no
  `look_unsaved` vocabulary exists; M10 sole-writer rules unchanged). The
  row's `snapshot` is deleted with the row; `learning_signals` rows are
  preserved (no FK from signals to saved looks — No-FK-to-trigger rule), so
  history survives list removal. No `Idempotency-Key` on DELETE (C-12/API-33
  keys only the POST family; `FANSIVIBE_API_CONTRACT_V1.md` §3.6 lists
  DELETE as naturally idempotent). No cascade side effects: the only inbound
  FKs are conditional-future (`feedback_events.target_saved_look_id`,
  `recommendation_history`, both `SET NULL`, neither table exists).
- **Append-only reconciliation.** Inventory #25's "(append-only storage;
  history rules apply)" describes the storage class, not a delete
  prohibition: `HISTORY_AND_VERSIONING.md` classifies `saved_looks` as
  CURRENT_STATE list + immutable snapshot per row with "add/remove only";
  `SECURITY_PRIVACY_DESIGN.md` removes saved looks "by user or at erasure"
  (R5); BC-39 requires feedback targets to survive saved-look removal (`SET
  NULL`). Append-only protects snapshots/signals/runs (R31, TRX-3/TRX-5, S-8
  no run delete) — list membership stays user-mutable. Hence physical
  delete; no soft-delete column invented.
- **Flutter source of truth: Option B (`GET /v1/looks/saved`).** The
  endpoint returns every type (hairstyle/grooming/outfit/legacy) with full
  snapshot, `lookId`, `sourceRunId`, `createdAt` — the exact JSON the
  `SavedLooksScreen` cards already render. Option A (hairstyle+grooming
  services merged) is rejected: both services call the same endpoint
  without a source filter, so merging duplicates every row, has no paging,
  no deterministic merge order, and no delete path. Option C (merge backend
  with `LearningService.savedLooks` title strings) is rejected: title
  strings carry no IDs/snapshots, cannot address a DELETE, and would
  duplicate backend rows. The screen consumes the `SavedLookList` envelope
  through one saved-looks read; client placement follows the existing
  feature-first pattern (profile owns its screen's data access) with the
  project null-on-failure convention (17.4 precedent).
- **List semantics (existing contract, no wire change).** `GET
  /v1/looks/saved?page=&page_size=` (defaults 20, bounds `[1,100]` → 422
  outside); `createdAt` desc; offset envelope `{items,page,page_size,total}`;
  empty → `200` with `items:[]`; deterministic tiebreak `id` desc at
  implementation level (wardrobe `id`-tiebreak precedent; no client-visible
  change). Duplicates are impossible (one row per save; idempotent replay
  returns the original). No `sourceContext` filter is added (additive-only
  future per `PAGINATION_FILTERING.md` §9.3).
- **Saved-look types (one list, newest-first regardless of type).**
  Hairstyle/grooming render with the existing card patterns (title,
  `sourceContext` eyebrow, snapshot `matchScore`/`description`/`reasons`,
  `sourceRunId` footer — all present verbatim in the backend snapshot).
  Outfit renders generically in v1: OUTFIT eyebrow + title + persisted
  `selectedItemIds` count ("N items"), no item-name resolution (enriched
  rendering deferred — mirrors the DEC-012 item-name deferral).
  Legacy/NULL `source_context` renders generically (SAVED LOOK eyebrow +
  title), never inferred (DEC-010). Stale/deleted wardrobe refs never hide
  a row (R31 frozen snapshot; BC-36/BC-37 survival precedents); v1 shows
  the persisted count verbatim.
- **Delete UX (minimum, `SavedLooksScreen` only, no redesign, no new
  routes).** Per-card delete affordance following the wardrobe
  `_deleteItem` precedent: `AlertDialog` confirm (Cancel/Delete) → pending
  guard with disabled control → repo delete → success snackbar + row
  removal with list reload (next-page fill); failure snackbar + row
  retained (no optimistic removal); `404` means already gone → remove the
  row with an "already removed" snackbar; network failure → retained row
  with a "check your connection" retry copy (wardrobe precedent). Router,
  cards, and design tokens untouched.
- **Ownership/errors.** Auth 401; unknown/foreign/malformed-unknown id 404
  (404-not-403); malformed UUID 422; 204 has an empty body; no new error
  codes (frozen taxonomy).
- **Save ↔ delete consistency.** `POST /v1/looks/saved` stays authoritative
  (TRX-3, outfit UUID validation with 404/422, replay/409 — unchanged).
  Discover (`look_details_screen.dart:327`) and Home
  (`daily_outfit_screen.dart:1172`) mock saves stay local-only: Discover
  mock IDs (`fy_*`/`tr_*`) map to no catalog code and no valid
  `sourceContext`; Home mock carries no backend UUIDs (DEC-012). Wiring
  them without a mapping decision is forbidden (UUID boundary preserved).
  Assistant outfit saves (`sourceContext: "outfit"`, `lookId: null`) flow
  into the same list unchanged. Local `LearningService.savedLooks` title
  strings are display hints only (no IDs, no remove API — none invented);
  backend delete does not touch them.
- **Explicitly out of scope.** Migrations; POST/GET behavior changes; a
  `sourceContext` query filter; per-row edit; signal/history writes on
  delete; Discover/Home backend save wiring; UUID-sync repair; outfit
  item-name resolution; `recommendation_history` (P3); feedback (M11);
  design-system changes.
- **Deferred (not blocking).** Enriched outfit card rendering with resolved
  item names; additive `sourceContext` list filter.

---

## DEC-014 — M5 Knowledge Decision Freeze (STEP 19.4)

Status: Accepted

M5 Knowledge HTTP Reads (endpoints #18–22, module M5) has no remaining
product decision that would require invention during implementation
(step B-B), except the #22 initial-content supply gate noted below.
Specification only: no code, no migration, no route, no Flutter, no
catalog modification in this step. DEC-010/DEC-011/DEC-012/DEC-013
untouched.

- **P-1 — Occasions (#21 `GET /v1/knowledge/occasions`).** The canonical
  knowledge occasions are exactly these 9 codes, with deterministic
  `sortOrder` 1..9 in this exact order:

  | code | label | sortOrder |
  | --- | --- | --- |
  | `casual` | Casual | 1 |
  | `formal` | Formal | 2 |
  | `business` | Business | 3 |
  | `date` | Date Night | 4 |
  | `party` | Party | 5 |
  | `travel` | Travel | 6 |
  | `workout` | Workout | 7 |
  | `other` | Other | 8 |
  | `office` | Office | 9 |

  - #21 is NOT the `event_types` database table. The 8 event-type codes
    required by `DAILY_OUTFIT_EVENTS_API.md`
    (`casual, formal, business, date, party, travel, workout, other`,
    verified in `event_mock_data.dart:10-31`) are all covered.
  - `office` remains because it is already attested by production backend
    intent/analysis/builder logic (`catalog.py:360` `OCCASIONS`,
    `ai/intent.py:28,110-111`, `ai/engine.py:42,142`,
    `ai/tools.py:27`, `domain/services/analysis_rules.py:858-862,915`,
    `domain/value_objects.py:263`).
  - Discover-only codes are NOT added: `work`, `evening`, `weekend`,
    `event` (verified as `OccasionFilters.options` in
    `discover_mock_data.dart:820-844`, free-text `occasion` strings
    elsewhere — never backend codes). `all` is a UI meta-filter, NOT a
    vocabulary row. No additional occasion codes may be invented.
  - `date` has the canonical display label `Date Night` (already the
    `event_mock_data.dart` label; the older `offline_assistant.dart:131`
    `ClarificationOption(label: 'Date', value: 'date')` rendering is
    superseded for knowledge display). `office` and `business` remain
    distinct canonical codes.
  - No `event_types` table is created in M5; that belongs to M8 Events
    (`TABLE_DEFINITIONS.md` §4 `user_events.event_type_id`, §6
    `event_types` row).
- **P-2 — ItemReference (#22 `GET /v1/knowledge/items`).** #22 is a
  system-owned garment/item-type reference catalog. It is NOT
  user-owned `wardrobe_items`, purchasable products, outfit components,
  saved-look `selectedItemIds`, or media references. Its purpose is to
  provide stable backend-owned item-type codes for future
  wardrobe/builder consumers, independent of user ownership.
  - **Frozen wire shape:** `{ code*, label*, category*, sortOrder* }` —
    `code` stable and machine-readable; `label` user-facing; `category`
    a canonical wardrobe-category code; `sortOrder` deterministic. No
    `user_id`, no price, no vendor, no inventory/stock, no image/media
    requirement, no wardrobe UUID, no ownership semantics. User wardrobe
    rows are never exposed through #22; `category` is never confused
    with a specific wardrobe item.
  - **Frozen storage:** the K9.1 permitted versioned-backend-config
    approach for the initial implementation
    (`TABLE_DEFINITIONS.md` §6: "Either DB rows **or** versioned backend
    config (the K9.1 decision)"; `DATABASE_DESIGN_RULES.md` §16.5). No
    `items` table is created merely to manufacture content — verified no
    authoritative DB-backed item catalog exists (no `items` table in any
    migration 0001–0015; `AddItemConfig` in `wardrobe_mock_data.dart` is
    Flutter mock config with conflicting category codes
    `tops/bottoms/shoes/layers` vs backend `tops/bottoms/outerwear/
    footwear/accessories`; the 24-row `WARDROBE` list in `catalog.py`
    is named items, not a type catalog).
  - **Remaining product-content gate [U]:** initial seed contents are
    NOT frozen here — no authoritative garment-type list exists in the
    repository to adopt verbatim, and no list is invented in this step.
    B-B implements the frozen shape/storage/purpose; serving content
    requires a separately supplied seed list.
- **P-3 — Knowledge look filters (#18 `GET /v1/knowledge/looks`).**
  Honest v1 behavior is frozen: the endpoint keeps `page`/`page_size`,
  deterministic catalog ordering, `ListEnvelope`, empty result → `200`,
  invalid pagination → `422`, and `X-Knowledge-Version`. For
  `occasion`/`style`: no look occasion attributes are invented, nothing
  is inferred from `description`/`kind`/`reasons`/`stylingTips` or other
  free text, no style vocabulary is invented, and the current looks
  catalog (8 rows: 4 hairstyle + 4 grooming, fields
  `code/title/description/reasons/stylingTips/maintenance/bestFor/
  scoreSeed` — verified in `catalog.py:117-300` and migration `0003`)
  is not pretended to be filterable when its rows lack those
  attributes. Until authoritative attribution exists, any supplied
  `occasion`/`style` filter returns `422` with a truthful error that
  does not claim unsupported allowed values; an unfiltered request
  remains valid and returns the paginated catalog. The existing look
  catalog is not modified and no occasion/style columns or tables are
  added in M5.
- **Consequences.** B-B implements the M5 reads exactly per these
  freezes plus the unchanged contracts (`API_CONTRACT_RULES.md` §12.5,
  `FANSIVIBE_API_CONTRACT_V1.md` knowledge sections, `API_INVENTORY.md`
  #18–22, `PAGINATION_FILTERING.md` §§9.8/10). No contradiction with
  `TABLE_DEFINITIONS.md` knowledge sections, `BACKEND_MODULE_MAP.md`
  M5, or `KNOWLEDGE_ARCHITECTURE.md` (KN-2/KN-5/KN-9 system-owned
  read-mostly separation preserved).
- **Explicitly deferred.** `event_types` table + M8 Events writes (M8);
  authoritative look occasion/style attribution (future content work);
  #22 seed content (product-content gate above, not a shape blocker).

---

## DEC-015 — M8 Events Decision Freeze (STEP 19.7)

Status: Accepted

Resolves the 19.6 implementation blockers for M8 Events (#26–30,
UC-18–21) from authoritative sources only. Specification only: no code,
no migration, no routes, no Flutter, no tests. DEC-009–014 untouched.

- **R36 preference feed (U-PREF).** The updated data is
  `user_state.preferences.preferredOccasions: string[]` holding event
  TYPE CODES, never labels (PROFILE_ONBOARDING_API §§3.1/5.3,
  RELATIONSHIP_CONSTRAINTS R2/R36 "preferences reference vocab ids",
  422 on non-vocab). Lifecycle is add-only (domain model:
  PreferredOccasions = "additive"; never removed, not on update, not
  on delete — BC-41). CREATE appends the code if absent (trimmed,
  server-deduplicated); UPDATE appends the new code if absent and the
  type changed, else no-op; DELETE touches nothing. "Refresh" is this
  same append-if-absent with the current code. No cap (none
  documented). No learning-signal write (UC-18 repos exclude signals;
  no backend `occasion_preferred` code exists). TRX-7 ("No
  multi-table unit", STEP 4) overrules DAILY §5.4's "same transaction"
  phrase: INSERT commits tier-1 first, preference follows as a
  sequential second unit. If the preference write fails the event 201
  stands (a 500-after-commit would induce F-8 duplicates — the worse
  outcome; the feed is re-derivable via PATCH /me or later events).
- **Time (U-TIME-STORAGE/FORMAT).** Wire `time?` is frozen; persistence
  is the one schema confirm pending (see below). Format is strict
  `HH:mm` both directions (documented `19:00` example); null allowed
  (optional); empty string / seconds / 12h labels → 422; no timezone
  (wall-clock label, never converted). No `event_date`-as-timestamp
  (contradicts BC-57/date semantics).
- **Text bounds (U-BOUNDS).** Time bounds = format (above). Location/
  notes numeric caps are the second pending confirm (see below).
- **Event outfit (U-OUTFIT-MOOD).** E-6 returns the canonical shared
  `OutfitRecommendation` DTO (no second DTO, M13 reuses this mapping).
  `selectedMood`, `selectedColorPalette`, and component `colorHex`
  have no server source and are OMITTED from E-6 responses per the
  AI-0 honesty rule (REC_API §4.2: uncomputed fields absent, never
  fabricated — the M5 P-3 precedent); `selectedOccasion` is the event
  TYPE CODE (K9.1; mock labels are display only); clients derive hex
  from their own color tables. Winner→DTO field sources are frozen
  (components ← owned rows, matchScore ← winner 0..1, reasons ←
  rationales); prose composition stays inference-bounded by honesty.
- **Conflicts/idempotency (U-409, Decision 10).** No 409 trigger is
  implemented in M8 v1 (no key per F-8/V1 §3.6, no unique constraint);
  409 stays in the canonical error set as reserved, never emitted.
  Repeats create separate rows; no replay. Past-event generation is
  allowed (no source restricts it). E-3 stays DEFERRED [D] (additive,
  served-from-list; later mount needs no product decision).
- **event_types seed (Decision 9).** Exactly 8 codes with mockTypes
  labels (date → Date Night); `sort_order = 0` for all rows (0005
  precedent verbatim — no invented ordering) with deterministic
  `(sort_order, code)` reads; `active = true`; codes immutable
  (PR-3 deprecate-not-delete); M5 occasions remain separate; office
  excluded. Seeded by the M8-A migration (DBR:562).
- **Explicitly pending owner one-liners (not blockers for M8-A):**
  (1) persist `time` as nullable `event_time time` column (only
  coherent option: request-only breaks list `time`; timestamp
  contradicts BC-57); M8-A ships tables without it, column follows
  additively. (2) location ≤200 / notes ≤2000 chars (BC-13 family
  precedent, far above mock usage).

---

## DEC-016 — M8 Events Final Schema/Text Bounds Freeze (STEP 19.8)

Status: Accepted

Closes the two 19.7 owner one-liners. No authoritative source
contradicts either rule (verified: no TIME prohibition in
DATABASE_DESIGN_RULES/TABLE_DEFINITIONS, open slot DAILY §8.3;
no free-text cap conflict in BUSINESS_CONSTRAINTS). DEC-015
unchanged.

- **`event_time TIME NULL` on `user_events`.** `event_date` stays
  `DATE`; `event_time` is optional wall-clock time only — never
  converted, never timezone-aware. Wire stays strict `HH:mm` both
  directions; responses serialize `TIME` as `HH:mm`. Null/absent =
  no time supplied. Smallest coherent representation: the contract
  already exposes `time?` on create/update/detail/list
  (`EventSummary.time`), so request-only persistence would leave
  list `time` sourceless, and a timestamp would contradict the
  frozen DATE semantics (BC-57). Implementation doc-touches (not
  contradictions): TABLE_DEFINITIONS column row + "Types used",
  TRX-7 row-content parenthetical.
- **Text bounds.** `location`: nullable, max 200 chars (BC-13 title/
  label family, exact). `notes`: nullable, max 2000 chars (new
  magnitude; nothing caps free text lower; satisfies DAILY
  "bounded"). Conventions frozen: null/absent = no value (clears on
  PUT); supplied text must be non-empty (`""` → 422, the uniform
  `min_length=1` / `BETWEEN 1 AND n` lower bound); lengths in
  characters via the stack native measure (Pydantic `len` +
  `char_length` CHECK — no byte counting, no trimming, no other
  normalization, matching required-field behavior today);
  over-limit → 422, never truncated.

---

## DEC-017 — M9 Today's Look Specification Freeze (STEP 19.9)

Status: Accepted

Freezes the complete M9 Today's Look contract (#31–33, UC-16/17)
from authoritative sources only. Specification/decision work: no code,
no migration, no routes/schemas/repos/use-cases/models, no Flutter
production change, no tests. DEC-009–016 untouched.

- **C1 persistence (A): FROZEN — derived-only, no `today_look_records`
  table.** `TABLE_DEFINITIONS.md` §4.6, `DATABASE_DESIGN_RULES.md` §6.2,
  `DAILY_OUTFIT_EVENTS_API.md` §8.2/`API_CONTRACT_RULES.md` §16.3 (open
  P1 gate, default transient), UC-16/17 (non-transactional computation;
  INSERT only "when the P1 table exists"), TRX-2/TRX-4 (generation =
  computation, never truth). No model, migration, or test for the table
  exists (verified: migrations 0001–0015, `models.py`, `tests/`). GET and
  POST stay coherent without it: both derive per-request from UserState
  + owned wardrobe + optional nearest event + weather hint; nothing is
  read or written; save persists independently via M7 `saved_looks`
  (TRX-3). Gated reference schema if history is ever wanted (NOT
  created): `id uuid PK gen_random_uuid()`, `user_id FK users CASCADE
  NOT NULL`, `day date NOT NULL`, `snapshot jsonb NOT NULL`,
  `occurred_at timestamptz NOT NULL`, `UNIQUE (user_id, day)` (BC-5),
  append-only INSERT/SELECT.
- **GET #31 (B): FROZEN.** `GET /v1/looks/today`, registered before
  `/v1/looks/today/save`, `/v1/looks/saved*`, `/v1/looks`, `/v1/looks/{look_id}`
  (§7 guard). Auth Bearer → `user_id` (401 + `WWW-Authenticate`);
  owner-only OW-1 (always derived for the caller). Query `variant?`
  optional only — no pagination anywhere in M9 sources. Malformed
  `variant` → 422 (bounds UNRESOLVED, recommend ≤64 opaque string).
  `200` bare `TodayLook` (derived-look family: `title*/occasion*/weather?/
  description*/matchScore* 0–100 int/styleScore*/components*/reasons*/
  styleDna*/wardrobeContext*/aiSelectionReason?/confidenceBoost?/
  aiInsights[]/alternatives[]/dailyStyleTip?`); no envelope; `confidence`/
  `tradeOffs`/`expiresAt` absent (AI-0). Engine-ranked order, API never
  re-sorts (API-27). Components MUST be owned `wardrobe_items` UUIDs
  (BC-56 domain validation). Empty wardrobe or no legal candidate
  (tops+bottoms mandatory per the STEP-13 generator) → 404 NOT_FOUND
  ("none found", UC-17/INVENTORY #31/DAILY §5.1). 422 variant; 429
  generic (+ `Retry-After`); NO 503 on GET (weather-port failure
  degrades to absent weather per BA-6 rule 2 — never an error); never
  409. Side effects none (read-only, TRX-2). Repeated GET over unchanged
  inputs is deterministic.
- **POST #32 (C): FROZEN.** `POST /v1/looks/today` (method distinguishes
  it from GET). `seed?` optional; different result per seed (UC-16,
  INVENTORY #32, DAILY §5.2). Same seed + same inputs → same result
  [I] (deterministic-pipeline consequence); different seed differs on a
  best-effort basis [I] — NOT an absolute guarantee (bounded candidate
  space can collide, e.g. a single candidate). Persists nothing; changes
  no server-side "current look" (none exists). Never idempotent, no
  `Idempotency-Key` (§11 keyed list excludes it; DAILY §5.2). Errors:
  200; 401; 422 malformed seed; 404 when nothing derivable (UC-16 —
  DAILY §5.2's omission reported below); 503 EXTERNAL_SERVICE_FAILURE on
  generation failure (C-8, no internals); 429. Independent of GET (no
  shared state; no variant↔seed cross-equivalence claimed [U]).
- **POST #33 (D): FROZEN except sourceContext [U].** `POST
  /v1/looks/today/save` (guard order above). Delegates verbatim to M7
  `SaveRecommendation` (no per-type save endpoint, REC_API §3.3): body
  `SaveLookRequest{lookId?, title 1–200 (BC-11), sourceContext,
  snapshot = the TodayLook verbatim (R31)}` + required `Idempotency-Key`
  (missing → 422); TRX-3 true transaction (`INSERT saved_looks` +
  `INSERT learning_signals(look_saved)`, exactly one signal, rollback +
  `DATABASE_FAILURE` on failure); replay same key+payload → original
  (`created=false`), conflicting payload → 409 `CONFLICT`
  (`details.kind`); `lookId`/`sourceRunId` null (no catalog/run, DEC-013
  assistant-outfit precedent). Snapshot item IDs validated per the M7
  outfit rule: UUID strings (malformed → 422), each owner-scoped
  `get_by_id` (unknown/foreign → 404-not-403, nothing stored),
  canonical sorted-unique before the idempotency compare. Local/mock IDs
  (`1`–`24`, `comp_*`, `alt_*`) fail closed (422/404) — never dropped,
  never stored; the client must never send them. **sourceContext:
  UNRESOLVED (blocks save only):** DAILY §5.3 names `"daily"`, but the
  implemented CHECK (`0009`, `models.py`, use case, schema) accepts only
  `hairstyle`/`grooming`/`outfit`. Neither inventing `"outfit"` for a
  derived-look DTO (DEC-010 honesty) nor assuming `"daily"` (422 today)
  is authoritative. RECOMMENDED: migration adding `'daily'` to the CHECK
  + use-case/schema allow-list; owner to confirm.
- **DTO boundary (E): FROZEN TodayLook direct; C12 mapping UNRESOLVED.**
  M9 returns the canonical `TodayLook`, never `OutfitRecommendation`
  (different families, REC_API §§4.3/5; no second DTO). Authoritative
  field sources when mapped: components ← owned rows
  (id/name/category/color/material), matchScore ← winner score on the
  family 0–100 int scale, reasons ← grounded rationales; optional
  `weather/aiSelectionReason/confidenceBoost/aiInsights/alternatives/
  dailyStyleTip` omitted when uncomputed (AI-0 honesty; M5 P-3 and
  DEC-015 precedents). Winner→DTO mechanical mapping (incl. score
  rescale and component-id ↔ `selectedItemIds` linkage for save-time
  validation) has no authoritative source — defined at implementation
  from the frozen STEP-13 generate→score→rank→select pattern, not prior
  foundation. DEC-015 event-outfit boundary respected (ensemble DTO,
  `selectedOccasion` = event code, mood/palette/hex omitted).
- **Event influence (F): optional seeding FROZEN; filter/tie-break
  UNRESOLVED.** Nearest/upcoming M8 event MAY seed occasion-aware
  derivation (INVENTORY #32 "optional nearest event", UC-16, MODULE_MAP
  M9 reads events via port, R35-style). No event → derive from
  StyleProfile + wardrobe + weather hint (never 404 for missing event
  alone). Only the occasion seeds (location/title/notes do NOT
  influence [I], DEC-015 occasion-only precedent). Nearest definition
  (date filter ≥ server-UTC today, time/tie-break) is unspecified —
  RECOMMENDED [I]: min `event_date` ≥ today, tie-break `event_time`
  NULLS LAST then `id` asc (M8 list defaults support it); owner to
  confirm or ship the no-event path first.
- **Weather C9 (G): FROZEN — optional, absent in v1.** `WeatherProvider`
  port defined, `weather.py` NOT BUILT; literal `'68°F • Partly Cloudy'`
  is mock-only (BACKEND_ARCHITECTURE_RULES §7, DATABASE_DESIGN_RULES
  weather-never-a-table, MVP_SCOPE P3 MUST-NOT-build). `weather` is
  output-only inside `TodayLook`, omitted when the port has no data
  (DAILY §4.2); client never sends it; no weather API; no fake provider
  or hardcoded wire claims. A future provider is hint-only, never
  authoritative, and its failure degrades (never 503 for weather alone).
- **Flutter (H): FROZEN.** New `features/home/data/`: `TodayLook` DTO
  models (verbatim wire), `TodayLookClient` (3 methods; baseUrl/
  dev-token/12s/null-on-failure per the M5 knowledge precedent),
  `TodayLookRepository` (nullable passthrough, NO mock merge).
  Backend-first `DailyOutfitScreen`/`TodaysLookCard`: truthful
  loading/error+retry/empty states (shared views); regenerate = POST
  `?seed=` replacing the look (failure retains + truthful copy);
  save = POST save with fresh `Idempotency-Key` (blocked on the
  sourceContext decision — never send `"daily"` until accepted);
  offline/null = unavailable (LearningService title strings stay
  display hints only); backend UUIDs only. Mock layout/animations/tokens
  (incl. the 65/35 card rule) reused as presentation only; snackbar-only
  `_handleGenerateAnother`/`_handleSaveOutfit` rewired; `_handleWearThis`
  stays NON-wear per DEC-012 (save ≠ wear; HOME-002 capture deferred).
- **Routing/error/auth/idempotency (I): FROZEN.** Auth on all three
  (401); UUID malformed → 422; owner checks 404-not-403; 404 cases per
  B–D; 422 validation (field_errors + allowed); 429 generic; 503 POST
  generation only; save DB failure → 500 `DATABASE_FAILURE` (M7
  precedent). Idempotency: GET natural; POST regenerate never keyed;
  POST save keyed (replay → original, conflict → 409). No fake success.
- **Lifecycle (J): FROZEN on M7.** POST save (#33→TRX-3 + `look_saved`)
  → GET saved (#24, `createdAt` desc envelope; TodayLook rows render
  generically, enriched item-name rendering deferred per DEC-013) →
  DELETE saved (#25: confirm + pending guard + 204 + reload;
  404 → already-gone) → GET confirms gone. Delete writes no signal;
  signals/snapshots survive list removal (BC-41/R31). No wear logging
  anywhere in this lifecycle.
- **Reported disagreements (authoritative first):** (1) DAILY §5.3
  `sourceContext: "daily"` vs the implemented 3-value CHECK —
  implementation wins until a migration lands (U-SOURCE-CONTEXT). (2)
  UC-16 404 "no looks available" on POST vs DAILY §5.2 omitting 404 —
  the use case wins (frozen above). (3) "different result per seed"
  read absolutely vs bounded candidate space — best-effort reading
  frozen (C).
- **Unresolved register:** U-SOURCE-CONTEXT (blocks save impl only);
  U-EVENT-NEAREST (blocks event-seeded path only; no-event path ships
  without it); U-VARIANT-BOUND/U-SEED-BOUND (non-blocking; ≤64 opaque
  recommended); C12 mechanical mapping (implementation-time, not prior).
  **Deferred:** `today_look_records` history (P1 gate), weather
  provider, enriched rendering, outfit-level wear capture.
- **Readiness: CONDITIONALLY READY** (GET + regenerate/no-event path
  implementable once C12 is mapped during implementation; save waits on
  the one-line sourceContext answer; event seeding waits on M8-A tables
  + the tie-break one-liner).

---

## DEC-018 — M9 Remaining Decisions Final Resolution (STEP 19.10)

Status: Accepted

Resolves the DEC-017 unresolved register (U-SOURCE-CONTEXT,
U-EVENT-NEAREST, U-VARIANT-BOUND, U-SEED-BOUND, C12) from authoritative
sources only. Specification/decision work: no code, no migration, no
routes/schemas/repos/use-cases/models, no Flutter production change, no
tests. DEC-009–017 untouched.

- **1. U-SOURCE-CONTEXT: ACCEPTED — `sourceContext = "daily"`
  (FROZEN).** Authority chain (contract deduction, not invention):
  (a) `RECOMMENDATION_API.md` §3.1 fixes the daily-outfit type code as
  `"daily"`; (b) §4.8 defines `sourceContext` as "the type code (§3.1)";
  (c) the §4.1 envelope carries `"daily"` in the type union, derived
  from surface/`sourceContext`; (d) `DAILY_OUTFIT_EVENTS_API.md` §5.3
  (the endpoint-33 owner) names `sourceContext: "daily"` explicitly.
  No source caps the vocabulary at three — `0009`'s list is an
  implementation timestamp from before any daily save path existed, not
  a product exclusion; DEC-010/013 never forbid future values. The M9
  save batch therefore needs one additive migration + allow-list widen
  (NOT this step): CHECK `IN (..., 'daily')`, schema `Literal` +4th
  value, `_SOURCE_CONTEXTS` + `"daily"`, and the `selectedItemIds`
  ownership-validation predicate extended from `== "outfit"` to
  `in ("outfit", "daily")` (required — otherwise daily item IDs skip
  BC-56 validation). No existing behavior breaks: a CHECK widen admits
  a superset (all existing rows/values valid; legacy NULL untouched);
  list/detail/delete stay type-agnostic (daily rows included, correct);
  the outfit-scoped predicates stay byte-identical — `get_outfit_coverage`,
  `resolve_preferred_item_ids`, and the W-7 saved-outfit follow-up keep
  `== "outfit"`, so daily rows are ignored exactly like
  hairstyle/grooming today (frozen insight/preference numbers preserved;
  future inclusion is additive). Signal context carries
  `{source_context: "daily", look_id: null}`; idempotency compare is
  unchanged (it already includes context). `"wardrobe"` still 422, so
  the existing negative tests are unaffected. Doc-touches at
  implementation (DEC-016 precedent, not contradictions):
  `TABLE_DEFINITIONS.md` `saved_looks` gains the `source_context` row
  (it predates `0009`), port comments enumerating three values gain the
  fourth.
- **2. U-EVENT-NEAREST: rule frozen (FROZEN core + labeled INFERENCE
  detail).** FROZEN: event influence is optional — no event → derive
  from StyleProfile + wardrobe (+ absent weather) and never 404 for the
  missing event alone ("optional nearest event", UC-16); only
  `event_type_id` is consumed — date/time/location/title/notes do NOT
  influence derivation (R35 occasion-seeding + DEC-015 occasion-only
  precedent + AI-0 honesty; the restriction is the absence of any
  source, stated, not silent). INFERENCE (stated why: no M9/M8 source
  defines "nearest"): candidate set = owner's events with `event_date`
  >= server-UTC-today — today's events QUALIFY (supported by the M8
  on/after filter semantics and upcoming-view default; coherence: a
  same-day event is the strongest occasion signal, excluding it would be
  the invented restriction; the server-UTC-today datum itself is
  inherited [I] from M8 E-1); order `event_date ASC, event_time ASC
  NULLS LAST (explicit), id ASC`; first row or none (NULL placement is
  explicit and deterministic; id-asc mirrors the STEP-13 lexical
  tie-break pattern). Scoring input occasions [I]: `[event code] +
  persisted preferred_occasions`, deduped (both are authoritative inputs
  individually; their composition is unspecified — the engine degrades
  gracefully for unknown codes). Needs M8-A tables at implementation
  (sequencing, not a decision gap); the no-event path needs nothing.
- **3/4. U-VARIANT-BOUND / U-SEED-BOUND: no authoritative maximum
  exists (FROZEN finding).** The only bound in any source is "optional,
  bounded → 422" (`DAILY` §6, API-24) — no number anywhere, so no
  maximum is frozen and none is invented. Convention-backed floor
  [I]: absent → default derivation; supplied `""` → 422 (uniform
  `min_length=1` convention, DEC-016). Maximum stays
  implementation-time/non-blocking: recommended ceiling ≤200 (BC-13
  family; bounds any echo/log exposure), enforced as 422 if applied and
  documented at implementation. Bounds never affect the determinism
  guarantees; variant↔seed namespace equivalence remains unclaimed.
- **5. C12 mapping: frozen as far as sources permit.**
  FROZEN: selection = generate→score→rank→`select_best_outfit_candidate`
  (the single deterministic ranking contract, STEP-13 code); no winner
  → 404 (DEC-017-B). `matchScore` source = winner score on the native
  0–100 scale (13.2 budget comment + derived-look family scale — no
  rescale needed). Components = one per winner member with `id`/`name`
  from the owned row (BC-56); `colorHex` omitted (verified no hex
  source — the same fact as DEC-015). `reasons` required but
  grounded-only (catalog/sub-term-derived, never invented — REC_API
  §4.5 + Explanation-stage rule + AI-0). `occasion` = seeding event
  code when event-seeded (K9.1 code-on-wire, DEC-015 analogy), else the
  preferred-occasion derivation. `selectedItemIds` = canonical
  sorted-unique winner UUIDs as an additive top-level TodayLook field
  (API-2 additive-only; the mechanism that reuses M7 validation
  verbatim). Seed/variant only select among ranked legal candidates
  (same seed + same inputs → same pick; never invents). INFERENCE:
  nearest-int + clamp 0–100 for `matchScore`; category/color/material ←
  vocab-code columns (K9.1; labels forbidden on wire); `styleDna` ← the
  4-field StyleProfile projection; `wardrobeContext.totalItems` ←
  wardrobe count, `matchingItems` ← winner size; alternatives ←
  `ranked[1:3]` minimal mapping (score ← candidate score; stable ids
  derived from member UUIDs, never mock ids); scoring-occasion
  composition (see 2). UNRESOLVED but bounded (implementation-time,
  honesty-bounded, never blocking): `title` (wire-required; grounded
  inputs only, no possession/weather claims unless verified);
  `reasons` sentence templates (sub-term/catalog-derived only);
  `styleScore` computation (0–100 int required — the assistant-path 87
  default is documented non-user-specific and must NOT be reused);
  `wardrobeContext.insight` / `aiInsights` content / `dailyStyleTip` /
  `aiSelectionReason` / `confidenceBoost` (v1 default: OMIT unless
  grounded, AI-0); `styleDna` absent-subfield tolerance (recommend
  omit-absent; never 404 for profile gaps — 404 is "none found" only);
  the seed→index function.
- **6. Weather: DEC-017-G CONFIRMED UNCHANGED (FROZEN).** Optional/
  absent, no provider, no fabrication, no weather-induced failure.
- **7. Persistence: DEC-017-A CONFIRMED UNCHANGED (FROZEN).**
  Derived-only; no `today_look_records` in M9 v1.
- **8. Save lifecycle (FROZEN):** `POST /v1/looks/today/save`
  `{lookId: null, title 1–200, sourceContext: "daily", snapshot:
  TodayLook verbatim incl. selectedItemIds, Idempotency-Key}` →
  `SaveRecommendation` → 201 + exactly one `look_saved` (TRX-3) → `GET
  /v1/looks/saved` shows the row (existing generic SAVED LOOK eyebrow +
  description footer, zero screen change; badge-scale normalization for
  the 0–100 family is a deferred Flutter implementation detail with no
  contract impact) → `DELETE /v1/looks/saved/{id}` → 204 → GET confirms
  gone. Replay → original, conflicting key reuse → 409 (C-12/API-33).
  No wear logging anywhere (DEC-012); daily rows never feed W-7
  coverage or preferred-item resolution (predicates frozen, see 1).
- **9. Readiness: READY FOR IMPLEMENTATION.** Every DEC-017 blocker is
  resolved authoritatively above; residuals are bounded implementation
  details (never blockers) plus pure sequencing: CHECK-widen migration
  rides inside the save batch, M8-A lands before the event-seeded path
  (no-event path first is allowed), Flutter after backend. Dependency
  map unchanged from 19.9 (M2/M3/M5/M6-pattern/M7 complete; M8
  sequencing-only; M10 via M7; M13 not required; weather absent by
  design).

---

## DEC-019 — M10 Learning Summary Specification Freeze (STEP 19.11)

Status: Accepted

Freezes the complete M10 Learning Summary contract (#34, F-3/R-3) from
authoritative sources only. Specification/decision work: no code, no
migration, no routes/schemas/repos/use-cases/models, no Flutter
production change, no tests. DEC-009–018 untouched.

### 0. M10 state audit (FROZEN findings unless marked)

1. Exists (backend): `learning_signals` model + `(user_id, occurred_at)`
   index + `(user_id, signal_type, occurred_at)` index (0004); 5 seeded
   signal codes (`look_saved`, `analysis_updated` via 0001;
   `outfit_selected` via 0008; `suggestion_opened`,
   `assistant_navigation` via 0015); writers `SaveRecommendation`
   (TRX-3 one `look_saved`), analysis runs (`analysis_updated` +
   `outfit_selected`), `SubmitAssistantCardFeedback` (card mapping,
   append-only, 204); `user_state` 1:1 projection
   (`style_profile`/`preferences`/`flags`/`version`); `saved_looks`,
   `wardrobe_items`, `wardrobe_wear_events/groups`, wear-summary read.
2. Persisted: `learning_signals` rows (owner-scoped, append-only);
   `user_state`; `saved_looks`; `wardrobe_items`; wear ledger/rows. No
   persisted score, streak, activity day, or summary row exists.
3. Calculated locally (device-only, never sent): `LearningService.
   styleScore` = `60 + wardrobe.length.clamp(0,20) +
   (savedLooks.length*2).clamp(0,20)` (`learning_service.dart:240-244`);
   in-memory `signals` list + `shared_preferences` blob
   (`fansivibe.user_model.v1`); only `preferredOccasions` syncs via
   `PATCH /v1/users/me`.
4. Mock-only: every `StyleScoreData.mock` (84 + breakdown 92/85/88/72),
   `StyleStreakData.mock` (12/28/156, 4/7, day scores 87/84/91/88),
   `TodaysLookData.mock`/`DailyOutfitData.mock` (`styleScore: 87`,
   `matchScore: 91`, `comp_*`), `ProfileData.mock` (84, previews
   87/82/91/85), hardcoded `'87'` badges, `offline_assistant` 86/87/88
   fallbacks. No `GET /v1/learning/summary` on either side.
5. Documented but not implemented: `style_score_records` (E8),
   `activity_days` (E9), `application/learning.py`, `StyleScore/
   ActivityDay` repos and derive/record use cases, `GET /learning/
   summary` ("may expose later", MODULE_MAP M10). Zero model/migration/
   repo/route/test hits for either table (migrations 0001–0015
   verified).
6. Authoritative inputs today: the 5 seeded codes above (FK RESTRICT —
   anything else 500s on flush). Doc-only codes `item_added`,
   `style_updated`, `occasion_preferred`, `assistant_message` have no
   backend rows (DEC-015 confirms no backend `occasion_preferred`;
   `AddWardrobeItem` "emits item_added" is aspirational — no signal
   call). Wear writes zero signals (DEC-012). Nothing reads
   `learning_signals` for derivation today.
7. Missing for backend summary: both history tables; streak-day rule
   (C11); breakdown shape; inner DTO types; N/ordering for recents;
   empty-state selection; dedicated M10 use cases.
8. Missing for Flutter: client/repo/DTO, backend-first states, UUID-only
   wiring, offline/empty truthfulness.
9. Must NOT be reused: `LearningService` math + signal names
   (`item_added/item_removed/item_updated/style_updated/
   occasion_preferred/assistant_message` have no server rows);
   local IDs (`1`–`24`, `1`–`5`, `comp_*`, `alt_*`); every mock
   score/streak value; assistant-path hardcoded `87`
   (`ai/engine.py:266-271`, explicitly non-user-specific per DEC-018);
   candidate `matchScore`/`compose_candidate_score`, wear aggregates,
   `users.memorySummary` (wrong families).

### A. Summary contract #34 (FROZEN)

- `GET /v1/learning/summary`, sync, no input (no query/body/key):
  INVENTORY #34 (`:147`, `:810-824`), CONTRACT_RULES §12.9 (`:507`),
  V1 (`:270`), FEEDBACK §5.3 (`:469-483`).
- Auth Bearer → `user_id`, owner-only OW-1 (caller's own summary):
  FEEDBACK `:481-482`, INVENTORY `:818-819`, SECURITY_REVIEW `:643`.
- 200 bare `LearningSummary { styleScore*, breakdown*, streak*,
  recentSignals* }` — all four required (`*` per V1 `:334-335`):
  V1 `:428`, FEEDBACK `:313`, `:476-479`. Bare (not enveloped) per
  single-derived-value-object rule (PAGINATION `:440-444`,
  CONVENTIONS `:172-180`, `:220-221`). No pagination (PAGINATION
  `:152`: "none"); deterministic ordering n/a (single object).
- Errors FROZEN: `200; 401 AUTHENTICATION_ERROR; 429 RATE_LIMITED`
  (FEEDBACK `:483` fuller target; INVENTORY `—.` and RULES/V1
  `200`-only are abbreviations — same pattern as endpoint-17 I-3). No
  422 (no input), no 404 trigger (caller-scoped singleton, no
  id-addressed resource), no 409 (no key), no 503 listed. Wire errors
  `{error:{code,message,details?}}` + `X-Request-Id` (global
  conventions). Naturally idempotent, no key (FEEDBACK `:336`).
- Empty-state: UNRESOLVED (non-blocking for freeze, blocking for
  implementation). No #34 source selects `200+needs_data` vs `204`
  vs zero-valued object; INVENTORY errors blank; FEEDBACK says
  "Validation: none". Do not assume.
- Inner wire types for `breakdown`/`streak`/`recentSignals[]`,
  nullability beyond top-level `*`, and `N` for "last N": UNRESOLVED.
  CONTRACT_RULES §13 has no M10 sketch. Nothing invented here.

### B. Score (FROZEN + one resolved tension)

- Tension resolved authoritative-first: FEEDBACK §4.4 "derived 0–100
  int (60 base, +1/item ≤20, +2/saved ≤20)" vs DBR/HISTORY live
  formula vs TABLE "formula 60–100; range 0–100" vs FEEDBACK §5.3
  "accepted 0–100 progressive derivation" vs TodayLook `styleScore`.
  Resolution: the FORMULA is single and frozen —
  `60 + min(wardrobe_count,20) + min(saved_count*2,20)`, int,
  derived range 60–100 (DBR `:60-61`, HISTORY `:110`,
  FEEDBACK `:114-115`, APPEARANCE_API `:591-592`,
  `learning_service.dart:240-244`). "0–100" is the WIRE/COLUMN range
  (V1/FEEDBACK DTO type + BC-7 `CHECK(score BETWEEN 0 AND 100)` drift
  tolerance `:117`), not a competing formula. Rounding: integer by
  construction (counts only). Min 60 / max 100 behavior follows the
  clamps; column admits 0–100 regardless of drift.
- Inputs FROZEN: owned `wardrobe_items` count (+1 each, cap +20) +
  owned `saved_looks` count (+2 each, cap +20) + base 60. Style
  profile does NOT contribute; wear does NOT contribute (no `worn`
  signal, DEC-012 save≠wear); assistant/card feedback does NOT
  contribute to the number (evidence rows only); raw M11 reactions do
  NOT contribute (gated, aggregation-only when built). Current-state
  (recomputable cache), never stored as truth (DBR `:592-593`,
  `:102-103`); history lives in `style_score_records`.
- Never reuse the assistant-path `87` or any mock score (DEC-018
  prohibition restated).
- TodayLook `styleScore` linkage: UNRESOLVED (bounded). No source
  binds TodayLook `styleScore` (0–100 int, DEC-017/018) to the M10
  formula vs `style_score_records.score` vs an independent 0–100.
  Different DTO families; do not conflate at implementation without a
  follow-up decision.

### C. Breakdown (UNRESOLVED, blocking)

- FROZEN: concept only — "component contributions"
  (FEEDBACK `:315`) persisted as nullable `breakdown jsonb`
  ("Immutable `StyleScoreBreakdownItem` snapshot",
  TABLE `:334`). No field list, calculation, range, ordering, or
  empty behavior in any source. Marked UNRESOLVED rather than
  invented. Implementation must freeze the field set first
  (recommended: wardrobe-points vs saved-points contributions
  mirroring §B, but owner to confirm — not frozen here).

### D. Streak / C11 (FROZEN frame + UNRESOLVED rule)

- FROZEN: current streak is a derived cache recomputed from
  `activity_days` (HISTORY `:111`, DBR `:377-381`); table is immutable
  per-day history (`UNIQUE(user_id,day)`, `styled bool DEFAULT false`,
  nullable `summary jsonb`, `occurred_at`; TABLE `:353-380`);
  append-only INSERT/SELECT (PR-2/PR-5); `day`/`recorded_at` are
  calendar `date` (trend/query axis).
- UNRESOLVED (blocking, nothing silently inferred): what sets
  `styled=true` (any-signal vs narrower set; BC-60 punts
  daily-look↔styled coupling to domain; M9 "today active → emit
  signal" suggests event-driven but no UC writes `activity_days`);
  UTC vs user-local date; whether today counts; consecutive-day
  definition (gap tolerance, first-day value, missing-day reset);
  timezone handling; future-date handling. No source defines any of
  these.

### E. Recent signals / activity (FROZEN + UNRESOLVED)

- FROZEN: only persisted seeded rows can appear (5 codes today;
  §G); exposed as typed signal labels (E7) — evidence, never raw
  feedback text (FEEDBACK `:316-317`, `:478-479`, `:566`, SECURITY
  `:643`); owner-isolated (OW-1); `context` small optional, never a
  filter axis (TABLE `:228`); no FK to trigger — history survives
  deletion (BC-41, TABLE `:233-236`).
- UNRESOLVED: signal-type allow-list for the surface (all persisted
  vs subset); ordering (recommended [I]: `occurred_at` desc — not
  frozen); maximum count `N` (no number anywhere); empty behavior
  (see §A).

### F. History / snapshots (FROZEN + UNRESOLVED + DEFERRED)

- Writer FROZEN: M10 sole writer (PR-7, MODULE_MAP `:370-372`);
  others emit via signal port (BA-6). Retention FROZEN: append-only
  while account lives; cascade-erases on account delete (no orphaned
  rows). Uniqueness FROZEN: score — none beyond PK (multiple/day
  allowed, TABLE `:338-339`); activity — `UNIQUE(user_id,day)`
  (TABLE `:370-371`). Day semantics FROZEN: `recorded_at`/`day`
  calendar `date`, `occurred_at` instant. Current-vs-history FROZEN:
  current derived cache, tables are history (DBR `:592-593`).
- Cadence (when snapshots are written — per-signal, batch,
  deferred/aggregate P1 per MODULE_MAP `:368-369`): UNRESOLVED.
- Necessity: `activity_days` REQUIRED for streak (FROZEN
  dependency — streak has no other source); `style_score_records`
  DEFERRED for v1 current-score-only (history/trend only);
  `today_look_records` NOT required (FROZEN per DEC-017/018,
  conditional-gated TABLE `:382-387`). Tables alone do not unblock —
  streak rule (§D) and breakdown (§C) still required.

### G. Signal inputs (FROZEN map)

| Signal | Writer / path | M10 v1 input? | Status |
| --- | --- | --- | --- |
| `look_saved` | `SaveRecommendation` TRX-3 | YES (strongest personalization input) | FROZEN |
| `analysis_updated` | analysis runs | YES (history/recents) | FROZEN |
| `outfit_selected` | outfit runs | YES (history/recents) | FROZEN |
| `suggestion_opened` / `assistant_navigation` | `SubmitAssistantCardFeedback` append-only | YES (evidence/recents; never score math) | FROZEN |
| `item_added` / `style_updated` / `occasion_preferred` / `assistant_message` | doc-only (no backend rows; DEC-015 confirms no backend `occasion_preferred`) | NO until seeded | DEFERRED (gap) |
| wear (`worn`) | none exists | EXCLUDED (DEC-012) | FROZEN |
| `item_removed` / `item_updated` / Flutter-local names | on-device blob only | EXCLUDED | FROZEN |
| regenerate/no-save | no signal type exists | EXCLUDED | FROZEN |

Score math consumes COUNTS (wardrobe/saved), not signal rows
directly; signals feed history/recents/personalization. Never treat
every DB row as a score input.

### H. Privacy / ownership (FROZEN)

- Every signal/score/activity row belongs to one user (`user_id NOT
  NULL FK CASCADE`, BC-20/22/23); owner-only serve (OW-1,
  404-not-403 class rule); account delete cascade-erases all history
  (R3–R9, TRX-8, PR-10); no orphaned/kept signals.
- Derived summary from caller's own history + current state only;
  never another user's data, never raw `reason`/feedback text beyond
  the request echo (FEEDBACK §4.6–4.7). Wardrobe UUIDs/names,
  saved-look snapshots, card titles/IDs: NOT in v1 summary (no source
  puts them there; default omit per AI-0 honesty; revisit only with
  the §C breakdown decision). Labels bounded 1–200 (BC-12); no
  appearance/image/token logging.

### I. Transaction / read model (FROZEN)

- Hybrid: read-time derivation (current score/streak/summary) +
  snapshot-backed history (`style_score_records`/`activity_days`).
  GET writes nothing ("Side effects: none — a pure read",
  FEEDBACK `:486`; computation non-transactional per TRX
  `:230-234`). Single-row snapshot INSERTs are MVCC-atomic, no
  explicit multi-row unit (TRX `:204-218`); TRX-3/TRX-6 coupling
  rules for save/profile writes stand unchanged.
- Layering: `LearningSignalRepository` / `StyleScoreRepository` /
  `ActivityDayRepository` + record/derive/read use cases (MODULE_MAP
  `:359-366`); M10 sole writer, others via signal port. Current
  direct `insert_look_saved` calls are pre-M10 seams to route via M10
  at implementation (behavior-preserving).

### J. Flutter integration (FROZEN)

- Surfaces: INVENTORY actions (8,28 profile) name Profile/Home, but
  SCREEN_MAP defines no score/streak/summary binding (HOME-001/002,
  PROFILE-001..006 only) — binding UNRESOLVED; existing
  `StyleScoreCard`/`StyleStreakCard` mocks are presentation
  placeholders only. 65/35 card rule + tokens preserved; no new
  screens/routes in v1.
- Data layer (knowledge-precedent pattern): verbatim-wire DTO models,
  client (baseUrl/dev-token/12s/null-on-failure, 1 GET method),
  nullable-passthrough repository with NO mock merge. Backend-first
  truthful loading/error+retry/empty; offline/null = unavailable.
- Local math as truth REMOVED at implementation: `LearningService.
  styleScore`/signals stop being the displayed score (presentation
  fallback prohibited — no fake `87`, no mock merge). Keep as
  presentation-only: layout/animations; `preferredOccasions`
  write-through PATCH (not learning math); assistant offline local
  `recordSignal` as offline-queue display only.

### K. Cross-feature (FROZEN)

- HARD: M7 Saved Looks (saved count + `look_saved` TRX-3); Wardrobe
  items (wardrobe count). SOFT: Assistant Card Feedback (evidence
  signals → recents/personalization, never score); M9 Today's Look
  (via M7 saves only; "today active → emit signal" P1 idea has no UC
  and writes nothing today); M4/M14 personalization reads (consume,
  never write). DEFERRED: M11 `feedback_events` (gated; aggregation
  only when built); Wear Intelligence (no signal, save≠wear); M8
  Events (R36 add-only codes, no signal); M13 engine (shared DTO
  mapping only); `today_look_records`/weather/enriched rendering.

### L. Classification register

- FROZEN: §A route/method/auth/bare/no-pagination/naturally-
  idempotent/200-401-429; §B formula/inputs/range/current-cache/87-
  ban; §E–I privacy/ownership/pure-read/retention/uniqueness/day-
  semantics/signal-map-allow-list/wear-exclusion; §J no-fake-score +
  data-layer pattern; §K hard/soft/deferred split;
  `today_look_records` not required.
- INFERENCE (labeled, not frozen): recents `occurred_at`-desc
  recommendation; breakdown mirroring score terms (proposal only).
- UNRESOLVED (blocking implementation): empty-state selection; inner
  DTO types; breakdown field set; full C11 streak rule; recents
  allow-list/ordering/N; snapshot cadence; Profile/Home binding;
  TodayLook-`styleScore` linkage.
- DEFERRED: `style_score_records` history/trend; unseeded 4 signal
  codes; M11/wear/M8-signal/M13/enrichment/weather.

### N. Readiness: NEEDS FOUNDATION

- Dependency map: M2 user_state ✓ · M3 wardrobe (counts) ✓ ·
  M5 vocab (separate, no dep) · M6 engine (rules only) · M7 saves +
  signals ✓ · M8 (none) · M9 (via M7 only) · M11 (deferred) · M13
  (not required) · wear (excluded) · history tables ✗ missing.
- Sequence: 1) freeze §L UNRESOLVED (streak rule, breakdown fields,
  inner DTO + N/ordering, empty-state, binding) → 2) M10-A foundation
  (`style_score_records` + `activity_days` models/migration/indexes/
  ports/repos + signal-port routing) → 3) M10-B summary GET (derive
  score/streak/recents + mapping + errors) → 4) Flutter data layer +
  backend-first surfaces (local math demoted) → 5) history/trend
  (deferred `style_score_records` reads).
- Foundation required: two P1 tables + M10 use cases + the §L
  decisions. No implementation without them (all-four-required
  contract cannot be honestly served from counts alone).
- Future test obligations (none written): auth/isolation/empty-user/
  zero-counts (60 floor)/cap behavior (20/20)/score determinism/
  breakdown-shape/recents ordering+N/typed-labels-only (no raw
  text)/streak sequence incl. gaps+today+future-dates/UTC-vs-local/
  cross-user isolation/no-write-on-GET/cascade-erasure/Flutter
  models/client/repo/offline/UUID-safety/no-mock-merge/no-fake-87.

---

## DEC-020 — M10 Learning Summary Remaining Decisions Final Resolution (STEP 19.12)

Status: Accepted

Resolves the DEC-019 blocking register (A–H) from authoritative sources
only, with INFERENCE explicitly labeled where multi-source derivation
permits implementation without invention. Specification/decision work: no
code, no migration, no routes/schemas/repos/use-cases/models, no Flutter
production change, no tests. DEC-009–019 untouched (DEC-019 §L register
is closed by this entry, not edited).

### A. Empty-state contract (INFERENCE selection + FROZEN bans)

- Selection INFERENCE: a user with zero wardrobe / zero saves / zero
  signals (or any combination) receives `200` with the zero-valued
  `LearningSummary`: `styleScore 60`, zero-contribution breakdown (per
  §B), `streak 0`, `recentSignals []`. Basis: all four keys are
  required `*` (V1 `:428`, FEEDBACK `:313` — an empty body would violate
  the shape); GET is a pure read with no 404 trigger named in any of the
  three contract rows (INVENTORY `:822-824` blank errors, RULES `:507`
  `200`-only, FEEDBACK `:483` `200;401;429`); the frozen formula is total
  over counts, so every input combination has a defined number (§A4
  below). 204 rejected [I]: bodiless success contradicts the
  four-required-keys shape plus the V1/FEEDBACK 200 rows. 404-for-empty
  rejected [I]: caller-scoped singleton, no id-addressed resource (same
  coherence reading as DEC-019 §A). No new wire field is added.
- FROZEN: `styleScore` is legitimately `60` with zero inputs
  (`60+0+0` arithmetic from the frozen formula — DBR `:60`,
  HISTORY `:110`, APPEARANCE_API `:591-592`, FEEDBACK `:114-115`).
- FROZEN: no `needsData`/`needs_data` field is emitted (wire invention;
  the generic `200+needs_data/204 per use case` rule in CONTRACT_RULES
  `:298-302`, CONVENTIONS `:138-141`, ERROR_CONTRACT `:132-134` never
  names #34 — verified: only UC-14/UC-28 are named; `needsData`
  camelCase has zero docs hits; zero `204` hits near any #34
  definition). Combinations behave identically: signals never enter
  score math (§B), so wardrobe×saves counts alone fix the number.

### B. Breakdown DTO + calculation (content FROZEN/INFERENCE; names UNRESOLVED)

- Formula restated unchanged (DEC-019 §B): total `= 60 +
  min(wardrobe_count,20) + min(saved_count*2,20)`.
- Content FROZEN: breakdown decomposes the total into exactly its
  "component contributions" (FEEDBACK `:315`): fixed base `60` +
  `wardrobePoints = min(wardrobe_count,20)` (cap +20) + `savedPoints =
  min(saved_count*2,20)` (cap +20). Total included as the identity
  `total == styleScore` (arithmetic fact, not a second computation).
  Ordering INFERENCE: base → wardrobe → saved (formula order).
  Labels server-owned INFERENCE: every persisted label is server-set
  (save title, card `cardTitle ?? cardId ?? interactionType`,
  analysis run labels — writers own the strings; no client free text
  reaches the summary). Empty behavior INFERENCE: zero inputs →
  zero contributions with `total 60` (follows §A).
- UNRESOLVED (blocking, per the no-invention rule for wire fields):
  exact wire field names and object-vs-array framing. No source defines
  them (exhaustive search: only the concept phrase, nullable
  `breakdown jsonb` immutable snapshot in TABLE `:334`, and the banned
  UI-only mock categories Fit/Color/Occasion/Creativity in
  DATA_MODEL_INVENTORY `:304-305`, which contradict the formula terms
  and must NOT be reused). Owner one-liner required: confirm names (and
  framing) satisfying the content constraints above, or supply an
  alternative. Nothing is invented here.

### C. Inner DTO types (FROZEN + INFERENCE)

| Field | Type | Req | Meaning | Source | Persisted or derived |
| --- | --- | --- | --- | --- | --- |
| `styleScore` | int 0–100 scale, 60–100 emitted | * | progressive derived score | FEEDBACK `:314`, APPEARANCE_API `:580-582, :591-593` | derived cache (counts); history column `style_score_records.score` DEFERRED (§F) | FROZEN |
| `breakdown` | content per §B (names pending) | * | component contributions reproducing the total | FEEDBACK `:315`, TABLE `:334` | derived per request; snapshot jsonb only when history lands | content FROZEN/INFERENCE, names UNRESOLVED |
| `streak` | int ≥ 0, current consecutive styled days | * | E9-derived current streak (§D) | FEEDBACK `:315` "streak: E9 activity days", HISTORY `:111` | derived per request from `activity_days`; richer timeline fields DEFERRED (additive later) | INFERENCE (minimal; UI-only `StyleStreakData` shape explicitly NOT adopted) |
| `recentSignals` | string[] (signal `label` texts, ≤200 chars each) | * | last N typed-signal labels as evidence | FEEDBACK `:316-317`, `:478-479`, `:566`, SECURITY `:643` | derived per request from `learning_signals`; type/context/occurredAt NOT exposed (§E) | INFERENCE (grammar + label column BC-12 + privacy rules; object-shape rejected as invention) |

- Never confused (FROZEN restatement): not outfit `matchScore` (0–1 /
  0–100 generation quality), not wear aggregates, not
  `feedback_events` (gated M11), not TodayLook fields (§H).

### D. C11 streak rule (fully frozen as INFERENCE set D1–D10)

1. Trigger INFERENCE: ANY persisted `learning_signals` row for the
   caller marks its day styled. Allow-list = all rows for the user (5
   seeded codes today; future seeded codes included automatically).
   Basis: E9 "derived from activity/signals" states the set generically
   (HISTORY `:87`, MVP_SCOPE `:86`, MODULE_MAP `:353-356`); no source
   narrows it, and narrowing would be the invention; the lone
   saves-only line (GROOMING blueprint `:562`) is non-normative prose
   and loses authoritative-first to the DB/API generics (19.7 ranking
   precedent). Excluded: wear (no signal exists, DEC-012), Flutter-local
   names (no server rows, FK `RESTRICT`), doc-only 4 codes until seeded
   (cannot occur — `models.py:216` + FK).
2. Day datum INFERENCE: server-UTC calendar date of the signal's
   `occurred_at` (server `now()` default — all three writers omit the
   column: `repositories.py:418-441`, `models.py:216`). Basis: UTC-Z
   wire convention (CONTRACT_RULES `:143`), DEC-018 server-UTC-today
   precedent (labeled [I] from M8 E-1), wear UTC normalization; no
   user-timezone source exists anywhere.
3. Today counts INFERENCE (excluding an unfinished today would be the
   invented restriction; "current" semantics).
4. Consecutive INFERENCE: calendar `day` difference exactly 1.
5. Missing day INFERENCE: breaks the run (no grace/pausing source).
6. Anchor + examples INFERENCE: anchor = today if styled else
   yesterday; streak = run length back from anchor over styled days;
   unstyled anchor → 0. `none → 0`; `one active day → 1`;
   `yesterday-only → 1`; `today-only → 1`; `gap of ≥1 day → trailing
   run from anchor` (e.g. styled Mon,Tue,Fri, today Fri → 1; today Sat
   unstyled → anchor Fri → 1).
7. Future rows INFERENCE: `day > server-UTC today` rows are ignored by
   derivation (no CHECK forbids storing; writers store server now so
   they should not occur; wear future→422 analogy only).
8. Derivation INFERENCE: select caller's `styled=true` days with `day ≤
   today`, order `day` desc, walk from anchor while adjacent. Read-time,
   GET writes nothing (FEEDBACK `:486`, TRX §5).
9. Response field: `streak` int per §C.
10. First styled day → 1 (run length 1, follows rule 6).

### E. Recent signals (INFERENCE set)

- Allow-list INFERENCE: every persisted caller row (all 5 codes today;
  no source excludes any persisted type — exclusion would be
  invention). Raw `reason`/feedback text never leaks (FROZEN:
  FEEDBACK `:316-317, :478-479, :566`, SECURITY `:363, :643`).
- Ordering INFERENCE: `occurred_at` desc, `id` desc tiebreak
  (saved-looks newest-first `id`-desc precedent, DEC-013; wear
  `worn_at`-desc/`id`-asc pattern). "Last N" implies recency; columns
  unstated nowhere else.
- Maximum N INFERENCE: server default `20` (list `page_size` default
  convention — CONVENTIONS `:102`, RULES C-11, PAGINATION `:169`;
  #34 itself takes no pagination params per PAGINATION `:152, :442`).
  Fewer rows → fewer entries, never padded. FROZEN finding: no
  authoritative N exists (verified zero-number search).
- Representation INFERENCE: `string[]` of `label` texts (§C); `context`
  never exposed (AI-0 honesty + privacy minimalism — contexts carry
  internal `look_id`/`run_id` linkage; TABLE `:228` bounds it only as
  "never a filter axis"). Empty INFERENCE: `[]`.

### F. History snapshot cadence (INFERENCE + FROZEN)

- `activity_days` write INFERENCE: synchronous per-qualifying-write
  daily upsert riding the SAME commit as the signal write
  (`INSERT … ON CONFLICT (user_id,day) DO UPDATE styled=true`;
  `summary` stays NULL in v1 — no aggregate content defined, honesty).
  Basis: `UNIQUE(user_id,day)` (BC-4) forces daily granularity;
  single-row atomicity (TRX `:204-208`); read-freshness for GET (the
  "deferred/aggregate" phrase in MODULE_MAP `:368-369` attaches to
  score recomputation, not streak); same-commit correctness (a
  sequential second unit after TRX-3 could lose the day on failure
  with no replay path — keyed-save replay returns the original
  without rewriting). Analysis dual-signal commits upsert once.
- FROZEN finding: NO retrospective backfill (no source requires it;
  none is silently created). Consequence: streak accrues prospectively
  from M10-A deploy; past signals remain visible via recents only.
- FROZEN: v1 summary does NOT require `style_score_records` reads —
  current score is a recomputable cache (HISTORY `:108-120, :186-192`,
  DBR `:60-61, :102-103, :592`, APPEARANCE_API `:591-593`, TABLE
  `:320-324`).

### G. Profile / Home binding (INFERENCE + FROZEN)

- INFERENCE: BOTH. Home glance = score + streak via the existing
  `StyleScoreCard`/`StyleStreakCard` (presentation placeholders become
  backend-fed); Profile detail = score + streak + recents (breakdown
  rendering follows the §B one-liner). Basis: INVENTORY `(8,28
  profile)` + FEEDBACK `:487-489` profile screens + TABLE `:320-323`
  "Home trend and Profile history" + MVP_SCOPE `:86` "home + profile
  cards" + SCREEN_DATA_INVENTORY/FEATURE_DATA_MATRIX mock mounts.
- FROZEN: no new screen/route (DEC-007; no source requires one;
  SCREEN_MAP IDs are doc-only and map to existing
  `home`/`daily-outfit`/`profile/*` routes). Score + streak display on
  both; recents on Profile; truthful loading/error+retry/empty and
  offline-unavailable with no fake scores (conventions + 87 ban).

### H. TodayLook `styleScore` linkage (FROZEN separation)

- FROZEN: M10 `styleScore`, `style_score_records.score`, TodayLook
  `styleScore`, and `OutfitRecommendation.matchScore` are separate DTO
  families — no source connects them (DAILY `:278-282`, REC_API
  `:282, :300-306, :446`, V1 `:424-428` define shapes only; DEC-017-E
  and DEC-018-C12 leave the computation source-open with the 87 ban).
  TodayLook MUST NOT depend on M10 (its DEC-017/018 derivation inputs
  are UserState + wardrobe + event + weather hint; M9 is READY on that
  basis). Any future unification is DEFERRED.

### I. M10-A foundation (REQUIRED vs DEFERRED)

- REQUIRED for v1: `activity_days` migration (table + `UNIQUE
  (user_id,day)` BC-4 + `(user_id,day)` index A8) / model / repo
  (`ActivityDayRepository`); M10 use cases (derive-streak-per-§D,
  get-summary-per-§§A–C,E; record path stays the existing writers);
  reuse of the existing `LearningSignalRepository` (no change);
  per-write upsert wiring preserving TRX-3/TRX-6/single-commit
  boundaries, payloads, error codes, and idempotency (keyed-save
  replay, card-feedback append-only). No new seeds (5 codes suffice;
  4 gap codes NOT required). No writer behavior change (route-via-M10
  only if byte-identical, else leave direct writes).
- DEFERRED: `style_score_records` migration/model/repo + trend reads;
  backfill (none); `today_look_records` (NOT required, restated);
  unseeded signal codes; M11/wear/M8-signal/M13/weather/enrichment.

### J. Classification register + anti-invention statement

- FROZEN: §A 60-floor + no-`needs_data`-field; §B formula/content/total
  identity; §C `styleScore` + confusion bans; §E raw-text ban; §F
  no-backfill + score-history deferral; §G no-new-screen; §H family
  separation + TodayLook independence; §I required/deferred split.
- INFERENCE (explicitly labeled above, implementable as frozen): §A
  zero-object selection + 204/404-for-empty rejection; §B ordering +
  server-labels + zero-breakdown; §C `streak` int + `recentSignals`
  string[]; §D full C11 (D1–D10); §E allow-list/order/N/empty/context
  omission; §F upsert cadence + NULL summary; §G both-surface binding.
- UNRESOLVED (sole blocker): §B wire field names + object/array
  framing — the owner one-liner. Nothing else remains UNRESOLVED.
- DEFERRED: score history/trend, richer streak fields (additive),
  recents element enrichment (additive), gap signal codes, M11, wear,
  M8-signal, M13, weather.
- Unresolved items must not be silently invented at implementation:
  the §B names ship only via the one-liner; INFERENCE items ship as
  specified above (owner override before M10-B adopts it, else
  implement verbatim).

### K. Readiness: NEEDS FOUNDATION

- One wire one-liner (§B names/framing) + M10-A tables/use-cases (§I).
  Nothing else blocks: score math, streak rule, recents, cadence,
  binding, linkage, and empty-state are all implementable above.
- Implementation sequence (after the one-liner): 1) M10-A foundation
  (migration/model/repo/use-cases + upsert wiring + tests) → 2) M10-B
  backend `GET /v1/learning/summary` (derive + mapping + 200/401/429 +
  tests) → 3) Flutter data layer (DTO/client/repo per knowledge
  precedent + tests) → 4) Home + Profile backend-first binding (local
  math demoted, no fake scores + tests) → 5) cross-layer regression
  (lifecycle + isolation + no-write-on-GET + cascade-erasure).

---

## DEC-021 — M10 Learning Summary Breakdown Wire Contract Owner Decision (STEP 19.13)

Status: Accepted

Closes the sole DEC-020 blocker (§B wire names/framing) by explicit owner
decision. Decision/specification only: no code, no migration, no
routes/schemas/repos/use-cases/models, no Flutter production change, no
tests. DEC-009–020 unchanged.

- **Source re-check (FROZEN finding).** Authoritative sources still do
  not define breakdown wire names/framing (verified this step:
  docs-wide zero hits for `wardrobePoints`/`savedPoints`/breakdown
  object; API docs carry only the field name `breakdown` plus
  "component contributions" — FEEDBACK_LEARNING_API `:315`). The
  contract below is therefore an owner decision, not a source
  deduction. Calculation/content is unchanged from DEC-019 §B / DEC-020
  §B (base 60, wardrobePoints cap +20, savedPoints cap +20, formula
  order base → wardrobe → saved). Old Flutter mock categories (Fit,
  Color, Occasion, Creativity) remain banned; no additional dimensions.
- **Breakdown wire contract (FROZEN).** Framing: object. Exact JSON,
  camelCase field names verbatim, no additional fields in M10 v1:
  `breakdown { base: int, wardrobePoints: int, savedPoints: int, total:
  int }` with `base = 60`, `wardrobePoints = 0..20`, `savedPoints =
  0..20`, `total = 60..100`, and the invariant `total == styleScore`
  (base + wardrobePoints + savedPoints). Zero-input state:
  `{base: 60, wardrobePoints: 0, savedPoints: 0, total: 60}` (follows
  DEC-020 §A). Caps behavior follows the frozen formula
  (`min(wardrobe_count,20)`, `min(saved_count*2,20)`).
- **Readiness: READY FOR IMPLEMENTATION.** No UNRESOLVED item remains;
  DEC-020 INFERENCE items ship verbatim (owner override only before
  M10-B adopts them). First batch is still foundation: 1) M10-A
  `activity_days` foundation + signal-write upsert wiring → 2) M10-B
  `GET /v1/learning/summary` backend → 3) Flutter data layer → 4) Home
  + Profile backend-first binding → 5) cross-layer regression.

---

## DEC-GUEST-01 � Guest Access to AI Stylist Tab

Status: Accepted (owner-directed, 2026-09-23)

Users who choose Continue Without Account reach the AI Stylist tab (/stylist exactly) as explicit guests without a session token. The guard exception is scoped to that one tab: all other shell branches and every nested /stylist/* action still redirect unauthenticated users to /entry. Guest capture stays on the public onboarding chain (iAnalysis ? YourAnalysisScreen); the real analysis pipeline (hairstyleProcessing ? backend) remains authenticated-only. No token is minted for guests and no backend auth is bypassed � API clients keep resolving tokens through AuthSession and 401 honestly.

---

## DEC-022 - Inline Analysis Execution (ratified implementation)

Status: Accepted (audit-recorded, 2026-10-04)

All analysis runs execute inline and synchronous in the request thread.
`POST /v1/analysis/*` returns HTTP 202 as a status code only; vision,
engine, and run completion finish before the response. There is no
`infrastructure/jobs.py`, no queue, no worker, no resume/sweeper/cancel.
The async 202+poll design in `BACKGROUND_JOB_ARCHITECTURE.md` sections
4-6 is deferred, not implemented. A crash between run create and complete
leaves `pending` forever (pre-production follow-up, not a redesign
trigger).


---

## DEC-023 - Discovery Canonical Product Identity (D4)

Status: Accepted (D4 implementation, 2026-10-10)

Canonical Discovery identity is conservative and deterministic; a wrong merge
is treated as worse than a duplicate. Resolution order: (1)
`exact_source_identity` - the unique `product_source_map (source,
source_product_id)` map always wins; (2) `verified_cross_source` - a listing
carrying a valid GTIN/EAN/UPC (check digit verified) that another source's
product already carries is attached as an additional source mapping, without
overwriting the owning listing's canonical fields; (3) `possible_match` - same
normalized brand + category but no GTIN: records stay separate and the
candidate is reported (not persisted); (4) `no_match` - new product. Products
are never merged on similar titles or categories, and manufacturer ids are
never used alone. No external entity-resolution service or LLM is involved.
Valid stable identifiers live in `products.attributes.identifiers`; no schema
change is made in D4. A persisted possible-match table and a uniqueness
enforcement for the JSONB identifier are deferred until review tooling needs
them.

---

## DEC-024 - Discovery Product Observation History (D5)

Status: Accepted (D5 implementation, 2026-10-10)

Discovery keeps an append-only `product_observations` history rather than only
the latest product state. Each successfully normalized listing is recorded once
in the same transaction as the product/source-mapping write, capturing only the
metrics the pipeline actually has (price/currency/availability; NULL when
unprovided, never zero). `observed_at` is collection time and `source_timestamp`
is the source's own publication/update time — the two are distinct and neither
is invented. Idempotency: `raw_source_record_id` is unique, and the raw layer
already dedups `(source, payload_hash)`, so reprocessing or repeating an
identical collection run never duplicates an observation; a changed payload
records a new observation even when canonical identity is unchanged. Provenance
(run + raw record) uses SET NULL so history outlives operational cleanup; no
cleanup/deletion is implemented and raw records are preserved. GTIN-uniqueness
enforcement and a persisted possible-match (candidate) table remain deferred:
collection is single-writer/sequential and a unique JSONB-expression index
without conflict handling would turn a benign duplicate into a hard failure.

---

## DEC-025 - Trend Intelligence Engine reads observation history (D6)

Status: Accepted (D6 implementation, 2026-10-10)

The D6 engine computes trend **candidates** on demand from the D5
`product_observations` history via a pure, deterministic function; it persists
nothing. No `trend_candidates` table or migration is added: there is no
scheduler/recompute owner and M14 is stateless, so a persisted candidate set
would be stale by construction. Candidates are typed and carry a full signal
audit trail. Signals are labelled `direct_demand`, `supporting` or
`catalog_operational`; catalog/operational facts are never presented as
consumer demand. Because no authorized source provides a direct demand signal,
the engine returns a typed `insufficient_evidence` demand outcome instead of
fabricating a rising trend. Confidence (data quality) and strength (catalog
growth) are separate; the confidence weights are documented heuristics, not
empirically validated. Growth compares **distinct products** across two
equal-length window halves (never raw row counts, so repeated identical
observations cannot inflate growth), and zero baselines/divide-by-zero are
guarded. Fixture-origin evidence is identified and blocks publication, and the
FFO-shaped projection is emitted only for publishable candidates with
`source_type=INFERRED`. No API endpoint, no provider, no Qwen/MediaPipe/LLM, no
Flutter change.

---

## DEC-026 - Read-only trend analysis API + FFO schema validation (D7)

Status: Accepted (D7 implementation, 2026-10-10)

D7 exposes the D6 engine through a read-only, authenticated
`GET /v1/trends/analysis` on a new `/v1/trends` prefix (distinct from M14's
`/v1/trending`, whose `/{trend_id}` catch-all would shadow a nested path). It
adds no migration and no `trend_candidates` table: the response is computed on
demand from `product_observations` through the existing `AnalyzeTrends` service
and `TrendRepositorySQL`. The window is caller-supplied or a documented default
of the last 30 days, capped at 90 days; reversed, partial, non-timezone-aware
or oversized windows return truthful `422`s. The response keeps catalog
activity and consumer demand explicitly separate (`evidenceType`,
`catalogActivityStatus`, `directDemandAvailable`, `demandTrendStatus`), returns
an empty `publishedCandidates` collection with a typed `insufficient_evidence`
status, never publishes fixture-derived candidates, keeps missing metrics null,
and excludes internal ids/raw payloads.

The D6 `to_ffo_trend()` projection is now validated against the authoritative
`trend.schema.json`/`trend_signal.schema.json` with `jsonschema` (Draft
2020-12) — the deeper-checks consumer `app/data/ffo/corpus.py` anticipated. The
endpoint is fail-closed: a projection that fails schema validation is withheld
from `publishedCandidates` with an explicit reason. `jsonschema==4.26.0` is added
to `requirements-prod.txt` (a real runtime dependency, not a local-only
install). The only D6 change is additive coverage counters (`observation_count`,
`source_coverage`) on `TrendAnalysis`; formulas and thresholds are unchanged, and
publication thresholds are not lowered to manufacture results. No provider is
configured or called in D7.

---

## DEC-027 - Search-interest observations get their own table and foundation (D9B)

Status: Accepted (D9B implementation, 2026-10-10)

A search-interest observation is a concept-level **relative** signal (a query or
topic over a geography and an aggregation period), not a product listing.
Migration `0028_search_interest_observations.py` (head `0028`, down `0027`)
therefore adds a **separate** `search_interest_observations` table rather than
forcing search interest into `products`, `product_source_map` or
`product_observations` (`product_observations.product_id` is NOT NULL and carries
price/currency/availability — semantically wrong for a concept signal).

The table is append-only and stores, per observation: `source`, `metric`
(fixed `search_interest`), `query_kind`/`query_key`/`query_display`,
`geo_scope`/`geo_scope_type`, `aggregation_interval`, `period_start`/`period_end`,
`value` (NULL unless `value_status='present'`), `value_scale`, `is_relative`
(always true), `value_status` (present/missing/suppressed/invalid),
`source_timestamp` (provider time) distinct from `observed_at` (collection
time), `query_config_version`, `synthetic`, `payload_hash`, plus
`collection_run_id`/`raw_source_record_id` provenance (SET NULL). A unique
raw-record index and a unique natural key make repeated collection idempotent;
CHECK constraints enforce the metric/enums, value↔status consistency,
`period_end > period_start`, and `is_relative`.

The contract-independent foundation is implemented offline and provider-neutral:
a pure `normalize_search_interest()` boundary (mirrors `normalize_product`), a
typed `SearchInterestObservation`, a dedicated `SearchInterestRepository` port +
SQL adapter, and a `CollectSearchInterest` workflow that reuses the existing
run + verbatim `raw_source_records` bookkeeping and sanitized error handling (no
duplicate collection/error framework). A strictly synthetic adapter
(`synthetic_search_interest`; every record `synthetic: true`) exercises it, and
missing/suppressed values never become zero. D6/D7 are unchanged:
`DEMAND_SIGNAL_AVAILABLE` stays `False`, catalog activity and search interest
remain distinct, and `publishedCandidates` stays empty without qualifying real
demand evidence. The Google Trends adapter, authentication, and any live call
remain gated (D9C) on alpha access, the verified API contract, and confirmed
storage/display terms; `google_trends` stays out of the source registry.

## DEC-028 - Assistant image chat gets its own multipart endpoint (chat-with-image)

Status: Accepted (owner-approved option A, 2026-10-11)

`POST /v1/assistant/chat` is text-only (role/content turns + wardrobe/face
snapshot) and its engine has no vision, so sending an image placeholder there
would be fake analysis. Image-aware chat therefore lives at a **separate**
`POST /v1/assistant/chat-with-image` multipart endpoint (image bytes +
question + history + user snapshot) rather than extending the frozen chat
contract: the actual bytes run through the shared garment vision adapter
(same as the garment passes), matching uses only the caller-supplied wardrobe
snapshot, and the reply is the existing typed `AssistantReply` (observation
card + real-item match cards, no scores). Stateless and unauthenticated like
the ephemeral passes (per-IP rate limit, zero DB rows); bytes are hashed and
discarded, never persisted or logged. Follow-ups reuse plain chat (the
observation text rides in history), so the image is never re-uploaded.

---

## DEC-029 — GDELT DOC 2.0 API Rate-Limit Compliance (D9C.1)

Status: Accepted (D9C.1 implementation, 2026-10-13)

During the controlled live validation exercise (Task D9C, executed 2026-10-13),
the live GDELT DOC 2.0 API rejected requests spaced at the previously assumed
1.5-second pacing interval with HTTP 429 and an explicit text body:
`Please limit requests to one every 5 seconds or contact kalev.leetaru5@gmail.com`.
The live HTTP 429 response did not supply a standard `Retry-After` HTTP header,
and the adapter's previous default backoff base of 0.5s (yielding 0.5s, 1.0s,
and 2.0s retries) was exhausted before the provider's rate-limit window cleared.

To align with observed upstream provider behavior while maintaining strict
fail-closed operation:

1. **Request Pacing (5.5s minimum interval)**:
   - `DEFAULT_PACE_INTERVAL_S` is set to 5.5 seconds (the observed 5.0-second
     provider policy plus a 0.5-second safety margin to account for transport
     jitter and clock skew).
   - Minimum interval pacing is strictly enforced across all outbound requests,
     including initial queries, adaptive recursive time slices, and retries.
   - Retries cannot bypass request pacing.

2. **Exponential Backoff Base (5.0s base, 5s/10s/20s nominal delays)**:
   - `DEFAULT_BACKOFF_BASE_S` is set to 5.0 seconds, yielding nominal backoff
     delays of 5.0s, 10.0s, and 20.0s for retry attempts 0, 1, and 2 before any
     applicable pacing requirement.
   - Retries remain strictly bounded by `DEFAULT_MAX_RETRIES = 3` (4 total
     attempts). Collection never loops indefinitely on HTTP 429.

3. **Retry-After Header Handling with Configured Fallback**:
   - The adapter continues to inspect and honor valid numeric `Retry-After`
     headers when provided by the server.
   - If `Retry-After` is absent or invalid (e.g. non-numeric, negative, or
     non-finite), the adapter uses the configured exponential backoff fallback.

4. **Cooperative Deadline Preservation**:
   - Both request pacing and retry backoff respect the cooperative deadline.
     If a deadline would be exceeded during pacing or backoff, a typed
     `SourceDeadlineError` is raised immediately to prevent blocking.

5. **Shared-IP and Multi-Worker Limitations**:
   - Pacing is enforced locally in memory per adapter instance. In a distributed
     or multi-worker deployment where multiple processes or containers share a
     single egress public IP (e.g. behind NAT or corporate gateways), local
     in-process pacing cannot coordinate across workers.
   - No distributed locking (e.g. Redis) is introduced without separate review.
     If multiple instances share an IP and call GDELT concurrently, upstream
     rate limits may be triggered.
   - If rate limits or retry limits are exhausted, the workflow fails closed:
     no partial aggregates are published, no incomplete observations are
     persisted, and the run is recorded as failed with sanitized error summaries.

6. **Non-Guarantee & Future Availability Disclaimer**:
   - These configurations reflect empirical provider behavior observed during
     the 2026-10-13 validation exercise. They are not a guarantee of future
     availability, upstream service stability, or exemption from provider-side
     rate limiting, burst throttling, or IP reputation policies.

---

## DEC-030 — Local Ollama Reasoning Model Qualification & Incompatibility Finding (F13)

Status: Accepted (F13 Diagnosis, 2026-10-13)

During Task F13 diagnosis of live reasoning failures reported with `qwen3-vl:4b-instruct`,
empirical testing established that `qwen3-vl:4b-instruct` cannot reliably satisfy
Fansivibe's FFO reasoning contract and local deployment requirements:

1. **Abstention Contract Incompatibility**:
   - When evaluating unsupported, comparative, insufficient-evidence, or contested queries
     (e.g., `cmp-cotton-linen`, `ins-kimono-sizing`, `uns-sneaker-prices`), `qwen3-vl:4b-instruct`
     produces structurally valid JSON with `unsupported: true` or empty conclusions, but
     systematically returns an empty string for the answer field (`"answer": ""`).
   - Fansivibe Contract v2.0 (`app/domain/services/ffo_reasoning.py:validate_output`) strictly
     mandates a non-empty `answer` string across all outcomes, including abstentions.
   - Injecting synthetic fallback text or treating empty output as success is explicitly prohibited
     as answer fabrication.

2. **Resource Exhaustion on 6 GB Edge Hardware**:
   - `qwen3-vl:4b-instruct` (4.4B parameters, ~5.7 GB active allocation) induces Linux systemd
     OOM-killer events (`oom-kill`) during sustained benchmark execution on 6 GB GPU hardware
     (NVIDIA RTX 3050 Laptop GPU).

3. **Model Qualification Policy**:
   - `qwen3-vl:4b-instruct` is declared **incompatible** with Fansivibe FFO fashion reasoning.
   - `qwen2.5vl:3b` remains the frozen, verified local Ollama reasoning model (Phase 3AG/3AH/3AN).
   - In accordance with the FFO contract integrity rule, validation assertions must never be
     weakened to accommodate model deficiencies.

---

## DEC-031 — Module 3 hybrid knowledge ownership (K1)

Status: Accepted (K1 scope, 2026-12-04)

FFO owns curated fashion concepts, canonical terminology, relationships and evidence. Specialized operational catalogs retain stable identifiers, feature payloads and supported metadata. They may reference FFO concepts without changing an existing look code. Active lists and historical exact lookup retain distinct eligibility rules for deprecated looks.

Module 2 owns personal information and its evidence. Product, Wardrobe and saved-look owners retain operational facts and customer records. Trend observations and publication history retain their specialized lifecycle. Module 4 owns personalized evaluation, ranking and explanations using those inputs. Appearance journeys stay within the existing AI Stylist feature structure.

The [K1 architecture record](docs/backend/KNOWLEDGE_ARCHITECTURE.md#module-3-k1--hybrid-knowledge-ownership) defines subject authority and current access contracts. Schema, normalization, evidence, publication and consumer changes belong to later packages. K1 records the decision through documentation and preserves current runtime wiring.

---

## DEC-032 — Published-only customer reasoning evidence (K5)

Status: Accepted (K5 scope, 2026-12-04)

New customer reasoning evidence is limited to published documents. Draft, reviewed and deprecated documents remain available to existing internal inspection. Historical operational look references and public reasoning revision pins retain their existing semantics. Legacy published records remain eligible without claim annotations. Insufficient published evidence produces the existing insufficient-evidence response.

The [K5 lifecycle record](docs/backend/KNOWLEDGE_ARCHITECTURE.md#module-3-k5--publication-and-lifecycle) defines the versioned internal content identity and the research-to-publication gates. Older claim reviews are detectable; this decision introduces no automatic status transition or blanket stale-review exclusion.

---

## DEC-033 — Explicit unknown FFO draft provenance confidence (K6.2-R1)

Status: Accepted for draft knowledge (2026-12-04)

The FFO knowledge-document envelope requires `provenance.confidence`. Explicit null means numerical provenance confidence is unassessed and is valid only in draft status. All other statuses require a number in the existing range of zero through one. A null-confidence draft remains valid for corpus inspection and is excluded from ranked evidence and semantic embedding. Numeric records retain their existing retrieval behavior. DEC-032 continues to govern customer eligibility. Any broader publication policy requires a separate decision.

---

## DEC-034 — Fixture-only qualitative rule publication compatibility (K6.3B)

Status: Accepted for the compatibility pilot (2026-12-04)

The shared envelope can represent null-confidence rules through the existing lifecycle. For ranked evidence, the pilot requires published status, supported essential claims, current K4 reviews, a content-bound usage assessment and a separate release authorization. These decisions enter through an explicitly injected fixture map. No persistent or production approval source is authorized. DEC-032 continues to govern customer eligibility, and DEC-033 remains the baseline outside this rule-only fixture path. All actual K6 records remain draft. Persistent approval metadata and real publication require separate approval.

---

## DEC-035 — Hybrid hairstyle visual reference strategy (K7.V2B)

Status: Accepted for visual dataset planning (2026-12-04).

Use appropriately authorized professional photographs wherever available and original salon photography where practical. Reference-guided AI illustrations may supplement the dataset where appropriate, with explicit synthetic provenance and separate consistency review. Source access, professional guidance and model output convey no photo reuse permission. An actual release requires documented source and subject permissions, qualified review and authorization for the intended use. Any training use requires separate authorization.

Use matched front, subject-left, subject-right and rear views. The first experiment covers one textured-quiff instance and four views. The seven-profile pilot targets 28 views, and initial catalog planning targets 100 named entries and 400 view slots. Use 150 KB average optimized size and proposed 1024 × 1280 WebP subject to visual quality. Capture, generation, customer release and runtime integration remain separate actions.

[Textured quiff specification](docs/backend/knowledge_research/K7_V2B_TEXTURED_QUIFF_REFERENCE_SPECIFICATION.md)

K7.V5R update (2026-12-04). Prioritize individually authorized external photographs for the seven-profile pilot. Accept independently sourced, annotated photos alongside matched construction sets. Social discovery and educational pages may supply candidate links. Local asset acquisition requires source-specific permission. Keep the synthetic pilot available for internal comparison. Customer display and training require separate clearance and authorization.

---

## DEC-036 — Purpose-scoped FFO admission for offline fixtures (K8E.2)

Status: Accepted for offline synthetic verification only (2026-12-05).

Bind exact document, revision, content and claim identity to a capability, purpose and applicability scope. Resolve essential and optional claim edges under separate simulated review, usage and release checks and the current synthetic withdrawal state. Limited-support claims may be exercised only for explicitly authorized conditional guidance. The projection omits unadmitted siblings and optional dependencies. DEC-032 and DEC-034 continue to govern their existing paths.

Production authority, real publication, deployment and withdrawal service levels remain pending. Customer eligibility cannot be granted by this fixture boundary.

---

## DEC-037 — Foundation-first development strategy (K13.4R)

Status: Accepted (2026-12-08).

Work proceeds foundation-first: complete and verify each layer (contract, backend, shared client/service, screen wiring, tests) before building dependents. A later task may not silently redefine an accepted contract or skip verification of an earlier layer; gaps found downstream are fixed at the owning layer with focused tests, not papered over in presentation code. Offline verification (focused unit/widget tests, static analysis, focused backend tests) is sufficient to close a task; live database, browser, and production-activation verification are separate, explicitly gated steps (see K15).

Extended (K13.5): the same foundation-first order applies product-wide — (1) User Model foundation (collection, understanding, storage, evidence, evolution of customer information); (2) fashion/appearance knowledge foundation (structured concepts, characteristics, relationships, evidence, essential coverage); (3) specialized domain intelligence (reusable evaluators per knowledge subject); (4) functional integration (backend services, APIs, Flutter features, customer interactions); (5) knowledge/data expansion (validated knowledge, visual references, examples, operational information, relationships; runs in parallel with functional work); (6) combined decision intelligence (Module 4: personalization, selection, ranking, conflict resolution, reasoning, alternatives, adaptive interactions); (7) overall quality (Module 5: complete connected-system customer value).

Data roles stay distinct: user data describes the person; fashion data describes fashion/appearance; operational data supplies actual products, wardrobe items, prices, availability, weather, and market information. The User Model and fashion knowledge provide structured understanding; specialized evaluators provide domain intelligence; the combined decision engine provides customer-specific decision intelligence; backend services connect functionality; UI/UX delivers customer value. Knowledge expansion reuses existing compatible structures, access mechanisms, evaluators, and customer experiences — new knowledge does not automatically require a new feature, API, or evaluator; genuinely new concepts may require compatible extensions. Additional data must be validated, reviewed, and eligible before customer usage. Offline internal verification is not equivalent to production readiness, and essential security, correctness, and dependency blockers must not be deferred merely because live verification is planned for K15.

---

## DEC-038 — Trend semantic ownership: D6/D7 discipline is authoritative (K14.1)

Status: Accepted (2026-12-08).

Trend evidence semantics are owned by the D6/D7 discipline (`backend/app/domain/services/trends.py`): every observation carries exactly one signal kind; catalog activity, media attention, search interest, engagement, direct demand and observed adoption are never interchangeable; `DEMAND_SIGNAL_AVAILABLE` stays `False` until an authorized demand source is genuinely wired. The M14 stack (`backend/app/trending/`, `GET /v1/trending`) is subordinate: it must not present synthetic fixture evidence as live market trends. Its default customer behavior fails closed (empty feed, `evidenceStatus="insufficient_evidence"`); fixture evaluation remains available only to isolated tests via `load_test_adapter`/`build_trends`. Endpoints are preserved for compatibility; full API unification is assigned to K14.2/K14.3. Static trend methodology lives in draft corpus rules (`rule-k14-*`, accessed via `trend_access`); dynamic assessments never live in the corpus, and a published fashion concept never authorizes a current popularity claim. Trend subject identity resolves to canonical fashion concepts only through corpus resolution (`exact`/`alias`/`related`/`ambiguous`/`unresolved`) — slugification is not identity.


---

## DEC-039 — Exact KE5 closeout scope (GG2)

The founder communicated that the required Founder A, Founder B and applicable owner approvals have been obtained. This records the communicated scope without attributing individual signatures, earlier approval dates or professional review.

- K5-D1 authorizes descriptive linked completion using supported representations. Standalone facial entities, schema changes and personalized suitability are excluded.
- K5-D14 authorizes isolated draft staging of A10 only from c68d68b990ff8583, one existing rule update, draft-a10-layered-lengths-dry-check and four linked evidence records. The previously recorded Batch 01 authority is preserved.
- K5-D3 authorizes controlled reconciliation and isolated staging of merged anchor candidate 66f369cdbc9b376f. Preserve original ca001a24e54c78b3, construction, claim/evidence and the B3-C7 hold.
- K5-D4 authorizes reconciling Caesar and Balbo by reuse of existing Group B 4a47eb0c50985288. Additive records, claims and staging are outside the scope.

Professional review, publication, customer eligibility, production activation and real identity creation remain separately gated.

## DEC-040 · GG3.2 fixture implementation authorization

On 2026-12-10, the user communicated approval from both founders and the applicable shared-contract owners for the complete fixture-only scope in GG3_1_AUTHORIZATION_AND_IDENTITY_CONTRACT.md and GG3_1_IMPLEMENTATION_HANDOFF.md. This authorizes implementation and executable verification with isolated fixture grants and allocations. Real canonical identity allocation and operational staging require successful GG3.3 verification and separate operational authorization. Existing review, publication, customer eligibility, production and KE5 controls apply.

## DEC-041 · GG3.3 fixture implementation authorization

On 2026-12-10, the user confirmed approval from both founders and the applicable shared-contract owners for GG3.3 implementation and isolated executable verification. The scope covers protected offline registry loading and revocation, staging root locking and concurrent writers, cross-batch reservations and selection, pin-bound supersession, retry and manifest integrity, interruption recovery, and historical and customer lifecycle verification. Real registry activation, domain staging grants, exact real allocations, review, publication, customer eligibility and release remain separately gated.

## DEC-042 · GG3-O2 launcher implementation authorization

On 2026-12-10, the user confirmed approval from both founders and applicable shared-contract owners for the protected operational launcher implementation and isolated Windows tests. The approved scope covers protected bootstrap and steward-key verification, operator token and path checks, grants and revocation, authority-checked dry run and explicit commit, locking, input binding, audit, retry integrity and draft isolation. Installation, appointments, live grants, identity allocation and actual staging require separate authorization.

## DEC-043 - GG3-O3 KE6 bulk-update operational activation (2026-12-12)

> *Identifier collision note (2026-12-17): `DEC-043` is also used by the Module 2 Product-Governance Policies entry below, originally `DEC-039` on `module4-decision-engine`. Both records are valid and preserved; the duplicate identifier remains unresolved pending founder reconciliation. Existing KE6 references (`scripts/gg3_o3_windows/gg3o3_config.psd1`, the global decision approval register, and the KE6 founder approval/closure records) use this GG3-O3 entry.*

On 2026-12-12, the founder communicated approval from both founders and the applicable shared-contract owners for the exact GG3-O3 operational scope, and authorized execution of the approved KE6 bulk-update installation and protected dry-run. Approvals are recorded under the DEC-039/040/041/042 convention, without attributing individual signatures. Scope: registry `KE6-HAIR-STAGING` revision 1, grant `KE6-HAIR-STAGING-G1` revision 1, the exact 21 existing-hairstyle update records and 21 claim attachments from the frozen inputs (21 update / 24 no-op / 21 attached / 4 held), steward `DESKTOP-44O4PBE\shankar`, dedicated writer `DESKTOP-44O4PBE\fansivibe_writer`, operator `DESKTOP-44O4PBE\user`, and the protected paths under `C:\ProgramData\Fansivibe\KnowledgeIngestion`. The canonical grant body binds the 21-scope CSV and base digest `e6319031...1e30`. Authorized: installation, protected dry-run and review of the returned plan. Not authorized: any staging commit, new identity, publication, customer eligibility, release, schema change or corpus modification; these require separate approval of the exact protected plan ID. Staging remains unperformed.

Amendment A1 (joint approval communicated 2026-12-12 from both founders and the applicable shared-contract owners; effective): replace the steward appointment `DESKTOP-44O4PBE\shankar`, which cannot authenticate (Windows error 1326), with the dedicated restricted local account `DESKTOP-44O4PBE\fansivibe_steward`. Recorded under the DEC-039/040/041/042 convention without individual signature attribution. The 21-record scope, frozen input hashes, registry and grant revisions, validity window, writer and operator appointments, and the existing writer password and receipt key are unchanged; the signed body's steward and authority SID change only when the packet is regenerated. `shankar` is not reset or modified. See docs/validation/knowledge_expansion/ke6/KE6_STEWARD_APPOINTMENT_AMENDMENT_A1.md.

## DEC-044 - KE6 seven-record create activation (2026-12-13)

On 2026-12-13, the founder approved the seven retained men's hairstyle draft creations and the exact create authorization: registry `KE6-HAIR-STAGING` revision 2 and grant `KE6-HAIR-STAGING-CREATE-G1` revision 1, base digest `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30`, steward `DESKTOP-44O4PBE\fansivibe_steward`, writer `DESKTOP-44O4PBE\fansivibe_writer`, operator `DESKTOP-44O4PBE\user`, protected paths under `C:\ProgramData\Fansivibe\KnowledgeIngestion`, and the seven exact create scopes `term-hair-classic-side-part`, `term-hair-middle-part-curtains`, `term-hair-classic-slick-back`, `term-hair-rounded-afro`, `term-hair-rounded-curly-cut`, `term-hair-box-braids`, `term-hair-classic-bun` (see `KE6_CREATE_SCOPE_READY.csv` and `KE6_CREATE_ALLOCATIONS_READY.json`). The existing update grant `KE6-HAIR-STAGING-G1` is preserved in r2. Evidence remains limited-support and unresolved source metadata stays unresolved; this decision does not mark evidence verified or claims professionally reviewed. Steward approval is expressed by the steward's signature on the merged r2 body and is not recorded before that signature. Authorized: signing, installation, protected dry-run and review of the returned plan. Not authorized: any live create commit before separate approval of the exact protected plan ID, publication, customer eligibility, release, schema change or corpus modification. No creation has been performed.

## DEC-045 - Development-only FFO knowledge overlay (2026-12-14)

On 2026-12-14 the requesting founder approved a development-only FFO knowledge overlay for the consolidated KE6 acceptance package and future expansion batches, subject to any other required founder approvals. Scope: a persistent file-backed overlay outside the authoritative corpus, populated only from sealed GG3.2 fixture batches produced under the existing fixture authority and the development authorization recorded here, plus an authorized development representation of the previously committed 21 KE6 updates derived from the approved frozen inputs without reading or modifying protected live staging. Overlay records remain drafts. They must never be loaded by production, staging, customer, published-corpus or eligibility paths. Both founders may read the shared overlay; writes require a reviewed batch manifest and are controlled by the shared directory ACL. No private fixture key or protected credential is distributed. No new database, broker, certificate system or governance framework is created. Fixture staging remains under the system temp root required by `protected_staging`; only sealed batches are copied to the persistent overlay. The authoritative corpus, protected sealed batches, and all production eligibility restrictions are unchanged. This decision is the `decision_ref` for development fixture grants. No production registry activation, publication, protected-batch modification or Git commit is authorized.

## DEC-047 - Module 3 development create/update amendments A1/A2/A3a/A3b (2026-12-19)

On 2026-12-19 the requesting founder approved amendments A1, A2, A3a and A3b exactly as proposed in `docs/validation/knowledge_expansion/module3_capability/MODULE3_GOVERNANCE_AMENDMENT_PROPOSAL.md`, for development fixture implementation only under `DEC-045`. A1 adds 7 term-create shapes: KE7 grooming, KE9A garment, KE9B footwear, KE9C accessory, KE10 outfit, KE11 aesthetic and KE12 occasion. A2 adds 9 rule-create shapes: KE7 grooming; KE9A garment and garment_construction; KE9B footwear; KE9C accessory; KE10 outfit; KE11 aesthetic; KE12 occasion; and KE13 trend. A3a adds 7 relationship-create shapes using each domain's primary kind: KE7 grooming, KE9A garment, KE9B footwear, KE9C accessory, KE10 outfit, KE11 aesthetic and KE12 occasion. A3b changes relationship-update authorization to resolve the target domain from its relationship endpoints instead of requiring `entity_kind` on the relationship document. The operational authority remains limited to the original exact six shapes and is frozen in tests; the approval does not add operational, production, alias, variant, grouped palette/formula or trend-term authority. No production activation, publication, customer eligibility, authoritative corpus, protected staging or Git commit is authorized by this decision.

---

## DEC-043 — Module 2 Product-Governance Policies (POL-01–POL-06, POL-20)

> *Identifier collision note (2026-12-17): Originally recorded as `DEC-039` on `module4-decision-engine` and renumbered to `DEC-043` during branch consolidation into `main` to preserve `DEC-039`..`DEC-042` (KE5/GG2/GG3). Independently, `main` recorded `DEC-043` for GG3-O3 KE6 bulk-update operational activation (2026-12-12). Both records are valid and preserved; the duplicate `DEC-043` identifier remains unresolved pending founder reconciliation. Meaning, scope, and authorization status of this Module 2 entry are unchanged; existing Module 2 references (for example `CURRENT_STATE.md` WP-U5c and `backend/tests/test_wp_u5c_ext09_and_governance.py`) use this entry (formerly `DEC-039`).*

Status: Accepted for bounded implementation readiness (2026-12-11); production activation and external verification gates remain separate.

Following the WP-U5 investigation, the project owner approved the following product-governance policies for Module 2 implementation readiness:

- **POL-01 (User visibility of attribute history):** Owner-scoped, allowlisted history for the six scalar attributes (`faceShape`, `skinTone`, `bodyType`, `hairType`, `hairDensity`, `styleType`), distinguishing initial accepted information, actual physical changes, explicit user declarations, confirmations, and corrections of inaccurate information (never presenting a correction as a physical change), while withholding rejected observations, raw facial landmarks, provider payloads, internal operation keys, and unauthorized sensitive data.
- **POL-02 (Rejected observations):** Rejected personal attribute values are never persisted as long-term history, never enter the authoritative User Model, and never influence personalization. Where minimal diagnostic metadata is genuinely needed, it excludes rejected attribute values and raw sensitive data and is retained at most 30 days.
- **POL-03 (Cleared information):** Explicit attribute clearing removes the current value, stops its use for personalization, withholds previous values from customer-visible history, prevents stale observations from restoring it, preserves unrelated attributes, and remains distinct from permanent erasure. A genuinely new authorized observation or explicit user declaration may establish a new current value under existing evidence and authority rules.
- **POL-04 (Permanent erasure):** Explicit user-initiated permanent deletion of individual attribute histories independent of full account deletion, preventing resurrection from local caches, delayed responses, old analysis runs, historical reconciliation, behavioral learning, or retries, while keeping history-only erasure distinct from clearing current information and full personal attribute erasure and preserving unrelated current data. External storage/backup erasure dependencies remain explicitly tracked.
- **POL-05 (Purpose-specific retention):** Product retention defaults are: current confirmed profile (until changed, cleared, or deleted); accepted scalar attribute history (365 days); behavioral learning evidence (rolling 90 days); minimal diagnostic records (maximum 30 days); rejected attribute values (no persistent history); explicit goals and preferences (until changed or deleted); user-saved outfits and wardrobe (until removed by the user). Behavioral eligibility expiration is separate from physical deletion of user-saved content. These defaults are product-governance rules, not legal compliance certification.
- **POL-06 (Production activation):** `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED` remains `false`. Production activation requires approved governance implementation, privacy/retention safeguards, `EXT-04`/`EXT-05`/`EXT-09` verification, and separate production release authorization.
- **POL-20 (Behavioral learning governance):** Explicit separation between observed user behavior, inferred preferences, suggested preferences, user-confirmed preferences, and direct manual declarations; per-value acceptance provenance for accepted suggestions; disabling or resetting behavioral learning must not delete explicitly accepted preferences; distinct semantics for enable, disable, reset learning evidence, reset dismissed suggestions, permanent behavioral evidence erasure, and editing confirmed preferences; owner isolation and learning cutoffs preserved during offline sync; no silent guest behavioral-history transfer into authenticated accounts; no expansion beyond authorized collection sources.

This decision authorizes bounded implementation and internal readiness only; it does not authorize production history activation, unauthorized schema migrations, or bypassing `EXT-04`, `EXT-05`, or `EXT-09`.

## DEC-044 — Recommendation explanation integrity (QC-01)

Status: Approved by the product owner on 2026-12-11. Implementation authorized in FRA-02C.2.

Separate requested context, confirmed owner preferences, measured contributions, and unavailable evidence in Generate, Compose and Swap. Use the existing scorer's evidence and legacy rule provenance. Zero does not establish conflict. Preserve numeric scoring, union semantics, authorization and canonical item ownership. New saves retain historical explanation data with an unverified client snapshot boundary. Legacy snapshots stay readable without retroactive recomputation. Optional model output cannot introduce new claims or alter evidence.

## DEC-045 — Score representation (QC-02)

Status: Approved by the product owner on 2026-12-11. Scoped implementation completed in [FRA-02C.3](docs/validation/FRA-02C_3_SCORE_REPRESENTATION_IMPLEMENTATION.md).

Keep numeric values and ranking. Carry raw signed component points separately from normalized scores and calibrated confidence. Use an explicitly defined denominator for any percentage and honor score source/version when rendering saved looks. See the [QC-02 policy and safeguards](docs/validation/FRA-02C_QUALITY_CONTRACT_REVIEW.md#qc-02--score-representation-and-formatting).

## DEC-046 — Currency and affordability (QC-03)

Status: Approved by the product owner on 2026-12-11. Implemented on 2026-12-12 with guarded API and Flutter regression verification. Browser pricing and budget submission remain open verification. See the [QC-03 implementation report](docs/validation/FRA-02C_4_CURRENCY_AFFORDABILITY_IMPLEMENTATION.md).

Preserve the existing INR Discover cap and source currency; represent unknown prices and currencies explicitly. Owned items have no catalog acquisition price, and only complete comparable source prices support a subtotal or an affordability claim. Preserve current mixed-currency exclusion and Dream Outfit's illustrative scope. No currency conversion or cross-market expansion is authorized. See the [QC-03 policy and safeguards](docs/validation/FRA-02C_QUALITY_CONTRACT_REVIEW.md#qc-03--discover-currency-and-subtotal-contract).

## DEC-047 — Face-roll evidence policy (QC-04)

Status: Approved by the product owner on 2026-12-11. Implemented on 2026-12-12. The numeric roll gate remains opt-in. Representative photographic validation and browser-driven result verification remain open. See the [QC-04 implementation report](docs/validation/FRA-02C_5_APPEARANCE_EVIDENCE_IMPLEMENTATION.md).

Keep roll diagnostic by default and separate photo acceptance, attribute assessability, uncertainty, warning, retake and recommendation eligibility. Keep numeric thresholds experimental pending representative calibration and separate release authorization. Preserve confirmed/cleared attribute authority and existing knowledge gates. See the [QC-04 policy and safeguards](docs/validation/FRA-02C_QUALITY_CONTRACT_REVIEW.md#qc-04--face-roll-quality-and-evidence-eligibility).

## FRA-P01 through FRA-P06 — Owned-outfit customer solution design

Status: Approved design policies per the product-owner authorization for FRA-03B. The authorization covers the controlled internal comparison and documentation of customer experience implications. Future runtime implementation, scoring/precedence changes, customer-facing integration, presentation rollout and knowledge activation require separate approval. Policy scope follows the six owner decision areas in [FRA-03A §19](docs/architecture/FRA-03A_CUSTOMER_SOLUTION_AND_DECISION_CONTRACT.md#19-required-product-owner-decisions).

| Policy | Approved design scope and safeguards |
|---|---|
| FRA-P01 | Use the owned Wardrobe → Outfit Builder → Recommendation → Saved Looks slice. Preserve the current required-slot and empty-result behavior in both comparison arms. New partial-outfit behavior requires explicit runtime authorization. |
| FRA-P02 | Keep temporary occasion and confirmed preferences distinct in evidence and persistence. Preserve the mounted occasion union and its scoring. No new precedence enforcement. |
| FRA-P03 | Show constraint provenance and separate an unsupported or unknown observation from conflict. Surface relevant clarification needs in the design. No new enforcement of exclusions, comfort, climate or dress requirements. |
| FRA-P04 | Preserve distinct temporary INR budget scopes and QC-03's price, currency and subtotal safeguards. The owned-only comparison adds no shopping, conversion or new affordability promise. |
| FRA-P05 | Design the recommendation, alternatives, actual reasons and important limitations around existing contracts. Maintain historical score/evidence display and owner scope without treating client snapshots as authoritative facts. |
| FRA-P06 | Authorize only the guarded internal comparison with fixed synthetic inputs and no customer influence. Offline knowledge must have applicable permission and verified eligibility. Human quality and release decisions remain separate. |

[Controlled comparison](docs/validation/FRA-03B_CONTROLLED_INTELLIGENCE_COMPARISON.md) · [UI/UX capability mapping](docs/architecture/FRA-03B_UI_UX_CAPABILITY_MAPPING.md)

## UX-P01 through UX-P08 — Customer navigation design

**Status:** Explicitly approved by the product owner for FRA-03C.2 design documentation. Approval covers the directions below. Production implementation, routing and API changes, new backend behavior and knowledge release require separate authorization.

| Policy | Approved scope |
|---|---|
| UX-P01 | Retain five primary areas. Home gives personal direction, Discovery explores possibilities, AI Stylist solves tasks, Wardrobe manages and uses owned clothing, and Profile supports personal understanding and control. |
| UX-P02 | Give each shared feature one canonical destination and permit relevant contextual shortcuts. Preserve existing route compatibility where possible. |
| UX-P03 | Garment extraction belongs primarily to Wardrobe. Virtual try-on belongs primarily to Stylist. Physical route placement may remain as implemented. |
| UX-P04 | Prioritize useful outfit decisions and guided customer tasks. Preserve guest exploration, supported local/ephemeral paths and explicit conversion boundaries. |
| UX-P05 | De-emphasize generic scores, ranks and progress metrics. Retain relevant compatibility and evidence under existing score semantics. |
| UX-P06 | Use accurate customer language for evidence, prices and currency, unknown values and historical outcomes. Preserve QC-01 through QC-04 and existing data authority. |
| UX-P07 | Annotate unsupported or governed intelligence as future dependencies. Preserve Module 3 publication controls, Module 4 customer-route isolation and dormant K8–K14 behavior. |
| UX-P08 | Retain and refine Digital Atelier as the editorial design foundation. Preserve existing design tokens and the visual recommendation card proportion. |

[Information architecture](docs/design/FRA-03C_2_INFORMATION_ARCHITECTURE.md) · [Navigation maps](docs/design/FRA-03C_2_NAVIGATION_MAP.md)

## IA-P01 through IA-P08 — Customer journey design

**Status:** Explicitly approved by the product owner for design. These policies build on UX-P01–UX-P08 and FRA-P01–FRA-P06. FRA-03C.3 authorizes documentation. Production implementation, route changes, new behavior and knowledge release require separate authorization.

| Policy | Approved design scope |
|---|---|
| IA-P01 | Use the five navigation labels Home, Discover, Stylist, Wardrobe and Profile. Discovery and AI Stylist name the broader areas without changing URLs. |
| IA-P02 | Preserve canonical destinations and relevant shortcuts from Home, Discovery, Stylist, Wardrobe, Profile and the global layer. Keep one destination per shared feature. |
| IA-P03 | Return to the valid calling task or safe parent. Preserve predictable Back, overlay dismissal, browser history and focus restoration. Navigation does not replay operations. |
| IA-P04 | Preserve valid in-memory form state when switching tabs. Guard actions that discard unfinished edits and stop active cameras on switching. |
| IA-P05 | Offer Resume only for genuinely available drafts, live tasks or authorized retrievable records. No new persistent resume store. |
| IA-P06 | Evaluate adaptive navigation at the specified widths while keeping five responsibilities and task continuity. A rail or sidebar remains an evaluation candidate. |
| IA-P07 | Use plain customer terminology for compatibility, owned pieces, estimated/confirmed/cleared information and historical outcomes. Preserve underlying contracts and evidence limits. |
| IA-P08 | Organize Discovery around inspiration, products, offers, Complete Looks and Budget. Preserve QC-03 INR cap scopes, source currencies, comparable acquisition subtotals and unknowns. |

[Journey design](docs/design/FRA-03C_3_CUSTOMER_JOURNEY_DESIGN.md) · [Owned outfit specification](docs/design/FRA-03C_3_OUTFIT_JOURNEY_SPECIFICATION.md) · [Journey maps](docs/design/FRA-03C_3_JOURNEY_MAPS.md)

## CJ-P01 through CJ-P08 — Visual wireframing

**Status:** Explicitly approved by the product owner as design policies for FRA-03C.4 wireframing. UX-P01–UX-P08, IA-P01–IA-P08 and FRA-P01–FRA-P06 continue to apply. Production implementation and final design-system approval require separate authorization.

| Policy | Approved design scope |
|---|---|
| CJ-P01 | Support description or all four structured Builder selections. Distinguish existing fallbacks from customer choices and retain supported optional event and garment context. |
| CJ-P02 | Lead Recommendation with actual owned pieces and request context. Present actual evidence, limitations and secondary compatibility with QC-01/02 semantics. |
| CJ-P03 | Give Save outfit primary placement on a valid result. Keep alternatives and slot swap discoverable through existing contracts. |
| CJ-P04 | Distinguish insufficient wardrobe, no complete result and general failure as supported. Offer Open Wardrobe and Edit request while retaining valid inputs. |
| CJ-P05 | Confirm only a successful save. Make checking Saved Looks the primary recovery for an uncertain response. Preserve the existing idempotency boundary. |
| CJ-P06 | Interrupt at the protected action, allow cancellation and revalidate intended task and account scope on return. Require explicit resubmission. |
| CJ-P07 | Design responsive and accessible interactions across the five widths with clear controls, readable order, validation, focus and safe recovery. |
| CJ-P08 | Deliver isolated, rendered low-to-medium fidelity wireframes for all tabs and the first slice, including layout comparisons, critical states and documented visual refinement. |

[Wireframe report](docs/design/FRA-03C_4_VISUAL_WIREFRAME_REPORT.md) · [Offline gallery](docs/design/wireframes/fra03c4/index.html)

---

## DEC-048 — Migration 0043 (`style_preparation_tasks`) Isolated Verification Authorization

Status: **Partial approval — Founder approval recorded (2026-12-15); User Model/Profile shared-contract owner approval pending.**

On 2026-12-15, the founder of Fansivibe explicitly approved the following scope limited to the existing isolated disposable PostgreSQL environment (`fansivibe_test` at `127.0.0.1:55432`):

1. Migration `0043` (`backend/alembic/versions/0043_style_preparation_tasks.py`) and the proposed `style_preparation_tasks` schema.
2. Preparation-task ownership linked to the existing authoritative User Model and structured goals (`UserState.preferences["structured_goals"]`).
3. The `users.id` foreign-key relationship and `ON DELETE CASCADE` behavior, consistent with the existing account deletion policy.
4. Isolated local migration execution from revision `0042` to `0043` on `fansivibe_test` at `127.0.0.1:55432`.
5. Synthetic SQL persistence, concurrency, authorization, data integrity, and mounted API verification.
6. The implemented `UserState` transactional locking mechanism (`get_profile_for_update`) for preventing orphaned preparation tasks.

Not authorized: shared Neon migration, production deployment, destructive downgrade, and customer-facing activation.

Execution gate: User Model/Profile shared-contract owner approval must be recorded separately before executing migration `0043` or mounted PostgreSQL verification.

---

## DEC-049 — Migration 0043 (`style_preparation_tasks`) User Model/Profile Shared-Contract Owner Approval

Status: **Accepted (2026-12-15) — Isolated disposable verification authorized (`DEC-048` + `DEC-049`).**

On 2026-12-15, the user explicitly confirmed holding both Founder and User Model/Profile shared-contract owner responsibilities for Fansivibe (subject to existing repository governance permitting dual-role approval) and approved migration `0043` (`backend/alembic/versions/0043_style_preparation_tasks.py`) in the capacity of User Model/Profile shared-contract owner.

Approved scope (limited to the isolated disposable PostgreSQL environment `fansivibe_test` at `127.0.0.1:55432`):

1. The `style_preparation_tasks` schema.
2. Preparation-task ownership and its relationship with existing structured goals (`UserState.preferences["structured_goals"]`).
3. The `users.id` foreign key and `ON DELETE CASCADE` behavior, consistent with existing account deletion policy.
4. `UserState` transactional locking (`get_profile_for_update`) and concurrency integrity.
5. Isolated migration `0042` to `0043` on `fansivibe_test` at `127.0.0.1:55432`.
6. Synthetic SQL persistence, concurrency, authorization, and mounted API verification.

Not authorized: shared Neon migration, production deployment, destructive downgrade, and customer-facing activation.

---

## DEC-050 — Migration 0044 (`style_routines`, `style_routine_check_ins`) & H05.5-C Product Policy Approval

Status: **Accepted (2026-12-15) — Isolated disposable verification authorized.**

On 2026-12-15, the user explicitly confirmed holding both Founder and User Model/Profile shared-contract owner responsibilities for Fansivibe (consistent with previously recorded dual-role authority `DEC-048`/`DEC-049` and repository governance) and approved migration `0044` (`backend/alembic/versions/0044_style_routines_and_check_ins.py`) and H05.5-C mounted verification in the isolated disposable PostgreSQL environment (`fansivibe-module4-test`, database `fansivibe_test`, host `127.0.0.1:55432`).

Approved scope:

1. Migration `0044` and the `style_routines` and `style_routine_check_ins` schemas (including `uq_style_routines_id_user` and composite `fk_style_routine_checkins_routine_owner` enforcing routine-to-check-in owner agreement).
2. Customer ownership and routine-to-check-in relationships.
3. Optional relationships with existing authoritative structured goals (`UserState.preferences["structured_goals"]`).
4. `users.id` foreign keys and `ON DELETE CASCADE` behavior consistent with existing account deletion policy.
5. Transactional locking, version-aware updates, and idempotency protection.
6. Isolated local migration from revision `0043` to `0044` on `fansivibe_test` at `127.0.0.1:55432`.
7. Synthetic SQL, concurrency, authorization, and mounted API verification.

Approved H05.5-C product policies:

- **Historical corrections**: Allow corrections of valid historical scheduled check-ins while relevant records remain available under approved lifecycle and retention policies; the seven-day interface history window must not become a permanent backend correction restriction. Reject future dates, pre-start dates, invalid scheduled periods, and unauthorized corrections.
- **Paused routines**: Prospective paused periods preserve existing streak continuity and do not count as completed periods; do not allow retroactive pausing of missed periods to fabricate streak continuity; preserve completed historical check-ins.
- **Time zones**: Use the routine's recorded IANA timezone until explicitly changed; preserve historical scheduled dates, schedule revisions, and check-in semantics when timezones change; do not silently rewrite historical eligibility; use an injectable clock and server-authoritative calendar validation.
- **Schedule revisions**: Preserve historical schedule eligibility; schedule modifications must not retroactively rewrite elapsed dates; when today's check-in is already recorded, preserve its applicable schedule revision; record future schedule changes according to approved effective-date semantics.

Not authorized: shared Neon migration, production deployment, destructive downgrade, customer-facing activation, or subsequent migrations.

---

## DEC-051 — Migration 0045 (`style_challenges`, `style_real_world_actions`, `style_outcome_records`) & H05.5-D Verification Approval

Status: **Accepted (2026-12-15) — Isolated disposable verification authorized.**

On 2026-12-15, the user explicitly confirmed holding both Founder and User Model/Profile shared-contract owner responsibilities for Fansivibe (consistent with previously recorded dual-role authority `DEC-048`/`DEC-049`/`DEC-050` and repository governance) and approved migration `0045` (`backend/alembic/versions/0045_style_challenges_actions_outcomes.py`) and H05.5-D mounted verification in the isolated disposable PostgreSQL environment (`fansivibe-module4-test`, database `fansivibe_test`, host `127.0.0.1:55432`).

Approved scope:

1. Migration `0045` and the `style_challenges`, `style_real_world_actions`, and `style_outcome_records` schemas.
2. Owner-scoped relationships with existing structured goals (`UserState.preferences["structured_goals"]`), routines (`style_routines`), and authorized resources.
3. Same-owner challenge, action, and outcome relationships.
4. `users.id` foreign keys and `ON DELETE CASCADE` account deletion behavior consistent with existing policy.
5. Transactional locking, version-aware updates, and idempotency protection.
6. Isolated local migration from revision `0044` to `0045` on `fansivibe_test` at `127.0.0.1:55432`.
7. Synthetic SQL, concurrency, authorization, persistence, and mounted API verification.

Not authorized: shared Neon migration, production deployment, destructive downgrade, customer-facing activation, or subsequent migrations.

## DEC-052 — H05.6-R controlled Home reconstruction

On 16 December 2026 the founder authorized corrective implementation in the existing five-zone light-theme Home behind the development flag, preserving Adaptive Home and Style Progress. Legacy remains the default. This authorization excludes production activation, new migrations and weekly reflection persistence. Founder visual and functional review, independent native verification and separate activation approval remain required.

---

## FD-W01 � One-piece garment support (Wardrobe)

Status: **Accepted (2026-12-21) by the founder.**

The canonical garment taxonomy represents dresses, jumpsuits, rompers and similar single garments that replace a top-and-bottom combination. One-piece garments satisfy the outfit core alongside footwear, layers and accessories; separates remain supported. Garment identity, ownership, mandatory anchors and historical outfits are preserved.

Reference-data enablement in PostgreSQL (`wardrobe_categories` row) requires a separate migration approval and was not applied in WD-CLOSE-02A.

## FD-W02 � Explicit brown colour support (Wardrobe)

Status: **Accepted (2026-12-21) by the founder.**

Brown is a distinct canonical wardrobe colour, separate from tan. Silent brown-to-tan conversion is removed. Existing tan records are not rewritten. Unknown colours remain uncertain or require customer correction.

Reference-data enablement in PostgreSQL (`colors` row) requires a separate migration approval and was not applied in WD-CLOSE-02A.

## FD-W03 � Primary and overlapping secondary classifications

Status: **Accepted (2026-12-21) by the founder.**

Each physical garment keeps one stable identity and one authoritative primary category. Secondary classifications, when supported, never create duplicate garment records; physical totals count each garment once, combined filters deduplicate by garment ID, and one garment cannot occupy incompatible outfit slots.

Persisting secondary classifications requires an approved schema extension; WD-CLOSE-02A implements the primary-authority and deduplication semantics only.

## FD-W04 � Extracted-attribute persistence with provenance

Status: **Accepted (2026-12-21) by the founder.**

Applicable extracted attributes (pattern, sleeve, neckline, garment length, condition, secondary colours) are to be persisted with provenance distinguishing AI-estimated, customer-provided, customer-confirmed and unknown values. Customer corrections take precedence over later AI estimates. Confidence values, measurements, composition and condition are never fabricated.

No schema change was made in WD-CLOSE-02A; a versioned JSONB attribute envelope is proposed for separate founder approval.

---

## DB-W01 � Canonical brown and one-piece reference-data extension

Status: **Accepted (2026-12-21) by the founder; migration source created, not executed.**

Migration `0046` adds the `brown` colour and `one_piece` wardrobe category to the existing reference tables. Existing colours, categories and garments are preserved; tan garments are never rewritten. Downgrade deletes a reference row only when no garment references it. `sort_order` follows the existing `0` seeding convention.

## DB-W02 � Versioned garment attributes JSONB persistence

Status: **Accepted (2026-12-21) by the founder; migration source created, not executed.**

`wardrobe_items.attributes` is nullable JSONB holding envelope version 1 with per-attribute value, source (`ai_estimated`, `customer_provided`, `customer_confirmed`, `unknown`) and confidence only when genuinely produced. Structural CHECK validates the envelope shape; the application validates keys, types, sources and 0�1 confidence. NULL means no information. Customer-confirmed/provided values take precedence over later AI estimates. Downgrade refuses to drop populated attributes.

## DB-W03 � Secondary classifications JSONB persistence

Status: **Accepted (2026-12-21) by the founder; migration source created, not executed.**

`wardrobe_items.secondary_categories` is nullable JSONB array of canonical categories. One primary category remains authoritative; duplicates, unknown codes and repetition of the primary are rejected. A physical garment is counted once, and membership never grants composition-slot eligibility.

---

## MEN-W01 � Men's fashion is the current customer product scope (Wardrobe)

Status: **Accepted (2026-12-21) by the founder.**

The current Fansivibe customer experience focuses on men's clothing, styling and journeys while the underlying garment data model remains generic and extensible. One-piece entry options prioritize jumpsuits, overalls, coveralls, boiler suits, dungarees and rompers; a dress remains factually recognizable and is never rejected solely by gender. No gender-based eligibility rule, unsupported cultural classification or new fashion-knowledge claim is introduced. Women's fashion journeys are not part of the current customer experience.


## FD-DB01 — Isolated restricted-role credential recovery

Status: **Approved by the founder for WD-CLOSE-03A-R1.**

Credential recovery was limited to the existing isolated test role and
container. Password authentication and the unchanged isolation guard were
verified. Credentials remain outside Git.

## FD-DB02 — Migration downgrade safety

Status: **Conditional approval. Deployment history remains unconfirmed.**

The founder directed that 0046 remain unchanged and that its downgrade not
be executed. No replacement migration is approved. A proposed downgrade
floor and recovery procedure are documented in the WD-CLOSE-03A-R1 report
for separate review.

## DEC-053 - Development-only real-identity creates for Module 3 approved shapes

Status: **Accepted (2026-12-25) by the founder.** Recorded under the next unused decision ID because `DEC-048` is already used for migration 0043 verification.

The development-only knowledge workflow may use real canonical identities for all applicable `DEC-047` creation shapes: `KE7`, `KE9A`, `KE9B`, `KE9C`, `KE10`, `KE11`, `KE12` term/rule/relationship creates and the approved `KE13` rule shape, while `KE6` and `KE8` remain intact. This authorization is limited to approved development allocations and the persistent development overlay; it does not change protected operational shapes, production eligibility, publication, customer consumption, or the authoritative corpus.

## R9 - Mandatory follow-up: KE10 structured outfit-component payload integration

Status: **Recorded as mandatory R9 work (2026-12-25); not implemented.**

KE10 outfit formulas are imported with their components in claims/staging sidecar only; there is no 08_Outfits transform and outfit.payload does not yet carry structured components. R9 must add the supported payload integration and reconcile the existing KE10 formula records without altering the authoritative corpus or production/customer boundaries.

## FD-P01-01 — Phase 01 governance approvals (Decisions 1, 2, and 3)

Status: **Approved by the founder (2026-12-26). Applied on `feature/p01-final-integration`; NOT pushed or merged.**

1. **Decision 1 — Migration `0051` (`ca43cb1`)**: Approved forward migration removing the 2 legacy hardcoded `textured_quiff` reasons so DB matches `backend/app/data/catalog.py`. Historical `0001` untouched.
2. **Decision 2 — Reasoning prompt re-freeze (`e69a45b`)**: Approved updating `reasoning_prompt.py` SHA-256 to `d43dd58c92235ee4a08713d332ca84e12d0bb74bbf7634c7fc22c78011bbc645`. Companion `ffo_reasoning.py` (`bdb5398d...` -> `1fed175d...`) was **not** included and awaits separate approval.
3. **Decision 3 — FFO corpus re-freeze (`b2d338c`, `30dcb62`)**: Approved full content digest `69c81623...`, published-only `ffo-content/2` digest `ebc7d76e...`, and raw-directory hash `cee0bcbb...`. No draft or reviewed documents were promoted. Dev-overlay `scripts/dev_knowledge.py` `BASE_DIGEST` (`e6319031...`) awaits separate approval.

## FD-P01-02 — Decision 4 applied; Decision 5 held on sealed-batch rebase scope

Status: **Conditionally approved by founder (2026-12-26).**

1. **Decision 4 — APPLIED (`87dea59`)**: Audit passed; `ffo_reasoning.py` SHA-256 updated `bdb5398d...` -> `1fed175d...` (3/3 canary/soak/observability checks passed).
2. **Decision 5 — HELD**: Updating `scripts/dev_knowledge.py` `BASE_DIGEST` (`e6319031...` -> `ca75648d...`) alone would break `load_registry` and `verify_batch` because `dev_knowledge/registry.json` and 10/10 sealed batches (`batches/*/report.json` hashed inside `manifest.json`) pin `e6319031...`. Left untouched pending explicit authorization for a full 10-batch overlay rebase.

## FD-P01-03 — Controlled 10-batch sealed dev-knowledge metadata rebase

Status: **Approved by the founder and applied (`4f1782d`, 2026-12-26). NOT pushed or merged.**

Authorized cryptographic metadata rebinding only (`22` files, `42+/42-`): `BASE_DIGEST` `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30` -> `ca75648d8ed6abf5b537d32b3cbafb36c632b48dd0c1c5fc34f014e0a1b1db24`, plus matching `registry.json` (`base_manifest_digest`, `manifest_sha256`), 10 `report.json` (`base_binding.manifest_digest`), and 10 `manifest.json` (`files["report.json"]`). Zero knowledge, claim, provenance, status, or batch-identity changes. All 6 held tests passed (`49.52s`).

## DEC-054 � Bounded descriptive face knowledge representation and development retrieval

Status: **Approved by the founder (2026-12-26), recorded from the R9E-1B authorization.**

Authorize standalone FFO `face` term records, evidence-backed descriptive claims, descriptive relationships/rules, and bounded `face` resolver retrieval in the development knowledge corpus. The record type may contain stable canonical identity, human-readable name, and an evidence-scoped characteristic description. Claim evidence, support, applicability, limitations, and uncertainty remain on the existing claim contract. Module 2 personal observations continue to distinguish customer-provided, observed, inferred, conflicting, stale, and unknown states; FFO records are not customer observations.

This decision reconciles K5-D5/RG-01/AD-1 only for the descriptive face scope above. All such records remain draft and customer-ineligible. No new inference, suitability scoring, or evidence eligibility is authorized. K5-D11 remains unchanged: face proportions and symmetry protocol claims stay collection-only unless a separate named protocol is approved. Ideal proportions, attractiveness scoring, universal face-shape suitability, and unsupported appearance inference remain prohibited.


R9E-1B implementation note for DEC-054: registering the approved face schema changed the schema-inclusive development base manifest from ca75648d8ed6abf5b537d32b3cbafb36c632b48dd0c1c5fc34f014e0a1b1db24 to 58b1e6fb070ffc2830038985ac44b84099ab328a32d2975b6bd7330cb0e0cbb2. The existing 23 draft batches were rebound through new archive copies; original archive files and record bodies were preserved. Only report base bindings, batch manifest hashes, and registry archive pointers changed. Three face ingestion batches were retained as superseded history; the final active nine records remain draft-only.

## FD-P04D-01 — Production database backup and recovery policy

Status: **Accepted (2026-12-26) by the founder.**

Approved policy targets for Fansivibe production PostgreSQL backups:
- **Database RPO:** 24 hours
- **Database RTO:** 4 hours
- **Daily backup retention:** 30 days
- **Encryption:** At rest and in transit
- **Restore rehearsal:** Monthly against disposable PostgreSQL 16
- **Backup storage:** Isolated from primary database infrastructure

**Operational boundary:** Policy approval authorizes local backup tooling and runbook preparation only. It does **not** mean live backup infrastructure, encryption keys, isolated buckets, or scheduled cron jobs are provisioned or operational. Separate authorization is required before creating paid resources or activating production schedules.

## DEC-055 - Explicit exclusion granularity (B3)

Status: **Direction approved by the founder (2026-12-27); contract details remain implementation-gated.**

Keep ordinary dislikes as soft preferences and distinguish them from hard exclusions. Support explicit category/material exclusions and a separately represented, owner-scoped permanent aesthetic exclusion. Any exact-item exclusion must use stable owned-item identity, remain owner-scoped, and never be inferred from category, material, or free text. Unknown item identity remains unknown.

## DEC-056 - Evidence-bounded physical fit (B4)

Status: **Direction approved by the founder (2026-12-27); measurement contract and evaluator policy remain pending.**

Physical fit may be evaluated only from compatible, provenance-bearing customer and product measurements plus the required construction/ease context. Category labels, appearance assumptions, and unverified size labels cannot establish fit. Missing or incompatible measurements remain unknown; no fit guarantee or customer eligibility change is authorized.

## DEC-057 - Governed structured substitutions (B5)

Status: **Direction approved by the founder (2026-12-27); representation and review workflow remain pending.**

Executable outfit substitutions must identify the original and replacement components, outfit role, applicability conditions, constraints, and supporting evidence/provenance. Descriptive K11 prose is not executable authorization. Draft formulas remain isolated from customer use.

## DEC-058 - Bounded personalization ranking (B6)

Status: **Direction approved by the founder (2026-12-27); exact scoring authorization is limited as stated below.**

Explicit customer preferences may influence ranking under an approved policy, while hard exclusions and supported incompatibilities take precedence. An unspecified budget contributes no affordability bonus. The partner's existing -10.0 ordinary-aesthetic-dislike contribution is retained as development behavior for integration; the reviewed DQR report calls it an uncalibrated heuristic and records founder approval as required. This instruction approves the policy direction, not that exact production score constant. No additional weights are authorized here.

## DEC-059 - Typed clarification and re-evaluation (B7)

Status: **Direction approved by the founder (2026-12-27); API and product contract remain pending.**

When required information is missing, the system may request a bounded clarification and must retain the answer's provenance before re-evaluation. Unknown information must not be fabricated or treated as confirmed compatibility. No new question/answer schema or customer-facing flow is authorized by this direction alone.

## DEC-060 - Dated trend evidence and freshness (B8)

Status: **Direction approved by the founder (2026-12-27); source authorization and release remain pending.**

A trend recommendation must be based on dated observations with source, region/audience where known, evidence type, confidence, and freshness/expiry limitations. Editorial opinion is not popularity evidence; stale observations cannot be presented as current. No provider, live collection, or production activation is authorized here.

## DEC-061 - Behavioral learning boundaries (B10)

Status: **Direction approved by the founder (2026-12-27); signal-to-preference implementation remains pending.**

Observed actions and inferred signals remain distinct from manually declared or user-confirmed preferences. A behavioral signal must not silently become a durable explicit preference; consent, owner isolation, confidence/provenance, correction, and reset semantics must be preserved. No new learning source or automatic preference promotion is authorized here.

## DEC-062 - Evidence-bounded physical fit contract (FC-03 / B4)

Status: **Direction approved by the founder (2026-12-27); live fit activation is not approved.**

Store applicable customer, product-variant and wardrobe-item measurements with units, measurement point and definition, source/provenance, verification state, uncertainty and applicable date. Compare only compatible, applicable evidence and explicit approved ease constraints. Missing or mismatched data remains unknown; size labels and unrelated body measurements never establish fit. Draft or synthetic constraints remain ineligible for customer recommendations.

## DEC-063 - Governed single-slot outfit substitutions (FC-03 / B5)

Status: **Direction approved by the founder (2026-12-27); mapping eligibility remains evidence-gated.**

A replacement changes only the requested component role, retains other components, applies availability, ownership, budget and customer exclusions, and re-evaluates the complete outfit. An executable mapping requires explicit role/category, conditions, compatibility constraints, supporting evidence and review/eligibility status. Descriptive prose is not executable authority.

## DEC-064 - Secondary personalized ranking tie-breaks (FC-03 / B6)

Status: **Direction approved by the founder (2026-12-27); existing score allocation and DQR precedence remain authoritative.**

After hard constraints, supported incompatibility holds, budget/availability, existing compatibility and approved explicit preference handling, eligible supported activity, maintenance and contextual findings may break an otherwise exact tie deterministically. Unknown or evaluation-only findings do not influence ranking. No new score weights or unsupported trend score are authorized.

## DEC-065 - Shared request-scoped clarification and re-evaluation (FC-03 / B7)

Status: **Direction approved by the founder (2026-12-27); existing signed continuation security remains required.**

Ask only for materially missing information, validate and bind answers to the existing customer/session continuation, project answers into request-scoped decision context, and re-evaluate without changing stored preferences. Permanent exclusions remain in force. Existing occasion guidance remains backward compatible; no parallel conversational engine or profile mutation is authorized.

## DEC-066 - B11 corpus digest re-freeze (FD-V01)

Status: **Approved by the founder (2026-12-28) for IMP-01/02-V2 reconciliation.**

Authorize controlled reconciliation of the 12 frozen published-corpus digest assertions from `ebc7d76e9810cf9ba137ed3db65872e7db2afa4aac8ea6802baeca6a6ab06bc9` to `5cf27f67199357dcab759a2adb50fe59ddaa3b55b36a7c2521c9f5dc906e5c07` following the proven DEC-054 `face.schema.json` addition (`cd7621e9`, zero of 66 published documents changed). Does not authorize new knowledge publication, production guidance activation, or changes to knowledge eligibility.

## DEC-067 - Isolated migration verification privileges (FD-V02)

Status: **Approved by the founder (2026-12-28) for disposable isolated PostgreSQL test databases only.**

Authorize migration-owner privileges exclusively inside disposable isolated PostgreSQL test databases (`127.0.0.1:55432/fansivibe_test`) to execute migration upgrade/downgrade verification. The restricted application role (`fansivibe_test_user`) remains unprivileged. The FD-DB02 restriction prohibiting migration `0046` downgrade remains in effect.

## DEC-068 - FC-02 preference assertion reconciliation (FD-V03)

Status: **Approved by the founder (2026-12-28) for IMP-01/02-V2 reconciliation.**

Authorize updating outdated test assertions that predate approved FC-02 preference semantics (ordinary dislikes are soft preferences; explicit `excludedColors`, `excludedMaterials`, `excludedGarmentCategories`, `neverRecommendAesthetics`, and stable UUID `recommendationExclusions` remain mandatory). Does not weaken tests or alter approved constraint protections.

## DEC-069 - Forward-only production migration policy (FDR-01)

Status: **Approved by the founder (2026-12-28) for FC-02.**

Adopt a forward-only production database migration policy (no `alembic downgrade` below `0047`; migration `0046` downgrade guard stays intact). Rely on pre-migration backups (`FD-P04D-01`: RPO 24h, RTO 4h, daily, 30-day retention, encrypted, monthly isolated restore verification) and forward-fix migrations. Does not mark `PG05` passed until production backup schedule is operational.

## DEC-070 - Cloudflare R2 media storage target (FDR-03)

Status: **Approved by the founder (2026-12-28) for FC-02 (staging-first).**

Select Cloudflare R2 as the intended media storage provider, requiring isolated staging acceptance before production. Existing `create_storage_adapter()` fail-closed contract remains authoritative (fake storage forbidden in staging/production). Does not authorize account/bucket/credential creation or spending.

## DEC-071 - Defer external VTON from V1 (FDR-04)

Status: **Approved by the founder (2026-12-28) for FC-02.**

Defer external Virtual Try-On (`UX-P03` / `J28`) from V1 release scope. Preserve existing VTON implementation and contracts; V1 staging/production must set `FANSIVIBE_TRYON_ENABLED=false` and `FANSIVIBE_TRYON_PROVIDER=off` (verified fail-closed). `J28` retains its original technical `PARTIAL` verdict alongside its separate V1 deferral record.

## DEC-072 - Built-in authentication for V1 (FDR-05)

Status: **Approved by the founder (2026-12-28) for FC-02.**

Retain built-in email/password authentication (Argon2 + JWT + session store + rate limits) for V1. Google and Apple Sign-In remain inactive/deferred and are reviewed separately (App Store Guideline 4.8 requires Sign in with Apple only if a third-party social login such as Google is enabled). No OAuth credentials authorized.

## DEC-073 - Evaluate production reasoning model before selection (FDR-06)

Status: **Approved by the founder (2026-12-28) for FC-02.**

Do not download `llama3.1:8b` or any alternative model before completing reasoning-model evaluation. Preserve `qwen3-vl:4b-instruct` live vision verification and preserve `test_ollama_reasoning_integration.py::test_live_ollama_reasoning_smoke` as `BLOCKED` until a target production model and equivalent acceptance contract are approved.

## DEC-074 - Curated fashion discovery and separate weather evaluation (FDR-07)

Status: **Approved by the founder (2026-12-28) for FC-02.**

Retain accurately labeled curated fashion discovery (`DEC-060`) for V1; defer verified live trend providers (`J08` retains its original technical `PARTIAL` verdict). Evaluate live weather providers separately; keep optional `WeatherContext` fallback with zero fabricated weather.

## DEC-075 - Approve qwen3-vl:4b-instruct for dev and staging evaluation (FDR-06 update)

Status: **Approved by the founder (2026-12-28) for FC-03R.**

Approve existing installed `qwen3-vl:4b-instruct` for development and staging evaluation. `settings.py:115` default aligned with `llm_backend.py:45`. Permanent production reasoning and vision model selection remains undecided; `test_ollama_reasoning_integration.py::test_live_ollama_reasoning_smoke` (`llama3.1:8b`) remains preserved and `BLOCKED`. No new model downloads authorized.

## DEC-076 - Local-only R2 staging config inspection (FDR-03 update)

Status: **Approved by the founder (2026-12-28) for FC-03R.**

Authorize sanitized local inspection and isolated fail-closed contract verification of `backend/.env.staging` only. **No live Cloudflare R2 access is authorized**; bucket ownership, contents, permissions, and staging/production isolation remain `UNVERIFIED` until explicit authorization is granted.

## DEC-077 - Defer live weather provider from V1 (FDR-07 update)

Status: **Approved by the founder (2026-12-28) for FC-03R.**

Defer live weather provider integration from V1 release scope. Preserve optional `WeatherContext` and customer-provided situational context with zero fabricated weather and no weather-only location permission prompts.

## DEC-078 - Linux-only V1 production deployment scope (FDR-09)

Status: **Approved by the founder (2026-12-28) for FC-06B.1.**

V1 production deployment is Linux-only. Existing Windows-specific implementation, support, and platform-guarded tests (`backend/tests/test_gg3_o2_operational_ingest.py::test_registry_acl_probe_uses_path_not_literal_path` and `test_native_local_pipe_authenticates_actual_client_token`) are preserved intact. Windows-only acceptance is **not mandatory** for the approved Linux V1 production environment, while both tests retain their technical `BLOCKED` status on Linux (never falsely marked `PASS`).

## DEC-079 - Unified catalogue saved-content lifecycle and rights-takedown policy (VC-03)

Status: **Approved by the founder (2026-12-29) for VC-03.**

Saved customer references reuse the existing `saved_looks` architecture with zero new database migration; current availability is resolved authoritatively from `catalogue_entries`, `visual_assets`, and `visual_provenance` at save and read time (never exclusively from historical snapshots):

- Published, approved, and rights-cleared entries remain `available`.
- Unpublished and archived entries retain existing owner-scoped saved references marked `availabilityStatus: "unavailable"` with `unavailableReason` and strip image/media/link fields from customer-facing responses.
- New saves of ineligible entries are rejected (`404`).
- New public media authorization (`/v1/catalogue/media/{id}/content`) is denied (`404`).
- Rights-related takedowns (`review_status IN ('rights_check_required', 'rejected')` or blocked `visual_provenance.rights_status`) suppress restricted titles (`"Removed due to rights review"`), images, links, and content in customer-facing responses, including saved snapshots (`content_suppressed: true`, `unavailableReason: "rights_takedown"`).
- Republished entries become available again only after satisfying all eligibility requirements.
- Customers retain full ability to delete (`DELETE /v1/looks/saved/{id}`) unavailable saved references. No automatic deletion of customer save history.
- **Signed URL limitation:** `/v1/catalogue/media/{id}/content` enforces immediate revocation. Previously issued direct presigned R2 URLs (where used by legacy `/v1/visual-catalogue`) remain usable until their short-lived TTL expires (default `900s`).
- **VC-05 acceptance requirements:** Flutter must render unavailable and rights-removed saved-content states cleanly and consume `snapshot.look_id` / `snapshot.collection_code` identity fields.

## DEC-080 - Isolated fresh-install PostgreSQL database authorization (VC-03)

Status: **Approved by the founder (2026-12-29) for VC-03.**

The founder explicitly authorizes creating **only** the isolated database `fansivibe_vc03_fresh_test` inside the existing container `fansivibe-vc03-postgres16` (`127.0.0.1:55433`, PostgreSQL `16.16`, restricted migration role `vc03_test`):

- Pre-checks must verify exact container identity, PostgreSQL version, localhost-only port binding, absence of `fansivibe_vc03_fresh_test`, existing restricted role privileges, and no staging/production connection.
- No additional global privileges may be granted to `vc03_test`.
- No existing database may be modified, reset, truncated, or dropped.
- Run uninterrupted Alembic migration from empty DB to `0053` (never ORM `create_all`).
- Verify migration chain, final revision `0053`, catalogue tables, foreign keys, unique constraints, JSONB columns, indexes, multiple visual assets per visual item, and `saved_looks.look_id -> looks.code` FK contract.
- Leave `fansivibe_vc03_fresh_test` intact after verification.

## DEC-081 - Combined Content Studio (VC-07B.1)

Status: **Approved by the founder (2026-12-29).**

- Consolidate the fragmented 13-screen Admin Studio workflow into an 11-item content-oriented workspace (`Dashboard`, `Products`, `Hairstyles`, `Beard Styles`, `Complete Outfits`, `Style Guides`, `Trends`, `All Content`, `Drafts`, `Bulk Import`, `Advanced Management`).
- Provide one unified **Product Studio** (identity, multi-image gallery & provenance, dynamic category specs, variants, manual HTTPS retailer offers, read-only M3 links, Save Draft / Preview / Submit & Publish) and dedicated **Hairstyle Studio** / **Beard Studio** (noncommercial; no retailer offers required).
- Route submissions through the existing FastAPI catalogue service, PostgreSQL schema (`0053`), and Cloudflare R2 adapter via an idempotent `POST /v1/admin/catalogue/entries/submit` endpoint that preserves review governance, SHA-256 media dedup, and partial-failure safety (incomplete entries are never published).
- Preserve all existing technical management tools under **Advanced Management**. Do not create a parallel catalogue DB, alter M3/M4 contracts, enable scraping, or introduce unauthorized affiliate credentials.

## DEC-082 - CS-UI-01 Founder Approval & CS-06 Final Acceptance (VC-07B.1)

Status: **Approved by the founder (2026-12-29).**

- The corrected Combined Content Studio UI (`admin_studio/public/`) matching `docs/design/combined_content_studio/fansivibe_combined_content_studio_prototype.html` is **founder-approved**.
- Preserve the approved visual design, 12-item navigation, 6-panel creation studios (`01 — IDENTITY` through `06 — FASHION INTELLIGENCE`), image-first content libraries, and live customer-style preview. Do not initiate another redesign.
- CS-06 functional acceptance passed across Admin Studio Brave CDP workflow, isolated PostgreSQL 16 reliability (`fansivibe_vc03_test`, `0053`), `1280x800` / `1440x900` / `390x844` responsive checks, Flutter Web mount + 14-template API verification, and pilot environment readiness (`fansivibe_catalogue_dev`, `0` entries, zero live R2 writes).
- Real catalogue collection (`FV100-001`) and live R2 media uploads require separate explicit founder authorization with verified product facts and authorized assets.


---

## DEC-083 — AFC-01 Architecture Decisions Approved (`AFC-D1` through `AFC-D7`, 2026-12-30)

- **Date:** 2026-12-30
- **Status:** `APPROVED` (Architecture gate PASS; individual source authorization remains `PENDING`; live operational acceptance remains `BLOCKED` until real-source verification.)
- **Note on chronology:** AFC-02 through AFC-05 infrastructure was implemented before formal founder approval; this record formally ratifies the seven AFC-01 decisions without authorizing unapproved external source access, live R2 writes, migrations, or auto-publication.

| ID | Decision | Approved Conditions |
|---|---|---|
| **AFC-D1** | **Multi-source acquisition strategy** | `APPROVED`. Supports authorized affiliate/partner feeds, direct brand/supplier catalogues, and permitted zero-key discovery (prefer zero-fixed-cost). Does **not** authorize individual sources, retailer access, or image redistribution. |
| **AFC-D2** | **Publication operating mode** | `APPROVED`. **Mode 2** default (autonomous → draft → founder approve); **Mode 1** assisted fallback; **Mode 3** auto-publish remains `DISABLED` until AFC-12 PASS + separate authorization. |
| **AFC-D3** | **Local AI vision (`qwen3-vl:4b-instruct`)** | `APPROVED`. Sequential 1-image inference, initial `num_ctx=4096`, bounded output tokens, timeouts, strict JSON validation, evidence-grounded extraction, unknown-field preservation, graceful fallback. **No new model downloads.** |
| **AFC-D4** | **Persistent orchestration** | `APPROVED`. PostgreSQL-backed `acquisition_campaigns` / `acquisition_jobs`. **No Redis, Celery, or microservices** without demonstrated need + approval. |
| **AFC-D5** | **Unified roadmap** | `APPROVED`. Adopt `AFC-02`–`AFC-13`, absorbing `AC-02`–`AC-06` and `WP-05`–`WP-07`. Preserve `WP-01`–`WP-04`; zero duplicate engines. |
| **AFC-D6** | **Control Center placement** | `APPROVED`. Inside existing **Advanced Management**. Preserve `DEC-082` Combined Content Studio design, sidebar, and studios. |
| **AFC-D7** | **Migration `0055` timing** | `APPROVED`. Defer until **AFC-10**; keep `fansivibe_catalogue_dev` at migration **`0054`**. |


---

## DEC-084 — Initial Commercial Operating Strategy: Non-Amazon Discovery + Manual Amazon Affiliate Verification (2026-12-30)

- **Date:** 2026-12-30
- **Status:** `APPROVED` (preserves all seven `DEC-083` decisions; does **not** mark individual source enrollment as approved).
- **Strategy:**
  - Do **not** wait for Amazon **Creators API** eligibility (10 qualifying sales / 30 days) to run autonomous collection.
  - Use **Admitad India** and other authorized sources for autonomous product discovery and acquisition (`AFC-03`–`05`).
  - For **Amazon retailer offers**, the founder opens the original product page, verifies product/variant identity, generates an affiliate link via Amazon Associates SiteStripe, and pastes it into the existing product draft.
  - Unverified Amazon offers are excluded from customer-facing buying links; products with other valid non-Amazon offers remain publishable. When Amazon is the sole commercial offer, verified link confirmation is required before commercial publication.
  - Non-Amazon retailers retain authorized standard HTTPS buying links (or approved affiliate links where available) with no Amazon-specific verification required.
  - Mode 2 founder publication approval preserved; Mode 3 auto-publish stays `DISABLED`.
  - **Zero new migrations required** (reuses `retailers.affiliate_network`, `retailers.affiliate_url_template`, `retailer_offers.affiliate_url`, `catalogue_audit_events`).


---

## DEC-085 — Migration `0055_acquisition_orchestration` Approved for Implementation & Disposable PG16 Testing (2026-12-31)

- **Date:** 2026-12-31
- **Status:** `APPROVED` (repository implementation and disposable PostgreSQL 16 testing ONLY; does **not** authorize applying `0055` to `fansivibe_catalogue_dev`, staging, or production).
- **Scope:** Adds `acquisition_campaigns` and `acquisition_jobs` tables (`0054b_appearance_asset_roles` -> `0055_acquisition_orchestration`, shortened to fit `alembic_version.version_num` `VARCHAR(32)`), ORM models, `orchestration_service.py` with atomic `FOR UPDATE SKIP LOCKED` + lease-token fencing (`populate_existing=True`), Mode 2 default (`mode_3` excluded from CHECK), and Control Center **Campaigns** controls inside existing `DEC-082` Studio -> Advanced Management -> Collection Center.
- **No Redis, Celery, or new microservices.**
- **Rollback warning:** `downgrade()` drops both tables and is destructive for any stored campaign/job rows.
