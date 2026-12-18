import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';

class _FakeChallengesAndOutcomesPort implements HomeChallengesAndOutcomesPort {
  final List<HomeChallengeSuggestion> suggestions = [
    const HomeChallengeSuggestion(
      challengeKey: 'create_hairstyle_shortlist',
      revision: 1,
      title: 'Create a hairstyle shortlist',
      description: 'Shortlist 2–3 practical hairstyle references.',
      purpose: 'Walk into an appointment with clear references.',
      domain: 'hair',
      destination: 'hairstyle',
      actionLabel: 'Open Find Hairstyle',
      eligible: true,
      activities: [
        HomeChallengeActivity(stepId: 's1', label: 'Review hairstyle options'),
        HomeChallengeActivity(stepId: 's2', label: 'Confirm shortlist'),
      ],
    ),
  ];

  final List<HomeStyleChallenge> challenges = [];
  final List<HomeRealWorldAction> actions = [];
  final List<String> capturedIdempotencyKeys = [];
  bool failNextActionOnce = false;
  Completer<HomeChallengesSnapshot>? pendingLoad;

  @override
  Future<HomeChallengesSnapshot> loadChallenges({required int epoch}) async {
    if (pendingLoad != null) {
      return pendingLoad!.future;
    }
    return HomeChallengesSnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      eligibleSuggestions: List.unmodifiable(suggestions),
      challenges: List.unmodifiable(challenges),
    );
  }

  @override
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
  }) async {
    if (action == 'dismiss') {
      suggestions.removeWhere((s) => s.challengeKey == challengeKey);
    }
    final ch = HomeStyleChallenge(
      challengeId: 'ch-1',
      challengeKey: challengeKey,
      challengeRevision: 1,
      title: 'Create a hairstyle shortlist',
      domain: 'hair',
      status: action == 'accept' ? HomeChallengeStatus.active : HomeChallengeStatus.withdrawn,
      explicitlyAccepted: action == 'accept',
      activities: const [
        HomeChallengeActivity(stepId: 's1', label: 'Review hairstyle options'),
        HomeChallengeActivity(stepId: 's2', label: 'Confirm shortlist'),
      ],
      progressCompleted: 0,
      progressTotal: 2,
      version: 1,
    );
    challenges.add(ch);
    return HomeStyleProgressMutationResult(ok: true, value: ch);
  }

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
  }) async {
    final idx = challenges.indexWhere((c) => c.challengeId == challengeId);
    final cur = challenges[idx];
    final nextActs = cur.activities.map((a) {
      if (a.stepId == stepId) {
        return HomeChallengeActivity(
          stepId: a.stepId,
          label: a.label,
          completed: stepCompleted ?? !a.completed,
          evidenceConfirmed: true,
        );
      }
      return a;
    }).toList();
    final done = nextActs.where((a) => a.completed).length;
    final nextStatus = switch (action) {
      'pause' => HomeChallengeStatus.paused,
      'resume' => HomeChallengeStatus.active,
      'complete' => HomeChallengeStatus.completed,
      'withdraw' => HomeChallengeStatus.withdrawn,
      _ => cur.status,
    };
    final updated = HomeStyleChallenge(
      challengeId: cur.challengeId,
      challengeKey: cur.challengeKey,
      challengeRevision: cur.challengeRevision,
      title: cur.title,
      domain: cur.domain,
      status: nextStatus,
      explicitlyAccepted: cur.explicitlyAccepted,
      activities: nextActs,
      progressCompleted: done,
      progressTotal: nextActs.length,
      version: cur.version + 1,
    );
    challenges[idx] = updated;
    return HomeStyleProgressMutationResult(ok: true, value: updated);
  }

  @override
  Future<HomeActionsSnapshot> loadActions({required int epoch}) async =>
      HomeActionsSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        actions: List.unmodifiable(actions),
      );

  @override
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
  }) async {
    if (idempotencyKey != null) capturedIdempotencyKeys.add(idempotencyKey);
    if (failNextActionOnce) {
      failNextActionOnce = false;
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Network timeout',
      );
    }
    final act = HomeRealWorldAction(
      actionId: 'act-1',
      actionType: actionType,
      title: title,
      datePrecision: datePrecision,
      source: 'customer_reported',
      lifecycleState: 'active',
      recordedAt: DateTime.utc(2026, 12, 15, 10),
      version: 1,
      nextAction: const HomeOutcomeNextAction(
        kind: 'none',
        title: 'Outcome not recorded',
        description: '',
      ),
    );
    actions.add(act);
    return HomeStyleProgressMutationResult(ok: true, value: act);
  }

  @override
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
  }) async {
    final idx = actions.indexWhere((a) => a.actionId == actionId);
    final cur = actions[idx];
    final updated = HomeRealWorldAction(
      actionId: cur.actionId,
      actionType: cur.actionType,
      title: title ?? cur.title,
      datePrecision: cur.datePrecision,
      source: cur.source,
      lifecycleState: operation == 'withdraw' ? 'withdrawn' : 'corrected',
      recordedAt: cur.recordedAt,
      version: cur.version + 1,
      nextAction: cur.nextAction,
      outcome: cur.outcome,
    );
    actions[idx] = updated;
    return HomeStyleProgressMutationResult(ok: true, value: updated);
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>> reportOutcome({
    required int epoch,
    required String actionId,
    required HomeOutcomeChoice outcome,
    String? feedbackNote,
    String? idempotencyKey,
  }) async {
    final idx = actions.indexWhere((a) => a.actionId == actionId);
    final cur = actions[idx];
    final out = HomeStyleOutcome(
      outcomeId: 'out-1',
      actionId: actionId,
      outcome: outcome,
      lifecycleState: 'active',
      recordedAt: DateTime.utc(2026, 12, 15, 11),
      version: 1,
      feedbackNote: feedbackNote,
    );
    final updated = HomeRealWorldAction(
      actionId: cur.actionId,
      actionType: cur.actionType,
      title: cur.title,
      datePrecision: cur.datePrecision,
      source: cur.source,
      lifecycleState: cur.lifecycleState,
      recordedAt: cur.recordedAt,
      version: cur.version,
      nextAction: const HomeOutcomeNextAction(
        kind: 'offer_maintenance',
        title: 'Plan optional maintenance',
        description: 'Set a voluntary schedule in Habits.',
        destination: 'habits',
      ),
      outcome: out,
    );
    actions[idx] = updated;
    return HomeStyleProgressMutationResult(ok: true, value: updated);
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>> correctOrWithdrawOutcome({
    required int epoch,
    required String outcomeId,
    required int expectedVersion,
    required String operation,
    HomeOutcomeChoice? outcome,
    String? feedbackNote,
    String? correctionReason,
  }) async {
    final idx = actions.indexWhere((a) => a.outcome?.outcomeId == outcomeId);
    final cur = actions[idx];
    final nextOut = HomeStyleOutcome(
      outcomeId: outcomeId,
      actionId: cur.actionId,
      outcome: outcome ?? cur.outcome!.outcome,
      lifecycleState: operation == 'withdraw' ? 'withdrawn' : 'corrected',
      recordedAt: cur.outcome!.recordedAt,
      version: cur.outcome!.version + 1,
      feedbackNote: feedbackNote ?? cur.outcome!.feedbackNote,
    );
    final updated = HomeRealWorldAction(
      actionId: cur.actionId,
      actionType: cur.actionType,
      title: cur.title,
      datePrecision: cur.datePrecision,
      source: cur.source,
      lifecycleState: cur.lifecycleState,
      recordedAt: cur.recordedAt,
      version: cur.version,
      nextAction: cur.nextAction,
      outcome: nextOut,
    );
    actions[idx] = updated;
    return HomeStyleProgressMutationResult(ok: true, value: updated);
  }

  @override
  Future<HomeJourneySnapshot> loadJourney({required int epoch}) async =>
      HomeJourneySnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: epoch,
        entries: [
          for (final a in actions)
            HomeJourneyEntry(
              entryId: 'action:${a.actionId}',
              kind: 'action_reported',
              title: a.title,
              detail: 'Customer-reported action',
              occurredAt: a.recordedAt,
              lifecycleState: a.lifecycleState,
            ),
        ],
        total: actions.length,
      );
}

