import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';

@pragma('vm:entry-point')
class FansivibeApp extends StatefulWidget {
  const FansivibeApp({
    super.key,
    this.router,
    this.onboardingJourneyController,
  });

  final GoRouter? router;
  final OnboardingJourneyController? onboardingJourneyController;

  @override
  State<FansivibeApp> createState() => _FansivibeAppState();
}

class _FansivibeAppState extends State<FansivibeApp> {
  late final OnboardingJourneyController _onboardingJourneyController =
      widget.onboardingJourneyController ?? OnboardingJourneyController();
  late final bool _ownsOnboardingJourneyController =
      widget.onboardingJourneyController == null;

  @override
  void dispose() {
    if (_ownsOnboardingJourneyController) {
      _onboardingJourneyController.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    // D-AUTH-1: any authenticated client that receives a 401 clears the
    // dead session and lands back on entry (sign-in). The session token
    // itself restores from platform storage via LocalStorage, so a
    // relaunch resumes the account until the server rejects it.
    AuthSession.onSessionExpired = () {
      (widget.router ?? appRouter).goNamed(RouteNames.entry);
    };
    // P0-3: persistent auth/onboarding state is initialized in main()
    // (SharedPreferences + LocalStorage) BEFORE runApp(), so EntryScreen
    // evaluates the restored session on cold start. No lazy/post-frame
    // init here — no duplicate initialization, no startup race.

    return OnboardingJourneyScope(
      controller: _onboardingJourneyController,
      child: MaterialApp.router(
        title: 'Fansivibe',
        debugShowCheckedModeBanner: false,
        theme: FansivibeTheme.lightTheme,
        routerConfig: widget.router ?? appRouter,
      ),
    );
  }
}
