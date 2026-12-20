import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_controller.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_barber_guide_screen.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_advisor_routine_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/saved_look_details_screen.dart';
import 'package:fansivibe/features/profile/presentation/saved_looks_screen.dart';
import 'package:fansivibe/features/feedback/feedback.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _NoopProfileRepo extends UserProfileRepositoryImpl {
  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async => null;
}

class _PaginatedSavedLooksRepo implements SavedLooksRepository {
  _PaginatedSavedLooksRepo(this.pages);

  final List<List<SavedLookItem>> pages;

  @override
  Future<SavedLookListPage?> listSavedLooks({
    int page = 1,
    int pageSize = 20,
    bool includeItems = true,
  }) async {
    final total = pages.fold<int>(0, (sum, p) => sum + p.length);
    final items = page >= 1 && page <= pages.length
        ? pages[page - 1]
        : const <SavedLookItem>[];
    return SavedLookListPage(
      items: items,
      page: page,
      pageSize: pageSize,
      total: total,
    );
  }

  @override
  Future<SavedLookItem?> getSavedLook({
    required String id,
    bool includeItems = true,
  }) async => null;

  @override
  Future<SavedLookDeleteOutcome?> deleteSavedLook({required String id}) async =>
      SavedLookDeleteOutcome.deleted;
}

