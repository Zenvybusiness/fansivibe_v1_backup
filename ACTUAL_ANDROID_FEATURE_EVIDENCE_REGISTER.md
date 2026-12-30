# Actual Android Feature Evidence Register — Working Reconciliation

Date: 2026-12-30. Device: Samsung SM_A125F, Android 12. Test backend: development API on `127.0.0.1:8000`, PostgreSQL 16 database `fansivibe_catalogue_dev`. This file records only actions observed in the current physical-phone acceptance chain.

## Authority and counting rule

`docs/expected_product/features/01_FEATURE_INVENTORY.md` identifies its 227 IDs as provisional working-inventory IDs, says exact approved-design reconciliation is pending, and explicitly says they are not one-to-one UI or backend operations. Later completion reports claiming 227/227 complete conflict with that normative limitation. This ledger does not certify those claims or change D05. The current founder request authorizes connectivity repair and actual feature verification; explicit deferred gates remain deferred.

`OBSERVED` means the named customer operation and a useful result were directly seen on the physical device, with the evidence key described below. `PARTIAL` means only a limited/fallback state was observed or the result/persistence was incomplete. `NOT DEMONSTRATED` means this run has not exercised it on the phone. Historical unit or isolated tests do not change these statuses.

## Evidence keys

- `EV-AND-001`: On-device account registration, sign-out/login, two Wardrobe additions, Build Outfit with persisted items, save recommendation, My Looks refresh, AI Stylist Show my wardrobe with matching item IDs, cold relaunch, Home Today’s Look and My Looks restoration. PostgreSQL verified two wardrobe rows and one saved-look row containing both IDs.
- `EV-AND-002`: Discover For You opened with sparse-context copy; Trends showed editorial content; query text entry was observed. Search result behavior was not established.
- `EV-AND-003`: Discover Clothing opened and showed explicitly labeled prototype fixtures. PostgreSQL `catalogue_entries` count was 0 total / 0 approved and published, explaining the absent live section. External source enrollment/population was not authorized by the inspected decisions.
- `EV-AND-004`: Through the item edit UI, the test garment name was changed to the single-token `NavyCottonTee`; PostgreSQL verified that exact name and preserved tops/navy/cotton attributes. Build Outfit was executed with Casual, Classic, Relaxed and Cool selections. The result included `NavyCottonTee` and `CharcoalPants`, rendered a qualified explanation, and was saved; UI confirmed Saved and PostgreSQL showed two saved looks. AI Stylist’s real “Show my wardrobe” prompt returned two selected item UUIDs that matched those exact PostgreSQL rows, and described the navy cotton tee/charcoal pants.
- `EV-AND-005`: Profile > Style Progress showed 1 outfit created, 0 looks tried, 0 goals completed and 0 positive outcomes. Its detail cards correctly reported no supporting outcome data. Style DNA/Face Intelligence displayed “Not assessed”; no appearance attributes were inferred or changed.
- `EV-AND-006`: Profile Archetype Classic was saved and verified in PostgreSQL `style_profile`. Smart Casual occasion selection is device-only because the current client has no canonical backend code mapping for that label; the existing client comment says it will not invent an unsupported code. On a second phone-registered acceptance account, Casual was saved through Profile; PostgreSQL contained `preferred_occasions:["casual"]`, and a newly opened Build Outfit screen preselected Casual. After the append-only repair, tapping Casual again left PostgreSQL unchanged at `preferred_occasions:["casual"]`, version 3, and the final builder still preselected Casual. The clean single-token rename demonstrates that the earlier corrupted name was not reproduced with controlled UI input; prior multiword shell automation is the likely cause, not yet a definitive root cause.

## 227 provisional D05 working entries

