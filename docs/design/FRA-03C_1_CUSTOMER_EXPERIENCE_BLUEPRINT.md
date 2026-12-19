# FRA-03C.1 — Fansivibe Customer Experience Blueprint

12 December 2026 · For review · Customer + Backend + Frontend

## 1. Executive summary

Fansivibe should make three everyday actions easy to find: **decide what to wear, explore what could work, and manage what the app knows about you**. Retain the five primary areas. Give each one a distinct customer job and send cross-tab shortcuts to the same underlying feature. Make the first detailed experience **Wardrobe → Outfit Builder → Recommendation → Saved Looks**. It has the strongest verified mounted path, including swaps and saved-result retrieval. The full browser write journey remains open.

The design uses the mounted product as its foundation. Keep existing shell, components, owner boundaries and Digital Atelier design system. Organize information and actions before choosing visual styling. Internal inference and knowledge work can inform future design questions. The current UI should promise only outcomes supported by its mounted producer.

## 2. Skills discovered and applied

Inspected project and user skill directories, including OpenCode config, binary and local-share locations, plus `.agents/skills`, `~/.agents/skills` and Claude compatibility roots. Found 314 project manifests, two user Agent manifests and one user Claude-compatible manifest. The inspected OpenCode-specific locations had no SKILL.md files. The installed CLI lists no `debug skill` command, so those counts come from filesystem discovery. The active skill inventory exposed the relevant repository skills below. No installation or external design account was needed. Existing local Brave, CDP and the cached Flutter web output were suitable for a read-only capture. The installed tool inventory had no connected design workspace needed for this Markdown blueprint.

| Actual skill | Location | Method and resulting deliverable |
|---|---|---|
| ux-heuristics | `.agents/skills/ux-heuristics/SKILL.md` | Applied the Trunk Test, action hierarchy audit, quick diagnostic scoring, severity and task-oriented writing to §§3, 6, 12. |
| design-system | `.agents/skills/design-system/SKILL.md` | Read token architecture and states/variants references. Mapped semantic roles and component states to existing Flutter components in §§14–15, leaving tokens and visual styling for later. |
| flutter-build-responsive-layout | `.agents/skills/flutter-build-responsive-layout/SKILL.md` | Used narrow and wide baselines and available-width, wrapping and constrained-content rules in §13. |
| audit-verify-explain-grade-5 | `.agents/skills/audit-verify-explain-grade-5/SKILL.md` | Separated current screen observations, mounted tests and source-only claims. Applied simple outcome and recovery copy throughout. |

Design hypotheses substitute for unavailable customer research. No participant testing, assistive-technology certification, native-device session, or connected Figma artifact was performed.

## 3. Current UI/UX assessment

Baseline came from [screen map](../SCREEN_MAP.md), [product blueprint](../PRODUCT_BLUEPRINT.md), [frontend architecture](../ARCHITECTURE.md), [design system](../DESIGN_SYSTEM.md), `newproject/flutter_application_1/lib/app/router/app_router.dart`, `router_shell.dart`, and the five feature trees. The indexed shell holds a stack per tab. Account/onboarding, Assistant and Reasoning have separate routes. The UI label is **Stylist** in navigation and **AI Stylist** on the screen. Guard semantics vary among guest browsing, ephemeral analysis, protected writes and account-backed features.

**Actual screen evidence.** Opened each route in Brave using the existing compiled Flutter web artifact from consolidated verification, in an isolated local guest browser profile. API and remote requests were blocked, so these are guest/offline screen and layout observations. Route/hash and screen captures were inspected. Viewports were 390 × 844 and 1280 × 900 CSS pixels. Screenshots use packaged imagery, with no new photos or real account records. This was not a browser transaction replay.

