// Development-only runnable candidate for D03-R1 / D03-R4:
// Current integrated Discover landing page connected to all ten
// category-specific Discover 2.0 experiences and prototype catalogue fixtures.
//
// Launch:
//   flutter run -d chrome --target=tool/d03_r1_discover_candidate.dart
//   flutter run -d <device-id> --target=tool/d03_r1_discover_candidate.dart
import 'dart:convert';

import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

const List<Map<String, dynamic>> _prototypeCatalogEntries = [
  {
    'id': 'effortless',
    'title': 'Effortless Refinement',
    'description': 'Quiet neutrals and clean tailored proportions.',
    'matchScore': 92,
    'reasons': ['Clean tonal layering', 'Balanced silhouette'],
    'imageUrl': 'assets/images/discover_hero_quiet_luxury.jpg',
    'stylingTips':
        'Pair a fine-gauge knit with pleated wool trousers and matte leather loafers.',
    'maintenance': 'Brush wool gently after wear; steam between outings.',
    'bestFor': 'Smart casual meetings, gallery visits, and evening dinners',
  },
  {
    'id': 'textured_quiff',
    'title': 'Textured Quiff',
    'description': 'Modern volume on top with natural movement.',
    'matchScore': 94,
    'reasons': [
      'Vertical dimension balances facial proportions',
      'Matte textured finish keeps the silhouette contemporary',
    ],
    'imageUrl': 'assets/images/discover_cat_hairstyles.jpg',
    'stylingTips':
        'Apply volumizing mousse to damp hair, blow-dry upward, and finish with matte clay.',
    'maintenance': 'Medium · Trim every 4-5 weeks',
    'bestFor': 'Oval, Heart, and Rectangle face shapes',
  },
  {
    'id': 'structured_goatee',
    'title': 'Structured Goatee',
    'description': 'Defined chin and mustache contour with clean cheeks.',
    'matchScore': 89,
    'reasons': ['Sharpens jawline focus', 'Clean cheek contrast'],
    'imageUrl': 'assets/images/discover_cat_beards.jpg',
    'stylingTips':
        'Keep cheek lines clean with a precision trimmer and blend the chin taper.',
    'maintenance': 'Low-Medium · Edge every 3-4 days',
    'bestFor': 'Round and Square jawlines',
  },
  {
    'id': 'urban_minimal',
    'title': 'Urban Minimal',
    'description': 'Monochrome utility layers with architectural drape.',
    'matchScore': 90,
    'reasons': ['Structured outer layer', 'Tonal monochrome contrast'],
    'imageUrl': 'assets/images/discover_look_urban_minimal.jpg',
    'stylingTips':
        'Keep hardware minimal and anchor wide trousers with clean leather sneakers.',
    'maintenance': 'Spot clean outerwear; hang on wide wooden hangers.',
    'bestFor': 'City commutes, creative studios, and weekend travel',
  },
  {
    'id': 'modern_classics',
    'title': 'Modern Classics',
    'description': 'Timeless tailoring softened with relaxed knitwear.',
    'matchScore': 88,
    'reasons': ['Versatile neutral palette', 'Structured shoulder line'],
    'imageUrl': 'assets/images/discover_look_modern_classics.jpg',
    'stylingTips':
        'Layer a lightweight merino crew neck beneath an unstructured blazer.',
    'maintenance': 'Dry clean blazer seasonally; fold knitwear flat.',
    'bestFor': 'Workdays, interviews, and smart-casual occasions',
  },
  {
    'id': 'street_uniform',
    'title': 'Weekend Street Uniform',
    'description': 'Relaxed denim and heavyweight jersey proportions.',
    'matchScore': 86,
    'reasons': ['Relaxed everyday comfort', 'High-contrast texture mix'],
    'imageUrl': 'assets/images/editorial_look_streetwear.jpg',
    'stylingTips':
        'Cuff raw denim once above low-profile court sneakers for clean proportions.',
    'maintenance': 'Cold wash jersey inside out; air dry.',
    'bestFor': 'Weekend errands, coffee runs, and casual evenings',
  },
];

