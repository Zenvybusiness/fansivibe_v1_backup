import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../tool/home2_prototype/home.dart';
import '../tool/home2_prototype/model.dart';
import '../tool/home2_prototype/progress_data.dart';
import '../tool/home2_prototype/workspace.dart';

void main() {
  test(
    'roadmap creation, edit, duplicate guard, priority, pause and cancellation',
    () {
      final model = HomeModel();
      addTearDown(model.dispose);
      expect(model.goals, isEmpty);
      final hair = model.createGoal('Plan a cut', Topic.hair);
      expect(model.createGoal(' Plan a cut ', Topic.hair), same(hair));
      final outfit = model.createGoal('Plan for work', Topic.outfit);
      expect(model.primaryGoal, outfit);
      model.prioritize(hair);
      expect(model.primaryGoal, hair);
      expect(model.editGoal(hair, 'Shorter sides'), isTrue);
      expect(model.hero.title, 'Shorter sides');
      model.pause(hair);
      expect(model.primaryGoal, outfit);
      model.pause(hair);
      expect(model.primaryGoal, hair);
      model.cancel(hair);
      expect(model.primaryGoal, outfit);
      expect(model.editGoal(hair, 'Restore'), isFalse);
      expect(
        model.journey.where((item) => item.kind == ProgressKind.goal),
        hasLength(2),
      );
    },
  );

  test('preparation, undo and reports stay separate and update the hero', () {
    final model = HomeModel();
    addTearDown(model.dispose);
    final goal = model.createGoal('Plan a cut', Topic.hair);
    model.select(goal, 'Short crop');
    model.select(goal, 'Short crop');
    model.addTask(goal, 'Pack reference photo');
    for (var index = 0; index < goal.tasks.length; index++) {
      model.toggleTask(goal, index);
    }
    expect(model.milestones, contains('First preparation plan completed'));
    expect(model.hero.description, contains('Preparation is complete'));
    model.toggleTask(goal, 0);
    expect(
      model.milestones,
      isNot(contains('First preparation plan completed')),
    );
    expect(model.weeklyReview().count(ProgressKind.task), 3);
    model.report(goal, 'No action yet', outcome: true);
    expect(goal.outcome, isNull);
    model.report(goal, 'Haircut reported');
    model.report(goal, 'Updated report');
    expect(model.hero.cta, 'Review goal');
    model.report(goal, 'Happy with the cut', outcome: true);
    model.report(goal, 'Prefer a longer fringe next time', outcome: true);
    expect(model.weeklyReview().count(ProgressKind.action), 1);
    expect(model.weeklyReview().count(ProgressKind.outcome), 1);
    expect(model.weeklyReview().count(ProgressKind.decision), 1);
    model.complete(goal);
    expect(model.primaryGoal, isNull);
    expect(model.hero.label, 'FOLLOW-UP');
  });

  test(
    'calendar schedule preserves history through rest days, edits and pause',
    () {
      var now = DateTime(2026, 12, 14, 23, 55);
      final model = HomeModel(clock: () => now);
      addTearDown(model.dispose);
      final routine = model.createRoutine('Care routine', {1, 3, 5});
      model.checkIn(routine, now);
      now = DateTime(2026, 12, 15);
      model.checkIn(routine, now);
      expect(routine.checkIns, hasLength(1));
      expect(routine.streaks(now).current, 1);
      now = DateTime(2026, 12, 16);
      model.checkIn(routine, now);
      model.changeSchedule(routine, {5});
      expect(routine.checkIns, hasLength(2));
      expect(routine.eligible(DateTime(2026, 12, 16)), isTrue);
      now = DateTime(2026, 12, 18);
      model.pauseRoutine(routine);
      model.checkIn(routine, now);
      expect(routine.streaks(now), (current: 2, longest: 2));
      now = DateTime(2026, 12, 21);
      model.pauseRoutine(routine);
      now = DateTime(2026, 12, 26);
      expect(routine.streaks(now), (current: 0, longest: 2));
      model.checkIn(routine, DateTime(2026, 12, 25));
      expect(routine.streaks(now), (current: 3, longest: 3));
      expect(model.weeklyReview().checkIns, 1);
      expect(model.weeklyReview(1).checkIns, 2);
    },
  );

  test('maintenance routine uses a chosen resource and clears with owner', () {
    final model = HomeModel()..load(Scenario.wardrobe);
    addTearDown(model.dispose);
    final item = model.wardrobe.first;
    final plan = model.createRoutine('Clothing care', {
      model.today.weekday,
    }, resource: item);
    expect(plan.resource, item);
    model.checkIn(plan, model.today);
    expect(model.timeline.single.kind, ProgressKind.checkIn);
    expect(model.milestones, contains('First scheduled routine completed'));
    model.load(Scenario.account);
    model.checkIn(plan, model.today);
    expect(model.routines, isEmpty);
    expect(model.timeline, isEmpty);
    expect(model.milestones, isEmpty);
  });

  test(
    'challenges require evidence, explicit acceptance and reversible criteria',
    () {
      final model = HomeModel();
      addTearDown(model.dispose);
      expect(model.acceptChallenge('shirt'), isFalse);
      expect(model.acceptChallenge('hair'), isFalse);
      model.confirm(Topic.hair);
      expect(model.acceptChallenge('hair'), isTrue);
      expect(model.acceptChallenge('hair'), isFalse);
      final challenge = model.challenges.single;
      model.toggleChallenge(challenge, 0);
      expect(challenge.complete, isFalse);
      model.toggleChallenge(challenge, 1);
      expect(challenge.complete, isTrue);
      expect(model.weeklyReview().count(ProgressKind.challenge), 1);
      model.toggleChallenge(challenge, 0);
      expect(model.weeklyReview().count(ProgressKind.challenge), 0);
      model.load(Scenario.wardrobe);
      expect(
        model.offers.map((item) => item.id),
        containsAll(['shirt', 'organize', 'colour']),
      );
      expect(model.challenges, isEmpty);
    },
  );

  test(
    'weekly review honors local calendar boundaries and factual corrections',
    () {
      var now = DateTime(
        2026,
        12,
        13,
        23,
        57,
      ); // Sunday in the injected local clock
      final model = HomeModel(clock: () => now);
      addTearDown(model.dispose);
      final goal = model.createGoal('Try a look', Topic.explore);
      model.select(goal, 'Look A');
      now = DateTime(2026, 12, 14, 0, 1);
      model.select(goal, 'Look B');
      model.toggleTask(goal, 0);
      expect(model.weeklyReview().count(ProgressKind.decision), 0);
      expect(model.weeklyReview().count(ProgressKind.task), 1);
      expect(model.weeklyReview(1).count(ProgressKind.decision), 1);
      expect(model.weeklyReview(2).entries, isEmpty);
      expect(model.timeline.last.detail, 'Look B');
    },
  );

  testWidgets('workspace opens from the compact indicator with four sections', (
    tester,
  ) async {
    final model = HomeModel()..load(Scenario.goals);
    addTearDown(model.dispose);
    await tester.pumpWidget(MaterialApp(home: HomePreview(model: model)));
    await tester.tap(find.byKey(const ValueKey('home-progress-indicator')));
    await tester.pumpAndSettle();
    expect(find.text('Weekly Style Review'), findsOneWidget);
    for (final (tab, content) in [
      ('Goals', 'Personal Style Roadmap'),
      ('Habits', 'Habits & maintenance'),
      ('Journey', 'Milestones'),
    ]) {
      await tester.tap(find.text(tab));
      await tester.pumpAndSettle();
      expect(find.text(content), findsOneWidget);
    }
    expect(find.byType(BottomNavigationBar), findsNothing);
  });

  testWidgets('workspace and schedule fit a narrow large-text viewport', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(320, 720));
    tester.platformDispatcher.textScaleFactorTestValue = 1.65;
    addTearDown(() => tester.binding.setSurfaceSize(null));
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    final model = HomeModel()..load(Scenario.wardrobe);
    addTearDown(model.dispose);
    await tester.pumpWidget(MaterialApp(home: StyleWorkspace(model: model)));
    await tester.tap(find.text('Habits'));
    await tester.pumpAndSettle();
    final maintenance = find.text('Plan maintenance');
    await tester.scrollUntilVisible(maintenance.hitTestable(), 160);
    await tester.tap(maintenance);
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'Care for the oxford');
    final daily = find.text('Daily');
    await tester.scrollUntilVisible(
      daily.hitTestable(),
      120,
      scrollable: find
          .descendant(
            of: find.byType(AlertDialog),
            matching: find.byType(Scrollable),
          )
          .first,
    );
    await tester.tap(daily);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save schedule'));
    await tester.pumpAndSettle();
    expect(model.routines.single.resource, model.wardrobe.first);
    expect(model.selectedDays(model.routines.single), hasLength(7));
    expect(tester.takeException(), isNull);
  });
}
