import 'package:fansivibe/features/outfit_scan/presentation/scan_restore_screen.dart';
import 'package:fansivibe/features/outfit_scan/presentation/scan_stylist_screen.dart';
import 'package:fansivibe/features/auth/presentation/screens/reset_password_screen.dart';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/app/router/router_shell.dart';
import 'package:fansivibe/app/router/home_foundation_binding.dart';
import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_service.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_service.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_service.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_service.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_service.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_service.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/app/router/auth_guard.dart';
import 'package:fansivibe/shared/components/fansi_error_view.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/splash_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/entry_screen.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_assistance_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_context_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_result_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_goal_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/onboarding_v2_welcome_screen.dart';
import 'package:fansivibe/features/assistant/presentation/assistant_screen.dart';
import 'package:fansivibe/features/assistant/domain/assistant_service.dart';
import 'package:fansivibe/features/knowledge/presentation/fashion_reasoning_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/vibe_select_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/camera_permission_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/photo_capture_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/ai_analysis_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/your_analysis_screen.dart';
import 'package:fansivibe/features/onboarding/presentation/screens/account_creation_screen.dart';
import 'package:fansivibe/features/auth/auth.dart';
import 'package:fansivibe/features/discover/presentation/discover_screen.dart';
import 'package:fansivibe/features/discover/presentation/look_details_screen.dart';
import 'package:fansivibe/features/events/data/event_models.dart';
import 'package:fansivibe/features/events/presentation/add_event_screen.dart';
import 'package:fansivibe/features/events/presentation/event_details_screen.dart';
import 'package:fansivibe/features/events/presentation/event_list_screen.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_controller.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_barber_guide_screen.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_details_screen.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_direction_screen.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_goal_screen.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_advisor_details_screen.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_advisor_routine_screen.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_focus_screen.dart';
import 'package:fansivibe/features/grooming/data/grooming_guidance_models.dart';
import 'package:fansivibe/features/grooming/data/grooming_service.dart';
import 'package:fansivibe/features/grooming/data/grooming_models.dart';
import 'package:fansivibe/shared/camera/camera_lifecycle_coordinator.dart';
import 'package:fansivibe/features/grooming/presentation/grooming_details_screen.dart';
import 'package:fansivibe/features/grooming/presentation/grooming_input_screen.dart';
import 'package:fansivibe/features/grooming/presentation/grooming_processing_screen.dart';
import 'package:fansivibe/features/grooming/presentation/grooming_result_screen.dart';
import 'package:fansivibe/features/hairstyle/data/hairstyle_mock_data.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/presentation/face_processing_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_barber_guide_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_compare_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_details_form_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_details_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_direction_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_photos_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_result_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_share_screen.dart';
import 'package:fansivibe/features/home/presentation/daily_outfit_screen.dart';
import 'package:fansivibe/features/home/today_look.dart' show DailyLookHandoff;
import 'package:fansivibe/features/home/presentation/home_screen.dart';
import 'package:fansivibe/features/try_on/presentation/try_on_screen.dart';
import 'package:fansivibe/features/outfit_builder/presentation/build_outfit_screen.dart';
import 'package:fansivibe/features/outfit_builder/outfit_builder.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_generation_screen.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_recommendation_screen.dart';
import 'package:fansivibe/features/outfit_scan/presentation/outfit_analysis_screen.dart';
import 'package:fansivibe/features/outfit_scan/presentation/outfit_result_screen.dart';
import 'package:fansivibe/features/outfit_scan/presentation/outfit_processing_screen.dart';
import 'package:fansivibe/features/outfit_scan/presentation/outfit_scan_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/presentation/preferences_screen.dart';
import 'package:fansivibe/features/profile/presentation/profile_screen.dart';
import 'package:fansivibe/features/profile/presentation/saved_look_details_screen.dart';
import 'package:fansivibe/features/profile/presentation/saved_looks_screen.dart';
import 'package:fansivibe/features/profile/presentation/settings_screen.dart';
import 'package:fansivibe/features/profile/presentation/face_intelligence_screen.dart';
import 'package:fansivibe/features/profile/presentation/my_looks_screen.dart';
import 'package:fansivibe/features/profile/presentation/privacy_screen.dart';
import 'package:fansivibe/features/profile/presentation/my_plans_screen.dart';
import 'package:fansivibe/features/profile/presentation/style_dna_screen.dart';
import 'package:fansivibe/features/profile/presentation/style_domain_screen.dart';
import 'package:fansivibe/features/profile/presentation/style_progress_screen.dart';
import 'package:fansivibe/features/profile/presentation/subscription_screen.dart';
import 'package:fansivibe/features/profile/presentation/support_screen.dart';

import 'package:fansivibe/features/stylist/presentation/stylist_history_screen.dart';
import 'package:fansivibe/features/events/data/events_repository.dart';
import 'package:fansivibe/features/stylist/presentation/stylist_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/data/garment_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/presentation/add_wardrobe_category_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/add_wardrobe_item_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_extraction_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_details_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_screen.dart';
import 'package:fansivibe/features/wardrobe/domain/wardrobe_styling_context.dart';

/// Arguments for navigating to [AddWardrobeItemScreen] with optional
/// prefilled garment observations from Outfit Scan.
class AddWardrobeItemArgs {
  const AddWardrobeItemArgs({
    required this.category,
    this.initialGarmentResult,
  });

  final AddItemCategoryConfig category;
  final GarmentAnalysisResult? initialGarmentResult;
}

Widget _missingDataScreen() {
  return Scaffold(
    backgroundColor: FansivibeColors.surface,
    body: const FansiErrorView(
      message:
          'Could not load the requested content. Please go back and try again.',
    ),
  );
}

Widget _missingDataScreenWithText(String label) {
  return Scaffold(
    backgroundColor: FansivibeColors.surface,
    body: FansiErrorView(message: label),
  );
}

