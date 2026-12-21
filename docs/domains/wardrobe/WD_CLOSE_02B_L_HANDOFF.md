# WD-CLOSE-02B-L — Linux receiver-side handoff

**Prepared by:** WD-CLOSE-02B-W (Windows), 2026-12-21.
**Status:** Preparation only. No Linux implementation was executed.
**Synchronization warning:** do not assume the friend's current branch or commit matches this Windows working tree. See §12.

---

## 1. Shared contract and exact new fields

The Windows-side contract lives in
`newproject/flutter_application_1/lib/features/wardrobe/domain/wardrobe_styling_context.dart`.
It rides on the existing go_router `extra` map; it is not a new navigation system.

Route payload keys (all values strings):

| Key | Meaning | Legacy receiver behavior |
|---|---|---|
| `preferredItemId` | First mandatory owned garment ID | Already read by `BuildOutfitScreen` |
| `requiredItemIds` | Comma-separated mandatory owned garment IDs, deduplicated | Ignored |
| `occasion` | Occasion code (`casual`, `interview`, `date`, `wedding`, `office`, `party`) | Already read as `initialOccasion` |
| `eventId`, `eventTitle` | Owned event context | Already read |
| `weatherContext` | Explicit weather code (`rain`, `snow`, `drizzle`, `thunderstorm`) | Ignored |
| `stylingGoal` | Customer free-text goal | Ignored |
| `referenceId`, `referenceSource` | Discovery look (`discovery`) or saved historical outfit (`saved`) identity | Ignored |
| `returnDestination` | Route name to return to | Ignored |

Rules: mandatory anchors are constraints, not advisory preferences; a catalog reference is never an owned ID; absent fields stay absent; no Profile or other sensitive data is placed in the URL or in persistent route parameters.

## 2. Required sender behavior (already implemented on Windows)

- `WardrobeStylingContext(requiredItemIds: ...)` serializes all anchors and context.
- Studio handoff uses it (`wardrobe_experience_screen.dart`, `openStylist`). When more than one garment, weather, goal or reference is present, the current receiver limitation dialog is retained rather than silently dropping context.
- Details, matching and add-item senders use the same typed payload with one anchor.
- `/wardrobe` parses `WardrobeStylingContext.fromRouteExtra(state.extra)` and passes context into Studio/Recreation/Occasion/Insights (occasion code→label, event, weather, goal, Discovery reference).

## 3. Receiver files and methods requiring changes

1. `lib/features/outfit_builder/presentation/build_outfit_screen.dart`
   - Constructor: add `requiredItemIds`, `weatherContext`, `stylingGoal`, `referenceId`, `referenceSource`, `returnDestination`.
   - `initState` anchor resolution (currently single `_anchorItemId` at lines ~92–95 and ~148): resolve and validate **every** anchor.
   - Anchor remove/replace interactions must preserve the remaining anchors.
   - Push to generation (line ~336) must forward the full context.
2. `lib/features/outfit_builder/presentation/outfit_generation_screen.dart`
   - `_fetchOutfits` (lines ~99–135) already sends `requiredItemIds: [preferredItemId]`; accept the full list and send it, and keep `preferredItemIds` consistent.
3. `lib/app/router/app_router.dart` build-outfit route (lines ~418–433)
   - Parse all new keys and pass them to `BuildOutfitScreen`.
4. `lib/features/outfit_builder/presentation/outfit_recommendation_screen.dart`
   - Regeneration/swap must preserve every mandatory anchor; never substitute a different garment for a mandatory one; reject the same physical garment in two slots.
5. `lib/features/stylist/presentation/stylist_screen.dart` and the assistant chat receiver
   - Only if the Stylist chat (not the Builder) becomes a handoff target. Current Wardrobe sender targets `buildOutfit`; do not build a second AI Stylist receiver.
6. Return navigation: consume `returnDestination` where a route stack exists; otherwise keep plain back behavior.

## 4. Mandatory garment ownership validation

For each anchor ID: resolve against the current authenticated owner's wardrobe; reject missing, deleted or foreign IDs (404-equivalent, never a silent replacement); discard stale account responses; preserve all valid anchors on retry, regeneration and swaps. Guest/local IDs must not be sent to authenticated endpoints.

## 5. Multi-anchor preservation

Generation, retry, regeneration and slot swaps must carry `requiredItemIds` unchanged. The backend already accepts `requiredItemIds` (`backend/app/api/schemas/outfits.py`) and rejects foreign/deleted anchors. Do not treat output `selectedItemIds` as input anchors.

