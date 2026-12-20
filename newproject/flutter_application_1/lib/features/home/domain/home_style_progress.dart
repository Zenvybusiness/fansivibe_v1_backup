import 'package:flutter/foundation.dart';

import 'home_customer_context.dart';

/// Lifecycle states for a customer-authorized Style Progress goal.
enum HomeGoalStatus {
  planned('planned', 'Planned'),
  inProgress('in_progress', 'In progress'),
  paused('paused', 'Paused'),
  completed('completed', 'Completed'),
  cancelled('cancelled', 'Cancelled');

  const HomeGoalStatus(this.wireValue, this.label);
  final String wireValue;
  final String label;

  static HomeGoalStatus fromWire(String? raw) => switch (raw) {
    'in_progress' => HomeGoalStatus.inProgress,
    'paused' => HomeGoalStatus.paused,
    'completed' => HomeGoalStatus.completed,
    'cancelled' => HomeGoalStatus.cancelled,
    _ => HomeGoalStatus.planned,
  };
}

/// Priority levels for a customer-authorized goal.
enum HomeGoalPriority {
  high('high', 'High'),
  medium('medium', 'Medium'),
  low('low', 'Low');

  const HomeGoalPriority(this.wireValue, this.label);
  final String wireValue;
  final String label;

  static HomeGoalPriority? fromWire(String? raw) => switch (raw) {
    'high' => HomeGoalPriority.high,
    'medium' => HomeGoalPriority.medium,
    'low' => HomeGoalPriority.low,
    _ => null,
  };
}

/// Derived preparation progress for a goal.
///
/// Completing all preparation tasks never marks a goal completed or fabricates
/// a real-world action or outcome.
@immutable
class HomePreparationProgress {
  const HomePreparationProgress({
    this.totalActiveTasks = 0,
    this.completedTasks = 0,
    this.ratio = 0.0,
    this.allTasksCompleted = false,
  });

  final int totalActiveTasks;
  final int completedTasks;
  final double ratio;
  final bool allTasksCompleted;

  factory HomePreparationProgress.fromJson(Map<String, dynamic> json) =>
      HomePreparationProgress(
        totalActiveTasks: (json['totalActiveTasks'] as num?)?.toInt() ?? 0,
        completedTasks: (json['completedTasks'] as num?)?.toInt() ?? 0,
        ratio: (json['ratio'] as num?)?.toDouble() ?? 0.0,
        allTasksCompleted: json['allTasksCompleted'] == true,
      );
}

/// Owner-scoped preparation task linked to a [HomeStyleGoal].
@immutable
class HomePreparationTask {
  const HomePreparationTask({
    required this.taskId,
    required this.goalId,
    required this.title,
    required this.lifecycleState,
    required this.isCompleted,
    required this.source,
    required this.sortOrder,
    required this.version,
    required this.createdAt,
    required this.updatedAt,
    this.description,
    this.completedAt,
    this.linkedResourceId,
    this.linkedResourceType,
    this.linkedResourceRevision,
  });

  final String taskId;
  final String goalId;
  final String title;
  final String? description;
  final String lifecycleState;
  final bool isCompleted;
  final DateTime? completedAt;
  final String source;
  final String? linkedResourceId;
  final String? linkedResourceType;
  final String? linkedResourceRevision;
  final int sortOrder;
  final int version;
  final DateTime createdAt;
  final DateTime updatedAt;

  static HomePreparationTask? fromJson(Object? raw) {
    if (raw is! Map<String, dynamic>) return null;
    final taskId = raw['taskId'] as String?;
    final goalId = raw['goalId'] as String?;
    final title = raw['title'] as String?;
    final createdAtRaw = raw['createdAt'] as String?;
    final updatedAtRaw = raw['updatedAt'] as String?;
    if (taskId == null ||
        goalId == null ||
        title == null ||
        createdAtRaw == null ||
        updatedAtRaw == null) {
      return null;
    }
    final createdAt = DateTime.tryParse(createdAtRaw);
    final updatedAt = DateTime.tryParse(updatedAtRaw);
    if (createdAt == null || updatedAt == null) return null;

    final completedRaw = raw['completedAt'] as String?;
    return HomePreparationTask(
      taskId: taskId,
      goalId: goalId,
      title: title,
      description: raw['description'] as String?,
      lifecycleState: (raw['lifecycleState'] as String?) ?? 'active',
      isCompleted: raw['isCompleted'] == true,
      completedAt: completedRaw == null ? null : DateTime.tryParse(completedRaw),
      source: (raw['source'] as String?) ?? 'user',
      linkedResourceId: raw['linkedResourceId'] as String?,
      linkedResourceType: raw['linkedResourceType'] as String?,
      linkedResourceRevision: raw['linkedResourceRevision'] as String?,
      sortOrder: (raw['sortOrder'] as num?)?.toInt() ?? 0,
      version: (raw['version'] as num?)?.toInt() ?? 1,
      createdAt: createdAt,
      updatedAt: updatedAt,
    );
  }
}

/// Owner-scoped Style Progress goal backed by `StructuredGoal` + preparation tasks.
@immutable
class HomeStyleGoal {
  const HomeStyleGoal({
    required this.goalId,
    required this.category,
    required this.desiredOutcome,
    required this.status,
    required this.createdAt,
    required this.updatedAt,
    this.targetSubject,
    this.priority,
    this.priorityRank,
    this.targetDate,
    this.successCriteria,
    this.linkedReferenceId,
    this.linkedReferenceDomain,
    this.linkedReferenceRevision,
    this.preparationProgress = const HomePreparationProgress(),
    this.tasks = const [],
  });

  final String goalId;
  final String category;
  final String? targetSubject;
  final String desiredOutcome;
  final HomeGoalPriority? priority;
  final int? priorityRank;
  final String? targetDate;
  final String? successCriteria;
  final HomeGoalStatus status;
  final String? linkedReferenceId;
  final String? linkedReferenceDomain;
  final String? linkedReferenceRevision;
  final String createdAt;
  final String updatedAt;
  final HomePreparationProgress preparationProgress;
  final List<HomePreparationTask> tasks;

  bool get isActive =>
      status == HomeGoalStatus.planned ||
      status == HomeGoalStatus.inProgress ||
      status == HomeGoalStatus.paused;

  HomeStyleGoal copyWith({
    String? category,
    String? desiredOutcome,
    HomeGoalPriority? priority,
    int? priorityRank,
    HomeGoalStatus? status,
    HomePreparationProgress? preparationProgress,
    List<HomePreparationTask>? tasks,
  }) => HomeStyleGoal(
    goalId: goalId,
    category: category ?? this.category,
    targetSubject: targetSubject,
    desiredOutcome: desiredOutcome ?? this.desiredOutcome,
    priority: priority ?? this.priority,
    priorityRank: priorityRank ?? this.priorityRank,
    targetDate: targetDate,
    successCriteria: successCriteria,
    status: status ?? this.status,
    linkedReferenceId: linkedReferenceId,
    linkedReferenceDomain: linkedReferenceDomain,
    linkedReferenceRevision: linkedReferenceRevision,
    createdAt: createdAt,
    updatedAt: updatedAt,
    preparationProgress: preparationProgress ?? this.preparationProgress,
    tasks: tasks ?? this.tasks,
  );

