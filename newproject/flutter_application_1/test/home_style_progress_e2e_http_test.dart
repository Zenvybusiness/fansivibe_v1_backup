import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/router/home_foundation_binding.dart';
import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/home/data/style_progress_client.dart';
import 'package:fansivibe/features/home/domain/home_style_progress.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const bool _liveHttp = bool.fromEnvironment('H05_5F_LIVE_HTTP');

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  testWidgets(
    'H05.5-F External HTTP Mounted Flutter E2E (J01-J15)',
    (tester) async {
      final previousPlatform = debugDefaultTargetPlatformOverride;
      debugDefaultTargetPlatformOverride = TargetPlatform.linux;
      HttpOverrides.global = null;
      SharedPreferences.setMockInitialValues({});
      await tester.runAsync(() async {
        final prefs = await SharedPreferences.getInstance();
        LocalStorage.init(prefs: prefs);
        await AuthSession.clearSession();
      });

      final baseUrl = AppConfig.apiBaseUrl;
      final rawClient = http.Client();
      final ts = DateTime.now().millisecondsSinceEpoch;
      final u1Email = 'h055f-u1-$ts@example.com';
      final u2Email = 'h055f-u2-$ts@example.com';
      const password = 'TestPassword!123';

      Future<String> registerAndLogin(String email, String name) async {
        final reg = await rawClient.post(
          Uri.parse('$baseUrl/v1/auth/register'),
          headers: {
            'Content-Type': 'application/json',
            'Idempotency-Key': 'reg-$email',
          },
          body: jsonEncode({
            'email': email,
            'password': password,
            'displayName': name,
          }),
        );
        expect(reg.statusCode, anyOf(200, 201), reason: 'register failed: ${reg.body}');
        final regBody = jsonDecode(reg.body) as Map<String, dynamic>;
        final token = (regBody['accessToken'] ?? regBody['access_token']) as String?;
        expect(token, isNotNull);
        return token!;
      }

      Future<void> deleteAccountWithToken(String token) async {
        await rawClient.delete(
          Uri.parse('$baseUrl/v1/users/me'),
          headers: {'Authorization': 'Bearer $token'},
        );
      }

      final u1Token = (await tester.runAsync(
        () => registerAndLogin(u1Email, 'H055F User One'),
      ))!;
      final u2Token = (await tester.runAsync(
        () => registerAndLogin(u2Email, 'H055F User Two'),
      ))!;

      try {
        late HomeStyleGoal hairGoal;
        late int profileVer;
        await tester.runAsync(() async {
          // J15 — Feature flag & release-gating verification
          expect(AppConfig.isProduction, isFalse);
          expect(AppConfig.adaptiveHomeEnabled, isTrue);

          // Authenticate as User 1 into the actual Flutter AuthSession
          await AuthSession.saveSession(u1Token);
          LocalStorage.displayName = 'H055F User One';
        });

        final wardrobeRepo = WardrobeRepositoryImpl();
        final profileRepo = UserProfileRepositoryImpl();
        final spClient = StyleProgressClient();
        final spPort = AdaptiveHomeStyleProgressPort(
          currentEpoch: () => AuthSession.authVersion.value,
          isAuthenticated: () => AuthSession.isAuthenticated,
        );
        final chPort = AdaptiveHomeChallengesAndOutcomesPort(
          client: spClient,
          currentAuthEpoch: () => AuthSession.authVersion.value,
          isAuthenticated: () => AuthSession.isAuthenticated,
        );

        Future<void> mountHome({double width = 390, double textScale = 1.0}) async {
          await tester.binding.setSurfaceSize(Size(width, 844));
          await tester.pumpWidget(
            MaterialApp(
              theme: FansivibeTheme.lightTheme,
              builder: (context, child) => MediaQuery(
                data: MediaQuery.of(context).copyWith(
                  textScaler: TextScaler.linear(textScale),
                ),
                child: child!,
              ),
              home: buildHomeFoundation(
                wardrobeRepo,
                userProfileRepository: profileRepo,
              ),
            ),
          );
          await tester.pump();
          await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 250)));
          await tester.pump();
        }

        // J01 — New customer: honest empty Home & Style Progress
        await mountHome();
        expect(find.byType(HomeFoundationScreen), findsOneWidget);
        await tester.runAsync(() async {
        final emptyUnified = await spPort.loadUnifiedProgress(
          epoch: AuthSession.authVersion.value,
        );
        expect(emptyUnified.dataStatus, 'empty');
        expect(emptyUnified.measures.activeGoals, 0);
        expect(emptyUnified.measures.activeRoutines, 0);
        expect(emptyUnified.milestones.where((m) => m.qualified), isEmpty);

        // J08 — UTC fallback timezone must be honestly flagged
        expect(emptyUnified.weeklyReview, isNotNull);
        expect(emptyUnified.weeklyReview!.reviewTimezone, 'UTC');
        expect(emptyUnified.weeklyReview!.timezoneIsFallback, isTrue);
        expect(
          emptyUnified.weeklyReview!.limitations.any((l) => l.contains('UTC as a fallback')),
          isTrue,
        );

        // J02 & J03 — Returning customer + Hairstyle goal + prep task + undo + action + outcome
        final initProgress = await spPort.loadProgress(
          epoch: AuthSession.authVersion.value,
        );
        final createdGoalRes = await spPort.createGoal(
          epoch: AuthSession.authVersion.value,
          expectedVersion: initProgress.profileVersion!,
          category: 'hair',
          desiredOutcome: 'Grow textured crop cleanly',
          priority: HomeGoalPriority.high,
          idempotencyKey: 'e2e-j03-goal-$ts',
        );
        expect(createdGoalRes.ok, isTrue, reason: createdGoalRes.errorMessage);
        hairGoal = createdGoalRes.value!;
        profileVer = createdGoalRes.profileVersion!;

        final withTask = await spPort.createTask(
          epoch: AuthSession.authVersion.value,
          goalId: hairGoal.goalId,
          title: 'Book consultation with barber',
          idempotencyKey: 'e2e-j03-task-$ts',
        );
        expect(withTask.ok, isTrue, reason: withTask.errorMessage);
        final task = withTask.value!.task;

        // Complete and undo task
        final taskDone = await spPort.updateTask(
          epoch: AuthSession.authVersion.value,
          taskId: task.taskId,
          expectedVersion: task.version,
          isCompleted: true,
        );
        expect(taskDone.value!.task.isCompleted, isTrue);

        final taskUndone = await spPort.updateTask(
          epoch: AuthSession.authVersion.value,
          taskId: task.taskId,
          expectedVersion: taskDone.value!.task.version,
          isCompleted: false,
        );
        expect(taskUndone.value!.task.isCompleted, isFalse);

        final taskReDone = await spPort.updateTask(
          epoch: AuthSession.authVersion.value,
          taskId: task.taskId,
          expectedVersion: taskUndone.value!.task.version,
          isCompleted: true,
        );
        expect(taskReDone.value!.task.isCompleted, isTrue);

        // Remount fresh HomeFoundationScreen (J02 returning session)
        });
        await tester.pumpWidget(const SizedBox.shrink());
        await mountHome();
        await tester.runAsync(() async {
        final reloaded = await spPort.loadProgress(epoch: AuthSession.authVersion.value);
        expect(reloaded.goals.any((g) => g.goalId == hairGoal.goalId), isTrue);

        // J11 — Network / idempotent retry safety (same idempotencyKey returns same goal, no duplicate)
        final retriedGoal = await spPort.createGoal(
          epoch: AuthSession.authVersion.value,
          expectedVersion: profileVer,
          category: 'hair',
          desiredOutcome: 'Grow textured crop cleanly',
          priority: HomeGoalPriority.high,
          idempotencyKey: 'e2e-j03-goal-$ts',
        );
        expect(retriedGoal.ok, isTrue);
        expect(retriedGoal.value!.goalId, hairGoal.goalId);

        // Report real-world action + outcome (J03)
        final todayStr = DateTime.now().toUtc().toIso8601String().split('T').first;
        final reportedAction = await chPort.reportAction(
          epoch: AuthSession.authVersion.value,
          actionType: HomeActionType.receivedHaircut,
          title: 'Got textured crop cut',
          goalId: hairGoal.goalId,
          datePrecision: HomeActionDatePrecision.exact,
          occurredOn: todayStr,
          idempotencyKey: 'e2e-j03-act-$ts',
        );
        expect(reportedAction.ok, isTrue, reason: reportedAction.errorMessage);

        final reportedOutcome = await chPort.reportOutcome(
          epoch: AuthSession.authVersion.value,
          actionId: reportedAction.value!.actionId,
          outcome: HomeOutcomeChoice.satisfied,
          feedbackNote: 'Clean taper and easy styling',
          idempotencyKey: 'e2e-j03-out-$ts',
        );
        expect(reportedOutcome.ok, isTrue);
        expect(reportedOutcome.value!.outcome?.outcome, HomeOutcomeChoice.satisfied);

        // J04 — Style challenge with real wardrobe item
        final wardrobeRes = await rawClient.post(
          Uri.parse('$baseUrl/v1/wardrobe/items'),
          headers: {
            'Authorization': 'Bearer $u1Token',
            'Content-Type': 'application/json',
          },
          body: jsonEncode({
            'name': 'Navy Wool Blazer',
            'category': 'outerwear',
            'color': 'navy',
          }),
        );
        expect(wardrobeRes.statusCode, anyOf(200, 201), reason: wardrobeRes.body);
        final wardrobeItem = jsonDecode(wardrobeRes.body) as Map<String, dynamic>;
        final wardrobeItemId = wardrobeItem['id'] as String;

        final challengesOverview = await chPort.loadChallenges(
          epoch: AuthSession.authVersion.value,
        );
        final eligibleWardrobeCh = challengesOverview.eligibleSuggestions.firstWhere(
          (c) => c.eligible && c.requiredResources.contains('wardrobe_item'),
        );
        final acceptedCh = await chPort.acceptOrDismissChallenge(
          epoch: AuthSession.authVersion.value,
          challengeKey: eligibleWardrobeCh.challengeKey,
          action: 'accept',
          explicitlyAccepted: true,
          linkedResourceId: wardrobeItemId,
          linkedResourceType: 'wardrobe_item',
          idempotencyKey: 'e2e-j04-ch-$ts',
        );
        expect(acceptedCh.ok, isTrue, reason: acceptedCh.errorMessage);
        var currentCh = acceptedCh.value!;
        for (final step in currentCh.activities) {
          final stepRes = await chPort.updateChallenge(
            epoch: AuthSession.authVersion.value,
            challengeId: currentCh.challengeId,
            expectedVersion: currentCh.version,
            stepId: step.stepId,
            stepCompleted: true,
            evidenceConfirmed: true,
          );
          currentCh = stepRes.value!;
        }
        final completedCh = await chPort.updateChallenge(
          epoch: AuthSession.authVersion.value,
          challengeId: currentCh.challengeId,
          expectedVersion: currentCh.version,
          action: 'complete',
          evidenceConfirmed: true,
        );
        expect(completedCh.value!.status, HomeChallengeStatus.completed);

        // J05 — Routine lifecycle (create, check-in, undo, re-check-in, pause, resume)
        final routineRes = await spPort.createRoutine(
          epoch: AuthSession.authVersion.value,
          title: 'Weekly beard & neckline trim',
          domain: 'beard',
          scheduleKind: HomeScheduleKind.customWeekdays,
          weekdays: [DateTime.now().toUtc().weekday],
          timezone: 'UTC',
          goalId: hairGoal.goalId,
          idempotencyKey: 'e2e-j05-rt-$ts',
        );
        expect(routineRes.ok, isTrue, reason: routineRes.errorMessage);
        final routineId = routineRes.value!.routineId;
        var routineVer = routineRes.value!.version;

        final checkinRes = await spPort.recordCheckIn(
          epoch: AuthSession.authVersion.value,
          routineId: routineId,
          scheduledDate: todayStr,
          action: 'complete',
          idempotencyKey: 'e2e-j05-ci-$ts',
        );
        expect(checkinRes.ok, isTrue, reason: checkinRes.errorMessage);

        final undoCiRes = await spPort.recordCheckIn(
          epoch: AuthSession.authVersion.value,
          routineId: routineId,
          scheduledDate: todayStr,
          action: 'undo',
          idempotencyKey: 'e2e-j05-undo-$ts',
        );
        expect(undoCiRes.ok, isTrue);

        final reCheckinRes = await spPort.recordCheckIn(
          epoch: AuthSession.authVersion.value,
          routineId: routineId,
          scheduledDate: todayStr,
          action: 'complete',
          idempotencyKey: 'e2e-j05-ci2-$ts',
        );
        expect(reCheckinRes.ok, isTrue);

        final pauseRes = await spPort.updateRoutine(
          epoch: AuthSession.authVersion.value,
          routineId: routineId,
          expectedVersion: routineVer,
          lifecycleState: HomeRoutineLifecycle.paused,
        );
        expect(pauseRes.ok, isTrue, reason: pauseRes.errorMessage);
        routineVer = pauseRes.value!.version;

        final resumeRes = await spPort.updateRoutine(
          epoch: AuthSession.authVersion.value,
          routineId: routineId,
          expectedVersion: routineVer,
          lifecycleState: HomeRoutineLifecycle.active,
        );
        expect(resumeRes.ok, isTrue, reason: resumeRes.errorMessage);

        // J06 — Maintenance linked to reported action + action withdrawal
        final action2 = await chPort.reportAction(
          epoch: AuthSession.authVersion.value,
          actionType: HomeActionType.usedNewOutfitCombo,
          title: 'Tested navy blazer look',
          datePrecision: HomeActionDatePrecision.unknown,
          idempotencyKey: 'e2e-j06-act-$ts',
        );
        expect(action2.ok, isTrue);
        final maintRes = await spPort.createRoutine(
          epoch: AuthSession.authVersion.value,
          title: 'Brush & steam navy blazer',
          domain: 'wardrobe',
          scheduleKind: HomeScheduleKind.customWeekdays,
          weekdays: [1, 4],
          timezone: 'UTC',
          linkedResourceId: action2.value!.actionId,
          linkedResourceType: 'reported_action',
          idempotencyKey: 'e2e-j06-rt-$ts',
        );
        expect(maintRes.ok, isTrue, reason: maintRes.errorMessage);

        // Withdraw supporting action -> maintenance routine survives with linkedResourceStatus == withdrawn
        final withdrawnAct = await chPort.correctOrWithdrawAction(
          epoch: AuthSession.authVersion.value,
          actionId: action2.value!.actionId,
          expectedVersion: action2.value!.version,
          operation: 'withdraw',
          correctionReason: 'Logged by mistake',
        );
        expect(withdrawnAct.value!.lifecycleState, 'withdrawn');

        final listRoutinesRes = await spClient.listRoutines();
        expect(listRoutinesRes.status, 200);
        final maintList = (listRoutinesRes.body!['routines'] as List)
            .cast<Map<String, dynamic>>();
        final linkedMaint = maintList.firstWhere(
          (r) => r['linkedResourceId'] == action2.value!.actionId,
        );
        expect(linkedMaint['linkedResourceStatus'], 'withdrawn');

        // J07 — Outcome adjustment (unsatisfied -> optional next-action, no auto-learning)
        final action3 = await chPort.reportAction(
          epoch: AuthSession.authVersion.value,
          actionType: HomeActionType.triedGroomingChange,
          title: 'Tried matte clay',
          datePrecision: HomeActionDatePrecision.unknown,
          idempotencyKey: 'e2e-j07-act-$ts',
        );
        final outcome3 = await chPort.reportOutcome(
          epoch: AuthSession.authVersion.value,
          actionId: action3.value!.actionId,
          outcome: HomeOutcomeChoice.unsatisfied,
          idempotencyKey: 'e2e-j07-out-$ts',
        );
        expect(outcome3.value!.nextAction, isNotNull);

        // J10 — Multiple goals + priority + explicit intention priority
        final goal2Res = await spPort.createGoal(
          epoch: AuthSession.authVersion.value,
          expectedVersion: profileVer,
          category: 'wardrobe',
          desiredOutcome: 'Build smart-casual capsule',
          priority: HomeGoalPriority.medium,
          idempotencyKey: 'e2e-j10-goal-$ts',
        );
        expect(goal2Res.ok, isTrue);

        final unifiedWithIntention = await spPort.loadUnifiedProgress(
          epoch: AuthSession.authVersion.value,
          explicitIntention: 'Find a breathable summer blazer',
        );
        expect(unifiedWithIntention.nextActions.first.priorityTier, 1);
        expect(unifiedWithIntention.nextActions.first.kind, 'continue_explicit_intention');

        // J08 & J09 — Weekly review & milestones reconciliation
        final qualifiedIds = unifiedWithIntention.milestones
            .where((m) => m.qualified)
            .map((m) => m.milestoneId)
            .toSet();
        expect(qualifiedIds, containsAll([
          'first_explicit_goal',
          'first_fully_prepared_goal',
          'first_reported_action',
          'first_voluntary_reflection',
          'first_completed_challenge',
        ]));

        final prevWeek = await spPort.loadWeeklyReview(
          epoch: AuthSession.authVersion.value,
          weekOffset: 1,
        );
        expect(prevWeek!.isCurrentWeek, isFalse);
        expect(prevWeek.isIncompleteWeek, isFalse);

        // J13 — Learning opt-out preserves explicit Style Progress
        final curProf = await profileRepo.fetchProfile();
        final optOutRes = await rawClient.patch(
          Uri.parse('$baseUrl/v1/users/me'),
          headers: {
            'Authorization': 'Bearer $u1Token',
            'Content-Type': 'application/json',
          },
          body: jsonEncode({
            'expectedVersion': curProf!.version,
            'learningEnabled': false,
          }),
        );
        expect(optOutRes.statusCode, 200);
        final afterOptOut = await spPort.loadUnifiedProgress(
          epoch: AuthSession.authVersion.value,
        );
        expect(afterOptOut.measures.activeGoals, 2);

        // J12 — Account isolation & cross-owner 404
        final crossOwnerRes = await rawClient.patch(
          Uri.parse('$baseUrl/v1/style-progress/routines/$routineId'),
          headers: {
            'Authorization': 'Bearer $u2Token',
            'Content-Type': 'application/json',
          },
          body: jsonEncode({'expectedVersion': 1, 'lifecycleState': 'paused'}),
        );
        expect(crossOwnerRes.statusCode, 404);

        await AuthSession.saveSession(u2Token);
        final u2Unified = await spPort.loadUnifiedProgress(
          epoch: AuthSession.authVersion.value,
        );
        expect(u2Unified.measures.activeGoals, 0);

        // J14 — Account deletion (disposable synthetic account u2)
        final delU2 = await rawClient.delete(
          Uri.parse('$baseUrl/v1/users/me'),
          headers: {'Authorization': 'Bearer $u2Token'},
        );
        expect(delU2.statusCode, anyOf(200, 204));
        await AuthSession.clearSession();
        expect(AuthSession.isAuthenticated, isFalse);

        // Action correction over external HTTP
        await AuthSession.saveSession(u1Token);
        final u1Actions = await chPort.loadActions(
          epoch: AuthSession.authVersion.value,
        );
        final activeAct = u1Actions.actions.firstWhere((a) => !a.isWithdrawn);
        final correctedAct = await chPort.correctOrWithdrawAction(
          epoch: AuthSession.authVersion.value,
          actionId: activeAct.actionId,
          expectedVersion: activeAct.version,
          operation: 'correct',
          title: '${activeAct.title} (verified)',
          datePrecision: 'exact',
          occurredOn: DateTime.now().toUtc().toIso8601String().split('T').first,
          correctionReason: 'Updated title and exact date',
        );
        expect(correctedAct.ok, isTrue);
        expect(correctedAct.value!.title, '${activeAct.title} (verified)');

        // UI & small-viewport + 165% text scaling + Home -> Style Progress -> Return (J17)
        });
        await mountHome(width: 390, textScale: 1.65);
        expect(tester.takeException(), isNull);
        expect(find.byType(HomeFoundationScreen), findsOneWidget);
        await tester.scrollUntilVisible(
          find.text('Style Progress'),
          200,
          scrollable: find.byType(Scrollable).first,
        );
        await tester.drag(find.byType(Scrollable).first, const Offset(0, -150));
        await tester.pumpAndSettle();
        await tester.tap(find.byIcon(Icons.chevron_right).first);
        await tester.pumpAndSettle();
        expect(find.byType(HomeProgressWorkspace), findsOneWidget);
        await tester.tap(find.widgetWithText(ChoiceChip, 'Goals'));
        await tester.pumpAndSettle();
        await tester.tap(find.widgetWithText(ChoiceChip, 'Habits'));
        await tester.pumpAndSettle();
        await tester.tap(find.widgetWithText(ChoiceChip, 'Journey'));
        await tester.pumpAndSettle();
        await tester.pageBack();
        await tester.pumpAndSettle();
        expect(find.byType(HomeFoundationScreen), findsOneWidget);

        // J16 — Guest sees honest unavailable/private-state boundary
        await tester.runAsync(() => AuthSession.clearSession());
        await mountHome(width: 320, textScale: 1.65);
        expect(tester.takeException(), isNull);
        expect(find.byType(HomeFoundationScreen), findsOneWidget);
        await tester.pumpWidget(const SizedBox.shrink());
        await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 150)),
        );
        await tester.pump(const Duration(seconds: 16));
      } finally {
        await tester.runAsync(() async {
          await AuthSession.clearSession();
          await deleteAccountWithToken(u1Token);
          await deleteAccountWithToken(u2Token);
          rawClient.close();
        });
        debugDefaultTargetPlatformOverride = previousPlatform;
      }
    },
    skip: !_liveHttp,
  );
}
