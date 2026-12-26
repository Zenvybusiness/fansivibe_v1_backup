# R9F Final Blocker Register

| ID | Existing mechanism | Missing requirement | Affected features | Recommended resolution | Founder authorization? |
|---|---|---|---|---|---|
| B1 | `SharedDecisionSession`, R9F-A/B/C D6/D7, isolated development injection | Customer route wiring, release evidence, Module 5 quality acceptance and eligibility | Home, Discover, Stylist, Wardrobe | Complete evidence review and a separately gated production-readiness decision; then wire approved routes to the shared session | **Yes** for activation/release |
| B2 | Profile and UserState fields; explicit `ExplicitStylePreferences` | Uniform per-feature support and invalidation/refresh contract for changed preferences | Home, Discover, Stylist, Wardrobe | Define a small feature-to-field support matrix and ensure screens refresh after profile save; do not silently broaden ranking policy | Yes if new preference policy is needed |
| B3 | Existing exclusion category/material/color fields | Individual-item and arbitrary-text exclusion identity/contract | All recommendation paths | Keep category/material/color semantics explicit; authorize and define item-level identity only if product needs it | Yes for contract expansion |
| B4 | POL-14 and D2.6/D3 garment evaluators | Trusted, compatible customer and product measurements/ease plus approved fit-use policy | Wardrobe, Stylist, Home | Resolve POL-14/POL-13/POL-15/POL-19, measurement provenance and item measurement contracts before physical-fit use | **Yes** |
| B5 | K11 `permitted_substitutions` descriptive values | Typed original/replacement/role/conditions/constraints/evidence mapping | Outfit builder, Wardrobe, Stylist | Govern a structured substitution representation and review executable mappings; do not infer from prose | **Yes** (governance/representation) |
| B6 | D5 component findings and existing D6 tie-breaks | Approved aggregation/ranking policy for aesthetic, maintenance and other soft dimensions | All ranked outfit features | Approve explicit precedence or weights per dimension; retain hard holds above preferences | **Yes** |
| B7 | D7 missing-information fields | Typed clarification question, answer, provenance and re-evaluation contract | Stylist, Wardrobe, appearance workflows | Define a bounded clarification interaction and answer schema; keep unknowns unknown meanwhile | **Yes** for product/API contract |
| B8 | K14.1–K14.3 trend observation/evaluation | Authorized live/dated observation sources, freshness lifecycle, evidence and market coverage | Discover Trending/For You, Home suggestions | Authorize sources and review policy; connect only current supported observations | **Yes** (provider/source/release) |
| B9 | Resolver eligibility and K8–K14 gates | Evidence review, publication/customer eligibility and trust anchor for production use | Every customer-facing knowledge path | Complete domain review and eligibility promotion through governed workflow; keep draft records isolated | **Yes** |
| B10 | Existing `feedback_events`, learning signals and `LearningControls` | Explicit product policy for when behavioral signals become durable explicit preferences | Home, Discover, Stylist, Wardrobe | Preserve current opt-in/cutoff behavior unless a learning policy is approved; explain/allow correction if expanded | **Yes** |
| B11 | Existing `test_ffo_corpus.py` published-digest assertion | Expected digest is stale relative to authoritative corpus; known assertion failure predates R9F-D | CI / corpus verification | Review the recorded source digest and update the assertion only after authoritative corpus provenance is verified | **Yes** for baseline acceptance if digest changes |
| B12 | Module 5 quality contracts and route-level tests | Consolidated production quality suite and actual app-route coverage for the shared cycle | All five tabs | Run the approved route suite, DB-backed tests where configured, Flutter integration and production/staging rejection checks before release | **Yes** for release acceptance |
| B13 | Archive registry and previous R9F checkpoint | Current registry lists 33 batches while inherited checkpoint says 34 | Knowledge integrity reporting | Reconcile from tracked registry/history and document the missing/superseded archive state; do not fabricate or restore an archive | No, unless historical data must be restored |

## Immediate status

- FC-01 corrected the R9F-D mistake: ordinary `dislikedColors` no longer filters Home or owned-outfit candidates. Explicit category and material exclusions remain hard filters.
- Existing Home preferred-color tie-break, candidate scoring, feasibility, ownership, and customer isolation are unchanged.
- The exact Home matched test passed. Final combined integration suite: **51 passed, 20 skipped** (database-dependent cases unavailable in this environment).
- FC-01 affected suite: **48 passed** in 350.06 seconds, including Discover/D6 dislike counterfactuals and Home/owned-outfit exclusion tests.
- No knowledge activation, schema change, new ranking weight, or production route activation was performed.

### FC-01 residual blockers

- B2 still covers feature-to-field support and refresh consistency; color dislike is now aligned as non-hard across Home/owned outfits, Discover, and D6.
- B3 still covers individual-item and arbitrary-text exclusions. Category and material exclusions remain supported; no item-level contract was added.
- B13 remains a historical count discrepancy: the active registry has 33 batches and no enumerated prior 34-batch manifest was found. Current 33 registered archive files remain present and verified; no archive was modified.