| ID | Working-inventory function | Evidence status | Evidence / limit |
|---|---|---|---|
| H01.01 | Relevant customer context | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H01.02 | New and returning customer presentation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H01.03 | Current objective awareness | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H01.04 | Relevant information refresh | OBSERVED | Cold relaunch refreshed Today’s Look from the same saved wardrobe items (EV-AND-001). |
| H01.05 | Contextual content selection | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H02.01 | Current appearance requirements | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H02.02 | Relevant customer preferences | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H02.03 | Available resource consideration | OBSERVED | Home Today’s Look used the account wardrobe (EV-AND-001). |
| H02.04 | Suitable look retrieval or generation | OBSERVED | Home displayed the wardrobe-based look after restart (EV-AND-001). |
| H02.05 | Recommendation validation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H02.06 | Relevant look continuation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H03.01 | Establish customer intention | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H03.02 | Identify occasion or objective | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H03.03 | Capture relevant requirements | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H03.04 | Continue an existing intention | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H03.05 | Update changed circumstances | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H03.06 | Maintain intention lifecycle | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H04.01 | Identify requested assistance | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H04.02 | Route to approved functionality | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H04.03 | Transfer relevant customer context | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H04.04 | Activate appropriate workflow | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H04.05 | Continue eligible assistance | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H05.01 | Retrieve authoritative progress | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H05.02 | Present relevant milestones | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H05.03 | Reflect eligible customer actions | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H05.04 | Present meaningful outcome information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| H05.05 | Maintain consistency with Me | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D01.01 | Customer-context retrieval | PARTIAL | For You opened with sparse-context copy; no tailored result set was demonstrated (EV-AND-002). |
| D01.02 | Preference-based exploration | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D01.03 | Relevant category selection | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D01.04 | Personalized content ranking | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D01.05 | Suitability-aware prioritization | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D01.06 | New-customer fallback | PARTIAL | Sparse-context For You state rendered; fallback usefulness not otherwise assessed (EV-AND-002). |
| D01.07 | Refresh after relevant corrections | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D02.01 | Trending content retrieval | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D02.02 | Category-specific trends | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D02.03 | Relevant trend metadata | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D02.04 | Trending result presentation | PARTIAL | Trending showed editorial prototype content, not an evidenced live trend feed (EV-AND-002). |
| D02.05 | Distinguish popularity from personal suitability | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D03.01 | Clothing | PARTIAL | Clothing category displayed prototype fixtures; published catalogue count was zero (EV-AND-003). |
| D03.02 | Sneakers | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D03.03 | Hairstyles | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D03.04 | Beards | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D03.05 | Accessories | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D03.06 | Outfits | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D03.07 | Grooming | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D03.08 | Category-specific content retrieval | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D04.01 | Collection retrieval | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D04.02 | Collection exploration | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D04.03 | Complete-look representation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D04.04 | Individual look components | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D04.05 | Related appearance possibilities | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D05.01 | Search request interpretation | PARTIAL | Search text entry worked; query result behavior was not established (EV-AND-002). |
| D05.02 | Relevant content retrieval | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D05.03 | Category-aware search | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D05.04 | Search result presentation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D05.05 | Empty and unavailable result handling | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D06.01 | Available filter options | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D06.02 | Category-specific filtering | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D06.03 | Combined filter application | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D06.04 | Filtered result retrieval | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D06.05 | Filter state continuity | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D07.01 | Reference identity and visual presentation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D07.02 | Relevant appearance attributes | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D07.03 | Reference description | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D07.04 | Related references | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D07.05 | Save inspiration | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D07.06 | Personalized evaluation handoff | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D07.07 | Outfit recreation handoff where approved | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D08.01 | Relevant fashion concepts | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D08.02 | Appearance principles | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D08.03 | Professional guidance | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D08.04 | Contextual knowledge presentation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| D08.05 | Knowledge eligibility validation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS01.01 | Customer request interpretation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS01.02 | Conversation context | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS01.03 | Objective recognition | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS01.04 | Relevant clarification | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS01.05 | Task-specific assistance activation | OBSERVED | AI Stylist Show my wardrobe action executed (EV-AND-001). |
| AS01.06 | Grounded response | OBSERVED | Stylist response named the same wardrobe item IDs and composition (EV-AND-001). |
| AS01.07 | Conversation continuity | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS02.01 | Occasion selection | OBSERVED | Casual occasion selected in Build Outfit (EV-AND-001). |
| AS02.02 | Style or mood requirements | OBSERVED | Minimal mood and Relaxed fit selected (EV-AND-001). |
| AS02.03 | Customer preference consideration | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS02.04 | Owned wardrobe resource selection | OBSERVED | Builder selected the account top and bottoms (EV-AND-001). |
| AS02.05 | Mandatory constraint identification | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS02.06 | Outfit generation | OBSERVED | Builder generated a wardrobe-based outfit (EV-AND-001). |
| AS02.07 | Candidate evaluation | OBSERVED | Generated result included candidate rationale and palette uncertainty (EV-AND-001). |
| AS02.08 | Suitable outfit selection | OBSERVED | A single generated outfit was presented (EV-AND-001). |
| AS02.09 | Explanation | OBSERVED | Result included occasion and palette explanations (EV-AND-001). |
| AS02.10 | Save or continue result | OBSERVED | Saved from the result screen; PostgreSQL record contains both components (EV-AND-001). |
| AS03.01 | Approved camera or image acquisition | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS03.02 | Image validation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS03.03 | Garment and appearance observation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS03.04 | Outfit composition understanding | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS03.05 | Compatibility evaluation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS03.06 | Contextual suitability evaluation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS03.07 | Improvement guidance | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS03.08 | Uncertainty and limitation handling | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS04.01 | Relevant appearance information acquisition | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS04.02 | Hair and face information interpretation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS04.03 | Hairstyle reference understanding | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS04.04 | Personalized suitability evaluation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS04.05 | Suitable hairstyle recommendation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS04.06 | Recommendation explanation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS04.07 | Practical barber guidance where approved | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS04.08 | Save or continue hairstyle decision | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS05.01 | Relevant beard and grooming context | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS05.02 | Appearance compatibility | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS05.03 | Suitable beard or grooming options | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS05.04 | Practical grooming guidance | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS05.05 | Maintenance requirements | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS05.06 | Recommendation explanation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS06.01 | Alternative selection | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS06.02 | Comparison objective | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS06.03 | Relevant comparison criteria | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS06.04 | Personal suitability comparison | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS06.05 | Trade-off explanation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS06.06 | Supported decision guidance | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS07.01 | Customer objective recognition | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS07.02 | Relevant context assembly | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS07.03 | Knowledge and resource retrieval | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS07.04 | Recommendation generation or retrieval | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS07.05 | Suitability evaluation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS07.06 | Quality validation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS07.07 | Recommendation explanation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS08.01 | Result presentation | OBSERVED | Recommendation result rendered on device (EV-AND-001). |
| AS08.02 | Save eligible recommendation | OBSERVED | Save action persisted the recommendation (EV-AND-001). |
| AS08.03 | Select appearance decision | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS08.04 | Continue applicable action plan | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS08.05 | Preserve relevant context | OBSERVED | Home, builder and Stylist shared the same two item IDs (EV-AND-001). |
| AS08.06 | Acquire eligible feedback | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML01.01 | Save visual inspiration | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML01.02 | Save generated looks | OBSERVED | Generated look saved to account (EV-AND-001). |
| ML01.03 | Retrieve saved looks | OBSERVED | Profile/My Looks showed 1 saved after cold restart (EV-AND-001). |
| ML01.04 | View saved-look details | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML01.05 | Preserve source relationships | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML01.06 | Remove saved representation | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML01.07 | Continue relevant assistance | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML02.01 | Select appearance decision | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML02.02 | Retrieve selected looks | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML02.03 | Maintain decision context | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML02.04 | Evaluate current feasibility | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML02.05 | Continue selected decision | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML02.06 | Update selection state | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML03.01 | Add owned item | OBSERVED | Two items were added through Wardrobe UI (EV-AND-001). |
| ML03.02 | Approved item image acquisition | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML03.03 | Item classification | OBSERVED | Top/bottom categories and colors persisted in PostgreSQL (EV-AND-001). |
| ML03.04 | Item attribute management | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML03.05 | View wardrobe items | OBSERVED | Wardrobe displayed the added items on device (EV-AND-001). |
| ML03.06 | Retrieve relevant wardrobe resources | OBSERVED | Builder and Stylist retrieved the same two saved items (EV-AND-001). |
| ML03.07 | Edit item information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML03.08 | Manage availability | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML03.09 | Remove item | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML03.10 | Maintain outfit relationships | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML03.11 | Record applicable wear information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML04.01 | Create applicable action plan | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML04.02 | Retrieve action requirements | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML04.03 | Barber guidance | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML04.04 | Grooming guidance | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML04.05 | Outfit execution guidance | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML04.06 | Maintain action state | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML04.07 | Record completion | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML04.08 | Continue interrupted action | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML05.01 | Record actual trial | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML05.02 | Record outfit wear | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML05.03 | Retrieve tried-look history | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML05.04 | Maintain relevant look relationships | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML05.05 | Acquire satisfaction evidence | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML05.06 | Preserve actual outcome context | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML06.01 | Retrieve maintenance requirements | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML06.02 | Relevant hair maintenance | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML06.03 | Relevant grooming maintenance | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML06.04 | Maintain approved action continuity | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML06.05 | Record maintenance completion | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ML06.06 | Provide eligible progress evidence | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME01.01 | Retrieve customer profile | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME01.02 | Present confirmed information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME01.03 | Edit approved profile information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME01.04 | Validate customer updates | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME01.05 | Maintain relevant information freshness | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME01.06 | Propagate authorized corrections | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME02.01 | Retrieve relevant style understanding | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME02.02 | Present established style characteristics | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME02.03 | Distinguish confirmed and inferred information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME02.04 | Reflect eligible preference evidence | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME02.05 | Update understanding after relevant corrections | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME03.01 | Preferred aesthetics | OBSERVED | Classic style type saved through Profile and present in PostgreSQL (EV-AND-006). |
| ME03.02 | Appearance and clothing preferences | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME03.03 | Colour preferences | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME03.04 | Occasion preferences | OBSERVED | Casual selection saved to PostgreSQL from Profile; unsupported Smart Casual remains device-only (EV-AND-006). |
| ME03.05 | Comfort and practical preferences | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME03.06 | Dislikes and applicable exclusions | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME03.07 | Preference correction | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME03.08 | Preference update propagation | OBSERVED | After a Profile Casual save, newly opened Build Outfit preselected Casual (EV-AND-006). |
| ME04.01 | Hair information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME04.02 | Beard information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME04.03 | Face information | PARTIAL | Face Intelligence showed “Not assessed”; no analysis or attributes were established (EV-AND-005). |
| ME04.04 | Body and fit information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME04.05 | Approved appearance photograph management | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME04.06 | Appearance observations | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME04.07 | Customer corrections | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME04.08 | Information freshness | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME05.01 | Retrieve authoritative progress | OBSERVED | Style Progress displayed account counts, including 1 outfit created (EV-AND-005). |
| ME05.02 | Relevant goals and milestones | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME05.03 | Action-based progress | OBSERVED | Style Progress reflected the created outfit; it separately showed 0 looks tried (EV-AND-005). |
| ME05.04 | Outcome-based progress | OBSERVED | The page truthfully showed 0 positive outcomes and no supporting outcome records (EV-AND-005). |
| ME05.05 | Progress history where approved | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME05.06 | Consistency with Home | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME06.01 | Relevant lifestyle information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME06.02 | Appearance goals | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME06.03 | Persistent practical requirements | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME06.04 | Current improvement objectives | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME06.05 | Goal updates | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME06.06 | Relevant context correction | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME07.01 | Account information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME07.02 | Authentication and session management | OBSERVED | Registration, sign-out, login and cold-start session restoration worked (EV-AND-001). |
| ME07.03 | Approved account settings | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME07.04 | Approved application settings | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME07.05 | Sign-out behavior | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME07.06 | Account lifecycle | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME08.01 | Relevant privacy information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME08.02 | Applicable consent and permitted-use choices | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME08.03 | Sensitive information management | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME08.04 | Customer media protection | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME08.05 | Applicable information deletion | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME08.06 | Account deletion lifecycle | NOT DEMONSTRATED | No current physical-phone outcome recorded. |

