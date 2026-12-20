// Explicit visual-review entry point. This never uses device storage or a server.
import 'dart:convert';

import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/ai_analysis_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/photo_capture_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/splash_screen.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // This review-only entry point must never read or change real app storage.
  // ignore: invalid_use_of_visible_for_testing_member
  SharedPreferences.setMockInitialValues({});
  LocalStorage.init(prefs: await SharedPreferences.getInstance());
  final image = await rootBundle.load(
    'assets/images/wp1_city_layers_v2_480.webp',
  );
  final photo = image.buffer.asUint8List(
    image.offsetInBytes,
    image.lengthInBytes,
  );

  final router = GoRouter(
    initialLocation: '/entry',
    routes: [
      GoRoute(path: '/fixture-launch', builder: (_, _) => const SplashBrand()),
      GoRoute(
        path: '/onboarding/photo-capture',
        name: RouteNames.photoCapture,
        builder: (_, state) {
          final extra = state.extra as Map<String, dynamic>?;
          return PhotoCaptureScreen(
            source: extra?['source'] == 'gallery' ? 'gallery' : null,
            pickImage: (_) async =>
                XFile.fromData(photo, name: 'editorial-fixture.webp'),
          );
        },
      ),
      GoRoute(
        path: '/onboarding/analysis',
        name: RouteNames.aiAnalysis,
        builder: (_, state) {
          final extra = state.extra as Map<String, dynamic>?;
          return AiAnalysisScreen(
            imageBytes: extra?['imageBytes'] as Uint8List?,
          );
        },
      ),
      ...buildAppRoutes().where(
        (route) =>
            route is! GoRoute ||
            (route.name != RouteNames.photoCapture &&
                route.name != RouteNames.aiAnalysis),
      ),
    ],
  );

  http.runWithClient(
    () => runApp(FansivibeApp(router: router)),
    () => MockClient((request) async {
      if (request.url.path != '/v1/analysis/outfit/ephemeral') {
        return http.Response('', 204);
      }
      // Gives the reviewer a repeatable in-flight frame of the real widget.
      await Future<void>.delayed(const Duration(seconds: 3));
      return http.Response(
        jsonEncode({
          'appearance': {'faceShape': 'oval', 'sourceRunId': 'visual-fixture'},
          'garment': {
            'category': 'tops',
            'color': 'navy',
            'needs_review': true,
          },
          'needs_more_data': true,
        }),
        200,
        headers: {'content-type': 'application/json'},
      );
    }),
  );
}