| Tab | Observed strengths and friction | Screen hierarchy, data and states from source and prior verification |
|---|---|---|
| Home | [Narrow](fra-03c-1-evidence/390-home.png) · [Wide](fra-03c-1-evidence/1280-home.png). Clear greeting and Today’s Look with an explicit AI-generated example badge. On narrow width the card occupies most of the first view and the floating assistant sits near its text. | First-time and established Home variants, Today detail/wear/save/change actions, wardrobe insight and resume/learning/event entries. Owner feeds have loading, empty and error/fallback paths, and the guest example can show without owner data. Positive authenticated Today reads were observed previously; transactions need their own checks. |
| Discover | [Narrow](fra-03c-1-evidence/390-discover.png) · [Wide](fra-03c-1-evidence/1280-discover.png). Search, Trending and For You are visible. Editorial imagery and remix links dominate the first view, with Style Battles, Dream Outfit and budget competing below the imagery. | Guest browsing and local editorial/inspiration exist. For You, Complete Looks, product offers and price filtering use separate data contracts. Flutter has loading/error/empty/paging branches. The prior browser rendered a real ₹350 For You product; budget submission, error recovery and availability of genuine trends remain incompletely verified. |
| AI Stylist | [Narrow](fra-03c-1-evidence/390-stylist.png) · [Wide](fra-03c-1-evidence/1280-stylist.png). Ask, Scan, Build, Try-On and Extract are discoverable. The scan card has the strongest emphasis and promises “under 2 seconds” with no performance evidence in scope. | Guided outfit, hair, grooming, scan and history subroutes have processing/result/error screens. Photo paths need applicable consent and acceptable input. Supported guest paths use ephemeral adapters. Existing manual alternatives vary by tool. Browser scan reached capture but did not submit analysis. |
| Wardrobe | [Narrow](fra-03c-1-evidence/390-wardrobe.png) · [Wide](fra-03c-1-evidence/1280-wardrobe.png). Empty state offers direct manual add and photo import. Benefit bullets compete with the actionable path. | Inventory search/filter/sort, category → add/edit/remove, detail, photo extraction and style actions. Guest local inventory is separate from owner API persistence. Load/error/retry branches exist. Browser showed six synthetic items previously; guarded CRUD and owner reads are stronger than browser write evidence. |
| Profile | [Narrow](fra-03c-1-evidence/390-profile.png) · [Wide](fra-03c-1-evidence/1280-profile.png). Owner controls are grouped, but guest heading “Uncalibrated” and separate local “score 60” may be read as two answers to one question. “On this device” visibly signals local scope. | Edit, Style DNA/current appearance, preferences, goals, lifestyle/constraints, saved looks, account/settings, subscription and support. Loading/save/error paths and guest sign-in prompts exist. Mounted sparse edits, explicit clear and scoped saved reopen verified. Guest state never grants authenticated authority. |

The 1280px captures show a narrow centered content column with navigation spanning the window. This preserves readable lines but stretches tab distances. The 390px captures use a compact bottom bar. No conclusion about all intermediate widths or native keyboard paths follows from these screenshots. Previous browser harness struggled with combined semantic labels, consent controls and getting buttons into view. Those are verification findings, with accessibility and task completion requiring independent checks. [FRA-01](../validation/FRA-01_FUNCTIONAL_REALITY_AUDIT.md) · [FRA-02A](../validation/FRA-02A_POSTGRESQL_VERIFICATION.md) · [FRA-02B](../validation/FRA-02B_CUSTOMER_JOURNEY_BASELINE.md) · [FRA-02C.6](../validation/FRA-02C_6_CONSOLIDATED_QUALITY_VERIFICATION.md)

**Heuristic snapshot: 6/10 for the reviewed entry screens.** Started at 10, deducted two for unclear primary action (severity 3 where Scan dominates the owned-wardrobe task), one for avoidable label interpretation (severity 2 for Stylist and score semantics), and one for uncertain state communication (severity 2 for guest example/current advice or a claimed scan time). Site/page recognition, tab position and visible Discover search passed in captures. Back navigation, keyboard-only operation, screen-reader naming and live error recovery were not scored. To reach the heuristic target, test one primary action per purpose, show clear evidence and status labels, and validate next actions with users on real test journeys.

## 4. Product identity

**A premium personal fashion assistant for practical decisions.** Customers should be able to open Fansivibe and answer “What can I wear?”, “What else might suit me?”, or “What should I update about my style?” Premium means confident navigation, well-edited choices, visual care, and specific explanations. Avoid pressure to upload a photo, buy a garment, or fill every profile field. Appearance understanding and hairstyle/grooming exploration are intended outcomes with calibration and availability limits. Today, the strongest evidence covers owned outfit decisions and selected profile, discovery and analysis contracts.

## 5. Customer problems and desired outcomes

These are design hypotheses rather than validated personas.