  static HomeStyleGoal? fromJson(Object? raw) {
    if (raw is! Map<String, dynamic>) return null;
    final goalId = raw['goalId'] as String?;
    final category = raw['category'] as String?;
    final desiredOutcome = raw['desiredOutcome'] as String?;
    final createdAt = raw['createdAt'] as String?;
    final updatedAt = raw['updatedAt'] as String?;
    if (goalId == null ||
        category == null ||
        desiredOutcome == null ||
        createdAt == null ||
        updatedAt == null) {
      return null;
    }
    final rawTasks = raw['tasks'];
    final tasks = <HomePreparationTask>[
      if (rawTasks is List)
        for (final item in rawTasks)
          if (HomePreparationTask.fromJson(item) case final t?) t,
    ];
    final rawProgress = raw['preparationProgress'];
    final progress = rawProgress is Map<String, dynamic>
        ? HomePreparationProgress.fromJson(rawProgress)
        : const HomePreparationProgress();

    return HomeStyleGoal(
      goalId: goalId,
      category: category,
      targetSubject: raw['targetSubject'] as String?,
      desiredOutcome: desiredOutcome,
      priority: HomeGoalPriority.fromWire(raw['priority'] as String?),
      priorityRank: (raw['priorityRank'] as num?)?.toInt(),
      targetDate: raw['targetDate'] as String?,
      successCriteria: raw['successCriteria'] as String?,
      status: HomeGoalStatus.fromWire(raw['status'] as String?),
      linkedReferenceId: raw['linkedReferenceId'] as String?,
      linkedReferenceDomain: raw['linkedReferenceDomain'] as String?,
      linkedReferenceRevision: raw['linkedReferenceRevision'] as String?,
      createdAt: createdAt,
      updatedAt: updatedAt,
      preparationProgress: progress,
      tasks: List.unmodifiable(tasks),
    );
  }
}

/// Bounded snapshot returned by [HomeStyleProgressPort.loadProgress].
@immutable
class HomeStyleProgressSnapshot {
  const HomeStyleProgressSnapshot({
    required this.availability,
    required this.epoch,
    this.profileVersion,
    this.goals = const [],
    this.errorReason,
  });

  const HomeStyleProgressSnapshot.unavailable({
    required this.epoch,
    this.errorReason,
  }) : availability = HomeDependencyAvailability.unavailable,
       profileVersion = null,
       goals = const [];

  const HomeStyleProgressSnapshot.unauthorized({required this.epoch})
    : availability = HomeDependencyAvailability.unauthorized,
      profileVersion = null,
      goals = const [],
      errorReason = 'unauthorized';

  final HomeDependencyAvailability availability;
  final int epoch;
  final int? profileVersion;
  final List<HomeStyleGoal> goals;
  final String? errorReason;

  int get activeGoalsCount => goals.where((g) => g.isActive).length;
}

/// Result of an authoritative Style Progress mutation.
@immutable
class HomeStyleProgressMutationResult<T> {
  const HomeStyleProgressMutationResult({
    required this.ok,
    this.staleConflict = false,
    this.unauthorized = false,
    this.validationError = false,
    this.profileVersion,
    this.value,
    this.errorMessage,
  });

  final bool ok;
  final bool staleConflict;
  final bool unauthorized;
  final bool validationError;
  final int? profileVersion;
  final T? value;
  final String? errorMessage;
}

/// Port for owner-scoped persistent Style Progress goals and preparation tasks.
abstract interface class HomeStyleProgressPort {
  Future<HomeStyleProgressSnapshot> loadProgress({required int epoch});

  Future<HomeStyleProgressMutationResult<HomeStyleGoal>> createGoal({
    required int epoch,
    required int expectedVersion,
    required String category,
    required String desiredOutcome,
    HomeGoalPriority? priority,
    int? priorityRank,
    String? targetDate,
    String? idempotencyKey,
  });

  Future<HomeStyleProgressMutationResult<HomeStyleGoal>> updateGoal({
    required int epoch,
    required String goalId,
    required int expectedVersion,
    String? desiredOutcome,
    HomeGoalPriority? priority,
    int? priorityRank,
    HomeGoalStatus? status,
  });

  Future<
    HomeStyleProgressMutationResult<
      ({HomePreparationTask task, HomePreparationProgress progress})
    >
  >
  createTask({
    required int epoch,
    required String goalId,
    required String title,
    String? description,
    String? idempotencyKey,
  });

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
  });
}

/// Lifecycle states for a customer-controlled H05.5-C routine.
enum HomeRoutineLifecycle {
  active('active', 'Active'),
  paused('paused', 'Paused'),
  archived('archived', 'Archived');

  const HomeRoutineLifecycle(this.wireValue, this.label);
  final String wireValue;
  final String label;

  static HomeRoutineLifecycle fromWire(String? raw) => switch (raw) {
    'paused' => HomeRoutineLifecycle.paused,
    'archived' => HomeRoutineLifecycle.archived,
    _ => HomeRoutineLifecycle.active,
  };
}

/// Schedule kinds for H05.5-C routines.
enum HomeScheduleKind {
  daily('daily', 'Daily'),
  weekly('weekly', 'Weekly'),
  customWeekdays('custom_weekdays', 'Custom days');

  const HomeScheduleKind(this.wireValue, this.label);
  final String wireValue;
  final String label;

  static HomeScheduleKind fromWire(String? raw) => switch (raw) {
    'weekly' => HomeScheduleKind.weekly,
    'custom_weekdays' => HomeScheduleKind.customWeekdays,
    _ => HomeScheduleKind.daily,
  };
}

@immutable
class HomeScheduleRevision {
  const HomeScheduleRevision({
    required this.revision,
    required this.kind,
    required this.weekdays,
    required this.effectiveFrom,
  });

  final int revision;
  final HomeScheduleKind kind;
  final List<int> weekdays;
  final String effectiveFrom;

  static HomeScheduleRevision? fromJson(Object? raw) {
    if (raw is! Map<String, dynamic>) return null;
    final rev = (raw['revision'] as num?)?.toInt();
    final eff = raw['effectiveFrom'] as String?;
    final days = (raw['weekdays'] as List<dynamic>?)
        ?.whereType<num>()
        .map((e) => e.toInt())
        .toList(growable: false);
    if (rev == null || eff == null || days == null) return null;
    return HomeScheduleRevision(
      revision: rev,
      kind: HomeScheduleKind.fromWire(raw['kind'] as String?),
      weekdays: days,
      effectiveFrom: eff,
    );
  }
}

@immutable
class HomeWeeklyActivity {
  const HomeWeeklyActivity({
    required this.weekStart,
    required this.weekEnd,
    required this.scheduledDays,
    required this.completedDays,
    required this.missedDays,
    required this.openDays,
    required this.completedDates,
  });

  final String weekStart;
  final String weekEnd;
  final int scheduledDays;
  final int completedDays;
  final int missedDays;
  final int openDays;
  final List<String> completedDates;

  factory HomeWeeklyActivity.fromJson(Map<String, dynamic> json) =>
      HomeWeeklyActivity(
        weekStart: (json['weekStart'] as String?) ?? '',
        weekEnd: (json['weekEnd'] as String?) ?? '',
        scheduledDays: (json['scheduledDays'] as num?)?.toInt() ?? 0,
        completedDays: (json['completedDays'] as num?)?.toInt() ?? 0,
        missedDays: (json['missedDays'] as num?)?.toInt() ?? 0,
        openDays: (json['openDays'] as num?)?.toInt() ?? 0,
        completedDates: (json['completedDates'] as List<dynamic>? ?? const [])
            .whereType<String>()
            .toList(growable: false),
      );
}

@immutable
class HomeRoutineStreak {
  const HomeRoutineStreak({
    required this.currentStreak,
    required this.longestStreak,
    required this.completedEligiblePeriods,
    required this.missedEligiblePeriods,
    required this.openCurrentPeriod,
    required this.todayEligible,
    required this.todayCompleted,
    required this.weeklySummary,
  });

  final int currentStreak;
  final int longestStreak;
  final int completedEligiblePeriods;
  final int missedEligiblePeriods;
  final bool openCurrentPeriod;
  final bool todayEligible;
  final bool todayCompleted;
  final HomeWeeklyActivity weeklySummary;

