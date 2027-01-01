import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/current_appearance_editor.dart';
import 'package:fansivibe/features/profile/presentation/skin_body_editor.dart';
import 'package:fansivibe/features/profile/presentation/style_domain_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Future<void> _setup({bool authenticated = false}) async {
  SharedPreferences.setMockInitialValues({});
  LocalStorage.init(prefs: await SharedPreferences.getInstance());
  AuthSession.resetForTest();
  if (authenticated) {
    await AuthSession.saveSession('domain-test-token');
  } else {
    await AuthSession.clearSession();
    LocalStorage.savedLocally = true;
  }
}

Widget _guestApp({required String initial}) => FansivibeApp(
  router: GoRouter(initialLocation: initial, routes: appRoutes),
);

Widget _wrap(Widget child) =>
    MaterialApp(theme: FansivibeTheme.lightTheme, home: child);

Map<String, dynamic> _profileJson({
  String hairType = 'wavy',
  String hairDensity = 'medium',
  bool? beardPresent,
  int version = 5,
  bool correctedHair = false,
  Map<String, Object?>? details,
}) => {
  'displayName': 'Alex Rivera',
  'styleProfile': {
    'hairType': hairType,
    'hairDensity': hairDensity,
    if (beardPresent != null) 'beardPresent': beardPresent,
  },
  'attributeEvidence': {
    'hairType': {
      'value': hairType,
      'source': 'user',
      'status': correctedHair ? 'unknown' : 'estimated',
      'confirmed_by_user': false,
      if (correctedHair) 'entry_method': 'explicit_correction',
    },
    if (beardPresent != null)
      'beardPresent': {
        'value': beardPresent,
        'source': 'user',
        'status': 'estimated',
        'confirmed_by_user': false,
      },
  },
  'preferences': <String, dynamic>{
    if (details != null) 'style_dna_details': details,
  },
  'settings': <String, dynamic>{},
  'flags': <String, dynamic>{},
  'version': version,
};

const _domainRoutes = {
  '/profile/style-dna/hair': 'Hair Intelligence',
  '/profile/style-dna/beard': 'Beard Intelligence',
  '/profile/style-dna/colour': 'Colour Intelligence',
  '/profile/style-dna/body': 'Body & Fit Intelligence',
  '/profile/style-dna/grooming': 'Grooming Intelligence',
};

const _domainCards = {
  'hair': [
    'hair-texture',
    'hair-density',
    'strand-thickness',
    'current-hair-length',
    'hairline',
    'growth-direction',
    'current-hairstyle',
    'hair-condition',
    'styling-behaviour',
    'change-tolerance',
  ],
  'beard': [
    'beard-presence',
    'beard-length',
    'beard-coverage',
    'beard-density',
    'beard-growth-direction',
    'beard-style',
    'beard-colour',
    'moustache',
  ],
  'colour': [
    'skin-tone',
    'undertone',
    'natural-hair-colour',
    'eye-colour',
    'natural-contrast',
    'colour-preferences',
    'colour-harmony',
  ],
  'body': [
    'body-shape',
    'body-type',
    'proportions',
    'shoulders',
    'torso-leg',
    'measurements',
    'clothing-sizes',
    'fit-preferences',
    'fit-difficulties',
  ],
  'grooming': [
    'grooming-routine',
    'skin-concerns',
    'haircare',
    'beard-care',
    'products',
    'available-time',
    'grooming-goals',
    'grooming-restrictions',
  ],
};

