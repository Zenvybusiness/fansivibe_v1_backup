import 'dart:async';

import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class _StubHomeRepo implements HomeExperienceRepository {
  @override
  Future<HomeSummary> read(HomeSource source, HomeCustomer customer) async =>
      HomeSummary.empty(DateTime.utc(2026, 12, 15));
}

class _FakeStyleProgressPort implements HomeStyleProgressPort {
  int loadCalls = 0;
  int createGoalCalls = 0;
  bool failNextLoad = false;
  bool failNextMutation = false;
  Completer<HomeStyleProgressMutationResult<HomeStyleGoal>>? pendingCreate;

  final Map<int, int> _versions = {1: 1, 2: 1};
  final Map<int, List<HomeStyleGoal>> _goalsByEpoch = {1: [], 2: []};

  @override
  Future<HomeStyleProgressSnapshot> loadProgress({required int epoch}) async {
    loadCalls++;
    if (failNextLoad) {
      failNextLoad = false;
      return HomeStyleProgressSnapshot.unavailable(
        epoch: epoch,
        errorReason: 'http_500',
      );
    }
    final goals = List<HomeStyleGoal>.from(_goalsByEpoch[epoch] ?? const []);
    return HomeStyleProgressSnapshot(
      availability: goals.isEmpty
          ? HomeDependencyAvailability.empty
          : HomeDependencyAvailability.ready,
      epoch: epoch,
      profileVersion: _versions[epoch] ?? 1,
      goals: List.unmodifiable(goals),
    );
  }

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
  }) async {
    createGoalCalls++;
    if (pendingCreate != null) {
      return pendingCreate!.future;
    }
    if (failNextMutation) {
      failNextMutation = false;
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Network unavailable.',
      );
    }
    final nextVersion = (_versions[epoch] ?? 1) + 1;
    _versions[epoch] = nextVersion;
    final goal = HomeStyleGoal(
      goalId: 'goal-$epoch-$createGoalCalls',
      category: category,
      desiredOutcome: desiredOutcome,
      priority: priority,
      priorityRank: priorityRank,
      status: HomeGoalStatus.planned,
      createdAt: '2026-12-15T00:00:00Z',
      updatedAt: '2026-12-15T00:00:00Z',
    );
    _goalsByEpoch.putIfAbsent(epoch, () => []).add(goal);
    return HomeStyleProgressMutationResult(
      ok: true,
      profileVersion: nextVersion,
      value: goal,
    );
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleGoal>> updateGoal({
    required int epoch,
    required String goalId,
    required int expectedVersion,
    String? desiredOutcome,
    HomeGoalPriority? priority,
    int? priorityRank,
    HomeGoalStatus? status,
  }) async {
    if (failNextMutation) {
      failNextMutation = false;
      return const HomeStyleProgressMutationResult(
        ok: false,
        staleConflict: true,
        errorMessage: 'Your goals changed elsewhere.',
      );
    }
    final list = _goalsByEpoch[epoch] ?? [];
    final idx = list.indexWhere((g) => g.goalId == goalId);
    if (idx < 0) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Not found',
      );
    }
    final nextVersion = (_versions[epoch] ?? 1) + 1;
    _versions[epoch] = nextVersion;
    final updated = list[idx].copyWith(
      desiredOutcome: desiredOutcome,
      priority: priority,
      priorityRank: priorityRank,
      status: status,
    );
    list[idx] = updated;
    return HomeStyleProgressMutationResult(
      ok: true,
      profileVersion: nextVersion,
      value: updated,
    );
  }

  @override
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
  }) async {
    final list = _goalsByEpoch[epoch] ?? [];
    final idx = list.indexWhere((g) => g.goalId == goalId);
    if (idx < 0) {
      return const HomeStyleProgressMutationResult(ok: false);
    }
    final goal = list[idx];
    final task = HomePreparationTask(
      taskId: 'task-${goal.tasks.length + 1}',
      goalId: goalId,
      title: title,
      lifecycleState: 'active',
      isCompleted: false,
      source: 'user',
      sortOrder: goal.tasks.length,
      version: 1,
      createdAt: DateTime.utc(2026, 12, 15),
      updatedAt: DateTime.utc(2026, 12, 15),
    );
    final tasks = [...goal.tasks, task];
    final done = tasks.where((t) => t.isCompleted).length;
    final progress = HomePreparationProgress(
      totalActiveTasks: tasks.length,
      completedTasks: done,
      ratio: done / tasks.length,
      allTasksCompleted: done == tasks.length,
    );
    list[idx] = goal.copyWith(preparationProgress: progress, tasks: tasks);
    return HomeStyleProgressMutationResult(
      ok: true,
      value: (task: task, progress: progress),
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
    final list = _goalsByEpoch[epoch] ?? [];
    for (var i = 0; i < list.length; i++) {
      final goal = list[i];
      final tIdx = goal.tasks.indexWhere((t) => t.taskId == taskId);
      if (tIdx < 0) continue;
      final old = goal.tasks[tIdx];
      final nextCompleted = isCompleted ?? old.isCompleted;
      final updated = HomePreparationTask(
        taskId: old.taskId,
        goalId: old.goalId,
        title: title ?? old.title,
        lifecycleState: lifecycleState ?? old.lifecycleState,
        isCompleted: nextCompleted,
        completedAt: nextCompleted ? DateTime.utc(2026, 12, 15) : null,
        source: old.source,
        sortOrder: old.sortOrder,
        version: old.version + 1,
        createdAt: old.createdAt,
        updatedAt: DateTime.utc(2026, 12, 15),
      );
      final tasks = [...goal.tasks]..[tIdx] = updated;
      final done = tasks.where((t) => t.isCompleted).length;
      final progress = HomePreparationProgress(
        totalActiveTasks: tasks.length,
        completedTasks: done,
        ratio: done / tasks.length,
        allTasksCompleted: done == tasks.length,
      );
      list[i] = goal.copyWith(preparationProgress: progress, tasks: tasks);
      return HomeStyleProgressMutationResult(
        ok: true,
        value: (task: updated, progress: progress),
      );
    }
    return const HomeStyleProgressMutationResult(ok: false);
  }
}

