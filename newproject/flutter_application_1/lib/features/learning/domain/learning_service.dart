import 'dart:async';

import 'package:flutter/foundation.dart';

import 'package:fansivibe/features/learning/data/local_store.dart';
import 'package:fansivibe/features/learning/data/models.dart';
import 'package:fansivibe/features/learning/learning_repository.dart';

/// Starter wardrobe for test/demo environments only (mirrors `WardrobeMockData.items`).
/// In production, users start with an honest empty wardrobe until items are added or loaded.
@visibleForTesting
const List<WardrobeEntry> defaultWardrobe = [
  WardrobeEntry(
    id: '1',
    name: 'Merino Crew Neck',
    category: 'tops',
    color: 'Charcoal',
    material: 'Wool',
    isFavorite: true,
  ),
  WardrobeEntry(
    id: '2',
    name: 'Linen Button-Down',
    category: 'tops',
    color: 'White',
    material: 'Linen',
  ),
  WardrobeEntry(
    id: '3',
    name: 'Cashmere Sweater',
    category: 'tops',
    color: 'Navy',
    material: 'Cashmere',
    isFavorite: true,
  ),
  WardrobeEntry(
    id: '4',
    name: 'Silk Blouse',
    category: 'tops',
    color: 'Blush',
    material: 'Silk',
  ),
  WardrobeEntry(
    id: '5',
    name: 'Oxford Shirt',
    category: 'tops',
    color: 'Light Blue',
    material: 'Cotton',
  ),
  WardrobeEntry(
    id: '6',
    name: 'Graphic Tee',
    category: 'tops',
    color: 'Black',
    material: 'Cotton',
  ),
  WardrobeEntry(
    id: '7',
    name: 'Polo Shirt',
    category: 'tops',
    color: 'Burgundy',
    material: 'Pique Cotton',
  ),
  WardrobeEntry(
    id: '8',
    name: 'Turtleneck',
    category: 'tops',
    color: 'Cream',
    material: 'Merino Wool',
  ),
  WardrobeEntry(
    id: '9',
    name: 'Tapered Trousers',
    category: 'bottoms',
    color: 'Charcoal',
    material: 'Wool',
    isFavorite: true,
  ),
  WardrobeEntry(
    id: '10',
    name: 'Slim Chinos',
    category: 'bottoms',
    color: 'Khaki',
    material: 'Cotton',
  ),
  WardrobeEntry(
    id: '11',
    name: 'Dark Denim Jeans',
    category: 'bottoms',
    color: 'Indigo',
    material: 'Denim',
    isFavorite: true,
  ),
  WardrobeEntry(
    id: '12',
    name: 'Linen Shorts',
    category: 'bottoms',
    color: 'Beige',
    material: 'Linen',
  ),
  WardrobeEntry(
    id: '13',
    name: 'Pleated Trousers',
    category: 'bottoms',
    color: 'Black',
    material: 'Polyester',
  ),
  WardrobeEntry(
    id: '14',
    name: 'Unstructured Blazer',
    category: 'outerwear',
    color: 'Charcoal',
    material: 'Wool Blend',
    isFavorite: true,
  ),
  WardrobeEntry(
    id: '15',
    name: 'Leather Jacket',
    category: 'outerwear',
    color: 'Black',
    material: 'Leather',
    isFavorite: true,
  ),
  WardrobeEntry(
    id: '16',
    name: 'Denim Jacket',
    category: 'outerwear',
    color: 'Light Wash',
    material: 'Denim',
  ),
  WardrobeEntry(
    id: '17',
    name: 'Trench Coat',
    category: 'outerwear',
    color: 'Stone',
    material: 'Cotton',
  ),
  WardrobeEntry(
    id: '18',
    name: 'Leather Chelsea Boots',
    category: 'footwear',
    color: 'Black',
    material: 'Leather',
    isFavorite: true,
  ),
  WardrobeEntry(
    id: '19',
    name: 'White Sneakers',
    category: 'footwear',
    color: 'White',
    material: 'Canvas',
  ),
  WardrobeEntry(
    id: '20',
    name: 'Loafers',
    category: 'footwear',
    color: 'Brown',
    material: 'Suede',
  ),
  WardrobeEntry(
    id: '21',
    name: 'Dress Oxfords',
    category: 'footwear',
    color: 'Tan',
    material: 'Leather',
  ),
  WardrobeEntry(
    id: '22',
    name: 'Leather Belt',
    category: 'accessories',
    color: 'Black',
    material: 'Leather',
    isFavorite: true,
  ),
  WardrobeEntry(
    id: '23',
    name: 'Silk Tie',
    category: 'accessories',
    color: 'Navy',
    material: 'Silk',
  ),
  WardrobeEntry(
    id: '24',
    name: 'Watch',
    category: 'accessories',
    color: 'Silver',
    material: 'Stainless Steel',
    isFavorite: true,
  ),
];