| Hypothesized customer job | Useful outcome | Evidence or test |
|---|---|---|
| Get dressed for an occasion with existing clothes | One usable set, a reason, and a swap when needed | Mounted Builder, candidate/swap contracts. Later observe first valid choice and task recovery. |
| Explore looks without buying blindly | Clearly labeled inspiration, owned items, and catalog prices, with unknowns visible | Editorial/current Discovery and QC-03 boundaries. Later verify scope and checkout-link understanding. |
| Understand appearance and style on their terms | Review a supported observation, correct it or keep it unknown, with manual option | Existing User Model evidence and QC-04 limitation copy. No claim of calibrated accuracy. |
| Reuse a choice that worked | Save one outcome and find it with historical details after signing back in | Guarded saved round trip. Browser submission and reopening chain remain acceptance steps. |
| Get help when the app lacks information | Learn the specific missing requirement and choose a safe next action | Existing empty reasons and manual flows. Test wording and successful recovery. |

## 6. Experience principles

Give each tab a question and each screen a primary action. Let customers recognize choices from plain labels before asking them to remember vocabulary. Reveal evidence, alternatives and settings as needed, while keeping important limitations visible. Reuse the approved navigation, status feedback and visual hierarchy. Ask for the minimum supported input, and keep request context independent of confirmed profile changes. Keep suggestions, commercial facts, and evidence-linked recommendations distinguishable. Design for screen reader, keyboard, touch, text scaling, different widths and reduced motion. Offer explicit consent, manual alternatives where supported, and predictable back/cancel behavior. Preserve user-entered context on recoverable errors within the existing authority boundary.

## 7. Five-tab responsibility blueprint and visual overview

```mermaid
flowchart LR
  H["Home · What should I do next?"] -->|Resume or open a task| S["AI Stylist · Help me solve this"]
  H -->|Explore a possibility| D["Discovery · What could work?"]
  S -->|Build with my clothes| W["Wardrobe · What do I own?"]
  W -->|Owned inventory| B["Outfit Builder → Recommendation"]
  B -->|Explicit save| P["Profile · What do I control and keep?"]
  P -->|Confirmed, relevant preferences| B
  D -. "Catalog and inspiration keep their source" .-> S
```

- **Home / personal direction.** Lead with a daily idea, resume when genuine state exists, and one helpful next action when wardrobe or personal information is missing. Show a labeled example for new customers. Shortcuts open the canonical feature.
- **Discovery / explore possibilities.** Keep For You and Trending visible, with editorial exploration, Dream Outfit, Style Battles and spending controls as clearly named task groups. Keep observed stock/price, owned items, illustrative ideas and preference signals separate.
- **AI Stylist / solve a problem.** Group tools by outcomes like build, improve, or explore an appearance option. Preserve the shared Ask entry and make it clear when inputs, consent, or a manual choice are required. Keep live service claims within verified scope.
- **Wardrobe / manage and use owned clothing.** Lead with owned inventory and the direct add/edit path. Bring Build Outfit into the inventory context through the same Builder used by Stylist. Keep extraction an optional intake route. Explain what pieces are needed when there are no eligible results.
- **Profile / personal understanding and control.** Lead with current information, preferences and saved decisions. Organize account/settings and support below personal controls. Label guest local data and personal observations by scope and authority.

## 8. Existing feature inventory

Classification **A** mounted and verified at the stated layer, **B** mounted with incomplete verification, **C** internal/disconnected, **D** missing implementation, **E** governed/deferred/unauthorized. Mounted or source status is stated per row. Flutter screens and entries below were reconciled to the current router and feature folders. Shared and nested screens are grouped only where part of the same customer task.

