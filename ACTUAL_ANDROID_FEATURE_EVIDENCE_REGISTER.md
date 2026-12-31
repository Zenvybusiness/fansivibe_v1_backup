# Actual Android Feature Evidence Register — Working Reconciliation

Date: 2026-12-31. Device: Samsung SM_A125F, Android 12. Test backend: development API on `127.0.0.1:8000`, PostgreSQL 16 database `fansivibe_catalogue_dev`. This file records only actions observed in the current physical-phone acceptance chain.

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
- `EV-AND-007`: Authenticated synthetic account `AppearanceTest` was used on the Galaxy A12. Profile showed face shape `round`, hair density `medium`, and later customer-entered hair texture `wavy`; face and hair texture were explicitly confirmed. PostgreSQL `user_state` recorded source `user`, null confidence, `confirmed_by_user=true`, and explicit confirmation timestamps. Skin tone `w02` remained unconfirmed. The phone's skin-tone review dialog preselected W02 but labeled the action “Correct” because uppercase option values were compared with lowercase stored values; the source now normalizes options before comparison and the focused widget test passes, but the installed APK remains pre-fix. Hairstyle Advisor manually reused the saved `round` face and `wavy` texture, accepted user-entered medium length and minimal styling, and produced `Textured Crop` with an explicit list of known and unmeasured details. The local advisor save sent its app-only look ID and received 404; no row was saved. The source fix now omits that ID for this local snapshot path and service/client/advisor tests pass; the installed APK was not rebuilt/retested during this pass to avoid interfering with active Discover work. Beard presence was entered as `true` and remained Needs review. The authenticated grooming flow reused the saved round face, accepted explicit test beard choices, completed a backend `rules-v1` grooming run, and recommended Structured Goatee at 92%; PostgreSQL saved one `source_context=grooming` look and one learning signal. The output's top reason names oval faces although the persisted face is round; that quality contradiction remains unresolved. After a cold app restart, Home and Profile displayed the same account and appearance values; logcat also recorded a FlutterSecureStorage decryption warning. AI Stylist's authenticated “Best hairstyle for me?” prompt returned a rules-based Classic Pompadour at 99%, explicitly citing the same round face shape; it also showed Textured Quiff at 94% and styling steps.
- `EV-AND-008`: After another app restart, the phone accepted “Grooming tips” and a later “hairstyle” turn. Grooming returned Structured Goatee at 95% and Classic Stubble at 89%; only the latter disclosed round-face fit. The assistant request path includes saved look titles, and the user profile has no explicit grooming preference field; the 95% aligns with the code's saved-look preference boost over the 92% catalogue seed. A later AI-assisted answer cited round face, wavy texture, medium hair and the saved reference, but also added unsupported personality/appearance praise and outfit suggestions despite an empty wardrobe. These observations were from the previous installed backend/app pair; EV-AND-009 records the later source-current pair, for which authenticated behavior remains unverified because the app reopened signed out.
- `EV-AND-009`: Started a separate source-current API process on `127.0.0.1:8001` against the authorized `fansivibe_catalogue_dev` database; `/health` returned `ok`, and the existing port-8000 API and Docker staging API remained running. Built and installed the 117.3 MB profile APK with `USE_ADB_REVERSE=true` and `ASSISTANT_BASE_URL=http://localhost:8001` using an in-place update. After app restart, the phone opened at the signed-out entry screen, so no authenticated Stylist action or user-identity check was completed. The email field was prefilled; the customer reported not knowing the existing password. No reset or credential change was performed. After clearing logcat and restarting again, the earlier FlutterSecureStorage warning did not recur.
- `EV-AND-010`: Replaced the Forgot Password help-only sheet with a request call and added a reset-link screen plus backend request/confirm endpoints. On the Galaxy A12, the profile APK was installed and the user tapped Sign In > Forgot Password; the app displayed “Password recovery email is not configured yet. Please try again later.” The port-8001 API returned 502 `EXTERNAL_SERVICE_FAILURE` because no SMTP host/from address is configured. No reset token was created and no customer credential changed. Source includes SHA-256-only token storage, 30-minute expiry, one-use consumption and session revocation. The password-reset migration exists, but upgrading the actual port-8001 database stopped at the pending `0054b` migration (`must be owner of table visual_assets`); the reset table is therefore not installed there. Flutter client/screen tests passed; the DB-backed API test was skipped because `FANSIVIBE_TEST_DATABASE_URL` is unset. Email receipt, link opening, password update and login restoration remain unverified on device.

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
| AS01.01 | Customer request interpretation | OBSERVED | Authenticated customer prompt “Best hairstyle for me?” returned hairstyle advice (EV-AND-007). |
| AS01.02 | Conversation context | PARTIAL | Later Stylist response included round face, wavy texture, medium hair and a saved grooming reference, but this turn was not independently authenticated after the secure-storage warning and added unsupported claims (EV-AND-008). |
| AS01.03 | Objective recognition | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS01.04 | Relevant clarification | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS01.05 | Task-specific assistance activation | OBSERVED | AI Stylist Show my wardrobe action executed (EV-AND-001). |
| AS01.06 | Grounded response | PARTIAL | The wardrobe-specific turn was grounded (EV-AND-001), but a later freeform answer added unsupported appearance/personality and empty-wardrobe outfit claims (EV-AND-008). |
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
| AS04.01 | Relevant appearance information acquisition | OBSERVED | Manual Hairstyle Advisor used confirmed profile face/hair values and explicitly collected length and styling preference (EV-AND-007). Photo analysis remains gated. |
| AS04.02 | Hair and face information interpretation | PARTIAL | The local direction cited saved wavy texture and round face shape with unmeasured details disclosed (EV-AND-007). A later freeform Stylist response used those values but added unsupported interpretation (EV-AND-008). |
| AS04.03 | Hairstyle reference understanding | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS04.04 | Personalized suitability evaluation | OBSERVED | Manual advisor output used the authorized profile and disclosed unknown or unmeasured hair details (EV-AND-007). |
| AS04.05 | Suitable hairstyle recommendation | OBSERVED | Phone produced a Textured Crop direction from the manual/profile path; its example image was labeled AI-generated (EV-AND-007). |
| AS04.06 | Recommendation explanation | OBSERVED | Phone showed fit reasons, practical trade-offs and details to verify with a barber (EV-AND-007). |
| AS04.07 | Practical barber guidance where approved | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| AS04.08 | Save or continue hairstyle decision | PARTIAL | Save was attempted on phone but returned 404 because a local advisor ID was sent as a backend catalogue ID. Source fix and Flutter regression tests pass; fixed APK save remains unverified (EV-AND-007). |
| AS05.01 | Relevant beard and grooming context | OBSERVED | Authenticated grooming run consumed the stored round face plus explicit beard selections (EV-AND-007). |
| AS05.02 | Appearance compatibility | PARTIAL | Installed run completed, but top Structured Goatee is not listed for round faces. Source now discloses this catalogue limitation; existing ranking remains unchanged pending approved precedence between saved-look preference and suitability (EV-AND-007, EV-AND-008). |
| AS05.03 | Suitable beard or grooming options | PARTIAL | Classic Stubble is listed for round faces but remains below the saved Structured Goatee. The ranking precedence needs an approved decision (EV-AND-007, EV-AND-008). |
| AS05.04 | Practical grooming guidance | OBSERVED | Result included trim schedule, styling guidance and practical details (EV-AND-007). |
| AS05.05 | Maintenance requirements | OBSERVED | Grooming output displayed recurring maintenance guidance (EV-AND-007). |
| AS05.06 | Recommendation explanation | PARTIAL | Installed output still selected a generic reason for the top card. Source now removes incompatible face claims and adds a catalogue limitation; not yet demonstrated on the running phone/backend pair (EV-AND-007, EV-AND-008). |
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
| ME04.01 | Hair information | OBSERVED | Hair texture `wavy` and density `medium` were user-entered, confirmed, and present after restart (EV-AND-007). |
| ME04.02 | Beard information | PARTIAL | Beard presence `true` persisted and appeared in Profile after restart, but remained Needs review/unconfirmed (EV-AND-007). |
| ME04.03 | Face information | OBSERVED | User-entered face shape `round` was explicitly confirmed and consumed by grooming and hairstyle flows (EV-AND-007). |
| ME04.04 | Body and fit information | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME04.05 | Approved appearance photograph management | NOT DEMONSTRATED | No current physical-phone outcome recorded. |
| ME04.06 | Appearance observations | PARTIAL | Confirmed user-entered face and hair values persisted; skin tone and beard presence remained unconfirmed and no photo analysis occurred (EV-AND-007). |
| ME04.07 | Customer corrections | OBSERVED | Hair texture and face shape were reviewed and explicitly confirmed through the phone UI (EV-AND-007). |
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
- OBSERVED: **39**.
- PARTIAL: **14**.
- NOT DEMONSTRATED: **174**.

