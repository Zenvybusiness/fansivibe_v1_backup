# FC-02 - Customer Intelligence Closure

Date: 2026-12-27

## Result

FC-02 implements a distinct explicit color exclusion, stable per-item exclusions, request-scoped item exclusions, and the missing AI Stylist ordinary-dislike correction. Existing owner-scoped, review-gated favorite learning now has a regression that follows an accepted suggestion into the next For You context. No database migration was needed: the profile already stores preferences in JSONB.

DEC-055 through DEC-061 were present in the preserved FC-02I integration worktree and absent from the pulled `main`. Their founder-approved wording is now recorded once each in `DECISIONS.md`. DEC-058 explicitly does not approve production use of the -10.0 score.

## Preference contract and consumers

- `dislikedColors`, `dislikedPatterns`, and `dislikedAesthetics` are ordinary preferences. They do not remove a candidate or fail-close AI Stylist.
- `excludedColors`, `excludedMaterials`, `excludedGarmentCategories`, and `neverRecommendAesthetics` are separate explicit hard constraints. `excludedColors` uses the existing canonical color vocabulary and Profile control.
- `recommendationExclusions` carries stable UUID arrays: `wardrobeItemIds` and `catalogItemIds`. PATCH requires `expectedVersion`; submitted wardrobe IDs are checked with the owner-scoped wardrobe repository, and catalog IDs are checked against existing product IDs. Foreign and unknown wardrobe IDs are rejected with the same validation result. Existing JSONB stores the contract; no migration or shared database write was made.
- Permanent item exclusions are consumed in Home Today Look, owned-outfit generation, Wardrobe composition, Complete Looks, For You, and AI Stylist/adaptive wardrobe filtering. The wardrobe detail screen exposes a toggle for a saved server-owned item. Catalog IDs can be set through the profile API contract; a dedicated catalog-item detail toggle is still absent.
- Request-scoped catalog exclusions are accepted by For You and Complete Looks and union with permanent exclusions for that request. They are not saved. Existing temporary color and aesthetic request behavior remains separate; an aesthetic override cannot remove permanent exclusions.
- Existing Profile version listeners already refresh Home, Discover For You, Complete Looks, Wardrobe, and the preference screen after a successful profile write. Backend requests resolve current profile state per call.

## Learning cycle and limits

The existing supported learning cycle is: authenticated product save/unsave event with an unambiguous timestamp -> owner-scoped `BehavioralEvidenceReader.favorite_transitions` -> current and fresh catalog attributes -> a deterministic suggestion after three distinct active product targets -> customer accept/dismiss -> versioned profile write with acceptance provenance -> next For You context reads the accepted explicit preference.

This is customer-reviewed learning. A passive signal does not mutate a durable inferred profile. Acceptance records an explicit customer preference; the evidence source and acceptance are retained in suggestion provenance. This preserves DEC-061, consent/cutoff behavior, explicit preference priority, correction/removal, customer isolation, and deduplication. Saved looks, wear, broad feedback, and other behavioral evidence continue to inform the existing behavioral evaluator but do not automatically become inferred profile preferences. Expanding those sources or introducing a separate persisted inferred-preference store remains blocked by the approved policy boundary.

## Ten scenario results

| # | Scenario | Verified behavior | Result |
|---|---|---|---|
| 1 | Ordinary disliked vs explicitly excluded color | A disliked navy item remains eligible; the same color in `excludedColors` is filtered. Trend evaluation also no longer treats ordinary color dislikes as hard exclusions. | Pass |
| 2 | Permanent aesthetic exclusion | Existing `neverRecommendAesthetics` remains distinct and enforced by For You/Complete Looks and applicable outfit filtering. Existing request override tests continue to guard it. | Pass; reused implementation |
| 3 | One wardrobe item | Profile PATCH validates ownership, then consumers exclude only that UUID. Neighboring items in the same category remain eligible. | Pass in contract/filter tests |
| 4 | Temporary request override | For You and Complete Looks accept request-only catalog/wardrobe IDs; permanent exclusions remain unioned. Request overrides are not written to profile. Existing aesthetic override remains temporary. | Pass |
| 5 | Profile change refresh | Successful versioned writes are returned and existing feature listeners refresh Home, Discover, Complete Looks, Wardrobe, and Profile. | Existing path verified; no new listener needed |
| 6 | Repeated behavior | Three distinct current product saves yield a suggestion. Accepting the color suggestion stores the user-reviewed preference; a newly resolved For You context contains navy. | Pass; integration regression added |
| 7 | Explicit correction priority | Existing opposite-polarity checks and explicit merge semantics prevent a conflicting suggestion from replacing an explicit dislike/correction. | Pass; existing coverage |
| 8 | Learning disabled | Suggestion reads return no candidates and do not mutate profile when learning controls disallow learning. | Pass; existing coverage |
| 9 | Duplicate behavior | Duplicate/replayed events for the same product do not satisfy the three-distinct-target condition or inflate suggestion evidence. | Pass; existing coverage |
| 10 | Customer isolation | Evidence queries and suggestion IDs are owner-scoped; foreign review fails without profile mutation. | Pass; existing coverage |

## Verification

- Focused final backend counterfactual set: **23 passed, 1 skipped**. The skip is the existing database-gated case. A directly affected adaptive-filter test first exposed the item-ID-only early return; that root cause was corrected and the individual test passed (**1 passed**), followed by the focused set above.
- The earlier FC-02 broad affected run completed **147 passed, 21 skipped, 1 failed**. Its only failure was the existing stale published corpus digest assertion in `test_k14_trend_evaluation.py::test_X_published_corpus_digest_preserved` (expected `ebc7d76e...`, actual `5cf27f67...`). The expected digest was not changed. This remains B11.
- Backend `compileall` passed. `git diff --check` passed (Git only emitted existing LF/CRLF notices).
- Flutter tests did not produce a test result. `flutter test` and `flutter --version` remained silent; the redirected retry had a `cmd` launcher but no Flutter/Dart process and empty stdout/stderr, so it was stopped. This is not counted as a failed Flutter test. A separate `Get-CimInstance Win32_Process` process-inspection command returned Access denied. Flutter verification remains outstanding.
- No knowledge/archive changes, migrations, production activation, or shared database writes. The pre-existing edits to `backend/app/infrastructure/external/pixabay_provider.py` and `backend/tests/test_pixabay_provider.py` were preserved.

## Closure status

- **B2: Mostly closed for existing supported fields.** Hard/soft semantics now agree across Home, For You, Complete Looks, AI Stylist, Wardrobe, and trend evaluation; existing client refresh listeners cover the affected screens. Flutter runtime verification remains outstanding.
- **B3: Backend/API closed for colors, aesthetics, category, material, and individual UUID exclusions.** Owner validation and candidate consumption are in place. A dedicated catalog-detail toggle is still missing from Flutter; the versioned profile API contract is available.
- **B10: Closed for the existing reviewed favorite-suggestion cycle and safeguards.** Passive signals do not update a durable inferred preference. Broader signal-to-inferred-profile promotion remains unauthorized by DEC-061 and is not claimed as implemented.

## Recommended FC-03 scope

Start with the already approved DEC-056 measurement contract: compatible, provenance-bearing customer and item measurements plus construction/ease context. Define the input contract and evaluator findings first. Keep unavailable or incompatible measurements unknown. Do not add executable K11 substitutions, new ranking weights, or clarification-answer contracts as part of the fit slice; those remain DEC-057 through DEC-059 work.