Future<http.Response> _mockCandidateResponse(http.Request request) async {
  final path = request.url.path;
  if (path == '/v1/looks') {
    final query = request.url.queryParameters;
    if (query.containsKey('occasion') ||
        query.containsKey('style') ||
        query.containsKey('fit')) {
      return http.Response(
        jsonEncode({
          'detail': 'Filters are not supported on the prototype catalogue.',
        }),
        422,
      );
    }
    final cursor = query['cursor'];
    final slice = cursor == 'page_2'
        ? _prototypeCatalogEntries.sublist(4)
        : _prototypeCatalogEntries.sublist(0, 4);
    final hasMore = cursor != 'page_2';
    return http.Response(
      jsonEncode({
        'items': slice
            .map(
              (e) => {
                'id': e['id'],
                'title': e['title'],
                'description': e['description'],
                'matchScore': e['matchScore'],
                'reasons': e['reasons'],
                'imageUrl': e['imageUrl'],
              },
            )
            .toList(),
        'has_more': hasMore,
        'next_cursor': hasMore ? 'page_2' : null,
      }),
      200,
    );
  }
  if (path.startsWith('/v1/looks/') && path != '/v1/looks/for-you') {
    final id = path.substring('/v1/looks/'.length);
    for (final entry in _prototypeCatalogEntries) {
      if (entry['id'] == id) {
        return http.Response(jsonEncode(entry), 200);
      }
    }
    return http.Response(jsonEncode({'detail': 'Not found'}), 404);
  }
  if (path == '/v1/looks/for-you') {
    return http.Response(
      jsonEncode({
        'items': _prototypeCatalogEntries
            .sublist(1, 3)
            .map(
              (e) => {
                'id': e['id'],
                'title': e['title'],
                'description': e['description'],
                'matchScore': e['matchScore'],
                'reasons': e['reasons'],
                'imageUrl': e['imageUrl'],
              },
            )
            .toList(),
        'has_more': false,
        'next_cursor': null,
        'personalized': true,
      }),
      200,
    );
  }
  if (path == '/v1/discovery/for-you') {
    return http.Response(
      jsonEncode({
        'items': [
          {
            'id': 'prod_linen_shirt',
            'title': 'Relaxed Linen Oxford',
            'brand': 'Atelier Essential',
            'category': 'tops',
            'price': 3499,
            'currency': 'INR',
            'availability': true,
            'imageUrls': ['assets/images/discover_cat_clothing.jpg'],
            'isSynthetic': true,
            'isFixture': true,
            'score': 92,
            'rank': 1,
            'scoreBreakdown': {
              'preferenceMatch': 28,
              'styleProfileMatch': 24,
              'wardrobeComplementarity': 20,
              'budgetAvailability': 20,
              'totalScore': 92,
            },
            'explanation': {
              'summary': 'Matches your preferred tops category.',
              'reasons': ['Category match: tops', 'Natural breathable linen'],
              'provenance': 'synthetic_fixture',
              'isSyntheticFixture': true,
            },
          },
          {
            'id': 'prod_wool_coat',
            'title': 'Tailored Camel Overcoat',
            'brand': 'Studio Atelier',
            'category': 'outerwear',
            'price': 11999,
            'currency': 'INR',
            'availability': true,
            'imageUrls': ['assets/images/discover_item_wool_coat.jpg'],
            'isSynthetic': true,
            'isFixture': true,
            'score': 88,
            'rank': 2,
            'scoreBreakdown': {
              'preferenceMatch': 26,
              'styleProfileMatch': 22,
              'wardrobeComplementarity': 20,
              'budgetAvailability': 20,
              'totalScore': 88,
            },
            'explanation': {
              'summary': 'Structured outerwear for smart-casual layering.',
              'reasons': ['Category match: outerwear', 'Neutral camel tone'],
              'provenance': 'synthetic_fixture',
              'isSyntheticFixture': true,
            },
          },
        ],
        'totalCount': 2,
        'page': 1,
        'pageSize': 20,
        'totalPages': 1,
        'hasNext': false,
        'hasPrev': false,
        'isPersonalized': true,
        'appliedContext': {
          'isGuest': false,
          'userId': 'd03-r4-candidate-demo',
          'hasWardrobe': true,
          'styleType': 'Minimalist Tailoring',
        },
      }),
      200,
    );
  }
  if (path == '/v1/discovery/looks/complete') {
    return http.Response(
      jsonEncode({
        'looks': [
          {
            'lookId': 'look_wardrobe_1',
            'totalCatalogPrice': 11999,
            'currency': 'INR',
            'compatibilityScore': 91,
            'compatibilityBreakdown': {
              'categoryCompleteness': 30,
              'colorHarmony': 22,
              'materialConsistency': 20,
              'styleConceptMatch': 10,
              'silhouetteFormality': 9,
              'totalScore': 91,
            },
            'wardrobeItemCount': 2,
            'catalogItemCount': 1,
            'isWardrobeAware': true,
            'containsSyntheticFixtures': true,
            'slots': {
              'tops': {
                'itemId': 'w1',
                'source': 'wardrobe',
                'title': 'Navy Merino Crew Neck',
                'category': 'tops',
              },
              'outerwear': {
                'itemId': 'prod_wool_coat',
                'source': 'catalog',
                'title': 'Tailored Camel Overcoat',
                'category': 'outerwear',
                'price': 11999,
                'currency': 'INR',
              },
            },
            'explanation': {
              'summary': 'Smart Casual Layering · 2 owned pieces',
              'isSyntheticFixture': true,
              'isWardrobeAware': true,
            },
          },
        ],
        'totalLooks': 1,
        'isWardrobeAware': true,
        'containsSyntheticFixtures': true,
      }),
      200,
    );
  }
  if (path.startsWith('/v1/discovery/products/') && path.endsWith('/offers')) {
    return http.Response(
      jsonEncode({
        'productId': 'prod_linen_shirt',
        'offers': <Object>[],
        'isSyntheticFixture': true,
      }),
      200,
    );
  }
  return http.Response(jsonEncode({'items': <Object>[]}), 200);
}

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  if (!AuthSession.isAuthenticated) {
    AuthSession.saveSession('d03-r4-candidate-demo');
  }
  final dark = Uri.base.queryParameters['theme'] == 'dark';
  http.runWithClient(
    () => runApp(D03R1DiscoverCandidateApp(initialDark: dark)),
    () => MockClient(_mockCandidateResponse),
  );
}

