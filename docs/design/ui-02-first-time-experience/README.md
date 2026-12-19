# UI-02 · First-time mobile customer experience

13 December 2026 · Implemented in the existing Flutter application.

## Customer journey

Launch hands off to the existing session guard after storage initialization. Returning owners and returning guests reach their eligible Home destination. First-time customers see the welcome with guest browsing first, direct sign-in and account creation, and optional style and photo paths.

- **Guest browsing** opens Discover immediately. The existing guest Home and its styling actions are available from the tab bar.
- **Style choice** offers the six existing vibes using bundled fashion photographs. Continue saves an explicitly selected local vibe. Skip continues without setting a preference or recording a learning signal. The legacy required-choice route retains its validation.
- **Appearance** explains the optional assessment before opening the camera or gallery. The customer reviews the selected photo and independently submits it, retakes it, skips, or takes the photo-free style path. Existing camera unavailability, denial, and gallery fallback behavior remains. Manual appearance fields remain in the existing account profile path.
- **Guest result** shows only available observations, treats appearance details as estimates, and explains limited evidence. The preview response remains in the existing ephemeral handoff. It no longer writes an inferred face profile or learning signal. Sign-in routes to sign-in, account creation routes to registration, and Continue Without Account returns to Home.
- **Authentication** presents the existing email forms directly, with persistent field labels, password visibility controls, keyboard dismissal, reduced-motion handling and accessible error announcements. Existing secondary account options remain in a disclosure. Existing session establishment, safe return, guest conversion choices and explicit write confirmation remain authoritative.

Customer-facing onboarding presents the features already available. No planned Discovery 2.0 capabilities are represented as live. No backend, API, token, account migration or User Model contract changed.

## Rendered review

[Full journey board](journey-overview.png) · [Welcome before refinement](pass1-welcome.png) · [Welcome after refinement](welcome.png)

| Stage | Flutter Web capture at 390 × 844 |
| --- | --- |
| Launch and entry | [Launch presentation](splash.png) · [Welcome](welcome.png) |
| Optional choices | [Style selection](style-selection.png) · [Appearance introduction](appearance-introduction.png) · [Photo-free alternative](manual-alternative.png) |
| Photo | [Capture entry](photo-capture.png) · [Review and submission](photo-consent.png) · [Processing](processing.png) · [Result](appearance-result.png) |
| Account | [Sign-in](sign-in.png) · [Create account](account-creation.png) |
| First action | [Guest Discover](guest-discover.png) · [First-time Home](first-time-home.png) |

The first rendered pass surfaced an overly tight welcome crop and optional actions below the first viewport. The next pass moved those actions above the editorial card, improved the crop, and removed duplicate authentication headings. Reviewing the populated guest result exposed a duplicate account prompt, low placement of guest continuation, and a crop that hid the photographed face. A further pass tightened the result, promoted guest continuation, and aligned the crop to the top.

These are browser renders of Flutter. The review fixture uses an in-memory preference store, a bundled editorial photograph in place of device capture, and a synthetic delayed analysis response. Its launch route holds the production splash presentation for inspection. Production launch and processing use no artificial delay. The fixture sends no photo to a server. It is separate from the normal app entry point. Android screenshots and native device launch remain pending.

## Verification

| Check | Result |
| --- | --- |
| Focused Flutter regression | 150 passed, 0 failed, 0 skipped. Covers cold start, entry, optional style, camera fallback and capture, explicit assessment submission, guest result and retry, authentication, safe return, conversion and the shell. |
| Wider Flutter regression | 414 passed, 13 failed, 0 skipped. The 13 failure identities match the UI-01R-M control baseline. No new failure identity. |
| Flutter analysis | Zero errors or warnings. One existing unnecessary-import info in `saved_looks_screen.dart`. |
| Layout | Welcome is widget-tested at 320, 360, 390, 412 and 430 logical pixels, plus a wide regression check. Existing shell tests cover large text and simulated system and keyboard insets. The visual board uses 390 × 844. |
| Android build | Offline `./gradlew --offline :app:assembleDebug` passed. Native launch presentation resources use the same cream surface as Flutter. |
| Android run | ADB listed no device. The preceding toolchain check found no emulator. Native rendering, hardware permission and IME behavior remain unverified. |

Widget tests use fake auth and analysis responses for recoverable errors, guest writes, consent timing and privacy assertions. They do not perform live account registration, confirm identity, migrate customer data, or run the production image model.

## Files and verification skills

- Flutter presentation and routing in `lib/app/router/app_router.dart`, the onboarding screens under `lib/features/onboarding/presentation/screens/`, the two auth screens under `lib/features/auth/presentation/screens/`, and the compact editorial option in `lib/shared/components/curated_outfit_card.dart`.
- Android launch presentation in `android/app/src/main/res/{values,values-night,drawable,drawable-v21}/`. No Android dependencies, app permissions or SDK settings were added.
- Tests in `test/app_cold_start_test.dart`, `test/entry_screen_test.dart`, `test/guest_auth_conversion_test.dart`, `test/guest_preview_test.dart` and `test/photo_capture_screen_test.dart`. Visual fixture in `tool/ui02_visual_fixture.dart`.
- Installed skills applied include frontend-design, design-system, ux-heuristics, mobile-native, flutter-expert, flutter-build-responsive-layout, gestures, animation-systems, flutter-add-widget-test and workflow-progress-screenshots.

The [approved reference](../references/fansivibe-approved-ui.png), [customer experience blueprint](../FRA-03C_1_CUSTOMER_EXPERIENCE_BLUEPRINT.md), [information architecture](../FRA-03C_2_INFORMATION_ARCHITECTURE.md), and [journey specification](../FRA-03C_3_CUSTOMER_JOURNEY_DESIGN.md) guided the changes. The existing [mobile acceptance blocker](../ui-01r-mobile/README.md) carries forward. UI-02 is ready for review of the implementation and interim evidence. UI-03 awaits separate authorization.