/// The concrete, singleton implementation of [LearningRepository].
///
/// Holds the user model in memory, seeds it with [defaultWardrobe] on first
/// launch, and persists it as JSON via [LocalStore]. Every mutation records a
/// [LearningSignal] so the app visibly "learns" as the user interacts.
class LearningService extends ChangeNotifier implements LearningRepository {
  LearningService._({LocalStore? store}) : _store = store ?? LocalStore();

  @visibleForTesting
  LearningService.forTest({required LocalStore store}) : _store = store;

  static final LearningService instance = LearningService._();

  final LocalStore _store;
  UserModel _model = UserModel(wardrobe: const []);
  bool _loaded = false;

  /// Server sync hooks for preference persistence (STEP 11.8). Null means
  /// local-only mode: the service behaves exactly as before (instant UI +
  /// on-device persistence, no network).
  Future<bool> Function(List<String> occasions)? _pushPreferences;
  Future<List<String>?> Function()? _pullPreferences;

  /// Guards preferredOccasions against stale hydration responses: bumped on
  /// every local preference mutation; hydration only applies when the
  /// generation it captured is still current.
  int _preferenceGeneration = 0;
  bool _discardStoredSignals = false;
  bool _discardStoredProfile = false;
  bool _allowLocalSignals = true;
  bool get allowsLocalBehavior => _allowLocalSignals;

  @override
  List<WardrobeEntry> get wardrobe => List.unmodifiable(_model.wardrobe);

  @override
  FaceProfile? get face => _model.face;

  @override
  String? get styleType => _model.styleType;

  @override
  List<String> get savedLooks => List.unmodifiable(_model.savedLooks);

  @override
  List<String> get preferredOccasions =>
      List.unmodifiable(_model.preferredOccasions);

  @override
  List<LearningSignal> get signals => List.unmodifiable(_model.signals);

  bool get isLoaded => _loaded;

  /// Progressive score: base 60, +1 per wardrobe item (max +20), +2 per saved
  /// look (max +20). So the score rises as the model fills in.
  @override
  int get styleScore {
    final itemPoints = _model.wardrobe.length.clamp(0, 20);
    final lookPoints = (_model.savedLooks.length * 2).clamp(0, 20);
    return 60 + itemPoints + lookPoints;
  }

  @override
  Future<void> load() async {
    if (_loaded) return;
    final persisted = await _store.load();
    if (_loaded) return;
    if (persisted != null) {
      if (_discardStoredProfile) {
        _model = _model.copyWith(
          wardrobe: persisted.wardrobe
              .where((item) => item.isGuestLocal)
              .toList(),
        );
      } else {
        _model = _discardStoredSignals
            ? persisted.copyWith(signals: _model.signals)
            : persisted;
      }
    }
    _loaded = true;
    if (_discardStoredSignals) unawaited(_persist());
    notifyListeners();
    // STEP 11.8: best-effort server hydration on the existing startup path.
    // Fire-and-forget so local UI is never blocked; without an attached sync
    // client (or on network failure) this no-ops and local state stands.
    unawaited(hydratePreferences());
  }

  Future<void>? _writeTail;

  Future<T> _queueWrite<T>(Future<T> Function() write) {
    final previous = _writeTail;
    final result = previous == null
        ? Future<T>.sync(write)
        : previous.then((_) => write());
    late final Future<void> tail;
    tail = result.then<void>((_) {}, onError: (Object _) {}).whenComplete(() {
      if (identical(_writeTail, tail)) _writeTail = null;
    });
    _writeTail = tail;
    return result;
  }

  Future<void> _persist() => _queueWrite(() => _store.save(_model));

  /// Serializes guest inventory writes with existing model persistence.
  /// Publish the change only after storage acknowledges it. Other synchronous
  /// model changes are retained and their queued writes use the latest model.
  Future<T> mutateGuestWardrobe<T>(
    T Function(List<WardrobeEntry>) change, {
    required bool Function() isCurrent,
    LearningSignal? Function(T)? signal,
  }) async {
    if (!_loaded) await load();
    return _queueWrite(() async {
      if (!isCurrent()) throw StateError('Session changed.');
      final previous = _model.wardrobe;
      final entries = List<WardrobeEntry>.of(previous);
      final result = change(entries);
      await _store.saveRequired(_model.copyWith(wardrobe: entries));
      final unchanged =
          _model.wardrobe.length == previous.length &&
          List.generate(
            previous.length,
            (i) => identical(_model.wardrobe[i], previous[i]),
          ).every((same) => same);
      if (!isCurrent() || !unchanged) {
        await _store.saveRequired(_model);
        throw StateError('Wardrobe changed during local save.');
      }
      _model = _model.copyWith(wardrobe: entries);
      final event = _allowLocalSignals ? signal?.call(result) : null;
      if (event != null) {
        _model = _model.copyWith(signals: [..._model.signals, event]);
        _persist();
      }
      notifyListeners();
      return result;
    });
  }