## Known limits and gates

- Discover live published catalogue is empty in the authorized database. Fixture data is visibly labeled; no new retailer/source access, publication, or external catalogue population was attempted.
- Persistent photo collection remains blocked by the existing deletion-safety gate (`persistentAppearancePhotosAvailable=false`; backend returns `APPEARANCE_PHOTO_UNAVAILABLE`). No photo was uploaded and no facial/body visual inference was attempted. Manual customer-entered values are clearly distinguished by provenance and confirmation status.
- The local hairstyle advisor works from manual/profile inputs and is not an Ollama photo-analysis result. Its remote save defect and the skin-tone review normalization defect were patched in Flutter and tested, but the installed APK remains pre-fix because a full rebuild was not run during active Discover development.
- Grooming's 95% top score consumes an already-saved Structured Goatee reference and stays above round-compatible Classic Stubble under current scoring. Source explanation now says the catalogue does not list Structured Goatee for round faces and the chat no longer claims it “suits you best.” Whether saved preference should outrank suitability evidence remains an approval/product-rule blocker; no new score weight or ranking precedence was introduced. The saved look is `source_context=grooming`, so the outfit-only My lookbook correctly does not count it.
- `flutter_secure_storage` 10.3.4's Android initialization checks its legacy Jetpack EncryptedSharedPreferences store while migrating to the custom AES-GCM/RSA-backed store. The warning stack was from `hasDataInEncryptedSharedPreferences` / `decryptKey`; the plugin catches that initialization error and continues with custom-cipher storage. Android backup is already disabled and `data_extraction_rules.xml` excludes all shared preferences, so restore of ciphertext without a Keystore key is not the likely cause. The warning did not recur on the next cold restart. However, the installed app opened signed out; there was no existing authenticated token available to verify and the customer does not know the password. Whether a token had been lost or the prior app state was already guest remains unresolved. No auth or encryption fallback was weakened.
- Freeform Ollama rewriting produced unsupported appearance/personality statements and unowned outfit recommendations. Source now skips it for structured hairstyle/grooming cards and tightens the general reply prompt. The isolated backend and APK now contain those changes, but they were not verified on the phone because sign-in could not be restored. Wardrobe-aware comparison, occasion, save/select/action, conversation restoration and feedback personalization remain undemonstrated in this turn.
- Authenticated acceptance is blocked until the account owner completes Forgot Password on-device or supplies a valid existing sign-in through the app. No password, reset token, or credential was read or entered by the agent.
- Forgot Password is now implemented in source and exercised from the phone through its unavailable-service path. It cannot recover an account in this environment until an SMTP sender/from address is configured and the authorized database owner resolves the pending migration permission failure; the phone did not receive a reset email.
- Migration scope note: the first `alembic upgrade head` used `backend/.env`'s default local `fansivibe` database at port 5432, advancing its schema from 0054 through 0056; this was not the database used by port 8001. No customer rows were edited. The port-8001 database at port 55433 then rejected the pending 0054b migration because the runtime DB role does not own `visual_assets`, so 0056 remains unapplied there.
- The original garment-name corruption was corrected through Edit Item. A clean, no-space UI input persisted exactly and a fresh recommendation consumed it. This supports automation-input corruption, but does not independently reproduce the original input method or prove the historical defect’s root cause.
- Style Progress showed 1 created outfit and no tried looks, completed goals or positive outcomes. Those zeroes remain unaltered; no false wear/outcome event was recorded.
- Smart Casual had no backend code in the current client mapping, so it was intentionally treated as device-only; no unsupported occasion code was invented. A backend mapping should be added only when the approved occasion taxonomy confirms the canonical value.
- Google/Apple sign-in, external virtual try-on, live trend data and other explicitly deferred or gated behavior are not reclassified as approved functionality.
- Current interaction-input observation is recorded separately from app behavior: see the turn report for the garbled garment-name analysis.
