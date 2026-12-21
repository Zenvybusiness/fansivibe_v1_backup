# Home and Discover regression investigation

## Findings

The intended Home is `HomeFoundationScreen` in
`lib/features/home/presentation/home_foundation_screen.dart`, assembled by
`lib/app/router/home_foundation_binding.dart`. It includes the editorial hero,
intention input, daily value, actions and Style Progress workspace. Discover
uses `DiscoverScreen`, its `AdaptiveForYouView` and
`DiscoverCategoryScreen` for the approved adaptive and category experiences.
Paths are relative to `newproject/flutter_application_1`.

The implementations and routing remain present. The H07/D08 integration entered
main through 9a56a2f with final shared dependencies at 0cbb2ea. The configuration
at 0cbb2ea defaulted both flags off and forced them off in release/production.
Home therefore selected `HomeScreen` (which can select `FirstTimeHomeScreen`).
Discover retained its shell but selected the legacy For You content and did not
open category experiences. The later 39cbcfc change enables both by default,
including release builds, and is present in merge cd5f4ac. Explicit false
dart-defines still select the fallback.

The exact executable, device and defines used by the founder were unavailable.
The source history establishes the flag behavior. It cannot establish which
binary was running on the founder's device. A stale build or explicit false
define would still explain legacy screens after the configuration change.

## Repair

No screen design or routing changes were needed. The current merge had committed
empty conflict markers in the imported saved-look details and Wardrobe screen
files. Removing those empty blocks restored compilation without changing widget
behavior. Added a shell regression test for default Home, Discover For You and
return navigation.

## Validation

- Focused Home, Discover and configuration suites passed 27 tests.
- Default shell regression test passed.
- Flutter web build with `--no-pub` succeeded.
- Full `flutter analyze --no-pub` failed with 482 issues, primarily committed
  conflict markers in unrelated test files. Those test resolutions and backend
  conflict markers remain outstanding.
- Automatic approval review denied browser access to the local build because
  the external browser connector could expose private application data.
  No screenshots were captured. No browser access workaround was attempted.

Rebuild and relaunch the existing app from `lib/main.dart` without
`FANSIVIBE_HOME_2=false` or `FANSIVIBE_DISCOVER_CATEGORIES=false`. Check the
device's actual launch configuration and build version if the legacy UI persists.
