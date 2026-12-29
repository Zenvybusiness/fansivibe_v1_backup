import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Local storage for persisting user journey state across app launches.
/// Wraps shared_preferences with typed getters/setters using only supported APIs.
class LocalStorage {
  LocalStorage._();

  static SharedPreferences? _prefs;

  /// Whether LocalStorage has been initialized with a SharedPreferences instance.
  static bool get isInitialized => _prefs != null;

  /// Initialize storage with [prefs] instance (typically in app startup).
  static void init({required SharedPreferences prefs}) {
    _prefs = prefs;
  }

  /// Test-only reset: drops the prefs reference so tests can simulate
  /// a fresh cold start. Production always initializes once in main().
  static void resetForTest() {
    _prefs = null;
  }

  /// ----- Onboarding & Session -----

  static bool get onboardingComplete =>
      _prefs?.get('onboarding_complete') == true;
  static set onboardingComplete(bool value) {
    _prefs?.setBool('onboarding_complete', value);
  }

  static String? get displayName => _prefs?.getString('display_name');
  static set displayName(String? value) {
    if (_prefs == null) return;
    if (value != null) {
      _prefs!.setString('display_name', value);
    } else {
      _prefs!.remove('display_name');
    }
  }

  /// Notifies listeners whenever the stored vibe preference changes.
  static final ValueNotifier<int> vibeVersion = ValueNotifier<int>(0);

  static String? get vibe => _prefs?.getString('vibe');
  static set vibe(String? value) {
    if (_prefs == null) return;
    final previous = _prefs!.getString('vibe');
    if (value != null) {
      _prefs!.setString('vibe', value);
    } else {
      _prefs!.remove('vibe');
    }
    if (previous != value) {
      vibeVersion.value++;
    }
  }

  static bool get savedLocally => _prefs?.get('saved_locally') == true;
  static set savedLocally(bool value) {
    _prefs?.setBool('saved_locally', value);
  }

  /// Missing flags are a fresh install; values of the wrong type fail closed.
  static bool get onboardingEntryStateIsValid {
    final prefs = _prefs;
    if (prefs == null) return false;
    final complete = prefs.get('onboarding_complete');
    final guest = prefs.get('saved_locally');
    return (complete == null || complete is bool) &&
        (guest == null || guest is bool);
  }

  static const _onboardingJourneyKey = 'onboarding_v2_journey_v1';

  /// Versioned guest-only onboarding checkpoint. The journey model owns its
  /// JSON allowlist and validation; this layer stores only the encoded value.
  static String? get onboardingJourneyCheckpoint {
    final value = _prefs?.get(_onboardingJourneyKey);
    if (value != null && value is! String) {
      _prefs?.remove(_onboardingJourneyKey);
      return null;
    }
    return value is String ? value : null;
  }

  static set onboardingJourneyCheckpoint(String? value) {
    if (_prefs == null) return;
    if (value == null) {
      _prefs!.remove(_onboardingJourneyKey);
    } else {
      _prefs!.setString(_onboardingJourneyKey, value);
    }
  }

  /// Onboarding milestone flag: true once the guest photo-capture path was
  /// taken (set on "Continue without account"). This is not proof of a
  /// cached analysis; the pending ephemeral slot is. Renamed from
  /// analysisCached (C-08 cleanup). Persisted key remains 'analysis_cached'
  /// for compatibility with existing stored user state.
  static bool get onboardingPhotoCaptured =>
      _prefs?.getBool('analysis_cached') ?? false;
  static set onboardingPhotoCaptured(bool value) {
    _prefs?.setBool('analysis_cached', value);
  }

  static bool get hasSavedWardrobeItem =>
      _prefs?.getBool('has_saved_wardrobe_item') ?? false;
  static set hasSavedWardrobeItem(bool value) {
    _prefs?.setBool('has_saved_wardrobe_item', value);
  }

  static bool get isReturningUser =>
      _prefs?.getBool('is_returning_user') ?? false;
  static set isReturningUser(bool value) {
    _prefs?.setBool('is_returning_user', value);
  }

  static List<String> get savedLookIds =>
      _prefs?.getStringList('saved_look_ids') ?? [];
  static set savedLookIds(List<String> value) {
    _prefs?.setStringList('saved_look_ids', value);
  }

  /// Catalog favorite flags are scoped to the session that performed the toggle.
  static void clearCatalogFavoriteMirror() {
    final catalogId = RegExp(
      r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$',
    );
    savedLookIds = savedLookIds.where((id) => !catalogId.hasMatch(id)).toList();
  }

  /// ----- Pending Auth Intent (guest → auth conversion) -----
  ///
  /// Single-slot JSON for the one mechanism in `pending_auth_intent.dart`:
  /// the account-gated action a guest attempted before signing in, so
  /// post-auth success can return to its origin. Null-safe like the rest
  /// of this class (reads null without init, writes dropped without
  /// init). No database, no new persistence architecture.
  static String? get pendingAuthIntent =>
      _prefs?.getString('pending_auth_intent');
  static set pendingAuthIntent(String? value) {
    if (_prefs == null) return;
    if (value != null) {
      _prefs!.setString('pending_auth_intent', value);
    } else {
      _prefs!.remove('pending_auth_intent');
    }
  }

