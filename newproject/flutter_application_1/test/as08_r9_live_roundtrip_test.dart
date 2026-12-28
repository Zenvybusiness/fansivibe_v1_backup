import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const bool _runLive = bool.fromEnvironment('AS08_LIVE_ROUNDTRIP');

void main() {
  test(
    'Flutter-to-backend-to-PostgreSQL live Grooming Advisor roundtrip',
    () async {
      final previousPlatform = debugDefaultTargetPlatformOverride;
      debugDefaultTargetPlatformOverride = TargetPlatform.linux;
      addTearDown(() => debugDefaultTargetPlatformOverride = previousPlatform);
      HttpOverrides.global = null;
      SharedPreferences.setMockInitialValues({});
      LocalStorage.init(prefs: await SharedPreferences.getInstance());
      AuthSession.resetForTest();

      final baseUrl = AppConfig.apiBaseUrl;
      final httpClient = http.Client();
      try {
        final email =
            'flutter_r9_${DateTime.now().microsecondsSinceEpoch}@example.com';
        final regResp = await httpClient.post(
          Uri.parse('$baseUrl/v1/auth/register'),
          headers: {
            'Content-Type': 'application/json',
            'Idempotency-Key': 'reg-${DateTime.now().microsecondsSinceEpoch}',
          },
          body: jsonEncode({
            'email': email,
            'password': 'TestPassword!234',
            'displayName': 'Flutter R9 User',
          }),
        );
        expect(regResp.statusCode, 201, reason: regResp.body);
        final regJson = jsonDecode(regResp.body) as Map<String, dynamic>;
        final token = regJson['accessToken'] as String;
        await AuthSession.saveSession(token);

        final profileClient = UserProfileClient(client: httpClient);
        final profileRepo = UserProfileRepositoryImpl(client: profileClient);
        final savedClient = SavedLooksClient(client: httpClient);

        final controller = GroomingAdvisorController(
          profileRepository: profileRepo,
          savedLooksClient: savedClient,
        );

        await controller.loadExistingProfileIfNeeded();
        for (final area in GroomingFocusArea.values) {
          if (!controller.focusAreas.contains(area)) {
            controller.toggleFocusArea(area);
          }
        }
        controller.selectSkinType(SkinTypeOption.sensitive);
        controller.selectAvailableTime(GroomingTimeBudget.quick);
        controller.toggleSensitivity(ProductSensitivityOption.fragranceFree);
        controller.setPreferencesNote('Keep under 3 minutes');

        final result = await controller.generateRoutine();
        expect(result.budgetAdjustments, isNotEmpty);
        expect(result.limitationNote, isNotNull);
        expect(result.safetyDisclaimer, isNotEmpty);
        expect(controller.profileSyncStatus, GroomingProfileSyncStatus.synced);

        // Save routine via SavedLooksClient to real backend + PostgreSQL
        final saveOk = await controller.saveCurrentRoutine();
        expect(saveOk, isTrue);
        expect(controller.routineSaved, isTrue);

        // Retrieve saved routine back from PostgreSQL via SavedLooksClient
        final page = await savedClient.listSavedLooks();
        expect(page, isNotNull);
        expect(page!.items.length, 1);
        final reloaded = page.items.first;
        expect(reloaded.sourceContext, 'grooming');
        expect(reloaded.snapshot['advisorKind'], 'grooming');
        final snap =
            reloaded.snapshot['groomingAdvisorSnapshot']
                as Map<String, dynamic>;
        expect(snap['safetyDisclaimer'], result.safetyDisclaimer);
        expect(snap['limitationNote'], result.limitationNote);
        expect(
          (snap['budgetAdjustments'] as List).length,
          result.budgetAdjustments.length,
        );

        // Verify profile hydration on a fresh controller from live PostgreSQL
        final freshRepo = UserProfileRepositoryImpl(client: profileClient);
        final freshController = GroomingAdvisorController(
          profileRepository: freshRepo,
          savedLooksClient: savedClient,
        );
        await freshController.loadExistingProfileIfNeeded();
        expect(freshController.availableTime, GroomingTimeBudget.quick);
        expect(freshController.skinType, SkinTypeOption.sensitive);
        expect(freshController.focusAreas.length, 4);

        await AuthSession.clearSession();
      } finally {
        httpClient.close();
      }
    },
    skip: !_runLive,
  );
}
