import 'package:flutter_test/flutter_test.dart';
import 'package:fansivibe/features/profile/data/privacy_information.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';

void main() {
  test('records retain recorded timestamps and expose missing evidence honestly', () {
    final profile = UserProfile.fromJson({
      'displayName': 'Test', 'styleProfile': <String, dynamic>{}, 'version': 1,
      'preferences': {
        'my_plans': [{'title': 'Work', 'updatedAt': '2026-12-01', 'executions': [
          {'executionId': 'e', 'outcome': {'withdrawnAt': '2026-12-02'}}
        ]}],
      },
    });
    final items = privacyInformation(profile);
    expect(items.any((i) => i.details.contains('2026-12-01')), isTrue);
    expect(items.any((i) => i.details.contains('Withdrawn')), isTrue);
    expect(items.any((i) => i.details.contains('Confidence: unknown')), isTrue);
  });

  test('corrected and withdrawn outcomes are explicitly identified', () {
    final profile = UserProfile.fromJson({
      'displayName': 'Test', 'styleProfile': <String, dynamic>{}, 'version': 1,
      'preferences': {'my_plans': [{'executions': [
        {'outcome': {'correctedAt': '2026-12-01'}},
        {'outcome': {'withdrawnAt': '2026-12-02'}},
      ]}]},
    });
    final items = privacyInformation(profile);
    expect(items.any((i) => i.details.contains('Status: Corrected')), isTrue);
    expect(items.any((i) => i.details.contains('Status: Withdrawn')), isTrue);
  });
}
