// Browser evidence only. Never imported by the default application entrypoint.
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/auth/secure_token_storage.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

String _asset(String asset) =>
    Uri.base.resolve('assets/assets/images/$asset').toString();

List<Map<String, dynamic>> _garments() => [
  for (final (index, name, category, color, photo) in [
    (1, 'Oat wool coat', 'outerwear', 'Beige', 'discover_item_wool_coat.jpg'),
    (2, 'Tailored layers', 'tops', 'Sand', 'discover_cat_clothing.jpg'),
    (3, 'Low-profile trainers', 'footwear', 'Black', 'discover_item_samba.jpg'),
    (
      4,
      'Everyday watch',
      'accessories',
      'Brown',
      'discover_cat_accessories.jpg',
    ),
  ])
    {
      'id': 'aaaaaaaa-0000-4000-8000-00000000000$index',
      'name': name,
      'category': category,
      'color': color,
      'imageUrl': _asset(photo),
      'imageRef': {'url': _asset(photo), 'downloadUrl': _asset(photo)},
      'reason': 'Included in the isolated outfit fixture.',
    },
];

final _recommendation = <String, dynamic>{
  'title': 'Neutral layers',
  'matchScore': .74,
  'components': _garments(),
  'reasons': [
    'The coat and top use related neutral shades.',
    'The trainers repeat a dark accent.',
  ],
  'colorHarmony': 'Related neutral tones',
  'bodyFit': 'Fit not assessed',
  'occasionMatch': '',
  'styleScoreImpact': '',
  'improvementSuggestion': '',
  'selectedOccasion': 'Casual',
  'selectedMood': 'Relaxed',
  'selectedColorPalette': 'Warm neutrals',
};

Future<http.Response> _fixture(http.Request request) async {
  final path = request.url.path;
  if (path.startsWith('/assets/assets/images/')) {
    final data = await rootBundle.load(
      'assets/images/${request.url.pathSegments.last}',
    );
    return http.Response.bytes(
      data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes),
      200,
    );
  }
  if (request.method != 'GET') return http.Response('{}', 405);
  final Map<String, dynamic>? data = switch (path) {
    '/v1/users/me' => {
      'displayName': 'Avery · Example',
      'version': 1,
      'styleProfile': <String, Object?>{},
      'preferences': {'styleType': 'Classic'},
      'flags': {'hasCompletedOnboarding': true},
    },
    '/v1/learning/summary' => {
      'styleScore': 42,
      'streak': 2,
      'totalSignals': 1,
      'breakdown': {'wardrobePoints': 8, 'savedLookPoints': 0},
    },
    '/v1/wardrobe/items' => {
      'items': _garments(),
      'page': 1,
      'page_size': 20,
      'total': 4,
    },
    '/v1/looks/today' => {
      'title': 'City layers · Example',
      'description': 'A fixture using bundled clothing imagery.',
      'occasion': 'Casual',
      'imageUrl': 'assets/images/wp1_city_layers_v1_768.webp',
      'matchScore': 74,
      'styleScore': 42,
      'wardrobeContext': {'totalItems': 4, 'matchingItems': 4},
      'selectedItemIds': _garments().map((item) => item['id']).toList(),
      'components': _garments(),
      'reasons': ['A neutral palette anchors this example.'],
      'sourceType': 'wardrobe_derived',
      'isPersonalized': true,
    },
    '/v1/events' => {
      'items': [
        {
          'id': 'bbbbbbbb-0000-4000-8000-000000000001',
          'title': 'Team dinner · Example',
          'eventType': 'dinner',
          'eventDate': DateTime.now()
              .add(const Duration(days: 2))
              .toIso8601String()
              .split('T')
              .first,
          'time': '19:00',
        },
      ],
    },
    '/v1/looks/saved' => {'items': <Object>[]},
    _ => null,
  };
  return data == null
      ? http.Response('', 204)
      : http.Response(
          jsonEncode(data),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
}

void main() => http.runWithClient(() async {
  WidgetsFlutterBinding.ensureInitialized();
  LocalStorage.init(prefs: await SharedPreferences.getInstance());
  await SecureTokenStorage.init();
  await AuthSession.saveSession('ui01r-offline-fixture');
  LocalStorage.displayName = 'Avery · Example';
  LocalStorage.isReturningUser = true;
  final router = GoRouter(
    initialLocation: '/home',
    routes: [
      ...buildAppRoutes(),
      GoRoute(
        path: '/example-outfit',
        builder: (context, _) {
          WidgetsBinding.instance.addPostFrameCallback((_) {
            if (!context.mounted) return;
            context.goNamed(
              RouteNames.outfitRecommendation,
              extra: {
                'recommendation': _recommendation,
                'candidates': [
                  {
                    ..._recommendation,
                    'id': 'ui01r-1',
                    'occasion': 'Casual',
                    'snapshot': _recommendation,
                  },
                  {
                    ..._recommendation,
                    'id': 'ui01r-2',
                    'title': 'Neutral layers without the watch',
                    'occasion': 'Casual',
                    'components': _garments().take(3).toList(),
                  },
                ],
                'request': const OutfitGenerateRequest(
                  occasion: 'casual',
                  mood: 'relaxed',
                  fit: 'regular',
                  colorPalette: 'warm_neutrals',
                ).toJson(),
              },
            );
          });
          return const SizedBox.shrink();
        },
      ),
    ],
  );
  runApp(FansivibeApp(router: router));
}, () => MockClient((request) async => _fixture(request)));