| Feature / current screen and entry | Customer purpose and producer / data | Class and verification | Ownership and treatment / future dependency |
|---|---|---|---|
| Home greeting, first-time/returning shell and quick starts / `HomeScreen`, `FirstTimeHomeScreen`, Home tab | Next action from auth, local flags, owner profile/wardrobe; themed example content | **B** guest shown, some API reads verified | **Improve** Home. Order task entry above secondary signals. UI/component only where existing paths suffice. |
| Today’s Look / Today card → `DailyOutfitScreen` | Daily choice, refresh/change, wear/save. `/v1/looks/today`, `/save` under Today route, wardrobe wear service, Builder handoff | **A** Today read, **B** full browser lifecycle | **Retain** Home entry, share Builder/result and Saved Looks; preserve examples/canonical scope. |
| Home insights, recent/resume, event and learning entries | Resume actual activity. `/v1/wardrobe/insight`, `/v1/learning/summary`, journey history, events, local pending-result state | **B** selected reads, no complete browse/resume proof | **Simplify** Home. Require real state before showing resume, delegate event and history destinations. |
| Try-On / Home/Stylist launch → `TryOnScreen` | Optional preview; `/v1/tryon/capabilities`, jobs/image/retry/cancel, media and consent | **B** mock integration verified, real provider and browser unverified | **Relocate** primary tool to Stylist as proposal, with contextual Home entry. Defer real provider promise to release verification. |
| Global assistant, notifications and quick Profile access | Floating assistant or header actions; `/assistant`, owner profile, local UI for any non-routed affordance | **B** visual entry, **D** verified notification delivery unavailable | **Merge** assistant entry into same service/destination. **Defer** notification promises until producer and behavior evidenced. |
| Discover browse, search, filter, category / `DiscoverScreen` tab | Explore look or product. `/v1/looks`, `/v1/discovery/for-you`, query/filter parameters plus Flutter local filtering | **A** guarded API and prior read, **B** complete search/paging browser | **Retain** Discovery, make search target and categories clear. Avoid unified semantics where each surface filters differently. |
| Trending and curated visual detail / Trending → `LookDetailsScreen` | Explore timely or curated inspiration. `/v1/discovery/trending`, curated look/detail APIs and assets | **A** read on mounted path, **B** populated freshness, **E** new K14 claims | **Improve** Discovery, show source/freshness only when evidenced, retain detail/reuse. |
| For You and preference context / Discover For You | Find applicable products. `/v1/discovery/for-you`, owner prefs/wardrobe or guest context | **A** observed ₹350 product and mounted cases, **B** broader quality | **Improve** Discovery. Show grounded reasons, provenance labels, empty states. No causal adaptation claim. |
| Style Battles / Discovery Edit | Express optional comparison signals. Feature-local editorial data and local state, optional actual interaction contracts separate | **B** widget behavior, current entry observed | **Simplify** Discovery. Make skip available. Never silently convert a choice into a confirmed preference. |
| Dream Outfit/editorial remix / Discovery Edit | Assemble an illustrative inspiration draft. Local feature model and bundled assets | **B** widget path; **E** commercial verification claims | **Retain** Discovery as illustration. Keep separate from owned Builder and verified purchase totals. |
| Product price/offer/detail / For You to offer sheet | Compare actual observed prices and availability. Offers route and allowlisted redirect/attribution, catalog data | **A** guarded offers/DTO evidence and known INR card, **B** retail journey | **Improve** Discovery. Show known code, unknown, age when provided, and retailer context. Requires scoped browser replay, no real purchase. |
| Complete Looks / For You panels and details | Explore sets and gaps. `/v1/discovery/looks/complete`, owner wardrobe plus eligible catalog | **A** API, **B** full browser subtotal display | **Retain** Discovery as its mixed/cat scope. Preserve owner labels and QC-03 subtotal availability. |
| Budget Discovery / “Shop within a budget” | Temporary INR item or outfit subtotal cap, Discover queries/widget checks | **A** scoped pricing/filter proof, **B** browser submit | **Improve** Discovery. Distinguish scopes and unknown pricing. Builder budget stays **D/E**. |
| Discovery actions and learning evidence / impressions, select, favorite, click | Record eligible signals via typed `POST /v1/discovery/events`, local interaction and guarded owner learning settings | **A** recorded POST, **B** longer-term effect | **Retain** current collection only. Explicit acceptance belongs to Profile. |
| Ask AI Stylist / heading, prompt chips and `AssistantScreen` | Ask a question or request guidance. `/v1/assistant/chat`, image variant, feedback and save service; owner context or guest-safe branch | **B** mounted contracts and tests, model quality/live journey open | **Merge** duplicate entries into a canonical Stylist capability. Separate response limitations from task choice. |
| Outfit Scan / scan → processing → analysis | Get feedback on photo; `/v1/analysis/outfit` or ephemeral, with image/run evidence | **B** scoped route/widget, runtime photo quality open | **Improve** Stylist task. Remove unverified latency promise from proposed copy, retain consent and honest retry. |
| Outfit Builder / Stylist Build, wardrobe and event handoffs → generation | Derive owned outfit; `/v1/outfits/generate`, `/compose`, owner inventory and request | **A** mounted, **B** browser submit | **Retain** one Stylist tool with clear Wardrobe entry. Improve sequencing under existing contracts. |
| Recommendation, alternatives, swap and Save / result + swap sheet | Decide, substitute, retain. `/v1/outfits/candidates`, `/swap-slot`, `/saved`, QC-01/02 DTOs | **A** guarded mounted round trip, **B** browser write | **Improve** Builder’s result. Keep one historical library in Profile, no internal D6 projection without adapter. |
| Hairstyle / Face Scan → processing → result/detail | Explore hair guidance; `/v1/analysis/hairstyle`, ephemeral and facial profile assessment | **B** mounted synthetic and widget evidence, browser submission open | **Retain** Stylist. Consent, scope and supported limitations/manual Profile input. Calibrated claims **E**. |
| Beard, grooming, eyewear / grooming input → processing → result/detail | Guided or manual look selection. `/v1/analysis/grooming` and ephemeral; face shape/optional inputs | **B** mounted synthetic/manual and widgets | **Retain** Stylist. Group by desired outcome. Extended guidance gates **E**. |
| Color and fashion guidance / result guidance panels or Fashion Reasoning | Explore colors, materials, occasion, aesthetics and outfit context. Existing reasoning/guidance routes; K8–K14 admission defaults dormant | **E** governed guidance, **C** internal assessment | **Defer** gated claims. Keep authorized legacy palette hints where independently supported. |
| Events / Stylist Events list, add/edit/detail, outfit handoff | Plan for an event. Owner `/v1/events` and event/outfit, with explicit handoff | **B** routed and scoped API; whole browser flow unverified | **Retain** Stylist task. Home shows genuine upcoming entry. Date/location do not become inferred suitability. |
| Analysis history / Stylist history/details | Revisit processed runs. Owner `/v1/analysis/runs`, result and access validation | **B** mounted read/route; browser history journey open | **Simplify** Stylist archive. Distinguish analysis history from explicitly saved looks. |
| Inventory grid, search/filter/sort, wear summary | Find owned pieces. `WardrobeScreen` → wardrobe items, categories, wear summary and insights | **A** scoped owner reads and browser list | **Retain** Wardrobe. Items first, filters secondary, explicit empty scope. |
| Add/edit/delete garment / category, detail and form screens | Record known garment facts. Wardrobe CRUD plus media where authorized, guest local store where supported | **A** guarded persistence, **B** browser edit/add | **Improve** Wardrobe; short required fields, existing confirmation, no auto-promotion of guessed features. |
| Photo import and extraction / Wardrobe or Stylist Extract → capture and candidates | Review possible garments and select what to save. `/v1/analysis/garment`, run, crop and explicit save paths | **B** code, scoped tests and routed entry; real image journey unverified | **Relocate** primary ownership to Wardrobe while preserving Stylist shortcut. Optional, consented, no guaranteed extraction. |
| Profile identity, edit, share / Profile top | Manage name/profile. `/v1/users/me` plus local guest presentation; share affordance separate | **A** mounted owner profile, **B** end-to-end share | **Improve** Profile. Clear local/synced labels, secondary share. No claim of public profile publication. |
| Style DNA, facial profile, manual current appearance / Profile sections and editors | Review and correct appearance. `/v1/users/me`, `/attribute-actions`, `/facial-profile`, owner evidence and explicit clear | **A** scoped authority tests, **B** full browser review, **E** new inference | **Improve** Profile. Separate confirmed, estimated, unavailable and cleared. |
| Preferences, goals, lifestyle and constraints / `PreferencesScreen` and Profile editors | Manage occasion/color/fit/aesthetic preferences, goals, lifestyle and practical limits. Existing UserState-backed contracts and optional fields | **A** mounted sparse update and clear, **B** all editor routes; **E** new enforcement | **Improve** Profile. Group by customer intent. Do not require extra data or suggest stored fields already constrain Builder. |
| Suggestions, learning controls and visibility/privacy | Review explicitly, control data use. Owner preference-suggestion/learning-control routes, Profile and Settings | **B** implemented scoped and tested; policy boundary | **Retain** Profile. Governed behavior remains distinct from direct input. |
| Saved Looks collection/detail and unsave / Profile | Revisit an outfit or recommendation. `/v1/looks/saved` list/detail/delete with scoped hydration and historical metadata | **A** guarded fresh-session replay; **B** full browser chain | **Retain** canonical library; cross-tab Save/See saved link here. |
| Style score, rank, progress, achievements / Profile and Home | Understand activity/status. Current local score/progress, learning/history routes where present; global ranking unavailable per visible screen | **B** mixed present signals; **D** verified global ranking | **Simplify** and move secondary progress below control tasks. **Defer** ranking promise. |
| Subscription, Support, Settings / Profile nested destinations | Account help, settings and optional subscription. Existing Flutter screens; owner auth/settings and account delete. Billing/support backend completion unverified | **B** destinations exist; **D** verified checkout/support handoff absent from this review | **Retain** settings/support access, **defer** expanded subscription and delivery claims. |
| Entry/onboarding, guest, auth, account erase and conversion | Enter on own terms. Entry/vibe/optional photo/result/account, `/v1/auth`, owner erase, explicit guest transfer | **A** guarded sign-in/owner separation, **B** complete browser conversion | **Retain** global flows, optional scoped consent and manual recovery. No silent transfer. |