## 6. One-piece composition support

The backend generator, scorer and draft evaluator already support `one_piece` as a core garment. The receiver must:
- keep a one-piece anchor as `one_piece` (never coerce it into tops or bottoms);
- offer one-piece as its own Studio slot;
- treat one-piece as satisfying the core (top+bottom is the alternative);
- prevent the same physical garment from filling two slots;
- keep secondary-classification membership separate from slot eligibility.

## 7. Occasion, event, weather, goal and reference handling

Pass through to the generation request where the existing contract supports it (`occasion`, `eventId`, `weatherContext`, query/goal, reference). Do not invent missing values. The reference identity is inspiration, not ownership.

## 8. Return navigation

Preserve the existing stack; `returnDestination` is advisory. Account switch must invalidate the open screen and any pending result.

## 9. Account-switch and stale-response protection

Key screens by `AuthSession.authVersion` (existing pattern), capture the epoch before async work, and discard results from a previous account.

## 10. Existing Outfit Builder compatibility

Keep `preferredItemId` working for old callers. `OutfitGenerationScreen` already converts a single anchor to `requiredItemIds`, so the change is additive. No redesign of the preference grid.

## 11. Required integration tests

- Single and multiple anchors, deduplicated.
- One-piece anchor and one-piece composition.
- Foreign/deleted anchor rejected; retry preserves intent.
- Occasion/event/weather/goal/reference round-trip.
- Account switch during generation.
- Return destination.
- Separates regression.
- Saved-look historical compatibility.
- Mandatory anchor never replaced by a swap.

## 12. Synchronization requirements

Before starting on Linux:
1. Confirm a founder-designated commit containing WD-CLOSE-02A, WD-CLOSE-02A-R1 and WD-CLOSE-02B-W.
2. Compare the Linux tree with the Windows tree for the files in §3; do not assume the friend's branch matches.
3. Ensure migration `0046` is present and applied in the isolated PostgreSQL environment (WD-CLOSE-03A owns execution).
4. Re-run the Windows sender tests on the synchronized tree before receiver work.

## 13. Home and Discovery sender dependencies

- Home-owned senders to coordinate: `home_foundation_screen.dart:181` (wardrobe task), `:185` (`HomeDestination.wardrobe`), `:549` (`goNamed(RouteNames.wardrobe)`); `home_screen.dart:1049` and `:1443` (`goNamed(RouteNames.wardrobe)`); `first_time_home_screen.dart:122`.
  Required change: pass `WardrobeStylingContext(...).toRouteExtra()` with occasion, event, weather, goal, required owned IDs and return destination. Shell-branch `goNamed` may not carry `extra`; the founder must choose push-with-context versus branch reset.
- Discovery: no Wardrobe recreation sender currently exists in the Discovery feature. Required: an action in `lib/features/discover/presentation/look_details_screen.dart` that pushes `/wardrobe` with `referenceId`, `referenceSource: 'discovery'`, return destination. Wardrobe reception is already implemented.
- Profile: no change required; Wardrobe evaluation already uses owner-scoped `ContextBuilder` and privacy gates, and refreshes on `UserSession.profileVersion`.

## 14. Men's-fashion product scope

Current customer product targets men's fashion. Entry options prioritize jumpsuits, overalls, coveralls, boiler suits, dungarees and rompers; a dress remains factually recognizable and is never rejected solely by gender. Receivers must not add gender-based eligibility filters or unsupported cultural classifications. Extensible architecture is preserved.

## 15. Overlapping shared backend changes

None required for receiver work beyond what already exists: `requiredItemIds` is in the outfit request schema, and one-piece/brown/attributes are supported by the wardrobe and composition backend. Any additional change needs founder approval.

## 16. Outstanding blockers

- Protected receiver implementation (Outfit Builder/Stylist) is not authorized on Windows.
- Home and Discovery sender changes are protected-feature work requiring coordination.
- Migration `0046` execution and PostgreSQL verification belong to WD-CLOSE-03A.

## Linux receiver implementation follow-up

WD-CLOSE-02B-L implements the Builder receiver and Wardrobe reference entry.
The current composition API consumes occasion, weather, query and required IDs.
Event and reference identity remain in the client context and new saved
snapshots. Home and Discovery sender changes require their owners' approval.
See [the Linux implementation report](WD_CLOSE_02B_L_REPORT.md) for the
remaining sender handoff and verification limits.
