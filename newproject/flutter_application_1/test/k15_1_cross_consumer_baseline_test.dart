import 'package:flutter_test/flutter_test.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/home/presentation/home_screen.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_models.dart';

void main() {
  group('K15.1 Flutter cross-consumer baseline', () {
    test('buildAppRoutes defaults keep all K8-K14 guidance services dormant', () {
      final routes = buildAppRoutes();
      expect(routes, isNotEmpty);
      expect(appRoutes.length, routes.length);

      const defaultHome = HomeScreen();
      expect(defaultHome.trendingRepository, isNull);
      expect(defaultHome.trendIntelligenceServiceFactory, isNull);
    });

    test('TrendEvaluationResult fails closed on knowledge_unavailable and unsupported version', () {
      final unavailable = TrendEvaluationResult.fromJson({
        'contractVersion': 'k14.3.v1',
        'resultType': 'trend_evaluation',
        'status': 'knowledge_unavailable',
        'eligibility': {
          'staticKnowledgeCustomerEligible': false,
          'dynamicObservationsPresent': false,
          'internalEvaluationComplete': false,
          'customerEligible': false,
          'releaseAuthorized': false,
          'reasons': ['k14_trend_evaluation_not_activated_in_production'],
        },
        'limitations': ['K14.3 trend evaluation is dormant and fail-closed.'],
      });
      expect(unavailable.status, 'knowledge_unavailable');
      expect(unavailable.isCustomerPresentable, isFalse);

      expect(
        () => TrendEvaluationResult.fromJson({
          'contractVersion': 'k14.99.v1',
          'resultType': 'trend_evaluation',
          'status': 'ok',
        }),
        throwsA(isA<UnsupportedTrendContractException>()),
      );
    });
  });
}
