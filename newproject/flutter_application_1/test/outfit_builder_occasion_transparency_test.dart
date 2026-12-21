import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_client.dart';
import 'package:fansivibe/features/outfit_builder/presentation/build_outfit_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/auth/secure_token_storage.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Widget _buildTestApp({
  String? eventId,
  String? eventTitle,
  String? initialOccasion,
  String? preferredItemId,
  GoRouter? router,
}) {
  if (router != null) {
    return MaterialApp.router(routerConfig: router);
  }
  return MaterialApp(
    home: BuildOutfitScreen(
      eventId: eventId,
      eventTitle: eventTitle,
      initialOccasion: initialOccasion,
      preferredItemId: preferredItemId,
    ),
  );
}

Future<void> _openOccasionPicker(WidgetTester tester) async {
  await tester.tap(find.byKey(const Key('pref_card_occasion')));
  await tester.pumpAndSettle();
}

Future<void> _selectPref(
  WidgetTester tester,
  String cardKey,
  String optionId,
) async {
  await tester.tap(find.byKey(Key(cardKey)));
  await tester.pumpAndSettle();
  await tester.tap(find.byKey(Key('picker_option_$optionId')));
  await tester.pumpAndSettle();
}

void main() {
  const explanationCopy =
      'Your outfit recommendations are tailored to the occasion you select. '
      'Date and location are not automatically considered.';

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
    AuthSession.resetForTest();
    await AuthSession.saveSession('test-token-authenticated');
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
    LocalStorage.resetForTest();
  });

  group('Occasion Context Transparency — Visibility & Display', () {
    testWidgets('1. Occasion transparency explanation is visible in Occasion picker', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_buildTestApp());
      await _openOccasionPicker(tester);

      expect(
        find.byKey(const Key('occasion_context_transparency_notice')),
        findsOneWidget,
      );
      expect(find.text(explanationCopy), findsOneWidget);
      expect(find.byIcon(Icons.info_outline_rounded), findsOneWidget);
    });

    testWidgets('Occasion transparency explanation is visible when opened from an event', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        _buildTestApp(
          eventId: 'evt-12345',
          eventTitle: 'Annual Gala Dinner',
          initialOccasion: 'office',
        ),
      );

      expect(find.text('Styling for: Annual Gala Dinner'), findsOneWidget);
      expect(find.text('Office'), findsOneWidget);

      await _openOccasionPicker(tester);
      expect(find.text(explanationCopy), findsOneWidget);
      expect(find.byIcon(Icons.check_circle_rounded), findsOneWidget);
    });
  });

  group('Occasion Context Transparency — State & Selection Resilience', () {
    testWidgets('2. Explanation remains visible when the occasion changes', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_buildTestApp());

      for (final id in ['casual', 'office', 'date', 'travel']) {
        await _openOccasionPicker(tester);
        expect(find.text(explanationCopy), findsOneWidget);
        await tester.tap(find.byKey(Key('picker_option_$id')));
        await tester.pumpAndSettle();
      }
      expect(find.text('Travel'), findsOneWidget);
    });

    testWidgets('3. Existing occasion selection continues to work correctly', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_buildTestApp());

      await _openOccasionPicker(tester);
      expect(find.byIcon(Icons.check_circle_rounded), findsNothing);
      await tester.tap(find.byKey(const Key('picker_option_casual')));
      await tester.pumpAndSettle();
      expect(find.text('Casual'), findsOneWidget);

      await _openOccasionPicker(tester);
      expect(find.byIcon(Icons.check_circle_rounded), findsOneWidget);
      await tester.tap(find.byKey(const Key('picker_option_office')));
      await tester.pumpAndSettle();
      expect(find.text('Office'), findsOneWidget);

      await _selectPref(tester, 'pref_card_mood', 'minimal');
      await _selectPref(tester, 'pref_card_fit', 'slim');
      await _selectPref(tester, 'pref_card_color_palette', 'monochrome');

      expect(find.text('Office'), findsOneWidget);
      expect(find.text('Minimal'), findsOneWidget);
      expect(find.text('Slim'), findsOneWidget);
      expect(find.text('Monochrome'), findsOneWidget);
    });
  });

  group('Occasion Context Transparency — Navigation & Guest Flow', () {
    testWidgets('4. Existing Outfit Builder navigation remains fully functional', (
      WidgetTester tester,
    ) async {
      Map<String, dynamic>? pushedExtra;

      final router = GoRouter(
        initialLocation: '/build',
        routes: [
          GoRoute(
            path: '/build',
            name: RouteNames.buildOutfit,
            builder: (context, state) => const BuildOutfitScreen(
              eventId: 'evt-999',
              eventTitle: 'Product Launch',
              initialOccasion: 'office',
            ),
          ),
          GoRoute(
            path: '/generation',
            name: RouteNames.outfitGeneration,
            builder: (context, state) {
              pushedExtra = state.extra as Map<String, dynamic>?;
              return const Scaffold(body: Text('Generation Screen'));
            },
          ),
        ],
      );

      await tester.pumpWidget(_buildTestApp(router: router));

      await _openOccasionPicker(tester);
      expect(find.text(explanationCopy), findsOneWidget);
      await tester.tap(find.byKey(const Key('picker_option_office')));
      await tester.pumpAndSettle();

      await _selectPref(tester, 'pref_card_mood', 'bold');
      await _selectPref(tester, 'pref_card_fit', 'tailored');
      await _selectPref(tester, 'pref_card_color_palette', 'warm');

      await tester.tap(find.byKey(const Key('btn_find_outfits')));
      await tester.pumpAndSettle();

      expect(find.text('Generation Screen'), findsOneWidget);
      expect(pushedExtra, isNotNull);
      expect(pushedExtra!['occasion'], 'office');
      expect(pushedExtra!['mood'], 'bold');
      expect(pushedExtra!['fit'], 'tailored');
      expect(pushedExtra!['colorPalette'], 'warm');
      expect(pushedExtra!['eventId'], 'evt-999');
      expect(pushedExtra!['eventTitle'], 'Product Launch');
    });

    testWidgets('Guest user tapping Find outfits triggers sign-in prompt', (
      WidgetTester tester,
    ) async {
      AuthSession.resetForTest();
      SecureTokenStorage.clearSync();
      LocalStorage.savedLocally = true;
      addTearDown(() {
        SecureTokenStorage.clearSync();
        LocalStorage.savedLocally = false;
      });

      final router = GoRouter(
        initialLocation: '/build',
        routes: [
          GoRoute(
            path: '/build',
            name: RouteNames.buildOutfit,
            builder: (context, state) => const BuildOutfitScreen(),
          ),
          GoRoute(
            path: '/sign-in',
            name: RouteNames.signIn,
            builder: (context, state) =>
                const Scaffold(body: Text('Sign In Screen')),
          ),
        ],
      );

      await tester.pumpWidget(_buildTestApp(router: router));

      await _selectPref(tester, 'pref_card_occasion', 'casual');
      await _selectPref(tester, 'pref_card_mood', 'minimal');
      await _selectPref(tester, 'pref_card_fit', 'slim');
      await _selectPref(tester, 'pref_card_color_palette', 'monochrome');

      await tester.tap(find.byKey(const Key('btn_find_outfits')));
      await tester.pumpAndSettle();

      expect(
        find.text('Sign in to build outfits. Browsing stays free.'),
        findsOneWidget,
      );
      expect(find.text('Sign In Screen'), findsOneWidget);
    });
  });

  group('Occasion Context Transparency — Factual Accuracy & Negative Checks', () {
    testWidgets('5. UI does not claim automatic date, time, location, or weather awareness', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        _buildTestApp(
          eventId: 'evt-101',
          eventTitle: 'Weekend Trip',
          initialOccasion: 'travel',
        ),
      );
      await _openOccasionPicker(tester);

      expect(
        find.textContaining('Date and location are not automatically considered.'),
        findsOneWidget,
      );
      expect(find.textContaining('considering your location'), findsNothing);
      expect(find.textContaining('tailored to your location'), findsNothing);
      expect(find.textContaining('weather-aware'), findsNothing);
      expect(find.textContaining('considering weather'), findsNothing);
      expect(find.textContaining('calendar synchronized'), findsNothing);
      expect(find.textContaining('considering current time'), findsNothing);
    });
  });

  group('Occasion Context Transparency — Wire Contract & Request Preservation', () {
    testWidgets('6. Existing recommendation request behavior is unchanged (no date/location on wire)', (
      WidgetTester tester,
    ) async {
      http.Request? capturedRequest;

      final mockClient = MockClient((request) async {
        if (request.url.path == '/v1/outfits/generate') {
          capturedRequest = request;
          return http.Response(
            jsonEncode({
              'title': 'Casual Outfit',
              'matchScore': 0.85,
              'components': <Map<String, dynamic>>[],
              'reasons': ['Picked for a Casual occasion'],
              'colorHarmony': 'Monochrome palette across 2 pieces.',
              'bodyFit': 'Assembled for a Slim fit.',
              'occasionMatch': 'Matched for Casual.',
              'styleScoreImpact': '85% ensemble match.',
              'improvementSuggestion': 'Full coverage.',
              'selectedOccasion': 'casual',
              'selectedMood': 'minimal',
              'selectedColorPalette': 'monochrome',
            }),
            200,
            headers: {'content-type': 'application/json'},
          );
        }
        return http.Response('{}', 404);
      });

      final outfitClient = OutfitBuilderClient(client: mockClient);

      final result = await outfitClient.generateOutfit(
        occasion: 'casual',
        mood: 'minimal',
        fit: 'slim',
        colorPalette: 'monochrome',
      );

      expect(result.available, isTrue);
      expect(capturedRequest, isNotNull);

      final decoded = jsonDecode(capturedRequest!.body) as Map<String, dynamic>;

      expect(decoded['occasion'], 'casual');
      expect(decoded['mood'], 'minimal');
      expect(decoded['fit'], 'slim');
      expect(decoded['colorPalette'], 'monochrome');

      expect(decoded.containsKey('date'), isFalse);
      expect(decoded.containsKey('time'), isFalse);
      expect(decoded.containsKey('location'), isFalse);
      expect(decoded.containsKey('weather'), isFalse);
      expect(decoded.containsKey('eventId'), isFalse);
      expect(decoded.containsKey('eventTitle'), isFalse);
    });
  });

  group('Occasion Context Transparency — Accessibility & Responsive Layout', () {
    testWidgets('Adapts to narrow mobile screen (320px width) without layout overflow', (
      WidgetTester tester,
    ) async {
      tester.view.physicalSize = const Size(320, 640);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      await tester.pumpWidget(_buildTestApp());
      expect(tester.takeException(), isNull);

      await _openOccasionPicker(tester);
      expect(tester.takeException(), isNull);
      expect(
        find.byKey(const Key('occasion_context_transparency_notice')),
        findsOneWidget,
      );
      expect(find.text(explanationCopy), findsOneWidget);
    });

    testWidgets('Notice contains accessible semantics', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_buildTestApp());
      await _openOccasionPicker(tester);

      final semanticsFinder = find.ancestor(
        of: find.byKey(const Key('occasion_context_transparency_notice')),
        matching: find.byType(Semantics),
      ).first;

      final semanticsWidget = tester.widget<Semantics>(semanticsFinder);
      expect(semanticsWidget.container, isTrue);
      expect(semanticsWidget.properties.label, explanationCopy);
    });
  });
}