## Counts for this evidence run

- Working-inventory rows found: **227** (source enumeration only; not final approved coverage).
- OBSERVED: **29**.
- PARTIAL: **6**.
- NOT DEMONSTRATED: **192**.

## Known limits and gates

- Discover live published catalogue is empty in the authorized database. Fixture data is visibly labeled; no new retailer/source access, publication, or external catalogue population was attempted.
- Face/appearance intelligence remained “Not assessed”; no personal facial/body attributes were invented and no camera/photo analysis was started.
- The original garment-name corruption was corrected through Edit Item. A clean, no-space UI input persisted exactly and a fresh recommendation consumed it. This supports automation-input corruption, but does not independently reproduce the original input method or prove the historical defect’s root cause.
- Style Progress showed 1 created outfit and no tried looks, completed goals or positive outcomes. Those zeroes remain unaltered; no false wear/outcome event was recorded.
- Smart Casual had no backend code in the current client mapping, so it was intentionally treated as device-only; no unsupported occasion code was invented. A backend mapping should be added only when the approved occasion taxonomy confirms the canonical value.
- Google/Apple sign-in, external virtual try-on, live trend data and other explicitly deferred or gated behavior are not reclassified as approved functionality.
- Current interaction-input observation is recorded separately from app behavior: see the turn report for the garbled garment-name analysis.
