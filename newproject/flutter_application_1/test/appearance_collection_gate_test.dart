import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:fansivibe/features/profile/presentation/body_appearance_dialog.dart';

void main() {
  testWidgets('body photo collection is unavailable and manual return remains', (tester) async {
    var picked = false;
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: BodyAppearanceDialog(
      pickPhoto: () async { picked = true; return null; },
    ))));
    final button = find.widgetWithText(TextButton, 'Choose photo');
    expect(tester.widget<TextButton>(button).onPressed, isNull);
    expect(find.text('Return to manual editing'), findsOneWidget);
    expect(picked, isFalse);
  });
}