  factory HomeRoutineStreak.fromJson(Map<String, dynamic> json) =>
      HomeRoutineStreak(
        currentStreak: (json['currentStreak'] as num?)?.toInt() ?? 0,
        longestStreak: (json['longestStreak'] as num?)?.toInt() ?? 0,
        completedEligiblePeriods:
            (json['completedEligiblePeriods'] as num?)?.toInt() ?? 0,
        missedEligiblePeriods:
            (json['missedEligiblePeriods'] as num?)?.toInt() ?? 0,
        openCurrentPeriod: json['openCurrentPeriod'] == true,
        todayEligible: json['todayEligible'] == true,
        todayCompleted: json['todayCompleted'] == true,
        weeklySummary: HomeWeeklyActivity.fromJson(
          (json['weeklySummary'] as Map<String, dynamic>?) ?? const {},
        ),
      );
}

@immutable
class HomeRoutineCheckIn {
  const HomeRoutineCheckIn({
    required this.checkInId,
    required this.routineId,
    required this.scheduledDate,
    required this.scheduleRevision,
    required this.status,
    required this.version,
    this.completedAt,
    this.correctedAt,
    this.correctionReason,
  });

  final String checkInId;
  final String routineId;
  final String scheduledDate;
  final int scheduleRevision;
  final String status;
  final int version;
  final DateTime? completedAt;
  final DateTime? correctedAt;
  final String? correctionReason;

  bool get isCompleted => status == 'completed';

  static HomeRoutineCheckIn? fromJson(Object? raw) {
    if (raw is! Map<String, dynamic>) return null;
    final id = raw['checkInId'] as String?;
    final routineId = raw['routineId'] as String?;
    final scheduledDate = raw['scheduledDate'] as String?;
    if (id == null || routineId == null || scheduledDate == null) return null;
    return HomeRoutineCheckIn(
      checkInId: id,
      routineId: routineId,
      scheduledDate: scheduledDate,
      scheduleRevision: (raw['scheduleRevision'] as num?)?.toInt() ?? 1,
      status: (raw['status'] as String?) ?? 'completed',
      version: (raw['version'] as num?)?.toInt() ?? 1,
      completedAt: raw['completedAt'] is String
          ? DateTime.tryParse(raw['completedAt'] as String)
          : null,
      correctedAt: raw['correctedAt'] is String
          ? DateTime.tryParse(raw['correctedAt'] as String)
          : null,
      correctionReason: raw['correctionReason'] as String?,
    );
  }
}

@immutable
class HomeStyleRoutine {
  const HomeStyleRoutine({
    required this.routineId,
    required this.title,
    required this.domain,
    required this.source,
    required this.explicitlyAccepted,
    required this.lifecycleState,
    required this.timezone,
    required this.currentScheduleRevision,
    required this.scheduleRevisions,
    required this.startedOn,
    required this.version,
    required this.streak,
    required this.recentCheckIns,
    this.goalId,
    this.description,
    this.linkedResourceId,
    this.linkedResourceType,
    this.linkedResourceStatus,
  });

  final String routineId;
  final String? goalId;
  final String title;
  final String? description;
  final String domain;
  final String source;
  final bool explicitlyAccepted;
  final HomeRoutineLifecycle lifecycleState;
  final String timezone;
  final int currentScheduleRevision;
  final List<HomeScheduleRevision> scheduleRevisions;
  final String startedOn;
  final int version;
  final HomeRoutineStreak streak;
  final List<HomeRoutineCheckIn> recentCheckIns;
  final String? linkedResourceId;
  final String? linkedResourceType;
  final String? linkedResourceStatus;

  bool get isActive => lifecycleState == HomeRoutineLifecycle.active;
  bool get isPaused => lifecycleState == HomeRoutineLifecycle.paused;

  HomeScheduleRevision? get activeSchedule =>
      scheduleRevisions.isNotEmpty ? scheduleRevisions.last : null;

  static HomeStyleRoutine? fromJson(Object? raw) {
    if (raw is! Map<String, dynamic>) return null;
    final id = raw['routineId'] as String?;
    final title = raw['title'] as String?;
    final streakRaw = raw['streak'];
    if (id == null || title == null || streakRaw is! Map<String, dynamic>) {
      return null;
    }
    final revs = (raw['scheduleRevisions'] as List<dynamic>? ?? const [])
        .map(HomeScheduleRevision.fromJson)
        .whereType<HomeScheduleRevision>()
        .toList(growable: false);
    final checkIns = (raw['recentCheckIns'] as List<dynamic>? ?? const [])
        .map(HomeRoutineCheckIn.fromJson)
        .whereType<HomeRoutineCheckIn>()
        .toList(growable: false);
    return HomeStyleRoutine(
      routineId: id,
      goalId: raw['goalId'] as String?,
      title: title,
      description: raw['description'] as String?,
      domain: (raw['domain'] as String?) ?? 'general',
      source: (raw['source'] as String?) ?? 'user',
      explicitlyAccepted: raw['explicitlyAccepted'] != false,
      lifecycleState: HomeRoutineLifecycle.fromWire(
        raw['lifecycleState'] as String?,
      ),
      timezone: (raw['timezone'] as String?) ?? 'UTC',
      currentScheduleRevision:
          (raw['currentScheduleRevision'] as num?)?.toInt() ?? 1,
      scheduleRevisions: revs,
      startedOn: (raw['startedOn'] as String?) ?? '',
      version: (raw['version'] as num?)?.toInt() ?? 1,
      streak: HomeRoutineStreak.fromJson(streakRaw),
      recentCheckIns: checkIns,
      linkedResourceId: raw['linkedResourceId'] as String?,
      linkedResourceType: raw['linkedResourceType'] as String?,
      linkedResourceStatus: raw['linkedResourceStatus'] as String?,
    );
  }
}

@immutable
class HomeRoutinesSnapshot {
  const HomeRoutinesSnapshot({
    required this.availability,
    required this.epoch,
    this.routines = const [],
    this.errorReason,
  });

  const HomeRoutinesSnapshot.unauthorized({required this.epoch})
    : availability = HomeDependencyAvailability.unauthorized,
      routines = const [],
      errorReason = 'unauthorized';

  final HomeDependencyAvailability availability;
  final int epoch;
  final List<HomeStyleRoutine> routines;
  final String? errorReason;
}

/// Port for owner-scoped persistent H05.5-C routines & check-ins.
abstract interface class HomeRoutinesPort {
  Future<HomeRoutinesSnapshot> loadRoutines({required int epoch});

  Future<HomeStyleProgressMutationResult<HomeStyleRoutine>> createRoutine({
    required int epoch,
    required String title,
    required String domain,
    required HomeScheduleKind scheduleKind,
    List<int>? weekdays,
    String timezone = 'UTC',
    String? description,
    String? goalId,
    String? linkedResourceId,
    String? linkedResourceType,
    String? linkedResourceRevision,
    String? idempotencyKey,
  });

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
  });

  Future<HomeStyleProgressMutationResult<HomeStyleRoutine>> recordCheckIn({
    required int epoch,
    required String routineId,
    required String action,
    String? scheduledDate,
    String? correctionReason,
    String? idempotencyKey,
  });
}

// ---------------------------------------------------------------------------
// H05.5-D Ã‚Â· Style Challenges, Real-World Actions, Outcomes & Journey
// ---------------------------------------------------------------------------

enum HomeChallengeStatus {
  suggested('suggested', 'Suggested'),
  active('active', 'Active'),
  paused('paused', 'Paused'),
  completed('completed', 'Completed'),
  withdrawn('withdrawn', 'Withdrawn');

  const HomeChallengeStatus(this.wireValue, this.label);
  final String wireValue;
  final String label;

  static HomeChallengeStatus fromWire(String? raw) => switch (raw) {
    'suggested' => HomeChallengeStatus.suggested,
    'active' => HomeChallengeStatus.active,
    'paused' => HomeChallengeStatus.paused,
    'completed' => HomeChallengeStatus.completed,
    'withdrawn' => HomeChallengeStatus.withdrawn,
    _ => HomeChallengeStatus.active,
  };
}

@immutable
class HomeChallengeActivity {
  const HomeChallengeActivity({
    required this.stepId,
    required this.label,
    this.requiresConfirmation = true,
    this.completed = false,
    this.completedAt,
    this.evidenceConfirmed = false,
  });