## 9. Feature restructuring recommendations

Prioritize **retain** for existing recommendation, wardrobe, search and saved flows. **Improve** entry hierarchy, state labels and the result’s evidence ordering. **Merge** duplicate links to the same Assistant, Builder and Saved Looks implementations, preserving useful shortcuts. **Relocate** the conceptual home of extraction to Wardrobe and try-on to Stylist, subject to navigation review. **Simplify** progress metrics, editor grouping and competing editorial CTAs. **Defer** gated FFO claims, global rank, live try-on claims and behavior-based promises without evidence. No feature is recommended for removal at this stage. Potential duplicate labels and cards should first be tested as navigation aliases because they may support deep links, guest state and established entry patterns.

## 10. Capability use in the design

The core design can use A and B states in the inventory with their evidence labels. B represents an existing capability that needs verification, not a placeholder. C/D/E stay annotated outside current release designs. FRA-03B Arm A verified owned-only results and persistence. Arm B yielded different assembly and reason types and remains disconnected. Arm C was blocked. The term Casual maps differently internally. Never translate that ambiguity into “Your preferences conflict.” [FRA-03B UX capability mapping](../architecture/FRA-03B_UI_UX_CAPABILITY_MAPPING.md) · [comparison](../validation/FRA-03B_CONTROLLED_INTELLIGENCE_COMPARISON.md) · [manifest](../validation/FRA-03B_COMPARISON_MANIFEST.json)