  /// ----- Pending Ephemeral Result (guest analysis → save) -----
  ///
  /// Single-slot JSON holding one guest analysis snapshot (feature +
  /// snapshot + savedAt), mirroring the single-slot [pendingAuthIntent]
  /// design (last analysis wins). Written at guest analysis time so a
  /// later Save → sign-in → return can restore the exact result for an
  /// explicit replay. Device-local only; never a server row. Null-safe
  /// like the rest of this class.
  static String? get pendingEphemeralResult =>
      _prefs?.getString('pending_ephemeral_result');
  static set pendingEphemeralResult(String? value) {
    if (_prefs == null) return;
    if (value != null) {
      _prefs!.setString('pending_ephemeral_result', value);
    } else {
      _prefs!.remove('pending_ephemeral_result');
    }
  }

  /// Local wardrobe ids already uploaded by guest-data migration.
  ///
  /// Retry ledger: migration skips these so a retried/duplicate merge
  /// never creates duplicate server rows. Device-local only.
  static List<String> get migratedGuestIds =>
      _prefs?.getStringList('migrated_guest_ids') ?? [];
  static set migratedGuestIds(List<String> value) {
    _prefs?.setStringList('migrated_guest_ids', value);
  }

  /// Preference codes already synced by guest-data migration.
  ///
  /// Same ledger pattern as [migratedGuestIds]: a completed merge must
  /// not re-sync (or re-prompt for) the same codes on the next login.
  /// Device-local only; cleared with the prefs on explicit Discard.
  static List<String> get migratedGuestPrefs =>
      _prefs?.getStringList('migrated_guest_prefs') ?? [];
  static set migratedGuestPrefs(List<String> value) {
    _prefs?.setStringList('migrated_guest_prefs', value);
  }