  final String stepId;
  final String label;
  final bool requiresConfirmation;
  final bool completed;
  final DateTime? completedAt;
  final bool evidenceConfirmed;

  static HomeChallengeActivity? fromJson(Object? raw) {
    if (raw is! Map<String, dynamic>) return null;
    final stepId = raw['stepId'] as String?;
    final label = raw['label'] as String?;
    if (stepId == null || label == null) return null;
    final completedRaw = raw['completedAt'] as String?;
    return HomeChallengeActivity(
      stepId: stepId,
      label: label,
      requiresConfirmation: raw['requiresConfirmation'] != false,
      completed: raw['completed'] == true,
      completedAt: completedRaw == null ? null : DateTime.tryParse(completedRaw),
      evidenceConfirmed: raw['evidenceConfirmed'] == true,
    );
  }
}

@immutable
class HomeChallengeSuggestion {
  const HomeChallengeSuggestion({
    required this.challengeKey,
    required this.revision,
    required this.title,
    required this.description,
    required this.purpose,
    required this.domain,
    required this.destination,
    required this.actionLabel,
    required this.eligible,
    this.requiredResources = const [],
    this.activities = const [],
    this.completionCriteria = const [],
    this.ineligibleReason,
    this.alternativeHint,
  });

  final String challengeKey;
  final int revision;
  final String title;
  final String description;
  final String purpose;
  final String domain;
  final String destination;
  final String actionLabel;
  final bool eligible;
  final List<String> requiredResources;
  final List<HomeChallengeActivity> activities;
  final List<String> completionCriteria;
  final String? ineligibleReason;
  final String? alternativeHint;

  static HomeChallengeSuggestion? fromJson(Object? raw) {
    if (raw is! Map<String, dynamic>) return null;
    final key = raw['challengeKey'] as String?;
    final title = raw['title'] as String?;
    if (key == null || title == null) return null;
    final activities = <HomeChallengeActivity>[];
    final rawActs = raw['activities'];
    if (rawActs is List) {
      for (final item in rawActs) {
        final parsed = HomeChallengeActivity.fromJson(item);
        if (parsed != null) activities.add(parsed);
      }
    }
    return HomeChallengeSuggestion(
      challengeKey: key,
      revision: (raw['revision'] as num?)?.toInt() ?? 1,
      title: title,
      description: (raw['description'] as String?) ?? '',
      purpose: (raw['purpose'] as String?) ?? '',
      domain: (raw['domain'] as String?) ?? 'general',
      destination: (raw['destination'] as String?) ?? 'discover',
      actionLabel: (raw['actionLabel'] as String?) ?? 'Continue',
      eligible: raw['eligible'] == true,
      requiredResources: (raw['requiredResources'] as List?)?.whereType<String>().toList() ?? const [],
      activities: List.unmodifiable(activities),
      completionCriteria: (raw['completionCriteria'] as List?)?.whereType<String>().toList() ?? const [],
      ineligibleReason: raw['ineligibleReason'] as String?,
      alternativeHint: raw['alternativeHint'] as String?,
    );
  }
}

@immutable
class HomeStyleChallenge {
  const HomeStyleChallenge({
    required this.challengeId,
    required this.challengeKey,
    required this.challengeRevision,
    required this.title,
    required this.domain,
    required this.status,
    required this.explicitlyAccepted,
    required this.activities,
    required this.progressCompleted,
    required this.progressTotal,
    required this.version,
    this.goalId,
    this.linkedResourceId,
    this.linkedResourceType,
    this.linkedResourceRevision,
    this.customerConfirmationNote,
    this.acceptedAt,
    this.completedAt,
  });

  final String challengeId;
  final String challengeKey;
  final int challengeRevision;
  final String title;
  final String domain;
  final HomeChallengeStatus status;
  final bool explicitlyAccepted;
  final List<HomeChallengeActivity> activities;
  final int progressCompleted;
  final int progressTotal;
  final int version;
  final String? goalId;
  final String? linkedResourceId;
  final String? linkedResourceType;
  final String? linkedResourceRevision;
  final String? customerConfirmationNote;
  final DateTime? acceptedAt;
  final DateTime? completedAt;

  bool get isActive => status == HomeChallengeStatus.active;
  bool get isPaused => status == HomeChallengeStatus.paused;
  bool get isCompleted => status == HomeChallengeStatus.completed;
  bool get allStepsCompleted => progressTotal > 0 && progressCompleted >= progressTotal;

  static HomeStyleChallenge? fromJson(Object? raw) {
    if (raw is! Map<String, dynamic>) return null;
    final id = raw['challengeId'] as String?;
    final key = raw['challengeKey'] as String?;
    final title = raw['title'] as String?;
    if (id == null || key == null || title == null) return null;
    final activities = <HomeChallengeActivity>[];
    final rawActs = raw['activities'];
    if (rawActs is List) {
      for (final item in rawActs) {
        final parsed = HomeChallengeActivity.fromJson(item);
        if (parsed != null) activities.add(parsed);
      }
    }
    return HomeStyleChallenge(
      challengeId: id,
      challengeKey: key,
      challengeRevision: (raw['challengeRevision'] as num?)?.toInt() ?? 1,
      title: title,
      domain: (raw['domain'] as String?) ?? 'general',
      status: HomeChallengeStatus.fromWire(raw['status'] as String?),
      explicitlyAccepted: raw['explicitlyAccepted'] == true,
      activities: List.unmodifiable(activities),
      progressCompleted: (raw['progressCompleted'] as num?)?.toInt() ?? 0,
      progressTotal: (raw['progressTotal'] as num?)?.toInt() ?? activities.length,
      version: (raw['version'] as num?)?.toInt() ?? 1,
      goalId: raw['goalId'] as String?,
      linkedResourceId: raw['linkedResourceId'] as String?,
      linkedResourceType: raw['linkedResourceType'] as String?,
      linkedResourceRevision: raw['linkedResourceRevision'] as String?,
      customerConfirmationNote: raw['customerConfirmationNote'] as String?,
      acceptedAt: (raw['acceptedAt'] as String?) != null
          ? DateTime.tryParse(raw['acceptedAt'] as String)
          : null,
      completedAt: (raw['completedAt'] as String?) != null
          ? DateTime.tryParse(raw['completedAt'] as String)
          : null,
    );
  }
}

@immutable
class HomeChallengesSnapshot {
  const HomeChallengesSnapshot({
    required this.availability,
    required this.epoch,
    this.eligibleSuggestions = const [],
    this.unavailableSuggestions = const [],
    this.challenges = const [],
    this.errorReason,
  });

  final HomeDependencyAvailability availability;
  final int epoch;
  final List<HomeChallengeSuggestion> eligibleSuggestions;
  final List<HomeChallengeSuggestion> unavailableSuggestions;
  final List<HomeStyleChallenge> challenges;
  final String? errorReason;
}

enum HomeActionType {
  receivedHaircut('received_haircut', 'Received a haircut'),
  woreSelectedOutfit('wore_selected_outfit', 'Wore a selected outfit'),
  completedOccasionPrep('completed_occasion_prep', 'Completed occasion prep'),
  triedGroomingChange('tried_grooming_change', 'Tried a grooming change'),
  usedNewOutfitCombo('used_new_outfit_combo', 'Used a new outfit combo'),
  otherAppearanceAction('other_appearance_action', 'Other appearance action');

  const HomeActionType(this.wireValue, this.label);
  final String wireValue;
  final String label;

  static HomeActionType fromWire(String? raw) => switch (raw) {
    'received_haircut' => HomeActionType.receivedHaircut,
    'wore_selected_outfit' => HomeActionType.woreSelectedOutfit,
    'completed_occasion_prep' => HomeActionType.completedOccasionPrep,
    'tried_grooming_change' => HomeActionType.triedGroomingChange,
    'used_new_outfit_combo' => HomeActionType.usedNewOutfitCombo,
    _ => HomeActionType.otherAppearanceAction,
  };
}

