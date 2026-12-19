import 'package:fansivibe/features/home/domain/home_style_progress.dart';
import 'package:flutter/foundation.dart';

/// Representative customer states for founder prototype review.
enum PrototypeUserPreset {
  returningUser('Returning'),
  partialProfile('Partial'),
  newUser('New / Empty'),
  loading('Loading'),
  unavailable('Unavailable');

  const PrototypeUserPreset(this.label);
  final String label;
}

/// Interactive in-memory controller for the H06-R3 Style Progress prototype.
///
/// Mirrors the real Style Progress domain models and contracts without
/// fabricating progress, streaks, or deferred persistence features.
class StyleProgressPrototypeController extends ChangeNotifier {
  StyleProgressPrototypeController({
    PrototypeUserPreset initialPreset = PrototypeUserPreset.returningUser,
  }) : _preset = initialPreset {
    _loadPreset(initialPreset);
  }

  PrototypeUserPreset _preset;
  PrototypeUserPreset get preset => _preset;

  int _weeklyOffset = 0;
  int get weeklyOffset => _weeklyOffset;

  bool _dismissedNextAction = false;
  String? _statusBanner;
  String? get statusBanner => _statusBanner;

  List<HomeStyleGoal> _goals = [];
  List<HomeStyleRoutine> _routines = [];
  List<HomeChallengeSuggestion> _suggestions = [];
  List<HomeStyleChallenge> _challenges = [];
  List<HomeRealWorldAction> _actions = [];
  List<HomeJourneyEntry> _journey = [];
  List<HomeDerivedMilestone> _milestones = [];

  List<HomeStyleGoal> get goals => List.unmodifiable(_goals);
  List<HomeStyleRoutine> get routines => List.unmodifiable(_routines);
  List<HomeChallengeSuggestion> get challengeSuggestions =>
      List.unmodifiable(_suggestions);
  List<HomeStyleChallenge> get challenges => List.unmodifiable(
    _challenges.where((c) => c.status != HomeChallengeStatus.withdrawn),
  );
  List<HomeRealWorldAction> get actions => List.unmodifiable(_actions);
  List<HomeJourneyEntry> get journey => List.unmodifiable(_journey);
  List<HomeDerivedMilestone> get milestones => List.unmodifiable(_milestones);

  bool get isLoading => _preset == PrototypeUserPreset.loading;
  bool get isUnavailable => _preset == PrototypeUserPreset.unavailable;
  bool get isPartial => _preset == PrototypeUserPreset.partialProfile;

  static const wardrobeOptions = <(String id, String label)>[
    ('w-navy-blazer', 'Navy structured blazer'),
    ('w-white-oxford', 'Crisp white oxford shirt'),
    ('w-olive-chinos', 'Olive tapered chinos'),
    ('w-suede-loafers', 'Espresso suede loafers'),
  ];

  static const categories = <(String id, String label)>[
    ('hair', 'Hair'),
    ('beard', 'Beard'),
    ('personal_style', 'Personal Style'),
    ('wardrobe', 'Wardrobe'),
    ('occasion', 'Occasion'),
    ('clothing_fit', 'Clothing Fit'),
    ('skin_appearance', 'Skin Appearance'),
    ('other', 'Other'),
  ];

  void selectPreset(PrototypeUserPreset preset) {
    _preset = preset;
    _dismissedNextAction = false;
    _weeklyOffset = 0;
    _statusBanner = null;
    _loadPreset(preset);
    notifyListeners();
  }

  void retry() {
    selectPreset(PrototypeUserPreset.returningUser);
    _statusBanner = 'Progress records refreshed.';
    notifyListeners();
  }

  void clearBanner() {
    _statusBanner = null;
    notifyListeners();
  }

  // ── Derived overview metrics (strictly from real customer records) ──────────

  List<HomeStyleGoal> get activeGoals =>
      _goals.where((g) => g.isActive).toList(growable: false);

  List<HomeStyleRoutine> get activeRoutines => _routines
      .where((r) => r.lifecycleState == HomeRoutineLifecycle.active)
      .toList(growable: false);

  int get totalPrepTasks => _goals.fold<int>(
    0,
    (sum, g) => sum + g.preparationProgress.totalActiveTasks,
  );

  int get completedPrepTasks => _goals.fold<int>(
    0,
    (sum, g) => sum + g.preparationProgress.completedTasks,
  );

  int get routinesEligibleToday =>
      activeRoutines.where((r) => r.streak.todayEligible).length;

  int get routinesCompletedToday =>
      activeRoutines.where((r) => r.streak.todayCompleted).length;

  List<HomeRealWorldAction> get activeActions =>
      _actions.where((a) => !a.isWithdrawn).toList(growable: false);

  List<HomeRealWorldAction> get satisfiedActions => activeActions
      .where(
        (a) =>
            a.outcome != null &&
            !a.outcome!.isWithdrawn &&
            a.outcome!.outcome == HomeOutcomeChoice.satisfied,
      )
      .toList(growable: false);

  HomeNextUsefulAction? get nextUsefulAction {
    if (isLoading || isUnavailable || _dismissedNextAction) return null;
    final dueRoutine = activeRoutines
        .where((r) => r.streak.todayEligible && !r.streak.todayCompleted)
        .firstOrNull;
    if (dueRoutine != null) {
      return HomeNextUsefulAction(
        actionKey: 'routine_checkin_${dueRoutine.routineId}',
        priorityTier: 1,
        kind: 'routine_checkin',
        title: 'Check in: ${dueRoutine.title}',
        description:
            'Scheduled for today. Confirm once completed to keep your routine streak accurate.',
        destination: 'style_progress_habits',
        dismissible: true,
      );
    }
    final focusGoal = activeGoals.firstOrNull;
    if (focusGoal != null &&
        focusGoal.preparationProgress.totalActiveTasks > 0) {
      final remaining =
          focusGoal.preparationProgress.totalActiveTasks -
          focusGoal.preparationProgress.completedTasks;
      if (remaining > 0) {
        return HomeNextUsefulAction(
          actionKey: 'goal_prep_${focusGoal.goalId}',
          priorityTier: 2,
          kind: 'goal_preparation',
          title: 'Continue preparing: ${focusGoal.desiredOutcome}',
          description:
              '$remaining preparation ${remaining == 1 ? "step" : "steps"} remaining before your real-world try-on.',
          destination: 'style_progress_goals',
          dismissible: true,
        );
      }
    }
    if (_goals.isEmpty && _routines.isEmpty) {
      return const HomeNextUsefulAction(
        actionKey: 'first_goal',
        priorityTier: 1,
        kind: 'create_goal',
        title: 'Set your first style goal',
        description:
            'Start with one focused appearance or wardrobe outcome you want to prepare for.',
        destination: 'style_progress_goals',
        dismissible: false,
      );
    }
    return null;
  }

