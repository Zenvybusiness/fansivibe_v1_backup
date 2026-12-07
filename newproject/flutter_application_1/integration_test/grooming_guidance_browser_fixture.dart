/// Isolated browser harness for K8E.6. Not reachable from the production app.
///
/// Runs the real app theme and router with the injected grooming guidance
/// service factory. `?owner=1` selects the isolated authenticated fixture;
/// otherwise the guest ephemeral route is used.
library;

import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/grooming/data/grooming_service.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SemanticsBinding.instance.ensureSemantics();
  LocalStorage.init(prefs: await SharedPreferences.getInstance());
  if (Uri.base.queryParameters['owner'] == '1') {
    LocalStorage.authToken = 'isolated-fixture-owner';
  }
  final router = GoRouter(
    initialLocation: '/stylist/grooming',
    routes: buildAppRoutes(
      isolatedGroomingService: () =>
          GroomingService()..attachLearning(LearningService.instance),
    ),
  );
  runApp(FansivibeApp(router: router));
}
