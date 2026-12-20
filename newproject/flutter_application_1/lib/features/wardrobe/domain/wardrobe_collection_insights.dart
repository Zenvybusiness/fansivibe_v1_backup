import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';

/// Facts derived from the current collection and the authoritative wear summary.
class WardrobeCollectionInsights {
  WardrobeCollectionInsights(
    List<WardrobeItemData> items,
    Map<String, int>? wearCounts,
  ) {
    for (final item in items) {
      categories.update(item.category, (count) => count + 1, ifAbsent: () => 1);
      if (wearCounts != null && (wearCounts[item.id] ?? 0) > 0) {
        ranked.add(item);
      }
    }
    ranked.sort(
      (a, b) => (wearCounts![b.id] ?? 0).compareTo(wearCounts[a.id] ?? 0),
    );
    if (ranked.length > 1) {
      final minimum = wearCounts![ranked.last.id];
      leastRecorded.addAll(
        ranked.where((item) => wearCounts[item.id] == minimum),
      );
    }
  }

  final categories = <String, int>{};
  final ranked = <WardrobeItemData>[];
  final leastRecorded = <WardrobeItemData>[];
}
