import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';

class _FakeSession extends ChangeNotifier {
  HomeCustomer customer = (
    authenticated: true,
    epoch: 1,
    name: 'User A',
  );

  void switchTo(HomeCustomer next) {
    customer = next;
    notifyListeners();
  }
}

class _FakeHomeRepo implements HomeExperienceRepository {
  @override
  Future<HomeSummary> read(HomeSource source, HomeCustomer customer) async =>
      HomeSummary.empty(DateTime(2026, 12, 16));
}

class _FakeUnifiedPort
    implements HomeStyleProgressPort, HomeRoutinesPort, HomeUnifiedProgressPort {
  Completer<HomeUnifiedProgressSnapshot>? holdLoad;
  HomeUnifiedProgressSnapshot? nextSnapshot;
  int loadCalls = 0;
  int? lastWeekOffset;
  Set<String> lastDismissed = const {};

  @override
  Future<HomeStyleProgressSnapshot> loadProgress({required int epoch}) async =>
      HomeStyleProgressSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        profileVersion: 1,
        goals: const [],
      );

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleGoal>> createGoal({
    required int epoch,
    required int expectedVersion,
    required String category,
    required String desiredOutcome,
    HomeGoalPriority? priority,
    int? priorityRank,
    String? targetDate,
    String? idempotencyKey,
  }) async =>
      const HomeStyleProgressMutationResult(ok: false);

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleGoal>> updateGoal({
    required int epoch,
    required String goalId,
    required int expectedVersion,
    String? desiredOutcome,
    HomeGoalStatus? status,
    HomeGoalPriority? priority,
    int? priorityRank,
  }) async =>
      const HomeStyleProgressMutationResult(ok: false);

  @override
  Future<
    HomeStyleProgressMutationResult<
      ({HomePreparationProgress progress, HomePreparationTask task})
    >
  >
  createTask({
    required int epoch,
    required String goalId,
    required String title,
    String? description,
    String? idempotencyKey,
  }) async =>
      const HomeStyleProgressMutationResult(ok: false);

  @override
  Future<
    HomeStyleProgressMutationResult<
      ({HomePreparationProgress progress, HomePreparationTask task})
    >
  >
  updateTask({
    required int epoch,
    required String taskId,
    required int expectedVersion,
    String? title,
    bool? isCompleted,
    String? lifecycleState,
  }) async =>
      const HomeStyleProgressMutationResult(ok: false);

  @override
  Future<HomeRoutinesSnapshot> loadRoutines({required int epoch}) async =>
      HomeRoutinesSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        routines: const [
          HomeStyleRoutine(
            routineId: 'r-1',
            title: 'Haircut upkeep',
            domain: 'hair',
            source: 'user',
            explicitlyAccepted: true,
            lifecycleState: HomeRoutineLifecycle.active,
            timezone: 'UTC',
            currentScheduleRevision: 1,
            scheduleRevisions: [
              HomeScheduleRevision(
                revision: 1,
                kind: HomeScheduleKind.weekly,
                weekdays: [1],
                effectiveFrom: '2026-12-01',
              ),
            ],
            startedOn: '2026-12-01',
            version: 1,
            streak: HomeRoutineStreak(
              currentStreak: 1,
              longestStreak: 1,
              completedEligiblePeriods: 1,
              missedEligiblePeriods: 0,
              openCurrentPeriod: false,
              todayEligible: false,
              todayCompleted: false,
              weeklySummary: HomeWeeklyActivity(
                weekStart: '2026-12-14',
                weekEnd: '2026-12-20',
                scheduledDays: 1,
                completedDays: 1,
                missedDays: 0,
                openDays: 0,
                completedDates: ['2026-12-14'],
              ),
            ),
            recentCheckIns: [],
            linkedResourceId: 'act-1',
            linkedResourceType: 'reported_action',
            linkedResourceStatus: 'withdrawn',
          ),
        ],
      );

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleRoutine>> createRoutine({
    required int epoch,
    required String title,
    String? description,
    required String domain,
    required HomeScheduleKind scheduleKind,
    List<int>? weekdays,
    String timezone = 'UTC',
    String? goalId,
    String? linkedResourceId,
    String? linkedResourceType,
    String? linkedResourceRevision,
    String? idempotencyKey,
  }) async =>
      const HomeStyleProgressMutationResult(ok: false);

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleRoutine>> updateRoutine({
    required int epoch,
    required String routineId,
    required int expectedVersion,
    String? title,
    String? description,
    HomeRoutineLifecycle? lifecycleState,
    HomeScheduleKind? scheduleKind,
    List<int>? weekdays,
    String? timezone,
  }) async =>
      const HomeStyleProgressMutationResult(ok: false);

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleRoutine>> recordCheckIn({
    required int epoch,
    required String routineId,
    required String action,
    String? scheduledDate,
    String? correctionReason,
    String? idempotencyKey,
  }) async =>
      const HomeStyleProgressMutationResult(ok: false);

  @override
  Future<HomeUnifiedProgressSnapshot> loadUnifiedProgress({
    required int epoch,
    int weekOffset = 0,
    Set<String> dismissedKeys = const {},
    String? explicitIntention,
  }) async {
    loadCalls++;
    lastWeekOffset = weekOffset;
    lastDismissed = dismissedKeys;
    if (holdLoad != null) {
      return holdLoad!.future;
    }
    return nextSnapshot ??
        HomeUnifiedProgressSnapshot.fromApiJson(
          _apiPayload(weekOffset: weekOffset),
          epoch: epoch,
        )!;
  }

  @override
  Future<HomeWeeklyReview?> loadWeeklyReview({
    required int epoch,
    required int weekOffset,
  }) async =>
      null;
}