class D03R1DiscoverCandidateApp extends StatefulWidget {
  const D03R1DiscoverCandidateApp({super.key, this.initialDark = false});

  final bool initialDark;

  @override
  State<D03R1DiscoverCandidateApp> createState() =>
      _D03R1DiscoverCandidateAppState();
}

class _D03R1DiscoverCandidateAppState extends State<D03R1DiscoverCandidateApp> {
  late bool _dark = widget.initialDark;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Fansivibe D03-R4 Discover Candidate',
      theme: FansivibeTheme.lightTheme,
      darkTheme: FansivibeTheme.darkTheme,
      themeMode: _dark ? ThemeMode.dark : ThemeMode.light,
      home: Stack(
        children: [
          DiscoverScreen(
            repository: DiscoverRepositoryImpl(),
            enableCategoryExperience: true,
            isPrototypeCatalogFeed: true,
          ),
          Positioned(
            right: 12,
            bottom: 12,
            child: SafeArea(
              child: FloatingActionButton.small(
                heroTag: 'd03_r1_theme_toggle',
                tooltip: _dark
                    ? 'Switch to light theme'
                    : 'Switch to dark theme',
                onPressed: () => setState(() => _dark = !_dark),
                child: Icon(_dark ? Icons.light_mode : Icons.dark_mode),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
