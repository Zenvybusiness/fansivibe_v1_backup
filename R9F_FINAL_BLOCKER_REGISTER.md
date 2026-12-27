# R9F Final Blocker Register

| ID | Existing mechanism | Missing requirement | Affected features | Recommended resolution | Founder authorization? |
|---|---|---|---|---|---|
| B1 | `SharedDecisionSession`, R9F-A/B/C D6/D7, isolated development injection | Customer route wiring, release evidence, Module 5 quality acceptance and eligibility | Home, Discover, Stylist, Wardrobe | Complete evidence review and a separately gated production-readiness decision; then wire approved routes to the shared session | **Yes** for activation/release |
| B2 | Profile and UserState fields; explicit `ExplicitStylePreferences`; existing Profile version listeners | Remaining Flutter runtime verification; no supported-field refresh gap found | Home, Discover, Stylist, Wardrobe | Preserve hard/soft semantics; complete Flutter test verification and retain the shared field matrix | Yes only for new ranking policy |
| B3 | `StylePreferencePatch`, `RecommendationExclusionsPatch`, owner-scoped wardrobe repo, catalog ID query, JSONB `recommendation_exclusions` | Dedicated Flutter catalog-item detail toggle; arbitrary-text exclusions remain unsupported | All recommendation paths | Keep exact UUID contract and owner check; add catalog toggle only in an existing product detail surface | No for current contract; yes for free-text semantics |
| B4 | K10.3 measurement adapter, Wardrobe/Product JSONB attributes, D2.6/D3 fit gates | Persistence/variant update contract and evidence-backed ease comparison; customer fit remains blocked | Wardrobe, Stylist, Home | Complete item-specific measurement input/write support and separately authorize any live fit use | **Yes** for live use |
| B5 | K11 `FlexibleOutfitFormula`, `OutfitRecommendations.substitutions(slot)`, typed `ValidatedSubstitution` | Validated mappings are not present in K11; targeted replacement is limited to already generated complete alternatives | Outfit builder, Wardrobe, Stylist | Keep parser fail-closed; collect/review mappings under K11 governance before targeted retrieval consumes them | **No** for current direction; evidence review required |
| B6 | Existing DQR ranking, D5 dimensions, D6 component preference tie-break | Supported activity can break exact compatibility/price/preference ties; maintenance has no positive evidence-bearing candidate outcome | Discover, Complete Looks, Home | Retain activity tie-break; add maintenance/context factors only after evaluator exposes verified candidate findings | **No** for direction; yes for any extra score weight |
| B7 | Signed K13 continuation, temporary interaction answers, D1 `RequestContext` projection | Projected request context is returned by K13 but is not consumed by Complete Looks, Home, For You or Stylist routes | Home, Discover, Stylist, Complete Looks | Connect continuation-bound context to shared D6 request orchestration without persisting answers | **No** for approved direction; route contract work remains |
| B8 | K14.1–K14.3 trend observation/evaluation | Authorized live/dated observation sources, freshness lifecycle, evidence and market coverage | Discover Trending/For You, Home suggestions | Authorize sources and review policy; connect only current supported observations | **Yes** (provider/source/release) |
| B9 | Resolver eligibility and K8–K14 gates | Evidence review, publication/customer eligibility and trust anchor for production use | Every customer-facing knowledge path | Complete domain review and eligibility promotion through governed workflow; keep draft records isolated | **Yes** |
| B10 | `BehavioralEvidenceReader`, `PreferenceSuggestions`, `LearningControls`, D4.5 behavioral evaluator | Passive multi-source inferred-profile persistence and promotion policy; current product-save suggestion cycle requires customer review | Home, Discover, Stylist, Wardrobe | Keep reviewed favorite suggestion flow; no silent promotion or new learning source under DEC-061 | **Yes** for broader sources/promotion |
| B11 | Existing `test_ffo_corpus.py` published-digest assertion | Expected digest is stale relative to authoritative corpus; known assertion failure predates R9F-D | CI / corpus verification | Review the recorded source digest and update the assertion only after authoritative corpus provenance is verified | **Yes** for baseline acceptance if digest changes |
| B12 | Module 5 quality contracts and route-level tests | Consolidated production quality suite and actual app-route coverage for the shared cycle | All five tabs | Run the approved route suite, DB-backed tests where configured, Flutter integration and production/staging rejection checks before release | **Yes** for release acceptance |
| B13 | Archive registry and previous R9F checkpoint | Current registry lists 33 batches while inherited checkpoint says 34 | Knowledge integrity reporting | Reconcile from tracked registry/history and document the missing/superseded archive state; do not fabricate or restore an archive | No, unless historical data must be restored |

## Immediate status

## FC-03 - Practical decision intelligence (2026-12-27)