Map<String, dynamic> _apiPayload({
  String dataStatus = 'available',
  String stateKind = 'active_prep',
  int weekOffset = 0,
}) => {
  'dataStatus': dataStatus,
  'customerStateKind': stateKind,
  'dependencyStatuses': [
    {'domain': 'goals', 'status': 'available'},
    if (dataStatus == 'partial')
      {'domain': 'routines', 'status': 'unavailable', 'detail': 'read_failed'},
  ],
  'measures': {
    'activeGoals': 1,
    'pausedGoals': 0,
    'completedGoals': 0,
    'prepTasksCompleted': 1,
    'prepTasksTotal': 2,
    'activeRoutines': 1,
    'pausedRoutines': 0,
    'routinesEligibleToday': 1,
    'routinesCompletedToday': 0,
    'bestCurrentRoutineStreak': 2,
    'activeChallenges': 1,
    'completedChallenges': 0,
    'eligibleChallengeSuggestions': 1,
    'reportedActionsActive': 1,
    'actionsAwaitingReflection': 1,
    'outcomeReflectionsActive': 0,
  },
  'roadmap': {
    'currentFocusGoalId': 'g-1',
    'activeGoals': [
      {
        'goalId': 'g-1',
        'category': 'hairstyle',
        'title': 'Clean tapered crop',
        'status': 'active',
        'priorityRank': 1,
        'prepCompleted': 1,
        'prepTotal': 2,
        'isAcceptedGoal': true,
        'isCurrentFocus': true,
      },
    ],
    'pausedGoals': const <Map<String, dynamic>>[],
    'completedGoals': const <Map<String, dynamic>>[],
    'optionalDirections': [
      {
        'directionId': 'explore_challenges',
        'title': 'Optional style challenges available',
        'description': 'Browse optional challenges.',
        'destination': 'style_progress_goals',
        'isAcceptedGoal': false,
      },
    ],
    'hasUnfinishedPreparation': true,
  },
  'nextActions': [
    {
      'actionKey': 'prep_task:t-2',
      'priorityTier': 3,
      'kind': 'complete_preparation_task',
      'title': 'Next prep step: Confirm side length',
      'description': "Part of your active goal 'Clean tapered crop'.",
      'destination': 'style_progress_goals',
      'supportingRecordId': 't-2',
      'supportingRecordType': 'preparation_task',
      'dismissible': true,
    },
  ],
  'weeklyReview': {
    'weekOffset': weekOffset,
    'weekStart': weekOffset == 0 ? '2026-12-14' : '2026-12-07',
    'weekEnd': weekOffset == 0 ? '2026-12-20' : '2026-12-13',
    'reviewTimezone': 'America/New_York',
    'isCurrentWeek': weekOffset == 0,
    'isIncompleteWeek': weekOffset == 0,
    'periodLabel': weekOffset == 0
        ? 'Current week (in progress) · 2026-12-14 to 2026-12-20'
        : 'Week of 2026-12-07 to 2026-12-13',
    'dataStatus': 'available',
    'metrics': [
      {
        'metricKey': 'prep_tasks_completed',
        'label': 'Preparation tasks completed',
        'count': weekOffset == 0 ? 1 : 3,
        'countingUnit': 'tasks',
        'isSelfReported': false,
      },
    ],
    'limitations': const <String>[],
    'reflection': {
      'persistenceAvailable': false,
      'prompts': ['What worked well?', 'What needs adjustment?', 'What matters next?'],
      'statusMessage': 'Weekly reflection storage is not yet enabled.',
    },
  },
  'milestones': [
    {
      'milestoneId': 'first_explicit_goal',
      'revision': 1,
      'title': 'First explicit style goal',
      'purpose': 'Marks first goal.',
      'qualifyingEvidence': 'At least one goal.',
      'scope': 'current_state',
      'reconciliationRule': 'Reconciles if cancelled.',
      'safeWording': 'You set a clear personal style goal.',
      'qualified': true,
      'achievedAt': null,
      'achievedDateKnown': false,
      'supportingRecordId': 'g-1',
    },
  ],
};