void main() {
  group('Style DNA domain pages', () {
    testWidgets('skin tone review matches its normalized saved value', (
      tester,
    ) async {
      await _setup(authenticated: true);
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            return http.Response(
              jsonEncode({
                ..._profileJson(),
                'styleProfile': {
                  ...(_profileJson()['styleProfile'] as Map<String, dynamic>),
                  'skinTone': 'w02',
                },
              }),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(
        _wrap(StyleDomainScreen(domain: StyleDomain.colour, repository: repo)),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Review / correct').first);
      await tester.pumpAndSettle();

      expect(find.text('Confirm'), findsOneWidget);
      expect(find.text('W02 · Warm 02'), findsWidgets);
    });

    testWidgets('every domain renders its approved characteristics', (
      tester,
    ) async {
      await _setup();
      for (final entry in _domainRoutes.entries) {
        final domain = entry.key.split('/').last;
        await tester.pumpWidget(_guestApp(initial: entry.key));
        await tester.pumpAndSettle();
        expect(find.text(entry.value), findsOneWidget, reason: entry.key);
        for (final id in _domainCards[domain]!) {
          expect(
            find.byKey(ValueKey('domain-characteristic-$id')),
            findsOneWidget,
            reason: '${entry.key} -> $id',
          );
        }
      }
    });

    testWidgets('Style DNA index opens each dedicated domain page', (
      tester,
    ) async {
      await _setup();
      await tester.pumpWidget(_guestApp(initial: '/profile/style-dna'));
      await tester.pumpAndSettle();
      for (final domain in _domainRoutes.keys.map((r) => r.split('/').last)) {
        final card = find.byKey(Key('style-dna-domain-$domain'));
        await tester.ensureVisible(card);
        await tester.pumpAndSettle();
        await tester.tap(card);
        await tester.pumpAndSettle();
        expect(
          find.text(_domainRoutes['/profile/style-dna/$domain']!),
          findsOneWidget,
          reason: domain,
        );
        await tester.tap(find.byTooltip('Back'));
        await tester.pumpAndSettle();
        expect(find.text('APPEARANCE UNDERSTANDING'), findsOneWidget);
      }
    });

    testWidgets('authoritative values bind and beard details are conditional', (
      tester,
    ) async {
      await _setup(authenticated: true);
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient(
            (request) async => http.Response(
              jsonEncode(_profileJson(beardPresent: false)),
              200,
            ),
          ),
        ),
      );
      await tester.pumpWidget(
        _wrap(StyleDomainScreen(domain: StyleDomain.hair, repository: repo)),
      );
      await tester.pumpAndSettle();
      expect(find.text('wavy'), findsWidgets);
      expect(find.text('medium'), findsWidgets);

      await tester.pumpWidget(
        _wrap(StyleDomainScreen(domain: StyleDomain.beard, repository: repo)),
      );
      await tester.pumpAndSettle();
      expect(find.text('Not applicable right now'), findsWidgets);
      expect(find.textContaining('future beard interest'), findsOneWidget);
    });

    testWidgets('scalar correction uses the attribute action contract', (
      tester,
    ) async {
      await _setup(authenticated: true);
      var corrected = false;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'POST' &&
                request.url.path.endsWith('/attribute-actions')) {
              corrected = true;
              return http.Response(
                jsonEncode(
                  _profileJson(
                    hairType: 'curly',
                    version: 6,
                    correctedHair: true,
                  ),
                ),
                200,
              );
            }
            return http.Response(
              jsonEncode(
                corrected
                    ? _profileJson(
                        hairType: 'curly',
                        version: 6,
                        correctedHair: true,
                      )
                    : _profileJson(),
              ),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(
        _wrap(StyleDomainScreen(domain: StyleDomain.hair, repository: repo)),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Review / correct').first);
      await tester.pumpAndSettle();
      await tester.tap(find.byType(DropdownButtonFormField<String>));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Curly').last);
      await tester.pumpAndSettle();
      await tester.tap(find.text('Correct'));
      await tester.pumpAndSettle();

      expect(corrected, isTrue);
      expect(find.text('Hair texture saved.'), findsOneWidget);
      expect(find.text('curly'), findsWidgets);
    });

    testWidgets('failed scalar correction reports failure honestly', (
      tester,
    ) async {
      await _setup(authenticated: true);
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'POST') return http.Response('{}', 500);
            return http.Response(jsonEncode(_profileJson()), 200);
          }),
        ),
      );
      await tester.pumpWidget(
        _wrap(StyleDomainScreen(domain: StyleDomain.hair, repository: repo)),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Review / correct').first);
      await tester.pumpAndSettle();
      await tester.tap(find.byType(DropdownButtonFormField<String>));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Curly').last);
      await tester.pumpAndSettle();
      await tester.tap(find.text('Correct'));
      await tester.pumpAndSettle();

      expect(find.text('Hair texture saved.'), findsNothing);
      expect(
        find.text('Could not save Hair texture. Try again.'),
        findsOneWidget,
      );
    });

    testWidgets('detail text update persists through the JSONB contract', (
      tester,
    ) async {
      await _setup(authenticated: true);
      Map<String, dynamic>? sent;
      var saved = false;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'PATCH') {
              final body = jsonDecode(request.body) as Map<String, dynamic>;
              sent = Map<String, dynamic>.from(body['styleDnaDetails'] as Map);
              saved = true;
              return http.Response(
                jsonEncode(
                  _profileJson(
                    version: 6,
                    details: {'hairCondition': 'Dry ends'},
                  ),
                ),
                200,
              );
            }
            return http.Response(
              jsonEncode(
                _profileJson(
                  version: saved ? 6 : 5,
                  details: saved ? {'hairCondition': 'Dry ends'} : null,
                ),
              ),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(
        _wrap(StyleDomainScreen(domain: StyleDomain.hair, repository: repo)),
      );
      await tester.pumpAndSettle();

      final card = find.byKey(
        const ValueKey('domain-characteristic-hair-condition'),
      );
      await tester.ensureVisible(card);
      await tester.tap(find.descendant(of: card, matching: find.text('Edit')));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField).last, 'Dry ends');
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();

      expect(sent, {'hairCondition': 'Dry ends'});
      expect(
        find.text('Hair condition saved.'),
        findsOneWidget,
        reason: tester
            .widgetList<Text>(find.byType(Text))
            .map((t) => t.data)
            .whereType<String>()
            .join(' | '),
      );
      expect(find.text('Dry ends'), findsWidgets);
    });

    testWidgets('an explicit removal marker is distinct from never set', (
      tester,
    ) async {
      await _setup(authenticated: true);
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient(
            (request) async => http.Response(
              jsonEncode(_profileJson(details: {'hairCondition': null})),
              200,
            ),
          ),
        ),
      );
      await tester.pumpWidget(
        _wrap(StyleDomainScreen(domain: StyleDomain.hair, repository: repo)),
      );
      await tester.pumpAndSettle();

      expect(
        find.text('Removed by you'),
        findsOneWidget,
        reason: tester
            .widgetList<Text>(find.byType(Text))
            .map((t) => t.data)
            .whereType<String>()
            .join(' | '),
      );
      expect(find.text('Removed'), findsOneWidget);
      expect(find.text('Not assessed'), findsWidgets);
    });

    testWidgets('appearance editor opens from hair details', (tester) async {
      await _setup(authenticated: true);
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient(
            (request) async => http.Response(jsonEncode(_profileJson()), 200),
          ),
        ),
      );
      await tester.pumpWidget(
        _wrap(StyleDomainScreen(domain: StyleDomain.hair, repository: repo)),
      );
      await tester.pumpAndSettle();

      final card = find.byKey(
        const ValueKey('domain-characteristic-strand-thickness'),
      );
      await tester.ensureVisible(card);
      await tester.tap(find.descendant(of: card, matching: find.text('Edit')));
      await tester.pumpAndSettle();

      expect(find.byType(CurrentAppearanceEditor), findsOneWidget);
      await tester.tap(find.text('Close').last);
      await tester.pumpAndSettle();
    });

    testWidgets('body editor opens from body details', (tester) async {
      await _setup(authenticated: true);
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient(
            (request) async => http.Response(jsonEncode(_profileJson()), 200),
          ),
        ),
      );
      await tester.pumpWidget(
        _wrap(StyleDomainScreen(domain: StyleDomain.body, repository: repo)),
      );
      await tester.pumpAndSettle();

      final card = find.byKey(
        const ValueKey('domain-characteristic-body-shape'),
      );
      await tester.ensureVisible(card);
      await tester.tap(
        find.descendant(of: card, matching: find.text('Edit body details')),
      );
      await tester.pumpAndSettle();

      expect(find.byType(SkinBodyEditor), findsOneWidget);
      await tester.tap(find.text('Close').last);
      await tester.pumpAndSettle();
    });

    testWidgets('weight is entered in pounds but stored in kilograms', (
      tester,
    ) async {
      await _setup(authenticated: true);
      Map<String, dynamic>? sent;
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'PATCH') {
              final body = jsonDecode(request.body) as Map<String, dynamic>;
              sent = Map<String, dynamic>.from(body['styleDnaDetails'] as Map);
              return http.Response(
                jsonEncode(
                  _profileJson(version: 6, details: {'weightKg': 72.57}),
                ),
                200,
              );
            }
            return http.Response(
              jsonEncode(
                _profileJson(version: sent == null ? 5 : 6, details: sent),
              ),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(
        _wrap(StyleDomainScreen(domain: StyleDomain.body, repository: repo)),
      );
      await tester.pumpAndSettle();

      final card = find.byKey(const ValueKey('domain-characteristic-weight'));
      await tester.ensureVisible(card);
      await tester.tap(find.descendant(of: card, matching: find.text('Edit')));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField).last, '160');
      await tester.tap(find.text('lb'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();

      expect((sent?['weightKg'] as num).toDouble(), closeTo(72.57, 0.01));
      expect(find.text('72.6 kg'), findsWidgets);
    });

    testWidgets('responsive widths and text scales do not overflow', (
      tester,
    ) async {
      await _setup();
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
        tester.platformDispatcher.clearTextScaleFactorTestValue();
      });
      final cases = <(String, double, double)>[
        for (final route in _domainRoutes.keys) (route, 320, 2.0),
        for (final width in [320.0, 360.0, 800.0])
          for (final scale in [1.0, 1.3, 1.75, 2.0])
            ('/profile/style-dna/hair', width, scale),
      ];
      for (final (route, width, scale) in cases) {
        tester.view.physicalSize = Size(width, 4000);
        tester.view.devicePixelRatio = 1.0;
        tester.platformDispatcher.textScaleFactorTestValue = scale;
        await tester.pumpWidget(_guestApp(initial: route));
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 200));
        expect(
          tester.takeException(),
          isNull,
          reason: '$route width $width scale $scale',
        );
      }
    });
  });
}
