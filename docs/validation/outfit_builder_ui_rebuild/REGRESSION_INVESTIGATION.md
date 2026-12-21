# Flutter regression investigation

Baseline is commit `3ca4482` from `git archive HEAD`. Both runs use the working-tree lockfile, offline packages, Flutter SDK and concurrency 4. Each ran in its own temporary directory. The current run includes all working-tree code. The original 88-failure run used expanded output and a different temporary directory; its screenshot test could not create `../../docs`.

## Results

The original run reported 2,552 passed, 88 failed and 4 skipped. The two
machine-readable reruns reported:

| Source | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| HEAD `3ca4482` | 2,554 | 85 | 4 |
| Working tree | 2,555 | 85 | 4 |

All 85 failing names also failed on HEAD. 84 diagnostic headers matched
verbatim after checkout-path normalization. The remaining integration setup
error differed only in the temporary checkout path. No Outfit Builder
regressions were found in this comparison. The working tree has one additional
passing candidate-serialization test.

The original 88 include three screenshot writers that could not create
`../../docs`. All three passed when the temporary checkout had a writable
documentation directory. Two further manifest tests passed on both versions
after copying the required manifest into the temporary checkout. The
Flutter-to-FastAPI setup failure also came from the incomplete temporary
checkout. With the backend, CatVTON fixture and a fresh isolated PostgreSQL
database available, the integration test passed 3/3. This leaves 82 original
failures shared with HEAD after those fixture corrections. The full suite was
not rerun with all fixtures restored. Both JSON streams reached their final
`done` event. The baseline shell reported exit 143 after the done event. The
current run exited 1 as expected for a failing suite.

## Causes and scope

- Home and Discover tests expect older screen types or labels. The default
  routes now select the adaptive experiences. Examples include
  `FirstTimeHomeScreen`, `HomeScreen` and `EstablishedUserForYouFeed`.
  The exact missing widgets and state assertions are listed below.
- Profile tests have duplicate text matches and nine golden comparisons
  differ from their stored images. These failures reproduce on HEAD.
  The golden differences do not establish which rendering is approved.
- Hair/face scan and camera tests report missing controls or empty finders.
  Several throw `Bad state: No element`. They reproduce on HEAD. The
  underlying UI or test setup needs separate review.
- Wardrobe extraction tests expect preview or candidate state that is
  absent in the test run. Other failures include missing Discover content
  and state assertions. The matching diagnostics below establish baseline
  parity. Their product behavior has not been independently accepted.
- The two AS08 manifest failures and the integration setup failure are
  temporary-checkout fixture issues resolved by the targeted reruns above.

## Analyzer diagnostics

All four diagnostics are identical on HEAD and in the working tree.
No Outfit Builder diagnostic was found. No unrelated module was changed.

- Info, `lib/features/wardrobe/data/garment_client.dart:390:7`,
  `curly_braces_in_flow_control_structures` — Statements in an if should be enclosed in a block.
- Warning, `lib/features/wardrobe/presentation/widgets/wardrobe_widgets.dart:195:10`,
  `unused_element` — The declaration '_buildGlassmorphicButton' isn't referenced.
- Info, `test/wardrobe_d2_test.dart:507:13`,
  `prefer_interpolation_to_compose_strings` — Use interpolation to compose strings and values.
- Info, `test/wardrobe_d2_test.dart:578:13`,
  `prefer_interpolation_to_compose_strings` — Use interpolation to compose strings and values.

## Original failures absent from the rerun

All three passed in both temporary checkouts after providing a writable
documentation directory.

- `as06_screenshots_test.dart` — capture AS06 Beard and Grooming Advisor screenshots.
  `PathAccessException: Creation failed, path = '../../docs' (OS Error: Permission denied, errno = 13)`.
- `hairstyle_as05_r2_test.dart` — AS05-R2 Hair Profile Visual Assets & Functional Verification Capture complete Screen 4 screenshots (Light & Dark).
  The same `PathAccessException`.
- `outfit_builder_reference_ui_test.dart` — Render 390x844 visual screenshots for all 3 screens.
  The same `PathAccessException`.

## Live handoff and visual evidence

The instrumented temporary web build generated three real candidates from a
test account's persisted wardrobe. Selecting Look 2 and opening Try On passed
four IDs in the same order as candidate 2, the matching title and source
`outfit`. The comparison ran in the browser process without logging IDs.
No production source was instrumented. Returning from Try On retained the
second selected look. [Return screenshot](live_returned_look_390x844.png).

[Build an Outfit](live_build_outfit_390x844.png) ·
[Generation](screen2_finding_combinations_390x844.png) ·
[Real results](live_selected_look_390x844.png) ·
[Try On](live_tryon_handoff_390x844.png)

The documented three-screen design retains the heading, preference grid,
wardrobe banner, circular generation composition and result selector. The
generation screen now uses one honest loading indicator in place of the
historical three-stage stepper. Actual images and the number of garments
depend on the wardrobe. The live shell also includes bottom navigation.
The tracked screen-one reference is a widget capture. A separate approved
three-screen source image was not supplied for pixel comparison.

## Failures by feature and symptom

### as08_beard_grooming_intelligence_test.dart

#### AS08 Asset & Manifest Verification AS08 asset manifest JSON matches all 35 local assets

Also fails on baseline · Assertion mismatch

```text
Expected: true
  Actual: <false>

package:matcher                                        expect
package:flutter_test/src/widget_tester.dart 473:18     expect
test/as08_beard_grooming_intelligence_test.dart 143:7  main.<fn>.<fn>

```

### as08_r2_corrections_test.dart

#### AS08-R2 Asset manifest, rights & attribution manifest matches all 35 files, registry entries, and rights fields

Also fails on baseline · Assertion mismatch

```text
Expected: true
  Actual: <false>

package:matcher                                     expect
package:flutter_test/src/widget_tester.dart 473:18  expect
test/as08_r2_corrections_test.dart 349:9            main.<fn>.<fn>

```

### auth_data_boundary_test.dart

#### DISCOVER boundary (auth=false + stale local data) no personalized For You; trending path intact

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "EXPLORE TRENDING LOOKS →": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/auth_data_boundary_test.dart:165:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/auth_data_boundary_test.dart line 165
The test description was:
  no personalized For You; trending path intact
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### HOME boundary (auth=false + stale local data) no personal score, no name, New User Home only

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "FirstTimeHomeScreen": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/auth_data_boundary_test.dart:139:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/auth_data_boundary_test.dart line 139
The test description was:
  no personal score, no name, New User Home only
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### opposite: authenticated experience intact name, For You, and account profile work

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Welcome back, Shivu": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/auth_data_boundary_test.dart:194:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/auth_data_boundary_test.dart line 194
The test description was:
  name, For You, and account profile work
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### sign-out to guest regression across all three Shivu in, out, guest everywhere, Shivu back

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Welcome back, Shivu": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/auth_data_boundary_test.dart:252:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/auth_data_boundary_test.dart line 252
The test description was:
  Shivu in, out, guest everywhere, Shivu back
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### body_appearance_dialog_test.dart

#### drops a late upload response after the account changes

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown running a test:
The finder "Found 0 widgets with text "Analyze photo": []" (used in a call to "tap()") could not
find any matching widgets.