void main() {
  test('S07–08 ranked goal and unfinished preparation outrank daily dressing', () async {
    final session = ValueNotifier<int>(1);
    final controller = HomeExperienceController(
      repository: _StubHomeRepo(),
      currentCustomer: () => (epoch: 1, authenticated: true, name: 'Avery'),
      sessionChanges: session,
      progressPort: _FakeStyleProgressPort(),
    );
    addTearDown(controller.dispose);
    addTearDown(session.dispose);
    await controller.refresh();
    await controller.createStyleGoal(category: 'clothing', desiredOutcome: 'Explore layers', priority: HomeGoalPriority.low);
    await controller.createStyleGoal(category: 'hair', desiredOutcome: 'Plan a cut', priority: HomeGoalPriority.high);
    HomeHero primary() => controller.compose(dailyEligible: (_) => true).hero;
    expect(primary().title, 'Plan a cut');
    expect(primary().action.destination, HomeDestination.hairstyle);
    final goal = controller.styleProgress!.goals.singleWhere((g) => g.category == 'hair');
    await controller.createPreparationTask(goalId: goal.goalId, title: 'Collect references');
    expect(primary().action.destination, HomeDestination.progress);
    expect(controller.styleProgress!.goals, hasLength(2));
    controller.updateIntentionDraft('Choose an outfit');
    expect(primary().action.destination, HomeDestination.progress);
    controller.applyStylistOutcome(
      const StylistOutcome(
        intent: 'outfit',
        epoch: 1,
        hasCards: true,
        occasion: 'office',
      ),
    );
    expect(primary().label, 'CURRENT INTENTION');
    expect(primary().title, 'Outfit direction for office & work');
    expect(primary().action.destination, HomeDestination.outfit);
  });

  test('controller loads, creates, edits, pauses/resumes, and toggles preparation tasks', () async {
    final session = ValueNotifier<int>(1);
    var customer = (epoch: 1, authenticated: true, name: 'Avery');
    final port = _FakeStyleProgressPort();
    final controller = HomeExperienceController(
      repository: _StubHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
      progressPort: port,
    );

    await controller.refresh();
    expect(controller.styleProgress?.availability, HomeDependencyAvailability.empty);

    // Create goal
    final created = await controller.createStyleGoal(
      category: 'hair',
      desiredOutcome: 'Try textured crop',
      priority: HomeGoalPriority.high,
    );
    expect(created, isTrue);
    expect(controller.styleProgress?.goals.length, 1);
    expect(controller.progressMutationSuccess, 'Goal saved.');

    final goalId = controller.styleProgress!.goals.first.goalId;

    // Pause and resume
    expect(
      await controller.updateStyleGoal(goalId: goalId, status: HomeGoalStatus.paused),
      isTrue,
    );
    expect(controller.styleProgress!.goals.first.status, HomeGoalStatus.paused);
    expect(
      await controller.updateStyleGoal(goalId: goalId, status: HomeGoalStatus.inProgress),
      isTrue,
    );
    expect(controller.styleProgress!.goals.first.status, HomeGoalStatus.inProgress);

    // Add preparation task, complete, and undo
    expect(
      await controller.createPreparationTask(goalId: goalId, title: 'Save 2 references'),
      isTrue,
    );
    var task = controller.styleProgress!.goals.first.tasks.first;
    expect(
      await controller.togglePreparationTask(goalId: goalId, task: task),
      isTrue,
    );
    expect(controller.styleProgress!.goals.first.preparationProgress.allTasksCompleted, isTrue);
    // Completing all tasks must NOT auto-complete the goal
    expect(controller.styleProgress!.goals.first.status, HomeGoalStatus.inProgress);

    // Undo completion
    task = controller.styleProgress!.goals.first.tasks.first;
    expect(
      await controller.togglePreparationTask(goalId: goalId, task: task),
      isTrue,
    );
    expect(controller.styleProgress!.goals.first.preparationProgress.completedTasks, 0);
  });

  test('account switch during in-flight mutation rejects stale response and clears state', () async {
    final session = ValueNotifier<int>(1);
    HomeCustomer customer = (epoch: 1, authenticated: true, name: 'Avery');
    final port = _FakeStyleProgressPort();
    final controller = HomeExperienceController(
      repository: _StubHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
      progressPort: port,
    );

    await controller.refresh();

    // Start in-flight create for account 1
    port.pendingCreate = Completer<HomeStyleProgressMutationResult<HomeStyleGoal>>();
    final future = controller.createStyleGoal(
      category: 'hair',
      desiredOutcome: 'Account A goal',
    );

    // Duplicate concurrent submission is blocked while in-flight
    final duplicate = await controller.createStyleGoal(
      category: 'hair',
      desiredOutcome: 'Duplicate',
    );
    expect(duplicate, isFalse);
    expect(port.createGoalCalls, 1);

    // Switch to account 2 while account 1 mutation is still in flight
    customer = (epoch: 2, authenticated: true, name: 'Morgan');
    session.value = 2;

    // Complete account 1 mutation late
    port.pendingCreate!.complete(
      HomeStyleProgressMutationResult(
        ok: true,
        profileVersion: 99,
        value: const HomeStyleGoal(
          goalId: 'stale-goal-a',
          category: 'hair',
          desiredOutcome: 'Account A goal',
          status: HomeGoalStatus.planned,
          createdAt: '2026-12-15T00:00:00Z',
          updatedAt: '2026-12-15T00:00:00Z',
        ),
      ),
    );
    expect(await future, isFalse);
    expect(controller.styleProgress?.goals ?? const [], isEmpty);

    // Logout clears state
    customer = (epoch: 3, authenticated: false, name: null);
    session.value = 3;
    expect(controller.styleProgress, isNull);
  });

  test('mutation failure preserves existing goals and reports independent error', () async {
    final session = ValueNotifier<int>(1);
    var customer = (epoch: 1, authenticated: true, name: 'Avery');
    final port = _FakeStyleProgressPort();
    final controller = HomeExperienceController(
      repository: _StubHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
      progressPort: port,
    );

    await controller.refresh();
    expect(
      await controller.createStyleGoal(category: 'hair', desiredOutcome: 'Keep me'),
      isTrue,
    );
    port.failNextMutation = true;
    expect(
      await controller.createStyleGoal(category: 'occasion', desiredOutcome: 'Fail me'),
      isFalse,
    );
    expect(controller.styleProgress?.goals.length, 1);
    expect(controller.progressMutationError, 'Network unavailable.');
    expect(controller.progressMutationSuccess, isNull);
  });

  testWidgets('HomeProgressWorkspace renders Goals, creates goal, and toggles preparation task', (
    tester,
  ) async {
    final session = ValueNotifier<int>(1);
    var customer = (epoch: 1, authenticated: true, name: 'Avery');
    final port = _FakeStyleProgressPort();
    final controller = HomeExperienceController(
      repository: _StubHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
      progressPort: port,
    );
    await controller.refresh();

    await tester.pumpWidget(
      MaterialApp(home: HomeProgressWorkspace(controller: controller)),
    );
    await tester.pumpAndSettle();

    expect(find.text('Overview'), findsWidgets);
    await tester.tap(find.widgetWithText(ChoiceChip, 'Goals'));
    await tester.pumpAndSettle();
    expect(find.text('No goals yet. Start with something you want to work toward.'), findsOneWidget);

    await tester.tap(find.text('New goal'));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.byType(TextField),
      'Build capsule wardrobe',
    );
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();

    expect(find.text('Build capsule wardrobe'), findsOneWidget);
    expect(find.text('Goal saved.'), findsOneWidget);

    await tester.tap(find.text('Add preparation task'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'Audit neutral shirts');
    await tester.tap(find.text('Add'));
    await tester.pumpAndSettle();

    expect(find.text('Audit neutral shirts'), findsOneWidget);
    await tester.tap(find.byType(CheckboxListTile));
    await tester.pumpAndSettle();
    expect(find.text('Preparation task completed.'), findsOneWidget);
  });

  test('older in-flight refresh cannot overwrite a newer confirmed mutation', () async {
    final session = ValueNotifier<int>(1);
    HomeCustomer customer = (epoch: 1, authenticated: true, name: 'Avery');
    final port = _SlowRefreshPort();
    final controller = HomeExperienceController(
      repository: _StubHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
      progressPort: port,
    );

    await controller.refresh();
    expect(controller.styleProgress?.goals, isEmpty);

    // Start a slow refresh that will return the old empty snapshot
    final slowRefresh = controller.refresh();
    await Future<void>.delayed(Duration.zero);

    // Meanwhile, confirm a new goal mutation
    final created = await controller.createStyleGoal(
      category: 'hair',
      desiredOutcome: 'Confirmed newer goal',
    );
    expect(created, isTrue);
    expect(controller.styleProgress?.goals.length, 1);

    // Complete the slow refresh; it MUST NOT overwrite the confirmed goal
    port.releaseSlowLoad();
    await slowRefresh;
    expect(controller.styleProgress?.goals.length, 1);
    expect(controller.styleProgress?.goals.first.desiredOutcome, 'Confirmed newer goal');
  });

  test('retry after uncertain network failure reuses stable idempotencyKey', () async {
    final session = ValueNotifier<int>(1);
    HomeCustomer customer = (epoch: 1, authenticated: true, name: 'Avery');
    final port = _FlakyCreatePort();
    final controller = HomeExperienceController(
      repository: _StubHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
      progressPort: port,
    );

    await controller.refresh();
    final first = await controller.createStyleGoal(
      category: 'hair',
      desiredOutcome: 'Textured crop',
    );
    expect(first, isFalse);
    expect(port.seenKeys.length, 1);

    final retry = await controller.createStyleGoal(
      category: 'hair',
      desiredOutcome: 'Textured crop',
    );
    expect(retry, isTrue);
    expect(port.seenKeys.length, 2);
    expect(port.seenKeys[0], port.seenKeys[1]);
    expect(port.seenKeys[0], isNotNull);
  });
}

class _SlowRefreshPort extends _FakeStyleProgressPort {
  Completer<void>? _loadGate;
  int _loads = 0;

  @override
  Future<HomeStyleProgressSnapshot> loadProgress({required int epoch}) async {
    _loads++;
    if (_loads == 2) {
      _loadGate = Completer<void>();
      await _loadGate!.future;
      return HomeStyleProgressSnapshot(
        availability: HomeDependencyAvailability.empty,
        epoch: epoch,
        profileVersion: 1,
        goals: const [],
      );
    }
    return super.loadProgress(epoch: epoch);
  }

  void releaseSlowLoad() {
    _loadGate?.complete();
  }
}

class _FlakyCreatePort extends _FakeStyleProgressPort {
  final List<String?> seenKeys = [];
  int _attempts = 0;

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
  }) async {
    seenKeys.add(idempotencyKey);
    _attempts++;
    if (_attempts == 1) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Network timeout',
      );
    }
    return super.createGoal(
      epoch: epoch,
      expectedVersion: expectedVersion,
      category: category,
      desiredOutcome: desiredOutcome,
      priority: priority,
      priorityRank: priorityRank,
      targetDate: targetDate,
      idempotencyKey: idempotencyKey,
    );
  }
}
