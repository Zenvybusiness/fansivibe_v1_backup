# H04 Home 2.0 preview

The prototype uses the existing Digital Atelier light theme and bundled editorial imagery. A single five-zone Home renders mutable synthetic state. The flask menu switches among scenarios A–O, including stale context, opted-out learning, partial failure and account switch. The sample context resets on scenario switch.

Start at A. Choose **Find Hairstyle**, open a reference, save it, confirm the interest, review the other reference and choose it. Check or undo preparation steps, optionally schedule check-ins, report the action, give feedback and return Home. Enter “Dress for an interview” to inspect the context carried into the Stylist preview. The haircut goal remains in Style Progress. No destination connects to production.

| Capability | Existing support and remaining integration |
|---|---|
| Module 01 | The app router mounts HomeScreen, with first-time and returning branches and existing Today’s Look, wardrobe and summary inputs. The shared theme is reused. Production Home needs the approved projection and exact route adapters. |
| Module 02 | User Model observations, explicit preferences, learning controls, Saved Looks, wardrobe/wear history and structured goal editing exist. H04’s checklist, scheduled habits and separate action/outcome lifecycle need owner-scoped integration and verification. |
| Module 03 | FFO resolver and publication/applicability controls exist. The preview uses sample content. Production needs approved reference and media associations and wording. |
| Module 04 | ContextBuilder, SharedDecisionSession and consumer-specific evaluators exist. Production needs an authorized Home projection and explicit context handoff to the existing Stylist. No engine is invoked in this preview. |
| Events and progress | Existing events, history and learning controls are partial primitives. In-memory scope, event eligibility, retry, and progress are demonstrated here. Production requires purpose controls, operation receipts, persistence and lifecycle. |

[Entry](../home2_prototype.dart), [Home renderer](home.dart), [model and synthetic repositories](model.dart), [handoffs and progress](panels.dart), [tests](../../test/home2_prototype_test.dart).

The prototype keeps confirmed preferences, temporary intentions and observed interests separate. Weak interest requires two distinct eligible views in a 14-day sample window, with deterministic ordering and no aggregate suitability score. Disabled learning stops weak-interest use and clears prior weak evidence. Progress counts checked preparation tasks. A reported action and its outcome have separate entries. The preview has no persistent account data.

## Safe Android review

After approving installation on a test phone, copy the Flutter project, including the untracked preview files and assets, into a scratch directory. Exclude local credentials, signing files and generated caches. In that copy only, set the Android applicationId in android/app/build.gradle.kts to **com.fansivibe.fansivibe.homepreview** and give it a distinct launcher label. Preserve the namespace and Kotlin package. From the scratch copy:

```sh
flutter pub get --offline --enforce-lockfile
flutter run --no-pub -d '<approved-test-device>' --target=tool/home2_prototype.dart
```

Use no backend URL, service credentials or ADB tunnel. Do not install under the current Fansivibe package ID. Stop if required tools or dependencies are missing. iOS needs an authorized macOS/Xcode environment and its own preview bundle ID/signing. Flutter Web is diagnostic only.

On 14 December 2026, scoped Dart analysis found no issues and 10 Flutter tests passed, including the continuous journey and 320/430 px safe-area layouts at 165% text. No authorized Android debug target was visible in this session. Native builds, installs and screenshots were not verified. iOS is blocked on this Linux host. Founder visual and behavior review precedes production integration.

## H04.9 Style Progress founder review

Open **Style Progress** from the compact Home indicator or the Zone 05 card. In **Goals**, create, edit, prioritize, pause, cancel or complete a goal, confirm a preparation task and undo it, then report an action and optionally record or correct an outcome. Accepting a suggested goal or challenge requires a separate tap. Challenges that need a reference or outfit open the existing simulated destination with the challenge intention.

In **Habits**, name a routine and choose daily, weekly or custom days. Link an optional maintenance plan to a selected appearance or recorded garment. Check in, undo or correct a scheduled day, then check progress in **Overview** and the chronology in **Journey**. The device-local wall date is taken from the injectable clock and encoded as a calendar key. Rest days do not break a streak, an unfinished current day is still open, and a schedule edit preserves prior eligible days. A checked-in day retains its original schedule, with the edit taking effect the next day. Corrections in the UI cover the preceding seven local days. A weekly review uses Monday–Sunday and displays currently unresolved goals separately from historical counts.

[Workspace](workspace.dart), [routine and review model](progress_data.dart), [owner-scoped Home state](model.dart), [focused tests](../../test/home2_style_progress_test.dart). The Home intention field uses the shorter “Your intention” label and supports up to two lines.

The isolated preview is in-memory and has no notifications, external scheduling, device calendar changes, persisted goal history or live stylist integration. H05 would need authorized owner persistence, versioned mutations and corrections, approved local-date and travel/time-zone policy, production eligibility and wording for challenges, and verified exact route and platform integration. Existing safe Android launch instructions still apply. H04.9 reuses the preview-only application ID. Native iOS remains independently required.