When the exception was thrown, this was the stack:
#0      WidgetController._getElementPoint (package:flutter_test/src/controller.dart:2009:7)
#1      WidgetController.getCenter (package:flutter_test/src/controller.dart:1861:12)
#2      WidgetController.tap (package:flutter_test/src/controller.dart:1041:7)
#3      main.<anonymous closure> (test/body_appearance_dialog_test.dart:142:18)
<asynchronous suspension>
#4      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#5      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  drops a late upload response after the account changes
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### previews and replaces a chosen image, then shows a partial estimate

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "Image": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure> (test/body_appearance_dialog_test.dart:83:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/body_appearance_dialog_test.dart line 83
The test description was:
  previews and replaces a chosen image, then shows a partial estimate
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### retries a failed run and shows insufficient evidence

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown running a test:
The finder "Found 0 widgets with text "Analyze photo": []" (used in a call to "tap()") could not
find any matching widgets.

When the exception was thrown, this was the stack:
#0      WidgetController._getElementPoint (package:flutter_test/src/controller.dart:2009:7)
#1      WidgetController.getCenter (package:flutter_test/src/controller.dart:1861:12)
#2      WidgetController.tap (package:flutter_test/src/controller.dart:1041:7)
#3      main.<anonymous closure> (test/body_appearance_dialog_test.dart:116:18)
<asynchronous suspension>
#4      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#5      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  retries a failed run and shows insufficient evidence
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### camera_lifecycle_test.dart

#### FaceScanScreen Camera Lifecycle Analyze releases camera before navigating to processing

Also fails on baseline · Other exception

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following StateError was thrown running a test:
Bad state: No element

When the exception was thrown, this was the stack:
#0      Iterable.single (dart:core/iterable.dart:694:25)
#1      WidgetController.element (package:flutter_test/src/controller.dart:864:30)
#2      WidgetController.ensureVisible (package:flutter_test/src/controller.dart:2301:32)
#3      _tapVisible (test/camera_lifecycle_test.dart:32:16)
#4      main.<anonymous closure>.<anonymous closure> (test/camera_lifecycle_test.dart:236:13)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  Analyze releases camera before navigating to processing
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### FaceScanScreen Camera Lifecycle Completing all 3 angles releases camera controller immediately

Also fails on baseline · Other exception

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following StateError was thrown running a test:
Bad state: No element

When the exception was thrown, this was the stack:
#0      Iterable.single (dart:core/iterable.dart:694:25)
#1      WidgetController.element (package:flutter_test/src/controller.dart:864:30)
#2      WidgetController.ensureVisible (package:flutter_test/src/controller.dart:2301:32)
#3      _tapVisible (test/camera_lifecycle_test.dart:32:16)
#4      main.<anonymous closure>.<anonymous closure> (test/camera_lifecycle_test.dart:192:13)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  Completing all 3 angles releases camera controller immediately
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### digital_wardrobe_e2e_test.dart

#### Stage C & D: Wardrobe Extraction & Candidate Selection UI user can edit candidate metadata before persisting

Also fails on baseline · Assertion mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: <1>
  Actual: <0>

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/digital_wardrobe_e2e_test.dart:475:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/digital_wardrobe_e2e_test.dart line 475
The test description was:
  user can edit candidate metadata before persisting
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### Stage C & D: Wardrobe Extraction & Candidate Selection UI user can select/deselect candidates and confirm saving only selected items

Also fails on baseline · Assertion mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: <1>
  Actual: <0>

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/digital_wardrobe_e2e_test.dart:400:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/digital_wardrobe_e2e_test.dart line 400
The test description was:
  user can select/deselect candidates and confirm saving only selected items
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### discover_editorial_flow_test.dart

#### DiscoverScreen Final New-User Flow Tests TEST 3 & 4: Tap For You switches to ForYou.jpg experience

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextContainingWidgetFinder:<Found 0 widgets with text containing Your personal: []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_editorial_flow_test.dart:121:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_editorial_flow_test.dart line 121
The test description was:
  TEST 3 & 4: Tap For You switches to ForYou.jpg experience
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen Final New-User Flow Tests TEST 5: Tap EXPLORE TRENDING LOOKS returns to Trending tab

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextContainingWidgetFinder:<Found 0 widgets with text containing Your personal: []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_editorial_flow_test.dart:155:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_editorial_flow_test.dart line 155
The test description was:
  TEST 5: Tap EXPLORE TRENDING LOOKS returns to Trending tab
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen Final New-User Flow Tests TEST 6: Tap Trending tab returns from For You to Trending

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextContainingWidgetFinder:<Found 0 widgets with text containing Your personal: []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_editorial_flow_test.dart:179:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_editorial_flow_test.dart line 179
The test description was:
  TEST 6: Tap Trending tab returns from For You to Trending
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### discover_established_user_for_you_test.dart

#### DiscoverScreen Established-User For You Feed Tests TEST 10: Smooth switching between Trending and For You tabs

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "EstablishedUserForYouFeed": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_established_user_for_you_test.dart:351:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_established_user_for_you_test.dart line 351
The test description was:
  TEST 10: Smooth switching between Trending and For You tabs
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen Established-User For You Feed Tests TEST 1: Established user switches to For You and sees PERSONAL EDIT header

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "EstablishedUserForYouFeed": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_established_user_for_you_test.dart:67:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_established_user_for_you_test.dart line 67
The test description was:
  TEST 1: Established user switches to For You and sees PERSONAL EDIT header
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen Established-User For You Feed Tests TEST 2: Personalized Hero Product renders with 65% image, editorial label, and expandable reasoning

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "PersonalizedHeroProductCard": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_established_user_for_you_test.dart:89:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_established_user_for_you_test.dart line 89
The test description was:
  TEST 2: Personalized Hero Product renders with 65% image, editorial label, and expandable
  reasoning
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen Established-User For You Feed Tests TEST 3: Curated For You Summary card describes a catalog feed and opens the ranking explanation

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "CuratedForYouSummaryCard": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_established_user_for_you_test.dart:144:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_established_user_for_you_test.dart line 144
The test description was:
  TEST 3: Curated For You Summary card describes a catalog feed and opens the ranking explanation
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen Established-User For You Feed Tests TEST 4: Wardrobe Match section renders 3 paired items and BUILD THIS LOOK CTA

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "WardrobeMatchCard": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_established_user_for_you_test.dart:174:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_established_user_for_you_test.dart line 174
The test description was:
  TEST 4: Wardrobe Match section renders 3 paired items and BUILD THIS LOOK CTA
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen Established-User For You Feed Tests TEST 5: Product Category Filter Chips are interactive

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "ProductFilterChipsRow": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_established_user_for_you_test.dart:204:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_established_user_for_you_test.dart line 204
The test description was:
  TEST 5: Product Category Filter Chips are interactive
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen Established-User For You Feed Tests TEST 6: Because You Like section displays 2-column mathematical grid with equal widths and shop actions

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "BecauseYouLikeSection": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_established_user_for_you_test.dart:230:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_established_user_for_you_test.dart line 230
The test description was:
  TEST 6: Because You Like section displays 2-column mathematical grid with equal widths and shop
  actions
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen Established-User For You Feed Tests TEST 7: Ensemble Curation renders head-to-toe look with total price and shop CTA

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "EnsembleCurationCard": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_established_user_for_you_test.dart:256:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_established_user_for_you_test.dart line 256
The test description was:
  TEST 7: Ensemble Curation renders head-to-toe look with total price and shop CTA
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen Established-User For You Feed Tests TEST 8: Trending in Your Style, Curated Collections, and Finishing Touches render correctly

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "TrendingInYourStyleSection": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_established_user_for_you_test.dart:281:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_established_user_for_you_test.dart line 281
The test description was:
  TEST 8: Trending in Your Style, Curated Collections, and Finishing Touches render correctly
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen Established-User For You Feed Tests TEST 9: Established user with empty wardrobe still sees established-user For You page

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "EstablishedUserForYouFeed": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/discover_established_user_for_you_test.dart:321:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/discover_established_user_for_you_test.dart line 321
The test description was:
  TEST 9: Established user with empty wardrobe still sees established-user For You page
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### discover_unified_widgets_test.dart

#### DISCOVERY-09D — Trending Screen Integrity and Mock Claim Removal 8. Existing category navigation and screen behavior remain correct

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown running a test:
The finder "Found 0 widgets with text "Clothing": []" (used in a call to "tap()") could not find any
matching widgets.

When the exception was thrown, this was the stack:
#0      WidgetController._getElementPoint (package:flutter_test/src/controller.dart:2009:7)
#1      WidgetController.getCenter (package:flutter_test/src/controller.dart:1861:12)
#2      WidgetController.tap (package:flutter_test/src/controller.dart:1041:7)
#3      main.<anonymous closure>.<anonymous closure> (test/discover_unified_widgets_test.dart:3189:22)
<asynchronous suspension>
#4      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#5      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  8. Existing category navigation and screen behavior remain correct
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### entry_screen_test.dart

#### guest daily look sign-in preserves an allow-listed return

Also fails on baseline · Other exception

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following StateError was thrown running a test:
Bad state: No element

When the exception was thrown, this was the stack:
#0      Iterable.single (dart:core/iterable.dart:694:25)
#1      WidgetController.element (package:flutter_test/src/controller.dart:864:30)
#2      WidgetController.ensureVisible (package:flutter_test/src/controller.dart:2301:32)
#3      tapLabel (test/entry_screen_test.dart:40:16)
#4      main.<anonymous closure> (test/entry_screen_test.dart:142:11)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  guest daily look sign-in preserves an allow-listed return
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### new user explores directly and returns to curated Home

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "HomeScreen": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure> (test/entry_screen_test.dart:86:5)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/entry_screen_test.dart line 86
The test description was:
  new user explores directly and returns to curated Home
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### photo preview opens directly and can be skipped

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "HomeScreen": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure> (test/entry_screen_test.dart:111:5)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/entry_screen_test.dart line 111
The test description was:
  photo preview opens directly and can be skipped
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### first_time_home_route_decision_test.dart

#### HomeScreen Production Route Decision Tests ISOLATION: Unreachable backend + device residue resolves neutral error, never Old from leftovers

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Couldn't load your Home. Please check your
connection.": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/first_time_home_route_decision_test.dart:124:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/first_time_home_route_decision_test.dart line 124
The test description was:
  ISOLATION: Unreachable backend + device residue resolves neutral error, never Old from leftovers
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### HomeScreen Production Route Decision Tests REAL FIRST-TIME HOME ROUTE: Newly registered authenticated user renders FirstTimeHomeScreen

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "FirstTimeHomeScreen": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/first_time_home_route_decision_test.dart:53:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/first_time_home_route_decision_test.dart line 53
The test description was:
  REAL FIRST-TIME HOME ROUTE: Newly registered authenticated user renders FirstTimeHomeScreen
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### HomeScreen Production Route Decision Tests REAL FIRST-TIME ROUTE: Subsequent visits before adding wardrobe/scans still render FirstTimeHomeScreen

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "FirstTimeHomeScreen": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/first_time_home_route_decision_test.dart:102:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/first_time_home_route_decision_test.dart line 102
The test description was:
  REAL FIRST-TIME ROUTE: Subsequent visits before adding wardrobe/scans still render
  FirstTimeHomeScreen
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### HomeScreen Production Route Decision Tests REAL NEW-USER ROUTE: Guest exploring with vibe renders the single New User Home (FirstTimeHomeScreen)

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "FirstTimeHomeScreen": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/first_time_home_route_decision_test.dart:80:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/first_time_home_route_decision_test.dart line 80
The test description was:
  REAL NEW-USER ROUTE: Guest exploring with vibe renders the single New User Home
  (FirstTimeHomeScreen)
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### HomeScreen Production Route Decision Tests RETURNING LOGIN with live history renders established HomeScreen

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "HomeScreen": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/first_time_home_route_decision_test.dart:149:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/first_time_home_route_decision_test.dart line 149
The test description was:
  RETURNING LOGIN with live history renders established HomeScreen
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### HomeScreen Production Route Decision Tests is_login WITHOUT history resolves New User Home (data-empty login)

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "FirstTimeHomeScreen": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/first_time_home_route_decision_test.dart:173:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/first_time_home_route_decision_test.dart line 173
The test description was:
  is_login WITHOUT history resolves New User Home (data-empty login)
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### flutter_to_fastapi_integration_test.dart

#### (setUpAll)

Also fails on baseline · Other exception

```text
Bad state: Unable to locate repository root containing backend/ from /tmp/fansivibe-regression-current/newproject/flutter_application_1
test/flutter_to_fastapi_integration_test.dart 47:5    main.resolveRepoRoot
test/flutter_to_fastapi_integration_test.dart 112:22  main.<fn>

```

### for_you_test.dart

#### DiscoverScreen For You tab failure renders error state, never mock rows

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Looks unavailable": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/for_you_test.dart:388:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/for_you_test.dart line 388
The test description was:
  failure renders error state, never mock rows
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen For You tab load more appends without duplicating ids

Also fails on baseline · Other exception

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following StateError was thrown running a test:
Bad state: No element

When the exception was thrown, this was the stack:
#0      Iterable.single (dart:core/iterable.dart:694:25)
#1      WidgetController.element (package:flutter_test/src/controller.dart:864:30)
#2      WidgetController.dragUntilVisible.<anonymous closure> (package:flutter_test/src/controller.dart:2394:38)
<asynchronous suspension>
#3      TestAsyncUtils.guard.<anonymous closure> (package:flutter_test/src/test_async_utils.dart:130:27)
<asynchronous suspension>
#4      WidgetController.scrollUntilVisible.<anonymous closure> (package:flutter_test/src/controller.dart:2351:7)
<asynchronous suspension>
#5      TestAsyncUtils.guard.<anonymous closure> (package:flutter_test/src/test_async_utils.dart:130:27)
<asynchronous suspension>
#6      main.<anonymous closure>.<anonymous closure> (test/for_you_test.dart:367:7)
<asynchronous suspension>
#7      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#8      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  load more appends without duplicating ids
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen For You tab personalized=false renders honest cold-start copy

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextContainingWidgetFinder:<Found 0 widgets with text containing save looks you love: []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/for_you_test.dart:329:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/for_you_test.dart line 329
The test description was:
  personalized=false renders honest cold-start copy
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen For You tab personalized=true renders honest For You copy

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextContainingWidgetFinder:<Found 0 widgets with text containing based on looks you’ve
saved: []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/for_you_test.dart:304:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/for_you_test.dart line 304
The test description was:
  personalized=true renders honest For You copy
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### DiscoverScreen For You tab tab switch fetches for-you once with null cursor

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Textured Quiff": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/for_you_test.dart:286:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/for_you_test.dart line 286
The test description was:
  tab switch fetches for-you once with null cursor
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### hairstyle_scan_screen_test.dart

#### FaceScanScreen guided multi-angle capture Take Photo never opens the gallery picker

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown running a test:
The finder "Found 0 widgets with text "Take Photo": []" (used in a call to "tap()") could not find
any matching widgets.

When the exception was thrown, this was the stack:
#0      WidgetController._getElementPoint (package:flutter_test/src/controller.dart:2009:7)
#1      WidgetController.getCenter (package:flutter_test/src/controller.dart:1861:12)
#2      WidgetController.tap (package:flutter_test/src/controller.dart:1041:7)
#3      main.<anonymous closure>.<anonymous closure> (test/hairstyle_scan_screen_test.dart:139:20)
<asynchronous suspension>
#4      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#5      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  Take Photo never opens the gallery picker
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### FaceScanScreen guided multi-angle capture camera capture advances Front -> Left -> Right automatically without lifecycle interaction

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Front — face the camera straight on": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/hairstyle_scan_screen_test.dart:346:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/hairstyle_scan_screen_test.dart line 346
The test description was:
  camera capture advances Front -> Left -> Right automatically without lifecycle interaction
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### FaceScanScreen guided multi-angle capture camera switch toggles between back camera and front camera

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Switch to Back Camera": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/hairstyle_scan_screen_test.dart:419:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/hairstyle_scan_screen_test.dart line 419
The test description was:
  camera switch toggles between back camera and front camera
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### FaceScanScreen guided multi-angle capture completed consented scan hands all three angles over

Also fails on baseline · Other exception

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following StateError was thrown running a test:
Bad state: No element

When the exception was thrown, this was the stack:
#0      Iterable.single (dart:core/iterable.dart:694:25)
#1      WidgetController.element (package:flutter_test/src/controller.dart:864:30)
#2      WidgetController.dragUntilVisible.<anonymous closure> (package:flutter_test/src/controller.dart:2394:38)
<asynchronous suspension>
#3      TestAsyncUtils.guard.<anonymous closure> (package:flutter_test/src/test_async_utils.dart:130:27)
<asynchronous suspension>
#4      WidgetController.scrollUntilVisible.<anonymous closure> (package:flutter_test/src/controller.dart:2351:7)
<asynchronous suspension>
#5      TestAsyncUtils.guard.<anonymous closure> (package:flutter_test/src/test_async_utils.dart:130:27)
<asynchronous suspension>
#6      _captureCurrentAngle (test/hairstyle_scan_screen_test.dart:86:3)
<asynchronous suspension>
#7      main.<anonymous closure>.<anonymous closure> (test/hairstyle_scan_screen_test.dart:244:9)
<asynchronous suspension>
#8      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#9      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  completed consented scan hands all three angles over
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### FaceScanScreen guided multi-angle capture empty camera capture is rejected honestly and capture state does not get stuck

Also fails on baseline · Other exception

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following StateError was thrown running a test:
Bad state: No element

When the exception was thrown, this was the stack:
#0      Iterable.single (dart:core/iterable.dart:694:25)
#1      WidgetController.element (package:flutter_test/src/controller.dart:864:30)
#2      WidgetController.ensureVisible (package:flutter_test/src/controller.dart:2301:32)
#3      _tapVisible (test/hairstyle_scan_screen_test.dart:27:16)
#4      main.<anonymous closure>.<anonymous closure> (test/hairstyle_scan_screen_test.dart:389:15)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  empty camera capture is rejected honestly and capture state does not get stuck
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### FaceScanScreen guided multi-angle capture empty gallery image is rejected honestly and not counted

Also fails on baseline · Other exception

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following StateError was thrown running a test:
Bad state: No element

When the exception was thrown, this was the stack:
#0      Iterable.single (dart:core/iterable.dart:694:25)
#1      WidgetController.element (package:flutter_test/src/controller.dart:864:30)
#2      WidgetController.ensureVisible (package:flutter_test/src/controller.dart:2301:32)
#3      _tapVisible (test/hairstyle_scan_screen_test.dart:27:16)
#4      main.<anonymous closure>.<anonymous closure> (test/hairstyle_scan_screen_test.dart:312:13)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  empty gallery image is rejected honestly and not counted
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### FaceScanScreen guided multi-angle capture gallery capture confirms step by step with retake

Also fails on baseline · Other exception

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following StateError was thrown running a test:
Bad state: No element

When the exception was thrown, this was the stack:
#0      Iterable.single (dart:core/iterable.dart:694:25)
#1      WidgetController.element (package:flutter_test/src/controller.dart:864:30)
#2      WidgetController.dragUntilVisible.<anonymous closure> (package:flutter_test/src/controller.dart:2394:38)
<asynchronous suspension>
#3      TestAsyncUtils.guard.<anonymous closure> (package:flutter_test/src/test_async_utils.dart:130:27)
<asynchronous suspension>
#4      WidgetController.scrollUntilVisible.<anonymous closure> (package:flutter_test/src/controller.dart:2351:7)
<asynchronous suspension>
#5      TestAsyncUtils.guard.<anonymous closure> (package:flutter_test/src/test_async_utils.dart:130:27)
<asynchronous suspension>
#6      _captureCurrentAngle (test/hairstyle_scan_screen_test.dart:86:3)
<asynchronous suspension>
#7      main.<anonymous closure>.<anonymous closure> (test/hairstyle_scan_screen_test.dart:165:7)
<asynchronous suspension>
#8      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#9      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  gallery capture confirms step by step with retake
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### FaceScanScreen guided multi-angle capture incomplete scan cannot submit even with consent

Also fails on baseline · Other exception

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following StateError was thrown running a test:
Bad state: No element

When the exception was thrown, this was the stack:
#0      Iterable.single (dart:core/iterable.dart:694:25)
#1      WidgetController.element (package:flutter_test/src/controller.dart:864:30)
#2      WidgetController.dragUntilVisible.<anonymous closure> (package:flutter_test/src/controller.dart:2394:38)
<asynchronous suspension>
#3      TestAsyncUtils.guard.<anonymous closure> (package:flutter_test/src/test_async_utils.dart:130:27)
<asynchronous suspension>
#4      WidgetController.scrollUntilVisible.<anonymous closure> (package:flutter_test/src/controller.dart:2351:7)
<asynchronous suspension>
#5      TestAsyncUtils.guard.<anonymous closure> (package:flutter_test/src/test_async_utils.dart:130:27)
<asynchronous suspension>
#6      _captureCurrentAngle (test/hairstyle_scan_screen_test.dart:86:3)
<asynchronous suspension>
#7      main.<anonymous closure>.<anonymous closure> (test/hairstyle_scan_screen_test.dart:211:7)
<asynchronous suspension>
#8      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#9      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  incomplete scan cannot submit even with consent
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### FaceScanScreen guided multi-angle capture renders face preview placeholder

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "FacePreviewPlaceholder": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/hairstyle_scan_screen_test.dart:284:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/hairstyle_scan_screen_test.dart line 284
The test description was:
  renders face preview placeholder
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### FaceScanScreen guided multi-angle capture renders stepper, guidance, actions, and consent

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Front": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/hairstyle_scan_screen_test.dart:104:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/hairstyle_scan_screen_test.dart line 104
The test description was:
  renders stepper, guidance, actions, and consent
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### home_screen_test.dart

#### HomeScreen Widget Tests HomeScreen uses correct theme colors

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TypeWidgetFinder:<Found 0 widgets with type "HomeScreen": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/home_screen_test.dart:476:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/home_screen_test.dart line 476
The test description was:
  HomeScreen uses correct theme colors
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### HomeScreen Widget Tests Quick action cards navigate to respective screens

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown running a test:
The finder "Found 0 widgets with type "SingleChildScrollView": []" (used in a call to "drag()")
could not find any matching widgets.

When the exception was thrown, this was the stack:
#0      WidgetController._getElementPoint (package:flutter_test/src/controller.dart:2009:7)
#1      WidgetController.getCenter (package:flutter_test/src/controller.dart:1861:12)
#2      WidgetController.drag (package:flutter_test/src/controller.dart:1537:7)
#3      WidgetController.dragUntilVisible.<anonymous closure> (package:flutter_test/src/controller.dart:2388:17)
#6      TestAsyncUtils.guard (package:flutter_test/src/test_async_utils.dart:74:41)
#7      WidgetController.dragUntilVisible (package:flutter_test/src/controller.dart:2381:27)
#8      main.<anonymous closure>.<anonymous closure> (test/home_screen_test.dart:525:20)
<asynchronous suspension>
#9      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#10     TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided 3 frames from dart:async and package:stack_trace)

The test description was:
  Quick action cards navigate to respective screens
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### HomeScreen Widget Tests renders Quick Actions section

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Build an Outfit": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/home_screen_test.dart:363:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/home_screen_test.dart line 363
The test description was:
  renders Quick Actions section
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### HomeScreen Widget Tests renders backend Style Score slot without mock values

Also fails on baseline · Other exception

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following StateError was thrown running a test:
Bad state: Too many elements

When the exception was thrown, this was the stack:
#0      Iterable.single (dart:core/iterable.dart:696:24)
#1      WidgetController.widget (package:flutter_test/src/controller.dart:804:30)
#2      WidgetController.scrollUntilVisible.<anonymous closure> (package:flutter_test/src/controller.dart:2341:15)
#5      TestAsyncUtils.guard (package:flutter_test/src/test_async_utils.dart:74:41)
#6      WidgetController.scrollUntilVisible (package:flutter_test/src/controller.dart:2339:27)
#7      main.<anonymous closure>.<anonymous closure> (test/home_screen_test.dart:336:20)
<asynchronous suspension>
#8      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#9      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided 3 frames from dart:async and package:stack_trace)

The test description was:
  renders backend Style Score slot without mock values
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### HomeScreen Widget Tests renders backend Style Streak slot without mock values

Also fails on baseline · Other exception

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following StateError was thrown running a test:
Bad state: Too many elements

When the exception was thrown, this was the stack:
#0      Iterable.single (dart:core/iterable.dart:696:24)
#1      WidgetController.widget (package:flutter_test/src/controller.dart:804:30)
#2      WidgetController.scrollUntilVisible.<anonymous closure> (package:flutter_test/src/controller.dart:2341:15)
#5      TestAsyncUtils.guard (package:flutter_test/src/test_async_utils.dart:74:41)
#6      WidgetController.scrollUntilVisible (package:flutter_test/src/controller.dart:2339:27)
#7      main.<anonymous closure>.<anonymous closure> (test/home_screen_test.dart:378:20)
<asynchronous suspension>
#8      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#9      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided 3 frames from dart:async and package:stack_trace)

The test description was:
  renders backend Style Streak slot without mock values
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### HomeScreen Widget Tests renders greeting header truthfully without fabricated name

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Welcome back": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/home_screen_test.dart:264:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/home_screen_test.dart line 264
The test description was:
  renders greeting header truthfully without fabricated name
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### HomeScreen Widget Tests renders greeting header with real display name when available

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Welcome back, Taylor": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/home_screen_test.dart:277:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/home_screen_test.dart line 277
The test description was:
  renders greeting header with real display name when available
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### p5_1_garment_extraction_test.dart

#### P5.1 Complete Flutter Extraction User Journey extracts multiple garments, inspects crop & honest mask limitation, saves selected subset only

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextContainingWidgetFinder:<Found 0 widgets with text containing Extracted via
bounding-box crop: []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/p5_1_garment_extraction_test.dart:472:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/p5_1_garment_extraction_test.dart line 472
The test description was:
  extracts multiple garments, inspects crop & honest mask limitation, saves selected subset only
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### P5.1B Complete Journey, Error Matrix & Edge Cases crop unavailable falls back gracefully and allows inspect & save without crash

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextContainingWidgetFinder:<Found 0 widgets with text containing Crop preview
unavailable: []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/p5_1_garment_extraction_test.dart:1702:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/p5_1_garment_extraction_test.dart line 1702
The test description was:
  crop unavailable falls back gracefully and allows inspect & save without crash
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### P5.1B Complete Journey, Error Matrix & Edge Cases guest mode extracts via ephemeral endpoint and saves multiple items locally with unique IDs

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly 2 matching candidates
  Actual: _TextWidgetFinder:<Found 0 widgets with text "No mask (photo ref)": []>
   Which: means none were found but some were expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/p5_1_garment_extraction_test.dart:1572:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/p5_1_garment_extraction_test.dart line 1572
The test description was:
  guest mode extracts via ephemeral endpoint and saves multiple items locally with unique IDs
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### profile_established_user_test.dart

#### Established User Profile Redesign Tests 1. Renders established user sections with honest backend data

Also fails on baseline · Assertion mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 2 widgets with text "FANSIVIBE": [
            Text("FANSIVIBE", inherit: true, color: Color(alpha: 1.0000, red: 0.1255, green: 0.2784,
blue: 0.2078, colorSpace: ColorSpace.sRGB), family: Inter, size: 12.0, weight: 700, letterSpacing:
3.4, overflow: ellipsis, maxLines: 1, dependencies: [DefaultSelectionStyle, DefaultTextStyle,
MediaQuery]),
            Text("FANSIVIBE", inherit: true, color: Color(alpha: 1.0000, red: 0.8980, green: 0.8863,
blue: 0.8824, colorSpace: ColorSpace.sRGB), family: Inter, size: 12.5, weight: 700, letterSpacing:
3.4, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
          ]>
   Which: is too many

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/profile_established_user_test.dart:201:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/profile_established_user_test.dart line 201
The test description was:
  1. Renders established user sections with honest backend data
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### Established User Profile Redesign Tests 2. Dynamic user name and handle propagate correctly

Also fails on baseline · Assertion mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 2 widgets with text "@elenarostova": [
            Text("@elenarostova", inherit: true, color: Color(alpha: 1.0000, red: 0.3255, green:
0.3647, blue: 0.3216, colorSpace: ColorSpace.sRGB), family: Inter, size: 14.0, weight: 400, height:
1.4x, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("@elenarostova", inherit: true, color: Color(alpha: 1.0000, red: 0.8118, green:
0.7725, blue: 0.7020, colorSpace: ColorSpace.sRGB), family: Inter, size: 12.5, weight: 500,
letterSpacing: 0.6, textAlign: center, dependencies: [DefaultSelectionStyle, DefaultTextStyle,
MediaQuery]),
          ]>
   Which: is too many

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/profile_established_user_test.dart:316:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/profile_established_user_test.dart line 316
The test description was:
  2. Dynamic user name and handle propagate correctly
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### profile_landing_golden_test.dart

#### Face Intelligence reference capture

Also fails on baseline · Golden mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown while running async test code:
Golden "goldens/face-intelligence-390.png": Pixel test failed, 7.93%, 68072px diff detected.
Failure feedback can be found at
test/failures

When the exception was thrown, this was the stack:
#0      LocalFileComparator.compare (package:flutter_test/src/_goldens_io.dart:108:5)
<asynchronous suspension>
#1      MatchesGoldenFile.matchAsync.<anonymous closure> (package:flutter_test/src/_matchers_io.dart:124:32)
<asynchronous suspension>
<asynchronous suspension>
#3      _expect.<anonymous closure> (package:matcher/src/expect/expect.dart:123:26)
<asynchronous suspension>
<asynchronous suspension>
#5      expectLater.<anonymous closure> (package:flutter_test/src/widget_tester.dart:508:19)
<asynchronous suspension>
#6      main.<anonymous closure> (test/profile_landing_golden_test.dart:78:5)
<asynchronous suspension>
#7      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#8      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided 3 frames from dart:async and package:stack_trace)

The exception was caught asynchronously.
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### Profile landing mobile viewport capture

Also fails on baseline · Golden mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown while running async test code:
Golden "goldens/profile-landing-390-mobile.png": Pixel test failed, 16.19%, 53283px diff detected.
Failure feedback can be found at
test/failures

When the exception was thrown, this was the stack:
#0      LocalFileComparator.compare (package:flutter_test/src/_goldens_io.dart:108:5)
<asynchronous suspension>
#1      MatchesGoldenFile.matchAsync.<anonymous closure> (package:flutter_test/src/_matchers_io.dart:124:32)
<asynchronous suspension>
<asynchronous suspension>
#3      _expect.<anonymous closure> (package:matcher/src/expect/expect.dart:123:26)
<asynchronous suspension>
<asynchronous suspension>
#5      expectLater.<anonymous closure> (package:flutter_test/src/widget_tester.dart:508:19)
<asynchronous suspension>
#6      main.<anonymous closure> (test/profile_landing_golden_test.dart:63:5)
<asynchronous suspension>
#7      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#8      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided 3 frames from dart:async and package:stack_trace)

The exception was caught asynchronously.
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### Profile landing reference capture

Also fails on baseline · Golden mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown while running async test code:
Golden "goldens/profile-landing-390.png": Pixel test failed, 7.98%, 74713px diff detected.
Failure feedback can be found at
test/failures

When the exception was thrown, this was the stack:
#0      LocalFileComparator.compare (package:flutter_test/src/_goldens_io.dart:108:5)
<asynchronous suspension>
#1      MatchesGoldenFile.matchAsync.<anonymous closure> (package:flutter_test/src/_matchers_io.dart:124:32)
<asynchronous suspension>
<asynchronous suspension>
#3      _expect.<anonymous closure> (package:matcher/src/expect/expect.dart:123:26)
<asynchronous suspension>
<asynchronous suspension>
#5      expectLater.<anonymous closure> (package:flutter_test/src/widget_tester.dart:508:19)
<asynchronous suspension>
#6      main.<anonymous closure> (test/profile_landing_golden_test.dart:48:5)
<asynchronous suspension>
#7      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#8      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided 3 frames from dart:async and package:stack_trace)

The exception was caught asynchronously.
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### Style DNA subpage reference capture

Also fails on baseline · Golden mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown while running async test code:
Golden "goldens/style-dna-390.png": Pixel test failed, 13.64%, 58524px diff detected.
Failure feedback can be found at
test/failures

When the exception was thrown, this was the stack:
#0      LocalFileComparator.compare (package:flutter_test/src/_goldens_io.dart:108:5)
<asynchronous suspension>
#1      MatchesGoldenFile.matchAsync.<anonymous closure> (package:flutter_test/src/_matchers_io.dart:124:32)
<asynchronous suspension>
<asynchronous suspension>
#3      _expect.<anonymous closure> (package:matcher/src/expect/expect.dart:123:26)
<asynchronous suspension>
<asynchronous suspension>
#5      expectLater.<anonymous closure> (package:flutter_test/src/widget_tester.dart:508:19)
<asynchronous suspension>
#6      main.<anonymous closure> (test/profile_landing_golden_test.dart:118:5)
<asynchronous suspension>
#7      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#8      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided 3 frames from dart:async and package:stack_trace)

The exception was caught asynchronously.
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### beard domain reference capture

Also fails on baseline · Golden mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown while running async test code:
Golden "goldens/style-domain-beard-390.png": Pixel test failed, 7.84%, 67226px diff detected.
Failure feedback can be found at
test/failures

When the exception was thrown, this was the stack:
#0      LocalFileComparator.compare (package:flutter_test/src/_goldens_io.dart:108:5)
<asynchronous suspension>
#1      MatchesGoldenFile.matchAsync.<anonymous closure> (package:flutter_test/src/_matchers_io.dart:124:32)
<asynchronous suspension>
<asynchronous suspension>
#3      _expect.<anonymous closure> (package:matcher/src/expect/expect.dart:123:26)
<asynchronous suspension>
<asynchronous suspension>
#5      expectLater.<anonymous closure> (package:flutter_test/src/widget_tester.dart:508:19)
<asynchronous suspension>
#6      main.<anonymous closure> (test/profile_landing_golden_test.dart:102:7)
<asynchronous suspension>
#7      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#8      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided 3 frames from dart:async and package:stack_trace)

The exception was caught asynchronously.
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### body domain reference capture

Also fails on baseline · Golden mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown while running async test code:
Golden "goldens/style-domain-body-390.png": Pixel test failed, 9.53%, 81750px diff detected.
Failure feedback can be found at
test/failures

When the exception was thrown, this was the stack:
#0      LocalFileComparator.compare (package:flutter_test/src/_goldens_io.dart:108:5)
<asynchronous suspension>
#1      MatchesGoldenFile.matchAsync.<anonymous closure> (package:flutter_test/src/_matchers_io.dart:124:32)
<asynchronous suspension>
<asynchronous suspension>
#3      _expect.<anonymous closure> (package:matcher/src/expect/expect.dart:123:26)
<asynchronous suspension>
<asynchronous suspension>
#5      expectLater.<anonymous closure> (package:flutter_test/src/widget_tester.dart:508:19)
<asynchronous suspension>
#6      main.<anonymous closure> (test/profile_landing_golden_test.dart:102:7)
<asynchronous suspension>
#7      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#8      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided 3 frames from dart:async and package:stack_trace)

The exception was caught asynchronously.
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### colour domain reference capture

Also fails on baseline · Golden mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown while running async test code:
Golden "goldens/style-domain-colour-390.png": Pixel test failed, 8.40%, 72044px diff detected.
Failure feedback can be found at
test/failures

When the exception was thrown, this was the stack:
#0      LocalFileComparator.compare (package:flutter_test/src/_goldens_io.dart:108:5)
<asynchronous suspension>
#1      MatchesGoldenFile.matchAsync.<anonymous closure> (package:flutter_test/src/_matchers_io.dart:124:32)
<asynchronous suspension>
<asynchronous suspension>
#3      _expect.<anonymous closure> (package:matcher/src/expect/expect.dart:123:26)
<asynchronous suspension>
<asynchronous suspension>
#5      expectLater.<anonymous closure> (package:flutter_test/src/widget_tester.dart:508:19)
<asynchronous suspension>
#6      main.<anonymous closure> (test/profile_landing_golden_test.dart:102:7)
<asynchronous suspension>
#7      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#8      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided 3 frames from dart:async and package:stack_trace)

The exception was caught asynchronously.
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### grooming domain reference capture

Also fails on baseline · Golden mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown while running async test code:
Golden "goldens/style-domain-grooming-390.png": Pixel test failed, 9.04%, 77543px diff detected.
Failure feedback can be found at
test/failures

When the exception was thrown, this was the stack:
#0      LocalFileComparator.compare (package:flutter_test/src/_goldens_io.dart:108:5)
<asynchronous suspension>
#1      MatchesGoldenFile.matchAsync.<anonymous closure> (package:flutter_test/src/_matchers_io.dart:124:32)
<asynchronous suspension>
<asynchronous suspension>
#3      _expect.<anonymous closure> (package:matcher/src/expect/expect.dart:123:26)
<asynchronous suspension>
<asynchronous suspension>
#5      expectLater.<anonymous closure> (package:flutter_test/src/widget_tester.dart:508:19)
<asynchronous suspension>
#6      main.<anonymous closure> (test/profile_landing_golden_test.dart:102:7)
<asynchronous suspension>
#7      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#8      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided 3 frames from dart:async and package:stack_trace)

The exception was caught asynchronously.
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### hair domain reference capture

Also fails on baseline · Golden mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown while running async test code:
Golden "goldens/style-domain-hair-390.png": Pixel test failed, 8.08%, 69301px diff detected.
Failure feedback can be found at
test/failures

When the exception was thrown, this was the stack:
#0      LocalFileComparator.compare (package:flutter_test/src/_goldens_io.dart:108:5)
<asynchronous suspension>
#1      MatchesGoldenFile.matchAsync.<anonymous closure> (package:flutter_test/src/_matchers_io.dart:124:32)
<asynchronous suspension>
<asynchronous suspension>
#3      _expect.<anonymous closure> (package:matcher/src/expect/expect.dart:123:26)
<asynchronous suspension>
<asynchronous suspension>
#5      expectLater.<anonymous closure> (package:flutter_test/src/widget_tester.dart:508:19)
<asynchronous suspension>
#6      main.<anonymous closure> (test/profile_landing_golden_test.dart:102:7)
<asynchronous suspension>
#7      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#8      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided 3 frames from dart:async and package:stack_trace)

The exception was caught asynchronously.
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### profile_screen_test.dart

#### ProfileScreen Backend Hydration Tests 17. ProfileScreen hydrates authoritative backend profile into Style DNA and Header

Also fails on baseline · Assertion mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly 2 matching candidates
  Actual: _TextWidgetFinder:<Found 3 widgets with text "Beatrice Portinari": [
            Text("Beatrice Portinari", inherit: true, color: Color(alpha: 1.0000, red: 0.1255,
green: 0.1490, blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Inter, size: 20.0, weight: 600,
height: 1.3x, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("Beatrice Portinari", inherit: true, color: Color(alpha: 1.0000, red: 0.1255,
green: 0.1490, blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Inter, size: 16.0, weight: 600,
height: 1.3x, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("Beatrice Portinari", inherit: true, color: Color(alpha: 1.0000, red: 0.1255,
green: 0.1490, blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Noto Serif, size: 27.0, weight:
400, letterSpacing: 0.3, textAlign: center, dependencies: [DefaultSelectionStyle, DefaultTextStyle,
MediaQuery]),
          ]>
   Which: is too many

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/profile_screen_test.dart:754:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/profile_screen_test.dart line 754
The test description was:
  17. ProfileScreen hydrates authoritative backend profile into Style DNA and Header
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### ProfileScreen Backend Hydration Tests 18. ProfileScreen shows retry banner on network failure and falls back to cache

Also fails on baseline · Assertion mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 2 widgets with text "Heart": [
            Text("Heart", inherit: true, color: Color(alpha: 1.0000, red: 0.3255, green: 0.3647,
blue: 0.3216, colorSpace: ColorSpace.sRGB), family: Inter, size: 14.0, weight: 400, height: 1.4x,
dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("Heart", inherit: true, color: Color(alpha: 1.0000, red: 0.1255, green: 0.1490,
blue: 0.1255, colorSpace: ColorSpace.sRGB), size: 12.5, weight: 500, overflow: ellipsis, maxLines:
1, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
          ]>
   Which: is too many

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/profile_screen_test.dart:1047:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/profile_screen_test.dart line 1047
The test description was:
  18. ProfileScreen shows retry banner on network failure and falls back to cache
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### ProfileScreen Redesign & Dynamic Behavior Tests 1. New-user Profile renders all reference sections

Also fails on baseline · Assertion mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly 2 matching candidates
  Actual: _TextWidgetFinder:<Found 3 widgets with text "Style Profile": [
            Text("Style Profile", inherit: true, color: Color(alpha: 1.0000, red: 0.1255, green:
0.1490, blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Inter, size: 20.0, weight: 600, height:
1.3x, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("Style Profile", inherit: true, color: Color(alpha: 1.0000, red: 0.1255, green:
0.1490, blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Inter, size: 16.0, weight: 600, height:
1.3x, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("Style Profile", inherit: true, color: Color(alpha: 1.0000, red: 0.1255, green:
0.1490, blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Noto Serif, size: 27.0, weight: 400,
letterSpacing: 0.3, textAlign: center, dependencies: [DefaultSelectionStyle, DefaultTextStyle,
MediaQuery]),
          ]>
   Which: is too many

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/profile_screen_test.dart:167:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/profile_screen_test.dart line 167
The test description was:
  1. New-user Profile renders all reference sections
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### ProfileScreen Redesign & Dynamic Behavior Tests 11. Saved Looks changes propagate reactively

Also fails on baseline · Assertion mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 4 widgets with text "No saved looks yet": [
            Text("No saved looks yet", inherit: true, color: Color(alpha: 1.0000, red: 0.3255,
green: 0.3647, blue: 0.3216, colorSpace: ColorSpace.sRGB), family: Inter, size: 10.5, weight: 400,
height: 1.4x, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("No saved looks yet", inherit: true, color: Color(alpha: 1.0000, red: 0.3255,
green: 0.3647, blue: 0.3216, colorSpace: ColorSpace.sRGB), family: Inter, size: 10.5, weight: 400,
height: 1.4x, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("No saved looks yet", inherit: true, color: Color(alpha: 1.0000, red: 0.3255,
green: 0.3647, blue: 0.3216, colorSpace: ColorSpace.sRGB), family: Inter, size: 10.5, weight: 400,
height: 1.4x, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("No saved looks yet", inherit: true, color: Color(alpha: 1.0000, red: 0.1255,
green: 0.1490, blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Noto Serif, size: 17.0, weight:
500, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
          ]>
   Which: is too many

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/profile_screen_test.dart:382:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/profile_screen_test.dart line 382
The test description was:
  11. Saved Looks changes propagate reactively
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### ProfileScreen Redesign & Dynamic Behavior Tests 12. Profile remains correct after navigation across tabs

Also fails on baseline · Assertion mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 2 widgets with text "Achievements": [
            Text("Achievements", inherit: true, color: Color(alpha: 1.0000, red: 0.1255, green:
0.1490, blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Inter, size: 14.0, weight: 700, height:
1.4x, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("Achievements", inherit: true, color: Color(alpha: 1.0000, red: 0.1255, green:
0.1490, blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Noto Serif, size: 18.0, weight: 500,
dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
          ]>
   Which: is too many

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/profile_screen_test.dart:428:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/profile_screen_test.dart line 428
The test description was:
  12. Profile remains correct after navigation across tabs
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### ProfileScreen Redesign & Dynamic Behavior Tests 14. Existing users with calibrated summary render real score

Also fails on baseline · Assertion mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly 2 matching candidates
  Actual: _TextWidgetFinder:<Found 3 widgets with text "Alexandre": [
            Text("Alexandre", inherit: true, color: Color(alpha: 1.0000, red: 0.1255, green: 0.1490,
blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Inter, size: 20.0, weight: 600, height: 1.3x,
dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("Alexandre", inherit: true, color: Color(alpha: 1.0000, red: 0.1255, green: 0.1490,
blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Inter, size: 16.0, weight: 600, height: 1.3x,
dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("Alexandre", inherit: true, color: Color(alpha: 1.0000, red: 0.1255, green: 0.1490,
blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Noto Serif, size: 27.0, weight: 400,
letterSpacing: 0.3, textAlign: center, dependencies: [DefaultSelectionStyle, DefaultTextStyle,
MediaQuery]),
          ]>
   Which: is too many

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/profile_screen_test.dart:474:9)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/profile_screen_test.dart line 474
The test description was:
  14. Existing users with calibrated summary render real score
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### ProfileScreen Redesign & Dynamic Behavior Tests 6. Empty Saved Looks state appears with curation CTA

Also fails on baseline · Assertion mismatch

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 4 widgets with text "No saved looks yet": [
            Text("No saved looks yet", inherit: true, color: Color(alpha: 1.0000, red: 0.3255,
green: 0.3647, blue: 0.3216, colorSpace: ColorSpace.sRGB), family: Inter, size: 10.5, weight: 400,
height: 1.4x, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("No saved looks yet", inherit: true, color: Color(alpha: 1.0000, red: 0.3255,
green: 0.3647, blue: 0.3216, colorSpace: ColorSpace.sRGB), family: Inter, size: 10.5, weight: 400,
height: 1.4x, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("No saved looks yet", inherit: true, color: Color(alpha: 1.0000, red: 0.3255,
green: 0.3647, blue: 0.3216, colorSpace: ColorSpace.sRGB), family: Inter, size: 10.5, weight: 400,
height: 1.4x, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
            Text("No saved looks yet", inherit: true, color: Color(alpha: 1.0000, red: 0.1255,
green: 0.1490, blue: 0.1255, colorSpace: ColorSpace.sRGB), family: Noto Serif, size: 17.0, weight:
500, dependencies: [DefaultSelectionStyle, DefaultTextStyle, MediaQuery]),
          ]>
   Which: is too many

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/profile_screen_test.dart:290:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/profile_screen_test.dart line 290
The test description was:
  6. Empty Saved Looks state appears with curation CTA
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### skin_body_editor_test.dart

#### a saved body estimate returns to the editor as accepted values

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following assertion was thrown running a test:
The finder "Found 0 widgets with text "Analyze photo": []" (used in a call to "tap()") could not
find any matching widgets.

When the exception was thrown, this was the stack:
#0      WidgetController._getElementPoint (package:flutter_test/src/controller.dart:2009:7)
#1      WidgetController.getCenter (package:flutter_test/src/controller.dart:1861:12)
#2      WidgetController.tap (package:flutter_test/src/controller.dart:1041:7)
#3      main.<anonymous closure> (test/skin_body_editor_test.dart:432:18)
<asynchronous suspension>
#4      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#5      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

The test description was:
  a saved body estimate returns to the editor as accepted values
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### trend_intelligence_feature_test.dart

#### K14.4 Surface Integrations (S, T, U, V, Y) U & Y. AI Stylist preserves recommendations and coexists with K13 OccasionGuidancePanel

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Minimalist Work Look": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure>.<anonymous closure> (test/trend_intelligence_feature_test.dart:368:7)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/trend_intelligence_feature_test.dart line 368
The test description was:
  U & Y. AI Stylist preserves recommendations and coexists with K13 OccasionGuidancePanel
════════════════════════════════════════════════════════════════════════════════════════════════════
```

### widget_test.dart

#### Bottom navigation switches between tabs

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "TODAY'S LOOK": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure> (test/widget_test.dart:107:5)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/widget_test.dart line 107
The test description was:
  Bottom navigation switches between tabs
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### Build Outfit card navigates to BuildOutfitScreen

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "Create Your Look": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure> (test/widget_test.dart:133:5)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/widget_test.dart line 133
The test description was:
  Build Outfit card navigates to BuildOutfitScreen
════════════════════════════════════════════════════════════════════════════════════════════════════
```

#### Fansivibe App renders main shell with bottom navigation

Also fails on baseline · Missing widget or state

```text
══╡ EXCEPTION CAUGHT BY FLUTTER TEST FRAMEWORK ╞════════════════════════════════════════════════════
The following TestFailure was thrown running a test:
Expected: exactly one matching candidate
  Actual: _TextWidgetFinder:<Found 0 widgets with text "TODAY'S LOOK": []>
   Which: means none were found but one was expected

When the exception was thrown, this was the stack:
#4      main.<anonymous closure> (test/widget_test.dart:25:5)
<asynchronous suspension>
#5      testWidgets.<anonymous closure>.<anonymous closure> (package:flutter_test/src/widget_tester.dart:192:15)
<asynchronous suspension>
#6      TestWidgetsFlutterBinding._runTestBody (package:flutter_test/src/binding.dart:1059:5)
<asynchronous suspension>
<asynchronous suspension>
(elided one frame from package:stack_trace)

This was caught by the test expectation on the following line:
  test/widget_test.dart line 25
The test description was:
  Fansivibe App renders main shell with bottom navigation
════════════════════════════════════════════════════════════════════════════════════════════════════
```

## Git status at completion

```text
On branch main
Your branch is up to date with 'origin/main'.

Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
	modified:   CURRENT_STATE.md
	modified:   newproject/flutter_application_1/lib/features/outfit_builder/data/outfit_client.dart
	modified:   newproject/flutter_application_1/lib/features/outfit_builder/data/outfit_models.dart
	modified:   newproject/flutter_application_1/lib/features/outfit_builder/presentation/outfit_generation_screen.dart
	modified:   newproject/flutter_application_1/lib/features/outfit_builder/presentation/outfit_recommendation_screen.dart
	modified:   newproject/flutter_application_1/pubspec.lock
	modified:   newproject/flutter_application_1/test/outfit_builder_screens_test.dart
	modified:   newproject/flutter_application_1/test/outfit_generation_e2e_test.dart

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	docs/validation/outfit_builder_ui_rebuild/LIVE_ACCEPTANCE.md
	docs/validation/outfit_builder_ui_rebuild/REGRESSION_INVESTIGATION.md
	docs/validation/outfit_builder_ui_rebuild/live_build_outfit_390x844.png
	docs/validation/outfit_builder_ui_rebuild/live_network_error_390x844.png
	docs/validation/outfit_builder_ui_rebuild/live_replace_preview_390x844.png
	docs/validation/outfit_builder_ui_rebuild/live_replacement_confirmed_390x844.png
	docs/validation/outfit_builder_ui_rebuild/live_returned_look_390x844.png
	docs/validation/outfit_builder_ui_rebuild/live_selected_look_390x844.png
	docs/validation/outfit_builder_ui_rebuild/live_tryon_handoff_390x844.png
	docs/validation/outfit_builder_ui_rebuild/screen2_finding_combinations_390x844.png
	docs/validation/outfit_builder_ui_rebuild/screen3_your_outfit_390x844.png

no changes added to commit (use "git add" and/or "git commit -a")

 CURRENT_STATE.md                                   |  31 +++
 .../outfit_builder/data/outfit_client.dart         |  10 +-
 .../outfit_builder/data/outfit_models.dart         |  43 +++
 .../presentation/outfit_generation_screen.dart     | 303 +++++++++------------
 .../presentation/outfit_recommendation_screen.dart |  29 +-
 newproject/flutter_application_1/pubspec.lock      |  20 +-
 .../test/outfit_builder_screens_test.dart          |   7 +-
 .../test/outfit_generation_e2e_test.dart           |  13 +
 8 files changed, 258 insertions(+), 198 deletions(-)
```
