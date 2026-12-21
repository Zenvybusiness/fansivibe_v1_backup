import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/router_shell.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/discover/presentation/for_you/adaptive_for_you_view.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';
import 'package:fansivibe/features/home/presentation/home_screen.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  testWidgets('default shell opens adaptive Home and Discover', (tester) async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    final router = GoRouter(initialLocation: '/home', routes: buildAppRoutes());
    addTearDown(router.dispose);
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    await tester.pump(const Duration(seconds: 1));
    expect(find.byType(RouterShell), findsOneWidget);
    expect(find.byType(HomeFoundationScreen), findsOneWidget);
    expect(find.byType(HomeScreen), findsNothing);

    await tester.tap(find.text('Discover').last);
    await tester.pump(const Duration(seconds: 1));
    expect(find.byType(DiscoverScreen), findsOneWidget);
    await tester.tap(find.text('For You').first);
    await tester.pump(const Duration(seconds: 1));
    expect(find.byType(AdaptiveForYouView), findsOneWidget);

    await tester.tap(find.text('Home').last);
    await tester.pump(const Duration(seconds: 1));
    expect(find.byType(HomeFoundationScreen), findsOneWidget);
  });
}