- **B4 partial:** backward-compatible measurement provenance fields are accepted from existing catalog and wardrobe `attributes` JSONB (`measurements` array) without schema migration. Customer-reported/manufacturer/verified/synthetic provenance, date, variant and uncertainty are preserved. Existing physical-fit evaluator remains descriptive/unknown and does not calculate fit or become customer eligible; no ease comparison, product write contract or isolated DB migration was executed.
- **B5 partial:** explicit `validated_substitutions` mappings require verified review state, customer eligibility, role, original/replacement category and evidence references. Existing Complete Looks `substitutions(slot)` continues to return fully re-evaluated alternatives changing one slot and now supports excluding a requested item. No existing K11 mapping met the new contract, so no draft/prose mapping entered customer decisions and no formula-driven targeted replacement was claimed.
- **B6 partial:** after existing compatibility/price/component and explicit-preference ordering, an exact tie may resolve to the candidate with an exact supported activity tag; D7 names that influence only when it changed the selected result. Existing fields do not provide a positive, provenance-qualified maintenance suitability outcome, so maintenance and eligible trend/context tie-breaks remain unconnected. No score weight was added.
- **B7 partial:** K13 now asks for a missing occasion and a missing budget when materially absent; its existing signed, owner-bound continuation re-evaluates temporary answers and returns an additive D1 request-context projection with answer provenance. Answers remain ephemeral and do not write profile state. Other feature routes do not yet consume that projection, so cross-feature recommendation re-evaluation remains open.
- Final combined affected suite: **168 passed, 1 failed**. The only failure is the previously known B11 published corpus digest assertion (`ebc7d76e...` expected; `5cf27f67...` actual); it was not changed. Pytest also warned that its cache directory is not writable. No shared/production migration, knowledge promotion, production fit activation, commit or push.

- FC-01 corrected the R9F-D mistake: ordinary `dislikedColors` no longer filters Home or owned-outfit candidates. Explicit category and material exclusions remain hard filters.
- Existing Home preferred-color tie-break, candidate scoring, feasibility, ownership, and customer isolation are unchanged.
- The exact Home matched test passed. Final combined integration suite: **51 passed, 20 skipped** (database-dependent cases unavailable in this environment).
- FC-01 affected suite: **48 passed** in 350.06 seconds, including Discover/D6 dislike counterfactuals and Home/owned-outfit exclusion tests.
- No knowledge activation, schema change, new ranking weight, or production route activation was performed.

### FC-01 residual blockers

- B2 still covers feature-to-field support and refresh consistency; color dislike is now aligned as non-hard across Home/owned outfits, Discover, and D6.
- B3 still covers individual-item and arbitrary-text exclusions. Category and material exclusions remain supported; no item-level contract was added.
- B13 remains a historical count discrepancy: the active registry has 33 batches and no enumerated prior 34-batch manifest was found. Current 33 registered archive files remain present and verified; no archive was modified.

## FC-02 - Customer intelligence (2026-12-27)

- Added canonical `excludedColors`, separate from ordinary `dislikedColors`, and routed it through Profile, Home, For You, owned outfits, Complete Looks, AI Stylist/adaptive filtering, and trend evaluation. AI Stylist and trend evaluation no longer treat ordinary dislikes as hard exclusions.
- Added `recommendationExclusions` profile PATCH with stable wardrobe/catalog UUID arrays, profile-version concurrency, owner-scoped wardrobe validation, and catalog existence validation. Stored in existing JSONB; no migration. For You and Complete Looks also accept request-only item exclusions and union permanent exclusions. Wardrobe detail provides a saved-item toggle. Item filters do not expand to neighboring categories.
- Existing Profile-version refresh listeners are present in Home, Discover For You, Complete Looks, Wardrobe, and Profile. No duplicate refresh service was added.
- Existing favorite learning remains opt-in/cutoff and owner-scoped. Three distinct current catalog saves create a suggestion; only customer acceptance writes an explicit preference with provenance. The next For You context sees it. No passive durable inferred-profile promotion or new signal source was added under DEC-061.
- Recorded DEC-055 through DEC-061 once each using the founder-approved wording preserved in the FC-02I integration checkout. DEC-058 does not approve the -10.0 score for production.
- Focused final backend tests: **23 passed, 1 skipped**; one directly affected adaptive item-only exclusion regression was fixed and its test passed. Earlier broad FC-02 run: **147 passed, 21 skipped, 1 known stale digest failure (B11)**. Expected digest remains unchanged.
- Flutter test runner produced no output and no test result; separate process inspection returned Access denied. Flutter runtime verification remains outstanding. No archive/knowledge changes, DB migration, production activation, commit, or push.

### FC-02 residuals

- **B2:** Existing field behavior and screen refresh paths are connected; Flutter execution could not be verified.
- **B3:** Backend/API and recommendation filtering cover stable item IDs. Catalog item exclusions have no dedicated Flutter detail toggle; arbitrary free-text exclusions remain unsupported.
- **B10:** The existing reviewed favorite-suggestion cycle is verified. Automatic multi-source inferred-profile persistence is not authorized by DEC-061 and remains out of scope.
- **B11:** Published corpus digest test expects `ebc7d76e...` and observed `5cf27f67...`; keep unchanged pending provenance verification.
