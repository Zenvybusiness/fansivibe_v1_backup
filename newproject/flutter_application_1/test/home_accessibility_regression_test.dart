import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/home/data/today_look_models.dart';
import 'package:fansivibe/features/home/data/today_look_repository.dart';
import 'package:fansivibe/features/home/presentation/home_screen.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/learning/learning_summary.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/user_session.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _EstablishedSummaryRepository implements LearningSummaryRepository {
  @override
  Future<LearningSummary?> getSummary() async => const LearningSummary(
    styleScore: 73,
    breakdown: LearningSummaryBreakdown(
      base: 60,
      wardrobePoints: 5,
      savedPoints: 8,
      total: 73,
    ),
    streak: 5,
    recentSignals: ['backend-signal-1'],
  );
}

class _NewUserSummaryRepository implements LearningSummaryRepository {
  @override
  Future<LearningSummary?> getSummary() async => const LearningSummary(
    styleScore: 60,
    breakdown: LearningSummaryBreakdown(
      base: 60,
      wardrobePoints: 0,
      savedPoints: 0,
      total: 60,
    ),
    streak: 0,
    recentSignals: [],
  );
}

class _FakeTodayLookRepository implements TodayLookRepository {
  @override
  Future<TodayLookResult> getTodayLook({
    String? city,
    double? latitude,
    double? longitude,
  }) async => TodayLookResult.available(
    TodayLook.fromJson({
      'title': 'City Layers',
      'occasion': 'work',
      'description': 'Layered neutrals built from owned staples.',
      'matchScore': 84,
      'styleScore': 84,
      'components': [
        {
          'id': '78ff3686-c950-4cd6-84c3-7e18d6634dfa',
          'name': 'Camel Overcoat',
          'category': 'outerwear',
          'color': 'Camel',
        },
      ],
      'reasons': ['Picked for a work occasion'],
      'wardrobeContext': {'totalItems': 2, 'matchingItems': 2},
      'alternatives': <Map<String, dynamic>>[],
      'selectedItemIds': ['78ff3686-c950-4cd6-84c3-7e18d6634dfa'],
    }),
  );

  @override
  Future<TodayLookResult> regenerateTodayLook({
    String? seed,
    String? city,
    double? latitude,
    double? longitude,
  }) async => getTodayLook(city: city, latitude: latitude, longitude: longitude);

  @override
  Future<SavedTodayLook?> saveTodayLook({
    String? lookId,
    required String title,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  }) async => null;
}

class _FakeWardrobeRepository extends WardrobeRepositoryImpl {
  @override
  Future<WardrobeInsightData?> getInsight() async => WardrobeInsightData.mock;
}

void main() {
  Future<void> initEnv(WidgetTester tester, double scale, {bool auth = true}) async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    UserSession.displayName = auth ? 'Alex Rivera' : null;
    UserSession.hasSavedWardrobeItem = false;
    LocalStorage.savedLookIds = [];
    LearningService.instance.resetForTest();
    AuthSession.resetForTest();
    if (auth) {
      await AuthSession.saveSession('home-a11y-token');
    }
    tester.view.physicalSize = const Size(390 * 2, 844 * 2);
    tester.view.devicePixelRatio = 2.0;
    tester.platformDispatcher.textScaleFactorTestValue = scale;
  }

  void resetEnv(WidgetTester tester) {
    tester.platformDispatcher.clearTextScaleFactorTestValue();
    tester.view.resetPhysicalSize();
    tester.view.resetDevicePixelRatio();
    AuthSession.resetForTest();
  }

  for (final scale in [1.75, 2.0]) {
    testWidgets('Full MainShell + HomeScreen (guest) at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale, auth: false);
      addTearDown(() => resetEnv(tester));
      await tester.pumpWidget(
        FansivibeApp(
          router: GoRouter(initialLocation: '/home', routes: appRoutes),
        ),
      );
      await tester.pumpAndSettle();
      final scrollables = find.byType(Scrollable);
      if (scrollables.evaluate().isNotEmpty) {
        await tester.drag(scrollables.first, const Offset(0, -1200));
        await tester.pumpAndSettle();
      }
    });

    testWidgets('Established HomeScreen at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale, auth: true);
      addTearDown(() => resetEnv(tester));
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: HomeScreen(
              summaryRepository: _EstablishedSummaryRepository(),
              todayLookRepository: _FakeTodayLookRepository(),
              wardrobeRepository: _FakeWardrobeRepository(),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      final scrollables = find.byType(Scrollable);
      if (scrollables.evaluate().isNotEmpty) {
        await tester.drag(scrollables.first, const Offset(0, -1200));
        await tester.pumpAndSettle();
      }
    });

    testWidgets('New-user HomeScreen at ${scale}x has no overflow', (
      tester,
    ) async {
      await initEnv(tester, scale, auth: true);
      addTearDown(() => resetEnv(tester));
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: HomeScreen(
              summaryRepository: _NewUserSummaryRepository(),
              todayLookRepository: _FakeTodayLookRepository(),
              wardrobeRepository: _FakeWardrobeRepository(),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      final scrollables = find.byType(Scrollable);
      if (scrollables.evaluate().isNotEmpty) {
        await tester.drag(scrollables.first, const Offset(0, -1200));
        await tester.pumpAndSettle();
      }
    });
  }
}