  void dismissNextAction() {
    _dismissedNextAction = true;
    _statusBanner = 'Next action dismissed.';
    notifyListeners();
  }

  void selectWeeklyOffset(int offset) {
    _weeklyOffset = offset;
    notifyListeners();
  }

  HomeWeeklyReview? get weeklyReview {
    if (isLoading || isUnavailable) return null;
    if (isPartial) {
      return const HomeWeeklyReview(
        weekOffset: 0,
        weekStart: '2026-12-14',
        weekEnd: '2026-12-20',
        periodLabel: 'Dec 14 – Dec 20, 2026',
        reviewTimezone: 'UTC',
        timezoneIsFallback: true,
        isCurrentWeek: true,
        isIncompleteWeek: true,
        dataStatus: 'partial',
        metrics: [
          HomeWeeklyReviewMetric(
            metricKey: 'prep_tasks',
            label: 'Preparation steps completed',
            count: 1,
            countingUnit: 'steps',
          ),
          HomeWeeklyReviewMetric(
            metricKey: 'routine_checkins',
            label: 'Routine check-ins',
            count: 2,
            countingUnit: 'check-ins',
          ),
        ],
        limitations: [
          'Timezone defaulted to UTC because no routine timezone is set yet.',
          'Some unified history sources are still syncing.',
        ],
        reflection: HomeWeeklyReviewReflectionState(
          persistenceAvailable: false,
          prompts: [
            'What felt easiest to maintain this week?',
            'Which single adjustment would make next week smoother?',
          ],
          statusMessage:
              'Reflection prompts are for personal review only (saving reflections is not active yet).',
        ),
      );
    }

    final checkInsCount = _weeklyOffset == 0
        ? _routines.fold<int>(
            0,
            (sum, r) => sum + r.streak.weeklySummary.completedDays,
          )
        : 5;
    final prepCompleted = _weeklyOffset == 0 ? completedPrepTasks : 3;
    final actionsCount = _weeklyOffset == 0 ? activeActions.length : 1;

    return HomeWeeklyReview(
      weekOffset: _weeklyOffset,
      weekStart: _weeklyOffset == 0 ? '2026-12-14' : '2026-12-07',
      weekEnd: _weeklyOffset == 0 ? '2026-12-20' : '2026-12-13',
      periodLabel: _weeklyOffset == 0
          ? 'Dec 14 – Dec 20, 2026'
          : 'Dec 7 – Dec 13, 2026',
      reviewTimezone: 'Asia/Kolkata',
      timezoneIsFallback: false,
      isCurrentWeek: _weeklyOffset == 0,
      isIncompleteWeek: _weeklyOffset == 0,
      dataStatus: 'ready',
      metrics: [
        HomeWeeklyReviewMetric(
          metricKey: 'prep_tasks',
          label: 'Preparation steps completed',
          count: prepCompleted,
          countingUnit: 'steps',
        ),
        HomeWeeklyReviewMetric(
          metricKey: 'routine_checkins',
          label: 'Routine check-ins',
          count: checkInsCount,
          countingUnit: 'check-ins',
        ),
        HomeWeeklyReviewMetric(
          metricKey: 'real_world_actions',
          label: 'Real-world actions',
          count: actionsCount,
          countingUnit: 'actions',
          isSelfReported: true,
        ),
      ],
      limitations: const [
        'Counts reflect verified records within the selected Monday–Sunday window.',
      ],
      reflection: const HomeWeeklyReviewReflectionState(
        persistenceAvailable: false,
        prompts: [
          'Which outfit or grooming choice felt most natural this week?',
          'Is there one preparation step you want to carry into next week?',
        ],
        statusMessage:
            'Optional reflection prompts — saving reflections is not active in this release.',
      ),
    );
  }

  // ── Goal & Task mutations ─────────────────────────────────────────────────

  void createGoal({
    required String category,
    required String desiredOutcome,
    required HomeGoalPriority priority,
    String? targetDate,
  }) {
    final now = DateTime.now().toIso8601String();
    final id = 'goal-${DateTime.now().millisecondsSinceEpoch}';
    _goals = [
      HomeStyleGoal(
        goalId: id,
        category: category,
        desiredOutcome: desiredOutcome,
        priority: priority,
        priorityRank: _goals.length + 1,
        targetDate: targetDate?.trim().isEmpty ?? true
            ? null
            : targetDate!.trim(),
        status: HomeGoalStatus.planned,
        createdAt: now,
        updatedAt: now,
      ),
      ..._goals,
    ];
    _statusBanner = 'Goal added.';
    notifyListeners();
  }

  void updateGoal({
    required String goalId,
    String? category,
    String? desiredOutcome,
    HomeGoalPriority? priority,
    HomeGoalStatus? status,
  }) {
    _goals = _goals
        .map((g) {
          if (g.goalId != goalId) return g;
          return g.copyWith(
            category: category,
            desiredOutcome: desiredOutcome,
            priority: priority,
            status: status,
          );
        })
        .toList(growable: false);
    _statusBanner = status != null
        ? 'Goal updated to ${status.label.toLowerCase()}.'
        : 'Goal updated.';
    notifyListeners();
  }

  void addPreparationTask({required String goalId, required String title}) {
    final now = DateTime.now();
    _goals = _goals
        .map((g) {
          if (g.goalId != goalId) return g;
          final nextTasks = [
            ...g.tasks,
            HomePreparationTask(
              taskId: 'task-${now.millisecondsSinceEpoch}',
              goalId: goalId,
              title: title,
              lifecycleState: 'active',
              isCompleted: false,
              source: 'customer',
              sortOrder: g.tasks.length + 1,
              version: 1,
              createdAt: now,
              updatedAt: now,
            ),
          ];
          return _recomputeGoalProgress(g, nextTasks);
        })
        .toList(growable: false);
    _statusBanner = 'Preparation step added.';
    notifyListeners();
  }

