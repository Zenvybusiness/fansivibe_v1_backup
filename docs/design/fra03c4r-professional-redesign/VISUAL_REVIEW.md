# FRA-03C.4R — Visual review

The previous C.4 visual treatment was rejected. This proposal keeps its approved functional structure and replaces the presentation with a light editorial studio. Review it in the [interactive prototype](index.html), on the [six-screen board](previews/overview.png), and in the [rendered design system](previews/design-system-1280.png).

## Owner feedback revision

The current prototype uses forest green, sage and cream. The original exploration notes below describe the first design pass. The updated Home, Discover and Stylist hierarchy, sample weather and streak, Try-on availability entry and optional garment file/camera preview were checked in the browser at the existing target widths. [Updated overview](previews/overview.png) · [Today’s Look detail](previews/todays-look-390.png)

## Design direction

A warm off-white canvas, forest action color, sage editorial backdrops and clean product photography connect all six screens. Noto Serif gives titles their fashion-editorial character. Inter carries navigation, forms, dense garment metadata and status. Home makes the daily look useful and distinguishes editorial imagery. Discover uses separately labeled editorial, product and owned contexts. Stylist gives outfit creation a clear starting point. Wardrobe reads as a collection, Profile puts personal controls near the identity, and Recommendation places the actual piece membership at the center of the decision.

The first viewport uses a single lead action where the customer has one clear goal. Detail and controls remain available through short text links, drawers and labeled disclosures. Returning value comes from Today’s Look, genuine in-session continuation, event preparation, wardrobe reuse and saved decisions. The prototype does not generate live personalization, trend claims or scores.

## Proposed system

| Element | Prototype treatment |
|---|---|
| Foundations | Canvas `#FBFAF6`, ink `#222A24`, forest `#214637`, sage `#E0E8D6`, wash `#F0EEE6`, clay `#934B38`; success `#276144`, caution `#7F531F`. Semantic colors sit behind roles such as canvas, action, evidence and controls. |
| Typography | Noto Serif titles roughly 36–72px responsive, sections 26–41px, Inter 16px body and 13–15px metadata/action labels. |
| Layout | 1160px bounded content, 18–54px responsive gutters, 2/3/4-column wardrobe, two-column result on wide screens and carousel-style editorial browsing on mobile. Desktop uses a centered header tab bar. At medium widths the labeled bottom bar remains the preferred design in this proposal. |
| Components | 7–14px corners based on interaction role, quiet borders, line icons, filled primary buttons, outlined secondary buttons, explicit selected controls, merchandise cards with consistent ratios and quieter explanatory text. |
| Feedback | Confirmed local Save, outfit selection, slot swap, profile edit and garment add announce the demo result. Empty and warning patterns stay specific. Production uncertainty uses Check Saved Looks before retry and remains a separate integration state. |
| Motion and access | Short color transition for buttons, removed with reduced motion. Focus-visible rings, native modal containment and Escape, labeled navigation and actions, explicit close, safe-area padding, responsive reflow and 48px control targets in the main flows. Production touch, native screen reader, font scaling and keyboard integration remain to be verified. |

## Screenshot-based refinement

Brave rendered and displayed each of the six distinct concepts at 390 and 1280 before interaction work. The first attempted capture reused the same document across hash changes without updating the view. A route-aware render and identity assertion corrected the harness before any visual conclusions were drawn.

| Review | Observed issue and refinement | Visual evidence |
|---|---|---|
| A → B | Mobile Discover’s controls wrapped into separate lines, Stylist’s desktop feature occupied too much vertical space, and Recommendation’s Save action fell below the first viewport. Combined search controls, shortened Stylist’s panel and placed Save directly after the composition. | [Discover before](previews/a-discover-390.png) · [Discover revision](previews/b-discover-390.png) · [Stylist before](previews/a-stylist-1280.png) · [Stylist after](previews/final-stylist-1280.png) · [Recommendation before](previews/a-result-390.png) · [Recommendation after](previews/final-result-390.png) |
| B → final | Discover’s third tile delayed the creative actions, Saved Looks was buried below Profile’s first screen, and the Home photo cropped the subject’s face. Converted the mobile editorial grid to a scrollable strip, surfaced Saved Looks beside Edit Profile, adjusted the photo crop and kept the wardrobe categories in one scrollable row. | [Discover final](previews/final-discover-390.png) · [Profile before](previews/b-profile-390.png) · [Profile after](previews/final-profile-390.png) · [Home before](previews/b-home-390.png) · [Home after](previews/final-home-390.png) |

The concept review compared art direction, color, type, image framing, visual density, action clarity, benefit, relevance and accuracy by looking at the whole screen. At narrow widths, the editorial strip intentionally shows part of the next story. The desktop Stylist photo is cropped as mood imagery. The owner should assess the crop, desktop navigation and how much evidence should be visible by default. No customer usability score was assigned.

## Verification and limits

- Rendered the six final screens at 320, 390, 600, 900 and 1280 CSS px with no horizontal document overflow. Exported all six at 390 and 1280, plus Builder and the component gallery.
- Exercised tab switching, Style Battle choice, Escape and focus restoration, Dream Outfit editing, wardrobe filtering/details/manual add, query fallback, alternative selection, a one-slot swap, Save, historical reopen, profile edit, guest sign-in interruption and an INR cap in Brave. These are browser interactions with fixtures.
- Native navigation behavior, production API transaction coverage and V06-01 through V06-06 remain open where previously reported. V06-07 fixed IDs cover the controlled comparison only. The signed-out reasoning-route inconsistency remains separate. Arm C remains blocked, Module 4 stays disconnected from customer routes, K8–K14 remain dormant and publication remains governed. QC-01 through QC-04, Module 2 authority and explicit clear, owner/guest separation, consent and historical trust remain implementation constraints. [Consolidated verification](../../validation/FRA-02C_6_CONSOLIDATED_QUALITY_VERIFICATION.md)
- [Feature preservation](FEATURE_PRESERVATION.md) maps preview-only surfaces to their existing routes and verification needs. Styling tools requiring a photo or a model, retailer handoff, provider Try-on, full onboarding, account management and real owner mutations remain production dependencies. Production code and the earlier gallery were preserved.

## Skills used

| Installed skill | Applied practice |
|---|---|
| `.agents/skills/frontend-design` and `.agents/skills/ui-ux-pro-max` | Fashion-led typography and composition, a restrained palette, task-specific layouts, contrast and touch checks. |
| `.agents/skills/design-system` | Shared semantic tokens and a rendered component gallery. |
| `.agents/skills/ux-heuristics` and `.agents/skills/gestures` | Clear next action, explicit cancellation, predictable modal feedback and return. Native dialog behavior supports keyboard dismissal without new dependencies. |
| `.agents/skills/flutter-build-responsive-layout` and `.agents/skills/flutter-setup-declarative-routing` | Available-width layouts and retention of five destinations, canonical ownership and safe return patterns. The prototype uses local hash navigation. |
| `.agents/skills/audit-verify-explain-grade-5` | Screenshot comparisons and observed browser checks separated from unsupported production claims. |
| `~/.codex/skills/.system/imagegen` and installed image generation | Consistent, synthetic garment imagery with separate labeling in the prototype. |

The visual direction is proposed for product-owner review. Implementation and final token approval remain separate.
