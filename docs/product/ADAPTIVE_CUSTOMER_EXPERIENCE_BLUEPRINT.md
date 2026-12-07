# Fansivibe adaptive customer experience blueprint

CX2 design proposal, 2026-12-03. The [CX1 master plan](ADAPTIVE_CUSTOMER_EXPERIENCE_MASTER_PLAN.md) records the observed baseline and 78 approved requirements. The [interaction architecture](ADAPTIVE_CX_INTERACTION_ARCHITECTURE.md) supplies contracts, policy and delivery packages. The [visual asset plan](ADAPTIVE_CX_VISUAL_ASSET_PLAN.md) supplies art direction, generation specifications and the concept image.

## Product and navigation

Make the first decision about what the customer wants to do. Entry displays an example outfit with real, actionable garment guidance and an **Explore looks** button. **Analyze my style** leads to a purpose explanation, optional sample and, when requested, consent and capture. Sign-in stays visible. General exploration requires zero profile questions. Authenticated return opens useful Home content immediately, with an optional resume card for a valid owned task.

Keep the five destinations in the initial design. Rename the visible Stylist destination **Ask Stylist** in usability prototypes. Preserve the existing route identity and separate chat from its tool directory through a single secondary **Tools & Studios** entry. Appearance Studios remain discoverable from Profile and directly linkable from recommendations. Discover owns browsing and shopping, Wardrobe owns garment records and wear, and Profile owns the explanation, editing and learning controls for durable information. Try-On is contextual on eligible look details, with an owned result library reachable from Profile. Test the label and grouping before changing navigation.

| Destination | Above the fold | Contextual destinations |
|---|---|---|
| Home | Today's Vibe, reason and one action | Refinement sheet, Tomorrow, outfit scan, events, weekly recap |
| Discover | Browse looks, optional price/occasion filtering | Look details, Dream Outfit, Style Battle, shop link, eligible Try-On |
| Ask Stylist | Prompt input and one example task | Outfit cards, reasoning when eligible, scan/generate, Tools & Studios, history |
| Wardrobe | Inventory or one-item starting point | Add/scan, item details/fit/wear/care, pack, gaps |
| Profile | Style DNA and information review | Preferences, saved looks, journey and goals, try-on results, settings, subscription and support |

Preserve direct routes or route aliases for existing tools. Detail routes use resolvable references at refresh where supported. An expired or unavailable result leads to a parent destination with an explanation. Bottom sheets handle one choice, such as occasion, intent or confirmation. On desktop, use the same hierarchy with a master/detail layout or side panel. Use existing Digital Atelier tokens and approximately 65% visual / 35% content for recommendation cards. Put long explanations or evidence on details.

```mermaid
flowchart LR
    Entry["Entry with outfit example"] --> Home
    Entry --> Discover
    Entry --> Preview["Optional appearance preview"]
    Home --> Result["Look detail and refinement"]
    Discover --> Result
    Discover --> Battle["Optional Style Battle"]
    Stylist["Ask Stylist"] --> Result
    Stylist --> Studios
    Wardrobe --> Result
    Profile --> Studios
    Profile --> Review["Review information and learning controls"]
    Result --> TryOn["Eligible Try-On"]
    Preview --> Studios
    Result --> Gate["Sign in to save or run an owner action"]
    Gate --> Resume["Review and resume the original action"]
```

## Ten customer journeys

Effort counts intentional actions to the first useful result or describes the variable capture/task effort. These are proposed flows, not observed outcomes. Across journeys retain the last usable result during refresh, preserve task input on recoverable error, provide inline retry or a fallback, and keep account continuation narrow and explicit.

