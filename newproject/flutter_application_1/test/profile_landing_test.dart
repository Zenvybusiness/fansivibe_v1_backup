import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/profile/presentation/widgets/profile_landing_sections.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Future<void> _guestSetup() async {
  SharedPreferences.setMockInitialValues({});
  LocalStorage.init(prefs: await SharedPreferences.getInstance());
  AuthSession.resetForTest();
  await AuthSession.clearSession();
  LocalStorage.savedLocally = true;
}

Widget _guestApp({String initial = '/profile'}) => FansivibeApp(
  router: GoRouter(initialLocation: initial, routes: appRoutes),
);

Widget _wrap(Widget child) => MaterialApp(
  theme: FansivibeTheme.lightTheme,
  home: Scaffold(
    body: SingleChildScrollView(
      child: Padding(padding: const EdgeInsets.all(20), child: child),
    ),
  ),
);

void main() {
  group('Profile landing structure', () {
    setUp(_guestSetup);

    testWidgets('approved sections render in order with four DNA cards', (
      tester,
    ) async {
      await tester.pumpWidget(_guestApp());
      await tester.pumpAndSettle();

      expect(find.text('FANSIVIBE'), findsOneWidget);
      expect(find.byTooltip('Settings'), findsOneWidget);
      expect(find.text('MY STYLE ID'), findsOneWidget);
      expect(find.text('Guest profile'), findsOneWidget);
      expect(find.text('My Style DNA'), findsOneWidget);
      expect(find.text('View my Style DNA'), findsOneWidget);

      for (final key in [
        'style-dna-summary-face',
        'style-dna-summary-hair-beard',
        'style-dna-summary-skin',
        'style-dna-summary-body',
      ]) {
        expect(find.byKey(Key(key)), findsOneWidget, reason: key);
      }
      expect(
        find.byWidgetPredicate(
          (widget) =>
              widget.key is ValueKey<String> &&
              (widget.key as ValueKey<String>).value.startsWith(
                'style-dna-summary-',
              ),
        ),
        findsNWidgets(4),
      );

      final order = [
        'Make it personal',
        'My Looks',
        'My style journey',
        'Account & privacy',
      ];
      final positions = [
        for (final label in order) tester.getTopLeft(find.text(label)).dy,
      ];
      for (var i = 1; i < positions.length; i++) {
        expect(
          positions[i - 1] < positions[i],
          isTrue,
          reason: '${order[i - 1]} before ${order[i]}',
        );
      }
    });

    testWidgets('View my Style DNA opens the subpage and back returns', (
      tester,
    ) async {
      await tester.pumpWidget(_guestApp());
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('View my Style DNA'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('View my Style DNA'));
      await tester.pumpAndSettle();

      expect(find.text('APPEARANCE UNDERSTANDING'), findsOneWidget);
      expect(find.text('Understand your appearance'), findsOneWidget);
      expect(find.text('Profile'), findsOneWidget);

      await tester.tap(find.byKey(const Key('style-dna-domain-face')));
      await tester.pumpAndSettle();
      expect(find.text('Face Intelligence'), findsOneWidget);
      await tester.tap(find.byTooltip('Back'));
      await tester.pumpAndSettle();
      expect(find.text('APPEARANCE UNDERSTANDING'), findsOneWidget);

      await tester.tap(find.byTooltip('Back'));
      await tester.pumpAndSettle();
      expect(find.text('MY STYLE ID'), findsOneWidget);
    });

    testWidgets('six domain cards render full width in approved order', (
      tester,
    ) async {
      await tester.pumpWidget(_guestApp(initial: '/profile/style-dna'));
      await tester.pumpAndSettle();

      const keys = [
        'style-dna-domain-face',
        'style-dna-domain-hair',
        'style-dna-domain-beard',
        'style-dna-domain-colour',
        'style-dna-domain-body',
        'style-dna-domain-grooming',
      ];
      final centers = <double>[];
      for (final key in keys) {
        final finder = find.byKey(Key(key));
        expect(finder, findsOneWidget, reason: key);
        centers.add(tester.getCenter(finder).dy);
      }
      for (var i = 1; i < centers.length; i++) {
        expect(centers[i - 1] < centers[i], isTrue);
      }
      expect(
        find.text(
          'Your characteristics help guide recommendations. They do not restrict what you can wear.',
        ),
        findsOneWidget,
      );
    });

    testWidgets('personal tiles share row heights and show chevrons', (
      tester,
    ) async {
      await tester.pumpWidget(_guestApp());
      await tester.pumpAndSettle();

      final firstRow = [
        tester.getSize(
          find.byKey(const ValueKey('personal-tile-My preferences')),
        ),
        tester.getSize(find.byKey(const ValueKey('personal-tile-My goals'))),
      ];
      final secondRow = [
        tester.getSize(
          find.byKey(const ValueKey('personal-tile-Measurements')),
        ),
        tester.getSize(find.byKey(const ValueKey('personal-tile-Lifestyle'))),
      ];
      expect(firstRow[0].height, firstRow[1].height);
      expect(secondRow[0].height, secondRow[1].height);
      expect(firstRow[0].width, firstRow[1].width);

      for (final title in [
        'My preferences',
        'My goals',
        'Measurements',
        'Lifestyle',
      ]) {
        expect(
          find.descendant(
            of: find.byKey(ValueKey('personal-tile-$title')),
            matching: find.byIcon(Icons.chevron_right_rounded),
          ),
          findsOneWidget,
          reason: title,
        );
      }
    });

    testWidgets('looks visuals fill their cards with portrait proportions', (
      tester,
    ) async {
      await tester.pumpWidget(_guestApp());
      await tester.pumpAndSettle();

      for (final label in ['Hairstyles', 'Outfits', 'Beard styles']) {
        final size = tester.getSize(find.byKey(ValueKey('looks-visual-$label')));
        expect(size.width / size.height, closeTo(3 / 4, 0.01), reason: label);
      }
      expect(find.text('View all'), findsOneWidget);
      expect(find.text('No saved looks yet'), findsNWidgets(3));
    });

    testWidgets('DNA summary cards align at equal row heights', (tester) async {
      await tester.pumpWidget(_guestApp());
      await tester.pumpAndSettle();

      final face = tester.getSize(
        find.byKey(const Key('style-dna-summary-face')),
      );
      final hair = tester.getSize(
        find.byKey(const Key('style-dna-summary-hair-beard')),
      );
      final skin = tester.getSize(
        find.byKey(const Key('style-dna-summary-skin')),
      );
      final body = tester.getSize(
        find.byKey(const Key('style-dna-summary-body')),
      );
      expect(face.height, hair.height);
      expect(skin.height, body.height);
      expect(face.width, hair.width);
    });

    testWidgets('missing information is never fabricated', (tester) async {
      await tester.pumpWidget(
        _wrap(
          StyleDnaSummaryCard(
            faceShape: null,
            hairAndBeard: null,
            skinTone: null,
            bodyAndFit: null,
            onView: () {},
          ),
        ),
      );
      expect(find.text('Not assessed'), findsNWidgets(4));
    });

    testWidgets('identity shows supported account information', (
      tester,
    ) async {
      await tester.pumpWidget(
        _wrap(
          ProfileStyleIdCard(
            initials: 'AR',
            name: 'Alex Rivera',
            handle: 'ALEXRIVERA',
            onEdit: () {},
          ),
        ),
      );
      expect(find.text('AR'), findsOneWidget);
      expect(find.text('Alex Rivera'), findsOneWidget);
      expect(find.text('@alexrivera'), findsOneWidget);
      expect(find.text('Edit profile'), findsOneWidget);
    });

    testWidgets('responsive widths and text scaling do not overflow', (
      tester,
    ) async {
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
        tester.platformDispatcher.clearTextScaleFactorTestValue();
      });
      for (final width in [320.0, 360.0, 390.0, 800.0]) {
        for (final scale in [1.0, 1.3, 1.75, 2.0]) {
          tester.view.physicalSize = Size(width, 3000);
          tester.view.devicePixelRatio = 1.0;
          tester.platformDispatcher.textScaleFactorTestValue = scale;
          await tester.pumpWidget(_guestApp());
          await tester.pump();
          await tester.pump(const Duration(milliseconds: 200));
          expect(
            tester.takeException(),
            isNull,
            reason: 'width $width, text scale $scale',
          );
        }
      }
    });
  });
}
