import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/home/data/style_progress_client.dart';
import 'package:fansivibe/features/home/domain/home_style_progress.dart';
import 'package:fansivibe/features/profile/presentation/style_progress_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Map<String, dynamic> _unifiedJson() => {
  'dataStatus': 'available',
  'customerStateKind': 'active_prep',
  'dependencyStatuses': <dynamic>[],
  'measures': <String, dynamic>{'reportedActionsActive': 2},
  'roadmap': <String, dynamic>{},
  'nextActions': <dynamic>[],
  'weeklyReview': null,
  'milestones': <dynamic>[],
  'growth': {
    'metrics': [
      {
        'metricKey': 'looks_tried',
        'title': 'Looks tried',
        'count': 2,
        'available': true,
        'qualifyingEvidence': 'Confirmed executions',
        'exclusions': 'Withdrawn actions',
      },
      {
        'metricKey': 'outfits_created',
        'title': 'Outfits created',
        'count': 0,
        'available': false,
        'qualifyingEvidence': 'Saved outfit looks',
        'exclusions': 'Drafts',
      },
    ],
    'domains': [
      {
        'domainKey': 'goal_progress',
        'title': 'Goal progress',
        'state': 'developing',
        'evidence': '2 of 3 goals completed.',
      },
    ],
    'achievements': [
      {
        'achievementId': 'first_look_tried',
        'title': 'First look tried',
        'qualified': true,
        'achievedAt': '2026-02-01T10:00:00Z',
        'achievedDateKnown': true,
        'supportingRecordId': 'action-1',
        'reconciliation': 'Reconciles when the action is withdrawn.',
      },
      {
        'achievementId': 'goal_completed',
        'title': 'Goal completed',
        'qualified': false,
        'achievedDateKnown': false,
        'reconciliation': 'Reconciles when a goal is reopened.',
      },
    ],
  },
};

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('growth-test-token');
  });

  test('the growth projection parses metrics, domains and achievements', () {
    final snapshot = HomeUnifiedProgressSnapshot.fromApiJson(
      _unifiedJson(),
      epoch: 1,
    )!;
    final growth = snapshot.growth!;
    expect(growth.metrics.first.count, 2);
    expect(
      growth.metrics.firstWhere((m) => m.metricKey == 'outfits_created').available,
      isFalse,
    );
    expect(growth.domains.single.state, 'developing');
    expect(growth.qualifiedAchievements.single.achievementId, 'first_look_tried');
  });

  testWidgets('the Profile progress screen shows only verified achievements', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: FansivibeTheme.lightTheme,
        home: StyleProgressScreen(
          client: StyleProgressClient(
            client: MockClient(
              (request) async => http.Response(jsonEncode(_unifiedJson()), 200),
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Looks tried: 2'), findsOneWidget);
    expect(find.text('Outfits created: unavailable'), findsOneWidget);
    expect(find.text('Goal progress'), findsOneWidget);
    expect(find.textContaining('Earned 2026-02-01'), findsOneWidget);
    expect(find.textContaining('Not yet'), findsOneWidget);
  });

  testWidgets('a failed load is shown honestly with a retry', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: FansivibeTheme.lightTheme,
        home: StyleProgressScreen(
          client: StyleProgressClient(
            client: MockClient((request) async => http.Response('{}', 500)),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Could not load'), findsOneWidget);
    expect(find.text('Retry'), findsOneWidget);
  });
}