  void _mutate(
    void Function() change, {
    String? signalType,
    String? signalLabel,
  }) {
    change();
    if (signalType != null && _allowLocalSignals) {
      _model = _model.copyWith(
        signals: [
          ..._model.signals,
          LearningSignal(type: signalType, label: signalLabel ?? ''),
        ],
      );
    }
    notifyListeners();
    _persist();
  }

  @override
  void addItem(WardrobeEntry item) {
    _mutate(
      () => _model = _model.copyWith(wardrobe: [..._model.wardrobe, item]),
      signalType: 'item_added',
      signalLabel: '${item.name} (${item.category})',
    );
  }

  void removeItem(String itemId) {
    _mutate(
      () {
        _model = _model.copyWith(
          wardrobe: _model.wardrobe.where((item) => item.id != itemId).toList(),
        );
      },
      signalType: 'item_removed',
      signalLabel: 'item $itemId removed',
    );
  }

  /// Removes device-local wardrobe entries by id (Flow 1B conversion).
  ///
  /// Used for post-merge cleanup of successfully uploaded items and for
  /// explicit Discard. Callers pass only `local-*` ids, so server-owned
  /// rows (backend UUIDs) can never match. No backend call — server rows
  /// are untouched. No signal is recorded: this is bookkeeping for an
  /// explicit user choice, not a wardrobe edit.
  void removeLocalItems(Set<String> ids) {
    if (ids.isEmpty) return;
    _mutate(() {
      _model = _model.copyWith(
        wardrobe: _model.wardrobe
            .where((item) => !ids.contains(item.id))
            .toList(),
      );
    });
  }

  /// Removes all authenticated server-backed wardrobe mirrors while preserving
  /// genuine device-local guest entries (`local-*` and test seeds).
  ///
  /// Called on logout, session expiry, and account switching so one account's
  /// items and cached photos never leak into Guest mode or another session.
  void clearAuthenticatedWardrobeMirrors() {
    final preserved = _model.wardrobe
        .where((item) => item.isGuestLocal)
        .toList();
    if (preserved.length == _model.wardrobe.length) return;
    _mutate(() {
      _model = _model.copyWith(wardrobe: preserved);
    });
  }

  /// Clears locally stored preferred occasions (explicit Discard only).
  ///
  /// The server list is untouched; post-auth screens re-hydrate from it.
  void clearPreferredOccasions() {
    if (_model.preferredOccasions.isEmpty) return;
    _mutate(() {
      _model = _model.copyWith(preferredOccasions: const []);
    });
  }

  void clearAuthenticatedProfileMirrors() {
    _allowLocalSignals = false;
    _discardStoredSignals = true;
    _discardStoredProfile = true;
    _preferenceGeneration++;
    _model = UserModel(wardrobe: _model.wardrobe);
    notifyListeners();
    if (_loaded) {
      unawaited(_persist());
    } else {
      unawaited(load());
    }
  }

  /// Keeps guest observations separate from the account that signs in.
  void clearGuestBehavioralMirrors() {
    _discardStoredSignals = true;
    if (_model.signals.isEmpty) return;
    _model = _model.copyWith(signals: const []);
    notifyListeners();
    if (_loaded) unawaited(_persist());
  }

  /// Clears guest profile/behavioral mirrors on Guest -> Auth sign-in
  /// while preserving [preferredOccasions] and `local-*` wardrobe items
  /// so [handlePostAuthConversion] can offer Merge / Keep / Discard.
  void clearGuestProfileMirrors() {
    _allowLocalSignals = false;
    _discardStoredSignals = true;
    _model = UserModel(
      wardrobe: _model.wardrobe,
      preferredOccasions: _model.preferredOccasions,
    );
    notifyListeners();
    if (_loaded) unawaited(_persist());
  }

  /// Local labels carry no trusted server timestamps and cannot cross a reset.
  void syncBehavioralMirrors({required bool allowLocalSignals}) {
    _allowLocalSignals = allowLocalSignals;
    if (!allowLocalSignals) clearGuestBehavioralMirrors();
  }

  @override
  void updateItem(String itemId, WardrobeEntry item) {
    _mutate(
      () {
        _model = _model.copyWith(
          wardrobe: _model.wardrobe
              .map((existing) => existing.id == itemId ? item : existing)
              .toList(),
        );
      },
      signalType: 'item_updated',
      signalLabel: '${item.name} (${item.category}) updated',
    );
  }

