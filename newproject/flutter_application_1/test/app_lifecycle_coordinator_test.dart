import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/camera/camera_lifecycle_coordinator.dart';

void main() {
  testWidgets(
      'FansivibeApp stops cameras on background and binds/clears session expiry handler',
      (WidgetTester tester) async {
    var stopCalls = 0;
    void onStop() => stopCalls++;
    CameraLifecycleCoordinator.register(onStop);
    addTearDown(() => CameraLifecycleCoordinator.unregister(onStop));

    final router = GoRouter(
      initialLocation: '/home',
      routes: [
        GoRoute(
          path: '/entry',
          name: RouteNames.entry,
          builder: (_, __) => const Scaffold(body: Text('Entry Screen')),
        ),
        GoRoute(
          path: '/home',
          name: RouteNames.home,
          builder: (_, __) => const Scaffold(body: Text('Home Screen')),
        ),
      ],
    );

    await tester.pumpWidget(FansivibeApp(router: router));
    await tester.pumpAndSettle();

    expect(find.text('Home Screen'), findsOneWidget);
    expect(AuthSession.onSessionExpired, isNotNull);

    // Backgrounding stops active cameras centrally (LC07).
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
    expect(stopCalls, 1);

    // Resume frame scheduling before asserting navigation updates (LC08).
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);

    // Session expiry redirects to entry (LC03/LC15).
    AuthSession.onSessionExpired!.call();
    await tester.pumpAndSettle();
    expect(find.text('Entry Screen'), findsOneWidget);

    // Disposing the app clears the handler it registered.
    await tester.pumpWidget(const SizedBox.shrink());
    expect(AuthSession.onSessionExpired, isNull);
  });
}