final List<RouteBase> appRoutes = buildAppRoutes();

/// The app supplies no guidance factories. Isolated fixtures can inject them.
List<RouteBase> buildAppRoutes({
  bool? adaptiveHomeEnabled,
  Widget Function()? isolatedHomeFoundation,
  AssistantService? isolatedAssistantService,
  GroomingService Function()? isolatedGroomingService,
  ColorGuidanceService Function()? isolatedColorGuidanceService,
  GarmentGuidanceService Function()? isolatedGarmentGuidanceService,
  OutfitGuidanceService Function()? isolatedOutfitGuidanceService,
  AestheticGuidanceService Function()? isolatedAestheticGuidanceService,
  OccasionGuidanceService Function()? isolatedOccasionGuidanceService,
  TrendIntelligenceService Function()? isolatedTrendIntelligenceService,
  WardrobeRepository? isolatedWardrobeRepository,
  EventsRepository? isolatedEventsRepository,
}) => [
  ..._buildOnboarding2Routes(),
  GoRoute(
    path: '/splash',
    name: RouteNames.splash,
    builder: (context, state) => const SplashScreen(),
  ),
  GoRoute(
    path: '/entry',
    name: RouteNames.entry,
    builder: (context, state) => const EntryScreen(),
  ),
  GoRoute(
    path: '/onboarding/vibe',
    name: RouteNames.vibeSelect,
    builder: (context, state) => const VibeSelectScreen(),
  ),
  GoRoute(
    path: '/onboarding/camera-permission',
    name: RouteNames.cameraPermission,
    builder: (context, state) => const CameraPermissionScreen(),
  ),
  GoRoute(
    path: '/onboarding/photo-capture',
    name: RouteNames.photoCapture,
    builder: (context, state) {
      final extra = state.extra as Map<String, dynamic>?;
      return PhotoCaptureScreen(source: extra?['source'] as String?);
    },
  ),
  GoRoute(
    path: '/onboarding/analysis',
    name: RouteNames.aiAnalysis,
    builder: (context, state) {
      final extra = state.extra as Map<String, dynamic>?;
      return AiAnalysisScreen(imageBytes: extra?['imageBytes'] as Uint8List?);
    },
  ),
  GoRoute(
    path: '/onboarding/result',
    name: RouteNames.yourAnalysis,
    builder: (context, state) {
      final extra = state.extra as Map<String, dynamic>?;
      return YourAnalysisScreen(
        imageBytes: extra?['imageBytes'] as Uint8List?,
        outfitSnapshot: extra?['outfitSnapshot'] as Map<String, dynamic>?,
        outfitFailure: extra?['outfitFailure'] as String?,
      );
    },
  ),
  GoRoute(
    path: '/onboarding/account',
    name: RouteNames.accountCreation,
    builder: (context, state) {
      final extra = state.extra as Map<String, dynamic>?;
      return AccountCreationScreen(
        mode: extra?['mode'] as String? ?? 'register',
      );
    },
  ),
  GoRoute(
    path: '/create-account',
    name: RouteNames.createAccount,
    builder: (context, state) => const CreateAccountScreen(
      initialShowEmailForm: true,
      compactEntry: true,
    ),
  ),
  GoRoute(
    path: '/sign-in',
    name: RouteNames.signIn,
    builder: (context, state) =>
        const SignInScreen(initialShowEmailForm: true, compactEntry: true),
  ),
  GoRoute(
    path: '/reset-password',
    name: RouteNames.resetPassword,
    builder: (context, state) =>
        ResetPasswordScreen(token: state.uri.queryParameters['token'] ?? ''),
  ),
  GoRoute(
    path: '/assistant',
    name: RouteNames.assistant,
    builder: (context, state) {
      if (state.extra case (
        draft: final String draft,
        image: final Uint8List? image,
        epoch: final int epoch,
      )) {
        return ValueListenableBuilder<int>(
          valueListenable: AuthSession.authVersion,
          builder: (_, current, _) => AssistantScreen(
            key: ValueKey(current),
            initialDraft: current == epoch ? draft : null,
            initialImage: current == epoch ? image : null,
            onboardingJourneyId:
                state.uri.queryParameters['onboardingJourneyId'],
          ),
        );
      }
      if (state.extra case final StylistRequest request) {
        return ValueListenableBuilder<int>(
          valueListenable: AuthSession.authVersion,
          builder: (_, epoch, _) => AssistantScreen(
            key: ValueKey(epoch),
            service: isolatedAssistantService,
            request: epoch == request.epoch ? request : null,
          ),
        );
      }
      if (state.extra case final HomeStylistHandoff handoff) {
        return ValueListenableBuilder<int>(
          valueListenable: AuthSession.authVersion,
          builder: (_, epoch, _) => AssistantScreen(
            key: ValueKey(epoch),
            initialDraft: epoch == handoff.authEpoch
                ? handoff.buildEditableDraft()
                : null,
          ),
        );
      }
      if (state.extra case final HomeStylistDraft draft) {
        return ValueListenableBuilder<int>(
          valueListenable: AuthSession.authVersion,
          builder: (_, epoch, _) => AssistantScreen(
            key: ValueKey(epoch),
            initialDraft: epoch == draft.epoch ? draft.text : null,
          ),
        );
      }
      final extra = state.extra as Map<String, dynamic>?;
      final query =
          extra?['initialQuery'] as String? ??
          state.uri.queryParameters['query'];
      return AssistantScreen(
        initialQuery: query,
        initialCatalogueReferenceCode:
            extra?['catalogueReferenceCode'] as String?,
      );
    },
  ),
  GoRoute(
    path: '/reasoning',
    name: RouteNames.fashionReasoning,
    builder: (context, state) {
      final extra = state.extra as Map<String, dynamic>?;
      final query =
          extra?['query'] as String? ?? state.uri.queryParameters['query'];
      return FashionReasoningScreen(initialQuery: query);
    },
  ),
  StatefulShellRoute.indexedStack(
    builder: (context, state, navigationShell) {
      return RouterShell(navigationShell: navigationShell);
    },
    branches: [
      StatefulShellBranch(
        routes: [
          GoRoute(
            path: '/home',
            name: RouteNames.home,
            builder: (context, state) {
              if ((adaptiveHomeEnabled ??
                      AppConfig.adaptiveHomeEnabledForBuild) &&
                  AppConfig.adaptiveHomeEnabledForBuild) {
                return isolatedHomeFoundation?.call() ??
                    buildHomeFoundation(isolatedWardrobeRepository);
              }
              final extra = state.extra as Map<String, dynamic>?;
              return HomeScreen(
                onboardingData: extra,
                trendIntelligenceServiceFactory:
                    isolatedTrendIntelligenceService,
              );
            },
            routes: [
              GoRoute(
                path: 'daily-outfit',
                name: RouteNames.dailyOutfit,
                builder: (context, state) => DailyOutfitScreen(
                  initialLook: state.extra is DailyLookHandoff
                      ? state.extra as DailyLookHandoff
                      : null,
                  initialOccasion: state.extra is String
                      ? state.extra as String
                      : null,
                  colorGuidanceServiceFactory: isolatedColorGuidanceService,
                  garmentGuidanceServiceFactory: isolatedGarmentGuidanceService,
                  outfitGuidanceServiceFactory: isolatedOutfitGuidanceService,
                  aestheticGuidanceServiceFactory:
                      isolatedAestheticGuidanceService,
                  occasionGuidanceServiceFactory:
                      isolatedOccasionGuidanceService,
                ),
              ),
              GoRoute(
                // Stage F0 mock try-on: one shared route for both outfit
                // paths (Today's Look + user outfits). Test data only.
                path: 'try-on',
                name: RouteNames.tryOn,
                builder: (context, state) {
                  final extra = state.extra as Map<String, dynamic>?;
                  final rawIds = extra?['garmentIds'];
                  return TryOnScreen(
                    outfitSource: extra?['outfitSource'] as String? ?? 'today',
                    garmentIds: rawIds is List
                        ? rawIds.whereType<String>().toList()
                        : const <String>[],
                    title: extra?['title'] as String? ?? 'Try-On Preview',
                    initialJobId: extra?['jobId'] as String?,
                    aestheticGuidanceServiceFactory:
                        isolatedAestheticGuidanceService,
                  );
                },
              ),
            ],
          ),
        ],
      ),
      StatefulShellBranch(
        routes: [
          GoRoute(
            path: '/discover',
            name: RouteNames.discover,
            builder: (context, state) {
              final onboardingExtra = state.extra is Map<String, String>
                  ? state.extra as Map<String, String>
                  : null;
              return DiscoverScreen(
                initialCategoryLabel: onboardingExtra?['initialCategoryLabel'],
                initialStyleFilter: onboardingExtra?['initialStyleFilter'],
                onboardingJourneyId: onboardingExtra?['onboardingJourneyId'],
                colorGuidanceServiceFactory: isolatedColorGuidanceService,
                garmentGuidanceServiceFactory: isolatedGarmentGuidanceService,
                outfitGuidanceServiceFactory: isolatedOutfitGuidanceService,
                aestheticGuidanceServiceFactory:
                    isolatedAestheticGuidanceService,
                occasionGuidanceServiceFactory: isolatedOccasionGuidanceService,
                trendIntelligenceServiceFactory:
                    isolatedTrendIntelligenceService,
              );
            },
            routes: [
              GoRoute(
                path: 'look-details',
                name: RouteNames.lookDetails,
                builder: (context, state) {
                  // The backend catalog code travels verbatim (M14) â€” never
                  // a local id. Missing extra renders the shared fallback.
                  final lookId = state.extra as String?;
                  return lookId != null
                      ? LookDetailsScreen(lookId: lookId)
                      : _missingDataScreen();
                },
              ),
            ],
          ),
        ],
      ),
      StatefulShellBranch(
        routes: [
          GoRoute(
            path: '/stylist',
            name: RouteNames.stylist,
            builder: (context, state) => StylistScreen(
              wardrobeRepository: isolatedWardrobeRepository,
              eventsRepository: isolatedEventsRepository,
            ),
            routes: [
              GoRoute(
                path: 'scan-outfit',
                name: RouteNames.scanOutfit,
                builder: (context, state) => OutfitScanScreen(
                  onboardingJourneyId:
                      state.uri.queryParameters['onboardingJourneyId'],
                ),
                routes: [
                  GoRoute(
                    path: 'processing',
                    name: RouteNames.scanProcessing,
                    builder: (context, state) {
                      final extra = state.extra;
                      if (extra case (
                        runId: final String runId,
                        image: final Uint8List? image,
                        filename: final String? filename,
                        requestKey: final String? requestKey,
                        guestToken: final String? guestToken,
                        answers: final Map<String, String> answers,
                        guidance: final Map<String, dynamic> guidance,
                        autoOpenResult: final bool autoOpenResult,
                      )) {
                        return OutfitProcessingScreen(
                          runId: runId,
                          imageBytes: image,
                          filename: filename,
                          requestKey: requestKey,
                          guestToken: guestToken,
                          answers: answers,
                          guidance: guidance,
                          autoOpenResult: autoOpenResult,
                          onboardingJourneyId:
                              state.uri.queryParameters['onboardingJourneyId'],
                        );
                      }
                      if (extra case (
                        image: final Uint8List image,
                        filename: final String filename,
                        key: final String key,
                        guest: final bool guest,
                      )) {
                        return OutfitProcessingScreen(
                          imageBytes: image,
                          onboardingJourneyId:
                              state.uri.queryParameters['onboardingJourneyId'],
                          filename: filename,
                          requestKey: key,
                          guest: guest,
                        );
                      }
                      if (extra case (
                        runId: final String runId,
                        image: final Uint8List? image,
                      )) {
                        return OutfitProcessingScreen(
                          runId: runId,
                          imageBytes: image,
                        );
                      }
                      return OutfitProcessingScreen(
                        runId: extra as String?,
                        onboardingJourneyId:
                            state.uri.queryParameters['onboardingJourneyId'],
                      );
                    },
                    routes: [
                      GoRoute(
                        path: 'restored',
                        name: RouteNames.scanRestore,
                        builder: (_, state) =>
                            ScanRestoreScreen(runId: state.extra as String),
                      ),
                    ],
                  ),
                  GoRoute(
                    path: 'stylist',
                    name: RouteNames.scanStylist,
                    builder: (context, state) {
                      if (state.extra case (
                        snapshot: final Map<String, dynamic> snapshot,
                        runId: final String? runId,
                        image: final Uint8List? image,
                        requestKey: final String requestKey,
                        filename: final String filename,
                        guestToken: final String guestToken,
                      )) {
                        return ScanStylistScreen(
                          snapshot: snapshot,
                          runId: runId,
                          image: image,
                          requestKey: requestKey,
                          filename: filename,
                          guestToken: guestToken,
                          onboardingJourneyId:
                              state.uri.queryParameters['onboardingJourneyId'],
                        );
                      }
                      if (state.extra case (
                        snapshot: final Map<String, dynamic> snapshot,
                        runId: final String? runId,
                        image: final Uint8List? image,
                        requestKey: final String requestKey,
                        filename: final String filename,
                      )) {
                        return ScanStylistScreen(
                          snapshot: snapshot,
                          runId: runId,
                          image: image,
                          requestKey: requestKey,
                          filename: filename,
                          onboardingJourneyId:
                              state.uri.queryParameters['onboardingJourneyId'],
                        );
                      }
                      final extra =
                          state.extra
                              as ({
                                Map<String, dynamic> snapshot,
                                String? runId,
                                Uint8List? image,
                              });
                      return ScanStylistScreen(
                        snapshot: extra.snapshot,
                        runId: extra.runId,
                        image: extra.image,
                        onboardingJourneyId:
                            state.uri.queryParameters['onboardingJourneyId'],
                      );
                    },
                  ),
                  GoRoute(
                    path: 'analysis',
                    name: RouteNames.scanAnalysis,
                    builder: (context, state) {
                      final extra = state.extra;
                      if (extra case (
                        snapshot: final Map<String, dynamic> result,
                        runId: final String? runId,
                        image: final Uint8List? image,
                        answers: final Map<String, String> answers,
                        guidance: final Map<String, dynamic> guidance,
                      )) {
                        return OutfitResultScreen(
                          analysisResult: result,
                          runId: runId,
                          imageBytes: image,
                          answers: answers,
                          guidance: guidance,
                          onboardingJourneyId:
                              state.uri.queryParameters['onboardingJourneyId'],
                        );
                      }
                      if (extra case (
                        snapshot: final Map<String, dynamic> result,
                        runId: final String? runId,
                        image: final Uint8List? image,
                      )) {
                        return OutfitResultScreen(
                          analysisResult: result,
                          runId: runId,
                          imageBytes: image,
                          onboardingJourneyId:
                              state.uri.queryParameters['onboardingJourneyId'],
                        );
                      }
                      if (extra case (
                        snapshot: final Map<String, dynamic> result,
                        runId: final String? runId,
                      )) {
                        return OutfitAnalysisScreen(
                          analysisResult: result,
                          reviewRunId: runId,
                        );
                      }
                      final analysisResult = extra as Map<String, dynamic>?;
                      return OutfitResultScreen(
                        analysisResult: analysisResult,
                        onboardingJourneyId:
                            state.uri.queryParameters['onboardingJourneyId'],
                      );
                    },
                  ),
                ],
              ),
              GoRoute(
                path: 'build-outfit',
                name: RouteNames.buildOutfit,
                builder: (context, state) {
                  // Optional event handoff from the event flow; absent on
                  // the direct stylist path (then all prefs are manual).
                  final extra = state.extra is Map<String, String>
                      ? state.extra as Map<String, String>
                      : null;
                  return BuildOutfitScreen(
                    eventId: extra?['eventId'],
                    eventTitle: extra?['eventTitle'],
                    initialOccasion: extra?['occasion'],
                    initialMood: extra?['mood'],
                    initialFit: extra?['fit'],
                    onboardingJourneyId: extra?['onboardingJourneyId'],
                    preferredItemId: extra?['preferredItemId'],
                    stylingContext: WardrobeStylingContext.fromRouteExtra(
                      extra,
                    ),
                  );
                },
                routes: [
                  GoRoute(
                    path: 'generation',
                    name: RouteNames.outfitGeneration,
                    builder: (context, state) {
                      final data = state.extra is Map<String, String>
                          ? state.extra as Map<String, String>
                          : null;
                      final occasion = data?['occasion'];
                      final mood = data?['mood'];
                      final fit = data?['fit'];
                      final colorPalette = data?['colorPalette'];
                      if (data == null ||
                          occasion == null ||
                          occasion.isEmpty ||
                          mood == null ||
                          mood.isEmpty ||
                          fit == null ||
                          fit.isEmpty ||
                          colorPalette == null ||
                          colorPalette.isEmpty) {
                        return _missingDataScreenWithText(
                          'Missing outfit preferences.',
                        );
                      }
                      return OutfitGenerationScreen(
                        occasion: occasion,
                        mood: mood,
                        fit: fit,
                        colorPalette: colorPalette,
                        query: data['query'],
                        // ponytail: event context rides along for display
                        // only; the backend derive call stays prefs-only.
                        eventId: data['eventId'],
                        eventTitle: data['eventTitle'],
                        onboardingJourneyId: data['onboardingJourneyId'],
                        preferredItemId: data['preferredItemId'],
                        stylingContext: WardrobeStylingContext.fromRouteExtra(
                          data,
                        ),
                      );
                    },
                    routes: [
                      GoRoute(
                        path: 'recommendation',
                        name: RouteNames.outfitRecommendation,
                        builder: (context, state) {
                          final data = state.extra as Map<String, dynamic>?;
                          final recJson =
                              data?['recommendation'] as Map<String, dynamic>?;
                          final reqJson =
                              data?['request'] as Map<String, dynamic>?;
                          if (recJson == null || reqJson == null) {
                            return _missingDataScreenWithText(
                              'Missing outfit recommendation.',
                            );
                          }
                          final rawCandidates =
                              data?['candidates'] as List<dynamic>?;
                          List<OutfitCandidate>? parsedCandidates;
                          if (rawCandidates != null) {
                            parsedCandidates = rawCandidates
                                .map(
                                  (e) => OutfitCandidate.fromJson(
                                    Map<String, dynamic>.from(e as Map),
                                  ),
                                )
                                .toList();
                          }
                          return OutfitRecommendationScreen(
                            recommendation: OutfitRecommendation.fromJson(
                              Map<String, dynamic>.from(recJson),
                            ),
                            candidates: parsedCandidates,
                            request: OutfitGenerateRequest.fromJson(
                              Map<String, dynamic>.from(reqJson),
                            ),
                            onboardingJourneyId:
                                data?['onboardingJourneyId'] as String?,
                            colorGuidanceServiceFactory:
                                isolatedColorGuidanceService,
                            garmentGuidanceServiceFactory:
                                isolatedGarmentGuidanceService,
                            outfitGuidanceServiceFactory:
                                isolatedOutfitGuidanceService,
                            aestheticGuidanceServiceFactory:
                                isolatedAestheticGuidanceService,
                            occasionGuidanceServiceFactory:
                                isolatedOccasionGuidanceService,
                            trendIntelligenceServiceFactory:
                                isolatedTrendIntelligenceService,
                          );
                        },
                      ),
                    ],
                  ),
                ],
              ),
              GoRoute(
                path: 'hairstyle',
                name: RouteNames.hairstyle,
                builder: (context, state) => HairstyleShareScreen(
                  controller: state.extra as HairstyleAdvisorController?,
                ),
                routes: [
                  GoRoute(
                    path: 'photos',
                    name: RouteNames.hairstylePhotos,
                    builder: (context, state) => HairstylePhotosScreen(
                      controller:
                          state.extra as HairstyleAdvisorController? ??
                          HairstyleAdvisorController(),
                    ),
                  ),
                  GoRoute(
                    path: 'details-form',
                    name: RouteNames.hairstyleDetailsForm,
                    builder: (context, state) => HairstyleDetailsFormScreen(
                      controller:
                          state.extra as HairstyleAdvisorController? ??
                          HairstyleAdvisorController(),
                    ),
                  ),
                  GoRoute(
                    path: 'direction',
                    name: RouteNames.hairstyleDirection,
                    builder: (context, state) => HairstyleDirectionScreen(
                      controller:
                          state.extra as HairstyleAdvisorController? ??
                          HairstyleAdvisorController(),
                    ),
                  ),
                  GoRoute(
                    path: 'compare',
                    name: RouteNames.hairstyleCompare,
                    builder: (context, state) => HairstyleCompareScreen(
                      controller:
                          state.extra as HairstyleAdvisorController? ??
                          HairstyleAdvisorController(),
                    ),
                  ),
                  GoRoute(
                    path: 'barber-guide',
                    name: RouteNames.hairstyleBarberGuide,
                    builder: (context, state) => HairstyleBarberGuideScreen(
                      controller:
                          state.extra as HairstyleAdvisorController? ??
                          HairstyleAdvisorController(),
                    ),
                  ),
                  GoRoute(
                    path: 'processing',
                    name: RouteNames.hairstyleProcessing,
                    builder: (context, state) {
                      // Optional real-scan image handoff from FaceScanScreen
                      // (in-memory bytes only; absent on skip/profile-only path).
                      // Guided multi-angle captures travel as angleFront/Left/
                      // Right triples; the legacy single imageBytes is kept for
                      // the profile-only/test path.
                      final extra = state.extra as Map<String, dynamic>?;
                      return FaceProcessingScreen(
                        imageBytes: extra?['imageBytes'] as Uint8List?,
                        imageFilename: extra?['imageFilename'] as String?,
                        imageContentType: extra?['imageContentType'] as String?,
                        angleFront: extra?['angleFront'] as Uint8List?,
                        angleFrontName: extra?['angleFrontName'] as String?,
                        angleLeft: extra?['angleLeft'] as Uint8List?,
                        angleLeftName: extra?['angleLeftName'] as String?,
                        angleRight: extra?['angleRight'] as Uint8List?,
                        angleRightName: extra?['angleRightName'] as String?,
                      );
                    },
                    routes: [
                      GoRoute(
                        path: 'result',
                        name: RouteNames.hairstyleResult,
                        builder: (context, state) {
                          final result =
                              state.extra as HairstyleAnalysisResult?;
                          return HairstyleResultScreen(result: result);
                        },
                        routes: [
                          GoRoute(
                            path: 'details',
                            name: RouteNames.hairstyleDetails,
                            builder: (context, state) {
                              final rec =
                                  state.extra as HairstyleRecommendation?;
                              return rec != null
                                  ? HairstyleDetailsScreen(recommendation: rec)
                                  : const SizedBox();
                            },
                          ),
                        ],
                      ),
                    ],
                  ),
                ],
              ),
              GoRoute(
                path: 'beard-advisor',
                name: RouteNames.beardAdvisor,
                builder: (context, state) => BeardGoalScreen(
                  controller: state.extra as BeardAdvisorController?,
                ),
                routes: [
                  GoRoute(
                    path: 'details',
                    name: RouteNames.beardDetails,
                    builder: (context, state) => BeardDetailsScreen(
                      controller:
                          state.extra as BeardAdvisorController? ??
                          BeardAdvisorController(),
                    ),
                  ),
                  GoRoute(
                    path: 'direction',
                    name: RouteNames.beardDirection,
                    builder: (context, state) => BeardDirectionScreen(
                      controller:
                          state.extra as BeardAdvisorController? ??
                          BeardAdvisorController(),
                    ),
                  ),
                  GoRoute(
                    path: 'barber-guide',
                    name: RouteNames.beardBarberGuide,
                    builder: (context, state) => BeardBarberGuideScreen(
                      controller:
                          state.extra as BeardAdvisorController? ??
                          BeardAdvisorController(),
                    ),
                  ),
                ],
              ),
              GoRoute(
                path: 'grooming-advisor',
                name: RouteNames.groomingAdvisor,
                builder: (context, state) => GroomingFocusScreen(
                  controller: state.extra as GroomingAdvisorController?,
                ),
                routes: [
                  GoRoute(
                    path: 'details',
                    name: RouteNames.groomingAdvisorDetails,
                    builder: (context, state) => GroomingAdvisorDetailsScreen(
                      controller:
                          state.extra as GroomingAdvisorController? ??
                          GroomingAdvisorController(),
                    ),
                  ),
                  GoRoute(
                    path: 'routine',
                    name: RouteNames.groomingAdvisorRoutine,
                    builder: (context, state) => GroomingAdvisorRoutineScreen(
                      controller:
                          state.extra as GroomingAdvisorController? ??
                          GroomingAdvisorController(),
                    ),
                  ),
                ],
              ),
              GoRoute(
                path: 'grooming',
                name: RouteNames.grooming,
                builder: (context, state) => GroomingInputScreen(
                  isolatedGuidance: isolatedGroomingService != null,
                ),
                routes: [
                  GoRoute(
                    path: 'processing',
                    name: RouteNames.groomingProcessing,
                    builder: (context, state) {
                      final extra = state.extra;
                      if (extra is GroomingGuidanceRequest &&
                          isolatedGroomingService != null) {
                        return GroomingProcessingScreen(
                          faceShape: '',
                          beardStyle: '',
                          beardDensity: '',
                          beardColor: '',
                          guidanceRequest: extra,
                          isolatedGuidanceService: isolatedGroomingService,
                        );
                      }
                      final data = extra is Map
                          ? extra.map(
                              (k, v) =>
                                  MapEntry(k.toString(), v?.toString() ?? ''),
                            )
                          : null;
                      if (data == null ||
                          data['faceShape'] == null ||
                          data['beardStyle'] == null) {
                        return _missingDataScreenWithText(
                          'Missing grooming data.',
                        );
                      }
                      return GroomingProcessingScreen(
                        faceShape: data['faceShape']!,
                        beardStyle: data['beardStyle']!,
                        beardDensity: data['beardDensity'] ?? '',
                        beardColor: data['beardColor'] ?? '',
                        journey: data['journey'] ?? 'beard',
                      );
                    },
                    routes: [
                      GoRoute(
                        path: 'result',
                        name: RouteNames.groomingResult,
                        builder: (context, state) {
                          final extra = state.extra;
                          if (extra is GroomingService &&
                              isolatedGroomingService != null) {
                            return GroomingResultScreen(
                              faceShape: '',
                              beardStyle: '',
                              beardDensity: '',
                              beardColor: '',
                              guidanceService: extra,
                            );
                          }
                          // D-01: a typed ephemeral result travels directly.
                          // Guards/redirects are untouched â€” this route was
                          // previously unreachable with a result.
                          if (extra is GroomingAnalysisResult) {
                            return GroomingResultScreen(
                              faceShape: extra.faceShape,
                              beardStyle: extra.beardStyle,
                              beardDensity: extra.beardDensity,
                              beardColor: extra.beardColor,
                              result: extra,
                            );
                          }
                          final data = extra is Map<String, String>
                              ? extra
                              : null;
                          if (data == null) {
                            return _missingDataScreenWithText(
                              'Missing grooming data.',
                            );
                          }
                          return GroomingResultScreen(
                            faceShape: data['faceShape']!,
                            beardStyle: data['beardStyle']!,
                            beardDensity: data['beardDensity']!,
                            beardColor: data['beardColor']!,
                          );
                        },
                        routes: [
                          GoRoute(
                            path: 'details',
                            name: RouteNames.groomingDetails,
                            builder: (context, state) {
                              final extra = state.extra;
                              if (extra
                                      is ({
                                        GroomingService service,
                                        GuidanceAssessment assessment,
                                      }) &&
                                  isolatedGroomingService != null) {
                                return GroomingDetailsScreen(
                                  guidance: extra.assessment,
                                  guidanceService: extra.service,
                                );
                              }
                              return extra is GroomingRecommendation
                                  ? GroomingDetailsScreen(recommendation: extra)
                                  : _missingDataScreen();
                            },
                          ),
                        ],
                      ),
                    ],
                  ),
                ],
              ),
              GoRoute(
                path: 'events',
                name: RouteNames.events,
                builder: (context, state) => const EventListScreen(),
                routes: [
                  GoRoute(
                    path: 'add',
                    name: RouteNames.eventAdd,
                    builder: (context, state) => AddEventScreen(
                      initialDay: state.extra is DateTime
                          ? state.extra as DateTime
                          : null,
                    ),
                  ),
                  GoRoute(
                    path: 'details',
                    name: RouteNames.eventDetails,
                    builder: (context, state) {
                      final event = state.extra as EventItem?;
                      return event != null
                          ? EventDetailsScreen(event: event)
                          : _missingDataScreen();
                    },
                  ),
                  GoRoute(
                    path: 'edit',
                    name: RouteNames.eventEdit,
                    builder: (context, state) {
                      final event = state.extra as EventItem?;
                      return event != null
                          ? AddEventScreen(event: event)
                          : _missingDataScreen();
                    },
                  ),
                ],
              ),
              GoRoute(
                path: 'analysis-history',
                name: RouteNames.analysisHistory,
                builder: (context, state) => const StylistHistoryScreen(),
                routes: [
                  GoRoute(
                    path: 'details',
                    name: RouteNames.analysisHistoryDetail,
                    builder: (context, state) {
                      final runId = state.extra as String?;
                      return runId != null
                          ? StylistHistoryDetailScreen(runId: runId)
                          : _missingDataScreen();
                    },
                  ),
                ],
              ),
            ],
          ),
        ],
      ),
      StatefulShellBranch(
        routes: [
          GoRoute(
            path: '/wardrobe',
            name: RouteNames.wardrobe,
            builder: (context, state) {
              // Structured daily/discovery context is optional; absent
              // fields stay absent (nothing is fabricated).
              final received = WardrobeStylingContext.fromRouteExtra(
                state.extra,
              );
              final onboardingJourneyId = state.extra is Map
                  ? (state.extra as Map)['onboardingJourneyId'] as String?
                  : null;
              return WardrobeScreen(
                initialContext: received.isEmpty ? null : received,
                onboardingJourneyId: onboardingJourneyId,
              );
            },
            routes: [
              GoRoute(
                path: 'add-category',
                name: RouteNames.wardrobeAddCategory,
                builder: (context, state) => const AddWardrobeCategoryScreen(),
              ),
              GoRoute(
                path: 'add-item',
                name: RouteNames.wardrobeAddItem,
                builder: (context, state) {
                  if (state.extra is AddWardrobeItemArgs) {
                    final args = state.extra as AddWardrobeItemArgs;
                    return AddWardrobeItemScreen(
                      category: args.category,
                      initialGarmentResult: args.initialGarmentResult,
                    );
                  }
                  final category = state.extra as AddItemCategoryConfig?;
                  return category != null
                      ? AddWardrobeItemScreen(category: category)
                      : _missingDataScreen();
                },
              ),
              GoRoute(
                path: 'item-details',
                name: RouteNames.wardrobeItemDetails,
                builder: (context, state) {
                  final itemId = state.extra as String?;
                  return itemId != null
                      ? WardrobeItemDetailsScreen(
                          itemId: itemId,
                          colorGuidanceServiceFactory:
                              isolatedColorGuidanceService,
                          garmentGuidanceServiceFactory:
                              isolatedGarmentGuidanceService,
                          outfitGuidanceServiceFactory:
                              isolatedOutfitGuidanceService,
                          aestheticGuidanceServiceFactory:
                              isolatedAestheticGuidanceService,
                          occasionGuidanceServiceFactory:
                              isolatedOccasionGuidanceService,
                          trendIntelligenceServiceFactory:
                              isolatedTrendIntelligenceService,
                        )
                      : _missingDataScreen();
                },
              ),
              GoRoute(
                path: 'extraction',
                name: RouteNames.wardrobeExtraction,
                builder: (context, state) {
                  final extra = state.extra as Map<String, dynamic>?;
                  return WardrobeExtractionScreen(
                    initialImageBytes: extra?['imageBytes'] as Uint8List?,
                    initialFilename: extra?['filename'] as String?,
                  );
                },
              ),
            ],
          ),
        ],
      ),
      StatefulShellBranch(
        routes: [
          GoRoute(
            path: '/profile',
            name: RouteNames.profile,
            builder: (context, state) {
              final isEstablished = state.extra is Map
                  ? (state.extra as Map)['isEstablished'] as bool?
                  : null;
              return ProfileScreen(
                isEstablishedUser: isEstablished,
                aestheticGuidanceServiceFactory:
                    isolatedAestheticGuidanceService,
              );
            },
            routes: [
              GoRoute(
                path: 'privacy',
                name: RouteNames.profilePrivacy,
                builder: (context, state) => const PrivacyScreen(),
              ),
              GoRoute(
                path: 'my-looks',
                name: RouteNames.profileMyLooks,
                builder: (context, state) => const MyLooksScreen(),
              ),
              GoRoute(
                path: 'style-progress',
                name: RouteNames.profileStyleProgress,
                builder: (context, state) => const StyleProgressScreen(),
              ),
              GoRoute(
                path: 'my-plans',
                name: RouteNames.profileMyPlans,
                builder: (context, state) {
                  final extra = state.extra;
                  final map = extra is Map ? extra : const <String, dynamic>{};
                  return MyPlansScreen(
                    initialLookId: map['lookId'] as String?,
                    initialTitle: map['title'] as String?,
                  );
                },
              ),
              GoRoute(
                path: 'style-dna',
                name: RouteNames.profileStyleDna,
                builder: (context, state) => const StyleDnaScreen(),
                routes: [
                  GoRoute(
                    path: 'face',
                    name: RouteNames.faceIntelligence,
                    builder: (context, state) => const FaceIntelligenceScreen(),
                  ),
                  GoRoute(
                    path: 'hair',
                    name: RouteNames.hairIntelligence,
                    builder: (context, state) =>
                        const StyleDomainScreen(domain: StyleDomain.hair),
                  ),
                  GoRoute(
                    path: 'beard',
                    name: RouteNames.beardIntelligence,
                    builder: (context, state) =>
                        const StyleDomainScreen(domain: StyleDomain.beard),
                  ),
                  GoRoute(
                    path: 'colour',
                    name: RouteNames.colourIntelligence,
                    builder: (context, state) =>
                        const StyleDomainScreen(domain: StyleDomain.colour),
                  ),
                  GoRoute(
                    path: 'body',
                    name: RouteNames.bodyFitIntelligence,
                    builder: (context, state) =>
                        const StyleDomainScreen(domain: StyleDomain.body),
                  ),
                  GoRoute(
                    path: 'grooming',
                    name: RouteNames.groomingIntelligence,
                    builder: (context, state) =>
                        const StyleDomainScreen(domain: StyleDomain.grooming),
                  ),
                ],
              ),
              GoRoute(
                path: 'preferences',
                name: RouteNames.profilePreferences,
                builder: (context, state) => const PreferencesScreen(),
              ),
              GoRoute(
                path: 'saved-looks',
                name: RouteNames.profileSavedLooks,
                builder: (context, state) => const SavedLooksScreen(),
                routes: [
                  GoRoute(
                    path: 'details/:id',
                    name: RouteNames.savedLookDetails,
                    builder: (context, state) {
                      final id = state.pathParameters['id'];
                      if (id != null && id.isNotEmpty) {
                        return SavedLookDetailsLoader(
                          savedLookId: id,
                          outfitGuidanceServiceFactory:
                              isolatedOutfitGuidanceService,
                          aestheticGuidanceServiceFactory:
                              isolatedAestheticGuidanceService,
                          occasionGuidanceServiceFactory:
                              isolatedOccasionGuidanceService,
                        );
                      }
                      final look = state.extra as SavedLookItem?;
                      return SavedLookDetailsScreen(
                        look: look,
                        outfitGuidanceServiceFactory:
                            isolatedOutfitGuidanceService,
                        aestheticGuidanceServiceFactory:
                            isolatedAestheticGuidanceService,
                        occasionGuidanceServiceFactory:
                            isolatedOccasionGuidanceService,
                      );
                    },
                  ),
                ],
              ),

              GoRoute(
                path: 'subscription',
                name: RouteNames.profileSubscription,
                builder: (context, state) => const SubscriptionScreen(),
              ),
              GoRoute(
                path: 'support',
                name: RouteNames.profileSupport,
                builder: (context, state) => const SupportScreen(),
              ),
              GoRoute(
                path: 'settings',
                name: RouteNames.profileSettings,
                builder: (context, state) => const SettingsScreen(),
              ),
            ],
          ),
        ],
      ),
    ],
  ),
];