enum HomeActionDatePrecision {
  exact('exact', 'Exact date'),
  approximate('approximate', 'Approximate'),
  unknown('unknown', 'Date unknown');

  const HomeActionDatePrecision(this.wireValue, this.label);
  final String wireValue;
  final String label;

  static HomeActionDatePrecision fromWire(String? raw) => switch (raw) {
    'exact' => HomeActionDatePrecision.exact,
    'approximate' => HomeActionDatePrecision.approximate,
    _ => HomeActionDatePrecision.unknown,
  };
}

enum HomeOutcomeChoice {
  satisfied('satisfied', 'Satisfied'),
  partiallySatisfied('partially_satisfied', 'Needs adjustment'),
  unsatisfied('unsatisfied', 'Unsatisfied'),
  preferNotToAnswer('prefer_not_to_answer', 'Prefer not to answer');

  const HomeOutcomeChoice(this.wireValue, this.label);
  final String wireValue;
  final String label;

  static HomeOutcomeChoice fromWire(String? raw) => switch (raw) {
    'satisfied' => HomeOutcomeChoice.satisfied,
    'partially_satisfied' => HomeOutcomeChoice.partiallySatisfied,
    'unsatisfied' => HomeOutcomeChoice.unsatisfied,
    _ => HomeOutcomeChoice.preferNotToAnswer,
  };
}

@immutable
class HomeOutcomeNextAction {
  const HomeOutcomeNextAction({
    required this.kind,
    required this.title,
    required this.description,
    this.destination,
    this.editableDraft,
  });

  final String kind;
  final String title;
  final String description;
  final String? destination;
  final String? editableDraft;

  static HomeOutcomeNextAction fromJson(Object? raw) {
    if (raw is! Map<String, dynamic>) {
      return const HomeOutcomeNextAction(
        kind: 'none',
        title: 'Outcome not recorded',
        description: '',
      );
    }
    return HomeOutcomeNextAction(
      kind: (raw['kind'] as String?) ?? 'none',
      title: (raw['title'] as String?) ?? '',
      description: (raw['description'] as String?) ?? '',
      destination: raw['destination'] as String?,
      editableDraft: raw['editableDraft'] as String?,
    );
  }
}

@immutable
class HomeStyleOutcome {
  const HomeStyleOutcome({
    required this.outcomeId,
    required this.actionId,
    required this.outcome,
    required this.lifecycleState,
    required this.recordedAt,
    required this.version,
    this.feedbackNote,
    this.correctionReason,
  });

  final String outcomeId;
  final String actionId;
  final HomeOutcomeChoice outcome;
  final String lifecycleState;
  final DateTime recordedAt;
  final int version;
  final String? feedbackNote;
  final String? correctionReason;

  bool get isWithdrawn => lifecycleState == 'withdrawn';

  static HomeStyleOutcome? fromJson(Object? raw) {
    if (raw is! Map<String, dynamic>) return null;
    final outcomeId = raw['outcomeId'] as String?;
    final actionId = raw['actionId'] as String?;
    final recordedRaw = raw['recordedAt'] as String?;
    if (outcomeId == null || actionId == null || recordedRaw == null) return null;
    final recordedAt = DateTime.tryParse(recordedRaw);
    if (recordedAt == null) return null;
    return HomeStyleOutcome(
      outcomeId: outcomeId,
      actionId: actionId,
      outcome: HomeOutcomeChoice.fromWire(raw['outcome'] as String?),
      lifecycleState: (raw['lifecycleState'] as String?) ?? 'active',
      recordedAt: recordedAt,
      version: (raw['version'] as num?)?.toInt() ?? 1,
      feedbackNote: raw['feedbackNote'] as String?,
      correctionReason: raw['correctionReason'] as String?,
    );
  }
}

@immutable
class HomeRealWorldAction {
  const HomeRealWorldAction({
    required this.actionId,
    required this.actionType,
    required this.title,
    required this.datePrecision,
    required this.source,
    required this.lifecycleState,
    required this.recordedAt,
    required this.version,
    required this.nextAction,
    this.goalId,
    this.challengeId,
    this.occurredOn,
    this.approximatePeriod,
    this.outcome,
  });

  final String actionId;
  final HomeActionType actionType;
  final String title;
  final HomeActionDatePrecision datePrecision;
  final String source;
  final String lifecycleState;
  final DateTime recordedAt;
  final int version;
  final HomeOutcomeNextAction nextAction;
  final String? goalId;
  final String? challengeId;
  final String? occurredOn;
  final String? approximatePeriod;
  final HomeStyleOutcome? outcome;

  bool get isWithdrawn => lifecycleState == 'withdrawn';

  static HomeRealWorldAction? fromJson(Object? raw) {
    if (raw is! Map<String, dynamic>) return null;
    final id = raw['actionId'] as String?;
    final title = raw['title'] as String?;
    final recordedRaw = raw['recordedAt'] as String?;
    if (id == null || title == null || recordedRaw == null) return null;
    final recordedAt = DateTime.tryParse(recordedRaw);
    if (recordedAt == null) return null;
    return HomeRealWorldAction(
      actionId: id,
      actionType: HomeActionType.fromWire(raw['actionType'] as String?),
      title: title,
      datePrecision: HomeActionDatePrecision.fromWire(raw['datePrecision'] as String?),
      source: (raw['source'] as String?) ?? 'customer_reported',
      lifecycleState: (raw['lifecycleState'] as String?) ?? 'active',
      recordedAt: recordedAt,
      version: (raw['version'] as num?)?.toInt() ?? 1,
      nextAction: HomeOutcomeNextAction.fromJson(raw['nextAction']),
      goalId: raw['goalId'] as String?,
      challengeId: raw['challengeId'] as String?,
      occurredOn: raw['occurredOn'] as String?,
      approximatePeriod: raw['approximatePeriod'] as String?,
      outcome: HomeStyleOutcome.fromJson(raw['outcome']),
    );
  }
}

@immutable
class HomeActionsSnapshot {
  const HomeActionsSnapshot({
    required this.availability,
    required this.epoch,
    this.actions = const [],
    this.errorReason,
  });

  final HomeDependencyAvailability availability;
  final int epoch;
  final List<HomeRealWorldAction> actions;
  final String? errorReason;
}

@immutable
class HomeJourneyEntry {
  const HomeJourneyEntry({
    required this.entryId,
    required this.kind,
    required this.title,
    required this.detail,
    required this.occurredAt,
    required this.lifecycleState,
    this.linkedId,
  });

  final String entryId;
  final String kind;
  final String title;
  final String detail;
  final DateTime occurredAt;
  final String lifecycleState;
  final String? linkedId;

  static HomeJourneyEntry? fromJson(Object? raw) {
    if (raw is! Map<String, dynamic>) return null;
    final id = raw['entryId'] as String?;
    final kind = raw['kind'] as String?;
    final title = raw['title'] as String?;
    final occurredRaw = raw['occurredAt'] as String?;
    if (id == null || kind == null || title == null || occurredRaw == null) return null;
    final dt = DateTime.tryParse(occurredRaw);
    if (dt == null) return null;
    return HomeJourneyEntry(
      entryId: id,
      kind: kind,
      title: title,
      detail: (raw['detail'] as String?) ?? '',
      occurredAt: dt,
      lifecycleState: (raw['lifecycleState'] as String?) ?? 'active',
      linkedId: raw['linkedId'] as String?,
    );
  }
}

@immutable
class HomeJourneySnapshot {
  const HomeJourneySnapshot({
    required this.availability,
    required this.epoch,
    this.entries = const [],
    this.total = 0,
    this.errorReason,
  });

  final HomeDependencyAvailability availability;
  final int epoch;
  final List<HomeJourneyEntry> entries;
  final int total;
  final String? errorReason;
}

