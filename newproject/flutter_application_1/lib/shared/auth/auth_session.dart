import 'package:flutter/foundation.dart';
import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/media/presentation/wardrobe_cache_manager.dart';
import 'package:fansivibe/shared/auth/secure_token_storage.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

/// Canonical auth/session mechanism (D-AUTH-1).
///
/// Every authenticated API client resolves its Bearer token through
/// [effectiveToken] instead of inventing its own token handling: the
/// persisted session token wins when present, otherwise the caller
/// supplies its historical dart-define fallback (so logged-out and
/// test behavior is unchanged).
///
/// - [saveSession]/[clearSession] persist through [SecureTokenStorage]
///   (platform secure storage with a `LocalStorage` fallback in tests
///   and on unsupported platforms); tokens are never logged.
/// - [notifyUnauthorized] is invoked by clients on HTTP 401: it clears
///   the dead session and fires [onSessionExpired] once so the app
///   layer can redirect to login. No fake identity is ever produced —
///   without a token there is no user.
class AuthSession {
  AuthSession._();

  /// Set by the app layer (app.dart) to navigate to login on expiry.
  /// Null in tests unless a test sets it.
  static void Function()? onSessionExpired;

  static bool _expiryNotified = false;

  /// Reactivity signal for the existing session state above (not a second
  /// auth boolean — it only counts session transitions). The router
  /// observes it as its `refreshListenable` so guards re-evaluate the
  /// moment a sign-in persists or a logout/expiry clears the session,
  /// instead of stranding screens on stale guest UI.
  static final ValueNotifier<int> authVersion = ValueNotifier<int>(0);

  static void _bump() {
    authVersion.value++;
  }

  /// The persisted session token, or null when signed out.
  static String? get token => SecureTokenStorage.currentToken;

  /// True when a session token is persisted.
  static bool get isAuthenticated => token != null && token!.isNotEmpty;

  static bool get sessionExpired => _expiryNotified && !isAuthenticated;

  /// Session-first token resolution for authenticated clients.
  ///
  /// Returns the session token when signed in, else [fallback] (the
  /// client's dart-define default — unchanged logged-out behavior).
  static String effectiveToken(String fallback) {
    final current = token;
    if (current != null && current.isNotEmpty) return current;
    if (AppConfig.isProduction) return '';
    return fallback;
  }

  /// Persists a new session after register/login.
  static Future<void> saveSession(String accessToken) async {
    final previousToken = SecureTokenStorage.currentToken;
    _expiryNotified = false;
    await SecureTokenStorage.writeToken(accessToken);
    // A valid session outranks the stale guest flag: explicit guests who
    // later sign in must never keep `savedLocally` shadowing them.
    LocalStorage.savedLocally = false;
    // Account switch / new login: clear any previous user's cached cloud
    // images and authenticated wardrobe mirrors while preserving genuine
    // device-local guest items (`local-*`).
    if (previousToken != accessToken) {
      if (previousToken != null && previousToken.isNotEmpty) {
        _clearPreferenceMirrors();
      } else {
        LocalStorage.clearCatalogFavoriteMirror();
        LocalStorage.clearWeatherContext();
        LocalStorage.userProfile = {};
        LocalStorage.displayName = null;
        LocalStorage.vibe = null;
        LocalStorage.settings = {};
        LearningService.instance.clearGuestProfileMirrors();
      }
      WardrobeCacheManager.instance.clear();
      LocalStorage.activeTryOnJob = null;
    }
    LearningService.instance.clearAuthenticatedWardrobeMirrors();
    _bump();
  }

  /// Clears the session (logout). Genuine guest-local state is preserved;
  /// session credentials, cached cloud media, and authenticated wardrobe
  /// mirrors are removed so a subsequent Guest or account session cannot
  /// observe the previous user's items or photos.
  static Future<void> clearSession() async {
    _expiryNotified = false;
    final hadSession = isAuthenticated;
    await SecureTokenStorage.deleteToken();
    if (hadSession) _clearPreferenceMirrors();
    LocalStorage.activeTryOnJob = null;
    WardrobeCacheManager.instance.clear();
    LearningService.instance.clearAuthenticatedWardrobeMirrors();
    _bump();
  }

  /// Handles an HTTP 401 from any authenticated client: drops the dead
  /// session and notifies once. Safe to call repeatedly and safe
  /// without init (no-op navigation when no handler is set).
  ///
  /// Expiry navigation fires only when a session actually existed: a 401
  /// answered to the logged-out `dev` fallback (no session) still clears
  /// state but never ejects navigation — only a stale/expired/revoked
  /// session sends the user to entry.
  static void notifyUnauthorized() {
    final current = SecureTokenStorage.currentToken;
    final hadSession = current != null && current.isNotEmpty;
    SecureTokenStorage.clearSync();
    if (!hadSession) return;
    if (_expiryNotified) return;
    _expiryNotified = true;
    _clearPreferenceMirrors();
    // A dead session invalidates the session-derived identity with it —
    // otherwise an expired login leaves the same stale account behind
    // that explicit logout clears (see `AuthClient.logout`).
    LocalStorage.displayName = null;
    LocalStorage.isReturningUser = false;
    LocalStorage.activeTryOnJob = null;
    WardrobeCacheManager.instance.clear();
    LearningService.instance.clearAuthenticatedWardrobeMirrors();
    _bump();
    onSessionExpired?.call();
  }

  static void _clearPreferenceMirrors() {
    LocalStorage.clearCatalogFavoriteMirror();
    LocalStorage.clearWeatherContext();
    final profile = Map<String, dynamic>.from(LocalStorage.userProfile)
      ..removeWhere(
        (key, _) =>
            key.startsWith('_provenance_') ||
            const {
              'profilePreferences',
              'styleType',
              'faceShape',
              'skinTone',
              'bodyType',
              'hairType',
              'hairDensity',
              'sourceRunId',
            }.contains(key),
      );
    LocalStorage.userProfile = profile;
    LocalStorage.displayName = null;
    LocalStorage.vibe = null;
    LocalStorage.settings = {};
    LearningService.instance.clearAuthenticatedProfileMirrors();
  }

  /// Notes an HTTP status from any client: 401 routes through
  /// [notifyUnauthorized]; every other status is ignored. One-line
  /// hook so each client reports unauthorized sessions canonically.
  static void noteStatus(int statusCode) {
    if (statusCode == 401) notifyUnauthorized();
  }

  /// Test-only reset: clears any handler/flag state between tests.
  static void resetForTest() {
    onSessionExpired = null;
    _expiryNotified = false;
    SecureTokenStorage.resetForTest();
  }
}