void main() {
  test('API payload parsing, adaptive summary states, account switch, and late response guard', () async {
    final session = _FakeSession();
    final port = _FakeUnifiedPort();
    final ctrl = HomeExperienceController(
      repository: _FakeHomeRepo(),
      currentCustomer: () => session.customer,
      sessionChanges: session,
      progressPort: port,
    );

    // 1. Hold load across account switch -> late response from epoch 1 must be rejected
    final held = Completer<HomeUnifiedProgressSnapshot>();
    port.holdLoad = held;
    final loadFuture = ctrl.retryUnifiedProgress();
    session.switchTo(
      (authenticated: true, epoch: 2, name: 'User B'),
    );
    expect(ctrl.unifiedProgress, isNull);
    held.complete(
      HomeUnifiedProgressSnapshot.fromApiJson(_apiPayload(), epoch: 1)!,
    );
    await loadFuture;
    expect(ctrl.unifiedProgress, isNull);

    // 2. Load for epoch 2 succeeds & produces accurate adaptive summary
    port.holdLoad = null;
    await ctrl.retryUnifiedProgress();
    expect(ctrl.unifiedProgress, isNotNull);
    expect(ctrl.adaptiveProgressSummary.stateKind, 'active_prep');
    expect(ctrl.adaptiveProgressSummary.headline, '1/2 preparation steps ready');

    // 3. Dismiss next action passes key to port
    await ctrl.dismissNextUsefulAction('prep_task:t-2');
    expect(port.lastDismissed, contains('prep_task:t-2'));

    // 4. Week offset selection updates weekly review
    await ctrl.selectWeeklyReviewOffset(1);
    expect(port.lastWeekOffset, 1);
    expect(ctrl.unifiedProgress!.weeklyReview!.isCurrentWeek, isFalse);

    // 5. Logout clears unified state
    session.switchTo((authenticated: false, epoch: 3, name: null));
    expect(ctrl.unifiedProgress, isNull);
    expect(ctrl.weeklyReviewWeekOffset, 0);
    expect(ctrl.dismissedNextActionKeys, isEmpty);
    ctrl.dispose();
  });

  testWidgets('HomeProgressWorkspace renders Overview, Habits withdrawn note, and Journey Weekly Review & Milestones cleanly', (tester) async {
    final session = _FakeSession();
    final port = _FakeUnifiedPort()
      ..nextSnapshot = HomeUnifiedProgressSnapshot.fromApiJson(
        _apiPayload(dataStatus: 'partial'),
        epoch: 1,
      );
    final ctrl = HomeExperienceController(
      repository: _FakeHomeRepo(),
      currentCustomer: () => session.customer,
      sessionChanges: session,
      progressPort: port,
    );
    await ctrl.retry(HomeSource.progress);

    await tester.pumpWidget(
      MaterialApp(
        home: MediaQuery(
          data: const MediaQueryData(
            size: Size(320, 640),
            textScaler: TextScaler.linear(1.65),
          ),
          child: HomeProgressWorkspace(controller: ctrl),
        ),
      ),
    );
    await tester.pumpAndSettle();

    // Overview shows Next Useful Action, Roadmap, Optional Direction, Milestone, Weekly Review entry, and Partial notice
    expect(find.textContaining('Some progress sources are temporarily unavailable'), findsOneWidget);
    expect(find.text('NEXT USEFUL ACTION'), findsOneWidget);
    expect(find.text('Next prep step: Confirm side length'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('PERSONAL ROADMAP'), 200);
    expect(find.text('PERSONAL ROADMAP'), findsOneWidget);
    expect(find.textContaining('Optional direction (not an accepted goal)'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('Milestone: First explicit style goal'), 200);
    expect(find.text('Milestone: First explicit style goal'), findsOneWidget);

    // Scroll back up to switch to Habits -> shows withdrawn-action dependent maintenance note
    await tester.scrollUntilVisible(find.text('Habits'), -200);
    await tester.tap(find.text('Habits'));
    await tester.pumpAndSettle();
    expect(find.text('Linked reported action was withdrawn.'), findsOneWidget);

    // Switch to Journey -> shows Weekly Review, reflection notice, and Milestone with unknown date
    await tester.tap(find.text('Journey'));
    await tester.pumpAndSettle();
    expect(find.text('WEEKLY REVIEW'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Weekly reflection storage is not yet enabled.'),
      200,
    );
    expect(find.text('Weekly reflection storage is not yet enabled.'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('QUALIFIED MILESTONES'), 200);
    expect(find.text('QUALIFIED MILESTONES'), findsOneWidget);
    expect(find.textContaining('(date not established)'), findsOneWidget);
    expect(tester.takeException(), isNull);
    ctrl.dispose();
  });
}