  void togglePreparationTask({required String goalId, required String taskId}) {
    final now = DateTime.now();
    _goals = _goals
        .map((g) {
          if (g.goalId != goalId) return g;
          final nextTasks = g.tasks
              .map((t) {
                if (t.taskId != taskId) return t;
                final done = !t.isCompleted;
                return HomePreparationTask(
                  taskId: t.taskId,
                  goalId: t.goalId,
                  title: t.title,
                  lifecycleState: t.lifecycleState,
                  isCompleted: done,
                  source: t.source,
                  sortOrder: t.sortOrder,
                  version: t.version + 1,
                  createdAt: t.createdAt,
                  updatedAt: now,
                  completedAt: done ? now : null,
                );
              })
              .toList(growable: false);
          return _recomputeGoalProgress(g, nextTasks);
        })
        .toList(growable: false);
    notifyListeners();
  }

  HomeStyleGoal _recomputeGoalProgress(
    HomeStyleGoal goal,
    List<HomePreparationTask> tasks,
  ) {
    final total = tasks.length;
    final done = tasks.where((t) => t.isCompleted).length;
    return goal.copyWith(
      tasks: tasks,
      preparationProgress: HomePreparationProgress(
        totalActiveTasks: total,
        completedTasks: done,
        ratio: total == 0 ? 0.0 : done / total,
        allTasksCompleted: total > 0 && done == total,
      ),
    );
  }

  // ── Challenge mutations ───────────────────────────────────────────────────

  void acceptChallenge(String challengeKey) {
    final suggestion = _suggestions
        .where((s) => s.challengeKey == challengeKey)
        .firstOrNull;
    if (suggestion == null) return;
    _suggestions = _suggestions
        .where((s) => s.challengeKey != challengeKey)
        .toList(growable: false);
    final now = DateTime.now();
    _challenges = [
      HomeStyleChallenge(
        challengeId: 'chal-${now.millisecondsSinceEpoch}',
        challengeKey: suggestion.challengeKey,
        challengeRevision: suggestion.revision,
        title: suggestion.title,
        domain: suggestion.domain,
        status: HomeChallengeStatus.active,
        explicitlyAccepted: true,
        progressCompleted: 0,
        progressTotal: suggestion.activities.length,
        version: 1,
        acceptedAt: now,
        activities: suggestion.activities,
      ),
      ..._challenges,
    ];
    _statusBanner = 'Challenge accepted.';
    notifyListeners();
  }

  void dismissChallengeSuggestion(String challengeKey) {
    _suggestions = _suggestions
        .where((s) => s.challengeKey != challengeKey)
        .toList(growable: false);
    _statusBanner = 'Suggestion dismissed.';
    notifyListeners();
  }

  void toggleChallengeStep({
    required String challengeId,
    required String stepId,
  }) {
    _challenges = _challenges
        .map((c) {
          if (c.challengeId != challengeId) return c;
          final steps = c.activities
              .map(
                (s) => s.stepId == stepId
                    ? HomeChallengeActivity(
                        stepId: s.stepId,
                        label: s.label,
                        completed: !s.completed,
                      )
                    : s,
              )
              .toList(growable: false);
          final done = steps.where((s) => s.completed).length;
          return HomeStyleChallenge(
            challengeId: c.challengeId,
            challengeKey: c.challengeKey,
            challengeRevision: c.challengeRevision,
            title: c.title,
            domain: c.domain,
            status: c.status,
            explicitlyAccepted: c.explicitlyAccepted,
            progressCompleted: done,
            progressTotal: steps.length,
            version: c.version + 1,
            acceptedAt: c.acceptedAt,
            completedAt: c.completedAt,
            activities: steps,
          );
        })
        .toList(growable: false);
    notifyListeners();
  }

  void updateChallengeStatus(String challengeId, HomeChallengeStatus status) {
    _challenges = _challenges
        .map((c) {
          if (c.challengeId != challengeId) return c;
          return HomeStyleChallenge(
            challengeId: c.challengeId,
            challengeKey: c.challengeKey,
            challengeRevision: c.challengeRevision,
            title: c.title,
            domain: c.domain,
            status: status,
            explicitlyAccepted: c.explicitlyAccepted,
            progressCompleted: c.progressCompleted,
            progressTotal: c.progressTotal,
            version: c.version + 1,
            acceptedAt: c.acceptedAt,
            completedAt: status == HomeChallengeStatus.completed
                ? DateTime.now()
                : c.completedAt,
            activities: c.activities,
          );
        })
        .toList(growable: false);
    _statusBanner = 'Challenge ${status.label.toLowerCase()}.';
    notifyListeners();
  }

  // ── Real-world action & outcome mutations ─────────────────────────────────

  void reportAction({
    required HomeActionType actionType,
    required String title,
    required HomeActionDatePrecision precision,
    String? occurredOn,
    String? approximatePeriod,
    String? goalId,
  }) {
    final now = DateTime.now();
    final id = 'act-${now.millisecondsSinceEpoch}';
    final newAction = HomeRealWorldAction(
      actionId: id,
      actionType: actionType,
      title: title,
      source: 'customer_reported',
      lifecycleState: 'reported',
      datePrecision: precision,
      occurredOn: occurredOn,
      approximatePeriod: approximatePeriod,
      goalId: goalId,
      version: 1,
      recordedAt: now,
      nextAction: const HomeOutcomeNextAction(
        kind: 'none',
        title: '',
        description: '',
      ),
    );
    _actions = [newAction, ..._actions];
    _journey = [
      HomeJourneyEntry(
        entryId: 'j-$id',
        kind: 'real_world_action',
        title: title,
        detail: '${actionType.label} · Customer-reported',
        lifecycleState: 'reported',
        occurredAt: now,
        linkedId: id,
      ),
      ..._journey,
    ];
    _statusBanner = 'Real-world action recorded.';
    notifyListeners();
  }

  void correctAction({
    required String actionId,
    required String title,
    required HomeActionDatePrecision precision,
    String? occurredOn,
    String? approximatePeriod,
  }) {
    _actions = _actions
        .map((a) {
          if (a.actionId != actionId) return a;
          return HomeRealWorldAction(
            actionId: a.actionId,
            actionType: a.actionType,
            title: title,
            source: a.source,
            lifecycleState: 'corrected',
            datePrecision: precision,
            occurredOn: occurredOn,
            approximatePeriod: approximatePeriod,
            goalId: a.goalId,
            version: a.version + 1,
            recordedAt: a.recordedAt,
            outcome: a.outcome,
            nextAction: a.nextAction,
          );
        })
        .toList(growable: false);
    _statusBanner = 'Action updated.';
    notifyListeners();
  }

