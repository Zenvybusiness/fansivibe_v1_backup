# Fansivibe Design System

## Brand Feel

Fansivibe is:

- premium
- modern
- intelligent
- warm
- confident
- personal

The UI must not feel childish, noisy, or like a generic AI chatbot.

## Visual Direction

UI-01 uses the [owner-approved mobile reference](design/references/fansivibe-approved-ui.png).

| Role | Value and use |
|---|---|
| Canvas | Warm cream `#FAF8F3`. Neutral raised surfaces provide separation. |
| Primary | Forest `#204735` for key actions, selection, and the brand. White labels on filled forest actions. |
| Supporting | Sage `#E3E9D8` for selected controls and warm sand `#F0E9D8` for supporting content. |
| Text | Ink `#202620` for primary content and quiet ink `#535D52` for supporting copy. |
| Status | Semantic success, warning and error roles paired with text or icons. |

Editorial titles use bundled Noto Serif. Interface text uses bundled Inter. Both fonts identify their SIL Open Font License 1.1 in local metadata. The application uses bundled files directly.

Use a 16:9 editorial image frame when the parent's height is unbounded. Keep the established 65/35 ratio on bounded recommendation cards. Frame editorial portraits deliberately with cover alignment. Use contain for product or garment imagery when cropping would obscure the item. Preserve provenance and use a neutral image fallback with an accessible label.

Interactive controls target 48 logical pixels. Use labeled bottom navigation on compact and medium layouts and a labeled rail at 900 logical pixels and above. Preserve branch state during resizing. Existing feature layouts retain their own navigation and media context.

[Flutter visual evidence](design/ui-01-foundation/README.md)

## Theme Rule

All reusable visual values belong in the design system.

Suggested structure:

shared/theme/
├── fansivibe_colors.dart
├── fansivibe_typography.dart
├── fansivibe_spacing.dart
├── fansivibe_radius.dart
├── fansivibe_shadows.dart
└── fansivibe_theme.dart

Do not repeatedly hardcode visual values inside screens.

## Components

Create reusable components only after a pattern is actually reused.

Possible shared components:

- FansiButton
- FansiCard
- FansiChip
- FansiBadge
- FansiSectionTitle
- FansiLoadingView
- FansiErrorView

Feature-specific components remain inside their feature.

## Layout

UI must:

- support common mobile widths
- respect safe areas
- handle keyboard visibility
- prevent text overflow
- support long content
- use scrolling where appropriate
- consider text scaling

Do not design for one fixed device size.

## Consistency

Before creating a new visual pattern, inspect existing:

- colors
- typography
- spacing
- radius
- cards
- buttons
- chips
- navigation

Reuse established patterns.

Avoid:

- random gradients
- excessive shadows
- inconsistent radius
- arbitrary spacing
- different button styles on every screen

## AI Results

AI result screens should use structured visual sections.

Examples:

- score
- explanation
- metrics
- reasons
- recommendations
- alternatives

AI-generated text must not determine the widget hierarchy.

## Product Language

User-facing language should be constructive and respectful.

Prefer:

"This fit may create a more balanced silhouette."

Avoid:

"This looks bad on you."

Recommendations are guidance, not absolute judgments.