import 'dart:convert';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/practical_constraints_editor.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  testWidgets(
    'legacy maximum, invalid range, currency confirmation, and accepted zero time',
    (tester) async {
      SharedPreferences.setMockInitialValues({});
      LocalStorage.init(prefs: await SharedPreferences.getInstance());
      AuthSession.resetForTest();
      await AuthSession.saveSession('owner-token');
      addTearDown(AuthSession.resetForTest);
      tester.view.physicalSize = const Size(900, 1200);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      var writes = 0;
      final repository = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            final saved = request.method == 'PATCH';
            if (saved) {
              writes++;
              expect(jsonDecode(request.body), {
                'expectedVersion': 7,
                'practicalConstraints': {
                  'minBudget': 0,
                  'appearanceBoundaries': null,
                  'practicalRestrictions': 'Avoid dry cleaning',
                  'maxBudget': 125.5,
                  'budgetCurrency': 'USD',
                  'dailyStylingMinutes': 0,
                  'weeklyMaintenanceMinutes': 75,
                },
              });
            }
            return http.Response(
              jsonEncode({
                'displayName': 'Owner',
                'styleProfile': <String, dynamic>{},
                'version': saved ? 8 : 7,
                'budgetCurrencyOptions': {'USD': 'US dollar'},
                'preferences': {
                  'maxBudget': 125.5,
                  'lifestyle': {'dailyRoutine': 'mixed'},
                  if (!saved) 'appearanceBoundaries': 'Keep natural hair color',
                  if (saved) ...{
                    'minBudget': 0,
                    'appearanceBoundaries': null,
                    'practicalRestrictions': 'Avoid dry cleaning',
                    'budgetCurrency': 'USD',
                    'dailyStylingMinutes': 0,
                    'weeklyMaintenanceMinutes': 75,
                  },
                },
              }),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: PracticalConstraintsEditor(repository: repository),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('125.5'), findsOneWidget);
      await tester.tap(find.text('Unknown currency'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('USD · US dollar').last);
      await tester.pumpAndSettle();
      final minimum = find.byKey(const ValueKey('minBudget'));
      await tester.enterText(minimum, '200');
      await tester.tap(find.text('Save constraints'));
      await tester.pumpAndSettle();
      expect(find.textContaining('Minimum budget must'), findsOneWidget);
      await tester.enterText(minimum, '0');
      expect(find.text('Keep natural hair color'), findsOneWidget);
      await tester.enterText(
        find.byKey(const ValueKey('appearanceBoundaries')),
        '',
      );
      await tester.enterText(
        find.byKey(const ValueKey('practicalRestrictions')),
        ' Avoid dry cleaning ',
      );
      await tester.enterText(
        find.byKey(const ValueKey('dailyStylingMinutes')),
        '0',
      );
      await tester.enterText(
        find.byKey(const ValueKey('weeklyMaintenanceMinutes')),
        '75',
      );
      await tester.tap(find.text('Save constraints'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Cancel'));
      await tester.pumpAndSettle();
      expect(writes, 0);
      await tester.tap(find.text('Save constraints'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Confirm amounts'));
      await tester.pumpAndSettle();
      expect(writes, 1);
      expect(find.text('Practical constraints saved.'), findsOneWidget);
      expect(repository.cachedProfile?.preferences['dailyStylingMinutes'], 0);
      expect(repository.cachedProfile?.preferences['lifestyle'], {
        'dailyRoutine': 'mixed',
      });
    },
  );
}
