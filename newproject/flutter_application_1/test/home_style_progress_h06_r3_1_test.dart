import 'dart:io';
import 'dart:ui' as ui;

import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';

const bool _capture = bool.fromEnvironment('STYLE_PROGRESS_CAPTURE');

Future<void> _savePng(WidgetTester tester, String name) async {
  if (!_capture) return;
  await tester.runAsync(() async {
    final boundary =
        tester.renderObject(find.byType(RepaintBoundary).first)
            as RenderRepaintBoundary;
    final image = await boundary.toImage(pixelRatio: 2.0);
    final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
    if (bytes == null) return;
    final dir = Directory('../../docs/validation/H06_R3_1');
    if (!dir.existsSync()) {
      dir.createSync(recursive: true);
    }
    File('${dir.path}/$name.png').writeAsBytesSync(bytes.buffer.asUint8List());
  });
}

class _StubRepo implements HomeExperienceRepository {
  @override
  Future<HomeSummary> read(HomeSource source, HomeCustomer customer) async =>
      switch (source) {
        HomeSource.progress => HomeSummary.ready(
          DateTime.utc(2026, 12, 17),
          count: 1,
        ),
        _ => HomeSummary.empty(DateTime.utc(2026, 12, 17)),
      };
}

enum _Scenario { returning, empty, partial, unavailable }

