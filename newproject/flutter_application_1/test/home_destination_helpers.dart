import 'package:flutter_test/flutter_test.dart';

Future<void> expandHomeDestination(WidgetTester tester, String title) async {
  final heading = find.text(title);
  await tester.ensureVisible(heading);
  await tester.pumpAndSettle();
  await tester.tap(heading);
  await tester.pumpAndSettle();
}
