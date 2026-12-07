# CX1 · Adaptive Customer Experience Master Plan

## 1. Executive assessment

Fansivibe already offers curated looks, owner-specific outfit recommendations, outfit and appearance scans, a conversational assistant, a wardrobe and reviewable profile information. The main gap is continuity between a customer's immediate goal and the first usable result. The photo-led entry path asks customers to choose a style before seeing an analysis. Explore makes that choice optional but still presents the step. A guest can browse the shell and use some tools, yet a Daily Outfit or outfit generation action can end at sign-in. On the owner side, useful context is spread across Home, Discover, Stylist, Wardrobe and Preferences, with no shared mechanism for deciding when a question is worth asking.

Keep the five-tab shell initially. Make an actionable look or preview available before optional questions. Use the same recommendation, inventory, review and consent paths wherever a customer enters a task. A usable result means a customer can act on the output or understand its specific limitation. A loading animation, generic score, profile completion indicator or account prompt alone fails that criterion.

This is a source-grounded assessment at `main` / `876d5bb`, including local Module 2 closure changes. No running app was verified in CX1. The Flutter binary is discoverable, socket enumeration was denied, and no app, provider or database was started. The friction below is inferred from routes, inputs and states. Customer satisfaction, repetition frequency, abandonment and actual latency remain unmeasured. Prior bounded checks are cited as historical evidence in the [Module 2 closure](../validation/MODULE2_USER_MODEL_FINAL_CLOSURE.md).

## 2. Actual journeys and friction

| Customer | Source-supported journey and constraints | Friction to validate with customers |
|---|---|---|
| First-time, impatient | Router starts at Entry. Explore goes through Vibe selection with skip available and lands in Discover. Analyze My Style requires a vibe, then camera permission/capture and analysis before the result. Photo capture also has a skip to Home. | The mandatory vibe on the photo path asks for an identity choice before any payoff. The Explore interstitial adds a decision even when optional. Test whether direct browsing and a ready-to-use look improve time to value. |
| Guest | Explicit guest state allows all five shell tabs and assistant. Trending and local Wardrobe are available within their respective limits. Daily Outfit backend fetch, outfit generation, account saves and reasoning have gates. Guest photo preview uses an ephemeral endpoint and offers retry, continue and a save/account handoff. | Readable routes can imply that their main action is usable. Explain any account requirement before photo or form effort. Test whether customers understand device-local versus account-backed data and expect the original action to resume. Module 2's guest replay browser check remains partial. |
| Returning authenticated | Router redirects authenticated Entry/auth screens to Home. The Entry widget has a 1.5-second delayed Home transition when it handles local completed state. Home loads Today, learning summary, wardrobe insight and saved looks as applicable. Profile can show Style DNA evidence for established accounts. | Separate re-entry from first-run animations. Verify which cards remain useful during slow loads, when weather is unknown and when the wardrobe is empty. There is no measured startup delay from these reads. |
| Appearance-focused | Stylist routes to Hairstyle and Grooming. Face Scan has multi-angle capture and consent, with eligible owner profile reuse through the Hairstyle service. Grooming has journey-specific inputs. Processing leads to results/details. Profile has selective hair/beard and skin/body review surfaces. | Permission, angle quality and multi-step processing precede advice. Offer quality feedback and eligible reuse before recollection. Some result routes rely on in-memory extras and show missing-data states on direct entry. Check recovery on refresh and provider failure. |
| Shopping-focused | Discover includes Trending, For You and Complete Looks controls. Guest and owner states differ. Authenticated Complete Looks exposes occasion, wardrobe anchor and budget controls. Canonical product Shop taps can emit click events. | A customer arriving with a budget must find Complete Looks. The existing INR cap has a narrower meaning than general affordability or total purchase cost. Validate price visibility and whether Shop is understood as an external action. |
| Wardrobe-focused | Wardrobe supports local guest inventory, category/item entry, image/extraction routes, item details, owner insight and wear summary. Outfit Builder is reachable through Stylist. Daily Look wear requires explicit ensemble confirmation. | Adding items takes effort before a wardrobe-dependent recommendation. Make a one-item outcome discoverable. Avoid asking for the same garment attributes after user correction. Test sparse wardrobe, extraction failure and return to the original task. |
| AI Stylist-focused | Stylist hub has prompt chips and a chat entry. Assistant accepts text and supports image attachment/action cards, and backend resolves multi-turn and fresh owner context where available. Guest reasoning and certain actions gate; unavailable destinations have fallback handling. | Customers must find the distinction between the hub and chat, and can receive actions that need a different route or account. Verify repeated-input scenarios and turn latency through tasks. The existing “under 2 seconds” copy is a promise in source, with no timing evidence in this assessment. |

Primary route evidence is in `lib/app/router/app_router.dart`, `auth_guard.dart` and the screen paths below. The [screen map](../SCREEN_MAP.md) supplies terminology. The router and screens take precedence when the map is less detailed.

## 3. Traceability register

**Status** describes the complete named experience at this snapshot. Implemented means the named capability is wired within its documented limits. Partial means a narrower workflow or foundation exists. Missing means no dedicated implementation was found in the inspected paths. Each row gives the current consumer, or identifies the consumer to build when none exists. Source keys in brackets expand to exact repository paths in §5. **S1–S7** refer to the User Model subjects in §8. Session and operational records can support a task without becoming durable profile facts.

### Home

| ID / requirement | Status and source | Customer value, information and destination | Consumer, gap and dependency |
|---|---|---|---|
| H01 Today's Vibe | Partial [H,T] | Get a look immediately. Chosen vibe is a weak, device-local style choice; explicit durable aesthetic belongs to S3. | FirstTimeHome curated look and Today/For You already render looks. Combine under a result-first entry with clear generic/owner reasons. P1. |
| H02 Where are you heading? | Partial [H,O,T] | Dress for a destination or occasion. Request answer is strong for this task; dated event is operational S4 context. | Outfit/Event/Today use supported occasions. Add a Home shortcut and decide temporary activity/dress-code contract. P2. |
| H03 Daily outfit feedback and refinement | Partial [H,T,O] | Fix the current look. Swap intent is task-local, wear is S7 operational evidence. | Daily Outfit regenerate/replace/save/wear and Outfit Scan exist. Connect targeted feedback to a revised result and retain current picks. P2. |
| H04 Style tip of the day | Missing [H,A,K] | Learn one useful tactic. Opening a tip records exposure at most, S7 if approved. | No dedicated daily tip consumer. Compose from reviewed knowledge with optional situational context. P2. |
| H05 Plan tomorrow's outfit | Partial [H,T,O] | Decide ahead. Date, occasion and forecast are task/event context, S4. | Events can generate outfits; Today is distinct. Add date-specific draft, timezone and forecast fallback. P2. |
| H06 Quick or polished look | Missing [H,O,T] | Choose by available time or desired finish. Choice is session S4 context. | Outfit generation is reusable. Define styling-time input and effort tags before ranking. P2. |
| H07 Weekly style recap | Partial [H,W,L] | See what actually happened. Owner wear and activity are S7 facts. | Existing summary and wear routes supply records. Add week/timezone aggregation, coverage and an empty-state narrative. P3. |
| H08 Weather-ready outfits | Implemented [T,H] | Dress for conditions. Coarse location can persist under S4; forecast is temporary context. | Today resolves weather and derives a look. Validate unknown/stale weather, location permission and generic fallback. P1 verifies. |
| H09 What would you improve? | Partial [X,O,H] | Ask for a specific actionable change. Image observations stay in run; customer-selected issue is task-local. | Outfit analysis offers critique. Add a Home entry and issue-specific refinement; explicit durable change goes through S3/S6 review. P2. |

### Discovery

| ID / requirement | Status and source | Customer value, information and destination | Consumer, gap and dependency |
|---|---|---|---|
| D01 Controlled visual Style Battles | Missing [D,K,L] | Discover which color, silhouette, fit, pattern, formality, aesthetic or garment combination feels right. A controlled contrast supports comparative S7 evidence only for tagged differences. | No battle consumer. Curate matched pairs by dimension, randomize order, allow ties/skip and gate any S3 promotion on review. Multi-attribute comparisons carry combination evidence. P4. |
| D02 Build your dream outfit | Partial [D,O] | Assemble a visual outfit. Selected components represent a session draft and may be aspirational. | Complete Looks and Outfit Builder provide candidates; add interactive assembly, pairings and draft lifecycle. P2/P4. |
| D03 Smart reactions and attribute feedback | Partial [D,L,A] | Tell the app exactly what worked. A stated reason applies to its target; durable S3 choice requires explicit scope/review. | Favorites and assistant card actions exist. Add tagged controls for color, material, fit or pairing and a refinement consumer. P4/P5. |
| D04 Exposure, interest, favorites, reversals, saves, try-on and shopping | Partial [D,L,V] | Browse, reconsider and retrieve looks. Visibility, click, favorite state, save and job actions have distinct S7 meanings. | Discovery ingress and E7A–C cover bounded events; saved-look, offer and try-on ledgers have separate paths. Audit missing cross-screen/reversal coverage, saved-look removal, account/offline reconciliation. No click-to-purchase conversion. P4. |
| D05 Budget-based shopping discovery | Partial [D,T] | Find looks within a stated cap. Request cap is strong task context, separate from durable S4 budget. | Complete Looks has INR filtering. Extend price/currency/freshness and define unknown-price and total-cost rules before broader affordability claims. P4. |