class _H06R31FakePort
    implements
        HomeStyleProgressPort,
        HomeRoutinesPort,
        HomeChallengesAndOutcomesPort,
        HomeUnifiedProgressPort {
  _H06R31FakePort({required this.scenario});

  _Scenario scenario;
  bool taskDone = false;
  bool routineTodayDone = false;

  @override
  Future<HomeStyleProgressSnapshot> loadProgress({required int epoch}) async {
    if (scenario == _Scenario.unavailable) {
      return HomeStyleProgressSnapshot.unavailable(epoch: epoch);
    }
    if (scenario == _Scenario.empty) {
      return HomeStyleProgressSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        profileVersion: 1,
        goals: const [],
      );
    }
    final completed = taskDone ? 2 : 1;
    return HomeStyleProgressSnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      profileVersion: 2,
      goals: [
        HomeStyleGoal(
          goalId: 'g-1',
          category: 'personal_style',
          desiredOutcome: 'Dial in a tailored evening look for Friday dinner',
          status: HomeGoalStatus.inProgress,
          priority: HomeGoalPriority.high,
          priorityRank: 1,
          targetDate: '2026-12-22',
          createdAt: '2026-12-10T10:00:00Z',
          updatedAt: '2026-12-16T10:00:00Z',
          tasks: [
            HomePreparationTask(
              taskId: 't-1',
              goalId: 'g-1',
              title: 'Press navy wool blazer and confirm collar roll',
              lifecycleState: 'active',
              isCompleted: true,
              source: 'customer',
              sortOrder: 0,
              version: 1,
              createdAt: DateTime.utc(2026, 12, 10),
              updatedAt: DateTime.utc(2026, 12, 14),
            ),
            HomePreparationTask(
              taskId: 't-2',
              goalId: 'g-1',
              title: 'Confirm sleeve cuff proportion in natural light',
              lifecycleState: 'active',
              isCompleted: taskDone,
              source: 'customer',
              sortOrder: 1,
              version: 1,
              createdAt: DateTime.utc(2026, 12, 10),
              updatedAt: DateTime.utc(2026, 12, 15),
            ),
          ],
          preparationProgress: HomePreparationProgress(
            totalActiveTasks: 2,
            completedTasks: completed,
            ratio: completed / 2,
            allTasksCompleted: taskDone,
          ),
        ),
      ],
    );
  }

  @override
  Future<HomeRoutinesSnapshot> loadRoutines({required int epoch}) async {
    if (scenario == _Scenario.unavailable) {
      return HomeRoutinesSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: epoch,
        routines: const [],
      );
    }
    if (scenario == _Scenario.empty) {
      return HomeRoutinesSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        routines: const [],
      );
    }
    final now = DateTime.now();
    final todayIso =
        '${now.year.toString().padLeft(4, '0')}-${now.month.toString().padLeft(2, '0')}-${now.day.toString().padLeft(2, '0')}';
    return HomeRoutinesSnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      routines: [
        HomeStyleRoutine(
          routineId: 'r-1',
          title: 'Evening garment steam & brush',
          domain: 'wardrobe',
          source: 'customer',
          explicitlyAccepted: true,
          lifecycleState: HomeRoutineLifecycle.active,
          timezone: 'UTC',
          currentScheduleRevision: 1,
          scheduleRevisions: const [
            HomeScheduleRevision(
              revision: 1,
              kind: HomeScheduleKind.daily,
              weekdays: [1, 2, 3, 4, 5, 6, 7],
              effectiveFrom: '2026-12-01',
            ),
          ],
          startedOn: '2026-12-01',
          version: 1,
          streak: HomeRoutineStreak(
            currentStreak: routineTodayDone ? 4 : 3,
            longestStreak: 5,
            completedEligiblePeriods: routineTodayDone ? 4 : 3,
            missedEligiblePeriods: 0,
            openCurrentPeriod: !routineTodayDone,
            todayEligible: true,
            todayCompleted: routineTodayDone,
            weeklySummary: const HomeWeeklyActivity(
              weekStart: '2026-12-14',
              weekEnd: '2026-12-20',
              scheduledDays: 7,
              completedDays: 3,
              missedDays: 0,
              openDays: 4,
              completedDates: [],
            ),
          ),
          recentCheckIns: [
            if (routineTodayDone)
              HomeRoutineCheckIn(
                checkInId: 'ci-today',
                routineId: 'r-1',
                scheduledDate: todayIso,
                scheduleRevision: 1,
                status: 'completed',
                version: 1,
              ),
          ],
        ),
      ],
    );
  }

  @override
  Future<HomeChallengesSnapshot> loadChallenges({required int epoch}) async {
    if (scenario == _Scenario.unavailable) {
      return HomeChallengesSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: epoch,
        challenges: const [],
        eligibleSuggestions: const [],
      );
    }
    if (scenario == _Scenario.empty) {
      return HomeChallengesSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        challenges: const [],
        eligibleSuggestions: const [],
      );
    }
    return HomeChallengesSnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      challenges: const [],
      eligibleSuggestions: const [
        HomeChallengeSuggestion(
          challengeKey: 'capsule_3_days',
          revision: 1,
          title: '3-day tonal capsule test',
          description:
              'Pair three existing neutral pieces across consecutive days.',
          purpose: 'Build wardrobe versatility.',
          domain: 'wardrobe',
          destination: 'wardrobe',
          actionLabel: 'Open Wardrobe',
          eligible: true,
          activities: [
            HomeChallengeActivity(
              stepId: 's-1',
              label: 'Pick 3 neutral pieces',
            ),
          ],
        ),
      ],
    );
  }

  @override
  Future<HomeActionsSnapshot> loadActions({required int epoch}) async {
    if (scenario == _Scenario.unavailable) {
      return HomeActionsSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: epoch,
        actions: const [],
      );
    }
    if (scenario == _Scenario.empty) {
      return HomeActionsSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        actions: const [],
      );
    }
    return HomeActionsSnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      actions: [
        HomeRealWorldAction(
          actionId: 'a-1',
          actionType: HomeActionType.woreSelectedOutfit,
          title: 'Wore tailored navy blazer & cream knit',
          source: 'customer',
          lifecycleState: 'active',
          datePrecision: HomeActionDatePrecision.exact,
          occurredOn: '2026-12-16',
          recordedAt: DateTime.utc(2026, 12, 16, 19, 30),
          version: 1,
          outcome: HomeStyleOutcome(
            outcomeId: 'o-1',
            actionId: 'a-1',
            outcome: HomeOutcomeChoice.satisfied,
            lifecycleState: 'active',
            feedbackNote: 'Felt composed and effortless all evening.',
            recordedAt: DateTime.utc(2026, 12, 16, 21, 0),
            version: 1,
          ),
          nextAction: const HomeOutcomeNextAction(
            kind: 'stylist',
            title: 'Ask AI Stylist',
            description: 'Explore complementary trouser textures.',
            destination: 'stylist',
            editableDraft: 'Suggest trousers to pair with my navy blazer.',
          ),
        ),
      ],
    );
  }

  @override
  Future<HomeJourneySnapshot> loadJourney({required int epoch}) async {
    if (scenario == _Scenario.unavailable) {
      return HomeJourneySnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: epoch,
        entries: const [],
      );
    }
    if (scenario == _Scenario.empty) {
      return HomeJourneySnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        entries: const [],
      );
    }
    return HomeJourneySnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      entries: [
        HomeJourneyEntry(
          entryId: 'j-1',
          kind: 'real_world_action',
          title: 'Wore tailored navy blazer & cream knit',
          detail: 'Satisfied · Exact date',
          occurredAt: DateTime.utc(2026, 12, 16, 19, 30),
          lifecycleState: 'active',
          linkedId: 'a-1',
        ),
      ],
    );
  }

  @override
  Future<HomeUnifiedProgressSnapshot> loadUnifiedProgress({
    required int epoch,
    int weekOffset = 0,
    Set<String> dismissedKeys = const <String>{},
    String? explicitIntention,
  }) async {
    if (scenario == _Scenario.unavailable) {
      return HomeUnifiedProgressSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: epoch,
        dataStatus: 'unavailable',
        measures: const HomeDomainProgressMeasures(),
        nextActions: const [],
        milestones: const [],
      );
    }
    final isEmpty = scenario == _Scenario.empty;
    return HomeUnifiedProgressSnapshot.fromApiJson({
      'dataStatus': scenario == _Scenario.partial ? 'partial' : 'complete',
      'errorReason': scenario == _Scenario.partial
          ? 'Showing verified records. Some progress sources are still syncing.'
          : null,
      'measures': {
        'activeGoalsCount': isEmpty ? 0 : 1,
        'completedGoalsCount': 0,
        'activeTasksCount': isEmpty ? 0 : 2,
        'completedTasksCount': isEmpty ? 0 : (taskDone ? 2 : 1),
        'activeRoutinesCount': isEmpty ? 0 : 1,
        'routinesEligibleToday': isEmpty ? 0 : 1,
        'routinesCompletedToday': isEmpty ? 0 : (routineTodayDone ? 1 : 0),
        'activeChallengesCount': 0,
        'completedChallengesCount': 0,
        'activeActionsCount': isEmpty ? 0 : 1,
        'activeOutcomesCount': isEmpty ? 0 : 1,
      },
      'nextActions': isEmpty
          ? const <Object>[]
          : [
              {
                'actionKey': 'next-1',
                'kind': 'goal_prep',
                'priorityTier': 1,
                'title': 'Confirm sleeve cuff proportion in natural light',
                'description': 'One preparation step left for Friday dinner.',
                'destination': 'style_progress_goals',
                'dismissible': true,
              },
            ],
      'milestones': isEmpty
          ? const <Object>[]
          : [
              {
                'id': 'first_goal',
                'title': 'First explicit style goal',
                'safeWording': 'Recorded an explicit style direction.',
                'achievedDateKnown': true,
                'achievedAt': '2026-12-10T10:00:00Z',
              },
            ],
      'weeklyReview': {
        'weekOffset': weekOffset,
        'weekStart': weekOffset == 0 ? '2026-12-14' : '2026-12-07',
        'weekEnd': weekOffset == 0 ? '2026-12-20' : '2026-12-13',
        'periodLabel': weekOffset == 0
            ? 'Current week (Mon–Sun)'
            : 'Previous week (Mon–Sun)',
        'reviewTimezone': 'UTC',
        'timezoneIsFallback': true,
        'isIncompleteWeek': weekOffset == 0,
        'dataStatus': 'complete',
        'metrics': [
          {
            'metricKey': 'routine_checkins',
            'label': 'Routine check-ins',
            'count': weekOffset == 0 ? (routineTodayDone ? 4 : 3) : 5,
            'countingUnit': 'days',
            'isSelfReported': false,
          },
        ],
        'limitations': ['Measures reflect recorded customer activity only.'],
        'reflection': {
          'prompts': ['What felt most effortless this week?'],
          'persistenceAvailable': false,
          'statusMessage': 'Weekly reflection storage is not yet enabled.',
        },
      },
    }, epoch: epoch)!;
  }

  @override
  Future<HomeWeeklyReview?> loadWeeklyReview({
    required int epoch,
    int weekOffset = 0,
  }) async {
    final unified = await loadUnifiedProgress(
      epoch: epoch,
      weekOffset: weekOffset,
    );
    return unified.weeklyReview;
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleRoutine>> recordCheckIn({
    required int epoch,
    required String routineId,
    required String action,
    String? scheduledDate,
    String? correctionReason,
    String? idempotencyKey,
  }) async {
    routineTodayDone = action == 'complete' || action == 'correct_complete';
    final snap = await loadRoutines(epoch: epoch);
    return HomeStyleProgressMutationResult(
      ok: true,
      value: snap.routines.first,
    );
  }

  @override
  Future<
    HomeStyleProgressMutationResult<
      ({HomePreparationTask task, HomePreparationProgress progress})
    >
  >
  updateTask({
    required int epoch,
    required String taskId,
    required int expectedVersion,
    bool? isCompleted,
    String? title,
    String? lifecycleState,
  }) async {
    taskDone = isCompleted ?? !taskDone;
    return HomeStyleProgressMutationResult(
      ok: true,
      value: (
        task: HomePreparationTask(
          taskId: taskId,
          goalId: 'g-1',
          title: 'Confirm sleeve cuff proportion in natural light',
          lifecycleState: 'active',
          isCompleted: taskDone,
          source: 'customer',
          sortOrder: 1,
          version: expectedVersion + 1,
          createdAt: DateTime.utc(2026, 12, 10),
          updatedAt: DateTime.utc(2026, 12, 17),
        ),
        progress: HomePreparationProgress(
          totalActiveTasks: 2,
          completedTasks: taskDone ? 2 : 1,
          ratio: taskDone ? 1.0 : 0.5,
          allTasksCompleted: taskDone,
        ),
      ),
    );
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  testWidgets(
    'H06-R3.1 integrated workspace renders all sections, dark mode, empty, partial, unavailable, and captures',
    (tester) async {
      await tester.binding.setSurfaceSize(const Size(390, 844));
      addTearDown(() => tester.binding.setSurfaceSize(null));

      final port = _H06R31FakePort(scenario: _Scenario.returning);
      final controller = HomeExperienceController(
        repository: _StubRepo(),
        currentCustomer: () => (authenticated: true, epoch: 1, name: 'Avery'),
        sessionChanges: ValueNotifier<int>(1),
        progressPort: port,
        routinesPort: port,
        challengesPort: port,
        unifiedPort: port,
      );
      await controller.refresh();

      await tester.pumpWidget(
        RepaintBoundary(
          child: MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: HomeProgressWorkspace(controller: controller),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Overview (light)
      expect(
        find.text('Dial in a tailored evening look for Friday dinner'),
        findsWidgets,
      );
      await _savePng(tester, 'overview-light');

      // Goals (light) + task toggle
      await tester.tap(find.widgetWithText(ChoiceChip, 'Goals'));
      await tester.pumpAndSettle();
      expect(find.text('Goals & Preparation'), findsOneWidget);
      await _savePng(tester, 'goals-light');

      await tester.tap(
        find.text('Confirm sleeve cuff proportion in natural light'),
      );
      await tester.pumpAndSettle();
      expect(find.text('2/2 prep'), findsOneWidget);

      // Habits (light)
      await tester.tap(find.widgetWithText(ChoiceChip, 'Habits'));
      await tester.pumpAndSettle();
      expect(find.text('Habits & Routines'), findsOneWidget);
      await _savePng(tester, 'habits-light');

      // Journey (light)
      await tester.tap(find.widgetWithText(ChoiceChip, 'Journey'));
      await tester.pumpAndSettle();
      expect(find.text('WEEKLY REVIEW'), findsOneWidget);
      await _savePng(tester, 'journey-light');

      // Dark mode (Overview)
      await tester.pumpWidget(
        RepaintBoundary(
          child: MaterialApp(
            theme: ThemeData.dark(useMaterial3: true),
            home: HomeProgressWorkspace(
              key: const ValueKey('dark-mode-workspace'),
              controller: controller,
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('GOAL PREPARATION'), findsOneWidget);
      await _savePng(tester, 'overview-dark');

      // Empty / new user state
      port.scenario = _Scenario.empty;
      await controller.retry(HomeSource.progress);
      await tester.pumpAndSettle();
      expect(find.text('Your style workspace is ready'), findsOneWidget);
      await _savePng(tester, 'overview-empty');

      // Partial-data state
      port.scenario = _Scenario.partial;
      await controller.retry(HomeSource.progress);
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Some progress sources are still syncing'),
        findsOneWidget,
      );

      // Unavailable state with Retry
      port.scenario = _Scenario.unavailable;
      await controller.retry(HomeSource.progress);
      await tester.pumpAndSettle();
      expect(
        find.text('Style progress is temporarily unavailable'),
        findsOneWidget,
      );
      expect(find.text('Retry'), findsOneWidget);
      controller.dispose();
    },
  );

  for (final width in <double>[320, 360, 390, 430]) {
    testWidgets(
      'H06-R3.1 responsive layout fits width $width at 165% text scale without overflow',
      (tester) async {
        await tester.binding.setSurfaceSize(Size(width, 844));
        addTearDown(() => tester.binding.setSurfaceSize(null));

        final port = _H06R31FakePort(scenario: _Scenario.returning);
        final controller = HomeExperienceController(
          repository: _StubRepo(),
          currentCustomer: () => (authenticated: true, epoch: 1, name: 'Avery'),
          sessionChanges: ValueNotifier<int>(1),
          progressPort: port,
          routinesPort: port,
          challengesPort: port,
          unifiedPort: port,
        );
        await controller.refresh();

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: MediaQuery(
              data: MediaQueryData(
                size: Size(width, 844),
                textScaler: const TextScaler.linear(1.65),
              ),
              child: HomeProgressWorkspace(controller: controller),
            ),
          ),
        );
        await tester.pumpAndSettle();

        for (final tab in const ['Overview', 'Goals', 'Habits', 'Journey']) {
          await tester.tap(find.widgetWithText(ChoiceChip, tab));
          await tester.pumpAndSettle();
          expect(tester.takeException(), isNull);
        }
        controller.dispose();
      },
    );
  }
}