abstract class HomeChallengesAndOutcomesPort {
  Future<HomeChallengesSnapshot> loadChallenges({required int epoch});

  Future<HomeStyleProgressMutationResult<HomeStyleChallenge>> acceptOrDismissChallenge({
    required int epoch,
    required String challengeKey,
    required String action,
    required bool explicitlyAccepted,
    String? goalId,
    String? linkedResourceId,
    String? linkedResourceType,
    String? linkedResourceRevision,
    String? idempotencyKey,
  });

  Future<HomeStyleProgressMutationResult<HomeStyleChallenge>> updateChallenge({
    required int epoch,
    required String challengeId,
    required int expectedVersion,
    String? action,
    String? stepId,
    bool? stepCompleted,
    bool? evidenceConfirmed,
    String? customerConfirmationNote,
  });

  Future<HomeActionsSnapshot> loadActions({required int epoch});

  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>> reportAction({
    required int epoch,
    required HomeActionType actionType,
    required String title,
    required HomeActionDatePrecision datePrecision,
    String? occurredOn,
    String? approximatePeriod,
    String? goalId,
    String? challengeId,
    String? idempotencyKey,
  });

  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>> correctOrWithdrawAction({
    required int epoch,
    required String actionId,
    required int expectedVersion,
    required String operation,
    String? title,
    String? datePrecision,
    String? occurredOn,
    String? approximatePeriod,
    String? correctionReason,
  });

  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>> reportOutcome({
    required int epoch,
    required String actionId,
    required HomeOutcomeChoice outcome,
    String? feedbackNote,
    String? idempotencyKey,
  });

  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>> correctOrWithdrawOutcome({
    required int epoch,
    required String outcomeId,
    required int expectedVersion,
    required String operation,
    HomeOutcomeChoice? outcome,
    String? feedbackNote,
    String? correctionReason,
  });

  Future<HomeJourneySnapshot> loadJourney({required int epoch});
}

@immutable
class HomeDependencyStatus {
  const HomeDependencyStatus({
    required this.domain,
    required this.status,
    this.detail,
  });

  final String domain;
  final String status;
  final String? detail;

  static HomeDependencyStatus? fromJson(dynamic raw) {
    if (raw is! Map) return null;
    final json = Map<String, dynamic>.from(raw);
    final domain = json['domain'] as String?;
    final status = json['status'] as String?;
    if (domain == null || status == null) return null;
    return HomeDependencyStatus(
      domain: domain,
      status: status,
      detail: json['detail'] as String?,
    );
  }
}

@immutable
class HomeDomainProgressMeasures {
  const HomeDomainProgressMeasures({
    this.activeGoals = 0,
    this.pausedGoals = 0,
    this.completedGoals = 0,
    this.prepTasksCompleted = 0,
    this.prepTasksTotal = 0,
    this.activeRoutines = 0,
    this.pausedRoutines = 0,
    this.routinesEligibleToday = 0,
    this.routinesCompletedToday = 0,
    this.bestCurrentRoutineStreak = 0,
    this.activeChallenges = 0,
    this.completedChallenges = 0,
    this.eligibleChallengeSuggestions = 0,
    this.reportedActionsActive = 0,
    this.actionsAwaitingReflection = 0,
    this.outcomeReflectionsActive = 0,
  });

  final int activeGoals;
  final int pausedGoals;
  final int completedGoals;
  final int prepTasksCompleted;
  final int prepTasksTotal;
  final int activeRoutines;
  final int pausedRoutines;
  final int routinesEligibleToday;
  final int routinesCompletedToday;
  final int bestCurrentRoutineStreak;
  final int activeChallenges;
  final int completedChallenges;
  final int eligibleChallengeSuggestions;
  final int reportedActionsActive;
  final int actionsAwaitingReflection;
  final int outcomeReflectionsActive;

  factory HomeDomainProgressMeasures.fromJson(Map<String, dynamic> json) {
    int readInt(String key) => (json[key] as num?)?.toInt() ?? 0;
    return HomeDomainProgressMeasures(
      activeGoals: readInt('activeGoals'),
      pausedGoals: readInt('pausedGoals'),
      completedGoals: readInt('completedGoals'),
      prepTasksCompleted: readInt('prepTasksCompleted'),
      prepTasksTotal: readInt('prepTasksTotal'),
      activeRoutines: readInt('activeRoutines'),
      pausedRoutines: readInt('pausedRoutines'),
      routinesEligibleToday: readInt('routinesEligibleToday'),
      routinesCompletedToday: readInt('routinesCompletedToday'),
      bestCurrentRoutineStreak: readInt('bestCurrentRoutineStreak'),
      activeChallenges: readInt('activeChallenges'),
      completedChallenges: readInt('completedChallenges'),
      eligibleChallengeSuggestions: readInt('eligibleChallengeSuggestions'),
      reportedActionsActive: readInt('reportedActionsActive'),
      actionsAwaitingReflection: readInt('actionsAwaitingReflection'),
      outcomeReflectionsActive: readInt('outcomeReflectionsActive'),
    );
  }
}

@immutable
class HomeRoadmapGoalItem {
  const HomeRoadmapGoalItem({
    required this.goalId,
    required this.category,
    required this.title,
    required this.status,
    required this.priorityRank,
    required this.prepCompleted,
    required this.prepTotal,
    this.isAcceptedGoal = true,
    this.isCurrentFocus = false,
  });

  final String goalId;
  final String category;
  final String title;
  final String status;
  final int priorityRank;
  final int prepCompleted;
  final int prepTotal;
  final bool isAcceptedGoal;
  final bool isCurrentFocus;

  static HomeRoadmapGoalItem? fromJson(dynamic raw) {
    if (raw is! Map) return null;
    final json = Map<String, dynamic>.from(raw);
    final goalId = json['goalId'] as String?;
    final title = json['title'] as String?;
    if (goalId == null || title == null) return null;
    return HomeRoadmapGoalItem(
      goalId: goalId,
      category: (json['category'] as String?) ?? 'personal_style',
      title: title,
      status: (json['status'] as String?) ?? 'planned',
      priorityRank: (json['priorityRank'] as num?)?.toInt() ?? 1,
      prepCompleted: (json['prepCompleted'] as num?)?.toInt() ?? 0,
      prepTotal: (json['prepTotal'] as num?)?.toInt() ?? 0,
      isAcceptedGoal: json['isAcceptedGoal'] != false,
      isCurrentFocus: json['isCurrentFocus'] == true,
    );
  }
}

@immutable
class HomeRoadmapOptionalDirection {
  const HomeRoadmapOptionalDirection({
    required this.directionId,
    required this.title,
    required this.description,
    required this.destination,
    this.isAcceptedGoal = false,
  });

  final String directionId;
  final String title;
  final String description;
  final String destination;
  final bool isAcceptedGoal;

  static HomeRoadmapOptionalDirection? fromJson(dynamic raw) {
    if (raw is! Map) return null;
    final json = Map<String, dynamic>.from(raw);
    final id = json['directionId'] as String?;
    final title = json['title'] as String?;
    if (id == null || title == null) return null;
    return HomeRoadmapOptionalDirection(
      directionId: id,
      title: title,
      description: (json['description'] as String?) ?? '',
      destination: (json['destination'] as String?) ?? 'discover',
      isAcceptedGoal: json['isAcceptedGoal'] == true,
    );
  }
}

@immutable
class HomePersonalRoadmap {
  const HomePersonalRoadmap({
    this.currentFocusGoalId,
    this.activeGoals = const [],
    this.pausedGoals = const [],
    this.completedGoals = const [],
    this.optionalDirections = const [],
    this.hasUnfinishedPreparation = false,
  });

  final String? currentFocusGoalId;
  final List<HomeRoadmapGoalItem> activeGoals;
  final List<HomeRoadmapGoalItem> pausedGoals;
  final List<HomeRoadmapGoalItem> completedGoals;
  final List<HomeRoadmapOptionalDirection> optionalDirections;
  final bool hasUnfinishedPreparation;