class _FakeFeedbackRepo implements FeedbackRepository {
  @override
  Future<FeedbackResult> submitFeedback({
    required String rating,
    required String idempotencyKey,
    String? targetSavedLookId,
    String? targetLookId,
    String? reason,
  }) async => const FeedbackResult.sent();
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('as06-r1-test-token');
  });

  tearDown(() async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, null);
    AuthSession.resetForTest();
    await AuthSession.clearSession();
    LocalStorage.resetForTest();
  });

  group('FIX-01: Legacy Saved Looks compatibility', () {
    testWidgets(
      'legacy grooming record without advisorKind renders fallback instead of Ensemble Pieces (0)',
      (tester) async {
        final legacyLook = SavedLookItem(
          id: 'legacy-groom-1',
          title: 'Classic Stubble & Trim',
          sourceContext: 'grooming',
          snapshot: const {
            'lookId': 'legacy_stubble',
            'reasons': ['Balances jawline'],
            'stylingTips': 'Keep cheek line natural and brush daily.',
            'maintenance': 'Trim every 3 days with a 3mm guard.',
            'bestFor': ['Oval face', 'Balanced density'],
          },
          createdAt: DateTime(2026, 10, 1),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: SavedLookDetailsScreen(look: legacyLook),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('GROOMING LOOK'), findsOneWidget);
        expect(find.text('Classic Stubble & Trim'), findsOneWidget);
        expect(find.text('Balances jawline'), findsOneWidget);
        expect(find.text('Styling Tips'), findsOneWidget);
        expect(
          find.text('Keep cheek line natural and brush daily.'),
          findsOneWidget,
        );
        expect(find.text('Maintenance'), findsOneWidget);
        expect(
          find.text('Trim every 3 days with a 3mm guard.'),
          findsOneWidget,
        );
        expect(find.text('Best For'), findsOneWidget);
        expect(find.text('• Oval face'), findsOneWidget);
        expect(find.text('Ensemble Pieces'), findsNothing);
      },
    );

    testWidgets(
      'incomplete or unknown grooming snapshot renders safely without Ensemble Pieces (0)',
      (tester) async {
        final unknownLook = SavedLookItem(
          id: 'legacy-groom-empty',
          title: 'Unknown Grooming Record',
          sourceContext: 'grooming',
          snapshot: const {'advisorKind': 'beard', 'unknownKey': 123},
          createdAt: DateTime(2026, 10, 2),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: SavedLookDetailsScreen(look: unknownLook),
          ),
        );
        await tester.pumpAndSettle();

        expect(find.text('Unknown Grooming Record'), findsOneWidget);
        expect(find.text('Ensemble Pieces'), findsNothing);
        expect(
          find.text(
            'Saved grooming details are not available for this record.',
          ),
          findsOneWidget,
        );
      },
    );
  });

  group('FIX-02: Saved Looks filters', () {
    testWidgets(
      'filters All, Beard, Grooming (including legacy), and Other saved looks stably across pagination',
      (tester) async {
        final beardLook = SavedLookItem(
          id: 'b-1',
          title: 'Boxed Beard',
          sourceContext: 'grooming',
          snapshot: const {'advisorKind': 'beard'},
          createdAt: DateTime(2026, 12, 1),
        );
        final groomingRoutine = SavedLookItem(
          id: 'g-1',
          title: 'Daily Skincare Routine',
          sourceContext: 'grooming',
          snapshot: const {'advisorKind': 'grooming'},
          createdAt: DateTime(2026, 12, 2),
        );
        final legacyGrooming = SavedLookItem(
          id: 'g-legacy',
          title: 'Legacy Grooming Look',
          sourceContext: 'grooming',
          snapshot: const {'stylingTips': 'Wash daily'},
          createdAt: DateTime(2026, 12, 3),
        );
        final outfitLook = SavedLookItem(
          id: 'o-1',
          title: 'Weekend Linen',
          sourceContext: 'outfit',
          snapshot: const {},
          createdAt: DateTime(2026, 12, 4),
        );
        final page2Beard = SavedLookItem(
          id: 'b-2',
          title: 'Page 2 Beard Style',
          sourceContext: 'grooming',
          snapshot: const {'advisorKind': 'beard'},
          createdAt: DateTime(2026, 12, 5),
        );

        final repo = _PaginatedSavedLooksRepo([
          [beardLook, groomingRoutine, legacyGrooming, outfitLook],
          [page2Beard],
        ]);

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: SavedLooksScreen(
              repository: repo,
              feedbackRepository: _FakeFeedbackRepo(),
            ),
          ),
        );
        await tester.pumpAndSettle();

        // All visible initially
        expect(find.text('Boxed Beard'), findsOneWidget);
        expect(find.text('Daily Skincare Routine'), findsOneWidget);
        expect(find.text('Legacy Grooming Look'), findsOneWidget);
        expect(find.text('Weekend Linen'), findsOneWidget);

        // Filter: Beard
        await tester.tap(find.byKey(const Key('saved_looks_filter_beard')));
        await tester.pumpAndSettle();
        expect(find.text('Boxed Beard'), findsOneWidget);
        expect(find.text('Daily Skincare Routine'), findsNothing);
        expect(find.text('Legacy Grooming Look'), findsNothing);
        expect(find.text('Weekend Linen'), findsNothing);

        // Paginate while Beard filter is active -> filter stays Beard and shows new beard item
        await tester.ensureVisible(find.text('Load More'));
        await tester.tap(find.text('Load More'));
        await tester.pumpAndSettle();
        expect(find.text('Boxed Beard'), findsOneWidget);
        expect(find.text('Page 2 Beard Style'), findsOneWidget);
        expect(find.text('Weekend Linen'), findsNothing);

        // Filter: Grooming (includes legacy grooming)
        await tester.ensureVisible(
          find.byKey(const Key('saved_looks_filter_grooming')),
        );
        await tester.tap(find.byKey(const Key('saved_looks_filter_grooming')));
        await tester.pumpAndSettle();
        expect(find.text('Daily Skincare Routine'), findsOneWidget);
        expect(find.text('Legacy Grooming Look'), findsOneWidget);
        expect(find.text('Boxed Beard'), findsNothing);
        expect(find.text('Weekend Linen'), findsNothing);

        // Filter: Other saved looks
        await tester.tap(find.byKey(const Key('saved_looks_filter_other')));
        await tester.pumpAndSettle();
        expect(find.text('Weekend Linen'), findsOneWidget);
        expect(find.text('Boxed Beard'), findsNothing);
        expect(find.text('Daily Skincare Routine'), findsNothing);
      },
    );
  });

  group('FIX-03: Share / Copy actions', () {
    testWidgets(
      'BeardBarberGuideScreen copies guide text and handles clipboard failure honestly',
      (tester) async {
        String? copied;
        bool shouldFail = false;
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(SystemChannels.platform, (call) async {
              if (call.method == 'Clipboard.setData') {
                if (shouldFail) throw PlatformException(code: 'clipboard_err');
                copied = (call.arguments as Map)['text'] as String?;
              }
              return null;
            });

        final controller = BeardAdvisorController(
          profileRepository: _NoopProfileRepo(),
        );
        controller.selectGoal(BeardGoal.reshapeStyle);
        controller.selectCurrentLength(BeardCurrentLength.short);
        controller.selectCoverage(BeardCoverageOption.even);
        controller.selectAppearanceStyle(BeardAppearanceStyle.wellGroomed);
        controller.selectMaintenanceTime(BeardMaintenanceTime.moderate);
        await controller.generateRecommendation();

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: BeardBarberGuideScreen(controller: controller),
          ),
        );
        await tester.pumpAndSettle();

        await tester.tap(find.byKey(const Key('beard_barber_share_button')));
        await tester.pumpAndSettle();
        expect(copied, isNotNull);
        expect(copied, contains('Practical instructions:'));
        expect(
          find.text('Barber guide copied to clipboard so you can share it.'),
          findsOneWidget,
        );

        shouldFail = true;
        ScaffoldMessenger.of(
          tester.element(find.byType(Scaffold)),
        ).clearSnackBars();
        await tester.pump();
        await tester.tap(find.byKey(const Key('beard_barber_share_button')));
        await tester.pumpAndSettle();
        expect(
          find.text('Could not copy barber guide. Please try again.'),
          findsOneWidget,
        );

        controller.dispose();
      },
    );

    testWidgets(
      'GroomingAdvisorRoutineScreen copies routine text and handles clipboard failure honestly',
      (tester) async {
        String? copied;
        bool shouldFail = false;
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(SystemChannels.platform, (call) async {
              if (call.method == 'Clipboard.setData') {
                if (shouldFail) throw PlatformException(code: 'clipboard_err');
                copied = (call.arguments as Map)['text'] as String?;
              }
              return null;
            });

        final controller = GroomingAdvisorController(
          profileRepository: _NoopProfileRepo(),
        );
        controller.toggleFocusArea(GroomingFocusArea.skinCare);
        controller.selectSkinType(SkinTypeOption.normal);
        controller.selectAvailableTime(GroomingTimeBudget.balanced);
        await controller.generateRoutine();

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: GroomingAdvisorRoutineScreen(controller: controller),
          ),
        );
        await tester.pumpAndSettle();

        await tester.tap(
          find.byKey(const Key('grooming_share_routine_button')),
        );
        await tester.pumpAndSettle();
        expect(copied, isNotNull);
        expect(copied, contains('Daily routine:'));
        expect(
          find.text(
            'Grooming routine copied to clipboard so you can share it.',
          ),
          findsOneWidget,
        );

        shouldFail = true;
        ScaffoldMessenger.of(
          tester.element(find.byType(Scaffold)),
        ).clearSnackBars();
        await tester.pump();
        await tester.tap(
          find.byKey(const Key('grooming_share_routine_button')),
        );
        await tester.pumpAndSettle();
        expect(
          find.text('Could not copy grooming routine. Please try again.'),
          findsOneWidget,
        );

        controller.dispose();
      },
    );

    testWidgets(
      'SavedLookDetailsScreen copies Saved Beard Look Details and Grooming Routine Details',
      (tester) async {
        String? copied;
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(SystemChannels.platform, (call) async {
              if (call.method == 'Clipboard.setData') {
                copied = (call.arguments as Map)['text'] as String?;
              }
              return null;
            });

        final savedBeard = SavedLookItem(
          id: 'saved-beard-1',
          title: 'Light Designer Stubble',
          sourceContext: 'grooming',
          snapshot: const {
            'advisorKind': 'beard',
            'description': 'Clean 3mm stubble',
            'beardAdvisorSnapshot': {
              'overallAppearance': 'Even low-bulk finish',
              'barberGuide': {
                'practicalInstructions': ['Trim to 3mm'],
              },
            },
          },
          createdAt: DateTime(2026, 12, 10),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: SavedLookDetailsScreen(look: savedBeard),
          ),
        );
        await tester.pumpAndSettle();

        await tester.ensureVisible(
          find.byKey(const Key('saved_look_share_button')),
        );
        await tester.tap(find.byKey(const Key('saved_look_share_button')));
        await tester.pumpAndSettle();
        expect(copied, contains('Light Designer Stubble'));
        expect(copied, contains('Trim to 3mm'));
        expect(
          find.text('Beard look copied to clipboard so you can share it.'),
          findsOneWidget,
        );

        final savedGrooming = SavedLookItem(
          id: 'saved-groom-1',
          title: 'Balanced Skin Routine',
          sourceContext: 'grooming',
          snapshot: const {
            'advisorKind': 'grooming',
            'description': 'Simple AM/PM routine',
            'groomingAdvisorSnapshot': {
              'dailySteps': [
                {'title': 'Cleanse', 'instructions': 'Use gentle cleanser'},
              ],
            },
          },
          createdAt: DateTime(2026, 12, 10),
        );

        ScaffoldMessenger.of(
          tester.element(find.byType(Scaffold)),
        ).clearSnackBars();
        await tester.pump();

        await tester.pumpWidget(
          MaterialApp(
            theme: FansivibeTheme.lightTheme,
            home: SavedLookDetailsScreen(
              key: const Key('grooming_details'),
              look: savedGrooming,
            ),
          ),
        );
        await tester.pumpAndSettle();

        await tester.ensureVisible(
          find.byKey(const Key('saved_look_share_button')),
        );
        await tester.tap(find.byKey(const Key('saved_look_share_button')));
        await tester.pumpAndSettle();
        expect(copied, contains('Balanced Skin Routine'));
        expect(copied, contains('Use gentle cleanser'));
        expect(
          find.text(
            'Grooming routine copied to clipboard so you can share it.',
          ),
          findsOneWidget,
        );
      },
    );
  });
}
