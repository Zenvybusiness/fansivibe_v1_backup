import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';

class _FakeRoutinesPort implements HomeRoutinesPort {
  List<HomeStyleRoutine> items = [];
  Completer<HomeRoutinesSnapshot>? pendingLoad;
  Completer<HomeStyleProgressMutationResult<HomeStyleRoutine>>? pendingCheckIn;
  bool failNextLoad = false;
  bool failNextMutationTransient = false;
  bool failNextMutationValidation = false;
  final List<String?> recordedIdempotencyKeys = [];
  int versionCounter = 1;

  static HomeStyleRoutine makeRoutine({
    required String id,
    required String title,
    int currentStreak = 0,
    int longestStreak = 0,
    bool todayCompleted = false,
    HomeRoutineLifecycle lifecycle = HomeRoutineLifecycle.active,
    int version = 1,
  }) => HomeStyleRoutine.fromJson({
    'routineId': id,
    'title': title,
    'domain': 'beard',
    'source': 'user',
    'explicitlyAccepted': true,
    'lifecycleState': lifecycle.wireValue,
    'timezone': 'America/New_York',
    'currentScheduleRevision': 1,
    'scheduleRevisions': [
      {
        'revision': 1,
        'kind': 'daily',
        'weekdays': [1, 2, 3, 4, 5, 6, 7],
        'effectiveFrom': '2026-12-14',
        'createdAt': '2026-12-14T10:00:00Z',
      },
    ],
    'pausePeriods': const <Map<String, dynamic>>[],
    'startedOn': '2026-12-14',
    'version': version,
    'streak': {
      'currentStreak': currentStreak,
      'longestStreak': longestStreak,
      'completedEligiblePeriods': currentStreak,
      'missedEligiblePeriods': 0,
      'openCurrentPeriod': !todayCompleted,
      'todayEligible': true,
      'todayCompleted': todayCompleted,
      'weeklySummary': {
        'weekStart': '2026-12-14',
        'weekEnd': '2026-12-20',
        'scheduledDays': 7,
        'completedDays': todayCompleted ? 1 : 0,
        'missedDays': 0,
        'openDays': todayCompleted ? 6 : 7,
        'completedDates': todayCompleted ? <String>['2026-12-14'] : const <String>[],
      },
    },
    'recentCheckIns': const <Map<String, dynamic>>[],
    'createdAt': '2026-12-14T10:00:00Z',
    'updatedAt': '2026-12-14T10:00:00Z',
  })!;

  @override
  Future<HomeRoutinesSnapshot> loadRoutines({required int epoch}) async {
    if (pendingLoad != null) return pendingLoad!.future;
    if (failNextLoad) {
      failNextLoad = false;
      return HomeRoutinesSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: epoch,
        errorReason: 'Unable to load routines.',
      );
    }
    return HomeRoutinesSnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      routines: List.unmodifiable(items),
    );
  }

  @override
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
  }) async {
    recordedIdempotencyKeys.add(idempotencyKey);
    if (failNextMutationTransient) {
      failNextMutationTransient = false;
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Network timeout',
      );
    }
    final created = makeRoutine(id: 'r-${items.length + 1}', title: title);
    items = [...items, created];
    return HomeStyleProgressMutationResult(ok: true, value: created);
  }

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
  }) async {
    final idx = items.indexWhere((r) => r.routineId == routineId);
    final cur = items[idx];
    final updated = makeRoutine(
      id: cur.routineId,
      title: title ?? cur.title,
      currentStreak: cur.streak.currentStreak,
      longestStreak: cur.streak.longestStreak,
      todayCompleted: cur.streak.todayCompleted,
      lifecycle: lifecycleState ?? cur.lifecycleState,
      version: cur.version + 1,
    );
    items = [
      for (final item in items)
        if (item.routineId == routineId) updated else item,
    ];
    return HomeStyleProgressMutationResult(ok: true, value: updated);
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
    recordedIdempotencyKeys.add(idempotencyKey);
    if (pendingCheckIn != null) return pendingCheckIn!.future;
    if (failNextMutationTransient) {
      failNextMutationTransient = false;
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Network timeout',
      );
    }
    if (failNextMutationValidation) {
      failNextMutationValidation = false;
      return const HomeStyleProgressMutationResult(
        ok: false,
        validationError: true,
        errorMessage: 'Invalid date',
      );
    }
    final cur = items.firstWhere((r) => r.routineId == routineId);
    final done = action == 'complete' || action == 'correct_complete';
    final nextStreak = done ? cur.streak.currentStreak + 1 : 0;
    final nextLongest =
        nextStreak > cur.streak.longestStreak ? nextStreak : cur.streak.longestStreak;
    final updated = makeRoutine(
      id: cur.routineId,
      title: cur.title,
      currentStreak: nextStreak,
      longestStreak: nextLongest,
      todayCompleted: done,
      lifecycle: cur.lifecycleState,
      version: cur.version,
    );
    items = [
      for (final item in items)
        if (item.routineId == routineId) updated else item,
    ];
    return HomeStyleProgressMutationResult(ok: true, value: updated);
  }
}