  factory HomePersonalRoadmap.fromJson(Map<String, dynamic> json) {
    List<HomeRoadmapGoalItem> parseGoals(dynamic raw) {
      if (raw is! List) return const [];
      return raw
          .map(HomeRoadmapGoalItem.fromJson)
          .whereType<HomeRoadmapGoalItem>()
          .toList(growable: false);
    }

    final dirs = <HomeRoadmapOptionalDirection>[];
    if (json['optionalDirections'] is List) {
      for (final d in json['optionalDirections'] as List) {
        final parsed = HomeRoadmapOptionalDirection.fromJson(d);
        if (parsed != null) dirs.add(parsed);
      }
    }
    return HomePersonalRoadmap(
      currentFocusGoalId: json['currentFocusGoalId'] as String?,
      activeGoals: parseGoals(json['activeGoals']),
      pausedGoals: parseGoals(json['pausedGoals']),
      completedGoals: parseGoals(json['completedGoals']),
      optionalDirections: List.unmodifiable(dirs),
      hasUnfinishedPreparation: json['hasUnfinishedPreparation'] == true,
    );
  }
}

@immutable
class HomeNextUsefulAction {
  const HomeNextUsefulAction({
    required this.actionKey,
    required this.priorityTier,
    required this.kind,
    required this.title,
    required this.description,
    required this.destination,
    this.supportingRecordId,
    this.supportingRecordType,
    this.editableDraft,
    this.dismissible = true,
  });

  final String actionKey;
  final int priorityTier;
  final String kind;
  final String title;
  final String description;
  final String destination;
  final String? supportingRecordId;
  final String? supportingRecordType;
  final String? editableDraft;
  final bool dismissible;

  static HomeNextUsefulAction? fromJson(dynamic raw) {
    if (raw is! Map) return null;
    final json = Map<String, dynamic>.from(raw);
    final key = json['actionKey'] as String?;
    final title = json['title'] as String?;
    if (key == null || title == null) return null;
    return HomeNextUsefulAction(
      actionKey: key,
      priorityTier: (json['priorityTier'] as num?)?.toInt() ?? 7,
      kind: (json['kind'] as String?) ?? 'general_assistance',
      title: title,
      description: (json['description'] as String?) ?? '',
      destination: (json['destination'] as String?) ?? 'discover',
      supportingRecordId: json['supportingRecordId'] as String?,
      supportingRecordType: json['supportingRecordType'] as String?,
      editableDraft: json['editableDraft'] as String?,
      dismissible: json['dismissible'] != false,
    );
  }
}

@immutable
class HomeWeeklyReviewMetric {
  const HomeWeeklyReviewMetric({
    required this.metricKey,
    required this.label,
    required this.count,
    required this.countingUnit,
    this.isSelfReported = false,
    this.limitation,
  });

  final String metricKey;
  final String label;
  final int count;
  final String countingUnit;
  final bool isSelfReported;
  final String? limitation;

  static HomeWeeklyReviewMetric? fromJson(dynamic raw) {
    if (raw is! Map) return null;
    final json = Map<String, dynamic>.from(raw);
    final key = json['metricKey'] as String?;
    final label = json['label'] as String?;
    if (key == null || label == null) return null;
    return HomeWeeklyReviewMetric(
      metricKey: key,
      label: label,
      count: (json['count'] as num?)?.toInt() ?? 0,
      countingUnit: (json['countingUnit'] as String?) ?? 'items',
      isSelfReported: json['isSelfReported'] == true,
      limitation: json['limitation'] as String?,
    );
  }
}

@immutable
class HomeWeeklyReviewReflectionState {
  const HomeWeeklyReviewReflectionState({
    this.persistenceAvailable = false,
    this.prompts = const [],
    this.statusMessage = '',
  });

  final bool persistenceAvailable;
  final List<String> prompts;
  final String statusMessage;

  factory HomeWeeklyReviewReflectionState.fromJson(Map<String, dynamic> json) {
    final prompts = (json['prompts'] is List)
        ? (json['prompts'] as List).whereType<String>().toList(growable: false)
        : const <String>[];
    return HomeWeeklyReviewReflectionState(
      persistenceAvailable: json['persistenceAvailable'] == true,
      prompts: prompts,
      statusMessage: (json['statusMessage'] as String?) ?? '',
    );
  }
}

@immutable
class HomeWeeklyReview {
  const HomeWeeklyReview({
    required this.weekOffset,
    required this.weekStart,
    required this.weekEnd,
    required this.reviewTimezone,
    this.timezoneIsFallback = false,
    required this.isCurrentWeek,
    required this.isIncompleteWeek,
    required this.periodLabel,
    required this.dataStatus,
    this.metrics = const [],
    this.limitations = const [],
    this.reflection = const HomeWeeklyReviewReflectionState(),
  });

  final int weekOffset;
  final String weekStart;
  final String weekEnd;
  final String reviewTimezone;
  final bool timezoneIsFallback;
  final bool isCurrentWeek;
  final bool isIncompleteWeek;
  final String periodLabel;
  final String dataStatus;
  final List<HomeWeeklyReviewMetric> metrics;
  final List<String> limitations;
  final HomeWeeklyReviewReflectionState reflection;

  static HomeWeeklyReview? fromJson(dynamic raw) {
    if (raw is! Map) return null;
    final json = Map<String, dynamic>.from(raw);
    final start = json['weekStart'] as String?;
    final end = json['weekEnd'] as String?;
    if (start == null || end == null) return null;
    final metrics = <HomeWeeklyReviewMetric>[];
    if (json['metrics'] is List) {
      for (final m in json['metrics'] as List) {
        final parsed = HomeWeeklyReviewMetric.fromJson(m);
        if (parsed != null) metrics.add(parsed);
      }
    }
    final limitations = (json['limitations'] is List)
        ? (json['limitations'] as List).whereType<String>().toList(growable: false)
        : const <String>[];
    final refl = json['reflection'] is Map
        ? HomeWeeklyReviewReflectionState.fromJson(
            Map<String, dynamic>.from(json['reflection'] as Map),
          )
        : const HomeWeeklyReviewReflectionState();
    return HomeWeeklyReview(
      weekOffset: (json['weekOffset'] as num?)?.toInt() ?? 0,
      weekStart: start,
      weekEnd: end,
      reviewTimezone: (json['reviewTimezone'] as String?) ?? 'UTC',
      timezoneIsFallback: json['timezoneIsFallback'] == true,
      isCurrentWeek: json['isCurrentWeek'] == true,
      isIncompleteWeek: json['isIncompleteWeek'] == true,
      periodLabel: (json['periodLabel'] as String?) ?? '$start to $end',
      dataStatus: (json['dataStatus'] as String?) ?? 'empty',
      metrics: List.unmodifiable(metrics),
      limitations: limitations,
      reflection: refl,
    );
  }
}

@immutable
class HomeDerivedMilestone {
  const HomeDerivedMilestone({
    required this.milestoneId,
    required this.revision,
    required this.title,
    required this.purpose,
    required this.qualifyingEvidence,
    required this.scope,
    required this.reconciliationRule,
    required this.safeWording,
    required this.qualified,
    this.achievedAt,
    required this.achievedDateKnown,
    this.supportingRecordId,
  });

  final String milestoneId;
  final int revision;
  final String title;
  final String purpose;
  final String qualifyingEvidence;
  final String scope;
  final String reconciliationRule;
  final String safeWording;
  final bool qualified;
  final String? achievedAt;
  final bool achievedDateKnown;
  final String? supportingRecordId;