class _FakeStyleProgressPort implements HomeStyleProgressPort {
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
          ({HomePreparationProgress progress, HomePreparationTask task})>> createTask({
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
          ({HomePreparationProgress progress, HomePreparationTask task})>> updateTask({
    required int epoch,
    required String taskId,
    required int expectedVersion,
    String? title,
    bool? isCompleted,
    String? lifecycleState,
  }) async =>
      const HomeStyleProgressMutationResult(ok: false);
}

class _FakeHomeRepo implements HomeExperienceRepository {
  @override
  Future<HomeSummary> read(HomeSource source, HomeCustomer customer) async =>
      HomeSummary.ready(DateTime.utc(2026, 12, 15), count: 0);
}

void main() {
  test('H05.5-D controller handles challenge lifecycle, actions, outcomes, idempotency, and account switch', () async {
    var customer = (epoch: 1, authenticated: true, name: 'Avery');
    final session = ValueNotifier<int>(1);
    final port = _FakeChallengesAndOutcomesPort();
    final controller = HomeExperienceController(
      repository: _FakeHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
      progressPort: _FakeStyleProgressPort(),
      challengesPort: port,
    );

    await controller.retry(HomeSource.progress);
    expect(controller.styleChallenges?.eligibleSuggestions.length, 1);

    // Accept challenge -> complete steps -> confirm completion
    expect(
      await controller.acceptOrDismissChallenge(
        challengeKey: 'create_hairstyle_shortlist',
        action: 'accept',
        explicitlyAccepted: true,
      ),
      isTrue,
    );
    expect(controller.styleChallenges?.challenges.first.isActive, isTrue);

    await controller.updateChallenge(
      challengeId: 'ch-1',
      expectedVersion: 1,
      stepId: 's1',
      stepCompleted: true,
      evidenceConfirmed: true,
    );
    await controller.updateChallenge(
      challengeId: 'ch-1',
      expectedVersion: 2,
      stepId: 's2',
      stepCompleted: true,
      evidenceConfirmed: true,
    );
    await controller.updateChallenge(
      challengeId: 'ch-1',
      expectedVersion: 3,
      action: 'complete',
      evidenceConfirmed: true,
    );
    expect(controller.styleChallenges?.challenges.first.isCompleted, isTrue);

    // Uncertain failure reuses same idempotencyKey on retry
    port.failNextActionOnce = true;
    expect(
      await controller.reportRealWorldAction(
        actionType: HomeActionType.receivedHaircut,
        title: 'Got textured crop',
      ),
      isFalse,
    );
    expect(
      await controller.reportRealWorldAction(
        actionType: HomeActionType.receivedHaircut,
        title: 'Got textured crop',
      ),
      isTrue,
    );
    expect(port.capturedIdempotencyKeys.length, 2);
    expect(port.capturedIdempotencyKeys[0], port.capturedIdempotencyKeys[1]);

    // Record and withdraw outcome
    expect(
      await controller.reportOutcome(
        actionId: 'act-1',
        outcome: HomeOutcomeChoice.satisfied,
        feedbackNote: 'Great shape',
      ),
      isTrue,
    );
    expect(controller.styleActions?.actions.first.outcome?.outcome, HomeOutcomeChoice.satisfied);

    // Account switch clears state & rejects late response from epoch 1
    port.pendingLoad = Completer<HomeChallengesSnapshot>();
    final staleFuture = controller.retryChallenges();
    customer = (epoch: 2, authenticated: true, name: 'Morgan');
    session.value = 2;
    expect(controller.styleChallenges, isNull);
    expect(controller.styleActions, isNull);
    expect(controller.styleJourney, isNull);
    port.pendingLoad!.complete(
      const HomeChallengesSnapshot(
        availability: HomeDependencyAvailability.ready,
        epoch: 1,
      ),
    );
    await staleFuture;
    expect(controller.styleChallenges, isNull);
  });

  testWidgets('HomeProgressWorkspace renders Overview challenge, Goals actions/outcomes, and Journey entries', (tester) async {
    final customer = (epoch: 1, authenticated: true, name: 'Avery');
    final session = ValueNotifier<int>(1);
    final port = _FakeChallengesAndOutcomesPort();
    final controller = HomeExperienceController(
      repository: _FakeHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
      progressPort: _FakeStyleProgressPort(),
      challengesPort: port,
    );
    await controller.retry(HomeSource.progress);

    await tester.pumpWidget(
      MaterialApp(home: HomeProgressWorkspace(controller: controller)),
    );
    await tester.pumpAndSettle();

    // Overview shows bounded optional challenge
    expect(find.text('OPTIONAL CHALLENGE'), findsOneWidget);
    expect(find.text('Create a hairstyle shortlist'), findsOneWidget);

    // Switch to Goals tab, accept challenge, report action
    await tester.tap(find.text('Goals'));
    await tester.pumpAndSettle();
    expect(find.text('STYLE CHALLENGES'), findsOneWidget);
    expect(find.text('REAL-WORLD ACTIONS & OUTCOMES'), findsOneWidget);

    await controller.reportRealWorldAction(
      actionType: HomeActionType.woreSelectedOutfit,
      title: 'Wore navy blazer outfit',
    );
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.text('Wore navy blazer outfit'), 200);
    expect(find.text('Wore navy blazer outfit'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('Record outcome'), 200);
    expect(find.text('Record outcome'), findsOneWidget);

    // Switch to Journey tab -> real entry appears
    await tester.scrollUntilVisible(find.text('Journey'), -200);
    await tester.tap(find.text('Journey'));
    await tester.pumpAndSettle();
    expect(find.text('Wore navy blazer outfit'), findsOneWidget);
  });

  test('H05.5-D controller handles logout, failed mutation, and outcome next-action variants', () async {
    ({int epoch, bool authenticated, String? name}) customer = (
      epoch: 1,
      authenticated: true,
      name: 'Avery',
    );
    final session = ValueNotifier<int>(1);
    final port = _FakeChallengesAndOutcomesPort();
    final controller = HomeExperienceController(
      repository: _FakeHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
      progressPort: _FakeStyleProgressPort(),
      challengesPort: port,
    );
    await controller.retry(HomeSource.progress);

    // Failed authoritative mutation does not fabricate local action
    port.failNextActionOnce = true;
    expect(
      await controller.reportRealWorldAction(
        actionType: HomeActionType.receivedHaircut,
        title: 'Should not appear',
      ),
      isFalse,
    );
    expect(controller.styleActions?.actions ?? const [], isEmpty);

    // Logout clears H05.5-D state
    customer = (epoch: 2, authenticated: false, name: null);
    session.value = 2;
    expect(controller.styleChallenges, isNull);
    expect(controller.styleActions, isNull);
    expect(controller.styleJourney, isNull);

    // Outcome next-action wire parsing variants
    final parsedPartial = HomeRealWorldAction.fromJson({
      'actionId': 'a1',
      'actionType': 'received_haircut',
      'title': 'Cut',
      'datePrecision': 'unknown',
      'explicitlyConfirmed': true,
      'source': 'customer_reported',
      'lifecycleState': 'active',
      'recordedAt': '2026-12-15T10:00:00Z',
      'version': 1,
      'nextAction': {
        'kind': 'offer_stylist_adjustment',
        'title': 'Adjust with AI Stylist',
        'description': 'Explore small adjustments',
        'destination': 'stylist',
        'editableDraft': 'Draft text',
      },
    });
    expect(parsedPartial?.nextAction.kind, 'offer_stylist_adjustment');
    expect(parsedPartial?.nextAction.editableDraft, 'Draft text');
  });

  testWidgets('HomeProgressWorkspace renders empty and unavailable states honestly without prototype records', (tester) async {
    const customer = (epoch: 1, authenticated: false, name: null);
    final session = ValueNotifier<int>(1);
    final controller = HomeExperienceController(
      repository: _FakeHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
      progressPort: _FakeStyleProgressPort(),
      challengesPort: _FakeChallengesAndOutcomesPort(),
    );
    await controller.retry(HomeSource.progress);

    await tester.pumpWidget(
      MaterialApp(home: HomeProgressWorkspace(controller: controller)),
    );
    await tester.pumpAndSettle();

    // No prototype sample records appear for unauthenticated guest
    expect(find.text('Wore navy blazer outfit'), findsNothing);
    expect(find.text('Create a hairstyle shortlist'), findsNothing);
  });
}
