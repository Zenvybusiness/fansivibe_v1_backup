import 'package:flutter/widgets.dart';

/// Declarative router authentication guard (21.2, M1).
///
/// Pure redirect decision — no network, no storage I/O on navigation:
/// the caller passes the already-known [AuthSession.isAuthenticated]
/// value, so every navigation stays synchronous and offline-safe.
///
/// Contract (deliberately one-directional to avoid redirect loops):
/// - Unauthenticated navigation to an authenticated route
///   (`/home`, `/discover`, `/stylist`, `/wardrobe`, `/profile` and any
///   nested path beneath them) redirects to `/entry`.
/// - Explicit guests (chose "Continue Without Account", persisted as
///   `savedLocally` with no session token) may browse the whole shell:
///   all 5 tabs plus their nested read screens (Phase 1 guest scope),
///   and open/use the AI assistant (/assistant).
///   Account-required writes (analysis submit, saves, wears, event
///   mutations, preference sync, feedback) are gated at their buttons,
///   not here. Guest access mints no token and bypasses no backend
///   auth: authenticated API clients keep resolving tokens through
///   `AuthSession` and 401 honestly.
/// - Unauthenticated non-guests and explicit guests stay blocked from
///   `/reasoning` (redirect to `/entry`).
/// - Authenticated users are redirected away from the auth-only routes
///   (`/entry`, `/sign-in`, `/create-account`, `/onboarding/account`):
///   Sign In UI must never render while a valid session exists. Every
///   other route stays reachable (no loops): onboarding steps, shell,
///   `/assistant`, and unknown paths return null.
/// - Unknown paths return null (error handling owns them; the guard
///   invents no destinations).
///
/// Reactivity note: the guard re-evaluates on every navigation and on
/// every session transition (`AuthSession.authVersion` is the router's
/// `refreshListenable`), so a fresh sign-in or a logout/expiry moves
/// immediately even when the user stays on the same route.

/// Root navigator key shared with [GoRouter] so post-auth conversion can
/// present its dialog on the active navigator after [authRedirect] moves
/// away from `/sign-in` or `/create-account`.
final GlobalKey<NavigatorState> rootNavigatorKey = GlobalKey<NavigatorState>();

enum OnboardingEntryDestination { legacyEntry, onboarding2Welcome, application }

OnboardingEntryDestination resolveOnboardingEntry({
  required bool featureEnabled,
  required bool isAuthenticated,
  required bool isGuest,
  required bool sessionExpired,
  required bool onboardingComplete,
  required bool localStateValid,
}) {
  if (isAuthenticated) return OnboardingEntryDestination.application;
  if (sessionExpired) return OnboardingEntryDestination.legacyEntry;
  if (isGuest) return OnboardingEntryDestination.application;
  if (!featureEnabled || onboardingComplete || !localStateValid) {
    return OnboardingEntryDestination.legacyEntry;
  }
  return OnboardingEntryDestination.onboarding2Welcome;
}

String? appRouteRedirect({
  required String location,
  required bool isAuthenticated,
  required bool isGuest,
  required bool sessionExpired,
  required bool onboardingComplete,
  required bool localStateValid,
  required bool onboarding2Enabled,
  bool onboarding2JourneyActive = false,
  bool onboarding2ContextActive = false,
  bool onboarding2ResultActive = false,
}) {
  final destination = resolveOnboardingEntry(
    featureEnabled: onboarding2Enabled,
    isAuthenticated: isAuthenticated,
    isGuest: isGuest,
    sessionExpired: sessionExpired,
    onboardingComplete: onboardingComplete,
    localStateValid: localStateValid,
  );
  if (location.startsWith('/onboarding/v2')) {
    if (destination == OnboardingEntryDestination.application) return '/home';
    if (destination != OnboardingEntryDestination.onboarding2Welcome) {
      return '/entry';
    }
    if (location == '/onboarding/v2/welcome') return null;
    if (location == '/onboarding/v2/goal' ||
        location == '/onboarding/v2/assistance') {
      return onboarding2JourneyActive ? null : '/onboarding/v2/welcome';
    }
    if (location == '/onboarding/v2/context') {
      return onboarding2ContextActive ? null : '/onboarding/v2/welcome';
    }
    if (location == '/onboarding/v2/result') {
      return onboarding2ResultActive ? null : '/onboarding/v2/welcome';
    }
    return '/entry';
  }
  if (location == '/entry') {
    if (destination == OnboardingEntryDestination.onboarding2Welcome) {
      return '/onboarding/v2/welcome';
    }
    if (isGuest && !sessionExpired) return '/home';
  }
  return authRedirect(
    location,
    isAuthenticated: isAuthenticated,
    isGuest: isGuest,
  );
}

String? authRedirect(
  String location, {
  required bool isAuthenticated,
  bool isGuest = false,
}) {
  if (isAuthenticated) return _authedRedirect(location);
  // Reasoning stays blocked for explicit guests (account-required model budget).
  if (isGuest && _isGuestBlocked(location)) return '/entry';
  if (_isPublic(location)) return null;
  // Guests may browse the whole shell (all 5 tabs + nested read
  // screens). Account-required writes stay gated at their buttons.
  if (isGuest && _isGuestSafe(location)) return null;
  if (_isAuthenticatedRoute(location) || _isGuestBlocked(location)) {
    return '/entry';
  }
  return null;
}

/// Auth-only routes: sign-in UI lives here and nowhere else. An
/// authenticated session redirects these to `/home` so Sign In never
/// renders for signed-in users (new, existing, or returning).
bool _isAuthOnlyRoute(String location) {
  return location == '/entry' ||
      location == '/sign-in' ||
      location == '/create-account' ||
      location == '/onboarding/account';
}

String? _authedRedirect(String location) {
  if (_isAuthOnlyRoute(location)) return '/home';
  return null;
}

/// Public flows: launch, entry, all onboarding steps, account
/// creation/login, and the (optionally-authenticated) assistant chat.
bool _isPublic(String location) {
  if (location == '/splash' || location == '/entry') return true;
  if (location == '/onboarding/account' ||
      location == '/create-account' ||
      location == '/sign-in') {
    return true;
  }
  if (location.startsWith('/onboarding/') || location == '/onboarding') {
    return true;
  }
  if (location == '/assistant' || location.startsWith('/assistant/')) {
    return true;
  }
  return false;
}

/// Routes that stay blocked for explicit guests: the reasoning screen.
/// It bundles account-only actions and shared model budget, so guests
/// are sent back to `/entry`. The assistant (/assistant) is public and
/// allows guest access with button-level gates for account actions.
bool _isGuestBlocked(String location) {
  return location == '/reasoning' || location.startsWith('/reasoning/');
}

/// Shell routes a guest may browse (Phase 1 guest scope).
///
/// Deliberately identical to [_isAuthenticatedRoute]: every nested route
/// in `appRoutes` under the 5 tabs is a guest-safe read screen
/// (home/daily-outfit, discover/look-details, all stylist flows,
/// all wardrobe flows, all profile flows — verified against
/// `app_router.dart`). Writes stay gated at their buttons, not here.
bool _isGuestSafe(String location) => _isAuthenticatedRoute(location);

/// Shell branches that require a session (including nested routes).
bool _isAuthenticatedRoute(String location) {
  return location == '/home' ||
      location.startsWith('/home/') ||
      location == '/discover' ||
      location.startsWith('/discover/') ||
      location == '/stylist' ||
      location.startsWith('/stylist/') ||
      location == '/wardrobe' ||
      location.startsWith('/wardrobe/') ||
      location == '/profile' ||
      location.startsWith('/profile/');
}
