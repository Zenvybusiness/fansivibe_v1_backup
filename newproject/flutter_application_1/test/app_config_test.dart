import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/assistant/data/assistant_client.dart';
import 'package:fansivibe/features/auth/data/auth_client.dart';
import 'package:fansivibe/features/discover/data/discover_client.dart';
import 'package:fansivibe/features/events/data/events_client.dart';
import 'package:fansivibe/features/feedback/data/feedback_client.dart';
import 'package:fansivibe/features/grooming/data/grooming_client.dart';
import 'package:fansivibe/features/hairstyle/data/hairstyle_client.dart';
import 'package:fansivibe/features/home/data/style_progress_client.dart';
import 'package:fansivibe/features/home/data/today_look_client.dart';
import 'package:fansivibe/features/knowledge/data/knowledge_client.dart';
import 'package:fansivibe/features/learning/data/learning_summary_client.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_client.dart';
import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/features/profile/data/saved_looks_client.dart';
import 'package:fansivibe/features/trending/data/trending_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_client.dart';

/// P0-4 — centralized Flutter production API configuration.
///
/// One authoritative base URL ([AppConfig.apiBaseUrl]); every API client
/// resolves through it. Development keeps localhost; production fails
/// clearly on missing/localhost/non-HTTPS instead of silent bad requests.
void main() {
  group('P0-4 AppConfig', () {
    test('development default uses localhost and validates', () {
      // Default compile-time config (no dart-define): dev localhost.
      expect(AppConfig.apiBaseUrl, contains('localhost'));
      expect(AppConfig.isProduction, isFalse);
      expect(AppConfig.isLocalhost, isTrue);
      // Non-production never throws — local dev keeps working.
      expect(
        () => AppConfig.validateOrThrow(
          baseUrl: 'http://localhost:8000',
          production: false,
        ),
        returnsNormally,
      );
    });

    test('configured production HTTPS URL validates', () {
      expect(
        () => AppConfig.validateOrThrow(
          baseUrl: 'https://api.example.com',
          production: true,
        ),
        returnsNormally,
      );
      expect(AppConfig.isHttpsUrl('https://api.example.com'), isTrue);
      expect(AppConfig.isLocalhostUrl('https://api.example.com'), isFalse);
    });

    test('production + localhost is rejected clearly', () {
      expect(
        () => AppConfig.validateOrThrow(
          baseUrl: 'http://localhost:8000',
          production: true,
        ),
        throwsA(isA<StateError>()),
      );
      expect(
        () => AppConfig.validateOrThrow(
          baseUrl: 'http://127.0.0.1:8000',
          production: true,
        ),
        throwsA(isA<StateError>()),
      );
      expect(
        () => AppConfig.validateOrThrow(
          baseUrl: 'https://10.0.2.2:8000',
          production: true,
        ),
        throwsA(isA<StateError>()),
      );
      expect(
        () => AppConfig.validateOrThrow(
          baseUrl: 'https://0.0.0.0:8000',
          production: true,
        ),
        throwsA(isA<StateError>()),
      );
    });

    test('production + plain HTTP is rejected clearly', () {
      expect(
        () => AppConfig.validateOrThrow(
          baseUrl: 'http://api.example.com',
          production: true,
        ),
        throwsA(isA<StateError>()),
      );
    });

    test('production + missing or invalid URL is rejected clearly', () {
      expect(
        () => AppConfig.validateOrThrow(baseUrl: '', production: true),
        throwsA(isA<StateError>()),
      );
      expect(
        () => AppConfig.validateOrThrow(baseUrl: 'https://', production: true),
        throwsA(isA<StateError>()),
      );
      expect(
        () => AppConfig.validateOrThrow(baseUrl: 'not-a-url', production: true),
        throwsA(isA<StateError>()),
      );
    });

    test('no real production domain is hardcoded', () {
      // The default must remain the dev loopback — a real backend host
      // is supplied at build time via dart-define, never hardcoded.
      expect(AppConfig.apiBaseUrl, 'http://localhost:8000');
    });

    group('Policy C / Option A production feature gating', () {
      test('development flags control eligibility when not production', () {
        expect(
          AppConfig.isFeatureEnabled(
            devFlag: true,
            productionApproval: false,
            production: false,
          ),
          isTrue,
        );
        expect(
          AppConfig.isFeatureEnabled(
            devFlag: false,
            productionApproval: false,
            production: false,
          ),
          isFalse,
        );
        expect(
          AppConfig.isFeatureEnabled(
            devFlag: false,
            productionApproval: true,
            production: false,
          ),
          isFalse,
        );
      });

      test(
        'production ignores dev flags and missing approval stays disabled',
        () {
          expect(
            AppConfig.isFeatureEnabled(
              devFlag: true,
              productionApproval: false,
              production: true,
            ),
            isFalse,
          );
          expect(
            AppConfig.isFeatureEnabled(
              devFlag: true,
              productionApproval: true,
              production: true,
            ),
            isTrue,
          );
          expect(
            AppConfig.isFeatureEnabled(
              devFlag: false,
              productionApproval: true,
              production: true,
            ),
            isTrue,
          );
        },
      );

      test(
        'default build eligibility follows dev flags outside production',
        () {
          expect(AppConfig.adaptiveHomeProductionApproved, isFalse);
          expect(AppConfig.discoverCategoryProductionApproved, isFalse);
          expect(AppConfig.onboarding2Enabled, isFalse);
          expect(AppConfig.onboarding2ProductionApproved, isFalse);
          expect(AppConfig.onboarding2EnabledForBuild, isFalse);
          expect(
            AppConfig.adaptiveHomeEnabledForBuild,
            AppConfig.adaptiveHomeEnabled,
          );
          expect(
            AppConfig.discoverCategoryExperienceEnabledForBuild,
            AppConfig.discoverCategoryExperienceEnabled,
          );
        },
      );

      test('Onboarding 2 development opt-in cannot enable production', () {
        expect(
          AppConfig.isFeatureEnabled(
            devFlag: true,
            productionApproval: false,
            production: false,
          ),
          isTrue,
        );
        expect(
          AppConfig.isFeatureEnabled(
            devFlag: true,
            productionApproval: false,
            production: true,
          ),
          isFalse,
        );
      });
    });

    test('all API clients use the centralized configuration', () {
      final clients = <String, String>{
        'AssistantClient': AssistantClient.baseUrl,
        'AuthClient': AuthClient.baseUrl,
        'EventsClient': EventsClient.baseUrl,
        'FeedbackClient': FeedbackClient.baseUrl,
        'GroomingClient': GroomingClient.baseUrl,
        'HairstyleClient': HairstyleClient.baseUrl,
        'KnowledgeClient': KnowledgeClient.baseUrl,
        'LearningSummaryClient': LearningSummaryClient.baseUrl,
        'OutfitClient': OutfitBuilderClient.baseUrl,
        'OutfitScanClient': OutfitScanClient.baseUrl,
        'SavedLooksClient': SavedLooksClient.baseUrl,
        'WardrobeClient': WardrobeClient.baseUrl,
      };
      expect(clients.length, 12);
      for (final entry in clients.entries) {
        expect(
          entry.value,
          AppConfig.resolvedApiBaseUrl,
          reason:
              '${entry.key}.baseUrl must equal AppConfig.resolvedApiBaseUrl',
        );
      }
      final resolvedClients = <String, String>{
        'TodayLookClient': TodayLookClient.baseUrl,
        'StyleProgressClient': StyleProgressClient.baseUrl,
        'DiscoverClient': DiscoverClient.baseUrl,
        'TrendingClient': TrendingClient.baseUrl,
      };
      for (final entry in resolvedClients.entries) {
        expect(
          entry.value,
          AppConfig.resolvedApiBaseUrl,
          reason:
              '${entry.key}.baseUrl must equal AppConfig.resolvedApiBaseUrl',
        );
      }
    });

    test('FA-G05 API clients follow the selected Android connection mode', () {
      final previous = debugDefaultTargetPlatformOverride;
      addTearDown(() => debugDefaultTargetPlatformOverride = previous);
      debugDefaultTargetPlatformOverride = TargetPlatform.android;
      final expected = AppConfig.resolveApiBaseUrl(
        platform: TargetPlatform.android,
        isWeb: false,
        adbReverse: AppConfig.useAdbReverse,
      );
      expect(
        expected,
        AppConfig.useAdbReverse
            ? AppConfig.apiBaseUrl
            : contains(AppConfig.androidEmulatorHost),
      );
      expect(TodayLookClient.baseUrl, expected);
      expect(StyleProgressClient.baseUrl, expected);
      expect(DiscoverClient.baseUrl, expected);
      expect(TrendingClient.baseUrl, expected);
    });

    test('API URL resolution covers emulator, reverse, desktop, web and HTTPS', () {
      const loopback = 'http://127.0.0.1:8000';
      expect(
        AppConfig.resolveApiBaseUrl(
          baseUrl: loopback,
          platform: TargetPlatform.android,
          isWeb: false,
          adbReverse: false,
        ),
        'http://10.0.2.2:8000',
      );
      expect(
        AppConfig.resolveApiBaseUrl(
          baseUrl: loopback,
          platform: TargetPlatform.android,
          isWeb: false,
          adbReverse: true,
        ),
        loopback,
      );
      expect(
        AppConfig.resolveApiBaseUrl(
          baseUrl: loopback,
          platform: TargetPlatform.linux,
          isWeb: false,
        ),
        loopback,
      );
      expect(
        AppConfig.resolveApiBaseUrl(
          baseUrl: loopback,
          platform: TargetPlatform.android,
          isWeb: true,
        ),
        loopback,
      );
      const production = 'https://api.fansivibe.example';
      expect(
        AppConfig.resolveApiBaseUrl(
          baseUrl: production,
          platform: TargetPlatform.android,
          isWeb: false,
        ),
        production,
      );
    });

    test(
      'Android physical-device LAN override preserves LAN URL in debug and rejects HTTP in production',
      () {
        const lanUrl = 'http://192.168.1.69:8000';
        expect(
          AppConfig.resolveApiBaseUrl(
            baseUrl: lanUrl,
            platform: TargetPlatform.android,
            isWeb: false,
          ),
          lanUrl,
        );
        expect(
          () => AppConfig.validateOrThrow(baseUrl: lanUrl, production: false),
          returnsNormally,
        );
        expect(
          () => AppConfig.validateOrThrow(baseUrl: lanUrl, production: true),
          throwsA(isA<StateError>()),
        );
      },
    );
  });
}
