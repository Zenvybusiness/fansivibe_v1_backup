import '../domain/home_experience.dart';

/// Route composition adapts public capability contracts without importing
/// another feature's clients, state or repository implementations here.
class ReadOnlyHomeRepository implements HomeExperienceRepository {
  const ReadOnlyHomeRepository({
    required this.currentCustomer,
    required this.savedLooksTotal,
    required this.hasWardrobeItems,
    this.now = DateTime.now,
  });

  final HomeCustomer Function() currentCustomer;
  final Future<int?> Function() savedLooksTotal;
  final Future<bool> Function() hasWardrobeItems;
  final DateTime Function() now;

  @override
  Future<HomeSummary> read(HomeSource source, HomeCustomer customer) async {
    bool authorized() {
      final current = currentCustomer();
      return customer.authenticated &&
          current.authenticated &&
          current.epoch == customer.epoch;
    }

    if (!authorized()) return const HomeSummary.unavailable();
    switch (source) {
      case HomeSource.savedLooks:
        final total = await savedLooksTotal();
        if (!authorized()) return const HomeSummary.unavailable();
        if (total == null || total < 0) {
          return const HomeSummary.unavailable(retryable: true);
        }
        return total == 0
            ? HomeSummary.empty(now())
            : HomeSummary.ready(now(), count: total);
      case HomeSource.wardrobe:
        final hasItems = await hasWardrobeItems();
        if (!authorized()) return const HomeSummary.unavailable();
        // The public list contract supplies items, not a wardrobe-wide total.
        return hasItems ? HomeSummary.ready(now()) : HomeSummary.empty(now());
      case HomeSource.history:
      case HomeSource.progress:
        return const HomeSummary.unavailable();
    }
  }
}
