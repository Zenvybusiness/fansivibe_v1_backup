import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/home/presentation/widgets/daily_planning_actions.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Future<void> tapText(WidgetTester tester, String label) async {
  final target = find.text(label);
  await tester.ensureVisible(target);
  await tester.tap(target);
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('occasion and styling change the recipe only for this sheet', (
    tester,
  ) async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    LocalStorage.init(prefs: prefs);
    addTearDown(LocalStorage.resetForTest);
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(390, 844);
    addTearDown(tester.view.resetDevicePixelRatio);
    addTearDown(tester.view.resetPhysicalSize);
    await tester.pumpWidget(
      const MaterialApp(home: Scaffold(body: DailyPlanningActions())),
    );
    await tapText(tester, 'Where are you heading?');
    expect(find.text('City layers'), findsOneWidget);
    await tapText(tester, 'Office');
    expect(find.text('Soft contrast'), findsOneWidget);
    await tapText(tester, 'Quick & casual');
    expect(find.text('City layers'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Wedding or formal event'),
      -160,
      scrollable: find.byType(Scrollable).last,
    );
    await tapText(tester, 'Wedding or formal event');
    expect(find.text('Courtyard celebration'), findsOneWidget);
    expect(find.textContaining('Ivory trousers'), findsOneWidget);
    Navigator.of(tester.element(find.text('Courtyard celebration'))).pop();
    await tester.pumpAndSettle();

    await tapText(tester, 'Plan tomorrow');
    expect(find.textContaining('Tomorrow ·'), findsOneWidget);
    expect(find.text('City layers'), findsOneWidget);
    expect(find.text('Courtyard celebration'), findsNothing);
    expect(prefs.getKeys(), isEmpty);
    expect(tester.takeException(), isNull);
  });
}