### AI Stylist

| ID / requirement | Status and source | Customer value, information and destination | Consumer, gap and dependency |
|---|---|---|---|
| A01 Natural conversational extraction | Partial [A] | Explain needs in plain language. Resolve existing turn intent/context; proposed typed extraction distinguishes explicit wording, inference and ambiguity. | Assistant engine resolves multi-turn intent; no general validated extraction-to-profile pipeline. Add evidence-linked proposals and abstention. P5. |
| A02 Temporary vs enduring information | Partial [A,U] | Apply a request today without changing future looks. Occasion/weather can remain turn-local; durable preference is S3 or lifestyle S4 after review. | Turn context and owner profile are already separate. Add scope, expiry and explicit review of ambiguous statements. P5. |
| A03 Controlled User Model write-back | Missing [A,U] | Save selected details in conversation. User confirmation is strong authored evidence for supported S1–S6 fields. | Existing versioned profile and goal writes are reusable; add a review action with server validation and 409 recovery. P5. |
| A04 Interactive recommendation refinement | Partial [A,O] | Change one thing while keeping the rest. Revision constraints remain task-local. | Multi-turn assistant and downstream outfit actions exist. Add stable result references, deltas, undo and alternative reasons. P2/P5. |
| A05 Intelligent follow-up questions | Partial [A] | Answer only when it improves the result. Explicit answer is strong within its scope. | Intent and fallback exist; add a deterministic question budget and one high-value unresolved question when needed. P5. |
| A06 Reuse existing information | Partial [A,U] | Avoid retyping. Owner projection and conversation carry distinct freshness and reliability. | Stylist consumes current E6C/profile/inventory context. Add field-level known/unknown checks and scoped override prompts; G4 and detailed observations have no implied consumer. P5. |
| A07 Adaptive visual and conversational responses | Partial [A] | See a look when imagery helps, get brief text when it suffices. A card open is engagement S7. | Typed cards and actions exist. Add response selection by task, asset eligibility and fallback; use canonical IDs only. P5. |

### Wardrobe

| ID / requirement | Status and source | Customer value, information and destination | Consumer, gap and dependency |
|---|---|---|---|
| W01 Clothing scan | Implemented [W] | Capture a garment with less typing. Extraction is an observation; reviewed item facts persist in owner inventory or local guest inventory. | Wardrobe extraction/add flows are available; quality and incomplete/failed extraction need evaluation. P3. |
| W02 What did you wear? | Partial [W,H] | Record a real outfit. Explicit wear is operational S7 and dated, with no inferred liking. | Daily Outfit confirmation and wear repository exist. Add a direct wardrobe entry for past wear, review/remove policy and duplicate protection. P3. |
| W03 Garment-specific fit check | Partial [W,X] | Understand how a particular garment sits or feels. Self-report belongs to item context; category fit belongs to S3 only when stated. | Item fit fields and general scan exist. Add item-linked observations, comfort input and uncertainty; no size conversion rule. P3/P6. |
| W04 Most-worn clothes | Implemented [W] | See most-used pieces from logged history, S7. | Wear summary supplies existing Wardrobe display. Validate count ties, time windows and sparse logs. P3. |
| W05 Intelligent outfit generation | Implemented [O,T,W] | Use available pieces. Inventory is operational, with task constraints under S4. | Outfit Builder/Today generate with owner context. Add a wardrobe-anchor shortcut and cold-start fallback in P2/P3. |
| W06 Wardrobe gaps | Partial [W,T,K] | See what would unlock more combinations. Gaps are calculated suggestions from available inventory. | Wardrobe insight exists; add explainable opportunity coverage, explicit exclusions and budget policy before shopping. P3/P4. |
| W07 Packing assistant | Missing [O,W,T] | Pack fewer pieces for real days. Trip context is temporary or explicit dated events, S4. | New packing composer over outfit generation, forecast and anchor reuse; allow item substitution and manual trip overrides. P3. |
| W08 Clothing care suggestions | Missing [W,K] | Care for an item safely. Care label and confirmed fabric belong to inventory; extraction may abstain. | Add label-first guidance from vetted care knowledge; unknown blends or treatments need safe fallback. P3. |
| W09 Replace or keep | Missing [W,T] | Decide whether an owned item still serves the customer. Wear/condition are item facts; stated rationale applies to that item. | Add evidence-based options from wear, condition, duplicate role and replacement value; never auto-remove. P3. |

### Profile

| ID / requirement | Status and source | Customer value, information and destination | Consumer, gap and dependency |
|---|---|---|---|
| P01 Personal Style DNA | Implemented [P,U] | See a readable profile baseline with evidence, S1/S3/S5/S6. | New and established views expose supported review. Extend explanation and links from recommendations in P5. |
| P02 Emerging style identity | Partial [P,L] | See patterns that are forming. Eligible favorite aggregates support S7 proposals; explicit acceptance writes S3. | Existing Style DNA and suggestions. Add an evidence-backed narrative with unknown/mixed states and dismissals. P5. |
| P03 Personal color discoveries | Partial [P,U,L] | See color ideas and why they were shown. Skin-tone estimate is S1/S5; liked color is S3; favorites are S7. | Style DNA and color suggestions cover separate inputs. Add visual comparison and validated palette guidance. P5/P6. |
| P04 Appearance discoveries | Partial [P,X,U] | Inspect supported observations with provenance, S1/S5. | Current appearance and run reviews exist. Add a customer-facing cross-journey view and history/privacy boundaries. P6. |
| P05 Style evolution | Partial [P,L,U] | Reflect on changing choices. Activity and saved snapshots are S7; authored corrections are S6. | Journey summary exists; no general approved attribute timeline. Start with operational recap; any sensitive historical view needs separate approval. P3/P5. |
| P06 Is this still you? | Partial [P,U] | Confirm or revise stale information. Explicit review is high-quality S6/S1/S3 evidence. | Six-scalar actions and versioned editors exist. Add selective, infrequent freshness prompts with skip/snooze. P5. |
| P07 My next transformation | Partial [P,U] | Set an outcome and boundaries. Explicit durable structured goal belongs to S2. | Goals editor and Stylist goal-note context exist; structured goals lack a recommendation consumer. Add goal-based plan after precedence approval. P6. |
| P08 Appearance preservation boundaries | Partial [P,U] | Keep named features unchanged. Explicit constraints live in S2 goals or S4 boundary notes. | G4 stores both; no general decision/prompt enforcement. Introduce validated constraints and reject changes that cannot honor them. P6. |
| P09 Information review and correction | Implemented [P,U,X] | Inspect, confirm, selectively accept, correct or clear supported facts. S5 provenance and S6 actions preserve scope. | Existing profile and observation routes; distinguish active values from operational snapshots. Validate accepted states, clear and conflict. P5/P6. |
| P10 Optional advanced preferences | Implemented [P,U] | Make precise choices when wanted. Owner-authored S2–S4 fields can be durable. | Preferences includes current appearance, lifestyle, style, goals and practical constraints. Many additions are display/editor-only; each decision consumer needs approval and tests. P5/P6. |

### Appearance Studios

| ID / requirement | Status and source | Customer value, information and destination | Consumer, gap and dependency |
|---|---|---|---|
| S01 Hairstyle Studio | Partial [X,U] | Get hairstyle options from a scan or eligible profile reuse, S1/S5; task-specific changes remain separate from goals. | Face Scan/processing/result/details and face-shape rules exist. Add studio entry, comparison, controllable effort and preservation rules. P6. |
| S02 Beard Studio | Partial [X,U] | Compare beard options using applicable inputs. Current beard is S1, desired style is task or explicit S2. | Grooming/Beard flow and existing face/style rules. Add comparison, upkeep and explicit current/desired review. P6. |
| S03 General Grooming Studio | Partial [X] | Get grooming and eyewear advice without unnecessary scanning. Journey request is temporary unless explicitly saved. | Existing Grooming flow. Add unified modes and approved maintenance/eligibility guidance. P6. |
| S04 Body & Fit Studio | Partial [X,P,U] | Discuss silhouette and garment comfort. Supported visual observations are S5; manual facts are S1; chosen fit is S3. | Body analysis/review, sizes and measurements exist. New experience needs garment-focused assessment and validated physical-fit boundaries. P6. |
| S05 Color Studio | Missing [X,P,K] | Compare palettes visually. Color liking, appearance observation and perceived suitability have separate meanings. | Reuse previews, palette UI and explicit color choices; no validated standalone color consumer found. Require lighting quality gates and labeled samples. P6. |
| S06 Shared appearance and eligible reuse | Implemented [X,U] | Avoid recapture while supported fields are eligible. Reuse is a read, with S5 freshness/quality retained. | Hairstyle authoritative facial profile path and existing Grooming reuse. No blanket reuse across subjects or owners; add eligibility per future studio. P6. |
| S07 Selective observation review | Implemented [X,P,U] | Accept only useful observations, S1/S5/S6. | Hair/beard and skin/body routes support selective review. Keep no-op, abstention and manual precedence; surface at point of value. P6. |
| S08 Maintenance preferences and goals | Partial [P,U,X] | Choose an upkeep commitment and desired result. Explicit durable S2/S4; session variant allowed. | Existing editors and limited Stylist context. Add style/care effort metadata and supported studio ranking. P6. |