  /// Published [MediaRef] JSON envelopes keyed by local guest item id.
  ///
  /// Durable recovery ledger: if media upload + completion succeeds but
  /// `WardrobeRepository.createItem` fails, retrying migration reuses the
  /// already-published `MediaRef` instead of creating duplicate uploads.
  static Map<String, Map<String, dynamic>> get migratedGuestMediaRefs {
    final raw = _prefs?.getString('migrated_guest_media_refs');
    if (raw == null || raw.isEmpty) return {};
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! Map<String, dynamic>) return {};
      final result = <String, Map<String, dynamic>>{};
      for (final entry in decoded.entries) {
        if (entry.value is Map<String, dynamic>) {
          result[entry.key] = entry.value as Map<String, dynamic>;
        } else if (entry.value is Map) {
          result[entry.key] = Map<String, dynamic>.from(entry.value as Map);
        }
      }
      return result;
    } catch (_) {
      return {};
    }
  }

  static set migratedGuestMediaRefs(Map<String, Map<String, dynamic>> value) {
    if (_prefs == null) return;
    if (value.isEmpty) {
      _prefs!.remove('migrated_guest_media_refs');
    } else {
      _prefs!.setString('migrated_guest_media_refs', jsonEncode(value));
    }
  }

  /// ----- Capability State -----

  static Map<String, bool> get capabilityState {
    if (_prefs == null) return {};
    final raw = _prefs!.getStringList('capability_state');
    if (raw == null || raw.isEmpty) return {};
    return _decodeCapabilityState(raw);
  }

  static set capabilityState(Map<String, bool> value) {
    if (_prefs == null) return;
    _prefs!.setStringList('capability_state', _encodeCapabilityState(value));
  }

  /// ----- User Profile -----

  static Map<String, dynamic> get userProfile {
    if (_prefs == null) return {};
    final raw = _prefs!.getStringList('user_profile');
    if (raw == null || raw.isEmpty) return {};
    return _decodeStringList(raw);
  }

  static set userProfile(Map<String, dynamic> value) {
    if (_prefs == null) return;
    _prefs!.setStringList('user_profile', _encodeMap(value));
  }

  /// ----- Weather Location -----
  //
  // The dedicated key mirrors the guest city for quick reads; authenticated
  // profiles may only carry `settings['weather_location']` (synced from the
  // backend), so the getter falls back to that stored setting.

  /// Bumped after a successful city save so mounted look surfaces refetch.
  static final ValueNotifier<int> weatherLocationVersion = ValueNotifier(0);

  static void notifyWeatherLocationChanged() {
    weatherLocationVersion.value++;
  }

  static String? get weatherCity {
    final savedSettings = settings;
    if (savedSettings.containsKey('weather_location')) {
      return cityFromWeatherSettings(savedSettings);
    }
    final direct = _prefs?.getString('weather_city')?.trim();
    if (direct != null && direct.isNotEmpty) return direct;
    return cityFromWeatherSettings(savedSettings);
  }

  static String? cityFromWeatherSettings(Map<String, dynamic> settings) {
    final hasCanonicalLocation = settings.containsKey('weather_location');
    final loc = hasCanonicalLocation
        ? settings['weather_location']
        : settings['weatherLocation'] ?? settings['location'];
    if (loc is Map) {
      final city = loc['city'] ?? loc['cityName'] ?? loc['name'];
      if (city != null && city.toString().trim().isNotEmpty) {
        return city.toString().trim();
      }
    }
    if (hasCanonicalLocation && loc is! Map) return null;
    final flat = settings['weatherCity'];
    if (flat is String && flat.trim().isNotEmpty) return flat.trim();
    return null;
  }

  static void clearWeatherContext() {
    weatherCity = null;
    settings = Map<String, dynamic>.from(settings)
      ..removeWhere(
        (key, _) => const {
          'weather_location',
          'weatherLocation',
          'location',
          'weatherCity',
          'city',
          'latitude',
          'longitude',
          'lat',
          'lon',
          'timezone',
        }.contains(key),
      );
  }

  static set weatherCity(String? value) {
    if (_prefs == null) return;
    if (value != null && value.trim().isNotEmpty) {
      _prefs!.setString('weather_city', value.trim());
    } else {
      _prefs!.remove('weather_city');
    }
  }

  /// ----- Application Settings -----

  static Map<String, dynamic> get settings {
    if (_prefs == null) return {};
    final raw = _prefs!.getStringList('app_settings');
    if (raw == null || raw.isEmpty) return {};
    return _decodeStringList(raw);
  }

  static set settings(Map<String, dynamic> value) {
    if (_prefs == null) return;
    _prefs!.setStringList('app_settings', _encodeMap(value));
  }

  /// ----- Helper methods -----

  static List<String> _encodeMap(Map<String, dynamic> map) {
    return map.entries.map((e) => '${e.key}:${_encodeValue(e.value)}').toList();
  }

  static String _encodeValue(dynamic value) {
    if (value is String) return value;
    if (value is int) return value.toString();
    if (value is double) return value.toString();
    if (value is bool) return value.toString();
    if (value is Map || value is List) return jsonEncode(value);
    return value.toString();
  }

  static Map<String, dynamic> _decodeStringList(List<String> list) {
    final result = <String, dynamic>{};
    for (final item in list) {
      final colonIndex = item.indexOf(':');
      if (colonIndex < 0) continue;
      final key = item.substring(0, colonIndex);
      final valueStr = item.substring(colonIndex + 1);
      // Try to parse nested JSON Map or List
      if ((valueStr.startsWith('{') && valueStr.endsWith('}')) ||
          (valueStr.startsWith('[') && valueStr.endsWith(']'))) {
        try {
          result[key] = jsonDecode(valueStr);
          continue;
        } catch (_) {}
      }
      // Try to parse as int
      if (int.tryParse(valueStr) != null) {
        result[key] = int.parse(valueStr);
      }
      // Try to parse as double
      else if (double.tryParse(valueStr) != null) {
        result[key] = double.parse(valueStr);
      }
      // Try to parse as bool
      else if (valueStr.toLowerCase() == 'true') {
        result[key] = true;
      } else if (valueStr.toLowerCase() == 'false') {
        result[key] = false;
      }
      // Keep as string
      else {
        result[key] = valueStr;
      }
    }
    return result;
  }

  static Map<String, bool> _decodeCapabilityState(List<String> raw) {
    final result = <String, bool>{};
    for (final item in raw) {
      final colonIndex = item.indexOf(':');
      if (colonIndex < 0) continue;
      final key = item.substring(0, colonIndex);
      final valueStr = item.substring(colonIndex + 1);
      result[key] = valueStr.toLowerCase() == 'true';
    }
    return result;
  }

  static List<String> _encodeCapabilityState(Map<String, bool> state) {
    return state.entries.map((e) => '${e.key}:${e.value.toString()}').toList();
  }

  /// ----- Auth Session (D-AUTH-1) -----
  ///
  /// Persists the current access token using the project's supported
  /// platform mechanism (shared_preferences). Null-safe: reads are null
  /// without init, writes are dropped without init — callers fall back
  /// to the per-client dart-define token (existing test convention).
  /// Tokens are never logged anywhere (ER-4).
  static String? get authToken => _prefs?.getString('auth_token');
  static set authToken(String? value) {
    if (_prefs == null) return;
    if (value != null) {
      _prefs!.setString('auth_token', value);
    } else {
      _prefs!.remove('auth_token');
    }
  }

  /// Persisted active/recent Virtual Try-On job reference (opaque IDs only,
  /// never person bytes or presigned URLs). Cleared on logout/expiry.
  static String? get activeTryOnJob => _prefs?.getString('active_tryon_job');
  static set activeTryOnJob(String? value) {
    if (_prefs == null) return;
    if (value != null) {
      _prefs!.setString('active_tryon_job', value);
    } else {
      _prefs!.remove('active_tryon_job');
    }
  }

  /// Clear all persisted journey state (for onboarding reset or logout)
  static void clear() {
    _prefs?.clear();
  }
}
