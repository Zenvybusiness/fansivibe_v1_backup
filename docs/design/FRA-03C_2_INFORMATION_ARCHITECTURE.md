# FRA-03C.2 — Fansivibe information architecture and navigation

## 1. Executive summary

The existing Flutter app has 50 URL destinations across its global layer and five tab branches. Keep those URLs, give each shared feature one owner, and lead the first slice from owned garments to a decision customers can save and reopen. The mounted Outfit Builder is the baseline. Prior verification covered recommendation, candidates, swapping, saving and reopening under a fresh session. Full browser submission remains open.

Profile owns personal information and Saved Looks. Wardrobe owns garment intake and extraction. Stylist owns outfit decisions, styling tools and virtual try-on. Home and Discovery provide contextual entry points under their own responsibilities. The [navigation maps](FRA-03C_2_NAVIGATION_MAP.md) visualize the current and proposed structures.

## 2. Approved design policies

[UX-P01–UX-P08](../../DECISIONS.md#ux-p01-through-ux-p08--customer-navigation-design) authorize five tab responsibilities, canonical destinations, extraction and try-on ownership, task-first guidance with guest exploration, lower emphasis on generic metrics, accurate labels, annotated dependencies and Digital Atelier continuity. Specific interaction rules and responsive shell choices below are C.2 proposals. Runtime changes require separate authorization.

## 3. Skills and evidence applied

Skill paths are relative to the repository.

| Installed skill | Method and output |
|---|---|
| `.agents/skills/ux-heuristics/SKILL.md` | Trunk test for page identity, location, next action and escape. Cognitive walkthroughs and severity grading in §19. |
| `.agents/skills/design-system/SKILL.md` | Use existing semantic component roles and status states. Preserve Digital Atelier, approved tokens and the 65/35 visual recommendation card family. §§12–16. |
| `.agents/skills/flutter-build-responsive-layout/SKILL.md` | Design by available width, constrain content, and keep navigation identity across resize. §§15–16. |
| `.agents/skills/flutter-setup-declarative-routing/SKILL.md` | Reconcile GoRouter branches, guard, stable URL parameters and transient extras. §§4, 7, 10, 17. |
| `.agents/skills/audit-verify-explain-grade-5/SKILL.md` | Compare the report to source, earlier test evidence and the design brief. Mark evidence by layer and disclose open checks. §§7, 18–21. |

Sources include the [C.1 blueprint and ten capture links](FRA-03C_1_CUSTOMER_EXPERIENCE_BLUEPRINT.md#3-current-uiux-assessment), [screen map](../SCREEN_MAP.md), [product blueprint](../PRODUCT_BLUEPRINT.md), [architecture](../ARCHITECTURE.md), [design system](../DESIGN_SYSTEM.md), and [03A contract](../architecture/FRA-03A_CUSTOMER_SOLUTION_AND_DECISION_CONTRACT.md). C.1 captures show the compiled guest UI at 390 and 1280 with API and remote calls blocked. FRA-01 through FRA-02C.6 and FRA-03B provide prior functional evidence. This stage used source inspection and design walkthroughs.

## 4. Current sitemap

The [GoRouter declarations](../../newproject/flutter_application_1/lib/app/router/app_router.dart#L120) allocate 12 global and 38 shell URLs. Global launch, entry, onboarding, authentication, assistant and reasoning sit outside the indexed shell. Explicit guest entry is an action at `/entry`. The [shell](../../newproject/flutter_application_1/lib/app/router/router_shell.dart) renders Home (3), Discover (2), Stylist (21), Wardrobe (5) and Profile (7), with a floating Assistant. Tab switches retain branch stacks, same-tab selection returns to the branch's initial location, and switches stop active cameras. [Implemented sitemap](FRA-03C_2_NAVIGATION_MAP.md#current-implementation).

## 5. Proposed sitemap

Keep the global entry, onboarding, account and assistant surfaces. Keep all five branches and nested URLs. Organize each tab by the customer outcomes below. Existing details, forms, processing, results and history remain reachable under their canonical task. A sheet or in-screen group inherits its parent URL until a separately approved need for a shareable destination exists. [Proposed sitemap](FRA-03C_2_NAVIGATION_MAP.md#proposed-customer-structure).

## 6. Five-tab hierarchy

| Tab | Proposed hierarchy, primary action, and recovery |
|---|---|
| Home · Personal direction | First-time guests see a labeled example and a choice to explore. First-time owners with an empty inventory see a direct add-garment action. Returning guests see a local resume action only when a usable local draft exists. Returning owners see Today's Look or one eligible next action, with genuine resume and upcoming events next. Insights and contextual shortcuts follow. If a result or event expires, offer its parent task. Keep score and rank secondary. |
| Discovery · Explore possibilities | For You and Trending are distinct sections. Lead with browse/search and applicable filters. Offer editorial style exploration, Style Battles and illustrative Dream Outfit separately from Products and Complete Looks. Product/offer details disclose retailer and availability. Budget Discovery separates item cap from comparable outfit subtotal. Unknown prices stay explicit. On empty results clear filters or change scope. |
| AI Stylist · Solve a problem | Lead with Build an outfit or the current guided task. Group Ask Stylist, improve an existing outfit via scan/adjust, Hairstyle, Beard and grooming, event styling, optional Try-on and analysis history. Offer manual outfit inputs and existing manual grooming or Profile correction where supported. Photo tools disclose input and consent first. Unavailable inputs lead to retake or an existing manual path. |
| Wardrobe · Manage and use owned clothing | Lead with inventory and Add garment when empty. Categories, search/filter/sort and detail support finding and organizing items. Manual add/edit and photo import/extraction share one intake hierarchy. Build Outfit is a contextual shortcut. Insights and wear history follow the inventory. On no matches reset filters, and on empty data offer manual entry. |
| Profile · Personal understanding and control | Lead with identity, Current appearance, Style DNA, Preferences, Goals, Lifestyle and constraints. Include correction and explicit clearing in the relevant editor. Saved Looks is a distinct library. Learning and privacy controls precede Account, Settings, Support and existing Subscription. Show scope and evidence status. Guests see local information and a sign-in action where account storage is needed. |

## 7. Complete current destination inventory

Paths beginning with `+` append to the stated parent. All entries have class **B** (mounted, incomplete verification) unless an **A** evidence layer is stated. **S** means shell route permitted for explicit guests, ordinary signed-out users go to Entry. **P** means public. **O** means an owner operation/read requires authentication even where the URL is **S**. **G** means supported local/ephemeral guest scope exists for the named operation. **E** means governed for the indicated action. “Extra” is in-memory route context. A dash means no required route payload. Except where named, URL query and path parameters are absent. Producers are service families, with base contracts detailed in §8. Scope of data is separate from route reachability.

| # | Screen and route | Parent / owner | Entry and inputs | Access, producer, verification |
|---|---|---|---|---|
| 1 | Splash `/splash` | Global / launch | Startup; session/local flags | P · local/auth bootstrap · source |
| 2 | Entry `/entry` | Global / auth | Launch, guard, guest entry, auth | P · local guest flag · captured entry |
| 3 | Vibe `/onboarding/vibe` | Global / onboarding | Entry/onboarding; choices | P/G · local questionnaire · source |
| 4 | Camera permission `/onboarding/camera-permission` | Global / onboarding | Optional photo path; permission | P/G · device/consent · source |
| 5 | Capture `/onboarding/photo-capture` | Global / onboarding | Permission/photo shortcut; optional source extra | P/G · media device/picker · capture only |
| 6 | Analysis `/onboarding/analysis` | Global / onboarding | Capture; image bytes extra | P/G · supported analysis adapter · source and synthetic evidence |
| 7 | Onboarding result `/onboarding/result` | Global / onboarding | Analysis; image bytes, outfit snapshot/failure extras | P/G · local result/ephemeral content · source |
| 8 | Onboarding account `/onboarding/account` | Global / auth | Onboarding result; mode extra defaults register | P · auth/conversion · source |
| 9 | Create account `/create-account` | Global / auth | Entry/sign-in; form | P · auth · A guarded registration |
| 10 | Sign in `/sign-in` | Global / auth | Entry, gate, account switch; form | P · auth · A browser sign-in |
| 11 | Assistant `/assistant` | Global / Stylist | Floating button, prompts; query URL or initialQuery extra | P/G/O · assistant chat · scoped tests |
| 12 | Reasoning `/reasoning` | Global / knowledge | Existing guidance entry; query URL or extra | Guest blocked by guard; signed-out path lacks equivalent explicit redirect in guard. Service eligibility governs actions · E governed guidance |
| 13 | Home `/home` | Shell / Home | Tab, sign-in redirect; optional onboarding extra | S/G/O · local, profile, wardrobe, daily/event summaries · guest capture |
| 14 | Daily Outfit `+daily-outfit` | Home / Home | Today card; optional occasion string extra | S/G/O · Today read, refresh/save/wear as supported · A scoped read |
| 15 | Try-on `+try-on` | Home / Try-on | Home/Stylist; garment IDs, source, title, optional job ID extra | S/O · provider capabilities, jobs, consent · mocked integration |
| 16 | Discover `/discover` | Shell / Discovery | Tab, contextual explore; section/filter state | S/G/O · looks, For You, trending, events · A scoped reads and INR card |
| 17 | Look Details `+look-details` | Discover / Discovery | Card; look ID string extra | S/G/O · curated look/local fallback · scoped read |
| 18 | Stylist `/stylist` | Shell / Stylist | Tab; task menu | S · local task catalogue · guest capture |
| 19 | Outfit Scan `+scan-outfit` | Stylist / scan | Scan tile; photo/consent | S/G/O · outfit analysis · capture/scoped tests |
| 20 | Scan processing `+processing` | Scan / scan | Submit; run ID extra | S/G/O · run or transient response · source/test |
| 21 | Scan analysis `+analysis` | Scan processing / scan | Completion; typed result context or map extra | S/G/O · analysis response/history where eligible · scoped tests |
| 22 | Outfit Builder `+build-outfit` | Stylist / Builder | Stylist/Home/Wardrobe/event; optional occasion, event ID/title, preferred item ID | S/O · wardrobe and outfit contracts · A mounted engine |
| 23 | Generation `+generation` | Builder / Builder | Submit; occasion, mood, fit, colorPalette required, optional query/event/item extras | S/O · Generate/Compose · A mounted API |
| 24 | Recommendation `+recommendation` | Generation / Builder | Result; request/recommendation JSON and optional candidates extra | S/O · response, Candidates/Swap/Save · A mounted round trip |
| 25 | Hairstyle `+hairstyle` | Stylist / hairstyle | Hairstyle or face scan; consent/photo | S/G/O · hairstyle analysis · capture/synthetic |
| 26 | Hair processing `+processing` | Hairstyle / hairstyle | Submit; image metadata and optional front/side bytes extras | S/G/O · analysis/ephemeral adapter · synthetic |
| 27 | Hair result `+result` | Hair processing / hairstyle | Completion; HairstyleAnalysisResult extra | S/G/O · evidence/QC-04 result · widget/synthetic |
| 28 | Hair details `+details` | Hair result / hairstyle | Recommendation selected; HairstyleRecommendation extra | S/G/O · transient data · source |
| 29 | Grooming `+grooming` | Stylist / grooming | Grooming task; photo or supported manual selection | S/G/O · grooming services · scoped tests |
| 30 | Grooming processing `+processing` | Grooming / grooming | Submit; photo/manual map or gated request extra | S/G/O, gated E · analysis adapter · scoped synthetic |
| 31 | Grooming result `+result` | Grooming processing / grooming | Completion; result, legacy map or gated service extra | S/G/O, gated E · response · widget/synthetic |
| 32 | Grooming details `+details` | Grooming result / grooming | Select; recommendation or gated typed context extra | S/G/O, gated E · transient detail · source |
| 33 | Events `+events` | Stylist / Events | Stylist planning; owner calendar | S/O · events API · scoped tests |
| 34 | Add event `+add` | Events / Events | Calendar add; optional DateTime extra | S/O · events create · source/test |
| 35 | Event details `+details` | Events / Events | Home or calendar; EventItem extra | S/O · event actions/outfit context · source/test |
| 36 | Edit event `+edit` | Events / Events | Details/list edit; EventItem extra | S/O · events update · source/test |
| 37 | Analysis History `+analysis-history` | Stylist / analysis | Stylist history; owner session | S/O · run list · scoped tests |
| 38 | History details `+details` | Analysis History / analysis | History list; run ID extra | S/O · owner run retrieval · scoped tests |
| 39 | Wardrobe `/wardrobe` | Shell / Wardrobe | Tab or task handoff; inventory | S/G/O · local/owner inventory · A guarded reads, browser list |
| 40 | Add category `+add-category` | Wardrobe / Wardrobe | Add garment; category selection | S/G/O · available categories/config · source |
| 41 | Add/edit garment `+add-item` | Wardrobe / Wardrobe | Category/detail; args or category extra, existing item for edit | S/G/O · local/manual or owner CRUD · A guarded owner writes |
| 42 | Garment details `+item-details` | Wardrobe / Wardrobe | Item select; string ID extra | S/G/O · scoped item, wear actions · A scoped persistence/read |
| 43 | Extraction `+extraction` | Wardrobe / Wardrobe | Photo intake or Stylist; optional bytes/filename extras | S, owner save · garment analysis/run and candidate save · scoped tests |
| 44 | Profile `/profile` | Shell / Profile | Tab, header, onboarding; optional isEstablished extra | S/G/O · local profile, user and learning endpoints · A scoped owner reads |
| 45 | Preferences `+preferences` | Profile / Profile | Editor; current owner/local values | S/G/O · preferences/attribute actions · A sparse write and clear |
| 46 | Saved Looks `+saved-looks` | Profile / Profile | Profile, result follow-up; library scope | S/G/O · owner Saved Looks and supported local experience · A guarded owner read |
| 47 | Saved Look details `+details/:id` | Saved Looks / Profile | Library or link; URL ID, optional SavedLookItem extra | S/G/O · owner-scoped hydration/local snapshot when available · A fresh reopen |
| 48 | Subscription `+subscription` | Profile / account | Profile settings; — | S · Flutter surface · source, billing completion unverified |
| 49 | Support `+support` | Profile / account | Profile; — | S · Flutter surface · source, delivery unverified |
| 50 | Settings `+settings` | Profile / account | Profile; preferences/account actions | S/G/O · local settings and owner auth/account APIs · source/scoped account checks |

### In-screen destinations and overlays

These are excluded from the 50-URL count. Each inherits its parent auth access, unless a stricter state or action is listed. No separate link or parameter is declared for these destinations. Payloads are local selections, result objects or form data. The source call-site index at the end includes 46 direct Flutter modal and picker calls, with repeated confirmation variants included.

| Parent / owner | Entry and destination | State, producer and current evidence |
|---|---|---|
| Entry/auth | Continue without account, password help, post-auth conversion, consent/confirmation/error feedback | Explicit guest flag and pending intent. Auth service where wired. Merge/Keep/Discard and safety confirmation use local content and owner APIs only on explicit conversion. B source/scoped tests. |
| Home | City selection, daily plan/wear options, insight and quick-task sheets, Home variant states | Local selections, daily result and owner planning state where available. B guest surfaces and scoped reads. |
| Discover | For You, Trending, category/search/filter, Discover editorial detail and Edit sheet, Style Battles, Dream Outfit, Products, Complete Looks, Budget, offers | Local editorial assets/inputs and API lists, IDs, offers and caps per section. A API pricing/offers/filter checks, B UI transactions. |
| Stylist/Assistant | Input methods and consent, assistant media picker, appearance tool/service selection, scan result panels | Media or supported manual values. Assistant/analysis APIs scoped by session; B. Fashion Reasoning and gated guidance panels E. |
| Recommendation | Candidate selection, slot swap and Save | Candidate/slot/request context and current result. A API, B complete browser. In-screen result remains the parent. |
| Events | Pick date/time, event deletion confirmation | Date/time form state or current EventItem; owner events mutation. B. |
| Try-on | Photo/preview consent and help surface | Image, supported garment set and eligible provider; B mock scope. |
| Wardrobe | Search/filter/sort, insights, add-mode/media intake, extraction candidate edit, garment removal and wear confirmation | Local inventory or owner CRUD/analysis, selected garment/candidate. B mixed widget/source, A guarded CRUD. |
| Profile | Identity/edit/share, Style DNA, Current appearance, hair/beard and skin/body review/edit, goals/date, lifestyle and constraints, preferences and suggestion review, learning/privacy, removal confirmation, account management | Local state where supported or owner profile/attribute/learning/account contracts. A scoped checked edits, B complete UI flow. Retain explicit clear and no automatic acceptance. |

## 8. Canonical feature registry

Shortcut launch and return behavior below are proposed where the current code lacks an explicit contract. Owner access always applies to persisted IDs. Preserve only existing session or local state of the correct authority.

| Feature and canonical location | Existing producer/implementation | Shortcut, required context and return |
|---|---|---|
| Outfit Builder · Stylist `/stylist/build-outfit` | Builder/Generation screens, POST `/v1/outfits/generate` and `/v1/outfits/compose` | Home, Stylist, Wardrobe landing/item, event details. Occasion/event/owned preferred item optional. Return to origin with filters and local draft if valid. Owner inventory required for mounted result. |
| Recommendation · Stylist Builder → Generation → Recommendation | `OutfitRecommendationScreen`, mounted result DTO | Generation or valid in-session resume. Keep request, current candidate and QC evidence. Back to editable Builder with no replay. |
| Candidate selection · Recommendation | Candidates from Generate/Compose and `/v1/outfits/candidates` | Choose an alternative within the same result, update selected result using existing contract, keep request and return focus. Owner scope. |
| Slot swap · Recommendation sheet | `OutfitSlotSwapSheet`, `/v1/outfits/swap-slot` | Existing slot, result, eligible replacements. Cancel leaves selection intact. Apply supported changes and refresh reasons. Owner scope. |
| Saved Looks · Profile `/profile/saved-looks` | Library/detail screens; Builder save `/v1/outfits/saved`, reads/removal `/v1/looks/saved` | Save in place, optional View Saved Look. Preserve current result and exact saved ID. Owner record or supported explicitly local snapshot only. |
| Ask Stylist · Stylist, global `/assistant` | AssistantScreen and `/v1/assistant/chat`, existing media/feedback/save adapters | Global floating entry and task prompts. Optional safe prompt, keep draft in session. Pop to caller. Supported guest conversation distinct from gated writes. |
| Garment extraction · Wardrobe `/wardrobe/extraction` | `WardrobeExtractionScreen`, garment analysis/run/candidate save services | Manual add's photo option and Stylist shortcut. Consent and photo, candidate selection/edit and explicit save. Return to Wardrobe or intended garment workflow. Guest must be prompted for owner-only actions. |
| Try-on · Stylist tool, physical `/home/try-on` | TryOnScreen and `/v1/tryon/capabilities`, jobs and result media | Home Today and Stylist entries. Source and garment IDs, valid photo/consent and eligible provider. Back to invoking flow. Preserve only authorized job context, no photo in URL. |
| Appearance assessment · Stylist for runs, Profile for current reviewed data | Onboarding and Stylist analysis adapters; owner `/v1/users/me`, facial profile and attribute actions | Profile launches a supported assessment or manual editor. Keep analysis result distinct from current data until explicit supported acceptance. Return to exact section. |
| Hairstyle · Stylist `/stylist/hairstyle` | Hairstyle input/processing/result/detail, `/v1/analysis/hairstyle` and ephemeral variant | Profile/Stylist shortcut where appropriate. Photo and optional angles, consent, safe retry or Profile manual correction. Do not persist guest result implicitly. |
| Grooming · Stylist `/stylist/grooming` | Grooming screens, `/v1/analysis/grooming` and ephemeral/manual paths | Profile or task list. Preserve supported manual attributes or consented photo within session. Return to input/edit, gated tooling remains excluded. |
| Events · Stylist `/stylist/events` | Events list/form/detail and `/v1/events` | Home real upcoming card. Event object/date and owner session. Return to calendar or Home as launched. Builder handoff carries occasion/display context, date does not imply suitability. |
| Profile editors · Profile root or `/profile/preferences` | Existing identity, current appearance, goals, constraints, preferences and learning editors, owner User Model and attribute operations | Stylist prompts review of relevant existing field. Keep original task and explicit correction/clear. On return reread only under existing contracts, ask before a new calculation. |

## 9. Cross-tab and contextual navigation

“Return” means proposed back target when invoked in-app. On a fresh link without valid history use the destination's parent. O means protected data/action, G means supported guest scope. Section and sheet links stay in the current tab.

| Origin and customer reason | Context → destination / selected tab | Return and guard |
|---|---|---|
| Home Today card · decide now | Optional occasion and current daily context → Daily Outfit / Home | Home; G example, O owner data/actions |
| Home plan action · build with clothes | Optional request context → Builder / Stylist | Preserve Home origin; O for generate |
| Home resume · continue | Valid still-live request/run/result → owning screen / owning tab | Home; same scope, stale → task start |
| Home event card · prepare | Authorized EventItem → Event Details / Stylist | Home; O, missing → Events or Home |
| Discovery product · compare | Catalog product and offer context → product/offer sheet / Discovery | Same card and scroll; G/O by data scope |
| Discovery Complete Looks · explore a set | Look/composition and ownership/price provenance → Complete Looks section / Discovery | Previous section/filter; scoped mixed data |
| Discovery budget · limit spend | Existing INR cap/scope → Budget group / Discovery | Restore filter context; show unpriced/unknown appropriately |
| Stylist task · build | Optional occasion/item → Builder / Stylist | Stylist; O for generate |
| Stylist lacks clothing · add items | Missing requirement → Wardrobe inventory/add / Wardrobe | Recover draft if valid; G local or O owner |
| Stylist needs a fact · review it | Named field → existing Profile editor / Profile | Review task before recalculation; O for owner write, supported local scope distinct |
| Wardrobe build · use owned pieces | Optional preferred item ID → Builder / Stylist | Inventory/item with state; owner ID scoped |
| Wardrobe photo · add pieces | Optional fresh photo → extraction / Wardrobe | Return to add/inventory after explicit save or cancel |
| Recommendation alternatives · choose | Existing candidates/request → selector / Stylist | Current result; O, retain context |
| Recommendation swap · adjust | Result and slot → swap sheet / Stylist | Result and focus origin; O |
| Recommendation Save · keep | Explicit save, returned ID → optional Saved Looks / Profile | Keep result available; O mounted save and hydrate |
| Profile library · recall | Scoped saved ID → detail / Profile | Library selection/scroll; G only supported local snapshot, O owner |
| Profile current data · correct | Existing field/status → editor / Profile | Parent with visible status; explicit clear, guest local only where supported |

## 10. Navigation interaction rules

- **Primary and secondary.** Five equal tab destinations with persistent identity. Inner sections and nested forms stay inside feature branches. Contextual actions open the canonical feature and carry only supported inputs. Launch, onboarding, authentication and Assistant use the global layer.
- **Back and browser history.** Close the active overlay first, then return to its opener. Pop nested steps, including a cross-tab caller if present. Browser Back and Forward restore safe view intent without repeating a write, rerunning analysis or resubmitting a photo. Later verify the history behavior of each current `go/push` call site.
- **Tab switching and reselection.** Restore the previous branch stack on switch. Preserve existing camera stopping behavior. Reselection should have a predictable root outcome consistent with the current shell. Review dirty-form handling before any stack reset.
- **Deep links and refresh.** Saved Look ID supports scoped hydration. Assistant/Reasoning URL query initializes input and must carry no private material. For missing in-memory extras, offer a clearly labeled safe route to the task start or library. Revalidate owner or guest scope before hydration. Keep existing URLs and named routes.
- **Resume and cancel.** Show Resume only with a usable live draft or retrievable authorized record. Cancel unwinds the task, confirms unsaved changes when appropriate, and stops camera/media. A persistent job is eligible for Resume only through an existing verified job contract.
- **Authentication interruption.** Sign-in gate explains the specific owner-only task and offers return/cancel. Use the existing allowlisted pending intent mechanism where supported. After sign-in, verify owner and eligibility, show explicit guest conversion when relevant, then return to a safe preview/input step. Never resubmit a protected action automatically.
- **Overlays and retailer links.** Dismiss returns focus to the invoking action. External retailer link uses existing allowlist/attribution and browser link handling, then retains product, cap and filters on return where still valid. Refresh price/availability only through current contracts. [Guard](../../newproject/flutter_application_1/lib/app/router/auth_guard.dart) · [PendingAuthIntent](../../newproject/flutter_application_1/lib/shared/utils/pending_auth_intent.dart) · [Post-auth flow](../../newproject/flutter_application_1/lib/features/auth/presentation/post_auth_flow.dart).

## 11. Guest and authenticated access

| Feature | Guest browsing/local | Guest ephemeral | Owner read/write and sign-in point |
|---|---|---|---|
| Home, Today, Discovery | Browse shell and examples, local editorial choices, supported catalog | — | Read scoped daily/catalog context; gate saved/wear/owner signal operations at action |
| Assistant, outfit scan | Browse prompts and capture where eligible | Supported guest assistant/analysis adapters with consent | Require account for owner-saving/history and account-only actions |
| Builder, recommendation | Browse entry and input surface | No verified guest equivalent for mounted owned build | Require owner inventory and session before protected Generate/Compose, candidates/swap/save |
| Hairstyle and grooming | Browse manual choices where offered | Supported ephemeral photo paths, consent | Owner history and reviewed profile updates require account |
| Wardrobe and extraction | Supported local manual wardrobe and separate guest intake surface | Eligibility varies by analysis; verify extraction before making a guest claim | Owner CRUD, protected analysis and candidate writes prompt at the actual boundary |
| Profile, correction and clear | “On this device” where local fields exist | — | Owner read/write and explicit clear, suggestions, learning/privacy actions remain scoped |
| Saved Looks and analysis history | Supported local look snapshots only, no owner history | Session result where available | Owner library, detail hydration/remove and analysis runs require owner |
| Events and try-on | Browse routed surfaces where exposed | No additional capability assumed | Owner calendar writes plus eligible provider, media and consent requirements |
| Subscription, support and settings | Existing surfaces; local settings where supported | — | Account changes gated. Billing and support completion unverified. |
| Reasoning, K8–K14 | Existing reasoning guest restriction | Governed | Auth alone confers no knowledge eligibility. Arm C blocked. |

Guest conversion keeps local and account records separate until a customer explicitly chooses an allowed conversion. Revalidate scope after sign-in, logout, expiry or account switch. Clear owner-derived view state on loss of authority. [Guest/owner evidence](../validation/FRA-02B_CUSTOMER_JOURNEY_BASELINE.md) · [Post-auth conversion](../../newproject/flutter_application_1/lib/features/auth/presentation/post_auth_flow.dart).

## 12. First-slice screen hierarchy

Each row describes what the screen should lead with and disclose as needed. All owner records use the existing scope. Loading must distinguish genuine work from empty data. Use existing route and widget families as candidates.

| Screen and purpose | Primary action and required information | Secondary/optional and component candidate | Loading, empty, and error/recovery | Access and previous → next |
|---|---|---|---|---|
| Wardrobe landing · orient | Find clothes or Add garment when empty. Distinguish local/owner scope. | Categories, filters, Build outfit; WardrobeScreen. Insights secondary. | Loading inventory; empty → manual add; failure → retry while retaining filters. Wardrobe list API/local store. | Guest local or O; Home/tab → list/add |
| Inventory list · find a piece | Select garment using existing item metadata and available image. | Search/filter/sort, category and context actions; existing inventory cards. | List load; no results → clear filters; fetch failure → retry/list state. | Local/O; landing → details |
| Garment details · inspect/use | Use in outfit or Edit based on caller. Show scoped item facts. | Wear/history where supported, delete confirm, detail widget. | Item load, missing/deleted → list, denied → scope-appropriate recovery. | Local/O; list → Form or Builder |
| Add/edit garment · record a piece | Save valid known fields; category, editable garment metadata and optional photo per form. | Photo extraction and cancel. Reuse category and item form. | Saving; missing fields inline; preserve entered values on retry. Local store/wardrobe CRUD. | Local/O; add/category/detail → detail or list |
| Builder entry · set request | Build using current owned eligibility and existing occasion, mood, fit and colorPalette request fields. | Optional query and contextual event/preferred item; current Builder input widgets. | Loading wardrobe if needed; insufficient eligible items → Wardrobe; preserve supported inputs on errors. | O generation; Wardrobe/Stylist/Home/event → Generation |
| Generation/Compose · get result | Show processing and the submitted context; cancellation/back where safe. | Existing generation screen and Generate/Compose; no latency promise. | Waiting; no eligible complete outfit → specific existing reason or safe generic message; transport failure → retry from same inputs. | O; Builder → Recommendation or recovery |
| Recommendation · decide | Review the outfit and Save when valid. Show pieces, current request and actual QC-01 reasons. | Alternatives, swap, compatibility and factor details on demand; existing recommendation widget. | Pending update; invalid or stale result → Builder; rerun only on deliberate action. | O; Generation → candidate/swap/save |
| Alternatives and candidate selection · compare | Select current eligible alternative by actual pieces and evidence. | Inspect details or go back. Existing candidate controls and Candidates API. | Show progress if fetching; no alternatives → current result; failure → retry/close without replacing selection. | O; Recommendation ⇄ selector |
| Slot swap · substitute | Choose eligible garment for specific slot. | Review reason/compatibility changes; existing swap sheet. | Loading options; none → keep current item; failure → retain result and retry. | O; Recommendation ⇄ Swap |
| Save action · keep a decision | Save current result via existing route; confirm only on success. | Optional follow-up to Saved Looks; expose source/versioned evidence where provided. | Pending save; expired result → regenerate only by choice; errors preserve outcome, avoid duplicate automatic retry. | O; Recommendation → optional Profile library |
| Saved Looks library · find again | Open saved snapshot with date/title where known. | Existing list/search if supported, remove with confirmation. | Loading; empty → Builder; restricted/unavailable → scope-safe retry. Saved list API. | O, supported local separate; Profile/result → saved detail |
| Historical detail · understand past choice | Read preserved pieces and historical reasons/score units for scoped ID. | Remove or back; existing detail and hydrated record. | Hydrate by ID; missing/denied message avoids leaking existence; incomplete legacy fields labeled unknown. | O or valid local snapshot; library → detail → library |

## 13. Content and action hierarchy

Sections 6 and 12 define primary, secondary and recovery actions for all tabs and first-slice screens. Keep one primary action per task state. Expose filters, optional inputs and account administration in secondary positions. Expand evidence details, factor points, history and wear insights on request. Keep scope, insufficiency, consent, stale data and failed writes visible where they affect the decision. Score/rank/progress and decorative achievements sit below practical actions. Reuse existing components and semantic theme roles. Geometry, typography, color and final styling belong to later design.

## 14. Customer-facing terminology

“Yes” marks proposed wording requiring owner review before rollout, even where the responsibility itself is approved. “Existing” marks established wording or contract carried forward.

| Current → proposed | Meaning and ambiguity to resolve | Internal reference | Review |
|---|---|---|---|
| Discover → Discovery concept, Discover tab candidate | Browse products and inspiration, distinct from recommendation building | `/discover` | Yes for display label |
| Stylist → AI Stylist heading, Stylist tab candidate | Guided task area, not a promise of calibrated outputs | `/stylist` | Yes |
| Build Outfit → Build an outfit action / Outfit Builder heading | Create an outfit from owned clothing | `build-outfit`, Generate/Compose | Yes for final copy |
| Outfit Scan → Outfit Scan | Photo-based outfit feedback with consent | `scan-outfit` | Existing |
| Face Scan / analysis → Appearance assessment | One supported image run, with limits per attribute | Analysis and facial-profile services | Yes |
| Style DNA → Style DNA with descriptive subtitle | Customer's style profile and known inputs, avoid implying biological permanence | Profile summary | Yes for subtitle |
| Saved Looks → Saved Looks | Explicitly kept outfits, separate from analysis history | `saved-looks` | Existing |
| Score / Match → Compatibility | Defined score with source-specific unit; component points carry signs | QC-02 score DTO | Existing policy; label review |
| Wardrobe items → Owned pieces | Items recorded as owned, distinct from catalog pricing | Wardrobe item ID | Yes for copy |
| Complete Looks → Complete Looks | Existing mixed/cat compositions, subtotal only when eligible | `/v1/discovery/looks/complete` | Existing |
| Dream Outfit → Dream Outfit · inspiration | Illustrative draft, commercial availability uncertain | Discovery Edit local model | Yes for qualifier |
| Shop within a budget → Budget Discovery | Temporary INR cap, item vs outfit scope | Discover filters | Yes |
| Inferred → Estimated | Limited observation with evidence status | QC-04 and User Model authority | Yes |
| Confirmed → Confirmed | Owner confirmed/corrected, with distinct explicit clear | Attribute actions | Existing policy |
| Unknown / empty → Unknown or Cleared, as appropriate | No usable fact versus deliberate owner clearing | User Model and QC metadata | Yes for wording |
| Older result → Historical result | Snapshot from earlier decision, provenance and score version | Saved hydration/history | Yes |

Internal Casual ambiguity may justify an optional request clarification where independently supported. It provides no evidence of a customer preference conflict. Avoid unsupported speed, personalization, accuracy and suitability claims.

## 15. Responsive navigation

| Available logical width | Proposed shell and content behavior |
|---|---|
| 320 | Keep five named bottom destinations using tight-width labels reviewed for fit. Stack lists/details and provide full-height scrollable forms/sheets when needed. Validate text scaling before label choice. |
| 390 | Keep existing labeled bottom navigation. Preserve selected tab during task sheets, accessible safe-area padding and keyboard handling. |
| 600 | Test bottom navigation at medium widths first. Probe a compact rail only if measured space, reading order and task continuity improve. Constrain forms and results. |
| 900 | Review a labeled adaptive rail with constrained content. Nested detail remains the same route and hierarchy. Dialogs may be centered while keeping focus and dismissal semantics. |
| 1280 | Compare labeled rail/sidebar with the observed centered content and wide bottom nav. Retain readable content widths. A future list-detail presentation must preserve URL/back semantics and selected record across resize. |

Use available width at the shell and parent constraints in features. Keep tab order, selected semantics, branch stack, valid form state and focus through resize. Rail/sidebar patterns require design review. Previous capture evidence covers 390 and 1280 only.

## 16. Accessibility

Expose selected tab, destination label, dialog title and scoped loading/error status to assistive technology. Move focus to the new screen heading after navigation, return it to the invoking control after dismissal, and trap focus in modal content until closed. Support keyboard tab order, Enter/Space activation and Escape where dismissal is safe. Provide a visible focus indicator, 48 logical pixel touch targets, reflow at 200% text scaling, and readable state labels without relying on color or glyphs. Respect reduced motion for navigation, loading and analysis states. Confirm bottom bar labels, consent controls, scroll-to-action and overlays with screen reader and keyboard at narrow and wide widths.

## 17. Existing and proposed route mapping

| Area | Existing paths retained | Proposed frontend responsibility |
|---|---|---|
| Home | `/home`, `/home/daily-outfit`, `/home/try-on` | Today and real resume stay on Home. Keep Try-on URL while surfacing the primary entry in Stylist. |
| Discovery | `/discover`, `/discover/look-details` | Organize filters, products, offers, Complete Looks and budget as current nested content/sheets. Review reload behavior before proposing linkable catalog details. |
| Stylist | `/stylist` and all existing task trees | Keep Builder and recommendation paths; improve contextual handoffs, selector and return/fallback behavior. |
| Wardrobe | `/wardrobe` and all nested paths | Promote canonical extraction and direct add; keep Stylist extraction shortcut. |
| Profile | `/profile` and all nested paths | Group editors and administration; keep stable Saved Look ID route. |
| Global | All 12 declarations in §7 | Reuse one Assistant, existing auth/consent flow and guarded reasoning. No new URLs proposed as necessary for the first slice. |

Future frontend work includes hierarchy and labels, preserving context on safe back/cancel, scope-aware hydration/fallbacks, and accessibility/width validation. Refresh-safe resume beyond saved IDs, restoration of volatile input and linkable event/product details require a separately reviewed contract when needed.

## 18. Capability and governance map

**A** mounted with scoped evidence and **B** mounted incompletely verified form the current product. **C** internal/disconnected, **D** missing and **E** governed/deferred remain annotations outside available customer destinations.

| Boundary | Design consequence and evidence |
|---|---|
| A/B mounted owner Builder and library | QC-01 separates requested occasion, confirmed profile and actual scored evidence. QC-02 preserves source/version, normalized compatibility where the denominator is defined, and signed component points. Historical client snapshots are provenance-limited. |
| A/B Discovery | QC-03 preserves INR cap scope and source currency. Keep unknown prices/currency visible, mixed-currency exclusion and comparable full-price subtotal rules. Owned pieces have no catalog acquisition cost. |
| B appearance | QC-04 separates consent, accepted photo, attribute assessability, retake and recommendation eligibility. Roll stays diagnostic by default. No calibrated promise. |
| A/B Module 2 | Confirmed/corrected values are authoritative within existing scope. Explicit clear survives inference. Estimated and historical data carry their own labels. Stored fields influence journeys only where the current contract consumes them. |
| C Module 4 | Internal Arm B tested separately. Shared decision session and internal result projections remain disconnected from customer routes. |
| E Module 3 / Arm C | Knowledge eligibility, publication and authorization are separate. K8–K14 remain dormant. Arm C blocked by missing verified applicable offline permission. |
| D/E expanded Builder and release features | Builder budget enforcement and essential-slot partial recommendations are outside the mounted contract. Verified notification delivery/global rank, new learning claims, live provider assurances and billing completion require evidence or separate product decisions. |

The first slice has no identified dependency on a new API when existing contracts and transient session state suffice. Durable resume, stable event/product links, real try-on availability, support/billing and governed intelligence would require independent contracts or verification before they become customer promises. [Capability mapping](../architecture/FRA-03B_UI_UX_CAPABILITY_MAPPING.md) · [Controlled comparison](../validation/FRA-03B_CONTROLLED_INTELLIGENCE_COMPARISON.md).

| Gap | Carried-forward status |
|---|---|
| V06-01 | Browser Builder submit/swap/save, budget submission and photo analysis submission remain open. |
| V06-02/03 | Legacy Saved Looks occasion and bare-currency Flutter expectations remain unresolved. |
| V06-04 | Four history writer image fixtures still need valid authorized synthetic imagery. |
| V06-05 | Broader backend run lacks final results. |
| V06-06 | Representative photographs and a live Ollama-dependent customer journey remain unverified. |
| V06-07 | Fixed synthetic IDs addressed controlled comparison only. |

[Consolidated verification](../validation/FRA-02C_6_CONSOLIDATED_QUALITY_VERIFICATION.md) · [FRA-01 baseline](../validation/FRA-01_FUNCTIONAL_REALITY_AUDIT.md) · [FRA-02A PostgreSQL](../validation/FRA-02A_POSTGRESQL_VERIFICATION.md).

## 19. Design walkthroughs

Walkthroughs are desk reviews. The existing entry-screen heuristic baseline is 6/10 from C.1. The main severity-3 issue is discoverability of the owned-outfit task where Scan dominates. Severity-2 issues include guest/example ambiguity and status labels. C.2 addresses these in the proposed hierarchy. A new observed usability score requires an implemented design and actual evaluation.

| Scenario and outcome | Proposed path and customer decision | Confusion and recovery | Existing support and remaining verification |
|---|---|---|---|
| 1. First-time guest explores | Entry → Continue without account → Home → Discovery; choose browsing | Example vs personal advice; label scope and preserve back to Home | Guest capture/path. Verify network-backed guest browse, keyboard and cancel. |
| 2. Returning owner decides what to wear | Home → Today or valid Resume; decide use existing idea or build | Stale result; show current eligibility and task start | Today read and mounted Builder. Verify actual resume and Today mutations. |
| 3. Add first garment | Wardrobe empty → Add garment → category/form → detail | Photo may appear required; lead with manual add and preserve form on error | Guarded local/owner paths. Verify first live browser add. |
| 4. Build with owned garments | Wardrobe → Builder → Generation → Recommendation; set supported request | Shopping expectation; name owned scope and relevant reasons | Mounted Generate/Compose. Verify browser submit and result. |
| 5. Insufficient wardrobe | Builder → no result → Wardrobe → add → return to Builder | May expect a partial outfit; show current unmet need and preserve inputs if valid | Existing required-slot/empty behavior. Verify actual return and draft handling. |
| 6. Swap garment | Recommendation → Slot swap → select replacement → result | Alternatives vs replacing slot; use slot-specific language and keep original on cancel/error | Mounted Swap, QC-01/02. Verify focus, reasons and browser commit. |
| 7. Save and reopen | Recommendation → Save → Profile Saved Looks → detail | History vs explicit save; success only after response, use stable ID | Guarded save/fresh reopen and owner scope. Verify browser chain and scoped deep link. |
| 8. Browse within INR limit | Discovery → Budget → item or total cap → product/Complete Looks | Unknown prices or mixed currency; display scope and offer reset | Mounted pricing/filter cases and ₹350 read. Verify browser submit and retailer return. |
| 9. Review appearance | Profile → Current appearance → evidence/manual edit or Stylist assessment | Estimated may look confirmed; show authority, limits and consent with manual recovery | QC-04 scoped tests. Verify browser consent/submission and representative evidence. |
| 10. Correct or clear preference | Profile → Preferences → edit or explicit clear → visible state | Clearing may look like failed save; explain current status and allow retry | Scoped sparse update and clear. Verify UI refresh and owner switch. |
| 11. Signed-out protected link | Saved detail link → Entry → Sign in → safe scoped return | Direct URL is not authorization. Missing/denied data → library, cancel → Entry or prior safe context | Guard plus pending intent paths exist. Verify cold-link, canceled sign-in and account mismatch. |
| 12. Narrow and wide navigation | Switch branches and open same detail at 320/390/600/900/1280 | Resize may change selected tab, close sheet or hide action; preserve focus and branch | Bottom bar observed at 390/1280. Verify intermediate widths, adaptive shell and accessibility. |

## 20. Required product-owner decisions

Review exact tab and tool display labels, canonical shortcut placement and return semantics, dirty-form behavior on reselection, and which widths warrant a rail or sidebar. Confirm Discover section terminology and how to explain unknown/subtotal pricing within QC-03. Review which genuine unfinished states merit Resume and whether any eventual persistent contract is worth separate scope. Retain current authority, consent, knowledge and pricing policies while these proposals are reviewed.

## 21. Readiness for FRA-03C.3

Ready for owner review and separately authorized C.3 design work using the approved policy set and the mounted first slice. Product acceptance and production readiness remain gated by the browser and accessibility scenarios, proposed interaction decisions and the evidence gaps above.

### Overlay call-site index

Paths below are relative to `newproject/flutter_application_1/lib`. The index covers direct `showModalBottomSheet`, `showDialog`, `showDatePicker` and `showTimePicker` references in features/shared. Reusable wrapper calls may share one indexed construction site.

- [features/assistant/presentation/assistant_screen.dart:207](../../newproject/flutter_application_1/lib/features/assistant/presentation/assistant_screen.dart#L207)
- [features/auth/presentation/post_auth_flow.dart:111](../../newproject/flutter_application_1/lib/features/auth/presentation/post_auth_flow.dart#L111)
- [features/auth/presentation/post_auth_flow.dart:206](../../newproject/flutter_application_1/lib/features/auth/presentation/post_auth_flow.dart#L206)
- [features/auth/presentation/post_auth_flow.dart:262](../../newproject/flutter_application_1/lib/features/auth/presentation/post_auth_flow.dart#L262)
- [features/auth/presentation/post_auth_flow.dart:310](../../newproject/flutter_application_1/lib/features/auth/presentation/post_auth_flow.dart#L310)
- [features/auth/presentation/screens/sign_in_screen.dart:195](../../newproject/flutter_application_1/lib/features/auth/presentation/screens/sign_in_screen.dart#L195)
- [features/discover/presentation/discover_screen.dart:1110](../../newproject/flutter_application_1/lib/features/discover/presentation/discover_screen.dart#L1110)
- [features/discover/presentation/discover_screen.dart:492](../../newproject/flutter_application_1/lib/features/discover/presentation/discover_screen.dart#L492)
- [features/discover/presentation/widgets/discovery_edit.dart:107](../../newproject/flutter_application_1/lib/features/discover/presentation/widgets/discovery_edit.dart#L107)
- [features/discover/presentation/widgets/existing_user_for_you_widgets.dart:2161](../../newproject/flutter_application_1/lib/features/discover/presentation/widgets/existing_user_for_you_widgets.dart#L2161)
- [features/discover/presentation/widgets/product_offer_comparison_sheet.dart:801](../../newproject/flutter_application_1/lib/features/discover/presentation/widgets/product_offer_comparison_sheet.dart#L801)
- [features/events/presentation/add_event_screen.dart:129](../../newproject/flutter_application_1/lib/features/events/presentation/add_event_screen.dart#L129)
- [features/events/presentation/add_event_screen.dart:155](../../newproject/flutter_application_1/lib/features/events/presentation/add_event_screen.dart#L155)
- [features/events/presentation/event_details_screen.dart:74](../../newproject/flutter_application_1/lib/features/events/presentation/event_details_screen.dart#L74)
- [features/home/presentation/home_screen.dart:1146](../../newproject/flutter_application_1/lib/features/home/presentation/home_screen.dart#L1146)
- [features/home/presentation/widgets/city_selection_sheet.dart:40](../../newproject/flutter_application_1/lib/features/home/presentation/widgets/city_selection_sheet.dart#L40)
- [features/home/presentation/widgets/daily_planning_actions.dart:54](../../newproject/flutter_application_1/lib/features/home/presentation/widgets/daily_planning_actions.dart#L54)
- [features/home/presentation/widgets/existing_user_home_widgets.dart:209](../../newproject/flutter_application_1/lib/features/home/presentation/widgets/existing_user_home_widgets.dart#L209)
- [features/knowledge/presentation/fashion_reasoning_sheet.dart:18](../../newproject/flutter_application_1/lib/features/knowledge/presentation/fashion_reasoning_sheet.dart#L18)
- [features/outfit_builder/presentation/widgets/outfit_slot_swap_sheet.dart:30](../../newproject/flutter_application_1/lib/features/outfit_builder/presentation/widgets/outfit_slot_swap_sheet.dart#L30)
- [features/profile/presentation/current_appearance_editor.dart:135](../../newproject/flutter_application_1/lib/features/profile/presentation/current_appearance_editor.dart#L135)
- [features/profile/presentation/hair_beard_review.dart:179](../../newproject/flutter_application_1/lib/features/profile/presentation/hair_beard_review.dart#L179)
- [features/profile/presentation/hair_beard_review.dart:73](../../newproject/flutter_application_1/lib/features/profile/presentation/hair_beard_review.dart#L73)
- [features/profile/presentation/learning_controls_section.dart:75](../../newproject/flutter_application_1/lib/features/profile/presentation/learning_controls_section.dart#L75)
- [features/profile/presentation/practical_constraints_editor.dart:163](../../newproject/flutter_application_1/lib/features/profile/presentation/practical_constraints_editor.dart#L163)
- [features/profile/presentation/preferences_screen.dart:1516](../../newproject/flutter_application_1/lib/features/profile/presentation/preferences_screen.dart#L1516)
- [features/profile/presentation/preferences_screen.dart:1557](../../newproject/flutter_application_1/lib/features/profile/presentation/preferences_screen.dart#L1557)
- [features/profile/presentation/preferences_screen.dart:696](../../newproject/flutter_application_1/lib/features/profile/presentation/preferences_screen.dart#L696)
- [features/profile/presentation/profile_screen.dart:2180](../../newproject/flutter_application_1/lib/features/profile/presentation/profile_screen.dart#L2180)
- [features/profile/presentation/profile_screen.dart:850](../../newproject/flutter_application_1/lib/features/profile/presentation/profile_screen.dart#L850)
- [features/profile/presentation/saved_look_details_screen.dart:183](../../newproject/flutter_application_1/lib/features/profile/presentation/saved_look_details_screen.dart#L183)
- [features/profile/presentation/saved_looks_screen.dart:240](../../newproject/flutter_application_1/lib/features/profile/presentation/saved_looks_screen.dart#L240)
- [features/profile/presentation/settings_screen.dart:274](../../newproject/flutter_application_1/lib/features/profile/presentation/settings_screen.dart#L274)
- [features/profile/presentation/skin_body_editor.dart:165](../../newproject/flutter_application_1/lib/features/profile/presentation/skin_body_editor.dart#L165)
- [features/profile/presentation/skin_body_editor.dart:293](../../newproject/flutter_application_1/lib/features/profile/presentation/skin_body_editor.dart#L293)
- [features/profile/presentation/skin_body_review.dart:61](../../newproject/flutter_application_1/lib/features/profile/presentation/skin_body_review.dart#L61)
- [features/profile/presentation/structured_goals_editor.dart:116](../../newproject/flutter_application_1/lib/features/profile/presentation/structured_goals_editor.dart#L116)
- [features/profile/presentation/structured_goals_editor.dart:159](../../newproject/flutter_application_1/lib/features/profile/presentation/structured_goals_editor.dart#L159)
- [features/try_on/presentation/try_on_screen.dart:659](../../newproject/flutter_application_1/lib/features/try_on/presentation/try_on_screen.dart#L659)
- [features/wardrobe/presentation/ensemble_wear_confirmation_sheet.dart:37](../../newproject/flutter_application_1/lib/features/wardrobe/presentation/ensemble_wear_confirmation_sheet.dart#L37)
- [features/wardrobe/presentation/wardrobe_extraction_screen.dart:553](../../newproject/flutter_application_1/lib/features/wardrobe/presentation/wardrobe_extraction_screen.dart#L553)
- [features/wardrobe/presentation/wardrobe_extraction_screen.dart:579](../../newproject/flutter_application_1/lib/features/wardrobe/presentation/wardrobe_extraction_screen.dart#L579)
- [features/wardrobe/presentation/wardrobe_item_details_screen.dart:1025](../../newproject/flutter_application_1/lib/features/wardrobe/presentation/wardrobe_item_details_screen.dart#L1025)
- [features/wardrobe/presentation/wardrobe_item_details_screen.dart:537](../../newproject/flutter_application_1/lib/features/wardrobe/presentation/wardrobe_item_details_screen.dart#L537)
- [features/wardrobe/presentation/wardrobe_screen.dart:326](../../newproject/flutter_application_1/lib/features/wardrobe/presentation/wardrobe_screen.dart#L326)
- [features/wardrobe/presentation/wardrobe_screen.dart:418](../../newproject/flutter_application_1/lib/features/wardrobe/presentation/wardrobe_screen.dart#L418)
