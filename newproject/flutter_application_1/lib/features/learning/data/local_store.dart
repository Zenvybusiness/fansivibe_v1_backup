import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/learning/data/models.dart';

/// Persists the on-device user model as a single JSON blob.
///
/// Uses `shared_preferences` — lightweight and available on every device. If
/// storage is unavailable (e.g. headless tests) it degrades to in-memory so
/// the app never crashes; the model just isn't written.
class LocalStore {
  LocalStore();

  static const String _modelKey = 'fansivibe.user_model.v1';
  SharedPreferences? _prefs;
  bool _readFailed = false;

  Future<String?> readRaw() async {
    try {
      final prefs = _prefs = await SharedPreferences.getInstance();
      final value = prefs.getString(_modelKey);
      _readFailed = false;
      return value;
    } catch (error) {
      _readFailed = true;
      debugPrint('LocalStore read unavailable.');
      return null;
    }
  }

  Future<void> writeRaw(String encoded) async {
    try {
      final prefs = _prefs ??= await SharedPreferences.getInstance();
      await prefs.setString(_modelKey, encoded);
    } catch (error) {
      debugPrint('LocalStore write unavailable.');
    }
  }

  Future<UserModel?> load() async {
    final raw = await readRaw();
    if (raw == null || raw.isEmpty) return null;
    try {
      return UserModel.decode(raw);
    } catch (error) {
      _readFailed = true;
      debugPrint('LocalStore decode failed, using defaults.');
      return null;
    }
  }

  /// Writes a model with an observable durability outcome for guest inventory.
  /// Existing best-effort callers continue to use [save].
  Future<void> saveRequired(UserModel model) async {
    if (_readFailed) throw StateError('Local wardrobe could not be read.');
    final prefs = _prefs ??= await SharedPreferences.getInstance();
    final previous = prefs.getString(_modelKey);
    try {
      if (!await prefs.setString(_modelKey, model.encode())) {
        throw StateError('Could not save local wardrobe.');
      }
    } catch (_) {
      // SharedPreferences can update its in-memory cache before a failed
      // platform write. Restore the previous value where storage permits.
      final restored = previous == null
          ? await prefs.remove(_modelKey)
          : await prefs.setString(_modelKey, previous);
      if (!restored) throw StateError('Could not restore local wardrobe.');
      rethrow;
    }
  }

  Future<void> save(UserModel model) => writeRaw(model.encode());
}
