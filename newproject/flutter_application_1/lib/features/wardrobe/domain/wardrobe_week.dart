import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';

/// Operational counts from confirmed rows in the current local seven-day window.
class WardrobeWeek {
  WardrobeWeek(List<WearEvent> rows, int total, DateTime now) {
    final start = DateTime(now.year, now.month, now.day - 6);
    final end = DateTime(now.year, now.month, now.day + 1);
    final groups = <String, Set<String>>{};
    for (final row in rows) {
      final date = row.wornAt?.toLocal();
      if (date == null || date.isBefore(start) || !date.isBefore(end)) continue;
      if (recentItemIds.length < 3 &&
          !recentItemIds.contains(row.wardrobeItemId)) {
        recentItemIds.add(row.wardrobeItemId);
      }
      if (groups
          .putIfAbsent(row.wearGroupId, () => {})
          .add(row.wardrobeItemId)) {
        itemCounts.update(
          row.wardrobeItemId,
          (count) => count + 1,
          ifAbsent: () => 1,
        );
      }
    }
    final oldest = rows.isEmpty ? null : rows.last.wornAt?.toLocal();
    partial =
        total > rows.length && (oldest == null || !oldest.isBefore(start));
    loggedGroups = groups.length;
    // The oldest group could cross the page boundary.
    if (partial && rows.isNotEmpty) groups.remove(rows.last.wearGroupId);
    final combinations = <String, int>{};
    for (final items in groups.values.where((items) => items.length > 1)) {
      final key = (items.toList()..sort()).join(',');
      combinations.update(key, (count) => count + 1, ifAbsent: () => 1);
      ensembleGroups++;
    }
    repeatedCombinations = combinations.values
        .where((count) => count > 1)
        .length;
  }

  final List<String> recentItemIds = [];
  final Map<String, int> itemCounts = {};
  late final bool partial;
  late final int loggedGroups;
  int ensembleGroups = 0;
  late final int repeatedCombinations;
}
