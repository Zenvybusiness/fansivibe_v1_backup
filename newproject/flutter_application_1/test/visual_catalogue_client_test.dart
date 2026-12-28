import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/discover/data/visual_catalogue_client.dart';
import 'package:fansivibe/features/discover/domain/discover_2_session.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/visual_catalogue_section.dart';
import 'package:fansivibe/features/profile/data/saved_looks_client.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

Map<String, dynamic> _canaryPayload() => {
  'total': 1,
  'limit': 20,
  'offset': 0,
  'count': 1,
  'records': [
    {
      'asset_id': 'e2a2a17a-4aae-4796-a66e-55c749790741',
      'title': 'Barber, Men, Beard (Pixabay #8254067)',
      'categories': ['hair'],
      'tags': ['barber', 'men', 'beard'],
      'creator': 'Macroodry',
      'quality_score': 80,
      'image_url':
          'https://example-account.r2.cloudflarestorage.com/fansivibe-media-staging/visuals/pixabay/8254067/original.jpg?X-Amz-Signature=deadbeef',
      'thumbnail_url': null,
      'content_type': 'image/jpeg',
      'provenance': {
        'provider': 'pixabay',
        'source_page_url':
            'https://pixabay.com/photos/barber-men-beard-barbershop-style-8254067/',
        'license_label': 'Free for use under the Pixabay Content License',
        'license_source_url': 'https://pixabay.com/service/license-summary/',
        'attribution_text': 'Photo by Macroodry on Pixabay',
        'rights_status': 'reviewed_no_obvious_issue',
        'reviewed_at': '2026-12-27T00:00:00+00:00',
      },
      'publication_status': 'published',
    },
  ],
};

