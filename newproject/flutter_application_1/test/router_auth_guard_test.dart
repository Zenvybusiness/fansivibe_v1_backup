import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/app/router/auth_guard.dart';

/// 21.2 (M1) — declarative router auth guard.
///
/// Pure-function matrix: no widgets, no network, no storage I/O.
/// Widget-level cold-start behavior stays covered by
/// `app_cold_start_test.dart` (which builds its own guard-free router
/// from `appRoutes`, so this guard cannot break it).
void main() {
  group('Onboarding 2 entry eligibility', () {
    test('fresh install enters only with explicit development activation', () {
      expect(
        resolveOnboardingEntry(
          featureEnabled: false,
          isAuthenticated: false,
          isGuest: false,
          sessionExpired: false,
          onboardingComplete: false,
          localStateValid: true,
        ),
        OnboardingEntryDestination.legacyEntry,
      );
      expect(
        resolveOnboardingEntry(
          featureEnabled: true,
          isAuthenticated: false,
          isGuest: false,
          sessionExpired: false,
          onboardingComplete: false,
          localStateValid: true,
        ),
        OnboardingEntryDestination.onboarding2Welcome,
      );
    });

    test(
      'authenticated users, guests, completed and expired sessions do not restart',
      () {
        for (final input in [
          (authenticated: true, guest: false, expired: false, complete: false),
          (authenticated: false, guest: true, expired: false, complete: false),
        ]) {
          expect(
            resolveOnboardingEntry(
              featureEnabled: true,
              isAuthenticated: input.authenticated,
              isGuest: input.guest,
              sessionExpired: input.expired,
              onboardingComplete: input.complete,
              localStateValid: true,
            ),
            OnboardingEntryDestination.application,
          );
        }
        for (final input in [
          (expired: true, complete: false, valid: true),
          (expired: false, complete: true, valid: true),
          (expired: false, complete: false, valid: false),
        ]) {
          expect(
            resolveOnboardingEntry(
              featureEnabled: true,
              isAuthenticated: false,
              isGuest: false,
              sessionExpired: input.expired,
              onboardingComplete: input.complete,
              localStateValid: input.valid,
            ),
            OnboardingEntryDestination.legacyEntry,
          );
        }
      },
    );

    test('direct V2 navigation is gated and incomplete steps fail safely', () {
      String? redirect(String path, {required bool enabled}) =>
          appRouteRedirect(
            location: path,
            isAuthenticated: false,
            isGuest: false,
            sessionExpired: false,
            onboardingComplete: false,
            localStateValid: true,
            onboarding2Enabled: enabled,
          );

      expect(redirect('/entry', enabled: true), '/onboarding/v2/welcome');
      expect(redirect('/onboarding/v2/welcome', enabled: false), '/entry');
      expect(
        redirect('/onboarding/v2/goal', enabled: true),
        '/onboarding/v2/welcome',
      );
      expect(redirect('/onboarding/v2/context', enabled: false), '/entry');
      expect(
        appRouteRedirect(
          location: '/onboarding/v2/context',
          isAuthenticated: false,
          isGuest: false,
          sessionExpired: false,
          onboardingComplete: false,
          localStateValid: true,
          onboarding2Enabled: true,
          onboarding2JourneyActive: true,
        ),
        '/onboarding/v2/welcome',
      );
      expect(
        appRouteRedirect(
          location: '/onboarding/v2/context',
          isAuthenticated: false,
          isGuest: false,
          sessionExpired: false,
          onboardingComplete: false,
          localStateValid: true,
          onboarding2Enabled: true,
          onboarding2JourneyActive: true,
          onboarding2ContextActive: true,
        ),
        isNull,
      );
      expect(
        redirect('/onboarding/v2/result', enabled: true),
        '/onboarding/v2/welcome',
      );

      expect(
        appRouteRedirect(
          location: '/onboarding/v2/goal',
          isAuthenticated: false,
          isGuest: false,
          sessionExpired: false,
          onboardingComplete: false,
          localStateValid: true,
          onboarding2Enabled: true,
          onboarding2JourneyActive: true,
        ),
        isNull,
      );
    });

    test('direct V2 navigation preserves app eligibility and cannot loop', () {
      final guestRedirect = appRouteRedirect(
        location: '/onboarding/v2/welcome',
        isAuthenticated: false,
        isGuest: true,
        sessionExpired: false,
        onboardingComplete: false,
        localStateValid: true,
        onboarding2Enabled: true,
      );
      expect(guestRedirect, '/home');

      var location = '/onboarding/v2/goal';
      final visited = <String>{};
      for (var i = 0; i < 4; i++) {
        expect(
          visited.add(location),
          isTrue,
          reason: 'redirect loop at $location',
        );
        final next = appRouteRedirect(
          location: location,
          isAuthenticated: false,
          isGuest: false,
          sessionExpired: false,
          onboardingComplete: false,
          localStateValid: true,
          onboarding2Enabled: true,
        );
        if (next == null) break;
        location = next;
      }
      expect(location, '/onboarding/v2/welcome');
    });
  });

  group('unauthenticated', () {
    test('public flows stay reachable', () {
      for (final location in [
        '/splash',
        '/entry',
        '/onboarding/vibe',
        '/onboarding/camera-permission',
        '/onboarding/photo-capture',
        '/onboarding/analysis',
        '/onboarding/result',
        '/onboarding/account',
        '/create-account',
        '/sign-in',
        '/assistant',
      ]) {
        expect(
          authRedirect(location, isAuthenticated: false),
          isNull,
          reason: location,
        );
      }
    });

    test('shell routes redirect to entry', () {
      for (final location in [
        '/home',
        '/home/daily-outfit',
        '/discover',
        '/discover/look-details',
        '/stylist',
        '/stylist/scan-outfit',
        '/stylist/build-outfit/generation',
        '/stylist/hairstyle/processing/result',
        '/stylist/grooming/processing/result/details',
        '/stylist/events/add',
        '/wardrobe',
        '/wardrobe/add-item',
        '/wardrobe/item-details',
        '/profile',
        '/profile/preferences',
        '/profile/saved-looks',
        '/profile/subscription',
        '/profile/support',
        '/profile/settings',
      ]) {
        expect(
          authRedirect(location, isAuthenticated: false),
          '/entry',
          reason: location,
        );
      }
    });

    test('reasoning redirects to entry for unauthenticated non-guests', () {
      for (final location in ['/reasoning', '/reasoning/details']) {
        expect(
          authRedirect(location, isAuthenticated: false),
          '/entry',
          reason: location,
        );
      }
      expect(authRedirect('/entry', isAuthenticated: false), isNull);
    });

    test('unknown paths are left alone (no invented destinations)', () {
      expect(authRedirect('/nope', isAuthenticated: false), isNull);
    });
  });

  group('explicit guest (Continue Without Account, no session)', () {
    test('all five tabs stay reachable (Phase 1 guest scope)', () {
      for (final location in [
        '/home',
        '/discover',
        '/stylist',
        '/wardrobe',
        '/profile',
      ]) {
        expect(
          authRedirect(location, isAuthenticated: false, isGuest: true),
          isNull,
          reason: location,
        );
      }
    });

    test('nested shell read screens stay reachable', () {
      for (final location in [
        '/home/daily-outfit',
        '/discover/look-details',
        '/stylist/scan-outfit',
        '/stylist/scan-outfit/processing',
        '/stylist/scan-outfit/processing/analysis',
        '/stylist/build-outfit',
        '/stylist/build-outfit/generation',
        '/stylist/build-outfit/generation/recommendation',
        '/stylist/hairstyle',
        '/stylist/hairstyle/processing',
        '/stylist/hairstyle/processing/result',
        '/stylist/hairstyle/processing/result/details',
        '/stylist/grooming',
        '/stylist/grooming/processing',
        '/stylist/grooming/processing/result',
        '/stylist/grooming/processing/result/details',
        '/stylist/events',
        '/stylist/events/add',
        '/stylist/events/details',
        '/stylist/events/edit',
        '/wardrobe/add-category',
        '/wardrobe/add-item',
        '/wardrobe/item-details',
        '/profile/preferences',
        '/profile/saved-looks',
        '/profile/subscription',
        '/profile/support',
        '/profile/settings',
      ]) {
        expect(
          authRedirect(location, isAuthenticated: false, isGuest: true),
          isNull,
          reason: location,
        );
      }
    });

    test('reasoning stays blocked for guests', () {
      for (final location in ['/reasoning']) {
        expect(
          authRedirect(location, isAuthenticated: false, isGuest: true),
          '/entry',
          reason: location,
        );
      }
    });

    test('assistant is reachable for guests', () {
      expect(
        authRedirect('/assistant', isAuthenticated: false, isGuest: true),
        isNull,
      );
    });

    test('public flows stay reachable', () {
      for (final location in [
        '/splash',
        '/entry',
        '/onboarding/vibe',
        '/onboarding/camera-permission',
        '/onboarding/photo-capture',
        '/onboarding/analysis',
        '/onboarding/result',
        '/onboarding/account',
        '/create-account',
        '/sign-in',
      ]) {
        expect(
          authRedirect(location, isAuthenticated: false, isGuest: true),
          isNull,
          reason: location,
        );
      }
    });

    test('reasoning redirects to entry for unauthenticated non-guests', () {
      for (final location in ['/reasoning', '/reasoning/details']) {
        expect(
          authRedirect(location, isAuthenticated: false),
          '/entry',
          reason: location,
        );
      }
      expect(authRedirect('/entry', isAuthenticated: false), isNull);
    });

    test('unknown paths are left alone (no invented destinations)', () {
      expect(
        authRedirect('/nope', isAuthenticated: false, isGuest: true),
        isNull,
      );
    });
  });

  group('authenticated', () {
    test('auth-only routes send signed-in users home (no Sign In UI)', () {
      for (final location in [
        '/entry',
        '/sign-in',
        '/create-account',
        '/onboarding/account',
      ]) {
        expect(
          authRedirect(location, isAuthenticated: true),
          '/home',
          reason: location,
        );
      }
    });

    test('every other route stays reachable (no loops)', () {
      for (final location in [
        '/splash',
        '/onboarding/vibe',
        '/assistant',
        '/reasoning',
        '/home',
        '/home/daily-outfit',
        '/discover',
        '/stylist/scan-outfit',
        '/wardrobe',
        '/profile/settings',
        '/nope',
      ]) {
        expect(
          authRedirect(location, isAuthenticated: true),
          isNull,
          reason: location,
        );
      }
    });
  });
}