### Virtual Try-On and cross-feature experiences

| ID / requirement | Status and source | Customer value, information and destination | Consumer, gap and dependency |
|---|---|---|---|
| V01 Compare generated looks | Partial [V] | Compare previews on equivalent inputs. Selection is session or S7 engagement. | Existing owned try-on jobs and results. Add side-by-side, result identity/eligibility and explicit save or delete. P7. |
| V02 Color-specific reactions | Missing [V,D,K] | Identify the color responsible for a choice. Canonical tag plus explicit reaction yields scoped S7 evidence. | Add matched color alternatives and reuse reaction vocabulary; review before durable S3 write. P4/P7. |
| V03 Visual fit reactions | Missing [V,W] | Express how the preview appears. Evidence describes simulated appearance, S7. | Add result-scoped visual-fit feedback; keep physical-fit and sizing consumers isolated. P7. |
| V04 Personal suitability feedback | Missing [V,U] | Say whether one would wear the result and why. Explicit reason remains tied to look/task unless confirmed for S3. | New feedback/revision consumer with simulation quality abstention. P7. |
| V05 Aspirational vs personal wearing | Missing [V,D] | Save inspiration without distorting everyday outfits. Intent applies to the chosen look or explicit reviewed S3 preference. | Introduce a scoped intent selector shared with dream outfits and favorites; E7B changes require separate evidence evaluation. P4/P7. |
| V06 Simulated fit boundary | Partial [V,W] | Understand that the output is a visualization. Jobs and reactions carry synthetic provenance. | Current output is a generated image with no physical-fit consumer. Add explicit UX labeling and contract/consumer tests preventing promotion into verified fit. P7. |
| C01 Style DNA Reveal | Partial [P,U,L] | See a shareable-to-self explanation of current style. Read S1/S3/S5/S7, with review options and no inference from opening. | Compose existing Style DNA and review into an optional progressive reveal. P5. |
| C02 Choose Your Transformation | Missing [X,P,U] | Compare conservative and bolder changes. Branch choice is task-local; an explicitly saved plan is S2. | Reuse Studio comparisons and structured goals, with preservation checks across options. P6. |
| C03 Pack My Bag | Missing [O,W,T] | Turn a trip into a capsule and checklist. Use W07 trip scope. | A named entry into W07, with reusable trip draft and day-by-day explanation. P3. |
| C04 Look Expensive for Less | Missing [D,K] | Achieve a chosen polished effect within budget. Cap and style target are temporary constraints. | Compose D05 and vetted visual-coherence guidance. Define total-cost coverage and avoid claims about price as quality. P4. |
| C05 One Item, Three Looks | Partial [O,W,T] | Get immediate value from one item. Anchor is task-local; ownership stays inventory fact. | Existing anchor and candidate paths. Produce three meaningfully distinct, eligible outfits or explain limited supply. P2/P3. |
| C06 My Next Upgrade | Missing [W,D,P] | Pick one practical change with visible payoff. Stated goal can become S2; inferred opportunity is a suggestion. | Reuse W06, D05 and P07. Rank by incremental utility, intent and budget after policy validation. P3/P4/P6. |

### Engine and customer experience

| ID / requirement | Status and source | Customer value, information and destination | Consumer, gap and dependency |
|---|---|---|---|
| E01 Interaction capture | Partial [D,L,A,W,V] | Preserve actions and allow undo without treating every tap as learning. Events map to S7 or operational history. | Existing ledgers and IDs differ by feature. Extend only approved gaps and retain per-source idempotency. P4/P7. |
| E02 Metadata resolution | Partial [D,K,L] | Receive reasons grounded in actual items. Canonical metadata is attributed to the item with source/version. | Catalog and FFO mapping exist; need coverage/quality report and unavailable/stale handling per event. P4. |
| E03 Information extraction | Partial [A,X,W] | Reduce re-entry. Typed image observations, turn facts and candidate statements have independent reliability. | Existing appearance/garment adapters and assistant intent; add typed, bounded conversational proposals with abstention. P5/P6. |
| E04 Evidence interpretation | Partial [L,D] | Get personalization that reflects intentional actions. Reversal changes active support, S7. | E7A/B favorite policy exists. Broader reactions, comparisons and ambiguous intent require rules and fixture tests. P4. |
| E05 User Model reconciliation | Partial [U,L] | Preserve authoritative choices while resolving new information. S1–S7 keep existing lifecycles. | Versioned profile/review and E7B acceptance work. Specify new proposed-field routing and precedence under POL-18. P5. |
| E06 Adaptive interaction selection | Missing [H,A,L] | Receive a useful result or one relevant question. Task need, prior answers, skip and snooze are separate state. | Add deterministic policy with per-flow reason, cooldown and a skip path. P1/P5. |
| E07 Controlled information updates | Implemented [U,L] | Know what changed and why. Explicit acceptance and correction preserve owner and field scope. | Existing versioned writers and controls. New interactions should invoke these paths after explicit review. P5. |
| E08 Cross-feature personalization | Partial [T,A,D,U,O] | Carry known information across tasks when relevant. Context projection derives from authoritative profile and eligible S7. | E6C and consumer-specific use exist; add field eligibility per recommendation and audit unknown handling. P2–P7. |
| J01 Value-first onboarding | Partial [R,N,H,D] | Reach a usable outfit/preview quickly. Optional initial vibe stays local unless separately chosen as durable. | Explore and guest preview exist. Offer direct useful outcome before warm-up or photo. P1. |
| J02 Guest exploration | Partial [R,N,D,H,W,A,V] | Evaluate utility before signing in. Local/ephemeral data retain guest scope. | Shell, Trending, local inventory and chat available; gated workflows need early disclosure and eligible resume. P1. |
| J03 Minimal mandatory questions | Partial [N,O,X] | Avoid answering beyond task needs. Required inputs have a declared purpose and scope. | Explore skip exists; Analyze requires vibe; builders/capture impose inputs. Remove unnecessary dependency, keep consent and essential inputs. P1/P2/P6. |
| J04 Progressive collection | Partial [P,L,N] | Share more only after seeing benefit. Optional answers and accepted durable facts remain distinguishable. | Editors and suggestion review exist. Add post-result prompts, suppression and reason. P5. |
| J05 Personalized returning experience | Partial [R,H,D,A] | Resume useful context and see a relevant result. Owner records and eligible behavior inform existing consumers. | Home/For You contextualize; add deterministic resume and cold/slow fallback. P1/P2. |
| J06 Avoid repeated questions | Partial [A,X,U] | Reuse known answers and eligible scans. Freshness, owner and task scope determine reuse. | Existing profile projection/Hairstyle gate; define shared question suppression and explicit override. P5/P6. |
| J07 Graceful unknowns | Partial [H,A,T,U,X] | Get a useful baseline or a clear next action. Unknown remains distinct from zero, false, clear and abstention. | Existing fallback/eligibility paths vary by screen. Test missing assets, partial provider results and absent profile/context. P1 onward. |
| J08 Performance and responsiveness | Partial [H,X,V,A] | See immediate feedback and understand long jobs. Timing is operational data. | Futures and polling exist; establish measured budgets, early content, cancellation and no duplicate jobs. P1/P6/P7. |
| J09 Transparent controls | Partial [P,L,U] | Understand, review, disable and reset learning. Owner S7 controls apply cutoff and suppress eligible behavioral consumption. | Existing controls and suggestion explanations. Add contextual disclosures and settle retention/erasure boundaries. P4/P5. |
| J10 Real customer evaluation | Missing [R,N] | Validate usability across intent and ability. Study data needs separate consent and minimization. | Existing scripted/browser work is engineering evidence. Recruit representative customers and run §11 tasks. Start P1. |

## 4. Tab-by-tab value and collection

| Tab or journey | First useful output with no optional learning | Collection after value | Why and where it is used |
|---|---|---|---|
| Home | One actionable curated outfit; owner Today when available | Destination, swap, confirmed wear, optional coarse weather location | Context changes this recommendation; confirmed wear feeds Wardrobe and recap. |
| Discover | Browse available looks and see price coverage | Optional controlled pair, targeted reaction or cap | Cap filters the current request; controlled votes can inform review. Exposure alone has no preference weight. |
| Stylist | Answer or grounded outfit with clearly stated assumptions | One consequential follow-up; optional save of a supported fact | Turn context refines the answer. Explicit review can update the owner profile and future eligible consumers. |
| Wardrobe | See owned pieces and request a look with a single anchor | Confirm extracted fields or log wear | Inventory drives eligibility; confirmed wear drives summaries and existing gated usage. |
| Profile | Read what is known, its origin and how to correct it | Selective review, optional advanced preferences and goals | Authored values affect only documented consumers. Clearly identify fields used solely for display or future review. |
| Studios via Stylist/Profile | Show applicable examples or reuse eligible data | Purpose-specific consent and optional selective observation review | Approved profile reads reduce capture. Accepted supported observations remain attributable to runs and influence only validated rules. |
| Try-On via a look | Explain eligibility and show the relevant look/input sequence | Optional visual feedback and wearing intent | Feedback refers to this simulation unless separately reviewed for a durable style choice. |

