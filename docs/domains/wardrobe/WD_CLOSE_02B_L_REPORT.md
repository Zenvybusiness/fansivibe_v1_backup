# WD-CLOSE-02B-L — Receiver integration

**Status** — Receiver implementation complete within the existing contracts. Protected Home and Discovery sender edits remain pending ownership authorization.

The pre-edit recovery checkpoint is
`/home/tony/.codex/visualizations/2026/12/21/01a298dd-8bf7-76d0-b1fc-877c0672d45a/wardrobe-02bl-kpMFFe`.
Its SHA-256 manifest verified successfully.

## Implementation

- The existing build-outfit route accepts `WardrobeStylingContext` and legacy single-anchor extras. Builder resolves every deduplicated mandatory ID against the active owner's wardrobe, blocks unavailable or incompatible selections, and retains the full list on retry and regeneration.
- Context-bearing Builder sessions are invalidated on account changes. Swap sheets discard prior-account state. Swap requests pin all mandatory IDs. Returned candidates and swaps are checked for missing or duplicate garments. Account-version checks discard stale resolution, generation and swap results.
- One-piece remains a distinct primary slot. Existing separates, footwear, layers and accessories remain supported. Backend slot normalization now accepts `one_piece` for candidate lookup and swaps.
- Occasion and weather reach composition. The styling goal is included in the existing query, with its length limit enforced. Event and reference identity/provenance are retained in the typed route context and new saved snapshots. The compose and swap APIs have no dedicated event or reference fields, so those fields do not influence their scoring. Existing Wardrobe draft evaluation continues to use its supported event and Discovery fields.
- New saves retain the original server snapshot plus explicit styling context. Historical snapshots are unchanged. Regeneration avoids the legacy fallback when it would lose context.
- Back prefers the existing stack. Without one, only known Home, Discovery or Wardrobe destinations are accepted, with Stylist as the fallback.
- Wardrobe recreation resolves incoming Discovery or saved references through the existing governed client. Catalog identity never becomes an owned anchor.

## Gap status

- **GAP-01** — Wardrobe-to-Builder context handoff implemented. Dedicated event/reference scoring remains unsupported by the composition contract.
- **GAP-02** — Mandatory multi-anchor receiver and preservation implemented, using existing backend ownership validation.
- **GAP-20** — Wardrobe reception is ready. Home sender coordination remains pending. Discovery sender integration also awaits ownership authorization.

## Protected sender handoff

Home owners can update the existing wardrobe actions in
`lib/features/home/presentation/home_foundation_screen.dart` (wardrobe task and overview action), `home_screen.dart` (wardrobe actions), and `first_time_home_screen.dart`. Pass `WardrobeStylingContext(...).toRouteExtra()` through a stack-preserving `pushNamed(RouteNames.wardrobe, extra: ...)` where daily guidance or event context exists. Carry only actual occasion, event, weather, goal and owned IDs, with `returnDestination: RouteNames.home`. Confirm shell navigation behavior with the Home owner.

Discovery owners can add the existing recreate action in
`lib/features/discover/presentation/look_details_screen.dart` using `pushNamed(RouteNames.wardrobe, extra: WardrobeStylingContext(referenceId: look.id, referenceSource: 'discovery', returnDestination: RouteNames.discover).toRouteExtra())`. Wardrobe opens recreation after loading its own items and resolves the reference through its existing governed endpoint. Preserve unavailable-match handling. No catalog ID belongs in `requiredItemIds`.

## Verification

Flutter expert and declarative-routing skills were applied within the existing architecture.

- Focused Flutter suites — 111 passed. Includes context navigation, duplicate normalization, unavailable anchors, account changes during resolution and composition, regeneration, swaps, saved flows, Wardrobe and Discovery reference reception.
- Focused backend 02A/R1, swap, matching and draft tests — 72 passed, one existing Starlette/httpx deprecation warning.
- Targeted Flutter analysis — no issues. `git diff --check` passed.
- Tests used offline fixtures. No migration, live database, provider activation, native acceptance or infrastructure work was performed.

## Remaining dependencies

Obtain Home and Discovery owner authorization for the sender edits. Dedicated event/reference consumption in composition would require a separately approved API extension if needed. WD-CLOSE-03A remains responsible for isolated PostgreSQL, live AI and native acceptance. No knowledge or decision architecture was changed.

## Files changed

CURRENT_STATE.md
backend/app/application/outfits.py
backend/tests/test_p1_1_outfit_swap.py
docs/domains/wardrobe/WD_CLOSE_02B_L_HANDOFF.md
newproject/flutter_application_1/lib/app/router/app_router.dart
newproject/flutter_application_1/lib/features/outfit_builder/data/outfit_models.dart
newproject/flutter_application_1/lib/features/outfit_builder/presentation/build_outfit_screen.dart
newproject/flutter_application_1/lib/features/outfit_builder/presentation/outfit_generation_screen.dart
newproject/flutter_application_1/lib/features/outfit_builder/presentation/outfit_recommendation_screen.dart
newproject/flutter_application_1/lib/features/outfit_builder/presentation/widgets/outfit_builder_widgets.dart
newproject/flutter_application_1/lib/features/outfit_builder/presentation/widgets/outfit_slot_swap_sheet.dart
newproject/flutter_application_1/lib/features/wardrobe/presentation/wardrobe_experience_screen.dart
newproject/flutter_application_1/lib/features/wardrobe/presentation/wardrobe_screen.dart
newproject/flutter_application_1/test/outfit_builder_screens_test.dart
newproject/flutter_application_1/test/wardrobe_d5_integration_test.dart
newproject/flutter_application_1/test/wardrobe_receiver_context_test.dart
docs/domains/wardrobe/WD_CLOSE_02B_L_REPORT.md

Paths above include the updated current-state and handoff records. Existing local acceptance evidence remains untouched.