  @override
  void setFace(FaceProfile face) {
    _mutate(
      () => _model = _model.copyWith(face: face),
      signalType: 'analysis_updated',
      signalLabel: 'Face analysis saved',
    );
  }

  /// Mirrors an accepted face profile without recording a learning signal.
  void syncFace(FaceProfile? face) {
    if (_model.face?.faceShape == face?.faceShape &&
        _model.face?.skinTone == face?.skinTone &&
        _model.face?.bodyType == face?.bodyType &&
        _model.face?.hairType == face?.hairType &&
        _model.face?.hairDensity == face?.hairDensity &&
        _model.face?.styleType == face?.styleType) {
      return;
    }
    _mutate(() => _model = _model.copyWith(face: face));
  }

  @override
  void setStyleType(String styleType) {
    _mutate(
      () => _model = _model.copyWith(styleType: styleType),
      signalType: 'style_updated',
      signalLabel: styleType,
    );
  }

  /// Mirrors an accepted profile value without recording a new selection.
  void syncStyleType(String? styleType) {
    final value = styleType ?? '';
    if ((_model.styleType ?? '') == value) return;
    _mutate(() => _model = _model.copyWith(styleType: value));
  }

  @override
  void addSavedLook(String title) {
    if (_model.savedLooks.contains(title)) return;
    _mutate(
      () => _model = _model.copyWith(savedLooks: [..._model.savedLooks, title]),
      signalType: 'look_saved',
      signalLabel: title,
    );
  }

  @override
  void addPreferredOccasion(String occasion) {
    if (_model.preferredOccasions.contains(occasion)) return;
    _mutate(
      () => _model = _model.copyWith(
        preferredOccasions: [..._model.preferredOccasions, occasion],
      ),
      signalType: 'occasion_preferred',
      signalLabel: occasion,
    );
    _preferenceGeneration++;
    // Write-through: push a snapshot; failure never undoes the local
    // mutation and never throws into the UI.
    _pushPreferencesNow(List.of(_model.preferredOccasions));
  }

  /// Replaces the complete local preferredOccasions list (STEP 11.8).
  ///
  /// Used for server hydration: wholesale replace, never merge, values kept
  /// verbatim (dedup preserved, no normalization). Persists locally via the
  /// existing mechanism. Records no learning signal — the values did not
  /// originate from a local user action.
  void replacePreferredOccasions(List<String> occasions) {
    _mutate(
      () => _model = _model.copyWith(
        preferredOccasions: <String>{...occasions}.toList(),
      ),
    );
    _preferenceGeneration++;
  }

  /// Attaches the server preference sync (typically once at startup).
  /// Pass nulls (or nothing) to detach back to local-only mode.
  void attachPreferenceSync({
    Future<bool> Function(List<String> occasions)? push,
    Future<List<String>?> Function()? pull,
  }) {
    _pushPreferences = push;
    _pullPreferences = pull;
  }

  /// Hydrates preferredOccasions from the server (STEP 11.8).
  ///
  /// On success the server list replaces the local list wholesale (`[]`
  /// clears) and is persisted locally. On failure — or when a newer local
  /// mutation landed while the request was in flight (generation guard) —
  /// local state is kept untouched. Never throws. Idempotent.
  Future<void> hydratePreferences() async {
    final pull = _pullPreferences;
    if (pull == null) return;
    final generation = _preferenceGeneration;
    late final List<String>? server;
    try {
      server = await pull();
    } catch (error) {
      debugPrint('Preference hydration failed: $error');
      return;
    }
    if (server == null) return;
    if (generation != _preferenceGeneration) return;
    replacePreferredOccasions(server);
  }

  void _pushPreferencesNow(List<String> snapshot) {
    final push = _pushPreferences;
    if (push == null) return;
    unawaited(() async {
      try {
        await push(snapshot);
      } catch (error) {
        debugPrint('Preference push failed: $error');
      }
    }());
  }

  @override
  void recordSignal(String type, String label) {
    if (!_allowLocalSignals) return;
    _mutate(
      () => _model = _model.copyWith(
        signals: [
          ..._model.signals,
          LearningSignal(type: type, label: label),
        ],
      ),
    );
  }

  /// Resets the singleton to its default seeded state (tests only).
  @visibleForTesting
  void resetForTest() {
    _writeTail = null;
    _model = UserModel(wardrobe: defaultWardrobe);
    _loaded = false;
    _pushPreferences = null;
    _pullPreferences = null;
    _preferenceGeneration = 0;
    _discardStoredSignals = false;
    _discardStoredProfile = false;
    _allowLocalSignals = true;
  }
}
