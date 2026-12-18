import 'package:flutter/foundation.dart';

import '../data/today_look_client.dart' show newTodayLookIdempotencyKey;
import '../domain/home_experience.dart';
import '../today_look.dart';

typedef HomePreview = ({
  String title,
  String? image,
  String label,
  String? lookId,
});
typedef HomeWeek = ({String period, int days, int signals});

/// External feature adapters are supplied only by the application composition root.
class HomeDailySources {
  const HomeDailySources({
    required this.today,
    required this.savedId,
    required this.remove,
    required this.changed,
    required this.insight,
    required this.curated,
    required this.trend,
    required this.weeks,
    required this.streak,
  });
  final TodayLookRepository today;
  final Future<String?> Function(TodayLook, int) savedId;
  final Future<bool> Function(String) remove;
  final VoidCallback changed;
  final Future<String?> Function() insight;
  final Future<HomePreview?> Function() curated, trend;
  final Future<List<HomeWeek>?> Function() weeks;
  final Future<int?> Function() streak;
}

class HomeDailyController extends ChangeNotifier {
  HomeDailyController(this.sources, this.customer);
  final HomeDailySources sources;
  final HomeCustomer Function() customer;
  int _generation = 0;
  bool _disposed = false;
  int get generation => _generation;
  TodayLookResult? result;
  bool loading = false;
  String? insight;
  HomePreview? curated, trend;
  List<HomeWeek>? weeks;
  int? streak;
  bool historyLoading = false, historyRequested = false;
  String? savedId, error, _key;
  bool checking = false, saving = false, checked = false;
  bool _valid(int generation, int epoch) =>
      !_disposed &&
      generation == _generation &&
      customer().epoch == epoch &&
      customer().authenticated;

  void clear() {
    _generation++;
    result = null;
    insight = null;
    curated = trend = null;
    weeks = null;
    streak = null;
    savedId = error = _key = null;
    loading = historyRequested = historyLoading = checking = saving = checked =
        false;
    notifyListeners();
  }

  Future<void> refresh() async {
    if (saving) return;
    clear();
    final owner = customer();
    if (!owner.authenticated) return;
    final gen = _generation;
    loading = true;
    notifyListeners();
    Future<void> read<T>(
      Future<T?> Function() get,
      void Function(T?) apply,
    ) async {
      T? value;
      try {
        value = await get();
      } on Exception {
        value = null;
      } on StateError {
        value = null;
      }
      if (!_valid(gen, owner.epoch)) return;
      apply(value);
      notifyListeners();
    }

    await Future.wait([
      read<TodayLookResult>(() => sources.today.getTodayLook(), (v) {
        result = v;
        loading = false;
      }),
      read<String>(sources.insight, (v) => insight = v),
      read<HomePreview>(sources.curated, (v) => curated = v),
      read<HomePreview>(sources.trend, (v) => trend = v),
    ]);
  }

  TodayLook? eligible(HomeCustomerContext? context) {
    final look = result?.look;
    if (look == null ||
        context == null ||
        context.profileAvailability != HomeDependencyAvailability.ready ||
        look.sourceType != 'wardrobe_derived' ||
        look.title.trim().isEmpty ||
        look.title.length > 200 ||
        look.selectedItemIds.isEmpty) {
      return null;
    }
    final ids = look.selectedItemIds.toSet();
    if (ids.length != look.components.length ||
        ids.length != look.selectedItemIds.length ||
        ids.contains('') ||
        !setEquals(ids, look.components.map((p) => p.id).toSet()) ||
        look.wardrobeContext.totalItems < ids.length ||
        look.wardrobeContext.matchingItems < ids.length) {
      return null;
    }
    final limits = context.hardConstraints;
    if (limits.avoidBrands.isNotEmpty || limits.dislikes.isNotEmpty) {
      return null; // No brand evidence in this DTO.
    }
    for (final p in look.components) {
      if ((limits.avoidMaterials.isNotEmpty &&
              (p.material ?? '').trim().isEmpty) ||
          p.category.trim().isEmpty ||
          !const HomeAuthorityResolver()
              .evaluateEligibility(
                context,
                category: p.category,
                material: p.material,
              )
              .eligible) {
        return null;
      }
    }
    return look;
  }

  Future<void> loadHistory() async {
    if (historyLoading || !customer().authenticated) return;
    final gen = _generation, epoch = customer().epoch;
    historyLoading = historyRequested = true;
    notifyListeners();
    await Future.wait([
      () async {
        try {
          final data = await sources.weeks();
          if (_valid(gen, epoch)) weeks = data;
        } catch (_) {
          if (_valid(gen, epoch)) weeks = null;
        }
      }(),
      () async {
        try {
          final data = await sources.streak();
          if (_valid(gen, epoch)) streak = data;
        } catch (_) {
          if (_valid(gen, epoch)) streak = null;
        }
      }(),
    ]);
    if (!_valid(gen, epoch)) return;
    historyLoading = false;
    notifyListeners();
  }

  Future<void> check(TodayLook look) async {
    if (checking ||
        saving ||
        !identical(result?.look, look) ||
        !customer().authenticated) {
      return;
    }
    final gen = _generation, epoch = customer().epoch;
    checking = true;
    checked = false;
    error = null;
    notifyListeners();
    try {
      final id = await sources.savedId(look, epoch);
      if (!_valid(gen, epoch)) return;
      savedId = id;
      checked = true;
    } catch (_) {
      if (!_valid(gen, epoch)) return;
      error = 'Could not verify Saved Looks.';
    }
    checking = false;
    notifyListeners();
  }

  Future<void> toggle(TodayLook look) async {
    if (!checked ||
        saving ||
        !identical(result?.look, look) ||
        !customer().authenticated) {
      return;
    }
    final gen = _generation, epoch = customer().epoch, id = savedId;
    saving = true;
    error = null;
    notifyListeners();
    try {
      if (id == null) {
        final row = await sources.today.saveTodayLook(
          title: look.title,
          snapshot: look.snapshot,
          idempotencyKey: _key ??= newTodayLookIdempotencyKey(),
        );
        if (!_valid(gen, epoch)) return;
        if (row == null || row.id.isEmpty) throw StateError('unconfirmed');
        savedId = row.id;
      } else {
        final removed = await sources.remove(id);
        if (!_valid(gen, epoch)) return;
        if (!removed) throw StateError('unconfirmed');
        savedId = null;
      }
      _key = null;
      sources.changed();
    } catch (_) {
      if (!_valid(gen, epoch)) return;
      error = 'Change not confirmed. Check Saved Looks and retry.';
      checked = false;
    }
    saving = false;
    notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}
