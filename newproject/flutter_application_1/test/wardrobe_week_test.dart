import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_item_notes.dart';
import 'package:fansivibe/features/wardrobe/domain/wardrobe_week.dart';

WearEvent wear(String group, String item, DateTime when) => WearEvent(
  id: '$group-$item',
  wardrobeItemId: item,
  wornAt: when,
  wearGroupId: group,
  createdAt: when,
);

void main() {
  final now = DateTime(2026, 12, 4, 12);
  test('weekly recap counts grouped wears and matching combinations', () {
    final week = WardrobeWeek(
      [
        wear('today', 'shirt', now),
        wear('today', 'trousers', now),
        wear('earlier', 'trousers', DateTime(2026, 11, 28)),
        wear('earlier', 'shirt', DateTime(2026, 11, 28)),
        wear('old', 'jacket', DateTime(2026, 11, 27)),
      ],
      5,
      now,
    );
    expect(week.loggedGroups, 2);
    expect(week.ensembleGroups, 2);
    expect(week.repeatedCombinations, 1);
    expect(week.itemCounts, {'shirt': 2, 'trousers': 2});
    expect(week.recentItemIds, ['shirt', 'trousers']);
    expect(week.partial, isFalse);
  });

  test('empty records and incomplete oldest group remain distinct', () {
    expect(WardrobeWeek([], 0, now).loggedGroups, 0);
    final week = WardrobeWeek([wear('split', 'shirt', now)], 200, now);
    expect(week.partial, isTrue);
    expect(week.repeatedCombinations, 0);
  });

  test(
    'item fit can be corrected and cleared without changing other notes',
    () async {
      SharedPreferences.setMockInitialValues({});
      await WardrobeItemNotes.write('first', 'fit', 'Too tight');
      await WardrobeItemNotes.write('first', 'keep', 'Keep');
      await WardrobeItemNotes.write('first', 'fit', 'Just right');
      expect(await WardrobeItemNotes.read('first', 'fit'), 'Just right');
      expect(await WardrobeItemNotes.read('second', 'fit'), isNull);
      await WardrobeItemNotes.write('first', 'fit', null);
      expect(await WardrobeItemNotes.read('first', 'fit'), isNull);
      expect(await WardrobeItemNotes.read('first', 'keep'), 'Keep');
    },
  );
}
