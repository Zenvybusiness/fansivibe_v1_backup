# FRA-03C.4 — Fansivibe visual wireframe report

## 1. Executive summary

The [offline gallery](wireframes/fra03c4/index.html) contains **23 screen and concept families**, **71 named designs and states** and **109 target-width presentations**. The count includes 48 additional state or concept variations and 38 additional width variants above one width per named design. All five tabs have 390px and 1280px views, with the first slice and critical states at 390px and the main journey and sheets also on desktop. The [screen registry](FRA-03C_4_SCREEN_REGISTRY.md) records every presentation. [Rendered previews](wireframes/fra03c4/previews/) support review without running the gallery.

Recommend **Personal Style Studio for task screens, with Editorial Atelier composition for inspiration and orientation**. Wardrobe and results lead with actual pieces and clear actions. Home and Discover retain room for editorial images. The same compact navigation, dark surfaces, warm emphasis and serif headings connect the five tabs.

## 2. Approved policies

[CJ-P01–CJ-P08](../../DECISIONS.md#cj-p01-through-cj-p08--visual-wireframing) apply alongside the prior UX, IA and FRA design approvals. The visual direction, action placement and width choices in this report are proposals for owner review.

## 3. Skills applied

| Installed skill | Method used and visible outcome |
|---|---|
| `.agents/skills/frontend-design/SKILL.md` | Fashion-specific imagery, typographic hierarchy and negative space. Distinct Home and Wardrobe directions, aligned with existing Digital Atelier. |
| `.agents/skills/ux-heuristics/SKILL.md` | Primary-action checks, visible state, escape and recovery. Empty states, form errors, uncertain Save and auth interruption. |
| `.agents/skills/gestures/SKILL.md` | Explicit Close and Cancel for sheets, interruptible dismissal intent and reduced-motion guidance. |
| `.agents/skills/design-system/SKILL.md` | Shared semantic components, consistent action roles, familiar theme references. No final token proposal. |
| `.agents/skills/flutter-build-responsive-layout/SKILL.md` | Available-width composition and reflow. Bottom nav, rail/sidebar, progressively wider grids and side-by-side content. |
| `.agents/skills/flutter-setup-declarative-routing/SKILL.md` | Preserve current deep-link ownership, branch selection and valid return requirements in the registry and authentication sequence. |
| `.agents/skills/audit-verify-explain-grade-5/SKILL.md` | Browser inspection, width checks, before/after evidence and verification labels. |

Used installed Brave to render the isolated gallery. Static illustrative controls and scenario links demonstrate intended transitions. Native Flutter behavior, production accessibility and device gestures are outside the gallery's verification.

## 4. Existing visual experience

Reviewed the ten C.1 narrow and wide screenshots. The dark serif-and-gold identity is recognizable. At 1280px a narrow content spine sits far from some bottom destinations. On mobile the floating Assistant and Stylist's prominent Scan tile can compete with task completion. Wardrobe's manual add is visible in the empty state, but surrounding benefits compete for attention. Home and Discover use editorial images effectively. The proposed design keeps that strength while giving real actions their own predictable locations. [C.1 evidence](FRA-03C_1_CUSTOMER_EXPERIENCE_BLUEPRINT.md#3-current-uiux-assessment).

## 5. Visual direction

Use a quiet near-black canvas with existing warm emphasis, restrained separators and a serif title paired with clear sans-serif controls. Match the existing Digital Atelier roles rather than defining new production tokens. Larger fashion photography serves editorial content. Owned garments use isolated flat studies of synthetic pieces so the customer can compare components, color and name. Underlying card family keeps the approximate 65/35 visual-to-content intent where applicable. Utility rows use dividers and alignment. [Design system](../DESIGN_SYSTEM.md) · [Theme source](../../newproject/flutter_application_1/lib/shared/theme/fansivibe_colors.dart).

## 6. Alternative concepts

| Direction | Home | Wardrobe | Strength and cost |
|---|---|---|---|
| A · Editorial Atelier | Image opens the page, with curated look and an editorial caption | Lead with an editorial image and curated pieces | Strong orientation and fashion identity. Hero height adds scroll to repeat inventory or Builder tasks. |
| B · Personal Style Studio | Lead with the next task, then Today and event context | Inventory and Build/Add actions occupy the first work area | Faster routine tasks and better ownership clarity. Editorial cues still matter to keep utility screens recognizably Fansivibe. |

[Editorial Home](wireframes/fra03c4/previews/editorial-home.png) · [Studio Home](wireframes/fra03c4/previews/studio-home.png) · [Editorial Wardrobe](wireframes/fra03c4/previews/editorial-wardrobe.png) · [Studio Wardrobe](wireframes/fra03c4/previews/studio-wardrobe.png).

## 7. Recommended composition

Use the Studio structure for Wardrobe, Builder, Recommendation and Profile. Use the editorial image format for Home and Discover where it helps people orient or explore. For recommendation, the garment-led option keeps the actual owned composition, explanation and actions visible without implying a photo of the customer's outfit. The imagery-led comparison uses a labeled editorial reference, which pushes real pieces further down. [Recommendation concepts](wireframes/fra03c4/index.html#g1).

## 8. Global navigation

At narrow widths use the five labeled bottom destinations with icon plus text and a visible active state. Wider options use the same order in a labeled rail or sidebar. Position Ask Stylist in the header rather than over primary actions. Show a meaningful back label on task views. Keep sheet close explicit, with focus restoration and browser history/dirty-form behavior specified in C.3. The shell alternatives do not change production routes. [Shell previews](wireframes/fra03c4/index.html#g2).

## 9. Five-tab overview

| Tab | Visual hierarchy and decision |
|---|---|
| Home | Guest example is labeled. Returning owner sees Today or a real next action. Empty owner sees Add garment first. Events stay contextual. Resume appears only when valid state actually exists. |
| Discover | Search, For You and Trending precede editorial and product groups. Product/offer, Complete Looks and Budget preserve ownership and currency distinctions. Style Battles and Dream Outfit remain inspiration/interaction surfaces. |
| Stylist | Build receives primary placement. Scan, hair, beard/grooming, appearance, events and history are ordered task rows. Assistant is an alternate global entry. Provider-dependent Try-on is not treated as available without checks. |
| Wardrobe | Build and Add are visually distinct. Empty replaces Build-first with manual add. Grid, scope, contextual item detail and optional import support inventory use. |
| Profile | Current appearance, style and preferences precede administration. Saved Looks and learning/privacy have separate entries. Status wording stays with the relevant editor/evidence. |

[Mobile views](wireframes/fra03c4/index.html#g3) · [Desktop views](wireframes/fra03c4/index.html#g4).

## 10. Detailed first-slice designs

| Screens | Design decision |
|---|---|
| WF-01–04 | Inventory, category config, manual type/color, optional photo/material and focused garment detail. Pending and failed forms retain the draft visual. Confirmation separates delete and wear. |
| WF-05–06 | Query and structured controls share one input flow. Query-only and mixed states identify fallback values beside the form. Processing shows actual context and safe Back without a promise of duration or server cancellation. |
| WF-07–09 | Garment-led and image-led recommendations compared. Save anchors the owned result. Actual evidence, optional compatibility disclosure, Compose alternatives and per-slot replacement use different surfaces. |
| WF-10 | Missing known eligible category, no complete outfit and failure each have explicit recovery. No partial outfit is invented. |
| WF-11–13 | Save pending, definite failure and uncertain response get distinct treatment. Check Saved Looks comes before retry in the uncertain state. Historical detail has owner-scoped identity and provenance. |
| WF-14 | Protected action explains why to sign in. Cancel, safe return and expired context are visible. Protected writes require an explicit second action. |

[Detailed journey](wireframes/fra03c4/index.html#g5) · [State designs](wireframes/fra03c4/index.html#g6) · [Outfit contracts](FRA-03C_3_OUTFIT_JOURNEY_SPECIFICATION.md).

## 11. Responsive design

320 and 390 keep five compact labeled tabs and single-column task composition. 600 supports split forms and a three-column inventory grid where space permits. 900 uses a labeled side rail and constrained content. 1280 uses a wider sidebar and supports larger two-column outfit and archive views. Preserve reading order and selected scope across reflow. Use the gallery's embedded viewport to view exact width. Standalone frames adapt to the browser window. These breakpoint values are review references. [Responsive comparisons](wireframes/fra03c4/index.html#g10).

## 12. Accessibility annotations

Use logical reading order, visible focus, text and icon status, accessible labels and semantic regions. Aim for at least 48 logical pixels on production controls. Forms show validation next to the affected field. Pending and failure copy communicate status without relying on color. Sheets require an explicit dismissal path, Escape where safe, focus trap and focus restore in production. Keep touch and keyboard alternatives, reflow under text scaling, reduced-motion support and safe-area padding. Static mockups can demonstrate hierarchy, markup and composition; assistive technology and native behavior require implementation testing.

## 13. Component reuse

| Pattern | Reuse and proposed restructuring | States / accessibility |
|---|---|---|
| App shell/header | RouterShell/Flutter NavigationBar, app bar and floating Assistant capability. Evaluate header entry and wider rail/side alternatives. | Selected tab, Back, safe area, visible labels and keyboard focus. |
| Editorial feature | Existing Home/Discover editorial image panels. Align image captions and adjacent actions. | Loading, fallback and meaningful media description. |
| Garment card | Wardrobe inventory tiles and detail image. Separate item name and evidence from synthetic or missing picture. | Owned scope, unknown attributes and adequate targets. |
| Outfit composition | Existing result pieces/recommendation widgets. Lay out owned pieces as one grouped composition. | Selection and stale/missing image with readable names. |
| Product card | Existing For You product widget and offers sheet. Preserve explicit pricing and source. | Known price, unknown currency, retailer return. |
| Context chip / choice | Existing theme and Builder choices. Group temporary input and fallback origin. | Selected states use labels and borders; live read order. |
| Form field | Existing add-item and Builder controls. Provide visible optional/required cues. | Invalid, pending, dirty, keyboard label and first error focus. |
| Actions | FansiButton family. Distinguish selection, primary operational action and cancel. | Ready/disabled/pending and larger hit area. |
| Evidence and compatibility | Reuse QC-01/02 renderers and score formatting. Give actual reasons plain wording; defer points to disclosure. | Expandable details, unavailable evidence, separate units. |
| Ownership and pricing | Existing wardrobe scope labels and Discovery price formatting. | Differentiate guest local/owner/catalog, unknown and comparable subtotal. |
| Empty/loading/error | Reuse FansiLoadingView/FansiErrorView and feature empty views. Add named, useful recovery. | Announce status, retain recoverable input and avoid replay. |
| Modal/sheet | Existing explicit Flutter sheets including OutfitSlotSwapSheet. Align Close, cancel and outcome status. | Escape, restore focus, gesture alternative, reduced motion. |
| Historical result | Existing saved detail/hydration and archive rendering. | Date, historical source/version, unavailable media and generic unavailable record. |

## 14. Capability mapping

A/B scopes are annotated per frame in the registry. The production routes and APIs remain the functional baseline. New layout, safe-area behavior, scroll preservation, focus, header Assistant entry and uncertain-outcome feedback are proposed frontend work. Builder budget and partial essential-slot outfits are D/E and receive no functional control. Shared Module 4 is C and stays separate. Module 3 publication eligibility, K8–K14 and blocked Arm C remain E. QC-01 and QC-02 shape result and history, QC-03 shapes Discover pricing, and QC-04 limits all appearance claims. Module 2 confirmed and cleared data stay authoritative. Photo consent, owner and guest separation and historical snapshot scope remain intact. [Capability mapping](../architecture/FRA-03B_UI_UX_CAPABILITY_MAPPING.md).

## 15. Visual review findings

The first rendered mobile Recommendation put Save too close to the bottom bar. The desktop detail used a two-up garment grid with one item, leaving an awkward half-width specimen. Stylist's lead image delayed its Build action. Review also checked typography, hierarchy, media framing, balance, alignment, repeated surfaces, actionable wording, empty/failure clarity and whether illustrative imagery could be mistaken for an actual result. [Visual review and evidence](FRA-03C_4_VISUAL_REVIEW.md).

## 16. Refinements completed

Moved Save immediately below the garment composition and above the detail stack. Used a single, fully framed garment image on desktop detail. Moved the Stylist primary action above a shorter editorial image. Reconciled add-category labels and Builder choices with current source, including distinguishing query defaults from structured selections.

## 17. Remaining limitations

Wireframes depict synthetic information. Local imagery is project editorial material or original stylized example garments. They contain no live API, image upload or authorization flow. Carry forward V06-01 browser submissions, V06-02/03 legacy assertions, V06-04 photo fixtures, V06-05 broader backend verification and V06-06 representative/live-model evidence. V06-07 fixed IDs cover controlled comparison only. The signed-out reasoning-route inconsistency remains a separate security verification dependency. Provider-dependent Try-on and new durable resume or metadata capabilities would require separate evidence or contracts. [Consolidated results](../validation/FRA-02C_6_CONSOLIDATED_QUALITY_VERIFICATION.md) · [Controlled comparison](../validation/FRA-03B_CONTROLLED_INTELLIGENCE_COMPARISON.md).

## 18. Product-owner decisions

Review the Studio/editorial combination, the garment-led recommendation, the header Assistant location, rail versus sidebar presentation and the evidence disclosure depth. Confirm the content hierarchy, action order and representative state set before finalizing design-system rules.

## 19. Readiness

Ready for owner review and separately authorized FRA-03C.5 design-system refinement. Browser transaction and native accessibility acceptance remain separate from visual sign-off.
