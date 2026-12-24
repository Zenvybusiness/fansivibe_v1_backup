import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/discover/data/discover_client.dart';

void main() {
  final uuidV4 = RegExp(
    r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$',
  );

  group('CT07 handoff contract', () {
    test('newDiscoveryEventId emits unique canonical UUIDv4 identifiers', () {
      final ids = List.generate(25, (_) => newDiscoveryEventId());
      for (final id in ids) {
        expect(uuidV4.hasMatch(id), isTrue, reason: 'Invalid UUIDv4: $id');
      }
      expect(ids.toSet().length, ids.length);
    });

    testWidgets(
      'outfitGeneration route degrades safely when handoff preferences are incomplete',
      (tester) async {
        final router = GoRouter(
          initialLocation: '/missing',
          routes: [
            GoRoute(
              path: '/missing',
              builder: (_, _) => const SizedBox.shrink(),
            ),
            ...appRouter.configuration.routes.whereType<RouteBase>(),
          ],
        );

        await tester.pumpWidget(MaterialApp.router(routerConfig: router));
        router.pushNamed(
          RouteNames.outfitGeneration,
          extra: <String, String>{'occasion': 'office'},
        );
        await tester.pumpAndSettle();

        expect(find.text('Missing outfit preferences.'), findsOneWidget);
      },
    );
  });
}
