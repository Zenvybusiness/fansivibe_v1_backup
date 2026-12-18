import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../tool/home2_prototype.dart';
import '../tool/home2_prototype/model.dart';

Finder _listScroll() => find
    .descendant(of: find.byType(ListView), matching: find.byType(Scrollable))
    .first;

void main() {
  test('every scenario resolves a usable shared hero', () {
    final model = HomeModel();
    addTearDown(model.dispose);
    for (final scenario in Scenario.values) {
      model.load(scenario);
      expect(model.hero.title, isNotEmpty, reason: scenario.label);
    }
    model.load(Scenario.guest);
    expect(model.hero.label, 'THE STYLE EDIT');
    model.load(Scenario.occasion);
    expect(model.hero.label, 'UPCOMING OCCASION');
    model.load(Scenario.completed);
    expect(model.hero.label, 'FOLLOW-UP');
  });

  test('qualified views decay, deduplicate and never confirm preference', () {
    var now = DateTime.utc(2026, 12, 14);
    final model = HomeModel(clock: () => now);
    addTearDown(model.dispose);
    expect(model.record('view', Topic.hair, Activity.view), isTrue);
    expect(model.record('view', Topic.hair, Activity.view), isFalse);
    model.record('impression', Topic.hair, Activity.impression);
    expect(model.interest, isNull);
    model.view(Topic.hair, 'Crop');
    expect(model.interest, Topic.hair);
    expect(model.preferences, isEmpty);
    model.toggleSaved(Topic.hair, 'Crop');
    expect(model.saved, {'Crop'});
    expect(model.goals, isEmpty);
    now = now.add(const Duration(days: 15));
    expect(model.interest, isNull);
    model.load(Scenario.hair);
    model.dismiss(Topic.hair);
    expect(model.interest, isNull);
    model.load(Scenario.disabled);
    model.view(Topic.hair, 'Crop');
    model.setLearning(true);
    expect(model.interest, isNull);
  });

  test('explicit intent and exclusions preserve existing goal history', () {
    final model = HomeModel()..load(Scenario.goals);
    addTearDown(model.dispose);
    final goal = model.goals.first;
    model.toggleTask(goal, 0);
    model.setIntention('Dress for an interview');
    expect(model.focusedTopic, Topic.occasion);
    expect(model.hero.label, 'YOUR INTENTION');
    expect(model.goalFor(goal.id)?.done, {0});
    final receipt = model.open(
      Destination.stylist,
      Topic.occasion,
      goalId: goal.id,
    );
    expect(receipt.intention, 'Dress for an interview');
    expect(receipt.goalId, goal.id);
    model.dismiss(Topic.occasion, exclude: true);
    expect(model.hero.topic, isNot(Topic.occasion));
    model.load(Scenario.stale);
    expect(model.needsUpkeep, isTrue);
    model.answerUpkeep('Low upkeep');
    expect(model.needsUpkeep, isFalse);
  });

  test('progress, schedule and reported outcome are separate', () {
    var today = DateTime.utc(2026, 12, 14); // Monday
    final model = HomeModel(clock: () => today);
    addTearDown(model.dispose);
    final goal = model.createGoal('Plan a haircut', Topic.hair);
    model.select(goal, 'Crop');
    expect(goal.action, isNull);
    model.toggleTask(goal, 0);
    expect(goal.progress, closeTo(1 / 3, .001));
    model.toggleTask(goal, 0);
    expect(goal.progress, 0);
    model.schedule(goal, DateTime.monday);
    model.schedule(goal, DateTime.wednesday);
    model.habit(goal);
    today = today.add(const Duration(days: 2));
    model.habit(goal);
    expect(goal.streak(today), 2);
    model.habit(goal);
    expect(goal.streak(today), 1);
    today = today.add(const Duration(days: 3));
    expect(goal.streak(today), 0);
    model.complete(goal);
    expect(goal.action, isNull);
    model.report(goal, 'Reported haircut');
    model.report(goal, 'Happy with the result', outcome: true);
    expect(goal.outcome, 'Happy with the result');
    expect(goal.progress, 0);
  });

  test(
    'resource failure can retry and a stale refresh cannot cross accounts',
    () async {
      final model = HomeModel()..load(Scenario.offline);
      addTearDown(model.dispose);
      expect(model.resources, LoadState.unavailable);
      await model.refreshResources(
        wait: Future<void>.error(StateError('offline')),
      );
      expect(model.resources, LoadState.unavailable);
      await model.refreshResources(wait: Future<void>.value());
      expect(model.resources, LoadState.ready);
      model.toggleSaved(Topic.hair, 'Private fixture');
      model.addResource();
      final pending = Completer<void>();
      final refresh = model.refreshResources(wait: pending.future);
      expect(model.resources, LoadState.loading);
      model.load(Scenario.account);
      pending.completeError(StateError('old response'));
      await refresh;
      expect(model.resources, LoadState.ready);
      expect(model.saved, isEmpty);
      expect(model.wardrobe, isEmpty);
      expect(model.handoff, isNull);
    },
  );

  testWidgets(
    'Home journey changes actual state through reference and preparation',
    (tester) async {
      final semantics = tester.ensureSemantics();
      await tester.pumpWidget(const HomePreviewApp());
      expect(find.text('Make it yours.'), findsOneWidget);
      expect(find.byTooltip('Notifications'), findsOneWidget);
      await tester.scrollUntilVisible(
        find.text('Find Hairstyle'),
        250,
        scrollable: _listScroll(),
      );
      await tester.tap(find.text('Find Hairstyle'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Textured French crop'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Save reference'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Confirm this interest'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Review Low taper crop'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Choose this reference'));
      await tester.pumpAndSettle();
      expect(find.text('Selected reference · Low taper crop'), findsOneWidget);
      await tester.tap(find.text('Compare hairstyle references'));
      await tester.pumpAndSettle();
      expect(find.text('1 of 3 preparation tasks'), findsOneWidget);
      await tester.scrollUntilVisible(
        find.text('Report action'),
        180,
        scrollable: _listScroll(),
      );
      await tester.tap(find.text('Report action'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField), 'Haircut completed');
      await tester.tap(find.text('Confirm'));
      await tester.pumpAndSettle();
      await tester.scrollUntilVisible(
        find.text('Give outcome feedback'),
        140,
        scrollable: _listScroll(),
      );
      await tester.tap(find.text('Give outcome feedback'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField), 'Happy with the cut');
      await tester.tap(find.text('Confirm'));
      await tester.pumpAndSettle();
      await tester.scrollUntilVisible(
        find.text('Return Home'),
        140,
        scrollable: _listScroll(),
      );
      await tester.tap(find.text('Return Home'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Home'));
      await tester.pumpAndSettle();
      await tester.scrollUntilVisible(
        find.text('PREPARATION'),
        160,
        scrollable: _listScroll(),
      );
      expect(find.text('PREPARATION'), findsOneWidget);
      await tester.scrollUntilVisible(
        find.text('Personal Style Space'),
        200,
        scrollable: _listScroll(),
      );
      expect(find.text('Saved Looks · 1'), findsOneWidget);
      await tester.scrollUntilVisible(
        find.text('Style Progress'),
        140,
        scrollable: _listScroll(),
      );
      expect(find.text('Style Progress'), findsOneWidget);
      semantics.dispose();
    },
  );

  testWidgets('intention gateway hands off exact text without opening a chat', (
    tester,
  ) async {
    await tester.pumpWidget(const HomePreviewApp());
    await tester.enterText(find.byType(TextField), 'Dress for an interview');
    await tester.tap(find.byTooltip('Send intention to AI Stylist'));
    await tester.pumpAndSettle();
    expect(find.text('Simulated AI Stylist handoff'), findsOneWidget);
    expect(find.text('Dress for an interview'), findsOneWidget);
    expect(find.byType(TextField), findsNothing);
  });

  testWidgets('resource counts change after an in-preview wardrobe write', (
    tester,
  ) async {
    await tester.pumpWidget(const HomePreviewApp());
    await tester.tap(find.text('My Looks'));
    await tester.pumpAndSettle();
    expect(find.text('Nothing here yet.'), findsNWidgets(3));
    await tester.tap(find.text('Add sample wardrobe item'));
    await tester.pumpAndSettle();
    expect(find.text('Sample garment 1'), findsOneWidget);
    await tester.pageBack();
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.text('Wardrobe · 1'),
      200,
      scrollable: _listScroll(),
    );
    expect(find.text('Wardrobe · 1'), findsOneWidget);
  });

  for (final width in [320.0, 430.0]) {
    testWidgets('Home fits phone safe areas and large text at width $width', (
      tester,
    ) async {
      await tester.binding.setSurfaceSize(Size(width, 760));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      tester.view.padding = const FakeViewPadding(top: 36, bottom: 24);
      tester.platformDispatcher.textScaleFactorTestValue = 1.65;
      addTearDown(tester.view.resetPadding);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await tester.pumpWidget(const HomePreviewApp());
      await tester.pumpAndSettle();
      expect(find.byTooltip('Profile'), findsOneWidget);
      await tester.scrollUntilVisible(
        find.text('New goal'),
        220,
        scrollable: _listScroll(),
      );
      expect(find.text('New goal'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }
}
