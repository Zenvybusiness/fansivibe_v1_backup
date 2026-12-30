import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/camera/camera_lifecycle_coordinator.dart';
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

class _FansivibeAppState extends State<FansivibeApp>
    with WidgetsBindingObserver {
  late final OnboardingJourneyController _onboardingJourneyController =
      widget.onboardingJourneyController ?? OnboardingJourneyController();
  late final bool _ownsOnboardingJourneyController =
      widget.onboardingJourneyController == null;

  void _sessionExpiredHandler() {
    (widget.router ?? appRouter).goNamed(RouteNames.entry);
  }

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    // D-AUTH-1: any authenticated client that receives a 401 clears the
    // dead session and lands back on entry (sign-in). Registered once per
    // app instance instead of on every build.
    AuthSession.onSessionExpired = _sessionExpiredHandler;
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused ||
        state == AppLifecycleState.hidden ||
        state == AppLifecycleState.detached) {
      CameraLifecycleCoordinator.stopAll();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    if (AuthSession.onSessionExpired == _sessionExpiredHandler) {
      AuthSession.onSessionExpired = null;
    }
    if (_ownsOnboardingJourneyController) {
      _onboardingJourneyController.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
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
