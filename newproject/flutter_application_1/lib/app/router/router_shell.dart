import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/shared/camera/camera_lifecycle_coordinator.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/features/onboarding/presentation/widgets/onboarding_v2_shared.dart';
import 'package:fansivibe/shared/theme/fansivibe_layout.dart';

class RouterShell extends StatelessWidget {
  const RouterShell({required this.navigationShell, super.key});

  final StatefulNavigationShell navigationShell;

  void _select(BuildContext context, int index) {
    final isCurrent = index == navigationShell.currentIndex;
    final onboarding = OnboardingJourneyScope.maybeOf(context);
    if (!isCurrent) OnboardingFirstValueReporter.clear();
    if (!isCurrent &&
        onboarding?.journey?.firstValueStatus == FirstValueStatus.delivered) {
      onboarding!.completeJourney();
    }
    if (!isCurrent) {
      FocusManager.instance.primaryFocus?.unfocus();
      CameraLifecycleCoordinator.stopAll();
    }
    navigationShell.goBranch(index, initialLocation: isCurrent);
  }

  @override
  Widget build(BuildContext context) {
    final onboarding = OnboardingJourneyScope.maybeOf(context);
    final theme = Theme.of(context);
    final wide = MediaQuery.sizeOf(context).width >= FansivibeLayout.wideWidth;
    final nativePhone =
        !kIsWeb &&
        (theme.platform == TargetPlatform.android ||
            theme.platform == TargetPlatform.iOS);
    final keyboardVisible =
        nativePhone && MediaQuery.viewInsetsOf(context).bottom > 0;
    final scaffold = Scaffold(
      body: Row(
        children: [
          if (wide)
            SafeArea(
              right: false,
              child: NavigationRail(
                minExtendedWidth: FansivibeLayout.railWidth,
                extended: true,
                scrollable: true,
                selectedIndex: navigationShell.currentIndex,
                onDestinationSelected: (index) => _select(context, index),
                destinations: [
                  for (final (label, icon, selected) in _destinations)
                    NavigationRailDestination(
                      icon: Icon(icon),
                      selectedIcon: Icon(selected),
                      label: Text(label),
                    ),
                ],
              ),
            ),
          if (wide) const VerticalDivider(width: 1),
          Expanded(
            child: Column(
              children: [
                Expanded(
                  key: const ValueKey('tab-content'),
                  child: RepaintBoundary(child: navigationShell),
                ),
                if (onboarding != null)
                  OnboardingContinuationActions(
                    controller: onboarding,
                    route: switch (navigationShell.currentIndex) {
                      0 => '/home',
                      1 => '/discover',
                      2 => '/stylist',
                      3 => '/wardrobe',
                      _ => '/profile',
                    },
                  ),
              ],
            ),
          ),
        ],
      ),
      bottomNavigationBar: wide || keyboardVisible
          ? null
          : DecoratedBox(
              decoration: BoxDecoration(
                border: Border(
                  top: BorderSide(color: Theme.of(context).dividerColor),
                ),
              ),
              child: NavigationBar(
                height: 64,
                animationDuration: MediaQuery.disableAnimationsOf(context)
                    ? Duration.zero
                    : FansivibeLayout.feedbackDuration,
                selectedIndex: navigationShell.currentIndex,
                onDestinationSelected: (index) => _select(context, index),
                labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,
                destinations: [
                  for (final (label, icon, selected) in _destinations)
                    NavigationDestination(
                      icon: Icon(icon),
                      selectedIcon: Icon(selected),
                      label: label,
                    ),
                ],
              ),
            ),
    );
    if (!nativePhone) return scaffold;

    final lightSurface = theme.colorScheme.surface.computeLuminance() > 0.5;
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: SystemUiOverlayStyle(
        statusBarColor: Colors.transparent,
        statusBarIconBrightness: lightSurface
            ? Brightness.dark
            : Brightness.light,
        statusBarBrightness: lightSurface ? Brightness.light : Brightness.dark,
        systemNavigationBarColor: theme.colorScheme.surfaceContainerLowest,
        systemNavigationBarIconBrightness: lightSurface
            ? Brightness.dark
            : Brightness.light,
      ),
      child: scaffold,
    );
  }

  static const _destinations = [
    ('Home', Icons.home_outlined, Icons.home_rounded),
    ('Discover', Icons.explore_outlined, Icons.explore_rounded),
    ('Stylist', Icons.auto_awesome_outlined, Icons.auto_awesome_rounded),
    ('Wardrobe', Icons.checkroom_outlined, Icons.checkroom),
    ('Profile', Icons.person_outline_rounded, Icons.person_rounded),
  ];
}