## 11. First detailed experience · Wardrobe to Saved Looks

| Step | Customer sees and does | Source and success |
|---|---|---|
| Open Wardrobe | See owned items, or **Add first item** with optional photo import | Owner list or clearly local guest list. No implicit wardrobe data migration. |
| Open Builder | **Build an outfit**. Choose supported occasion, mood, fit and palette. Reuse existing optional natural-language path where supported. No required photo or money field. | Existing `BuildOutfitScreen` and request enums. Temporary input does not write profile preferences. |
| Submit | State **Building from your wardrobe…** and keep the selections visible or recoverable. Prevent duplicate submits. | Existing generation/Compose path. Auth and eligibility messages explain next step. Browser submit still needs verification. |
| Review | Show named owned garments first, then reason, compatibility out of 100 and the scores’ meaning. Example “Requested occasion: Travel. Available evidence did not support a Travel-specific match.” | Existing owner candidate IDs and versioned QC-01/02 fields. Separate confirmed preference contribution from request. Points are signed rule factors, not probabilities. |
| Compare or swap | Reveal alternatives without re-ranking in Flutter. **Swap top** opens only eligible alternatives and confirms the updated result. | Existing Candidates/Swap operations, latest updated reasons and score. No internal shared integration. |
| Missing pieces | Show **No outfit is ready with the pieces available** or use the authoritative missing category. Offer **Add a piece** or **Change selections**. Label unowned suggestions where existing response provides them. | Missing-bottom mounted 204 governed empty reason. Essential partial recommendations and arbitrary relaxation are deferred. |
| Save and return | **Save outfit** has pending/confirmation/failure. Profile → **Saved Looks** reopens a historical outfit after sign-in. | Existing Save and owner hydration. Describe snapshot as saved. Do not claim its score was recalculated or remains applicable today. |

