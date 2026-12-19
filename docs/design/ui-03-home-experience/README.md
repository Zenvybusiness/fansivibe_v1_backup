# UI-03 · Home mobile experience

Home opens with an editorial or wardrobe-derived look and four direct styling actions. Established accounts also see the next event and a wardrobe action based on account records.

![Ten rendered Flutter Web Home states](overview.png)

## Rendered evidence

- [First-time guest](first-guest.png) · [Returning guest](returning-guest.png) · [Returning guest style example](returning-guest-detail.png) · [New account](new-account.png) · [Populated account](populated-account.png)
- [Upcoming event](event.png) · [Empty wardrobe](empty-wardrobe.png) · [Wardrobe action further down the page](empty-wardrobe-detail.png)
- [Available daily outfit](daily-look.png) · [Look detail](daily-look-detail.png) · [Unavailable outfit](unavailable.png) · [Loading](loading.png) · [Error](error.png)
- [320 px](layout-320.png) · [360 px](layout-360.png) · 390 px in the state captures above · [412 px](layout-412.png) · [430 px](layout-430.png)
- [Previous Flutter Home, approved reference and UI-03](reference-comparison.png)

The screenshots render the app's Flutter widgets on Web with isolated synthetic data and bundled imagery. The first visual review found that the secondary look competed with the main hero and that the fixture sent established accounts through first-time Home. The second pass corrected the fixture fields, tightened the opening spacing, moved the secondary example below planning, and placed wardrobe and Discover immediately below Upcoming. The final 390 px event screen shows all four quick actions, the next event and the wardrobe entry in its first viewport. Review covered image crop, title hierarchy, spacing, navigation and action readability. The first-time widget passed at all five widths with 130% text scaling.

## Customer functionality

| Situation | Home behavior |
| --- | --- |
| First-time or returning guest | Labeled editorial inspiration and direct tools. An existing local style choice can inform the optional initial look. Account-required actions use the existing sign-in return flow. |
| New account or incomplete preferences | Authenticated identity when available, labeled editorial inspiration, garment entry and optional style preferences. |
| Available daily outfit | Returned title, provenance, image and context. View Look displays actual pieces, reasons and weather when present. Existing daily planning, save/remove and Builder actions remain available. |
| Unavailable, loading or failed outfit | Builder entry after an unavailable result, progress while loading, and retry after an error. Pull-to-refresh repeats the account reads. |
| Quick styling | Builder, outfit scan, Events and Stylist assistant through their existing routes. |
| Upcoming event | Name, date, time, optional location and occasion. Plan My Look forwards the event ID and occasion to Builder. The empty state offers event creation. |
| Wardrobe | A populated owner list opens Builder. A confirmed empty list offers Add Garment. An unresolved or unreadable list offers neutral wardrobe access. |
| Inspiration and continuity | Discover opens its canonical feed. Existing planning, weekly recap, account learning and style journey remain available lower on Home. |

## Mounted APIs

The app uses its existing repositories for GET /v1/looks/today, GET /v1/events, GET /v1/wardrobe/items?page_size=1 and GET /v1/learning/summary. Existing repositories also handle saved looks, wardrobe insight and style journey history. Home uses authorized identity and service evidence without treating inferred or behavioral signals as confirmed preferences.

A guarded FastAPI check used the disposable PostgreSQL database at revision 0042 with an existing synthetic login. All four endpoints returned 401 without authentication. For the synthetic owner, wardrobe and events returned 200 with zero records, learning summary returned 200, and Today returned the expected 404. Sign-out ended the test session. Table counts matched before and after except for the synthetic login session. Populated and failure states are verified with fixtures. Populated live data journeys and actual customer transactions remain unverified.

## Verification

- **63 passed** in the focused Home, planning, auth flow, onboarding handoff and UI foundation selection.
- **419 passed, 8 failed** in the UI-02-matched selection, compared with **414 passed, 13 failed**. The five corrected Home cases cover the backend Today card, scrollable truthful sections, the cream-and-green theme, Try This Look routing and Change Style routing. Route tests still open the detail and check the canonical destinations and supported context.
- **18 passed, 8 failed** in the supplementary learning and auth-boundary selection. Failure identities match the pre-UI-03 control.
- Analysis reported one existing saved-looks import info. The Flutter Web fixture and offline Android debug APK built successfully. ADB reported zero devices and Flutter reported no emulator. Native visual, system back and native accessibility acceptance remain open.

### Discover baseline failures

| Suite | Existing failure |
| --- | --- |
| Established For You | Expects the PERSONAL EDIT header |
| Discovery Edit | Optional battle skip and repeat do not become dislikes |
| Discovery Edit | Catalog cap excludes unknown, foreign and over-cap prices |
| Discovery Edit | Dream outfit updates explanation, saves draft and jumps to budget |
| Discovery Edit | Dream outfit supports accessories, incomplete state and inspiration cards |
| Discovery integrity | Unsupported global-wishlist rankings and popularity superlatives are absent |
| Discovery integrity | Curated editorial content is clearly differentiated from measured trends |
| Discovery integrity | Digital Atelier card proportions and design tokens remain intact |

The supplementary baseline failures are learning-summary G (recent signals verbatim), H (Profile score), I (Profile streak), J (Profile breakdown), K (Profile recent signals), O (Profile zero summary), the guest Profile boundary and the three-tab sign-out regression.

## Scope

The mounted Today service derives outfits from wardrobe pieces. Home can label catalog or editorial provenance if supplied. A live catalog-derived daily outfit, the complete User Model or fashion corpus, live location-based weather and wear-frequency guidance remain unverified or unavailable through Home. The reference uses different photography. Service image quality and long captions affect the hero, and secondary content sits below the fold at 320 px.

Changed files are HomeScreen, FirstTimeHomeScreen, HomeQuickActions and the existing-user Home widgets, plus the Home, first-time Home, upcoming-events, auth-boundary and learning-summary tests. The isolated render entry point is tool/ui03_home_visual_fixture.dart. This directory holds the visual evidence.

Skills applied were frontend-design, design-system, ux-heuristics, mobile-native, flutter-expert, flutter-build-responsive-layout, gestures, animation-systems, flutter-add-widget-test and workflow-progress-screenshots. UI-03 is ready for product-owner review. UI-04 awaits separate authorization.