List<RouteBase> _buildOnboarding2Routes() => [
  GoRoute(
    path: '/onboarding/v2/welcome',
    name: RouteNames.onboarding2Welcome,
    builder: (context, state) => const OnboardingV2WelcomeScreen(),
  ),
  GoRoute(
    path: '/onboarding/v2/goal',
    name: RouteNames.onboarding2Goal,
    builder: (context, state) => const OnboardingV2GoalScreen(),
  ),
  GoRoute(
    path: '/onboarding/v2/assistance',
    name: RouteNames.onboarding2Assistance,
    builder: (context, state) => const OnboardingV2AssistanceScreen(),
  ),
  GoRoute(
    path: '/onboarding/v2/context',
    name: RouteNames.onboarding2Context,
    builder: (context, state) => const OnboardingV2ContextScreen(),
  ),
  GoRoute(
    path: '/onboarding/v2/result',
    name: RouteNames.onboarding2Result,
    builder: (context, state) => const OnboardingV2ResultScreen(),
  ),
];

final GoRouter appRouter = GoRouter(
  navigatorKey: rootNavigatorKey,
  initialLocation: '/splash',
  routes: appRoutes,
  observers: [cameraRouteObserver],
  // Re-evaluates the guard the moment the session flips (sign-in
  // persists, logout/expiry clears) instead of stranding the UI on a
  // stale guest/sign-in snapshot. Navigation stays explicit elsewhere.
  refreshListenable: AuthSession.authVersion,
  // 21.2 (M1) declarative auth guard: unauthenticated deep links into
  // the shell land on entry; authenticated users leave auth-only routes
  // (/entry, /sign-in, /create-account, /onboarding/account) for /home
  // (no loops, no network on navigation â€” see auth_guard.dart).
  // Explicit guests (Continue Without Account, no session token) may
  // browse all five shell tabs + nested read screens; account-required
  // writes stay gated at their buttons. /assistant + /reasoning stay
  // blocked for guests (see auth_guard.dart).
  redirect: (context, state) {
    final isAuthenticated = AuthSession.isAuthenticated;
    final isGuest = !isAuthenticated && LocalStorage.savedLocally;
    return appRouteRedirect(
      location: state.uri.path,
      isAuthenticated: isAuthenticated,
      isGuest: isGuest,
      sessionExpired: AuthSession.sessionExpired,
      onboardingComplete: LocalStorage.onboardingComplete,
      localStateValid: LocalStorage.onboardingEntryStateIsValid,
      onboarding2Enabled: AppConfig.onboarding2EnabledForBuild,
      onboarding2JourneyActive:
          state.extra is OnboardingJourneyController &&
          (state.extra as OnboardingJourneyController).canResumeJourney,
      onboarding2ContextActive:
          state.extra is OnboardingJourneyController &&
          (state.extra as OnboardingJourneyController).canResumeJourney &&
          (state.extra as OnboardingJourneyController).journey?.currentStep ==
              OnboardingJourneyStep.context &&
          (state.extra as OnboardingJourneyController).journey?.assistance ==
              OnboardingAssistance.guided,
      onboarding2ResultActive:
          state.extra is OnboardingJourneyController &&
          (state.extra as OnboardingJourneyController).canShowResult,
    );
  },
);