Map<String, dynamic> _emptyPayload() => {
  'total': 0,
  'limit': 20,
  'offset': 0,
  'count': 0,
  'records': const <dynamic>[],
};

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    await AuthSession.clearSession();
  });

  group('VisualCatalogueClient', () {
    test('requests GET /v1/visual-catalogue?category=hair and maps DTO', () async {
      Uri? captured;
      final client = VisualCatalogueClient(
        client: MockClient((request) async {
          captured = request.url;
          return http.Response(jsonEncode(_canaryPayload()), 200);
        }),
      );
      addTearDown(client.dispose);

      final result = await client.getVisualCatalogue(category: 'hair');
      expect(result.isSuccess, isTrue);
      expect(captured?.path, '/v1/visual-catalogue');
      expect(captured?.queryParameters['category'], 'hair');
      expect(result.page!.total, 1);
      final rec = result.page!.records.single;
      expect(rec.assetId, 'e2a2a17a-4aae-4796-a66e-55c749790741');
      expect(rec.categories, ['hair']);
      expect(rec.creator, 'Macroodry');
      expect(rec.publicationStatus, 'published');
      expect(rec.imageUrl, contains('.r2.cloudflarestorage.com'));
      expect(rec.provenance.provider, 'pixabay');
      expect(rec.provenance.attributionText, 'Photo by Macroodry on Pixabay');
    });

    test('blocks disabled categories without issuing HTTP requests', () async {
      var calls = 0;
      final client = VisualCatalogueClient(
        client: MockClient((_) async {
          calls += 1;
          return http.Response(jsonEncode(_emptyPayload()), 200);
        }),
      );
      addTearDown(client.dispose);

      for (final disabled in ['beard', 'grooming', 'clothing', 'outfit', 'outfits']) {
        final result = await client.getVisualCatalogue(category: disabled);
        expect(result.isSuccess, isFalse);
        expect(result.failure, VisualCatalogueFailure.unsupportedCategory);
      }
      expect(calls, 0);
    });

    test('handles empty accessories and footwear responses', () async {
      final requested = <String?>[];
      final client = VisualCatalogueClient(
        client: MockClient((request) async {
          requested.add(request.url.queryParameters['category']);
          return http.Response(jsonEncode(_emptyPayload()), 200);
        }),
      );
      addTearDown(client.dispose);

      for (final slug in ['accessories', 'footwear']) {
        final result = await client.getVisualCatalogue(category: slug);
        expect(result.isSuccess, isTrue);
        expect(result.page!.records, isEmpty);
      }
      expect(requested, ['accessories', 'footwear']);
    });

    test('maps HTTP and malformed JSON failures safely without throwing', () async {
      final statuses = <int, VisualCatalogueFailure>{
        401: VisualCatalogueFailure.unauthorized,
        422: VisualCatalogueFailure.invalidInput,
        429: VisualCatalogueFailure.rateLimited,
        500: VisualCatalogueFailure.unknown,
      };
      for (final entry in statuses.entries) {
        final client = VisualCatalogueClient(
          client: MockClient((_) async => http.Response('{}', entry.key)),
        );
        final result = await client.getVisualCatalogue(category: 'hair');
        expect(result.failure, entry.value);
        client.dispose();
      }

      final badJsonClient = VisualCatalogueClient(
        client: MockClient((_) async => http.Response('not-json', 200)),
      );
      expect(
        (await badJsonClient.getVisualCatalogue(category: 'hair')).failure,
        VisualCatalogueFailure.networkError,
      );
      badJsonClient.dispose();
    });

    test('feature flag defaults off and stays gated in production', () {
      expect(AppConfig.visualCatalogueEnabled, isFalse);
      expect(AppConfig.visualCatalogueProductionApproved, isFalse);
      expect(
        AppConfig.isFeatureEnabled(
          devFlag: true,
          productionApproval: false,
          production: true,
        ),
        isFalse,
      );
      expect(
        AppConfig.isFeatureEnabled(
          devFlag: true,
          productionApproval: false,
          production: false,
        ),
        isTrue,
      );
    });
  });

  group('VisualCatalogueSection widget', () {
    testWidgets('shows loading skeleton, then renders aligned hair card', (tester) async {
      final completer = Completer<http.Response>();
      final client = VisualCatalogueClient(
        client: MockClient((_) => completer.future),
      );
      addTearDown(client.dispose);

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: VisualCatalogueSection(category: Category.hair, client: client),
          ),
        ),
      );
      expect(find.byType(LinearProgressIndicator), findsOneWidget);
      expect(find.byType(AspectRatio), findsNWidgets(2));

      completer.complete(http.Response(jsonEncode(_canaryPayload()), 200));
      await tester.pumpAndSettle();

      expect(find.text('Published Hair visuals'), findsOneWidget);
      expect(find.text('Barber, Men, Beard (Pixabay #8254067)'), findsOneWidget);
      expect(find.text('Hair · Macroodry'), findsOneWidget);
      expect(find.text('Photo by Macroodry on Pixabay'), findsOneWidget);

      final image = tester.widget<Image>(find.byType(Image));
      expect(image.fit, BoxFit.cover);
      expect(image.alignment, Alignment.topCenter);
      expect(image.semanticLabel, 'Barber, Men, Beard (Pixabay #8254067)');
      expect(image.image, isA<NetworkImage>());

      final ratio = tester.widget<AspectRatio>(find.byType(AspectRatio).first);
      expect(ratio.aspectRatio, 1.05);

      final cardMaterial = tester.widget<Material>(
        find.ancestor(
          of: find.byType(InkWell),
          matching: find.byType(Material),
        ).first,
      );
      expect(cardMaterial.borderRadius, FansivibeRadius.smdBorder);
      expect(cardMaterial.clipBehavior, Clip.antiAlias);
    });

    testWidgets('persists bookmark save, reload, unsave, and opens detail sheet', (tester) async {
      await AuthSession.saveSession('test-user-token');
      addTearDown(() => AuthSession.clearSession());

      const savedUuid = '11111111-2222-3333-4444-555555555555';
      const assetId = 'e2a2a17a-4aae-4796-a66e-55c749790741';
      final methods = <String>[];
      String? sentIdempotencyKey;
      Map<String, dynamic>? sentBody;

      final savedClient = SavedLooksClient(
        client: MockClient((request) async {
          methods.add('${request.method} ${request.url.path}');
          if (request.method == 'GET') {
            return http.Response(
              jsonEncode({'items': const <dynamic>[], 'page': 1, 'page_size': 100, 'total': 0}),
              200,
            );
          }
          if (request.method == 'POST') {
            sentIdempotencyKey = request.headers['Idempotency-Key'];
            sentBody = jsonDecode(request.body) as Map<String, dynamic>;
            return http.Response(
              jsonEncode({
                'id': savedUuid,
                'lookId': null,
                'title': 'Barber, Men, Beard (Pixabay #8254067)',
                'sourceContext': 'hairstyle',
                'snapshot': sentBody!['snapshot'],
                'createdAt': '2026-12-27T15:00:00Z',
              }),
              201,
            );
          }
          if (request.method == 'DELETE') {
            return http.Response('', 204);
          }
          return http.Response('', 500);
        }),
      );
      addTearDown(savedClient.dispose);

      final client = VisualCatalogueClient(
        client: MockClient((_) async => http.Response(jsonEncode(_canaryPayload()), 200)),
      );
      addTearDown(client.dispose);

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SizedBox(
              width: 320,
              child: VisualCatalogueSection(
                category: Category.hair,
                client: client,
                savedLooksClient: savedClient,
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Save persists via POST /v1/looks/saved with deterministic Idempotency-Key.
      final saveBtn = find.byTooltip('Save Barber, Men, Beard (Pixabay #8254067)');
      expect(saveBtn, findsOneWidget);
      await tester.tap(saveBtn);
      await tester.pumpAndSettle();
      expect(sentIdempotencyKey, 'visual-save:$assetId');
      expect(sentBody?['lookId'], isNull);
      expect(sentBody?['sourceContext'], 'hairstyle');
      final sentSnapshot = sentBody?['snapshot'] as Map<String, dynamic>;
      expect(sentSnapshot['kind'], 'visual_catalogue');
      expect(sentSnapshot['visualAssetId'], assetId);
      expect(sentSnapshot['provider'], 'pixabay');
      expect(
        find.byTooltip('Unsave Barber, Men, Beard (Pixabay #8254067)'),
        findsOneWidget,
      );

      // Detail sheet opens cleanly with attribution & license.
      await tester.tap(find.text('Barber, Men, Beard (Pixabay #8254067)'));
      await tester.pumpAndSettle();
      expect(
        find.text('Free for use under the Pixabay Content License'),
        findsOneWidget,
      );

      // Unsave from detail sheet calls DELETE /v1/looks/saved/{id}.
      final detailUnsave = find
          .byTooltip('Unsave Barber, Men, Beard (Pixabay #8254067)')
          .last;
      await tester.ensureVisible(detailUnsave);
      await tester.tap(detailUnsave);
      await tester.pumpAndSettle();
      expect(methods, contains('DELETE /v1/looks/saved/$savedUuid'));
      expect(tester.takeException(), isNull);
    });

    testWidgets('reloads persisted bookmarks and handles unauthenticated + failure safely', (tester) async {
      const savedUuid = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee';
      const assetId = 'e2a2a17a-4aae-4796-a66e-55c749790741';

      // Unauthenticated tap makes zero write requests and shows sign-in message.
      var writeCalls = 0;
      final unauthSavedClient = SavedLooksClient(
        client: MockClient((request) async {
          if (request.method != 'GET') writeCalls += 1;
          return http.Response('', 401);
        }),
      );
      addTearDown(unauthSavedClient.dispose);

      final client = VisualCatalogueClient(
        client: MockClient((_) async => http.Response(jsonEncode(_canaryPayload()), 200)),
      );
      addTearDown(client.dispose);

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: VisualCatalogueSection(
              category: Category.hair,
              client: client,
              savedLooksClient: unauthSavedClient,
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.byTooltip('Save Barber, Men, Beard (Pixabay #8254067)'));
      await tester.pumpAndSettle();
      expect(writeCalls, 0);
      expect(find.text('Sign in to save visuals.'), findsOneWidget);

      // Unmount unauth widget before signing in for the reload sub-check.
      await tester.pumpWidget(const SizedBox.shrink());

      // Authenticated reload marks item saved; DELETE failure keeps saved state.
      await AuthSession.saveSession('test-user-token');
      addTearDown(() => AuthSession.clearSession());
      final failingClient = SavedLooksClient(
        client: MockClient((request) async {
          if (request.method == 'GET') {
            return http.Response(
              jsonEncode({
                'items': [
                  {
                    'id': savedUuid,
                    'lookId': null,
                    'title': 'Barber, Men, Beard (Pixabay #8254067)',
                    'sourceContext': 'hairstyle',
                    'snapshot': {'kind': 'visual_catalogue', 'visualAssetId': assetId},
                    'createdAt': '2026-12-27T15:00:00Z',
                  },
                ],
                'page': 1,
                'page_size': 100,
                'total': 1,
              }),
              200,
            );
          }
          return http.Response('', 500);
        }),
      );
      addTearDown(failingClient.dispose);

      await tester.pumpWidget(
        MaterialApp(
          key: const ValueKey('reloaded'),
          home: Scaffold(
            body: VisualCatalogueSection(
              category: Category.hair,
              client: client,
              savedLooksClient: failingClient,
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      final unsaveBtn = find.byTooltip('Unsave Barber, Men, Beard (Pixabay #8254067)');
      expect(unsaveBtn, findsOneWidget);
      await tester.tap(unsaveBtn);
      await tester.pumpAndSettle();
      expect(find.text('Could not remove saved visual. Please try again.'), findsOneWidget);
      expect(
        find.byTooltip('Unsave Barber, Men, Beard (Pixabay #8254067)'),
        findsOneWidget,
      );
    });

    testWidgets('scrolls horizontally with multiple records', (tester) async {
      final baseRec = (_canaryPayload()['records'] as List).first as Map<String, dynamic>;
      final second = Map<String, dynamic>.from(baseRec)
        ..['asset_id'] = '95b39925-746b-4997-8be1-86987c8369f8'
        ..['title'] = 'Haircut, Taper, Fade (Pixabay #10552935)';
      final multi = {
        'total': 2,
        'limit': 20,
        'offset': 0,
        'count': 2,
        'records': [baseRec, second],
      };
      final client = VisualCatalogueClient(
        client: MockClient((_) async => http.Response(jsonEncode(multi), 200)),
      );
      addTearDown(client.dispose);

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SizedBox(
              width: 320,
              child: VisualCatalogueSection(category: Category.hair, client: client),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.byType(SingleChildScrollView), findsOneWidget);
      expect(find.text('Barber, Men, Beard (Pixabay #8254067)'), findsOneWidget);
      expect(find.text('Haircut, Taper, Fade (Pixabay #10552935)'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });

    testWidgets('shows empty state for accessories and footwear', (tester) async {
      final client = VisualCatalogueClient(
        client: MockClient((_) async => http.Response(jsonEncode(_emptyPayload()), 200)),
      );
      addTearDown(client.dispose);

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: VisualCatalogueSection(
              category: Category.accessories,
              client: client,
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('No published accessories visuals yet.'), findsOneWidget);

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: VisualCatalogueSection(
              category: Category.footwear,
              client: client,
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('No published footwear visuals yet.'), findsOneWidget);
    });

    testWidgets('shows error state and retries successfully', (tester) async {
      var attempt = 0;
      final client = VisualCatalogueClient(
        client: MockClient((_) async {
          attempt += 1;
          if (attempt == 1) return http.Response('err', 500);
          return http.Response(jsonEncode(_emptyPayload()), 200);
        }),
      );
      addTearDown(client.dispose);

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: VisualCatalogueSection(category: Category.hair, client: client),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Could not load published hair visuals.'), findsOneWidget);

      await tester.tap(find.text('Retry'));
      await tester.pumpAndSettle();
      expect(find.text('No published hair visuals yet.'), findsOneWidget);
    });

    testWidgets('keeps disabled categories inactive and flag-gated off', (tester) async {
      var calls = 0;
      final client = VisualCatalogueClient(
        client: MockClient((_) async {
          calls += 1;
          return http.Response(jsonEncode(_emptyPayload()), 200);
        }),
      );
      addTearDown(client.dispose);

      for (final cat in [Category.beard, Category.grooming, Category.clothing, Category.outfits]) {
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(body: VisualCatalogueSection(category: cat, client: client)),
          ),
        );
        await tester.pump();
      }
      expect(calls, 0);

      await tester.pumpWidget(
        MaterialApp(
          home: DiscoverCategoryScreen(
            entryPoint: DiscoverCategoryEntryPoint.hairstyles,
            session: DiscoverySession(),
            visualCatalogueEnabled: false,
            visualCatalogueClient: client,
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(calls, 0);
      expect(find.text('Published Hair visuals'), findsNothing);
    });
  });
}