| Customer and current entry | Proposed sequence and first useful result | Required / optional effort and learning | Reuse, degraded state, continuation and follow-up |
|---|---|---|---|
| First-time guest, currently Entry → optional Vibe screen → Discover | Entry sample → Discover → look detail with a wearable recipe | 0 questions, ≤2 taps. Browse first; optional save or pair comparison later. Exposure conveys only visibility. | Generic curated assets work without profile/provider. Use a cached example or garment recipe if feed fails. Sign in at save, then show the original pending action. Follow with more looks. |
| Impatient outfit seeker, currently Home card → Daily Outfit, with a guest gate | Entry/Home → visible outfit and reason → optional change sheet | Useful outfit immediately on Home; one optional occasion/quick toggle. Keep occasion/effort request-local. | Reuse eligible owner context. Missing weather gives all-weather guidance. Guest can view and refine supported examples, with sign-in only for owned save/wear. Follow with swap or tomorrow. |
| Style explorer, currently browsing Trending or owner For You | Discover → look detail → optional pair or dream draft | First usable look in ≤2 taps; one vote or skip after browsing. Scoped color or ensemble reaction. | Use existing confirmed choices only where approved. If pair invalid or assets incomplete, show browsing. Guest draft stays local until explicit eligible import. Follow with Style DNA Reveal only when meaningful. |
| Hairstyle customer, currently Stylist → multi-angle Face Scan or eligible reuse | Studios → Hairstyle examples → choose reuse or capture → results/details | One topic selection from hub gives examples. Capture only for personalized analysis after consent, with required angles shown before starting. Optional upkeep, save and review. | Reuse authoritative eligible core facial profile. Show capture guidance or examples when inputs are inadequate and preserve valid captures only per consent/lifecycle. Guest save uses a verified handoff or a clear recapture path. |
| Beard and Grooming customer, currently Grooming journey inputs | Studios → Beard or Grooming → example options → optional personalized comparison | Select one mode. Ask beard presence or upkeep only if consequential and unknown. Current observation and desired outcome stay separate. | Reuse eligible face/current appearance, honor explicit no-beard. Unknown or unsupported mode offers examples; processing failure retains selections. Sign-in only for owner action. Follow with care or selected review. |
| Shopping customer, currently Discover → Complete Looks controls | Discover → price filter → look total and what is priced → item/shop | One optional cap, one result selection. Click represents interest. Budget stays request-local unless separately saved. | Preserve currency and cap; when totals are incomplete offer an explicitly unpriced section. Keep filter on guest sign-in for favorites. Follow with anchor substitutions and Look Expensive for Less. |
| Wardrobe customer, currently category/add/extraction and separate builder | Wardrobe → existing item or scan/manual add → One Item, Three Looks | One existing anchor, or image and compact field review for a new item. Extraction is provisional. Optional pin, save, wear. | Reuse inventory and known garment facts. Low quality offers manual fields. With one eligible outcome show one and explain the limit. Guest keeps local item; import requires consent. Follow with pack or wear. |
| Stylist customer, currently hub → prompt/chat → card actions | Ask Stylist → message → useful response/cards → in-place refinement | One message. Ask one relevant question only if answer would materially change the result, with a default route when feasible. | Reuse owner/context and prior turn. Text fallback for media or model failure. Guest may sign in to save a look or review a durable value, with no blanket transcript transfer. Follow with pinned revision. |
| Appearance transformation customer, currently separate studio and goals flows | Profile/Studios → Choose Your Transformation → compare two branches → optional plan | Choose desired change or start from examples. Add preserve boundaries before any applicable generation. Optional goal save. | Reuse eligible profile and authored boundaries. If the guarantee cannot be supported, offer generic example or written plan. Sign in only for owned result or goal. Follow with My Next Upgrade. |
| Returning owner, currently Home loads Today/summary/insights | Home → ready Today card + resume if eligible → direct action | Zero repeated questions to see usable content; one tap to resume. Prompt only for material staleness or conflicting inputs. | Preserve owner/session boundary. Show cached content only with valid owner scope and freshness label. If locked out, safe continuation after auth or fall back to Entry. Follow with recap or one applicable update. |

## Screen-level experiences and traceability

Each row groups overlapping requirements into one screen or reusable task flow. IDs carry their CX1 meanings. S1–S7 follow the seven existing User Model subjects. All imagery codes refer to the visual manifest. Use semantic buttons for gestures, keep primary actions visible with enlarged text and announce meaningful completion/error changes.