  void withdrawAction(String actionId) {
    _actions = _actions
        .map((a) {
          if (a.actionId != actionId) return a;
          return HomeRealWorldAction(
            actionId: a.actionId,
            actionType: a.actionType,
            title: a.title,
            source: a.source,
            lifecycleState: 'withdrawn',
            datePrecision: a.datePrecision,
            occurredOn: a.occurredOn,
            approximatePeriod: a.approximatePeriod,
            goalId: a.goalId,
            version: a.version + 1,
            recordedAt: a.recordedAt,
            outcome: a.outcome,
            nextAction: const HomeOutcomeNextAction(
              kind: 'none',
              title: '',
              description: '',
            ),
          );
        })
        .toList(growable: false);
    _journey = _journey
        .map((e) {
          if (e.linkedId != actionId) return e;
          return HomeJourneyEntry(
            entryId: e.entryId,
            kind: e.kind,
            title: e.title,
            detail: e.detail,
            lifecycleState: 'withdrawn',
            occurredAt: e.occurredAt,
            linkedId: e.linkedId,
          );
        })
        .toList(growable: false);
    _statusBanner = 'Action withdrawn.';
    notifyListeners();
  }

  void recordOrEditOutcome({
    required String actionId,
    required HomeOutcomeChoice choice,
    String? feedbackNote,
  }) {
    final now = DateTime.now();
    _actions = _actions
        .map((a) {
          if (a.actionId != actionId) return a;
          final nextAction = choice == HomeOutcomeChoice.satisfied
              ? const HomeOutcomeNextAction(
                  kind: 'maintenance_habit',
                  title: 'Build a maintenance habit',
                  description:
                      'Keep this look effortless with a gentle recurring check-in.',
                  destination: 'style_progress_habits',
                )
              : choice == HomeOutcomeChoice.partiallySatisfied
              ? HomeOutcomeNextAction(
                  kind: 'stylist_refinement',
                  title: 'Refine with AI Stylist',
                  description:
                      'Explore a small silhouette or proportion tweak.',
                  destination: 'stylist',
                  editableDraft:
                      'Help me refine "${a.title}" after my recent try-on.',
                )
              : const HomeOutcomeNextAction(
                  kind: 'none',
                  title: '',
                  description: '',
                );
          return HomeRealWorldAction(
            actionId: a.actionId,
            actionType: a.actionType,
            title: a.title,
            source: a.source,
            lifecycleState: a.lifecycleState,
            datePrecision: a.datePrecision,
            occurredOn: a.occurredOn,
            approximatePeriod: a.approximatePeriod,
            goalId: a.goalId,
            version: a.version,
            recordedAt: a.recordedAt,
            outcome: HomeStyleOutcome(
              outcomeId: a.outcome?.outcomeId ?? 'out-$actionId',
              actionId: actionId,
              outcome: choice,
              lifecycleState: 'recorded',
              feedbackNote: feedbackNote,
              version: (a.outcome?.version ?? 0) + 1,
              recordedAt: a.outcome?.recordedAt ?? now,
            ),
            nextAction: nextAction,
          );
        })
        .toList(growable: false);
    _statusBanner = 'Outcome saved.';
    notifyListeners();
  }

  void withdrawOutcome(String actionId) {
    _actions = _actions
        .map((a) {
          if (a.actionId != actionId || a.outcome == null) return a;
          return HomeRealWorldAction(
            actionId: a.actionId,
            actionType: a.actionType,
            title: a.title,
            source: a.source,
            lifecycleState: a.lifecycleState,
            datePrecision: a.datePrecision,
            occurredOn: a.occurredOn,
            approximatePeriod: a.approximatePeriod,
            goalId: a.goalId,
            version: a.version,
            recordedAt: a.recordedAt,
            outcome: HomeStyleOutcome(
              outcomeId: a.outcome!.outcomeId,
              actionId: actionId,
              outcome: a.outcome!.outcome,
              lifecycleState: 'withdrawn',
              feedbackNote: a.outcome!.feedbackNote,
              version: a.outcome!.version + 1,
              recordedAt: a.outcome!.recordedAt,
            ),
            nextAction: const HomeOutcomeNextAction(
              kind: 'none',
              title: '',
              description: '',
            ),
          );
        })
        .toList(growable: false);
    _statusBanner = 'Outcome withdrawn.';
    notifyListeners();
  }

  HomeStyleRoutine _copyRoutine(
    HomeStyleRoutine r, {
    HomeRoutineLifecycle? lifecycleState,
    List<HomeScheduleRevision>? scheduleRevisions,
    HomeRoutineStreak? streak,
    List<HomeRoutineCheckIn>? recentCheckIns,
    String? goalId,
    String? linkedResourceType,
    String? linkedResourceId,
  }) => HomeStyleRoutine(
    routineId: r.routineId,
    goalId: goalId ?? r.goalId,
    title: r.title,
    description: r.description,
    domain: r.domain,
    source: r.source,
    explicitlyAccepted: r.explicitlyAccepted,
    lifecycleState: lifecycleState ?? r.lifecycleState,
    timezone: r.timezone,
    currentScheduleRevision: scheduleRevisions != null
        ? scheduleRevisions.length
        : r.currentScheduleRevision,
    scheduleRevisions: scheduleRevisions ?? r.scheduleRevisions,
    startedOn: r.startedOn,
    version: r.version + 1,
    streak: streak ?? r.streak,
    recentCheckIns: recentCheckIns ?? r.recentCheckIns,
    linkedResourceType: linkedResourceType ?? r.linkedResourceType,
    linkedResourceId: linkedResourceId ?? r.linkedResourceId,
    linkedResourceStatus: r.linkedResourceStatus,
  );

  // ── Routine mutations ─────────────────────────────────────────────────────

