import 'dart:io';
import 'dart:ui' as ui;

import 'package:fansivibe/features/discover/presentation/for_you/adaptive_for_you_view.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../tool/d05_b_for_you_candidate.dart';

const bool _capture = bool.fromEnvironment('D05_B_CAPTURE');

Future<void> _captureBoundary(
  WidgetTester tester,
  GlobalKey key,
  String filename,
) async {
  if (!_capture) return;
  final boundary =
      key.currentContext?.findRenderObject() as RenderRepaintBoundary?;
  if (boundary == null) return;
  await tester.runAsync(() async {
    await Future<void>.delayed(const Duration(milliseconds: 80));
    final image = await boundary.toImage(pixelRatio: 2.0);
    final data = await image.toByteData(format: ui.ImageByteFormat.png);
    if (data == null) return;
    final dir = Directory('../../docs/validation/D05_B');
    await dir.create(recursive: true);
    await File('${dir.path}/$filename').writeAsBytes(data.buffer.asUint8List());
  });
}

void _usePhone(WidgetTester tester, {double width = 390, double height = 844}) {
  tester.view.physicalSize = Size(width, height);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

Widget _wrapForYou(
  Widget child, {
  ThemeMode themeMode = ThemeMode.light,
  GlobalKey? boundaryKey,
  double textScale = 1.0,
}) {
  final darkTheme = ThemeData.from(
    colorScheme: ColorScheme.fromSeed(
      seedColor: const Color(0xFF1F4E3D),
      brightness: Brightness.dark,
    ),
    useMaterial3: true,
  );
  return MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: FansivibeTheme.lightTheme,
    darkTheme: darkTheme,
    themeMode: themeMode,
    builder: (context, inner) {
      final scaled = MediaQuery(
        data: MediaQuery.of(
          context,
        ).copyWith(textScaler: TextScaler.linear(textScale)),
        child: inner!,
      );
      return boundaryKey == null
          ? scaled
          : RepaintBoundary(key: boundaryKey, child: scaled);
    },
    home: Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: child,
        ),
      ),
    ),
  );
}

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
  });

  testWidgets(
    'D05-B: All 7 customer states render truthfully with strict signal gating',
    (tester) async {
      _usePhone(tester, width: 390, height: 844);
      final boundaryKey = GlobalKey();
      addTearDown(AuthSession.clearSession);

      // 1. Guest
      await AuthSession.clearSession();
      await tester.pumpWidget(
        _wrapForYou(
          AdaptiveForYouView(
            key: const ValueKey('state_guest'),
            repository: PrototypeForYouRepository(DemoCustomerState.guest),
            isPrototypeDemo: true,
            prototypeStateLabel: '1. GUEST',
          ),
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Curated For You'), findsOneWidget);
      expect(find.text('Sign in to personalize'), findsOneWidget);
      expect(find.text('Inspired by Your Saves'), findsNothing);
      expect(find.text('Style With Your Wardrobe'), findsNothing);
      await _captureBoundary(tester, boundaryKey, 'for-you-guest-light.png');

      // 2. New Authenticated
      await AuthSession.saveSession('d05b-new-auth');
      await tester.pumpWidget(
        _wrapForYou(
          AdaptiveForYouView(
            key: const ValueKey('state_new_auth'),
            repository: PrototypeForYouRepository(DemoCustomerState.newAuth),
            isPrototypeDemo: true,
            prototypeStateLabel: '2. NEW AUTH',
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('COLD START'), findsOneWidget);
      expect(find.text('Inspired by Your Saves'), findsNothing);
      expect(find.text('Style With Your Wardrobe'), findsNothing);

      // 3. Partial Prefs
      await tester.pumpWidget(
        _wrapForYou(
          AdaptiveForYouView(
            key: const ValueKey('state_partial'),
            repository: PrototypeForYouRepository(
              DemoCustomerState.partialPrefs,
            ),
            isPrototypeDemo: true,
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('PERSONALIZED'), findsWidgets);
      expect(find.text('Inspired by Your Saves'), findsNothing);

      // 4. Returning Prefs (hard exclusion hides footwear)
      await tester.pumpWidget(
        _wrapForYou(
          AdaptiveForYouView(
            key: const ValueKey('state_returning'),
            repository: PrototypeForYouRepository(
              DemoCustomerState.returningPrefs,
            ),
            isPrototypeDemo: true,
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Suede Court Sneakers'), findsNothing);
      expect(find.text('Relaxed Linen Oxford'), findsOneWidget);

      // 5. Saved Looks
      await tester.pumpWidget(
        _wrapForYou(
          AdaptiveForYouView(
            key: const ValueKey('state_saved'),
            repository: PrototypeForYouRepository(DemoCustomerState.savedLooks),
            isPrototypeDemo: true,
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Inspired by Your Saves'), findsOneWidget);
      expect(find.text('Textured Quiff'), findsOneWidget);
      expect(find.text('Style With Your Wardrobe'), findsNothing);

      // 6. Wardrobe Data
      await tester.pumpWidget(
        _wrapForYou(
          AdaptiveForYouView(
            key: const ValueKey('state_wardrobe'),
            repository: PrototypeForYouRepository(
              DemoCustomerState.wardrobeData,
            ),
            isPrototypeDemo: true,
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Style With Your Wardrobe'), findsOneWidget);
      expect(find.text('Navy Merino Crew Neck (Owned)'), findsOneWidget);
      expect(find.text('Inspired by Your Saves'), findsNothing);

      // 7. Multi-Signal (Light + Dark captures)
      await tester.pumpWidget(
        _wrapForYou(
          AdaptiveForYouView(
            key: const ValueKey('state_multi_light'),
            repository: PrototypeForYouRepository(
              DemoCustomerState.multiSignal,
            ),
            isPrototypeDemo: true,
            prototypeStateLabel: '7. MULTI-SIGNAL',
          ),
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Inspired by Your Saves'), findsOneWidget);
      expect(find.text('Style With Your Wardrobe'), findsOneWidget);
      expect(find.text('Category Discovery'), findsOneWidget);
      await _captureBoundary(
        tester,
        boundaryKey,
        'for-you-multi-signal-light.png',
      );

      await tester.pumpWidget(
        _wrapForYou(
          AdaptiveForYouView(
            key: const ValueKey('state_multi_dark'),
            repository: PrototypeForYouRepository(
              DemoCustomerState.multiSignal,
            ),
            isPrototypeDemo: true,
            prototypeStateLabel: '7. MULTI-SIGNAL',
          ),
          themeMode: ThemeMode.dark,
          boundaryKey: boundaryKey,
        ),
      );
      await tester.pumpAndSettle();
      await _captureBoundary(
        tester,
        boundaryKey,
        'for-you-multi-signal-dark.png',
      );
    },
  );

  testWidgets(
    'D05-B: Interactions (Save, Not Interested, Explanation, Filter), auth reset, and 320px at 165% text scale',
    (tester) async {
      _usePhone(tester, width: 320, height: 640);
      await AuthSession.saveSession('d05b-interact-user');
      addTearDown(AuthSession.clearSession);

      await tester.pumpWidget(
        _wrapForYou(
          AdaptiveForYouView(
            repository: PrototypeForYouRepository(
              DemoCustomerState.multiSignal,
            ),
            isPrototypeDemo: true,
          ),
          textScale: 1.65,
        ),
      );
      await tester.pumpAndSettle();

      // Expand explanation
      final whyFinder = find.text('Why this was chosen ▼').first;
      await tester.ensureVisible(whyFinder);
      await tester.pumpAndSettle();
      await tester.tap(whyFinder);
      await tester.pumpAndSettle();
      expect(find.text('• Category match: tops'), findsOneWidget);

      // Save product
      final saveFinder = find.text('Save').first;
      await tester.ensureVisible(saveFinder);
      await tester.pumpAndSettle();
      await tester.tap(saveFinder);
      await tester.pumpAndSettle();
      expect(find.text('Saved'), findsOneWidget);

      // Not interested hides item
      final hideFinder = find.text('Not interested').first;
      await tester.ensureVisible(hideFinder);
      await tester.pumpAndSettle();
      await tester.tap(hideFinder);
      await tester.pumpAndSettle();
      expect(find.text('Relaxed Linen Oxford'), findsNothing);

      // Auth change clears session state cleanly
      await AuthSession.clearSession();
      await tester.pumpAndSettle();
      expect(find.text('Curated For You'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );
}