Acceptance before implementation sign-off: browser submits real Compose, visible returned garments match owner IDs, score and occasion render correctly, swap uses actual candidate ID, save succeeds, and a fresh sign-in reopens historical evidence. Verify the empty path, missing optional attributes, an explicitly cleared preference, and keyboard access at narrow and wide widths. The current API proof informs this acceptance plan and does not replace it.

## 12. Customer interaction states

| State | Customer need and suggested copy | Next action / capability boundary |
|---|---|---|
| First time | “Start with clothes you already own.” Labeled Home example | Add first item or browse Discovery. Avoid account/appearance pressure. **A/B** |
| Returning | “Continue your outfit” only if a recoverable task exists | Resume the original task or open Today. **B** |
| Guest | “Saved on this device” when accurate | Browse, use supported ephemeral/local flows, sign in for owner-only writes. **A/B** |
| Authenticated | “Your wardrobe” reflects owner data | Use inventory, edit with sparse updates, optionally review stored facts. **A** |
| Sufficient input | “Build outfit” enabled after valid input | Submit current request once. **A/B** |
| Incomplete input | “Choose a palette to continue” when truly required | Focus the field, or continue with optional data unavailable. **A/B** |
| Loading | “Finding outfits from your wardrobe…” | Preserve context and prevent double submission. A cancel action is offered only where safe/supported. **B** |
| Empty | “No saved looks yet” / “Add your first item” | One relevant entry action. **A/B** |
| Limited recommendation | “Some details are unavailable.” Expose useful pieces and evidence limits | Open details or update optional input. **A/B** scoped; new internal mapping **C** |
| No eligible result | “We couldn’t build an outfit from these pieces” | Add an appropriate owned item or change choices. No fabricated result. **A** |
| Unsupported request | “Choose one of the supported occasions.” | Correct field and resubmit. No invented question loop. **A** for validation, general dialogue **D** |
| Service unavailable | “We couldn’t load your wardrobe. Try again.” | Retry with inputs kept where safe. Do not substitute a mock as a real result. **B** |
| Success | “Outfit saved” only after confirmed save | View Saved Looks or return to result. **A/B** |
| Historical result | “Saved outfit” and versioned historical details | Reopen; invite a new decision if context changed. **A** mounted, **B** whole browser path |

## 13. Accessibility and responsive requirements

Use available window constraints, not device labels. After IA approval validate the approved navigation at 320, 390, 600, 900 and 1280 logical widths, landscape and text scaling through 200%. Keep reading lines and forms constrained on wide layouts and support a one-column sequence on narrow layouts. Avoid bottom navigation or floating assistant obscuring cards, consent or submit. Wrap long labels and signed-factor values, and keep cards legible while honoring the existing 65/35 visual card rule. Put additional evidence on detail rather than stretching a card.

Make each tap target at least 48 logical pixels where feasible. Include semantic role, name, selected/disabled value and focus indication for tabs, chips, image buttons and checkbox controls, with a visible text alternative for icon-only actions. Announcement examples include pending submission, failed validation and saved confirmation. Use readable contrast from existing theme tokens, and pair color with text or icon. Confirm logical focus order, keyboard actions, Escape/back behavior, screen-reader reading order, and visible reason for disabled controls. Test reduced motion and focus recovery after sheets and failed forms. Screenshots do not certify these requirements.

## 14. UI-only and backend-dependent work

| Priority | Improvement | Dependencies and acceptance |
|---|---|---|
| 1 | Clarify tab purpose, rename ambiguous action labels where approved, and order existing CTAs | UI/IA and component reuse. No backend change. Check deep links, keyboard and route-stack preservation. |
| 1 | Make Builder and result evidence easier to scan, including owned pieces and correct score units | Existing mounted request/DTO and response components. Frontend presentation and browser acceptance. |
| 1 | Show guest/local/signed-in scope and true empty/retry states | Existing auth status and backend error/empty reason mapping. Frontend state checks, no new data collection. |
| 2 | Group Discovery activities and clarify amount, currency, source and scopes | Existing Discover clients and QC-03 formatter. New frontend navigation/disclosure if approved. Browser checks on real guarded prices. |
| 2 | Make task shortcuts canonical for Wardrobe, Stylist and Saved Looks | Routing/feature ownership review, existing API. Preserve backward compatibility. |
| 3 | Expose richer contextual limitations or request clarification | Backend adapter and policy approval. General clarification is missing, internal reason taxonomy is disconnected. Needs tested mapping and fallback. |
| Deferred | Builder budget, partial essential outfits, broadened knowledge/cross-feature enforcement | New backend/contract or policy, evidence authorization and release gate. No speculative UI promise. |