  void toggleRoutineToday(String routineId) {
    _routines = _routines
        .map((r) {
          if (r.routineId != routineId) return r;
          final wasDone = r.streak.todayCompleted;
          final nowDone = !wasDone;
          final delta = nowDone ? 1 : -1;
          final nextCurrent = (r.streak.currentStreak + delta).clamp(0, 999);
          final nextLongest = nextCurrent > r.streak.longestStreak
              ? nextCurrent
              : r.streak.longestStreak;
          final nextWeeklyDone = (r.streak.weeklySummary.completedDays + delta)
              .clamp(0, r.streak.weeklySummary.scheduledDays);
          const todayIso = '2026-12-17';
          final updatedCheckIns = nowDone
              ? [
                  HomeRoutineCheckIn(
                    checkInId: 'ci-${DateTime.now().millisecondsSinceEpoch}',
                    routineId: r.routineId,
                    scheduledDate: todayIso,
                    scheduleRevision: r.currentScheduleRevision,
                    status: 'completed',
                    version: 1,
                    completedAt: DateTime.now(),
                  ),
                  ...r.recentCheckIns.where((c) => c.scheduledDate != todayIso),
                ]
              : r.recentCheckIns
                    .where((c) => c.scheduledDate != todayIso)
                    .toList(growable: false);
          final nextCompletedDates = updatedCheckIns
              .where((c) => c.isCompleted)
              .map((c) => c.scheduledDate)
              .toList(growable: false);
          return _copyRoutine(
            r,
            streak: HomeRoutineStreak(
              currentStreak: nextCurrent,
              longestStreak: nextLongest,
              completedEligiblePeriods:
                  (r.streak.completedEligiblePeriods + delta).clamp(0, 999),
              missedEligiblePeriods: r.streak.missedEligiblePeriods,
              openCurrentPeriod: !nowDone,
              todayEligible: r.streak.todayEligible,
              todayCompleted: nowDone,
              weeklySummary: HomeWeeklyActivity(
                weekStart: r.streak.weeklySummary.weekStart,
                weekEnd: r.streak.weeklySummary.weekEnd,
                scheduledDays: r.streak.weeklySummary.scheduledDays,
                completedDays: nextWeeklyDone,
                missedDays: r.streak.weeklySummary.missedDays,
                openDays:
                    (r.streak.weeklySummary.scheduledDays - nextWeeklyDone)
                        .clamp(0, 7),
                completedDates: nextCompletedDates,
              ),
            ),
            recentCheckIns: updatedCheckIns,
          );
        })
        .toList(growable: false);
    notifyListeners();
  }

  void correctPastCheckIn({
    required String routineId,
    required String scheduledDate,
    required bool markCompleted,
  }) {
    _routines = _routines
        .map((r) {
          if (r.routineId != routineId) return r;
          final filtered = r.recentCheckIns
              .where((c) => c.scheduledDate != scheduledDate)
              .toList();
          if (markCompleted) {
            filtered.insert(
              0,
              HomeRoutineCheckIn(
                checkInId: 'ci-corr-${DateTime.now().millisecondsSinceEpoch}',
                routineId: r.routineId,
                scheduledDate: scheduledDate,
                scheduleRevision: r.currentScheduleRevision,
                status: 'completed',
                version: 1,
                correctedAt: DateTime.now(),
              ),
            );
          }
          final delta = markCompleted ? 1 : -1;
          final nextWeeklyDone = (r.streak.weeklySummary.completedDays + delta)
              .clamp(0, r.streak.weeklySummary.scheduledDays);
          return _copyRoutine(
            r,
            streak: HomeRoutineStreak(
              currentStreak: (r.streak.currentStreak + delta).clamp(0, 999),
              longestStreak: r.streak.longestStreak,
              completedEligiblePeriods:
                  (r.streak.completedEligiblePeriods + delta).clamp(0, 999),
              missedEligiblePeriods: r.streak.missedEligiblePeriods,
              openCurrentPeriod: r.streak.openCurrentPeriod,
              todayEligible: r.streak.todayEligible,
              todayCompleted: r.streak.todayCompleted,
              weeklySummary: HomeWeeklyActivity(
                weekStart: r.streak.weeklySummary.weekStart,
                weekEnd: r.streak.weeklySummary.weekEnd,
                scheduledDays: r.streak.weeklySummary.scheduledDays,
                completedDays: nextWeeklyDone,
                missedDays: r.streak.weeklySummary.missedDays,
                openDays:
                    (r.streak.weeklySummary.scheduledDays - nextWeeklyDone)
                        .clamp(0, 7),
                completedDates: filtered
                    .where((c) => c.isCompleted)
                    .map((c) => c.scheduledDate)
                    .toList(growable: false),
              ),
            ),
            recentCheckIns: filtered,
          );
        })
        .toList(growable: false);
    _statusBanner = 'Past check-in corrected for $scheduledDate.';
    notifyListeners();
  }

