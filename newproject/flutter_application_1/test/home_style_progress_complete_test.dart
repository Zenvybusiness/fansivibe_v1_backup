import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';

const bool _capture = bool.fromEnvironment('SP_CAPTURE');

class _StubRepo implements HomeExperienceRepository {
  @override
  Future<HomeSummary> read(HomeSource source, HomeCustomer customer) async =>
      switch (source) {
        HomeSource.progress => HomeSummary.ready(DateTime.utc(2026, 12, 16), count: 1),
        HomeSource.wardrobe => HomeSummary.ready(DateTime.utc(2026, 12, 16), count: 2),
        _ => HomeSummary.empty(DateTime.utc(2026, 12, 16)),
      };
}

class _FullProgressPort
    implements
        HomeStyleProgressPort,
        HomeRoutinesPort,
        HomeChallengesAndOutcomesPort,
        HomeUnifiedProgressPort {
  _FullProgressPort();

  String? lastRoutineLinkType;
  String? lastRoutineLinkId;
  String? lastCheckInAction;
  String? lastCheckInDate;
  String? lastCheckInReason;
  String? lastActionEditTitle;

  final List<HomeStyleGoal> goals = [
    HomeStyleGoal(
      goalId: 'g-1',
      category: 'hair',
      desiredOutcome: 'Clean textured crop',
      status: HomeGoalStatus.inProgress,
      priority: HomeGoalPriority.high,
      priorityRank: 1,
      createdAt: '2026-12-10T10:00:00Z',
      updatedAt: '2026-12-15T10:00:00Z',
      tasks: [
        HomePreparationTask(
          taskId: 't-1',
          goalId: 'g-1',
          title: 'Save two side-profile references',
          lifecycleState: 'active',
          isCompleted: true,
          completedAt: DateTime.utc(2026, 12, 14),
          source: 'user',
          sortOrder: 0,
          version: 1,
          createdAt: DateTime.utc(2026, 12, 10),
          updatedAt: DateTime.utc(2026, 12, 14),
        ),
      ],
      preparationProgress: const HomePreparationProgress(
        totalActiveTasks: 1,
        completedTasks: 1,
        ratio: 1.0,
        allTasksCompleted: true,
      ),
    ),
  ];

  final List<HomeStyleRoutine> routines = [
    HomeStyleRoutine(
      routineId: 'r-1',
      goalId: 'g-1',
      linkedResourceType: 'goal',
      linkedResourceId: 'g-1',
      title: 'Weekly neckline check',
      domain: 'hair',
      source: 'user',
      explicitlyAccepted: true,
      lifecycleState: HomeRoutineLifecycle.active,
      timezone: 'UTC',
      currentScheduleRevision: 1,
      scheduleRevisions: const [
        HomeScheduleRevision(
          revision: 1,
          kind: HomeScheduleKind.weekly,
          weekdays: [3],
          effectiveFrom: '2026-12-01',
        ),
      ],
      startedOn: '2026-12-01',
      version: 1,
      streak: const HomeRoutineStreak(
        currentStreak: 2,
        longestStreak: 2,
        completedEligiblePeriods: 2,
        missedEligiblePeriods: 0,
        openCurrentPeriod: true,
        todayEligible: true,
        todayCompleted: false,
        weeklySummary: HomeWeeklyActivity(
          weekStart: '2026-12-14',
          weekEnd: '2026-12-20',
          scheduledDays: 1,
          completedDays: 0,
          missedDays: 0,
          openDays: 1,
          completedDates: [],
        ),
      ),
      recentCheckIns: [
        HomeRoutineCheckIn(
          checkInId: 'ci-1',
          routineId: 'r-1',
          scheduledDate: '2026-12-09',
          scheduleRevision: 1,
          status: 'completed',
          version: 1,
        ),
      ],
    ),
  ];

  final List<HomeRealWorldAction> actions = [
    HomeRealWorldAction(
      actionId: 'a-1',
      actionType: HomeActionType.receivedHaircut,
      title: 'Got textured crop trim',
      datePrecision: HomeActionDatePrecision.exact,
      occurredOn: '2026-12-15',
      source: 'customer_reported',
      lifecycleState: 'reported',
      recordedAt: DateTime.utc(2026, 12, 15),
      version: 1,
      goalId: 'g-1',
      outcome: HomeStyleOutcome(
        outcomeId: 'o-1',
        actionId: 'a-1',
        outcome: HomeOutcomeChoice.partiallySatisfied,
        lifecycleState: 'recorded',
        recordedAt: DateTime.utc(2026, 12, 15),
        feedbackNote: 'Sides slightly long',
        version: 1,
      ),
      nextAction: const HomeOutcomeNextAction(
        kind: 'offer_stylist_adjustment',
        title: 'Adjust with AI Stylist',
        description:
            'Explore small adjustments in AI Stylist with an editable draft.',
        destination: 'stylist',
        editableDraft:
            'I tried Got textured crop trim and want to adjust a few details.',
      ),
    ),
  ];

  @override
  Future<HomeStyleProgressSnapshot> loadProgress({required int epoch}) async =>
      HomeStyleProgressSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        profileVersion: 1,
        goals: goals,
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
      HomeStyleProgressMutationResult(ok: true, value: goals.first);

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
      HomeStyleProgressMutationResult(ok: true, value: goals.first);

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
      HomeStyleProgressMutationResult(
        ok: true,
        value: (
          progress: goals.first.preparationProgress,
          task: goals.first.tasks.first,
        ),
      );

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
      HomeStyleProgressMutationResult(
        ok: true,
        value: (
          progress: goals.first.preparationProgress,
          task: goals.first.tasks.first,
        ),
      );

  @override
  Future<HomeRoutinesSnapshot> loadRoutines({required int epoch}) async =>
      HomeRoutinesSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        routines: routines,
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
  }) async {
    lastRoutineLinkType = linkedResourceType;
    lastRoutineLinkId = linkedResourceId;
    final created = HomeStyleRoutine(
      routineId: 'r-2',
      goalId: goalId,
      linkedResourceType: linkedResourceType,
      linkedResourceId: linkedResourceId,
      title: title,
      domain: domain,
      source: 'user',
      explicitlyAccepted: true,
      lifecycleState: HomeRoutineLifecycle.active,
      timezone: timezone,
      currentScheduleRevision: 1,
      scheduleRevisions: [
        HomeScheduleRevision(
          revision: 1,
          kind: scheduleKind,
          weekdays: weekdays ?? const [],
          effectiveFrom: '2026-12-16',
        ),
      ],
      startedOn: '2026-12-16',
      version: 1,
      streak: const HomeRoutineStreak(
        currentStreak: 0,
        longestStreak: 0,
        completedEligiblePeriods: 0,
        missedEligiblePeriods: 0,
        openCurrentPeriod: true,
        todayEligible: true,
        todayCompleted: false,
        weeklySummary: HomeWeeklyActivity(
          weekStart: '2026-12-14',
          weekEnd: '2026-12-20',
          scheduledDays: 1,
          completedDays: 0,
          missedDays: 0,
          openDays: 1,
          completedDates: [],
        ),
      ),
      recentCheckIns: const [],
    );
    routines.add(created);
    return HomeStyleProgressMutationResult(ok: true, value: created);
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleRoutine>> updateRoutine({
    required int epoch,
    required String routineId,
    required int expectedVersion,
    String? title,
    String? description,
    HomeScheduleKind? scheduleKind,
    List<int>? weekdays,
    String? timezone,
    HomeRoutineLifecycle? lifecycleState,
  }) async =>
      HomeStyleProgressMutationResult(ok: true, value: routines.first);

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleRoutine>> recordCheckIn({
    required int epoch,
    required String routineId,
    required String action,
    String? scheduledDate,
    String? correctionReason,
    String? idempotencyKey,
  }) async {
    lastCheckInAction = action;
    lastCheckInDate = scheduledDate;
    lastCheckInReason = correctionReason;
    return HomeStyleProgressMutationResult(ok: true, value: routines.first);
  }

  @override
  Future<HomeChallengesSnapshot> loadChallenges({required int epoch}) async =>
      HomeChallengesSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        eligibleSuggestions: const [
          HomeChallengeSuggestion(
            challengeKey: 'wardrobe_3_combos',
            revision: 1,
            title: 'Three-Day Capsule Mix',
            description: 'Build three outfits from your recorded wardrobe.',
            purpose: 'Reuse your existing pieces.',
            domain: 'wardrobe',
            destination: 'wardrobe',
            actionLabel: 'Open Wardrobe',
            eligible: true,
            activities: [
              HomeChallengeActivity(stepId: 's1', label: 'Combo 1'),
            ],
          ),
        ],
        challenges: const [],
      );

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleChallenge>>
  acceptOrDismissChallenge({
    required int epoch,
    required String challengeKey,
    required String action,
    required bool explicitlyAccepted,
    String? goalId,
    String? linkedResourceId,
    String? linkedResourceType,
    String? linkedResourceRevision,
    String? idempotencyKey,
  }) async =>
      const HomeStyleProgressMutationResult(ok: false, errorMessage: 'unused');

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleChallenge>> updateChallenge({
    required int epoch,
    required String challengeId,
    required int expectedVersion,
    String? action,
    String? stepId,
    bool? stepCompleted,
    bool? evidenceConfirmed,
    String? customerConfirmationNote,
  }) async =>
      const HomeStyleProgressMutationResult(ok: false, errorMessage: 'unused');

  @override
  Future<HomeActionsSnapshot> loadActions({required int epoch}) async =>
      HomeActionsSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        actions: actions,
      );

  @override
  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>> reportAction({
    required int epoch,
    required HomeActionType actionType,
    required String title,
    bool explicitlyConfirmed = true,
    HomeActionDatePrecision datePrecision = HomeActionDatePrecision.unknown,
    String? occurredOn,
    String? approximatePeriod,
    String? goalId,
    String? challengeId,
    String? linkedResourceId,
    String? linkedResourceType,
    String? linkedResourceRevision,
    String? idempotencyKey,
  }) async =>
      HomeStyleProgressMutationResult(ok: true, value: actions.first);

  @override
  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>>
  correctOrWithdrawAction({
    required int epoch,
    required String actionId,
    required int expectedVersion,
    required String operation,
    String? title,
    String? datePrecision,
    String? occurredOn,
    String? approximatePeriod,
    String? correctionReason,
  }) async {
    lastActionEditTitle = title;
    final updated = HomeRealWorldAction(
      actionId: actionId,
      actionType: actions.first.actionType,
      title: title ?? actions.first.title,
      datePrecision: datePrecision == 'exact'
          ? HomeActionDatePrecision.exact
          : actions.first.datePrecision,
      occurredOn: occurredOn ?? actions.first.occurredOn,
      approximatePeriod: approximatePeriod,
      source: 'customer_reported',
      lifecycleState: operation == 'withdraw' ? 'withdrawn' : 'corrected',
      recordedAt: actions.first.recordedAt,
      version: expectedVersion + 1,
      goalId: actions.first.goalId,
      outcome: actions.first.outcome,
      nextAction: actions.first.nextAction,
    );
    actions[0] = updated;
    return HomeStyleProgressMutationResult(ok: true, value: updated);
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>> reportOutcome({
    required int epoch,
    required String actionId,
    required HomeOutcomeChoice outcome,
    String? feedbackNote,
    String? idempotencyKey,
  }) async =>
      HomeStyleProgressMutationResult(ok: true, value: actions.first);

  @override
  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>>
  correctOrWithdrawOutcome({
    required int epoch,
    required String outcomeId,
    required int expectedVersion,
    required String operation,
    HomeOutcomeChoice? outcome,
    String? feedbackNote,
    String? correctionReason,
  }) async =>
      HomeStyleProgressMutationResult(ok: true, value: actions.first);

  @override
  Future<HomeJourneySnapshot> loadJourney({required int epoch}) async =>
      HomeJourneySnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        entries: [
          HomeJourneyEntry(
            entryId: 'j-1',
            kind: 'action',
            title: 'Got textured crop trim',
            detail: 'Customer-reported (exact date)',
            lifecycleState: 'reported',
            occurredAt: DateTime.utc(2026, 12, 15),
          ),
        ],
        total: 1,
      );

  @override
  Future<HomeUnifiedProgressSnapshot> loadUnifiedProgress({
    required int epoch,
    int weekOffset = 0,
    Set<String> dismissedKeys = const <String>{},
    String? explicitIntention,
  }) async =>
      HomeUnifiedProgressSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        dataStatus: 'ready',
        customerStateKind: 'scheduled_routine',
        measures: const HomeDomainProgressMeasures(
          activeGoals: 1,
          prepTasksCompleted: 1,
          prepTasksTotal: 1,
          activeRoutines: 1,
          routinesEligibleToday: 1,
          routinesCompletedToday: 0,
          bestCurrentRoutineStreak: 2,
          reportedActionsActive: 1,
        ),
        roadmap: const HomePersonalRoadmap(
          activeGoals: [
            HomeRoadmapGoalItem(
              goalId: 'g-1',
              category: 'hair',
              title: 'Clean textured crop',
              status: 'in_progress',
              priorityRank: 1,
              prepCompleted: 1,
              prepTotal: 1,
              isCurrentFocus: true,
            ),
          ],
        ),
        nextActions: const [
          HomeNextUsefulAction(
            actionKey: 'stylist_focus',
            priorityTier: 1,
            kind: 'continue_explicit_intention',
            title: 'Continue with AI Stylist',
            description: 'Refine your haircut plan in AI Stylist.',
            destination: 'stylist',
            editableDraft: 'Help refine my textured crop goal',
            dismissible: false,
          ),
        ],
        weeklyReview: const HomeWeeklyReview(
          weekOffset: 0,
          weekStart: '2026-12-14',
          weekEnd: '2026-12-20',
          periodLabel: '14 Dec – 20 Dec 2026',
          reviewTimezone: 'UTC',
          timezoneIsFallback: true,
          isCurrentWeek: true,
          isIncompleteWeek: true,
          dataStatus: 'ready',
          metrics: [
            HomeWeeklyReviewMetric(
              metricKey: 'routine_check_ins',
              label: 'Routine check-ins',
              count: 1,
              countingUnit: 'check-ins',
              isSelfReported: false,
            ),
          ],
          reflection: HomeWeeklyReviewReflectionState(
            prompts: ['What worked well this week?'],
            persistenceAvailable: false,
            statusMessage: 'Weekly reflection storage is not yet enabled.',
          ),
        ),
        milestones: const [
          HomeDerivedMilestone(
            milestoneId: 'first_goal',
            revision: 1,
            title: 'First explicit style goal',
            purpose: 'Track first explicit goal.',
            qualifyingEvidence: '1 explicit goal',
            scope: 'goals',
            reconciliationRule: 'active or completed goal',
            safeWording: 'You set an explicit style goal.',
            qualified: true,
            achievedDateKnown: true,
            achievedAt: '2026-12-10T10:00:00Z',
          ),
        ],
      );

  @override
  Future<HomeWeeklyReview?> loadWeeklyReview({
    required int epoch,
    int weekOffset = 0,
  }) async =>
      null;
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(() async {
    for (final pair in [
      ('Inter', 'assets/fonts/Inter-Variable.ttf'),
      ('Noto Serif', 'assets/fonts/NotoSerif-Variable.ttf'),
      ('MaterialIcons', 'fonts/MaterialIcons-Regular.otf'),
    ]) {
      await (FontLoader(pair.$1)..addFont(rootBundle.load(pair.$2))).load();
    }
  });

  testWidgets(
    'Overview routes stylist next action, Goals validates empty input, Habits supports historical correction & wardrobe link, Actions supports edit & next action',
    (tester) async {
      final port = _FullProgressPort();
      final navigated = <HomeAction>[];
      final controller = HomeExperienceController(
        repository: _StubRepo(),
        currentCustomer: () => (authenticated: true, epoch: 1, name: 'Alex'),
        sessionChanges: ValueNotifier<int>(1),
        progressPort: port,
        routinesPort: port,
        challengesPort: port,
        unifiedPort: port,
        loadWardrobeOptions: () async => const [
          (id: 'w-1', label: 'Navy Blazer'),
        ],
      );
      await controller.refresh();

      await tester.pumpWidget(
        MaterialApp(
          theme: FansivibeTheme.lightTheme,
          home: HomeProgressWorkspace(
            controller: controller,
            onOpenDestination: (action) async => navigated.add(action),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Overview routes stylist next action
      expect(find.text('0 of 1 done'), findsOneWidget);
      await tester.tap(find.text('Open'));
      await tester.pumpAndSettle();
      expect(navigated, hasLength(1));
      expect(navigated.first.destination, HomeDestination.stylist);
      expect(
        navigated.first.handoff?.intention,
        'Help refine my textured crop goal',
      );

      // Goals: inline validation on empty goal save & action edit + actionable nextAction
      await tester.tap(find.text('Goals'));
      await tester.pumpAndSettle();
      await tester.scrollUntilVisible(find.text('New goal'), 200);
      await tester.tap(find.text('New goal'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();
      expect(
        find.text('Describe your goal first.'),
        findsOneWidget,
      );
      await tester.tap(find.text('Cancel'));
      await tester.pumpAndSettle();

      await tester.scrollUntilVisible(
        find.text('Edit action'),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.ensureVisible(find.text('Edit action'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Edit action'));
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byType(TextField).first,
        'Got textured crop trim at studio',
      );
      await tester.tap(find.text('Save'));
      await tester.pumpAndSettle();
      expect(port.lastActionEditTitle, 'Got textured crop trim at studio');

      // Outcome nextAction button routes to stylist
      await tester.tap(find.text('Adjust with AI Stylist'));
      await tester.pumpAndSettle();
      expect(navigated, hasLength(2));
      expect(navigated.last.destination, HomeDestination.stylist);

      // Habits: historical check-in correction & wardrobe maintenance link
      await tester.tap(find.text('Habits'));
      await tester.pumpAndSettle();
      await tester.tap(find.byTooltip('Show details'));
      await tester.pumpAndSettle();
      expect(
        find.text('2026-12-09 · completed'),
        findsOneWidget,
      );

      await tester.tap(find.text('Correct past date'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField).last, 'Forgot to log');
      await tester.tap(find.text('Apply'));
      await tester.pumpAndSettle();
      expect(port.lastCheckInAction, 'correct_complete');
      expect(port.lastCheckInReason, 'Forgot to log');

      await tester.tap(find.byKey(const ValueKey('home-add-routine-button')));
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byKey(const ValueKey('routine-title-input')),
        'Steam blazer weekly',
      );
      await tester.tap(find.text('None'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Wardrobe item').last);
      await tester.pumpAndSettle();
      await tester.tap(find.byType(DropdownButtonFormField<String?>).last);
      await tester.pumpAndSettle();
      await tester.tap(find.text('Navy Blazer').last);
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('routine-save-button')));
      await tester.pumpAndSettle();
      expect(port.lastRoutineLinkType, 'wardrobe_item');
      expect(port.lastRoutineLinkId, 'w-1');

      controller.dispose();
    },
  );

  for (final width in const [320.0, 360.0, 390.0, 430.0]) {
    testWidgets(
      'All four Style Progress sections fit width $width at 165% text scale without overflow',
      (tester) async {
        tester.view.physicalSize = Size(width, 844);
        tester.view.devicePixelRatio = 1.0;
        addTearDown(() {
          tester.view.resetPhysicalSize();
          tester.view.resetDevicePixelRatio();
        });

        final port = _FullProgressPort();
        final controller = HomeExperienceController(
          repository: _StubRepo(),
          currentCustomer: () => (authenticated: true, epoch: 1, name: 'Alex'),
          sessionChanges: ValueNotifier<int>(1),
          progressPort: port,
          routinesPort: port,
          challengesPort: port,
          unifiedPort: port,
        );
        await controller.refresh();

        final boundaryKey = GlobalKey();
        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: MediaQuery(
              data: MediaQueryData(
                size: Size(width, 844),
                textScaler: const TextScaler.linear(1.65),
              ),
              child: RepaintBoundary(
                key: boundaryKey,
                child: HomeProgressWorkspace(
                  controller: controller,
                  onOpenDestination: (_) {},
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);

        for (final tab in const ['Overview', 'Goals', 'Habits', 'Journey']) {
          await tester.tap(find.widgetWithText(ChoiceChip, tab));
          await tester.pumpAndSettle();
          expect(tester.takeException(), isNull);
          if (_capture && width == 390.0) {
            final boundary =
                boundaryKey.currentContext!.findRenderObject()!
                    as RenderRepaintBoundary;
            final image = await tester.runAsync(
              () => boundary.toImage(pixelRatio: 2.0),
            );
            final bytes = await tester.runAsync(
              () => image!.toByteData(format: ui.ImageByteFormat.png),
            );
            final outDir = Directory(
              '../../docs/validation/H05_7_STYLE_PROGRESS',
            );
            outDir.createSync(recursive: true);
            File(
              '${outDir.path}/style-progress-${tab.toLowerCase()}.png',
            ).writeAsBytesSync(bytes!.buffer.asUint8List());
          }
        }
        controller.dispose();
      },
    );
  }
}