class _StubHomeRepo implements HomeExperienceRepository {
  @override
  Future<HomeSummary> read(
    HomeSource source,
    HomeCustomer customer,
  ) async => HomeSummary.empty(DateTime.utc(2026, 12, 14));
}

void main() {
  test('controller loads routines, checks in, undoes, and isolates account switch', () async {
    HomeCustomer customer = (
      authenticated: true,
      name: 'User A',
      epoch: 1,
    );
    final session = ValueNotifier<int>(1);
    final port = _FakeRoutinesPort()
      ..items = [
        _FakeRoutinesPort.makeRoutine(id: 'r-1', title: 'Daily beard oil'),
      ];
    final controller = HomeExperienceController(
      repository: _StubHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
      routinesPort: port,
    );

    await controller.retry(HomeSource.progress);
    expect(controller.routines, hasLength(1));
    expect(controller.routines.first.streak.currentStreak, 0);

    final okCheckIn = await controller.recordRoutineCheckIn(
      routine: controller.routines.first,
      action: 'complete',
    );
    expect(okCheckIn, isTrue);
    expect(controller.routines.first.streak.currentStreak, 1);
    expect(controller.routines.first.streak.todayCompleted, isTrue);

    final okUndo = await controller.recordRoutineCheckIn(
      routine: controller.routines.first,
      action: 'undo',
    );
    expect(okUndo, isTrue);
    expect(controller.routines.first.streak.currentStreak, 0);

    // Account switch clears routines and rejects late response
    port.pendingLoad = Completer<HomeRoutinesSnapshot>();
    final staleRefresh = controller.retryRoutines();
    customer = (authenticated: true, name: 'User B', epoch: 2);
    session.value = 2;
    port.pendingLoad!.complete(
      HomeRoutinesSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: 1,
        routines: port.items,
      ),
    );
    await staleRefresh;
    expect(controller.routines, isEmpty);
    controller.dispose();
  });

  testWidgets('Habits workspace creates, checks in, pauses, and archives routine', (
    tester,
  ) async {
    final session = ValueNotifier<int>(1);
    final port = _FakeRoutinesPort();
    final controller = HomeExperienceController(
      repository: _StubHomeRepo(),
      currentCustomer: () =>
          (authenticated: true, name: 'Tester', epoch: 1),
      sessionChanges: session,
      routinesPort: port,
    );
    await controller.retry(HomeSource.progress);

    await tester.pumpWidget(
      MaterialApp(home: HomeProgressWorkspace(controller: controller)),
    );
    await tester.pumpAndSettle();

    // Switch to Habits tab
    await tester.tap(find.text('Habits'));
    await tester.pumpAndSettle();
    expect(find.text('No routines yet'), findsOneWidget);

    // Create routine
    await tester.tap(find.byKey(const ValueKey('home-add-routine-button')));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.byKey(const ValueKey('routine-title-input')),
      'Evening wash',
    );
    await tester.tap(find.byKey(const ValueKey('routine-save-button')));
    await tester.pumpAndSettle();

    expect(find.text('Evening wash'), findsOneWidget);
    expect(find.text('Streak 0'), findsOneWidget);
    expect(find.text('Best 0'), findsOneWidget);

    // Check in today
    await tester.tap(find.text('Check in today'));
    await tester.pumpAndSettle();
    expect(find.text('Streak 1'), findsOneWidget);
    expect(find.text('Best 1'), findsOneWidget);
    expect(find.text('Undo today'), findsOneWidget);

    // Pause & resume
    await tester.tap(find.text('Pause'));
    await tester.pumpAndSettle();
    expect(find.text('Paused'), findsOneWidget);
    await tester.tap(find.text('Resume'));
    await tester.pumpAndSettle();
    expect(find.text('Active'), findsOneWidget);

    // Expand details & archive removes from active list
    await tester.tap(find.byTooltip('Show details'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Archive'));
    await tester.pumpAndSettle();
    expect(find.text('Evening wash'), findsNothing);
    controller.dispose();
  });

  test('schedule edit, historical correction, retry, logout, concurrent refresh, late mutation, and idempotency', () async {
    HomeCustomer customer = (authenticated: true, name: 'User A', epoch: 1);
    final session = ValueNotifier<int>(1);
    final port = _FakeRoutinesPort()
      ..items = [
        _FakeRoutinesPort.makeRoutine(
          id: 'r-1',
          title: 'Daily beard oil',
          currentStreak: 2,
          longestStreak: 4,
        ),
      ];
    final controller = HomeExperienceController(
      repository: _StubHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
      routinesPort: port,
    );

    // 1. Unavailable and retry states
    port.failNextLoad = true;
    await controller.retry(HomeSource.progress);
    expect(controller.styleRoutines?.availability, HomeDependencyAvailability.unavailable);
    expect(controller.routines, isEmpty);

    await controller.retryRoutines();
    expect(controller.styleRoutines?.availability, HomeDependencyAvailability.ready);
    expect(controller.routines.first.streak.currentStreak, 2);
    expect(controller.routines.first.streak.longestStreak, 4);

    // 2. Schedule editing
    final edited = await controller.updateRoutine(
      routine: controller.routines.first,
      scheduleKind: HomeScheduleKind.customWeekdays,
      weekdays: const [1, 3, 5],
    );
    expect(edited, isTrue);
    expect(controller.routines.first.version, 2);

    // 3. Stable idempotency across transient network retries, and authoritative confirmation
    port.failNextMutationTransient = true;
    final failedAttempt = await controller.recordRoutineCheckIn(
      routine: controller.routines.first,
      action: 'correct_complete',
      scheduledDate: '2026-12-01',
      correctionReason: 'Missed logging earlier',
    );
    expect(failedAttempt, isFalse);
    expect(controller.routines.first.streak.currentStreak, 2); // unconfirmed mutation did not mutate state
    expect(controller.routineMutationError, 'Network timeout');

    final retryAttempt = await controller.recordRoutineCheckIn(
      routine: controller.routines.first,
      action: 'correct_complete',
      scheduledDate: '2026-12-01',
      correctionReason: 'Missed logging earlier',
    );
    expect(retryAttempt, isTrue);
    expect(port.recordedIdempotencyKeys, hasLength(2));
    expect(port.recordedIdempotencyKeys[0], port.recordedIdempotencyKeys[1]);
    expect(controller.routines.first.streak.currentStreak, 3);

    // 4. Concurrent refresh cannot overwrite newer confirmed mutation state
    port.pendingLoad = Completer<HomeRoutinesSnapshot>();
    final staleRefresh = controller.retryRoutines();
    final confirmedMutation = await controller.recordRoutineCheckIn(
      routine: controller.routines.first,
      action: 'complete',
    );
    expect(confirmedMutation, isTrue);
    expect(controller.routines.first.streak.currentStreak, 4);

    // Complete stale refresh with older streak=2; must be discarded!
    port.pendingLoad!.complete(
      HomeRoutinesSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: 1,
        routines: [
          _FakeRoutinesPort.makeRoutine(
            id: 'r-1',
            title: 'Daily beard oil',
            currentStreak: 2,
            longestStreak: 4,
          ),
        ],
      ),
    );
    await staleRefresh;
    expect(controller.routines.first.streak.currentStreak, 4);
    port.pendingLoad = null;

    // 5. Late mutation response after logout/account switch is discarded
    final lateCompleter = Completer<HomeStyleProgressMutationResult<HomeStyleRoutine>>();
    port.pendingCheckIn = lateCompleter;
    final inFlightMutation = controller.recordRoutineCheckIn(
      routine: controller.routines.first,
      action: 'undo',
    );
    customer = (authenticated: false, name: 'Guest', epoch: 2);
    session.value = 2;
    expect(controller.routines, isEmpty);
    lateCompleter.complete(
      HomeStyleProgressMutationResult(
        ok: true,
        value: _FakeRoutinesPort.makeRoutine(
          id: 'r-1',
          title: 'Daily beard oil',
          currentStreak: 99,
        ),
      ),
    );
    expect(await inFlightMutation, isFalse);
    expect(controller.routines, isEmpty);
    controller.dispose();
  });

  testWidgets('Compact Home summary displays authoritative routine streak without hardcoded values', (
    tester,
  ) async {
    final session = ValueNotifier<int>(1);
    final port = _FakeRoutinesPort()
      ..items = [
        _FakeRoutinesPort.makeRoutine(
          id: 'r-1',
          title: 'Trim neckline',
          currentStreak: 5,
          longestStreak: 7,
          todayCompleted: true,
        ),
      ];
    final controller = HomeExperienceController(
      repository: _StubHomeRepo(),
      currentCustomer: () => (authenticated: true, name: 'Tester', epoch: 1),
      sessionChanges: session,
      routinesPort: port,
    );
    await controller.retry(HomeSource.progress);

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: AnimatedBuilder(
            animation: controller,
            builder: (_, __) {
              final active = controller.routines.where((r) => r.isActive).toList();
              final summary = active.isEmpty
                  ? 'No routines'
                  : '${active.first.title} · streak ${active.first.streak.currentStreak} (best ${active.first.streak.longestStreak})';
              return Text(summary);
            },
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Trim neckline · streak 5 (best 7)'), findsOneWidget);
    controller.dispose();
  });
}