  void saveRoutine({
    String? routineId,
    required String title,
    required HomeScheduleKind scheduleKind,
    required List<int> weekdays,
    String? linkedResourceType,
    String? linkedResourceId,
  }) {
    if (routineId == null) {
      final schedCount = scheduleKind == HomeScheduleKind.daily
          ? 7
          : weekdays.length;
      _routines = [
        HomeStyleRoutine(
          routineId: 'rout-${DateTime.now().millisecondsSinceEpoch}',
          title: title,
          domain: 'general',
          source: 'customer',
          explicitlyAccepted: true,
          lifecycleState: HomeRoutineLifecycle.active,
          timezone: 'Asia/Kolkata',
          currentScheduleRevision: 1,
          startedOn: '2026-12-17',
          version: 1,
          linkedResourceType: linkedResourceType,
          linkedResourceId: linkedResourceId,
          goalId: linkedResourceType == 'goal' ? linkedResourceId : null,
          scheduleRevisions: [
            HomeScheduleRevision(
              revision: 1,
              kind: scheduleKind,
              weekdays: weekdays,
              effectiveFrom: '2026-12-17',
            ),
          ],
          streak: HomeRoutineStreak(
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
              scheduledDays: schedCount,
              completedDays: 0,
              missedDays: 0,
              openDays: schedCount,
              completedDates: const [],
            ),
          ),
          recentCheckIns: const [],
        ),
        ..._routines,
      ];
      _statusBanner = 'Routine created.';
    } else {
      _routines = _routines
          .map((r) {
            if (r.routineId != routineId) return r;
            return HomeStyleRoutine(
              routineId: r.routineId,
              title: title,
              domain: r.domain,
              source: r.source,
              explicitlyAccepted: r.explicitlyAccepted,
              lifecycleState: r.lifecycleState,
              timezone: r.timezone,
              currentScheduleRevision: r.currentScheduleRevision + 1,
              startedOn: r.startedOn,
              version: r.version + 1,
              goalId: linkedResourceType == 'goal' ? linkedResourceId : null,
              linkedResourceType: linkedResourceType,
              linkedResourceId: linkedResourceId,
              linkedResourceStatus: r.linkedResourceStatus,
              scheduleRevisions: [
                ...r.scheduleRevisions,
                HomeScheduleRevision(
                  revision: r.currentScheduleRevision + 1,
                  kind: scheduleKind,
                  weekdays: weekdays,
                  effectiveFrom: '2026-12-17',
                ),
              ],
              streak: r.streak,
              recentCheckIns: r.recentCheckIns,
            );
          })
          .toList(growable: false);
      _statusBanner = 'Routine updated.';
    }
    notifyListeners();
  }

  void updateRoutineLifecycle(
    String routineId,
    HomeRoutineLifecycle lifecycleState,
  ) {
    _routines = _routines
        .map((r) {
          if (r.routineId != routineId) return r;
          return _copyRoutine(r, lifecycleState: lifecycleState);
        })
        .toList(growable: false);
    _statusBanner = 'Routine ${lifecycleState.label.toLowerCase()}.';
    notifyListeners();
  }

  // ── Preset data loader ────────────────────────────────────────────────────

  void _loadPreset(PrototypeUserPreset preset) {
    switch (preset) {
      case PrototypeUserPreset.newUser:
      case PrototypeUserPreset.loading:
      case PrototypeUserPreset.unavailable:
        _goals = [];
        _routines = [];
        _suggestions = [];
        _challenges = [];
        _actions = [];
        _journey = [];
        _milestones = [];
        return;

      case PrototypeUserPreset.partialProfile:
        _goals = [
          HomeStyleGoal(
            goalId: 'g-partial-1',
            category: 'wardrobe',
            desiredOutcome: 'Build a sharp 3-piece office rotation',
            priority: HomeGoalPriority.high,
            priorityRank: 1,
            targetDate: '2026-12-28',
            status: HomeGoalStatus.planned,
            createdAt: '2026-12-15T09:00:00Z',
            updatedAt: '2026-12-16T10:00:00Z',
            preparationProgress: const HomePreparationProgress(
              totalActiveTasks: 2,
              completedTasks: 1,
              ratio: 0.5,
            ),
            tasks: [
              HomePreparationTask(
                taskId: 't-p1',
                goalId: 'g-partial-1',
                title: 'Audit existing neutral shirts for collar crispness',
                lifecycleState: 'active',
                isCompleted: true,
                source: 'customer',
                sortOrder: 1,
                version: 1,
                createdAt: DateTime(2026, 12, 15, 9),
                updatedAt: DateTime(2026, 12, 16, 8),
              ),
              HomePreparationTask(
                taskId: 't-p2',
                goalId: 'g-partial-1',
                title: 'Compare tapered trouser hem length with loafers',
                lifecycleState: 'active',
                isCompleted: false,
                source: 'customer',
                sortOrder: 2,
                version: 1,
                createdAt: DateTime(2026, 12, 15, 9),
                updatedAt: DateTime(2026, 12, 15, 9),
              ),
            ],
          ),
        ];
        _routines = [
          HomeStyleRoutine(
            routineId: 'r-partial-1',
            title: 'Evening garment steam & prep',
            domain: 'wardrobe',
            source: 'customer',
            explicitlyAccepted: true,
            lifecycleState: HomeRoutineLifecycle.active,
            timezone: 'UTC',
            currentScheduleRevision: 1,
            startedOn: '2026-12-14',
            version: 1,
            goalId: 'g-partial-1',
            linkedResourceType: 'goal',
            linkedResourceId: 'g-partial-1',
            scheduleRevisions: const [
              HomeScheduleRevision(
                revision: 1,
                kind: HomeScheduleKind.customWeekdays,
                weekdays: [1, 3, 5],
                effectiveFrom: '2026-12-14',
              ),
            ],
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
                scheduledDays: 3,
                completedDays: 2,
                missedDays: 0,
                openDays: 1,
                completedDates: ['2026-12-14', '2026-12-16'],
              ),
            ),
            recentCheckIns: const [
              HomeRoutineCheckIn(
                checkInId: 'ci-p1',
                routineId: 'r-partial-1',
                scheduledDate: '2026-12-16',
                scheduleRevision: 1,
                status: 'completed',
                version: 1,
              ),
              HomeRoutineCheckIn(
                checkInId: 'ci-p2',
                routineId: 'r-partial-1',
                scheduledDate: '2026-12-14',
                scheduleRevision: 1,
                status: 'completed',
                version: 1,
              ),
            ],
          ),
        ];
        _suggestions = [];
        _challenges = [];
        _actions = [];
        _journey = [
          HomeJourneyEntry(
            entryId: 'j-p1',
            kind: 'routine_checkin',
            title: 'Evening garment steam & prep',
            detail: 'Routine check-in completed',
            lifecycleState: 'completed',
            occurredAt: DateTime(2026, 12, 16, 20, 15),
          ),
        ];
        _milestones = [];
        return;

      case PrototypeUserPreset.returningUser:
        _goals = [
          HomeStyleGoal(
            goalId: 'g-1',
            category: 'occasion',
            desiredOutcome: 'Dial in a tailored evening look for Friday dinner',
            priority: HomeGoalPriority.high,
            priorityRank: 1,
            targetDate: '2026-12-19',
            status: HomeGoalStatus.inProgress,
            createdAt: '2026-12-10T10:00:00Z',
            updatedAt: '2026-12-16T14:00:00Z',
            preparationProgress: const HomePreparationProgress(
              totalActiveTasks: 3,
              completedTasks: 2,
              ratio: 2 / 3,
            ),
            tasks: [
              HomePreparationTask(
                taskId: 't-1',
                goalId: 'g-1',
                title: 'Pair navy blazer with crisp white oxford shirt',
                lifecycleState: 'active',
                isCompleted: true,
                source: 'customer',
                sortOrder: 1,
                version: 1,
                createdAt: DateTime(2026, 12, 10, 10),
                updatedAt: DateTime(2026, 12, 12, 10),
              ),
              HomePreparationTask(
                taskId: 't-2',
                goalId: 'g-1',
                title: 'Brush suede loafers and check belt tone match',
                lifecycleState: 'active',
                isCompleted: true,
                source: 'customer',
                sortOrder: 2,
                version: 1,
                createdAt: DateTime(2026, 12, 10, 10, 5),
                updatedAt: DateTime(2026, 12, 15, 18),
              ),
              HomePreparationTask(
                taskId: 't-3',
                goalId: 'g-1',
                title: 'Confirm sleeve cuff proportion in natural light',
                lifecycleState: 'active',
                isCompleted: false,
                source: 'customer',
                sortOrder: 3,
                version: 1,
                createdAt: DateTime(2026, 12, 10, 10, 10),
                updatedAt: DateTime(2026, 12, 10, 10, 10),
              ),
            ],
          ),
          HomeStyleGoal(
            goalId: 'g-2',
            category: 'hair',
            desiredOutcome: 'Maintain textured crop with cleaner temple taper',
            priority: HomeGoalPriority.medium,
            priorityRank: 2,
            status: HomeGoalStatus.paused,
            createdAt: '2026-12-01T10:00:00Z',
            updatedAt: '2026-12-12T10:00:00Z',
            preparationProgress: const HomePreparationProgress(
              totalActiveTasks: 1,
              completedTasks: 1,
              ratio: 1.0,
              allTasksCompleted: true,
            ),
            tasks: [
              HomePreparationTask(
                taskId: 't-4',
                goalId: 'g-2',
                title: 'Save side-profile barber reference',
                lifecycleState: 'active',
                isCompleted: true,
                source: 'customer',
                sortOrder: 1,
                version: 1,
                createdAt: DateTime(2026, 12, 1, 10),
                updatedAt: DateTime(2026, 12, 2, 10),
              ),
            ],
          ),
          HomeStyleGoal(
            goalId: 'g-3',
            category: 'wardrobe',
            desiredOutcome: 'Streamline weekday knitwear palette to 3 tones',
            priority: HomeGoalPriority.low,
            priorityRank: 3,
            status: HomeGoalStatus.completed,
            createdAt: '2026-11-20T10:00:00Z',
            updatedAt: '2026-12-09T10:00:00Z',
            preparationProgress: const HomePreparationProgress(
              totalActiveTasks: 2,
              completedTasks: 2,
              ratio: 1.0,
              allTasksCompleted: true,
            ),
            tasks: [
              HomePreparationTask(
                taskId: 't-5',
                goalId: 'g-3',
                title: 'Group merino knits by warm vs cool undertone',
                lifecycleState: 'active',
                isCompleted: true,
                source: 'customer',
                sortOrder: 1,
                version: 1,
                createdAt: DateTime(2026, 11, 20, 10),
                updatedAt: DateTime(2026, 12, 1, 10),
              ),
              HomePreparationTask(
                taskId: 't-6',
                goalId: 'g-3',
                title: 'Retire stretched ribbed crewneck',
                lifecycleState: 'active',
                isCompleted: true,
                source: 'customer',
                sortOrder: 2,
                version: 1,
                createdAt: DateTime(2026, 11, 20, 10, 5),
                updatedAt: DateTime(2026, 12, 8, 10),
              ),
            ],
          ),
        ];

        _routines = [
          const HomeStyleRoutine(
            routineId: 'r-1',
            title: 'Morning grooming & beard line-up check',
            domain: 'grooming',
            source: 'customer',
            explicitlyAccepted: true,
            lifecycleState: HomeRoutineLifecycle.active,
            timezone: 'Asia/Kolkata',
            currentScheduleRevision: 1,
            startedOn: '2026-12-01',
            version: 1,
            linkedResourceType: 'grooming_guide',
            linkedResourceId: 'guide-beard-taper',
            scheduleRevisions: [
              HomeScheduleRevision(
                revision: 1,
                kind: HomeScheduleKind.daily,
                weekdays: [1, 2, 3, 4, 5, 6, 7],
                effectiveFrom: '2026-12-01',
              ),
            ],
            streak: HomeRoutineStreak(
              currentStreak: 4,
              longestStreak: 7,
              completedEligiblePeriods: 4,
              missedEligiblePeriods: 0,
              openCurrentPeriod: true,
              todayEligible: true,
              todayCompleted: false,
              weeklySummary: HomeWeeklyActivity(
                weekStart: '2026-12-14',
                weekEnd: '2026-12-20',
                scheduledDays: 7,
                completedDays: 3,
                missedDays: 0,
                openDays: 4,
                completedDates: ['2026-12-14', '2026-12-15', '2026-12-16'],
              ),
            ),
            recentCheckIns: [
              HomeRoutineCheckIn(
                checkInId: 'ci-1',
                routineId: 'r-1',
                scheduledDate: '2026-12-16',
                scheduleRevision: 1,
                status: 'completed',
                version: 1,
              ),
              HomeRoutineCheckIn(
                checkInId: 'ci-2',
                routineId: 'r-1',
                scheduledDate: '2026-12-15',
                scheduleRevision: 1,
                status: 'completed',
                version: 1,
              ),
              HomeRoutineCheckIn(
                checkInId: 'ci-3',
                routineId: 'r-1',
                scheduledDate: '2026-12-14',
                scheduleRevision: 1,
                status: 'completed',
                version: 1,
              ),
            ],
          ),
          const HomeStyleRoutine(
            routineId: 'r-2',
            title: 'Sunday outfit lay-flat & shoe care',
            domain: 'wardrobe',
            source: 'customer',
            explicitlyAccepted: true,
            lifecycleState: HomeRoutineLifecycle.active,
            timezone: 'Asia/Kolkata',
            currentScheduleRevision: 1,
            startedOn: '2026-12-01',
            version: 1,
            linkedResourceType: 'wardrobe_item',
            linkedResourceId: 'w-suede-loafers',
            scheduleRevisions: [
              HomeScheduleRevision(
                revision: 1,
                kind: HomeScheduleKind.customWeekdays,
                weekdays: [2, 5, 7],
                effectiveFrom: '2026-12-01',
              ),
            ],
            streak: HomeRoutineStreak(
              currentStreak: 3,
              longestStreak: 5,
              completedEligiblePeriods: 3,
              missedEligiblePeriods: 0,
              openCurrentPeriod: false,
              todayEligible: false,
              todayCompleted: false,
              weeklySummary: HomeWeeklyActivity(
                weekStart: '2026-12-14',
                weekEnd: '2026-12-20',
                scheduledDays: 3,
                completedDays: 1,
                missedDays: 0,
                openDays: 2,
                completedDates: ['2026-12-15'],
              ),
            ),
            recentCheckIns: [
              HomeRoutineCheckIn(
                checkInId: 'ci-4',
                routineId: 'r-2',
                scheduledDate: '2026-12-15',
                scheduleRevision: 1,
                status: 'completed',
                version: 1,
              ),
            ],
          ),
        ];

        _suggestions = [
          const HomeChallengeSuggestion(
            challengeKey: 'three_day_tonal_capsule',
            revision: 1,
            title: '3-Day Tonal Capsule Focus',
            description:
                'Wear one cohesive neutral palette across three days using pieces you already own.',
            purpose:
                'Build effortless daily coordination from existing pieces.',
            domain: 'wardrobe',
            destination: 'style_progress_goals',
            actionLabel: 'Accept challenge',
            eligible: true,
            activities: [
              HomeChallengeActivity(
                stepId: 's1',
                label: 'Select 2 base trousers and 3 tops',
              ),
              HomeChallengeActivity(
                stepId: 's2',
                label: 'Wear combination on Day 1',
              ),
              HomeChallengeActivity(
                stepId: 's3',
                label: 'Note fit comfort after Day 3',
              ),
            ],
          ),
        ];

        _challenges = [
          HomeStyleChallenge(
            challengeId: 'c-1',
            challengeKey: 'collar_proportion_week',
            challengeRevision: 1,
            title: 'Collar & Layering Balance',
            domain: 'personal_style',
            status: HomeChallengeStatus.active,
            explicitlyAccepted: true,
            progressCompleted: 1,
            progressTotal: 2,
            version: 1,
            acceptedAt: DateTime(2026, 12, 12, 9),
            activities: const [
              HomeChallengeActivity(
                stepId: 'cs-1',
                label: 'Try oxford collar under merino crew',
                completed: true,
              ),
              HomeChallengeActivity(
                stepId: 'cs-2',
                label: 'Compare blazer lapel alignment',
                completed: false,
              ),
            ],
          ),
        ];

        _actions = [
          HomeRealWorldAction(
            actionId: 'a-1',
            actionType: HomeActionType.woreSelectedOutfit,
            title: 'Wore navy blazer & olive chinos to client lunch',
            source: 'customer_reported',
            lifecycleState: 'reported',
            datePrecision: HomeActionDatePrecision.exact,
            occurredOn: '2026-12-15',
            goalId: 'g-1',
            version: 1,
            recordedAt: DateTime(2026, 12, 15, 15),
            outcome: HomeStyleOutcome(
              outcomeId: 'o-1',
              actionId: 'a-1',
              outcome: HomeOutcomeChoice.satisfied,
              lifecycleState: 'recorded',
              feedbackNote: 'Felt composed and effortless all afternoon.',
              version: 1,
              recordedAt: DateTime(2026, 12, 15, 16),
            ),
            nextAction: const HomeOutcomeNextAction(
              kind: 'maintenance_habit',
              title: 'Build a maintenance habit',
              description:
                  'Keep this combination ready with a weekly steamer check.',
              destination: 'style_progress_habits',
            ),
          ),
        ];

        _milestones = [
          const HomeDerivedMilestone(
            milestoneId: 'first_goal_completed',
            revision: 1,
            title: 'First Style Goal Completed',
            purpose: 'Recognize finishing your first personal style goal.',
            qualifyingEvidence: '1 completed goal',
            scope: 'current_state',
            reconciliationRule: 'goal_completed',
            safeWording:
                'Completed "Streamline weekday knitwear palette to 3 tones".',
            qualified: true,
            achievedDateKnown: true,
            achievedAt: '2026-12-09T10:00:00Z',
          ),
          const HomeDerivedMilestone(
            milestoneId: 'first_voluntary_reflection',
            revision: 1,
            title: 'First Real-World Outcome Recorded',
            purpose: 'Recognize recording an honest real-world outcome.',
            qualifyingEvidence: '1 non-empty outcome',
            scope: 'current_state',
            reconciliationRule: 'outcome_recorded',
            safeWording: 'Recorded an honest outcome for a worn outfit.',
            qualified: true,
            achievedDateKnown: true,
            achievedAt: '2026-12-15T16:00:00Z',
          ),
        ];

        _journey = [
          HomeJourneyEntry(
            entryId: 'j-1',
            kind: 'routine_checkin',
            title: 'Morning grooming & beard line-up check',
            detail: 'Routine check-in completed',
            lifecycleState: 'completed',
            occurredAt: DateTime(2026, 12, 16, 8, 10),
          ),
          HomeJourneyEntry(
            entryId: 'j-2',
            kind: 'outcome',
            title: 'Client lunch outfit — Satisfied',
            detail: 'Felt composed and effortless all afternoon.',
            lifecycleState: 'recorded',
            occurredAt: DateTime(2026, 12, 15, 16, 0),
            linkedId: 'a-1',
          ),
          HomeJourneyEntry(
            entryId: 'j-3',
            kind: 'real_world_action',
            title: 'Wore navy blazer & olive chinos to client lunch',
            detail: 'Outfit worn · Customer-reported (Exact date)',
            lifecycleState: 'reported',
            occurredAt: DateTime(2026, 12, 15, 15, 0),
            linkedId: 'a-1',
          ),
          HomeJourneyEntry(
            entryId: 'j-4',
            kind: 'challenge',
            title: 'Accepted: Collar & Layering Balance',
            detail: '1 of 2 steps confirmed',
            lifecycleState: 'active',
            occurredAt: DateTime(2026, 12, 12, 9, 0),
          ),
          HomeJourneyEntry(
            entryId: 'j-5',
            kind: 'goal',
            title: 'Completed: Streamline weekday knitwear palette to 3 tones',
            detail: 'Wardrobe goal',
            lifecycleState: 'completed',
            occurredAt: DateTime(2026, 12, 9, 10, 0),
          ),
        ];
        return;
    }
  }
}