| Screen and CX1 IDs | Customer value, hierarchy and actions | Visual interaction and imagery | Scope, actual consumer and fallback |
|---|---|---|---|
| Home · Today's Vibe **H01 H02 H06 H08** | Start with outfit, reason and **See outfit**. Occasion and quick/polished sit below as optional chips. Expand details for forecast and alternatives. | Editorial cover, tappable garment list with text labels, same image crop for variants. ED and OC. | Occasion/effort task-local S4; coarse weather settings only by choice. Today/Outfit read eligible inputs. Guest examples use reviewed recipes. No weather or effort rules yields a labeled generic option. |
| Look detail and revise **H03 H09 A04** | Show current pieces and proposed improvement. Primary **Change one thing**, secondary pin, save or wear; scan from “What would you improve?” | Before/after alternative cards with the changed piece highlighted; no overlay on an unrelated pose. ED, ST or own photo. | Pinned pieces and issue context stay task-local; confirmed wear is S7. Outfit/Today use selected overrides, Scan retains run observation. Restore prior result on failure and preview before logging wear. |
| Tomorrow, tip and recap **H04 H05 H07** | Tomorrow card opens date/occasion sheet and draft. Tip opens one vetted technique. Weekly recap shows wear highlights, time range and incomplete-log cue. | OC for planning, JR for tips/recap. Real inventory thumbnails carry actual counts. | Date/forecast S4 context; wear is S7 operational. Outfit/Event, knowledge and wear summary consume their respective records. Missing data yields editable date draft or empty recap with log entry. |
| Discovery browse and shopping **D04 D05 C04** | Filterable feed → look totals, reasons and components → actual offer link. Primary see look/shop; secondary favorite, undo, save, try on and affordable-polish recipe. | Generated inspiration mode with labeled examples, accurate product images on offers, price in live UI. OC/UP. | Cap is temporary S4. Impression/click/favorite/reversal/save/job are distinct S7 signals; no purchase assumption. Complete Looks supplies current cap path. Exclude unknown totals from within-budget claims. |
| Style Battle and focused reactions **D01 D03** | Ask one visible comparison after browse. Choose either, both, neither or skip; optional targeted reason. Reveal what changed and allow undo. | Matched controlled images for colors, silhouettes, fit, patterns, formality, aesthetics and combinations. Paired or synchronized toggle. BA. | Only controlled differences support scoped S7 evidence. Multi-variable aesthetic/formality/combination choice remains ensemble-scoped unless attribution is independently validated. No direct S3 write. Comparison/review consumer only under approved policy; drop invalid pairs. |
| Dream Outfit **D02** | Assemble from visible slots. Primary swap/complete; secondary pin, save draft and mark inspiration or “I'd wear this.” | Flat-lay composition or grounded assembled image with actual component list. DR. | Session draft/intent; explicit save stays a saved look. Outfit/Complete Looks handle valid IDs; unavailable pieces get substitutes or retain a generic design idea with no price. |
| Stylist conversation **A01 A02 A03 A05 A06 A07** | Input → concise answer or cards → optional one question or information review card. Primary apply/refine; secondary save reviewed value, skip and correct. | Use structured garment cards, labeled images and concise text. ST. | Extract typed turn facts or draft proposals. Existing assistant reads eligible context; profile write only after versioned review for supported S1–S6. If extraction fails, continue with answer/known defaults. |
| Wardrobe add and item detail **W01 W02 W03 W04 W08 W09** | Scan/manual add → confirm fields → item details with wear log, fit note, care and keep/replace. Summary shows most worn. | Actual garment photos; optional explanatory fit and care images. WD/BF. | Owner inventory/confirmed wear operational; item-specific comfort ≠ durable S3. Wardrobe wear/summary and Outfit eligibility consume applicable facts. Use manual entry, label-first care or no specific treatment advice if uncertain. |
| Wardrobe outfits, gaps and travel **W05 W06 W07 C03 C05 C06** | Item anchor → distinct results. Packing asks dates/occasion only when needed, then presents day plan and checklist. Gap/Upgrade explains combinations unlocked; primary substitute or keep. | Reuse outfit cards and inventory thumbnails, editorial anchor recipes and packing art. WD/PK/UP. | Trip context temporary S4, upgrade goal optionally durable S2, inventory remains operational. Outfit/Today/Events and approved gap rules consume context. Provide fewer looks with an explanation if inventory is sparse. |
| Style DNA, color and evolution **P01 P02 P03 P04 P05 C01** | Profile → readable identity and evidence → optional reveal, supported color and appearance insights, journey recap. Primary see why/review; secondary dismiss or show examples. | Moodboard and tokens with text labels; timeline from actual records. DN/JR/CO. | S1/S3/S5/S7 stay distinguishable. Profile displays confirmed values, E7B suggestions and supported observations, journey uses operational evidence. Sparse state offers a useful example and leaves unknown values blank. |
| Profile control and goals **P06 P07 P08 P09 P10** | Show “Is this still you?” contextually. Information detail exposes source, correct, clear and controls. Goals open desired change, preserve and tradeoffs; advanced preferences stay optional. | Text-first editors with optional visual examples for abstract choices. DN/TR. | Existing versioned S1–S6 writes and S7 control paths. New preservation checks require consumer policy. Cancel preserves values; conflict refreshes and asks the customer to review a retained draft. |
| Appearance hub and studios **S01 S02 S03 S04 S05 S06 S07 S08 C02** | Choose Hairstyle, Beard, Grooming, Body & Fit or Color. Each shows examples → eligible reuse/consented capture or manual input → comparison → selective review. Choose Your Transformation compares branches with keep/change lists. | HS/BS/GR/BF/CO/TR. Neutral views aligned with an explicit change label; generic results visually distinct from own-photo analysis. | Reuse approved face/appearance fields only. Appearance rules and safe style guidance consume supported inputs. Temporary desired option, durable reviewed S1/S2/S4 only. Abstain on unsupported inference, offer manual/example and preserve unselected observations. |
| Try-On detail and comparison **V01 V02 V03 V04 V05 V06** | Eligible detail → purpose and consent → job state → paired result. Primary compare/revise; secondary color, visual fit and suitability reactions, save/remove. Explicit “I'd wear this” or “inspiration.” | Actual authorized generated results with “Simulated preview” label. TO static sample teaches controls. | Owner job/run and scoped S7 intent only. Try-On and current recommendation refinement consume supported choices. No physical fit or confirmed preference from render. On timeout retain original look, show retry availability and avoid duplicate jobs. |