## 5. Reusable source inventory

Flutter paths below are relative to `newproject/flutter_application_1`. Backend paths are relative to the repository. Directory group notation names files within the stated directory.

| Key | Exact source locations and reusable capability |
|---|---|
| R | `lib/app/router/app_router.dart` (route tree, missing-data fallback and initial redirect), `lib/app/router/auth_guard.dart` (guest and authenticated decisions), `lib/app/router/router_shell.dart` (shell). |
| N | `lib/features/onboarding/presentation/screens/` → `entry_screen.dart` (`_onAnalyze`, `_onExplore`, returning delay), `vibe_select_screen.dart`, `camera_permission_screen.dart`, `photo_capture_screen.dart`, `ai_analysis_screen.dart` (`_runPreview`), `your_analysis_screen.dart` (save/account handoff). |
| H | `lib/features/home/presentation/` → `home_screen.dart` (`_initEstablishedFuturesIfNeeded`), `first_time_home_screen.dart` (curated look), `daily_outfit_screen.dart` (`_fetchToday`, `_handleWearThisLook`, regenerate and save). |
| D | `lib/features/discover/presentation/discover_screen.dart`, `lib/features/discover/presentation/look_details_screen.dart`, `lib/features/discover/presentation/widgets/existing_user_for_you_widgets.dart` (Complete Looks controls and Shop), `backend/app/api/routers/discovery.py`, `backend/app/application/discover.py`, `backend/app/application/complete_looks.py`, `backend/app/application/discovery_events.py` (event allow-list and metadata checks). |
| T | `backend/app/application/today.py` (`GetTodayLook`, `RegenerateTodayLook`, `resolve_weather_location`), `backend/app/application/for_you.py`, `backend/app/api/routers/looks.py`, `backend/app/infrastructure/external/weather.py`. |
| O | `lib/features/outfit_builder/presentation/` → `build_outfit_screen.dart`, `outfit_generation_screen.dart`, `outfit_recommendation_screen.dart`; `lib/features/events/presentation/` → `add_event_screen.dart`, `event_details_screen.dart`; `backend/app/application/outfits.py`, `backend/app/application/events.py` and `backend/app/api/routers/outfits.py`. |
| A | `lib/features/stylist/presentation/stylist_screen.dart`, `lib/features/assistant/presentation/assistant_screen.dart`, `lib/features/assistant/domain/assistant_service.dart`, `backend/app/api/routers/assistant.py`, `backend/app/ai/engine.py` (`handle`, `_context_summary`), `backend/app/ai/intent.py`, `backend/app/application/assistant.py` (interaction feedback). |
| W | `lib/features/wardrobe/presentation/` → `wardrobe_screen.dart`, `add_wardrobe_item_screen.dart`, `wardrobe_extraction_screen.dart`, `wardrobe_item_details_screen.dart`; `backend/app/api/routers/wardrobe.py`, `backend/app/application/wardrobe.py` (`LogWearEvents`, `GetWearSummary`), `backend/app/application/garment_extraction.py`. |
| P | `lib/features/profile/presentation/` → `profile_screen.dart` (`_reviewedStyleDnaProfile`), `preferences_screen.dart`, `current_appearance_editor.dart`, `skin_body_editor.dart`, `saved_looks_screen.dart`. |
| X | `lib/features/hairstyle/presentation/face_scan_screen.dart`, `lib/features/hairstyle/domain/hairstyle_service.dart`, `lib/features/grooming/presentation/grooming_input_screen.dart`, `lib/features/outfit_scan/presentation/outfit_analysis_screen.dart`; `backend/app/api/routers/analysis.py` (guest and owner runs), `backend/app/application/{analysis,facial_profile,hair_beard_review,skin_body_review}.py`. |
| V | `lib/features/try_on/presentation/try_on_screen.dart` (capabilities, submit, polling and result lifecycle), `backend/app/api/routers/tryon.py`, `backend/app/application/tryon.py`. |
| U | `backend/app/api/routers/users.py`, `backend/app/api/schemas/users.py`, `backend/app/application/users.py`, `backend/app/domain/owner_context.py` (owner projection), `backend/app/domain/{structured_goals,style_preferences,lifestyle,practical_constraints,style_scalars}.py`; `lib/features/profile/data/user_profile_models.dart`. |
| L | `backend/app/domain/{behavioral_evidence,preference_suggestions,learning_controls}.py`, `backend/app/infrastructure/db/behavioral_evidence.py`, `backend/app/application/{learning,learning_controls,preference_suggestions,style_journey,saved_looks,feedback}.py`, `backend/app/api/routers/{learning,feedback}.py`. |
| K | `backend/app/data/catalog.py`, `backend/app/domain/services/{catalog_concept_matcher,ffo_compatibility,outfit_compatibility}.py`, `backend/app/data/ffo/knowledge/rules/compatibility_heuristics.json`. |

