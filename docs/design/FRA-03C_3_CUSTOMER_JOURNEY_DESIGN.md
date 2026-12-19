# FRA-03C.3 — Customer journeys and interaction design

## 1. Executive summary

This design covers 53 journeys: 14 global, 5 Home, 8 Discovery, 9 Stylist, 7 Wardrobe and 10 Profile. Start wireframing with owned clothing → Outfit Builder → Recommendation → Saved Looks. The mounted engine and owner-scoped archive support that sequence at the API layer. Several key browser transactions remain open. The [outfit specification](FRA-03C_3_OUTFIT_JOURNEY_SPECIFICATION.md) defines interactions and acceptance criteria. The [journey maps](FRA-03C_3_JOURNEY_MAPS.md) distinguish supported operations from proposed interactions and dependencies.

## 2. Approved policies

[IA-P01–IA-P08](../../DECISIONS.md#ia-p01-through-ia-p08--customer-journey-design) apply alongside UX-P01–UX-P08 and FRA-P01–FRA-P06. Use Home, Discover, Stylist, Wardrobe and Profile as the compact navigation labels, with Discovery and AI Stylist as area names. Canonical shortcuts, safe return, in-memory form continuity, genuine resume, adaptive evaluation, plain terminology and QC-03 Discovery organization apply as design direction. Exact state copy and interaction details here remain proposals for review.

## 3. Skills applied

| Installed repository skill | Application |
|---|---|
| `.agents/skills/ux-heuristics/SKILL.md` | Trunk test, cognitive walkthrough, error recovery and severity grading in §16. |
| `.agents/skills/gestures/SKILL.md` | Interruptible modal dismissal, explicit close controls, focus and reduced-motion alternatives in §§11 and 15 and the swap spec. Applied interaction principles within existing Flutter components. |
| `.agents/skills/design-system/SKILL.md` | Semantic component states and Digital Atelier continuity in §13 and the first-slice spec. |
| `.agents/skills/flutter-build-responsive-layout/SKILL.md` | Available-width criteria across five sizes in §15. |
| `.agents/skills/flutter-setup-declarative-routing/SKILL.md` | Branch identity, safe refresh and caller return in §§5 and 11. |
| `.agents/skills/audit-verify-explain-grade-5/SKILL.md` | Source contract reconciliation and evidence classifications in §§12 and 17 and the API blueprint. |

## 4. Method and evidence

Each journey below records the intent and outcome, starting surface and known context, required input and optional input where relevant, frontline interaction, backend or local operation, authority, persistence, successful completion, alternatives and recovery, and the evidence layer or next verification. The linked state and continuity rules apply to every listed journey at its relevant transitions. Table text describes proposed behavior unless identified as existing evidence.

Reuse the [C.1 blueprint](FRA-03C_1_CUSTOMER_EXPERIENCE_BLUEPRINT.md), [C.2 inventory of 50 routes and 46 call sites](FRA-03C_2_INFORMATION_ARCHITECTURE.md) and [navigation maps](FRA-03C_2_NAVIGATION_MAP.md). Product references are the [screen map](../SCREEN_MAP.md), [product blueprint](../PRODUCT_BLUEPRINT.md), [architecture](../ARCHITECTURE.md) and [design system](../DESIGN_SYSTEM.md). Evidence comes from the [FRA-02B baseline](../validation/FRA-02B_CUSTOMER_JOURNEY_BASELINE.md), [FRA-02C.6 consolidated verification](../validation/FRA-02C_6_CONSOLIDATED_QUALITY_VERIFICATION.md), [FRA-03A contract](../architecture/FRA-03A_CUSTOMER_SOLUTION_AND_DECISION_CONTRACT.md), [FRA-03B capability mapping](../architecture/FRA-03B_UI_UX_CAPABILITY_MAPPING.md) and [controlled comparison](../validation/FRA-03B_CONTROLLED_INTELLIGENCE_COMPARISON.md). No new user research or runtime test ran here.

**Evidence key** A mounted and verified at the stated layer, B mounted with incomplete verification, C internal/disconnected, D missing, E governed/deferred/unauthorized. **Guest**, **local**, **ephemeral** and **owner** describe authority. Every owner read or write requires revalidation after an identity change. Browser shell evidence denotes navigation or read only where specified.

## 5. Global journeys

| ID and outcome | Customer → frontend | Existing operation, authority and persistence | Finish, recovery and checks |
|---|---|---|---|
| GJ-01 First launch → choose entry | Splash checks session and local guest flag, then offers Entry or restores eligible shell. No input required until choice. | Local bootstrap/session load. | Entry visible or eligible Home. Loading/error remains distinct from new account. B startup, verify offline and unknown session. |
| GJ-02 First guest → browse | Entry → Continue without account → Home. Clear label for on-device data. | Explicit guest state, no owner session. | Guest can browse tabs. Failed local setup → Entry retry. B observed shell. |
| GJ-03 Returning guest → find local work | Home shows local inventory and only a usable live-context resume. Optional browse or sign-in. | Existing local store and transient state. | Resume when valid, otherwise clean task start. B guest re-entry, verify reload/expiry. |
| GJ-04 Create account → session | Entry → Create account; existing form inputs and validation. Optional onboarding remains skippable. | Auth registration, server validation and owner identity. | Success after session establishment; invalid or duplicate input gets inline recovery. A guarded registration, B complete browser conversion. |
| GJ-05 Sign-in → safe return | Existing credentials form; protected origin if known, otherwise Home. | Auth session. Owner scope revalidated before fetching target. | Stay on failure, cancel to caller or Entry. A browser sign-in, B protected return cases. |
| GJ-06 Returning owner → continue | Bootstrap → Home unless an allowed destination with fresh scope is available. | Session and scoped reads. | Correct account visible. Failure or expiry → sign-in, no stale details. A owner reads, B resume loop. |
| GJ-07 Optional onboarding → orient | Entry → vibe/choices → manual or optional photo path → result/skip. | Local onboarding selections and existing APIs where actually invoked. | Home reachable without photo. Back or skip retains only allowed state. B source/guest surfaces. |
| GJ-08 Manual information → record known facts | Use existing onboarding choices or Profile editors; collect only currently supported fields. | Local choices or owner User Model with explicit write. | Visible saved/cleared state after success. Cancel keeps last saved values. A sparse owner updates, B full browser editing. |
| GJ-09 Photo onboarding → temporary result | Show purpose first, select photo and explicitly submit. | Supported consented analysis path, ephemeral guest scope. | Result shows limitations; retake, manual option or continue without photo. B capture/scoped synthetic, browser submission open. |
| GJ-10 Consent and permission → decide | Explain purpose before permission or file picker. Decline, dismiss, or select supported alternative. | Device permission separate from app consent; analysis runs only after explicit submit. | Denied → existing picker/manual alternative where supported. Stop camera on exit. B source/capture, verify web and native. |
| GJ-11 Protected action → regain access | Explain which action needs sign-in. Cancel or authenticate, reopen safe draft or parent. | Existing pending auth intent and action guard; owner server authorization. | Scope checked after auth, customer confirms the write again. B intent and guard, cold-link/browser verification open. |
| GJ-12 Guest conversion → choose scope | Existing Merge, Keep, Discard dialog when eligible; explain data affected before confirmation. | Supported conversion paths only and owner validation. | Confirm completion after response; cancel/partial failure preserves separated data and recovery. B scoped source/tests, browser gaps. |
| GJ-13 Logout → close owner session | Account settings → sign out; show result and return to Entry. | Session invalidation and scoped state removal on frontend. | Back or restored history cannot show previous owner data. B verify cache and browser history. |
| GJ-14 Expiry or account switch → correct identity | Expired task offers sign-in; switch signs out and enters with another account. Cancel safely. | New session scope, existing owner APIs. Local conversion only if separately offered and confirmed. | Prior owner drafts/cache/history cannot hydrate under another identity. A API isolation, B browser continuity. |

## 6. Home journeys

Home shows a labeled example for a first-time guest and an actionable add path for an owner with no garments. Loading precedes any empty conclusion. Returning users see a valid Today result, resume entry or one appropriate next action. Secondary guidance follows.

| ID and outcome | Customer → frontend | Existing operation and authority | Finish, recovery and checks |
|---|---|---|---|
| HJ-01 Orientation → choose a task | Home greeting and one primary action based on real inventory and scope, optional explore. | Local flags, scoped profile/wardrobe reads. | Open browse or add. Read failure → Retry or Discover. B guest evidence, verify owner empty and loading. |
| HJ-02 Today's Look → decide | Today card → pieces and reasons when available. Optional supported refresh, wear or save. | Today look read/refresh, Today save and wear operations with owner authority, labeled guest example. | Decision or confirmed action. Unavailable → Builder or Wardrobe, keep currently valid look on failure. A Today read, B browser lifecycle. |
| HJ-03 Next action → useful start | If wardrobe is empty show Add garment, otherwise show a relevant existing task based on known context. | Owner/local inventory state, canonical route only. | Correct feature opens without readiness metrics; return to Home. B conditional UI proposal. |
| HJ-04 Resume → continue valid activity | Show named live task/draft, or retrievable authorized record and its context. | Existing memory or authorized record retrieval. Durable draft resume D. | Restore only after validation; stale → task start or library. B proposed frontend return, verify lifecycle. |
| HJ-05 Event → plan outfit | Select actual upcoming event, review date/context, optionally build. | Owner event data and existing event-to-Builder context. | Open detail and hand off only explicitly. Missing → Events or Home; B scoped feature, browser open. |

## 7. Discovery journeys

| ID and outcome | Customer → frontend | Existing operation and authority | Finish, recovery and checks |
|---|---|---|---|
| DJ-01 For You → browse relevant products | Open For You, search/filter, inspect a result or record supported interaction. | Scoped For You feed and existing events API. Guest/owner context as supported. Signals do not confirm preferences. | Browse result or clear filter; error offers retry. A mounted read/₹350 card, B paging and active interactions. |
| DJ-02 Trending → explore existing feed | Open Trending and eligible details. Show freshness only if returned. | Existing trending feed and curated fallback where supported; no real-time guarantee. | Detail or clear empty state. B freshness and populated scenarios. |
| DJ-03 Style exploration → find inspiration | Choose editorial or aesthetic section and browse curated content. | Local editorial assets and existing look/detail services. Governed aesthetic inference E. | View item; unavailable asset offers return to section. B source/widgets. |
| DJ-04 Style Battles → choose or skip | Compare options, choose an offered side, reject where supported or skip. | Existing local/eligible interaction data. Skip generates no negative evidence. | Move on with choice logged only as supported. B verify skip, reject and back. |
| DJ-05 Dream Outfit → adjust an idea | Edit illustrative pieces with available controls. | Feature-local draft/assets. Durable or commercial availability unverified. | Inspect draft or reset, keep inspiration labeled. B widget behavior. |
| DJ-06 Product and offer → make informed choice | Open card and offer comparison, inspect retailer, source currency and observed availability. Optional external link. | Existing offers/allowlisted redirects, retailer scope. | Leave deliberately or close to preserved filters. Missing offer → inspect others or return. A offers contract, B browser return. |
| DJ-07 Complete Looks → inspect ownership and acquisition cost | Open set, label owned and catalog pieces, view comparable acquisition subtotal only when available. | Complete Looks combines scoped wardrobe and eligible catalog. | Inspect set with clear scope and pricing. Unknown → omit subtotal and explain. A guarded API, B browser scope. |
| DJ-08 Budget → explore within INR cap | Choose item cap or outfit subtotal cap and enter valid amount. Apply, reset or switch scope. | Existing INR filter/subtotal logic in Discovery. No cross-currency conversion. | Return eligible products/sets or a specific empty state. A QC-03 checks, B browser submit. |

| Pricing case | Proposed customer behavior |
|---|---|
| Known INR amount | Compare item to item cap. Compare outfit only on complete comparable catalog subtotal. |
| Unknown amount or currency | Keep item price or currency explicitly unknown. Exclude unverifiable amounts from cap-qualified claims. |
| Mixed or non-INR comparable scope | Retain source labels and existing exclusion under INR budget. Avoid converted totals. |
| Owned-only | Label pieces as owned and no catalog purchases required. Keep owned pieces out of shopping pricing claims. |
| Mixed owned/catalog | Add comparable catalog acquisition prices only and show owned labels separately. |
| Catalog-only | Require complete comparable source prices for a subtotal or affordability claim. |
| No eligible result or unavailable offer | Offer Reset filters or edit cap. Refresh availability through the current route if supported. |
| External retailer return | Keep view/scroll/filter context in session, recheck current availability if supported, and distinguish retailer checkout. |

## 8. Stylist journeys

| ID and outcome | Customer → frontend | Existing operation and authority | Finish, recovery and checks |
|---|---|---|---|
| SJ-01 Ask Stylist → get guidance | Open global/canonical Assistant, type supported prompt, optional explicitly selected photo. | Existing chat and media adapters, guest eligibility, owner actions gated. | Reply, limited reply or retry. Preserve prompt on failure within session. B model/live journey. |
| SJ-02 Build → usable owned outfit | Choose request via canonical Builder, compare a result, optionally save. | Mounted Generate/Compose and existing candidates/swap/save. | Decision or specific recovery. A mounted API, B browser. Full specification linked below. |
| SJ-03 Improve outfit → actionable observation | Open Outfit Scan, choose an image and consent, submit and inspect actual evidence. | Outfit analysis and supported guest ephemeral path. | Review feedback or retake/manual Builder path. B scoped synthetic and camera entry. |
| SJ-04 Hairstyle → explore options | Select photo/intake, use supported angles, submit, review result and detail. | Hairstyle analysis/ephemeral adapter and QC-04 limitations. | Result distinguishes assessed and unavailable attributes; retake or supported manual Profile path. B synthetic/widget, live image open. |
| SJ-05 Beard and grooming → review available options | Choose beard or another supported grooming task; use shown manual controls or consented photo path where supported. | Grooming manual/photo contexts and supported ephemeral services. Extended guidance E. | Review returned recommendations/details, or change input. B manual/synthetic, browser open. |
| SJ-06 Appearance → understand observations | Consent, submit, review accepted photo and assessability per field; choose explicit supported acceptance or correction separately. | Analysis evidence is estimated; owner attribute authority through existing Profile actions. | Result/limitations visible, retake or edit only supported fields. B photo journey, A scoped owner authority. |
| SJ-07 Event styling → use event context | Events → choose existing event → Build; confirm occasion. | Owner event read and canonical handoff, title/ID UI context. | Valid Builder input or return to event; stale → Events. B mounted scoped paths. |
| SJ-08 Try-on → check available preview | Open existing Try-on from Stylist/Home. Check service availability before requesting the supported photo and consent. | Existing capabilities/jobs/media APIs; mock evidence only, provider readiness open. | Actual completed job if available; unavailable/cancel → caller. B mocked flow, production verification pending. |
| SJ-09 Analysis history → revisit a run | Select authorized history item and view original observations and limitations. | Owner run list/detail, historical evidence scoped to original run. | Detail or generic unavailable state, return to list. B history/browser and fixture gaps. |

[Detailed outfit journey](FRA-03C_3_OUTFIT_JOURNEY_SPECIFICATION.md).

## 9. Wardrobe journeys

| ID and outcome | Customer → frontend | Existing operation and authority | Finish, recovery and checks |
|---|---|---|---|
| WJ-01 First garment → establish inventory | Empty Wardrobe → manual add → choose category/type and color → save. Optional photo. | Existing local or owner CRUD, with scoped inventory. | Return to saved item/list. Failed save retains form. A guarded persistence, B browser. |
| WJ-02 Add/edit clothing → record actual facts | Add or edit from garment details. Confirm existing metadata and optional photo/media. | Category config, type/color form, owner create or sparse patch, local branch where supported. | Show persisted values. Cancel dirty changes explicitly; source scope retained. A owner CRUD, B browser editing. |
| WJ-03 Extract → review possible garments | Photo import → consent → candidate review/correction → explicitly save chosen garments. | Existing garment analysis, candidate state and owner save contracts. Guest eligibility verified per operation. | Confirm saved count only after responses; no candidates → manual entry, partial failure → retain unsaved review. B scoped. |
| WJ-04 Organize → find an item | Apply available category, search, filter and sort. | Existing list data and UI filters, local/owner separation. | Match list or reset filters. Preserve controls on safe return. A owner list, B filter continuity. |
| WJ-05 Inspect/use → decide about a garment | Item detail shows known fields and optional wear/Build actions. | Scoped item read, supported wear operation, optional preferred item handoff. | Correct detail/action or safe unavailable state. A scoped read, B deep link/return. |
| WJ-06 Build from owned clothes → choose outfit | Wardrobe or garment detail → Builder, optional existing owned ID. | Owner eligibility and current outfit APIs. | Result or recover to add/change context. A mounted, B browser. |
| WJ-07 Manage history → review or remove | Detail or insights → review wear, optionally log or confirm delete. | Existing wear events/insight and owner deletion, supported local scope separate. | Accurate confirmation and inventory refresh. B full browser/history lifecycle. |

## 10. Profile journeys

| ID and outcome | Customer → frontend | Existing operation and authority | Finish, recovery and checks |
|---|---|---|---|
| PJ-01 Identity → understand data | Profile header and existing identity editor; label device versus account scope. | Local profile or owner user read/write. | Relevant fields shown and editable where supported. A owner read, B full UI. |
| PJ-02 Appearance → understand authority | Current appearance lists confirmed, estimated, unknown and cleared. Historical evidence stays in original result. | Owner Profile/facial profile and allowed local context. | Identify provenance and review supported fields; unknown → manual edit or appropriate assessment. A authority tests, B browser. |
| PJ-03 Correct → replace known fact | Select editable field and explicitly save correction. | Existing manual update/attribute actions with owner authority. | Confirmation and fresh read; validation failure retains edit. A scoped persistence. |
| PJ-04 Clear → remove current value | Clear explicit field, confirm where needed, show Cleared after success. | Existing clear/null handling; inference shall not silently restore it. | View cleared state after reopen. Failure shows last confirmed state. A checked backend, B browser. |
| PJ-05 Preferences → set style choices | Preferences → edit relevant options and save or clear. | Existing User Model preferences/sparse writes. Only consumed fields influence a particular output. | Correct comparison on fresh read; cancel retains prior choice. A guarded writes. |
| PJ-06 Goals/lifestyle → maintain context | Edit supported goals, lifestyle or constraints within existing editors. | Existing scoped profile fields; no new enforcement. | Visible saved state, optional fields remain optional. B complete editor verification. |
| PJ-07 Style DNA → understand profile | Review existing summary and go to relevant editor. | Known User Model inputs, local presentation and current summaries. | Understand current values, no permanent trait claims. B source/capture. |
| PJ-08 Learning/privacy → control use | Review existing controls and explicitly accept/decline a supported suggestion. | Owner learning/control services; signals alone are separate from confirmed facts. | Saved choice and visible scope. B full browser and longer-term impact. |
| PJ-09 Saved Looks → revisit result | Profile → Saved Looks → detail by scoped ID. Optional remove with confirmation. | Existing lookup and historical snapshot plus supported separate local state. | Fresh owner reopens original outcome. Missing/foreign result → generic unavailable/library. A API guarded, B browser. |
| PJ-10 Account/settings → manage access | Settings, support and existing subscription screens. Account-changing actions clearly confirmed. | Existing auth/account operations and local settings. Billing or support completion unverified. | Correct navigation and confirmed owner changes. B screens and scoped auth, verified billing/supported delivery missing as a release claim. |

| User Model subject | Relevant collection, authority/storage and use |
|---|---|
| Understanding the person | PJ-01 and PJ-02 read confirmed identity and reviewed current appearance, or explicitly local guest values. |
| Goals and desired change | PJ-06 stores supported explicit goals in existing owner fields; no universal enforcement. |
| Preferences and style identity | PJ-05/07 manage owner preferences and summaries. Scoped confirmed occasion can enter mounted Builder evidence under current rules. |
| Lifestyle, context and constraints | PJ-06 edits supported fields. Temporary Builder/event context remains request-scoped and distinct from profile. |
| Evidence, confidence and uncertainty | PJ-02 and SJ-06 treat photo inference as estimated and attribute-specific. Current confirmation and historical source are distinct. |
| History, corrections and updates | PJ-03/04/09 use explicit edits, clearing and historical records. Reopening a snapshot does not update current values. |
| Behavioral learning and evolution | PJ-08 and DJ-04 retain existing signals and suggestion controls. Changes to confirmed information require the supported explicit action. |

## 11. Cross-tab navigation and continuity

| Entry | Canonical target | Safe return and state |
|---|---|---|
| Home Today/Resume/Event | Daily Look on Home, validated task owner, or Stylist event detail | Preserve caller. Missing event goes to Events or Home. |
| Home, Wardrobe, event, Stylist | Stylist Outfit Builder | Keep existing optional context and valid in-memory draft. Wardrobe deficiency shortcut returns to input with deliberate resubmit. |
| Stylist asks for clothes or profile review | Wardrobe or existing Profile editor | Preserve valid caller context, confirm rerun after return. |
| Stylist extraction and Home Try-on | Wardrobe Extraction and existing Try-on URL with Stylist ownership | Local form or caller restoration where valid. Photo bytes stay out of URLs and browser entries. |
| Recommendation save | Profile Saved Looks | Keep current result, open owner ID or library upon explicit View action. |
| Global/Stylist prompt | One Assistant | Dismiss back to source with focus restored. |
| Discovery offers | Existing external link or offer overlay | Overlay returns to selected product. Returning from retailer preserves current in-session filters and shows unavailable offer when applicable. |

Back first closes a dismissible overlay. Explicit Close and Escape follow the same safety checks as a sheet gesture, with focus returned to the invoking action. Tab switch retains valid in-memory branch and draft, stops camera, and does not submit; tab reselection to root protects dirty input with Stay or Discard. On logout, expiry or account switch remove previous owner state and revalidate target scope. Back/Forward and refresh restore safe navigation only, never writes or photo submission. If transient inputs have expired, return to the named task start. Saved Look IDs use existing owner hydration. Resume requires usable state or a retrievable authorized record. No persisted drafts or sensitive URL data.

## 12. Capability mapping

The A/B markers in each journey identify scoped existing support. Screens, existing controls and mounted operations are the reuse candidates. Task order, labels and evidence disclosure are UI restructuring. Dirty form protection, branch-safe return, state restoration, pending operation controls and focus behavior are proposed frontend work requiring verification. Most first-slice operations reuse existing APIs and stores. Durable resume, new link hydration where only volatile extras exist, and production provider or support/billing availability require separate evidence or contracts. Shared Module 4 and internal score/ranking remain C, durable resume and Builder budget/partial-outfit UI remain D or E, and K8–K14 and unapproved knowledge remain E. Browser and live provider verification depend on the evidence in §17.

## 13. Interaction state specification

Apply the applicable rows below to each journey's inputs, operations and recovery destinations. “Retain” means only the current valid, authorized session data. Status, empty and recovery reuse existing component roles and Digital Atelier semantics.

| State / trigger | Visible information and primary / secondary action | Controls, retained data, destination |
|---|---|---|
| Initial / entry | Task title, intent and known scope. Start or browse / Back. | Enable eligible entry; no implied owner/AI outcome. Stay or return to caller. |
| Loading / read pending | Loading message scoped to list or detail. Wait / Back. | Disable data-dependent actions, retain valid filters, replace with ready/empty/failure. |
| Ready / current data | Show usable result and one next action / contextual choices. | Enable supported actions only; retain actual data and provenance. |
| Editing / form changed | Show inputs and optionality. Save or submit / Cancel. | Enable on valid fields; keep draft in memory, return via confirmation if dirty. |
| Invalid / validation fails | Field-specific instruction. Fix first error / Back. | Disable invalid submit, preserve other values and expose focus/summary. |
| Empty / successful zero read | Explain empty scope. Add/browse / reset where filtered. | No fabricated example as current owner data. Return to list or valid action. |
| Insufficient information / required field missing | Name only the needed field or permission. Provide / supported manual path. | Block dependent step only, keep other input and return to form. |
| Insufficient eligible items / supported reason | Explain known missing category or generic shortage. Open Wardrobe / Edit request. | No partial recommendation presented. Preserve valid Builder draft and reconfirm. |
| Unsupported / outside current contract | Explain unavailable action. Use supported route / Back. | Hide ineligible action or show reason; preserve independent data and choose nearest existing flow. |
| Unavailable service / provider fails eligibility | Say which task is unavailable. Retry if meaningful / choose supported alternative. | Disable new provider request until eligible, keep nonsensitive inputs. |
| Processing / explicit accepted submission | Activity status without percent or ETA. Wait / safe back. | Disable duplicate submit; leaving stops UI/camera where applicable; avoid saying server was canceled unless confirmed. |
| Success / confirmed response | Show saved item/result and one next action / Back. | Re-enable safe actions and update from response. Use canonical destination. |
| Limited result / contract returns partial evidence | Show returned result with unavailable attributes or price fields. Review / retake or return. | Suppress unsupported claims. Owned Builder empty remains no result. |
| No eligible result / generator or filter returns none | State criteria and scope. Edit request/cap / Wardrobe or reset. | Keep request, disable save and swap, no automatic retry. |
| Failure / operation errored | Identify requested operation and scope. Retry when safe / Back. | Keep prior confirmed result and valid inputs. Ambiguous write → inspect existing state before another attempt. |
| Authentication / owner action or expiry | Explain protected action. Sign in / Cancel. | Preserve allowlisted intent only, revalidate session/record, do not replay. |
| Consent/permission / photo or camera action | Purpose, use and supported alternative. Continue / decline. | Media stays unsubmitted until explicit action. Denied returns to safe alternative. |
| Stale / missing extras or outdated record | Explain that task or item is unavailable. Start again or library / Back. | Discard expired owner/media context. Refresh only via existing authorized ID. |
| Historical / archived item loaded | Timestamp where available, historical explanation and source. Review / Back or remove. | No re-score or current preference update. Owner scope enforced. |
| Cancellation / deliberate exit | Confirm only when real unsaved edits or protected effect. Stay or discard / Close. | Discard pending form only upon confirmation, suppress late responses in closed view, restore focus. |

## 14. Proposed UX writing

| Situation | Copy |
|---|---|
| Entry and inputs | “Build an outfit from your wardrobe.” “Choose an occasion, mood, fit and colors, or describe what you want.” “Add a photo (optional).” |
| Empty, loading and validation | “Your wardrobe is empty. Add your first garment.” “Loading your wardrobe…” “Choose a garment type and color.” |
| Error and no outfit | “We couldn’t load your wardrobe. Try again.” “You may need more eligible pieces. Open Wardrobe.” “No complete outfit matched this request. Edit your choices.” |
| Alternatives and save | “There are no other options for this outfit.” “Saved to Saved Looks.” “We couldn’t confirm the save. Check Saved Looks.” |
| Auth and consent | “Sign in to save this outfit to your account.” “Use this photo for this assessment? You can continue without a photo.” |
| Pricing | “Price unavailable.” “Currency unavailable.” “Subtotal unavailable for this look.” |
| Appearance | “Estimated from this photo.” “Confirmed by you.” “This photo didn’t provide enough detail for this attribute.” |
| Clear and history | “Clear this information?” “Cleared.” “This is the outfit you saved earlier. It may include pieces you no longer own.” |

## 15. Responsive and accessibility requirements

| Width | Interaction requirement |
|---|---|
| 320 | Compact labeled bottom bar, scrollable form and sheet, visible errors and primary action when keyboard opens. |
| 390 | Retain observed bottom navigation, explicit close controls, safe area and focus restore. |
| 600 | Test available-width behavior with media/keyboard and text scaling; assess compact rail only if it preserves task and reading order. |
| 900 | Evaluate labeled rail and constrained content. Modal retains focus trap and Escape rules. |
| 1280 | Compare rail/sidebar to existing shell. Preserve selected branch, detail identity and scroll on resize. |

Use accessible titles and status announcements, selected-state semantics, 48 logical pixel touch targets, visible validation alongside focus, logical keyboard order, and text reflow at 200%. Keep reduced-motion alternatives for sheets and processing, and explicit buttons where a gesture is offered. Source observations cover only earlier 390 and 1280 captures. Keyboard, screen-reader and intermediate-width behavior require later validation.

## 16. Cognitive walkthrough findings

Desk-based design evaluation. Severity 3 means likely task blocking, 2 means substantial confusion or recovery effort, and 1 means minor friction. The prior observed entry-screen score belongs to C.1. These walkthroughs produce no new usability score.

| Scenario and basis | Severity and likely issue | Recovery to show in later designs / how to verify |
|---|---|---|
| Guest orientation · C.1 example and score surfaces observed | 2 · example mistaken for personal advice | Scope label and visible Explore entry; ask participant to explain whose data is shown. |
| First garment and Builder discovery · C.1 Scan emphasis observed | 3 · owned-outfit task hard to find or photo assumed mandatory | Prominent manual add and canonical Build action; trace tab start through saved outcome. |
| Builder submit · source defaults observed | 2 · implicit defaults look like choices | Show the actual submitted context and field origin; test query-only, structured-only and edit back. |
| No suitable outfit · mounted 204 observed | 3 · empty recommendation gives no actionable path | Edit request or open Wardrobe with draft retained; remove an essential slot in a guarded fixture. |
| Alternatives and Save · API evidence only for key actions | 3 · ambiguous save or swapped result loses context | Confirm selection, verify unchanged slots, inspect library after uncertain response; capture end-to-end. |
| Pricing · INR card observed, cap submit open | 2 · owned/unknown price included in comparable subtotal | Owner vs catalog labels, distinct cap scopes, excluded unknowns; verify mixed cases. |
| Appearance · capture observed, results from scoped tests | 2 · accepted photo interpreted as confirmed fact | Attribute-specific evidence, retake and manual path; verify consent and correction deliberately. |
| Sign-in/cancel · source indicates split guards | 3 · wrong-account context or repeated write | Revalidate route and owner, return safely, explicit resubmit; verify cancel, expiry, guest and account switch. |
| Width, keyboard, overlays · prior capture evidence and design hypothesis | 2 · clipped action or lost focus | 320–1280 and 200% text checks, keyboard only and screen reader, Escape and focus restore. |

## 17. Remaining dependencies

Preserve QC-01 actual occasion attribution, QC-02 compatibility units and signed factor points, QC-03 pricing scope, and QC-04 photo acceptance versus attribute assessability. Preserve confirmed/corrected/cleared authority, guest isolation and historical provenance. Governed Module 3 remains gated, shared Module 4 stays isolated, K8–K14 remain dormant, and Arm C remains blocked without applicable verified offline permission. The reported `/reasoning` signed-out guard inconsistency remains a security verification dependency. Keep it out of customer journey promotion and verify the existing authorization independently.

| Gap | Remaining evidence |
|---|---|
| V06-01 | Browser Build/Compose, swap, save, Budget submit and photo-analysis submit. |
| V06-02/03 | Legacy Saved Looks occasion and bare-currency Flutter expectations. |
| V06-04 | Four history writer fixtures need valid authorized synthetic image inputs. |
| V06-05 | Broader backend run lacks completion. |
| V06-06 | Representative consented photo validation and live Ollama-dependent customer workflows remain open. |
| V06-07 | Fixed synthetic IDs proven for controlled comparison only. |

Future frontend work covers copy, meaningful state presentation, safe browser history/return, focus and adaptive shell evaluation. Durable resume, link hydration beyond existing authorized IDs, provider availability and expanded service claims require separately authorized contracts or verification if pursued.

## 18. Product-owner review decisions

Review state copy and primary action ordering for the first wireframes, treatment of query fallback values, placement of compatibility and explanations, and the recovery action after empty or ambiguous saves. Review prototype alternatives for sheet behavior and wider shell widths. Any product changes to inputs, scoring, entitlement, privacy or durable storage require separate authorization. IA-P01–IA-P08 remain approved design policies.

## 19. Readiness for wireframing

The first slice is ready for owner review and separately authorized FRA-03C.4 wireframing using the [detailed specification](FRA-03C_3_OUTFIT_JOURNEY_SPECIFICATION.md) and [journey maps](FRA-03C_3_JOURNEY_MAPS.md). Wireframes should carry the authority and evidence state through both happy paths and recovery. Production readiness depends on the outstanding verification.