### Cross-cutting requirements

| CX1 IDs | Design placement |
|---|---|
| **E01 E02 E03 E04 E05 E06 E07 E08** | Interaction architecture covers capture, metadata, extraction, evidence, reconciliation, action selection, controlled updates and cross-feature context. |
| **J01 J02 J03 J04 J05 J06 J07 J08 J09 J10** | Entry and journeys cover onboarding, guests, minimal questions, progressive collection and return. Stylist/Studios reuse known facts. Every flow defines unknown/error states. Profile and contextual controls explain learning. Quality targets and the customer study below cover responsiveness and real evaluation. |

### Concept wireframes

```text
HOME / RETURNING                         DISCOVER / OPTIONAL STYLE BATTLE
Today's Vibe                             Which color would you wear?
[ Full outfit photo                    ] [ Navy, same look ] [ Olive, same look ]
[                                      ] [ Choose navy     ] [ Choose olive     ]
[                                      ] Both    Neither    Skip
Layer easily for a cool morning          What changed? Overshirt color
[See outfit]   [Change occasion]         [Undo last choice]
Quick or polished?
Tomorrow       This week's wear          Below comparison: [Back to looks]
Home · Discover · Ask · Wardrobe · You

ASK STYLIST                              STUDIO / COMPARE
Keep the trousers. Make this relaxed.    Keep hair length
[ Outfit card ]  Why it works            [ Current example ] [ Softer shape ]
[Swap shoes] [Keep this look]            Changes · less structured styling
You usually avoid wool?                  Upkeep · show routine
[Review and save] [Just this time]       [Choose this option] [Back to examples]
[Message input]                          [Review supported observations]
```

## Proposed quality targets and customer evaluation

Targets below are for pilot acceptance, not measured results. Instrument anonymous or consented task timings and event categories with no raw photo, spoken answer or private transcript in analytics.

| Measure | Proposed pilot target |
|---|---|
| First useful result and responsiveness | ≤2 intentional actions from Entry, zero mandatory profile questions. Target p75 ≤5 seconds from Entry render to actionable curated content on representative mid-range phones with a cold cache and ordinary test connection. For background jobs show immediate accepted/queued feedback and establish separate provider budgets from measured runs. |
| Effort and repeats | ≥80% unassisted completion on core tasks. Zero re-asking fresh, eligible facts in deterministic scenarios; at most one optional follow-up per result interaction, skip respected for the task. |
| Usefulness and satisfaction | ≥75% of participants rate the result actionable at ≥4/5 and rate interaction ease ≥4/5. Record why they would or would not use it. |
| Accuracy and control | All deterministic mappings preserve units, scope, provenance, clear and conflict behavior. ≥80% of participants correctly explain why a recommendation was shown, how to change it and whether a simulated preview verifies fit. For appearance accuracy, establish evidence-specific release gates before enabling inference. |
| Returning value | ≥80% find and resume an eligible prior task or find an immediately useful new look unaided. Verify stale or unauthorized resumes always recover to a safe entry. |
| Accessibility | Core flows keyboard-operable with visible focus, screen-reader labels, logical order, reduced motion, contrast checks and no clipped core controls at 200% text scaling or 320 dp width. Compare variants via named buttons without swipes. |

Recruit 12–16 actual customers initially, with mixed fashion familiarity, device types, access needs and photo-sharing comfort. Include a repeat visit after several days with a seeded permissible task. Counterbalance the two Entry paths where learning effects matter. Use neutral prompts such as “Find something you could wear tonight” and “Change this recommendation without saving a permanent preference.” Rotate shopping, wardrobe, chat, studio and try-on comprehension tasks. Start with sample media and collect explicit consent for recording or personal media. Report individual failure patterns, sample counts, p75/median where meaningful and observations on ambiguity. Repeat critical tasks with fresh participants after corrections. Keep simulated assessments separate from provider quality evaluation.