Contract context and field-level consumer limits are recorded in the [Assistant API](../api/ASSISTANT_API.md), [Profile API](../api/PROFILE_ONBOARDING_API.md), [Wardrobe API](../api/WARDROBE_API.md), [appearance data contract](../implementation/APPEARANCE_SCAN_DATA_CONTRACT.md) and [Decision Engine G6 matrix](../backend/DECISION_ENGINE_ARCHITECTURE.md#g6-field-lifecycle-and-consumer-matrix).

## 6. Future experience direction

- **Home starts with a look.** Put the reason and a direct action beside Today's Vibe. Let “Where are you heading?” and “Quick or polished?” modify that result in place. Offer a no-photo fallback. Test a direct jump from Entry into browsing against the current optional Explore step. Show why an owner sees a suggested look and label the generic guest variant.
- **Discover starts with browsing.** Place a skippable Style Battle after customers have already received useful options. Use equivalent photography or render controls, display what differs and support “both,” “neither” and “skip.” Use “Build your dream outfit” for an aspirational draft with a clear route back to shoppable looks.
- **Stylist keeps the customer in the task.** Render an outfit with a focused follow-up such as “Make this more formal” or “Keep the shoes.” Let the customer save an enduring detail in a review card and continue without saving. When there are no eligible images, answer in text and show available grounded actions.
- **Wardrobe pays off with one item.** Launch One Item, Three Looks from item details, then reuse the same anchor interaction for Pack My Bag and wardrobe gaps. Show what a suggested purchase unlocks with existing pieces. Start Replace or Keep with observed usage and an explicit condition question.
- **Profile shows evidence and choice.** Stage Style DNA Reveal as an optional result, with a reason and relevant correction beside each supported insight. Use “Is this still you?” only on consequential stale or conflicting values. Keep advanced editing reachable without making it the default journey.
- **Studios share capture and review.** Offer eligible profile reuse, sample looks or optional photo capture, then a comparison with a clear “keep” boundary. Choose Your Transformation and My Next Upgrade compose studio, budget and goal capabilities. Keep sample imagery separate from generated images of a customer.
- **Try-On supports intentional comparison.** Align preview presentation and call out changes. Let customers distinguish “I like the look” from “I would wear it.” Use a generic example for guest education before any owner-only operation. Keep the rendered image and physical fit evidence distinct.

Validate navigation and disclosure before introducing a new tab. Keep existing Digital Atelier components, responsive behavior, and approximately 65% visual / 35% content treatment for recommendation cards. Stage each change at the relevant screen or component.

## 7. Adaptive User Understanding Engine options

| Option | Implementation | Trade-off |
|---|---|---|
| Feature-local adoption | Each feature calls existing context and review APIs directly and owns its question/reaction rules. | Fast for a bounded Home/Entry slice. Behavior can diverge as more features express the same intent. |
| Shared application policies over existing use cases **(recommended)** | Reuse feature-local capture and owner authorization. Resolve stable target IDs against catalog/inventory, interpret through bounded rules, project task and owner context, select a response/follow-up, and route explicit review through existing writers. Add shared policy code when two consumers need the same rule. | Keeps semantics consistent with limited new surface area. Each consumer still needs a documented mapping and fixtures. |
| Central event stream and autonomous profile synthesis | Aggregate broad interaction history and build independent personalization state. | Requires new retention, replay, provenance and reconciliation infrastructure. Creates a competing source of truth risk and exceeds the initial work packages. |

Recommended flow:

1. **Capture and validate.** Version an interaction contract only when an existing event shape is insufficient. Bind actor/session server-side and check target ownership, canonical ID, time and idempotency. Preserve happened-at separately from receipt time. Keep guest activity ephemeral or local under the applicable contract.
2. **Resolve metadata.** Resolve the target to an item, outfit, controlled pair or generated result. Record relevant attributes and lineage as permitted by retention policy. Flag unresolved, stale or ambiguous targets. Eligibility and policy can suppress inference from an otherwise valid event.
3. **Extract and interpret.** Represent facts as typed proposals carrying scope, source reference, target, supplied units, validation and uncertainty. Model output is advisory. Do not fabricate confidence or derive sensitive physical characteristics from conversation. Prefer deterministic validation; a schema failure leaves the turn usable.
4. **Reconcile safely.** Explicit task override applies to the current task. Durable owner facts are read through current projections; proposed writes show the value and scope to the customer, check latest version and revalidate through existing owner-locked use cases. Broader precedence involving preference, constraints and goals requires POL-18 approval. Retain explicit clear, false, zero and unknown semantics.
5. **Select interaction.** Return a useful candidate with assumptions if feasible. Ask once when safety, consent, eligibility or material differences depend on a missing input. Suppress already-known, irrelevant and recently skipped prompts. Keep session overrides separate and show why a recommendation was personalized.
6. **Consume through existing services.** Provide typed projections to Today/For You, Outfit/Event, Discovery, Stylist and studios only where a tested rule reads them. Flutter uses repositories and router contracts, with no provider integration or cross-feature internal dependency. Avoid a second profile, generic permanent transcript analysis or a new event bus for the pilot.

## 8. User Model integration and information lifecycle

| Subject | Proposed use and lifetime |
|---|---|
| S1 · Understanding the person | Read current appearance or manual measurements only for an eligible customer task. Keep guest scan and unaccepted outputs as run/session observations. Authored facts and selected acceptable observations use existing versioned writes; no automatic measurement or size derivation. |
| S2 · Goals and transformations | Scope desired changes to the current comparison by default. Save an explicitly authored structured goal with preserve/acceptable tradeoffs through existing operations. Do not auto-complete from an outfit or try-on selection. |
| S3 · Style preferences | Keep situational and aspirational signals scoped. Present existing E7B suggestions only when eligible; acceptance writes a canonical explicit group. Keep category fit, size labels and fabric constraints distinct. |
| S4 · Lifestyle and constraints | Use existing durable settings, events and request-local weather/occasion/cap where supported. Four temporary contracts (activity, dress code, styling time, occasion budget) and cross-feature budget/precedence need decisions. No automatic conversion from “for tonight” to durable preferences. |
| S5 · Evidence and source | Preserve source, time, method, run and abstention. Track result-level reaction target and metadata where policy permits. A review acknowledgement is separate from calibrated accuracy. |
| S6 · Review, corrections and history | Reuse sparse edits, selective review, confirmation and clear on supported fields. Version conflict refreshes authoritative state and preserves the user's proposed edit for review. Existing snapshots have independent lifecycles. Revision 0042 stays gated. |
| S7 · Behavior and adaptation | Keep operational records and derived evidence distinct. Enforce learning controls/cutoff when deriving or consuming eligible behavior. Guest-local state does not become owned history without an explicit allowed transition. Retention, permanent deletion and offline reconciliation remain open. |

Evidence rules for implementation and verification:

| Signal | Meaning and permitted treatment |
|---|---|
| Visible impression or product exposure | Eligibility/coverage or exposure only. No style inference from visibility. |
| Product or offer click/redirect | Interest/navigation with distinct event identities. No purchase inference. |
| Favorite and reversal | Intent about the target; active state governs support. E7B pilot uses at least three distinct eligible products in 90 days for positive aesthetics/colors/materials, subject to E7C and bounded query. One favorite is not a confirmed attribute. |
| Saved look, outfit pick, accepted wear | Save is retention, selection is ensemble/task choice, wear is a dated operational fact after confirmation. Neither ownership nor usage alone proves liking. Avoid projecting an outfit choice onto all components. |
| Controlled comparison or attribute reason | Scoped comparative evidence only if metadata and controls support attribution. A statement like “I prefer navy jackets” is stronger and narrower than picking one navy image. Confirm enduring scope before durable update. |
| Observed appearance or rendered preview | Typed observations may abstain. A simulation reaction describes visible output or intent; no physical measurements, verified fit or new scan observation. |
| Explicit transient versus lasting statement | Use a temporary request for transient facts. Show a versioned proposal for supported lasting facts only after customer affirmation. Preserve correction and clear paths. |

## 9. Fashion Knowledge and Decision Engine dependencies

| Experience | What exists | Before expansion |
|---|---|---|
| Daily, tomorrow, quick/polished, weekly | Today/Outfit compatibility, event and forecast services, wear records. | Add date/occasion overrides, unknown-weather paths and bounded forecast freshness. Define layering, styling effort and coverage rules. Weekly metrics need timezone and missing-log labels. |
| Discovery, Battles, dream outfits and budget | Catalog, FFO mappings, outfit compatibility and Complete Looks cap. | Audit verified colors, silhouettes, garment fit tags, patterns, formality, aesthetics and ensemble tags. Source consistent image pairs, define variant identity and remove visual confounds. Quote price/currency/freshness and handling of incomplete totals. |
| Stylist and review | Typed domain responses, owner context and existing assistant intent. | Validate extraction against schemas, add canonical grounding, ask/abstain cases and approved context eligibility. Supply vetted guidance for explanation and no-result states. |
| Wardrobe gaps, packing, care and replace/keep | Inventory, extraction, compatibility and wear. | Need item roles, weather/layering compatibility, trip constraints, care-label quality and manual condition. Explain coverage and cost before ranking replacement options. |
| Appearance, color and fit | Selective reviewed observations and face/grooming rules. | Validate model/lighting/pose and metadata on consented representative samples. Approve effort/upkeep, palette, preserve constraints and suitability rules. Use examples or abstain where representative quality is unavailable. |
| Try-on compare | Capability and job lifecycle. | Require comparable eligible assets/results, provider quality, latency and cost controls, deletion/retry behavior, truthful output labels and no measurements from generated media. |

Use the existing candidate generation → filtering → scoring → ranking → explanation stages in the [Decision Engine](../backend/DECISION_ENGINE_ARCHITECTURE.md). Record which stages actually consume each new field. Avoid adding a scoring feature when the only verified use is presentation or explicit filtering.

## 10. Bounded implementation packages

The package IDs below describe future work. They authorize no implementation.

| Package | Bounded outcome | Dependencies and exit |
|---|---|---|
| P1 · First useful look | Entry exposes direct guest value using existing curated looks and shell; Home has one actionable look and honest account boundary. Keep photo analysis available without requiring vibe if the task can run without it. | Confirm product copy and guest entry/continuation policy. Exit on no-photo/no-account happy path, safe sign-in continuation for supported actions, restored owner behavior and usability pilot. |
| P2 · Daily refinement and outfit reuse | Home destination/variant, tomorrow and targeted swaps, outfit-builder anchor, grounded tip. | P1 shared result entry, compatible request context/knowledge. Exit on an outfit that incorporates selected constraints, preserves pinned pieces and explains gaps. |
| P3 · Wardrobe utility | One-item outcome via P2, direct wear and weekly recap, packing, gap, care and keep/replace views built in slices. | Existing owner wardrobe/wear; date and role rules; approved care content. Exit on sparse inventory, reversals/corrections and honest recap coverage. |
| P4 · Discovery and evidence | Controlled comparison pilot, targeted reactions, aspiration scope, reliable attribution/reversals, shoppable cap and affordable-polish experience. | Metadata/asset audit and pricing/evidence policies. Start with one well-controlled dimension, then expand only with verified assets. Exit on deterministic evidence fixtures and qualified imagery/price coverage. |
| P5 · Stylist and Profile adaptation | Typed turn extraction, one-question selection, explicit review/write, Style DNA Reveal and stale confirmation. | Existing owner projection/review, approved scope/precedence. Use P4 signals only if approved. Exit on no silent writes, scoped context, fallback and conflict recovery. |
| P6 · Studio outcomes | Shared eligible reuse, selective review, comparisons, preservation constraints and transformation goals across the five studios. | Consent and appearance quality gates; P5 review patterns; metadata/rules per studio. Release unsupported modes as examples or keep them pending. |
| P7 · Try-on feedback and comparison | Controlled comparisons, visual reactions, wearing intent, owner job/result lifecycle. | P4 vocabulary, provider/assets and separate inference budget approval. Exit on ownership, retry/expiry and synthetic-fit isolation. |

## 11. Verification and customer usability acceptance

- **P1 study.** Recruit first-time and returning customers with shopping, wardrobe, appearance and conversational intents, including mobile/desktop, different accessibility needs and reluctance to share a photo. Compare current Entry→Explore with the proposed direct path. Ask participants to find a look they could use, explain why it fits their goal and decline optional learning. Measure time and actions to first usable result, unassisted completion, misinterpreted gates, confidence in the next action and any repeated entry. Obtain consent for notes or recording; use sample images by default. Report sample size, failure cases and uncertainty. Suggested pilot gate is at least 80% unassisted completion and a shorter median path versus baseline. Validate the threshold and sample before claiming a population result.
- **Returning and degraded paths.** Check guest revisit, auth restoration/expiry, account switches, safe resume and cancellation, owner with empty wardrobe, no weather, unknown fields, slow response and offline. Proposed P1 test target is a usable curated result within two intentional actions from Entry, with no photo, account or questionnaire. Establish first-render and first-usable latency distributions on representative devices before approving service budgets.
- **Recommendation correctness.** Use deterministic fixtures for known/unknown/rejected constraints, forecast expiry, currency mismatch, pinned swaps, inactive items, sparse inventory, duplicate garments, wear confirmation and labeled recap coverage. Verify each claimed personalization reason has an input the relevant consumer actually read.
- **Evidence invariants.** Verify de-duplication, out-of-order arrivals, reversal, same-owner and cross-owner access, unknown metadata, three-target eligibility, disable/reset cutoff and no automatic promotion from impressions, clicks, purchases inferred from redirects, ownership, ensemble choices or simulation. Confirm loss of a response and replay preserve write identity.
- **AI and review.** Exercise “navy for tonight,” “I usually wear navy,” correction, contradiction, uncertain text/image output, stale writes, device/account transition, missing provider and revoked consent. Verify proposed write remains visible for review and is not persisted before approval; verify no sensitive payload in timing or event logs. Validate image findings against representative approved data before accuracy claims.
- **Studios and Try-On.** Verify eligibility and capture guidance, selective acceptance, preserve constraints, invalid/expired jobs, cancellation and retries with state restored, delete/access controls and stable comparison references. Measure submit-to-preview and failure/retry rates with authorized providers only. Confirm customers can explain the synthetic fit boundary in their own words.
- **Accessibility and visual behavior.** Check keyboard, assistive technology labels and focus, scaled text, narrow and wide layouts, loading/empty/action errors, navigation restoration and existing card proportions. Use focused widget/route/API contract tests plus the affected bounded user flows for each future package.

## 12. Blockers, decisions and risks

- **Module 2 carry-forward.** Local supported closure remains the foundation. EXT-07 and EXT-11–13 retain representative provider and appearance quality limitations; the guest three-angle save/account replay remains incomplete in bounded browser evidence. EXT-04, EXT-05 and EXT-09 are individually gated. POL-01–06 and migration 0042 history activation remain separately authorized. The [closure register](../validation/MODULE2_USER_MODEL_FINAL_CLOSURE.md#5-final-external-verification-register-ext-0113) records exact prior states.
- **Recommendation policy.** Approve affordability (POL-09), precedence (POL-18), temporary context contracts, time and negative-group enforcement (POL-17/19), and structured-goal/preservation semantics (POL-15 and related appearance boundaries). Decide whether to support more currencies and which cost components count.
- **Evidence and privacy.** Resolve POL-20 retention, erasure, accepted-value provenance and offline reconciliation. Define guest-to-owner transfer by record type, guest preview expiry, consent for reuse and sensitive media deletion. Keep raw photos and transcripts out of generic telemetry. Existing operational records and learning controls have different lifecycle purposes.
- **Quality and feasibility.** Approve image assets and metadata coverage targets, fair comparison procedure, production provider/latency budgets, and the supported appearance boundaries in APP-01–08. No local inspection establishes real-user appearance accuracy, visual simulation fidelity or paid provider costs.
- **UX decisions.** Approve direct guest entry and where to show account requirements. Test whether the Home promise and appearance-first entry fit different intents. Preserve existing navigation initially and use a bounded evaluation before wider changes.

## 13. Recommended first implementation package

Start **P1 · First useful look** after scope approval. Keep the slice at Entry, optional Vibe, Home/Daily Outfit entry and the existing guest authentication boundary. Reuse curated look content for a useful no-photo visit, preserve owner Today and weather paths, and give customers a clear route to Explore and the optional analysis flow. Retain explicit consent for the photo journey. Demonstrate a usable view with no optional answers, early and accurate account requirements, a safe return after any supported sign-in continuation, and a measured usability comparison. This package can use local fixtures and existing contracts. It has no dependency on broader model extraction, new migrations, live appearance validation or Try-On inference.

## 14. WP1 implementation record

WP1 implements the first useful look and direct customer entry. This record updates the WP1 items below; the 78-ID register above retains the CX1 baseline and future scope.

| ID | WP1 disposition | Evidence and remaining validation |
|---|---|---|
| H01 Today's Vibe | Implemented for curated first value | Entry, guest Discover, guest Home and guest Daily Outfit use two bundled outfit recipes with a reason, styling instruction and change action. Existing personalized Today stays separate. |
| H08 Weather-ready outfits | Existing capability preserved; live verification pending | Authenticated Today retains its existing request and weather path. Guest examples do not assert local weather. Recheck real forecast, stale weather and location scenarios with an approved owner fixture. |
| J01 Value-first onboarding | Implemented | A full outfit is available in Entry before any button press. The old Explore → optional Vibe → Discover path becomes Explore → Discover. |
| J02 Guest exploration | Implemented for curated browsing; protected continuation partially verified | Guest Home, Discover and Daily Outfit show curated value. Auth is required for owner daily recommendations, save and wear. Existing allow-listed destination return is tested, with no new automatic write or transfer. Live owner sign-in completion and the Module 2 three-angle Save Style replay remain pending. |
| J03 Minimal mandatory questions | Implemented | Zero mandatory profile inputs to first value. Entry → Analyze My Style opens the existing camera/gallery/skip screen directly. Photo capture requirements and appearance reuse remain with the existing journeys. |
| J05 Personalized returning experience | Partial | Returning guests skip Entry for Home. Authenticated routing and owner Today remain in place. Real owner return, session expiry and weather relevance need external verification; no general cross-feature resume was added. |
| J07 Graceful unknowns | Implemented for WP1 fallback; broader scope remains | Bundled outfit guidance uses no profile or weather. Image failure leaves the recipe; authenticated Home failures retain retry and offer a labeled example. |
| J08 Performance and responsiveness | Partial | Bundled WebP variants and no network AI before first value. Targeted layout tests at 320 and 1280 logical pixels. Local web timing is a smoke measurement; the mobile p75 target still needs a representative mobile setup. |
| J10 Real customer usability | Pending | Run the approved customer pilot on representative devices. Compare unassisted completion, time to actionable result, access-gate comprehension, return tasks and accessibility. |

**Implementation.** Flutter changes cover `lib/app/router/app_router.dart`, Entry and camera permission screens, Discover, FirstTimeHome, Home and DailyOutfit. The reusable `lib/shared/components/curated_outfit_card.dart` uses no catalog IDs, product pricing, inferred preference or user-provided media. Existing guest Discover price fixtures are hidden on this path. Tests update `test/entry_screen_test.dart` and retire the obsolete Entry-to-required-Vibe assertion in `test/vibe_select_required_test.dart`, retaining explicit style-picker compatibility coverage. The backend, auth contracts, existing weather and validated save operations require no change for this slice.

**Information and ownership.** Entering Explore or skipping the photo prompt sets the existing device guest flag. The outfit switch is view state with no durable write. The existing guest sign-in gate stores an allow-listed, expiring return intent for Daily Outfit without a guest outfit payload. No new interaction telemetry, learning signal, durable preference, appearance observation or catalog claim is produced by these recipes. Existing evidence and owner controls continue to apply in their feature paths.

### WP1 generated asset manifest

Built-in imagegen, 2026-12-03, fictional adult models and no supplied customer or catalog imagery. Model version and seed were unavailable. Reviewed as standalone 2:3 full-body editorial images. The original PNGs were exported to sRGB-oriented WebP derivatives with Pillow (Lanczos resizing, quality 81), 480 × 720 and 768 × 1152. Both use contained framing so the hems and shoes remain visible. The asset IDs match the base filenames in Flutter `assets/images/`. UI label is “AI-generated outfit example.” No recommendation about verified fit, pricing or availability is implied.

| Stable ID | Accessible garment description | Generation direction | 480 / 768 file size |
|---|---|---|---|
| `wp1_city_layers_v1` | Navy overshirt, cream tee, charcoal trousers, light trainers | Full-length South Asian adult model, open navy utility overshirt and straight trousers, soft overcast limestone setting, centered full body without logos. | 27 / 60 KiB, rounded |
| `wp1_soft_contrast_v1` | Stone jacket, charcoal knit, dark jeans, brown loafers | Full-length adult woman with deep brown skin and short natural curls, light stone cotton jacket and dark indigo jeans, matching soft limestone setting and centered crop. | 28 / 62 KiB, rounded |

### Verification

- Focused Flutter run with `--no-pub` passed 86 tests across seven files, including direct routing, first-frame recipe, alternate, image loading/failure, guest gating, existing auth conversion, save continuation, ownership and returning Home behavior. Scoped Flutter analysis reported no issues across ten files. Flutter Web release build passed. No full suite, database or provider calls were used.
- Acceptance target for WP1 is zero mandatory profile inputs and at most two intentional actions to a usable guest recipe. The recipe is already on Entry and Explore exposes a useful look with one action. Validate customer usability, real owner continuation and p75 ≤5 seconds on a representative mobile setup before treating those external targets as met.
- Actual local Brave verification at 390 × 844 and 1280 × 900 covered mobile/desktop Entry, alternate text with network disabled, direct guest Discover without fixture prices, returning guest Home, visible account gate, sign-in route and pending intent, and direct optional photo entry with skip. The automated guest journey observed no application API responses. It did not authenticate an owner or submit a photo.
- Five final cache-disabled loopback reloads reached observed actionable Flutter accessibility content in 500, 502, 473, 467 and 473 ms (median 473 ms, nearest-rank p75 500 ms). The test used a headless desktop browser with mobile viewport emulation and these timings include accessibility activation and inspection polling. Earlier smoke observed 1.39 s to finish the first image request and one validation run observed 1.286 s to actionable content. Real mobile latency and first-time cold or low-bandwidth startup remain open.
- Browser captures: [before mobile Entry](../validation/wp1_evidence/before-entry-mobile.png), [after mobile Entry](../validation/wp1_evidence/after-entry-mobile.png), [after desktop Entry](../validation/wp1_evidence/after-entry-desktop.png), [guest Discover](../validation/wp1_evidence/after-discover-mobile.png), [offline recipe](../validation/wp1_evidence/after-offline-outfit.png). The before image is from the existing local pre-WP1 build.

## 15. WP2 implementation record

The seven primary WP2 IDs remain traceable to CX1. WP1 shared Today and weather behavior is extended where relevant. The weekly recap remains assigned to WP3.

| ID | Disposition | Delivered and remaining scope |
|---|---|---|
| H02 Where are you heading? | Implemented for supported occasions | Casual, office, date, formal/wedding, party and travel are optional. Owner requests send canonical codes and use existing occasion scoring with request priority. The guest recipe coverage is deliberately small. No durable occupation, lifestyle or preference inference. |
| H03 Daily outfit feedback and refinement | Implemented for supported targets; partial breadth | Same-category owner swaps require all other pieces and exclude the replaced ID; on no legal result the prior look stays visible. Seeded regeneration, save and confirmed wear are distinct. Once saved, M11 accepts whole-look positive/negative feedback or an explicit color-combination reason against the saved UUID. Unsaved daily looks have no validated feedback target. |
| H04 Style tip of the day | Implemented as contextual guidance | Optional detail in the planner matches the displayed recipe. No inference or daily notification. |
| H05 Plan tomorrow | Implemented as a separate draft; partial integration | Opens a new sheet for the next local calendar day. Owners can prefill that date in the existing event editor by explicit action. The draft is ephemeral and has no tomorrow forecast or automatic outfit/event save. |
| H06 Quick or polished | Implemented for curated recipes; partial for owner generation | Switches actual garment recipes and reasons. The owner engine does not accept a general comfort, styling-effort or color-only constraint. |
| H09 What would you improve? | Implemented as existing scan entry | Home links to Outfit Scan for a targeted critique. Scan consent, eligibility and run ownership remain in the existing flow. No new durable goal. |
| C05 One Item, Three Looks | Implemented as a curated anchor; owner scope partial | Three distinct written combinations retain the navy overshirt. The existing owned anchor/wardrobe workflow remains available. Multi-result generation around a chosen owner garment is future work. |
| H01 / H08 | Shared WP1 capabilities preserved and extended | Curated first value remains available and the owner Today path applies the existing weather consumer. Weather failure remains optional. Guests and tomorrow drafts see generic guidance with no forecast claim. |
| H07 | WP3 carry-forward | Existing owner activity and wear surfaces remain available. No new weekly aggregation or fabricated guest recap. |

### Information, evidence and consumers

| Input/action | Scope and storage | Actual consumer |
|---|---|---|
| Open a recipe, pick an editorial occasion or finish, or switch outfits | Sheet state only. Exposure creates no new evidence. Closing the sheet discards the draft. | Local recipe selection and contextual tip. |
| Owned occasion, seed and keep/replace IDs | Read-only POST query to the existing Today endpoint. Owner inventory filters and request precedence apply, and previous-owner async results are invalidated by the screen. | Existing candidate generation, filtering, scoring and weather services. No new scoring weights. |
| Save look, react, confirm actual wear | Existing owned saved snapshot, feedback event against the saved UUID, or explicit confirmed wear respectively. Failed writes retain retry identity where the same request is retried. | Saved Looks, existing feedback and wear consumers. No new signal promotion. Existing learning cutoff and reset rules govern eligible personalization. |
| Tomorrow date or photo critique | Ephemeral draft until explicitly saved via existing Events. Scan stores observations under its own contract. | Event planning and existing Outfit Scan. |
 
### Files and verification

- Flutter Home introduces `daily_planning_actions.dart` and places it in first-time, established and Daily Outfit flows. Daily Outfit extends the Today client/repository and reuses feedback and wear. Router and Add Event accept the date handoff. The shared curated card uses the updated [Indian asset manifest](ADAPTIVE_CX_VISUAL_ASSET_PLAN.md#permanent-indian-editorial-identity).
- Backend changes are limited to `backend/app/api/routers/looks.py` and `backend/app/application/today.py`, plus focused tests in `backend/tests/test_weather_orchestration.py`. New optional `occasion`, repeatable `keepId` and `replaceId` query parameters are bounded and owner-validated. The old default request behavior remains compatible.
- Remaining external dependencies are real authenticated feedback persistence and swap with approved owner fixtures, dated event completion and forecast/provider coverage, representative mobile and customer usability, and the broader WP3 recap. No migration 0042 activation, live provider, paid API, or production database action was taken.
- Verification results: 126 focused Flutter tests, clean scoped analysis and successful release Web build. The backend focused runs passed 29 tests (four Today/refinement/weather and 25 learning-control/feedback). The broader backend weather invocation stalled in the HTTP section, so no result is claimed for that invocation. The successful subset covers pinned-piece replacement, foreign IDs, no same-category alternative, temporary occasion, weather fallback, feedback eligibility and learning disable/reset.
- Actual Brave smoke covered first useful Entry, direct guest Discover, returning Home, office/festive options, tomorrow isolation, no durable preference keys and 390 × 844 / 1280 × 900 captures. A local cache-disabled browser pass observed the actionable Entry accessibility content after 456 ms. An earlier pass observed 1,566 ms. These are desktop loopback smoke timings with a mobile viewport and accessibility inspection. No representative mobile p75 or real-customer result is claimed. No authenticated backend journey was attempted in that browser.
- Screenshots: [mobile Home](../validation/wp2_evidence/home-mobile.png), [desktop Home](../validation/wp2_evidence/home-desktop.png), [office option](../validation/wp2_evidence/office-mobile.png), [festive option](../validation/wp2_evidence/celebration-mobile.png), [tomorrow draft](../validation/wp2_evidence/tomorrow-mobile.png).

## 16. WP3 implementation record

Wardrobe remains the inventory editor and adds styling actions on owned item details, an inventory-based next-step prompt and a weekly recap. A guest with one local garment can get an immediately usable recipe idea and device notes without backend authentication. Wear, owned combinations and owner recap remain backend-scoped.

| ID | WP3 disposition |
|---|---|
| H07 | Implemented for confirmed wear in the last seven local calendar days. Shows recently worn, most worn, wear groups and repeat combinations in the examined records. Fewer than a complete page window is labeled. Saved-look and feedback aggregation remain separate. |
| W01 | Extended existing scan and manual review with a post-save “Style it” shortcut for one item. Extraction attributes, review, photo and duplicate handling use the prior paths. No new extractor or inferred attributes. |
| W02 | Anchored owned looks can open the existing confirmation sheet. Customers can deselect pieces that changed before confirming. Logging substituted pieces outside that result and editing past wears are not added. |
| W03 | Fit check stores Too tight, Just right or Too loose per item on this device, with correction and clear. No compatible garment-level size/brand or synced satisfaction contract was added. Vision fit stays separate. |
| W04 | Recent and most-worn named garments use confirmed owner wear and current wardrobe names. Existing all-time wear summary remains available. |
| W05 / C05 | Up to three distinct owned combinations keep the selected anchor fixed. The existing candidate generator reserves the selected garment at generation time. If inventory or the bounded candidate search yields fewer, the UI shows the actual result count and a separately labeled styling idea. Ranking uses the existing compatibility rules. |
| W06 / C06 | My Next Upgrade identifies missing top/bottom categories needed by the current outfit generator, with an optional Discover entry. It encourages adding pieces already owned, with no invented budget or price. Richer coverage and substitution-driven gap analysis remain open. |
| W07 / C03 | Pack My Bag uses travel-ranked owned looks and a temporary 1–7-day draft with marked rewears and grouped packing pieces. Destination forecast and activity-specific fit are left unknown; no automatic save. |
| W08 | Care-label-first fallback with no guessed composition or washing rule. Structured care-label extraction and material-specific recommendations are still unsupported. |
| W09 | Per-item Keep, Needs attention or May replace note stored on this device and clearable. It does not delete items, change ranking or create a permanent dislike. |

### Information, persistence and consumers

| Information | Storage and scope | Actual consumers |
|---|---|---|
| Owned item, analyzed attributes and photo | Existing inventory and scan-review contracts. Device-only inventory stays local for guests. | Wardrobe inventory, approved compatibility rules and existing extraction routes. |
| Anchor or trip context | Owner-authorized read/derive request or local draft state, with no persistent profile update. Ranking skips the owner's default location forecast for these wardrobe/travel requests. | Ranked Today candidate generation and temporary packing display. |
| Fit/satisfaction choices | Per-item local preferences, surfaced after current inventory resolution, retained across revisits on the same device, cleared on item deletion through the edited path. | Item coach display only. No vision overwrite, learning promotion, cross-device sync or size inference. |
| Confirmed wear | Existing owner wear groups and item rows, with confirmation and idempotency. | Existing wear consumers and the weekly operational recap. Exposure, save and positive outfit reaction are not inputs to the recap. |
| Missing base categories | Read-only check of loaded wardrobe inventory. | Practical next-step prompt and optional Discover navigation. No purchase or durable goal is inferred. |

### Scope and files

Backend changes are limited to the Today route, Today application ranking and the compatibility candidate generator, with targeted tests. Flutter adds the wardrobe item coach, weekly wear panel and aggregation, device notes and client wear paging. Existing wardrobe and Home screens gain entry points, the wear confirmation sheet checks account generation, and the Today client/repository carry bounded rank requests. The [visual plan](ADAPTIVE_CX_VISUAL_ASSET_PLAN.md#permanent-indian-male-editorial-identity) records two generated menswear masters and four responsive derivatives. WP1 and WP2 source and unresolved requirements are retained. No paid API, production database, migration 0042, or WP4 work.

### WP3 verification

- Focused Flutter verification passed 68 tests covering weekly grouping, note isolation/correction, wardrobe auth isolation, wear, item management, Entry and WP2 planning. Another 24 garment extraction contract and widget tests passed, covering review, edits and guest conversion behavior. Scoped Flutter analysis and a release Web build passed.
- Focused backend verification passed 42 tests across anchored Today and same-category WP2 refinement, mocked weather fallback, learning controls and existing candidate generation. The anchor test exercises a garment beyond the normal candidate cap and rejects another owner's anchor. No production database or real AI provider was used.
- Actual Brave browser verification at 390 × 844 covered Explore → Wardrobe → manually add one navy T-shirt → item coach, wardrobe gap guidance, correction from Too tight to Just right, retained Keep, and the labeled Indian menswear illustration. Packing controls were checked at 390 × 844 and 1280 × 900. The browser used a disposable local guest profile. Authenticated wardrobe generation, dated wear sync, genuine scan-provider results and owner recap were not exercised against a live backend in the browser.
- Screenshots: [one-garment Wardrobe](../validation/wp3_evidence/one-garment-mobile.png), [item notes](../validation/wp3_evidence/item-notes-mobile.png), [illustration](../validation/wp3_evidence/illustration-mobile.png), [mobile packing](../validation/wp3_evidence/pack-mobile.png), [desktop packing](../validation/wp3_evidence/pack-desktop.png). Representative-device performance and customer usability remain unmeasured.

## 17. WP4 implementation record

WP4 transforms Discovery with an optional, non-blocking **The Discovery Edit** strip above the Discovery feed while keeping ordinary browsing and shopping directly accessible for guests and authenticated owners.

### Requirement status (WP4 scope)

| Requirement | Status | Implementation & limits |
|---|---|---|
| D01 Controlled visual Style Battles | Implemented (WP4A) | Six dimensions (`color`, `pattern`, `silhouette`, `formality`, `aesthetic`, `combination`) with `stableComparisonId`, `intendedAttribute`, `matchedCharacteristics`, `evidenceEligibility`, alternating A/B order, `Choose A`, `Choose B`, `Both`, `Neither`, `Skip`, immediate session takeaway + catalog exploration CTA, and typed `StyleBattleOutcomeContract` for WP4B. `Skip` creates no negative evidence; multi-attribute pairs carry `overallLookOnly`. |
| D02 Build your dream outfit | Implemented (WP4A) | Interactive 5-slot assembly (`Top`, `Bottom`, `Footwear`, `Layer`, `Accessory`), incomplete-outfit states (`Not selected yet` + missing-slot guidance), dynamic plain-language combination explanation, `I'd wear this` / `Inspiration only` toggle, `Save this look` session draft, `More affordable` jump, `See compatible catalog examples` (excluding synthetic fixtures), and typed `DreamOutfitSelectionContract` with stable target IDs for WP4B. Clearly distinguishes illustrative draft, catalog combinations, and account-gated owned garments. |
| D03 Smart reactions and attribute feedback | Implemented | Contextual session reactions (`Love this color`, `Like this pattern`, `Prefer this fit`, `Like this style`, `Not my style`, `More casual`, `More formal`, `More affordable`, `Save this look`). No silent promotion to durable S3 preferences. |
| D04 Exposure, interest, favorites, reversals, saves, try-on, shopping | Partial (existing contracts preserved) | Reuses existing `POST /v1/discovery/events` (`product_click`, `product_save`, `product_unsave`, `offer_click`) and adds `'discovery_budget'` to `_ALLOWED_SURFACES`. Cross-screen reversal/saved-look-removal gaps from module 2 remain documented. |
| D05 Budget-based shopping discovery & C04 Look Expensive for Less | Implemented | Temporary INR cap (`Maximum price in INR`), `Individual item price` vs `Outfit subtotal` (`verifiedLookSubtotal`), `More casual` / `More formal` filters, lowest-price sort, and strict exclusion of unknown-price, non-INR, out-of-stock, and synthetic-fixture items. Temporary cap is never silently saved to S4. |
| Style DNA Reveal (WP4-owned) | Implemented | `Your Discovery direction` summarizes session picks, allows per-item `Disagree` or `Clear session picks`, links authenticated owners to `Review profile preferences`, and informs guests that sign-in is required to save permanent preferences. |
| E01, E02, E04 Shared interaction intelligence | Partial (existing E7A–E7C preserved) | Reuses E7A behavioral evidence, E7B favorite-only suggestion policy, and E7C learning controls/cutoff/account isolation. New WP4 Style Battle / Dream Outfit session reactions remain session-local until an explicit promotion policy is approved. |

### WP4A verification

- Focused Flutter verification: `dart format` + `dart analyze` clean (`No issues found!`); `discovery_edit_test.dart` + `discover_editorial_flow_test.dart` **13 passed** (covering Style Battles, WP4B contracts, 5-slot Dream Outfit + incomplete states, Discovery inspiration cards, budget cap, and 390×844 / 1280×900 responsive layouts); WP1–WP3 regression suite (`entry_screen_test.dart`, `daily_outfit_screen_test.dart`, `wardrobe_wear_summary_test.dart`) **43 passed**; `flutter build web --release --no-pub` succeeded.
- Headless Brave Flutter Web check: verified release Web bundle served locally; Entry screen rendered cleanly on `390×844` and `1280×900`, while interactive CanvasKit `flt-semantics` CDP click-through did not advance past Entry in headless mode.
- Contracts prepared for WP4B: `wp4_interaction_contracts.dart` defines `BattleEvidenceEligibility`, `Wp4AssetMetadata` (`wp4AssetRegistry` with 16 assets), `StyleBattleOutcomeContract`, `DreamOutfitPiece`, and `DreamOutfitSelectionContract` without introducing any competing behavioral evidence system or permanent User Model writes.

### WP4 continuation verification

- All 78 baseline IDs and primary WP4 IDs D01–D05, C04, E01, E02 and E04 remain in the register. The Discovery direction contributes the session-only portion of C01. Profile-owned Style DNA work stays assigned to WP5.
- Final focused Flutter run passed 43 tests across Discovery activities, telemetry, direct guest browsing, offers, and WP1–WP3 regression files. Scoped analysis of six paths and the Flutter Web release build passed. Focused backend runs passed 55 tests across complete-look assembly, preference suggestion constraints and learning controls. A broader run that included HTTP coverage stalled and was replaced with targeted runs. No production database or retailer service was used.
- Actual local Brave advanced from Entry directly into Discovery. Verified Choose A → explicit color reaction → session direction, with no durable preference key, and opened the five-slot outfit editor at 390 × 844 and 1280 × 900. The prior WP4A Entry-only browser limitation was resolved by addressing the rendered Flutter button semantics.
- Screenshots: [Discovery](../validation/wp4_evidence/discovery-mobile.png), [controlled color comparison](../validation/wp4_evidence/battle-mobile.png), [session direction](../validation/wp4_evidence/direction-mobile.png), [mobile outfit builder](../validation/wp4_evidence/dream-mobile.png), [desktop outfit builder](../validation/wp4_evidence/dream-desktop.png).
- Completion boundaries: no durable promotion of battle or draft reactions, no automatic preference or budget write, and no whole-basket guarantee or currency conversion. Strict cap results use priced INR items or validated component subtotals, exclude fixtures, and omit fees and delivery. For individual offers opened from the cap, require an available, in-stock, fresh offer with an observed check time and a price still within the same active cap. Authenticated end-to-end catalog and proposal review remain external verification.
- The actual guest budget form also sent an INR 500 cap and displayed the INR 449 row from a disposable browser-intercepted catalog response. It excluded the over-cap and unknown-price rows. This was a mock network response in the actual Web app, with no live pricing or retailer guarantee. [Budget verification screenshot](../validation/wp4_evidence/budget-fixture-mobile.png).
