// Browser evidence only. Never imported by the default application entrypoint.
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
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
      'reason': 'Pairs with the other neutral pieces in this outfit.',
    },
];

Future<http.Response> _fixture(http.Request request, String state) async {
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
  if (path == '/v1/looks/today') {
    if (state == 'loading') {
      await Future<void>.delayed(const Duration(seconds: 30));
    }
    if (state == 'error') return http.Response('{}', 503);
    if (state == 'unavailable' || state == 'empty-wardrobe') {
      return http.Response('{}', 404);
    }
  }
  final Map<String, dynamic>? data = switch (path) {
    '/v1/users/me' => {
      'displayName': 'Avery',
      'version': 1,
      'styleProfile': <String, Object?>{},
      'preferences': {'styleType': 'Classic'},
      'flags': {'hasCompletedOnboarding': true},
    },
    '/v1/learning/summary' => {
      'styleScore': state == 'new-account' ? 60 : 68,
      'streak': 0,
      'recentSignals': <String>[],
      'breakdown': {
        'base': 60,
        'wardrobePoints': 0,
        'savedPoints': state == 'new-account' ? 0 : 8,
        'total': state == 'new-account' ? 60 : 68,
      },
    },
    '/v1/wardrobe/items' => {
      'items': state == 'empty-wardrobe' || state == 'new-account'
          ? <Map<String, dynamic>>[]
          : _garments(),
      'page': 1,
      'page_size': 20,
      'total': state == 'empty-wardrobe' || state == 'new-account' ? 0 : 4,
    },
    '/v1/looks/today' => {
      'title': 'Soft city layers',
      'description':
          'A wool coat and clean trainers for an easy day in the city.',
      'occasion': 'Casual',
      'imageUrl': 'assets/images/wp1_city_layers_v1_768.webp',
      'matchScore': 74,
      'styleScore': 42,
      'wardrobeContext': {'totalItems': 4, 'matchingItems': 4},
      'selectedItemIds': _garments().map((item) => item['id']).toList(),
      'components': _garments(),
      'reasons': ['The coat and top share a warm neutral palette.'],
      'sourceType': 'wardrobe_derived',
      'isPersonalized': true,
    },
    '/v1/events' => {
      'items': [
        if (state == 'event')
          {
            'id': 'bbbbbbbb-0000-4000-8000-000000000001',
            'title': 'Dinner with friends',
            'eventType': 'dinner',
            'eventDate': DateTime.now()
                .add(const Duration(days: 2))
                .toIso8601String()
                .split('T')
                .first,
            'time': '19:00',
            'location': 'Atelier Nord',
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

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final state = Uri.base.queryParameters['state'] ?? 'daily-look';
  // ignore: invalid_use_of_visible_for_testing_member
  SharedPreferences.setMockInitialValues({});
  LocalStorage.init(prefs: await SharedPreferences.getInstance());
  if (state == 'first-guest' || state == 'returning-guest') {
    LocalStorage.savedLocally = true;
  }
  if (state == 'returning-guest' || state == 'new-account') {
    LocalStorage.onboardingComplete = true;
    LocalStorage.isReturningUser = true;
  }
  if (state == 'returning-guest') LocalStorage.vibe = 'classic';
  if (state != 'first-guest' && state != 'returning-guest') {
    await AuthSession.saveSession('ui03-offline-fixture');
    LocalStorage.displayName = 'Avery';
  }
  final router = GoRouter(initialLocation: '/home', routes: buildAppRoutes());
  http.runWithClient(
    () => runApp(FansivibeApp(router: router)),
    () => MockClient((request) => _fixture(request, state)),
  );
}