## 15. Existing components suitable for reuse

Use `FansiButton`, `FansiChip`, `FansiBadge`, `FansiLoadingView`, `FansiErrorView`, `FansivibeCard`, `FansiHeroCard`, `FansiImageWell`, `CuratedOutfitCard`, section titles and the existing shell navigation. Keep feature-specific offer and swap sheets with their current feature. Reuse shared currency, occasion-evidence, score and appearance-limitation formatters. Define semantic component roles for primary/secondary actions, busy/disabled, success/error and unknown evidence. Map these to approved existing semantic/theme tokens later. This blueprint adds no color, font, motion or component token.

## 16. Governance and verification gaps

Carry QC-01 actual contributions, QC-02 compatibility units, QC-03 source currency/subtotals, QC-04 accepted photo versus observation limits, owner and guest isolation, confirmed correction/clear protection and historical snapshot trust. Module 2 remains the authority for profile facts, Module 3 governs knowledge evidence, Module 4 is disconnected from customer routes. K8–K14 remain dormant. Arm C requires separately verified permission and eligibility. [User Model](../validation/MODULE2_USER_MODEL_FINAL_CLOSURE.md) · [Module 3 lifecycle](../validation/MODULE3_FASHION_KNOWLEDGE_FINAL_CLOSURE.md) · [decision-engine architecture](../backend/DECISION_ENGINE_ARCHITECTURE.md)

| Open issue | Carry forward |
|---|---|
| V06-01 | Browser Builder submit/swap/save, Discovery budget and photo-analysis submit remain open. Current captures verify route presentation only. |
| V06-02/03 | Legacy Saved Looks occasion and bare-price Flutter expectations need separate test authorization and semantic review. |
| V06-04 | Four history writer image fixtures require valid authorized synthetic pixels under separate authorization. |
| V06-05 | Broad backend suite did not conclude. Scoped tests do not replace release coverage. |
| V06-06 | No representative photographic validation or verified live Ollama-dependent customer journey. |
| V06-07 | Fixed IDs resolved for controlled comparison only. Do not assume browser or release parity. |

## 17. Product-owner decisions for review

Approve the primary task and destination per tab, which shortcuts remain deliberately duplicated, and the proposed conceptual relocation of extraction and try-on. Decide how to lead with owned wardrobe outcomes on Home and Stylist while keeping exploration viable for guests. Approve score/progress de-emphasis and the language for no eligible outfit, unknown pricing and historical outcomes. Decide which future stories belong in wireframes as annotated dependencies, especially partial outfits, clarification and Builder budget. No proposed design decision was added to DECISIONS.md.

## 18. Information architecture priorities

1. Agree on five canonical jobs and a single destination for each shared action. Map navigation entries, guest guards, resume and deep links.
2. Specify the owned Builder journey including conditions and state copy. Set explicit acceptance gates for mobile and desktop accessibility and browser transactions.
3. Map Discovery subareas by customer intent and data provenance. Preserve INR scope and local illustration states.
4. Group Profile by what customers can control and verify. Separate historical and inferred content from approved edits.
5. Test draft labels and paths through narrow and wide walkthroughs. Ask participants to find a first action, recover from missing trousers, identify the reason for an outfit and find a saved choice later. This is a proposed research plan, with no research results asserted.

## 19. Readiness for FRA-03C.2

**Ready for review and conditionally ready for separately authorized information architecture.** Review the five roles, owned slice, wording and proposed ownership before moving into IA. The existing app and verified mounted contracts are sufficient to design the next stage. Live browser paths, gated evidence and model-dependent claims remain separate acceptance dependencies.

Verification for this document used the existing cached web build served over loopback, isolated Brave profiles, static source and previously recorded guarded tests. No application/API/DB changes, test fixes, dependency changes, model inference or wireframes were made. FRA-03C.2 and Module 5 were not started.