  static HomeDerivedMilestone? fromJson(dynamic raw) {
    if (raw is! Map) return null;
    final json = Map<String, dynamic>.from(raw);
    final id = json['milestoneId'] as String?;
    final title = json['title'] as String?;
    if (id == null || title == null) return null;
    return HomeDerivedMilestone(
      milestoneId: id,
      revision: (json['revision'] as num?)?.toInt() ?? 1,
      title: title,
      purpose: (json['purpose'] as String?) ?? '',
      qualifyingEvidence: (json['qualifyingEvidence'] as String?) ?? '',
      scope: (json['scope'] as String?) ?? 'current_state',
      reconciliationRule: (json['reconciliationRule'] as String?) ?? '',
      safeWording: (json['safeWording'] as String?) ?? title,
      qualified: json['qualified'] == true,
      achievedAt: json['achievedAt'] as String?,
      achievedDateKnown: json['achievedDateKnown'] == true,
      supportingRecordId: json['supportingRecordId'] as String?,
    );
  }
}

@immutable
class HomeGrowthMetric {
  const HomeGrowthMetric({
    required this.metricKey,
    required this.title,
    required this.count,
    required this.available,
    this.qualifyingEvidence = '',
    this.exclusions = '',
  });

  final String metricKey;
  final String title;
  final int count;
  final bool available;
  final String qualifyingEvidence;
  final String exclusions;

  static HomeGrowthMetric? fromJson(Object? raw) {
    if (raw case {
      'metricKey': final String key,
      'title': final String title,
      'count': final int count,
    }) {
      return HomeGrowthMetric(
        metricKey: key,
        title: title,
        count: count,
        available: raw['available'] != false,
        qualifyingEvidence: raw['qualifyingEvidence'] as String? ?? '',
        exclusions: raw['exclusions'] as String? ?? '',
      );
    }
    return null;
  }
}

class HomeGrowthDomain {
  const HomeGrowthDomain({
    required this.domainKey,
    required this.title,
    required this.state,
    this.evidence = '',
  });

  final String domainKey;
  final String title;
  final String state;
  final String evidence;

  static HomeGrowthDomain? fromJson(Object? raw) {
    if (raw case {
      'domainKey': final String key,
      'title': final String title,
      'state': final String state,
    }) {
      return HomeGrowthDomain(
        domainKey: key,
        title: title,
        state: state,
        evidence: raw['evidence'] as String? ?? '',
      );
    }
    return null;
  }
}

class HomeGrowthAchievement {
  const HomeGrowthAchievement({
    required this.achievementId,
    required this.title,
    required this.qualified,
    this.achievedAt,
    this.achievedDateKnown = false,
    this.supportingRecordId,
    this.reconciliation = '',
  });

  final String achievementId;
  final String title;
  final bool qualified;
  final String? achievedAt;
  final bool achievedDateKnown;
  final String? supportingRecordId;
  final String reconciliation;

  static HomeGrowthAchievement? fromJson(Object? raw) {
    if (raw case {
      'achievementId': final String id,
      'title': final String title,
    }) {
      return HomeGrowthAchievement(
        achievementId: id,
        title: title,
        qualified: raw['qualified'] == true,
        achievedAt: raw['achievedAt'] as String?,
        achievedDateKnown: raw['achievedDateKnown'] == true,
        supportingRecordId: raw['supportingRecordId'] as String?,
        reconciliation: raw['reconciliation'] as String? ?? '',
      );
    }
    return null;
  }
}

/// Four approved metrics, eight evidence domains and six achievements.
class HomeStyleGrowth {
  const HomeStyleGrowth({
    this.metrics = const [],
    this.domains = const [],
    this.achievements = const [],
  });

  final List<HomeGrowthMetric> metrics;
  final List<HomeGrowthDomain> domains;
  final List<HomeGrowthAchievement> achievements;

  List<HomeGrowthAchievement> get qualifiedAchievements =>
      achievements.where((a) => a.qualified).toList(growable: false);

  static HomeStyleGrowth? fromJson(Object? raw) {
    if (raw is! Map) return null;
    List<T> parse<T>(Object? list, T? Function(Object?) convert) => [
      if (list is List)
        for (final entry in list)
          if (convert(entry) case final parsed?) parsed,
    ];
    return HomeStyleGrowth(
      metrics: parse(raw['metrics'], HomeGrowthMetric.fromJson),
      domains: parse(raw['domains'], HomeGrowthDomain.fromJson),
      achievements: parse(raw['achievements'], HomeGrowthAchievement.fromJson),
    );
  }
}


class HomeUnifiedProgressSnapshot {
  const HomeUnifiedProgressSnapshot({
    required this.availability,
    required this.epoch,
    this.dataStatus = 'empty',
    this.customerStateKind = 'new_customer',
    this.dependencyStatuses = const [],
    this.measures = const HomeDomainProgressMeasures(),
    this.roadmap = const HomePersonalRoadmap(),
    this.nextActions = const [],
    this.weeklyReview,
    this.milestones = const [],
    this.growth,
    this.errorReason,
  });

  final HomeDependencyAvailability availability;
  final int epoch;
  final String dataStatus;
  final String customerStateKind;
  final List<HomeDependencyStatus> dependencyStatuses;
  final HomeDomainProgressMeasures measures;
  final HomePersonalRoadmap roadmap;
  final List<HomeNextUsefulAction> nextActions;
  final HomeWeeklyReview? weeklyReview;
  final List<HomeDerivedMilestone> milestones;
  final HomeStyleGrowth? growth;
  final String? errorReason;

  List<HomeDerivedMilestone> get qualifiedMilestones =>
      milestones.where((m) => m.qualified).toList(growable: false);

  static HomeUnifiedProgressSnapshot? fromApiJson(
    Map<String, dynamic> json, {
    required int epoch,
  }) {
    final dataStatus = (json['dataStatus'] as String?) ?? 'empty';
    final deps = <HomeDependencyStatus>[];
    if (json['dependencyStatuses'] is List) {
      for (final d in json['dependencyStatuses'] as List) {
        final parsed = HomeDependencyStatus.fromJson(d);
        if (parsed != null) deps.add(parsed);
      }
    }
    final measures = json['measures'] is Map
        ? HomeDomainProgressMeasures.fromJson(
            Map<String, dynamic>.from(json['measures'] as Map),
          )
        : const HomeDomainProgressMeasures();
    final roadmap = json['roadmap'] is Map
        ? HomePersonalRoadmap.fromJson(
            Map<String, dynamic>.from(json['roadmap'] as Map),
          )
        : const HomePersonalRoadmap();
    final nextActions = <HomeNextUsefulAction>[];
    if (json['nextActions'] is List) {
      for (final a in json['nextActions'] as List) {
        final parsed = HomeNextUsefulAction.fromJson(a);
        if (parsed != null) nextActions.add(parsed);
      }
    }
    final weeklyReview = HomeWeeklyReview.fromJson(json['weeklyReview']);
    final milestones = <HomeDerivedMilestone>[];
    if (json['milestones'] is List) {
      for (final m in json['milestones'] as List) {
        final parsed = HomeDerivedMilestone.fromJson(m);
        if (parsed != null) milestones.add(parsed);
      }
    }
    return HomeUnifiedProgressSnapshot(
      availability: dataStatus == 'unavailable'
          ? HomeDependencyAvailability.unavailable
          : (dataStatus == 'empty'
                ? HomeDependencyAvailability.empty
                : HomeDependencyAvailability.ready),
      epoch: epoch,
      dataStatus: dataStatus,
      customerStateKind: (json['customerStateKind'] as String?) ?? 'new_customer',
      dependencyStatuses: List.unmodifiable(deps),
      measures: measures,
      roadmap: roadmap,
      nextActions: List.unmodifiable(nextActions),
      weeklyReview: weeklyReview,
      milestones: List.unmodifiable(milestones),
      growth: HomeStyleGrowth.fromJson(json['growth']),
    );
  }
}

abstract interface class HomeUnifiedProgressPort {
  Future<HomeUnifiedProgressSnapshot> loadUnifiedProgress({
    required int epoch,
    int weekOffset = 0,
    Set<String> dismissedKeys = const {},
    String? explicitIntention,
  });

  Future<HomeWeeklyReview?> loadWeeklyReview({
    required int epoch,
    required int weekOffset,
  });
}
