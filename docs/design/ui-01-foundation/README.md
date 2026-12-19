# UI-01 · Flutter visual foundation

The [approved reference](../references/fansivibe-approved-ui.png) governs the cream, forest, sage and neutral palette, the editorial typography and the five-tab visual treatment. UI-01 applies them to the Flutter theme, shared components and router shell. Existing feature structures remain the implementation baseline for the later screen stages.

## Actual Flutter renders

- [Mobile guest tabs · 390px](app-overview-390.png) · [Desktop guest tabs · 1280px](app-overview-1280.png)
- [Flutter component showcase · 320px](showcase-320.png) · [390px](showcase-390.png) · [600px](showcase-600.png) · [900px](showcase-900.png) · [1280px](showcase-1280.png)
- [Mobile controls and state examples](showcase-390-details.png) · [Desktop controls and state examples](showcase-1280-details.png)
- [Existing pre-UI-01 captures](../fra-03c-1-evidence/) · [Earlier 390px Stylist](pass1-stylist-390.png) · [Refined Stylist](app-390-stylist.png) · [Earlier 390px Profile](pass1-profile-390.png) · [Refined Profile](app-390-profile.png)

The showcase is a standalone Flutter entrypoint in `newproject/flutter_application_1/tool/ui01_showcase.dart`. It uses bundled, illustrative media, neutral garment frames and synthetic state examples. It never mounts production routes or services. Run the showcase from the Flutter app directory:

```sh
flutter run -d chrome --no-pub --target tool/ui01_showcase.dart
```

App screenshots use the existing guest shell with backend and remote assets unavailable. Rendered guest states include an empty Wardrobe and editorial examples. They do not verify production API, provider, pricing, authentication or recommendation transactions.

## Review and refinement

1. The first Flutter showcase had a center crop that removed faces, a desktop bottom bar, and clipped secondary editorial copy. The next pass favored top-aligned editorial media, kept the whole outfit example in frame, tightened the subtitle, and used a desktop rail.
2. The app review found that Stylist and Profile retained hardcoded legacy dark surfaces after the shared theme changed. Their color references now use the foundation, with matching foregrounds. Discover's search avoids a second visible input frame, and the global bottom sheet no longer forces a drag handle that overflowed the compact Wardrobe sort layout. A second showcase review moved the editorial image alignment fully to the top to keep hair and face in frame. [Initial showcase](pass1-390.png) · [Intermediate showcase](pass2-390.png) · [Final showcase](showcase-390.png)

Current feature layout, action ordering, some screen-specific overlays and full-page media composition are later-stage work. The rail does not change the established content width of existing screens. The active app has one user-facing theme configuration. The legacy theme accessor remains callable for existing widget harnesses.

## Verification

| Check | Result |
|---|---|
| Flutter widget and navigation tests | 148 passed across two runs. The foundation, router guard, app smoke, guest Home, Wardrobe and Try-on suites passed 76 tests. Shared cards, Discover and Profile passed 72 tests after updating the legacy dark-theme assertion to verify the approved light palette. Includes keyboard activation, minimum button target, selected styles/contrast, and branch preservation at 320, 390, 600, 900 and 1280 with 200% scale on the shell. |
| Project static analysis | Zero errors or warnings. One existing informational unnecessary-import diagnostic in `saved_looks_screen.dart`, outside UI-01 edits. |
| Flutter Web | App and standalone showcase builds passed using bundled CanvasKit. |
| Browser evidence | Rendered Flutter with Brave and inspected screenshot passes. Showcase rendered at five widths. Existing guest tabs rendered at 390px and 1280px. |
| Scope and limits | No native device or assistive-technology verification. Keyboard and text scaling checks were scoped to the foundation and shell. No live backend or full application regression run. |

## Files and skills

Files changed in this stage, relative to the Flutter application unless otherwise indicated.

| Area | Files |
|---|---|
| Application | `lib/app/app.dart`, `lib/app/router/router_shell.dart` |
| Theme | `lib/shared/theme/fansivibe_colors.dart`, `fansivibe_layout.dart`, `fansivibe_shadows.dart`, `fansivibe_theme.dart`, `fansivibe_typography.dart` |
| Shared components | `lib/shared/components/fansi_button.dart`, `fansi_chip.dart`, `fansi_hero_card.dart`, `fansi_image_well.dart`, `section_title.dart` |
| Targeted surface colors | `lib/features/stylist/presentation/stylist_screen.dart`, `lib/features/profile/presentation/profile_screen.dart`, `lib/features/discover/presentation/widgets/discover_editorial_widgets.dart` |
| Evidence and tests | `tool/ui01_showcase.dart`, `test/ui01_foundation_test.dart`, `test/profile_screen_test.dart` |
| Repository documentation and assets | `CURRENT_STATE.md`, `docs/DESIGN_SYSTEM.md`, `docs/design/references/fansivibe-approved-ui.png`, and this evidence folder |

Installed skills applied from `.agents/skills/`: `frontend-design` and `design-system` for reference-led palette and hierarchy, `flutter-expert` and `flutter-build-responsive-layout` for native controls and width adaptation, `flutter-setup-declarative-routing` for preserving route and branch behavior, `flutter-add-widget-test` for scoped accessibility and navigation checks, and `audit-verify-explain-grade-5` for evidence review.
