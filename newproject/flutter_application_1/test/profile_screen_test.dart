import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/app.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/learning/data/models.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/learning/learning_summary.dart';
import 'package:fansivibe/features/profile/data/profile_mock_data.dart';
import 'package:fansivibe/features/profile/presentation/profile_screen.dart';
import 'package:fansivibe/features/profile/presentation/widgets/profile_widgets.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/user_session.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:fansivibe/features/profile/data/user_profile_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';

class _TestSummaryRepo implements LearningSummaryRepository {
  final LearningSummary? _summary;
  _TestSummaryRepo({LearningSummary? summary}) : _summary = summary;

  @override
  Future<LearningSummary?> getSummary() async => _summary;
}

class _FakeUserProfileRepository implements UserProfileRepository {
  UserProfile? profile;
  bool shouldFail;
  int fetchCalls = 0;

  _FakeUserProfileRepository({this.profile, this.shouldFail = false});

  @override
  UserProfile? get cachedProfile => profile;

  @override
  final Map<String, dynamic> pendingEdits = {};

  @override
  void recordPendingEdit({required String field, required dynamic value}) {
    pendingEdits[field] = value;
  }

  @override
  void clearPendingEdits() => pendingEdits.clear();

  @override
  void clearCache() => profile = null;

  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async {
    fetchCalls++;
    if (shouldFail) {
      throw Exception('Network error');
    }
    return profile;
  }

  @override
  Future<UserProfile?> updateStyleType(String styleType) async {
    if (shouldFail) return null;
    if (profile != null) {
      profile = profile!.copyWith(
        styleProfile: profile!.styleProfile.copyWith(styleType: styleType),
      );
    }
    return profile;
  }

  @override
  Future<UserProfile?> updateSettings(
    Map<String, dynamic> settingsPatch,
  ) async {
    if (shouldFail) return null;
    if (profile != null) {
      final merged = Map<String, dynamic>.from(profile!.settings)
        ..addAll(settingsPatch);
      profile = profile!.copyWith(settings: merged);
    }
    return profile;
  }

  @override
  Future<UserProfile?> updatePreferredOccasions(List<String> occasions) async {
    if (shouldFail) return null;
    if (profile != null) {
      final merged = Map<String, dynamic>.from(profile!.preferences);
      merged['preferredOccasions'] = occasions;
      profile = profile!.copyWith(preferences: merged);
    }
    return profile;
  }

  @override
  Future<UserProfile?> updateStyleAttributes(
    Map<String, dynamic> patch,
  ) async => profile;

  @override
  Future<UserProfile?> updatePreferenceFields(
    Map<String, dynamic> patch,
  ) async => profile;

  @override
  Future<bool> deleteAccount() async => false;
}

Widget _freshApp() {
  return FansivibeApp(
    router: GoRouter(
      initialLocation: '/home',
      routes: buildAppRoutes(adaptiveHomeEnabled: false),
    ),
  );
}

Future<void> _openStyleDetails(WidgetTester tester) async {
  final details = find.text('Style activity and details');
  await tester.ensureVisible(details);
  await tester.tap(details);
  await tester.pumpAndSettle();
}

void main() {
  group('ProfileScreen Redesign & Dynamic Behavior Tests', () {
    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      LocalStorage.init(prefs: await SharedPreferences.getInstance());
      UserSession.displayName = null;
      UserSession.hasSavedWardrobeItem = false;
      LocalStorage.savedLookIds = [];
      LearningService.instance.resetForTest();
      AuthSession.resetForTest();
      // Auth boundary: these tests exercise the authenticated Profile,
      // so they sign in. Unauthenticated rendering is covered by
      // `auth_data_boundary_test.dart`.
      await AuthSession.saveSession('profile-test-token');
    });

    tearDown(() async {
      AuthSession.resetForTest();
      await AuthSession.clearSession();
    });

    testWidgets('1. New-user Profile renders all reference sections', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_freshApp());

      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Profile'),
        ),
      );
      await tester.pumpAndSettle();
      await _openStyleDetails(tester);

      // Top level badge & neutral profile header
      expect(find.text('NOVICE'), findsOneWidget);
      expect(find.text('Style Profile'), findsNWidgets(3));
      expect(find.textContaining('NEW STYLE JOURNEY'), findsOneWidget);
      expect(find.text('Edit Profile'), findsWidgets);
      expect(find.text('Share'), findsOneWidget);

      // Current style score & global rank
      expect(find.text('CURRENT STYLE SCORE'), findsOneWidget);
      expect(find.text('--'), findsNWidgets(2));
      expect(find.text('Uncalibrated'), findsOneWidget);
      expect(find.text('+ Scan Outfit  →'), findsOneWidget);
      expect(find.text('GLOBAL RANK'), findsOneWidget);
      expect(find.text('Not Ranked'), findsOneWidget);

      // Style progress
      expect(find.text('Style Progress'), findsOneWidget);
      expect(find.text('CURRENT STATE'), findsOneWidget);
      expect(find.text('No score yet'), findsOneWidget);

      // Achievements
      expect(find.text('Achievements'), findsNWidgets(2));
      expect(find.text('0 OF 4 UNLOCKED'), findsOneWidget);

      // Saved looks
      expect(find.text('Saved Looks'), findsWidgets);
      expect(find.text('No saved looks yet'), findsNWidgets(4));
      expect(find.text('Curate First Outfit'), findsOneWidget);

      // Style DNA
      expect(find.text('Style DNA'), findsWidgets);
      expect(find.text('PENDING ASSESSMENT'), findsOneWidget);
      expect(find.text('DISCOVER MY STYLE DNA'), findsOneWidget);

      // Lower menu
      expect(find.text('PREFERENCES'), findsOneWidget);
      expect(find.text('SAVED LOOKS'), findsOneWidget);
      expect(find.text('SUBSCRIPTION'), findsOneWidget);
      expect(find.text('SUPPORT'), findsOneWidget);
      expect(find.text('SIGN OUT'), findsWidgets);
    });

    testWidgets('2. Real user name appears and fake data is never hardcoded', (
      WidgetTester tester,
    ) async {
      UserSession.displayName = 'Jordan Lee';
      await tester.pumpWidget(_freshApp());

      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Profile'),
        ),
      );
      await tester.pumpAndSettle();
      await _openStyleDetails(tester);

      expect(find.text('Jordan Lee'), findsWidgets);
      expect(find.text('J'), findsOneWidget);
      expect(find.text('@jordan_lee'), findsOneWidget);
      expect(find.textContaining('@JORDANLEE'), findsOneWidget);

      // Strictly verify fake "Alex" profile data is never hardcoded
      expect(find.text('Alex'), findsNothing);
      expect(find.text('@alex_styles'), findsNothing);
      expect(find.text('Style Seeker'), findsNothing);
      expect(find.text('Lvl 4'), findsNothing);
      expect(find.text('#128'), findsNothing);
    });

    testWidgets('3. Empty Style Score state appears correctly for new users', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(theme: ThemeData.dark(), home: const ProfileScreen()),
      );
      await tester.pumpAndSettle();
      await _openStyleDetails(tester);

      expect(find.text('CURRENT STYLE SCORE'), findsOneWidget);
      expect(find.text('--'), findsNWidgets(2));
      expect(find.text('Uncalibrated'), findsOneWidget);
      expect(find.text('+ Scan Outfit  →'), findsOneWidget);
    });

    testWidgets('4. Empty Global Rank state appears correctly for new users', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(theme: ThemeData.dark(), home: const ProfileScreen()),
      );
      await tester.pumpAndSettle();
      await _openStyleDetails(tester);

      expect(find.text('GLOBAL RANK'), findsOneWidget);
      expect(find.text('Not Ranked'), findsOneWidget);
      expect(find.text('Global ranking is not\navailable'), findsOneWidget);
    });

    testWidgets('5. Achievement locked state appears with 0 OF 4 UNLOCKED', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(theme: ThemeData.dark(), home: const ProfileScreen()),
      );
      await tester.pumpAndSettle();
      await _openStyleDetails(tester);

      expect(find.text('0 OF 4 UNLOCKED'), findsOneWidget);
      expect(find.text('COLOR'), findsOneWidget);
      expect(find.text('FIT'), findsOneWidget);
      expect(find.text('OCCASION'), findsOneWidget);
      expect(find.text('TREND'), findsOneWidget);
      expect(find.text('LOCKED'), findsNWidgets(4));
    });

    testWidgets('6. Empty Saved Looks state appears with curation CTA', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(theme: ThemeData.dark(), home: const ProfileScreen()),
      );
      await tester.pumpAndSettle();
      await _openStyleDetails(tester);

      expect(find.text('No saved looks yet'), findsNWidgets(4));
      expect(find.text('Curate First Outfit'), findsOneWidget);
      expect(find.text('EXPLORE LOOKS'), findsOneWidget);
    });

    testWidgets(
      '7. Pending Style DNA state appears with all 4 attribute cells',
      (WidgetTester tester) async {
        await tester.pumpWidget(
          MaterialApp(theme: ThemeData.dark(), home: const ProfileScreen()),
        );
        await tester.pumpAndSettle();
        await _openStyleDetails(tester);

        expect(find.text('PENDING ASSESSMENT'), findsOneWidget);
        expect(find.text('BIOMETRIC & PALETTE ARCHETYPE'), findsOneWidget);
        expect(find.text('SKIN TONE'), findsOneWidget);
        expect(find.text('FACE SHAPE'), findsOneWidget);
        expect(find.text('BODY TYPE'), findsOneWidget);
        expect(find.text('STYLE TYPE'), findsOneWidget);
        expect(find.text('Not analyzed yet'), findsNWidgets(2));
        expect(find.text('Pending setup'), findsOneWidget);
        expect(find.text('In progress'), findsOneWidget);
        expect(find.text('DISCOVER MY STYLE DNA'), findsOneWidget);
      },
    );

    testWidgets('8. Preferences empty state appears', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(theme: ThemeData.dark(), home: const ProfileScreen()),
      );
      await tester.pumpAndSettle();
      await _openStyleDetails(tester);

      expect(find.text('PREFERENCES'), findsOneWidget);
      expect(find.text('Not configured yet'), findsOneWidget);
    });

    testWidgets('9. Subscription uses real state showing FREE', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(theme: ThemeData.dark(), home: const ProfileScreen()),
      );
      await tester.pumpAndSettle();
      await _openStyleDetails(tester);

      expect(find.text('SUBSCRIPTION'), findsOneWidget);
      expect(find.text('FREE'), findsOneWidget);
    });

    testWidgets(
      '10. Wardrobe state changes propagate and unlock FIT achievement',
      (WidgetTester tester) async {
        await tester.pumpWidget(
          MaterialApp(theme: ThemeData.dark(), home: const ProfileScreen()),
        );
        await tester.pumpAndSettle();
        await _openStyleDetails(tester);

        expect(find.text('0 OF 4 UNLOCKED'), findsOneWidget);

        // Simulate adding a wardrobe item
        UserSession.hasSavedWardrobeItem = true;
        LearningService.instance.addItem(
          const WardrobeEntry(
            id: 'item-101',
            name: 'Navy Cashmere Knit',
            category: 'tops',
            color: 'Navy',
          ),
        );
        await tester.pumpAndSettle();

        // FIT and COLOR achievements should now unlock reactively
        expect(find.text('2 OF 4 UNLOCKED'), findsOneWidget);
        expect(find.text('UNLOCKED'), findsNWidgets(2));
      },
    );

    testWidgets('11. Saved Looks changes propagate reactively', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(theme: ThemeData.dark(), home: const ProfileScreen()),
      );
      await tester.pumpAndSettle();
      await _openStyleDetails(tester);

      expect(find.text('0 items'), findsOneWidget);
      expect(find.text('No saved looks yet'), findsNWidgets(4));

      // Simulate saving a look in LearningService
      LearningService.instance.addSavedLook('look-abc');
      await tester.pumpAndSettle();

      expect(find.text('1 items'), findsOneWidget);
    });

    testWidgets('12. Profile remains correct after navigation across tabs', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(_freshApp());

      // Navigate to Profile
      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Profile'),
        ),
      );
      await tester.pumpAndSettle();
      await _openStyleDetails(tester);
      expect(find.text('NOVICE'), findsOneWidget);

      // Navigate to Discover
      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Discover'),
        ),
      );
      await tester.pumpAndSettle();

      // Return to Profile
      await tester.tap(
        find.descendant(
          of: find.byType(NavigationBar),
          matching: find.text('Profile'),
        ),
      );
      await tester.pumpAndSettle();

      // Everything remains intact and rendered
      expect(find.text('NOVICE'), findsOneWidget);
      expect(find.text('Style Progress'), findsOneWidget);
      expect(find.text('Achievements'), findsNWidgets(2));
    });

    testWidgets('13. Profile remains correct after restart with stored name', (
      WidgetTester tester,
    ) async {
      LocalStorage.displayName = 'Morgan Blake';

      await tester.pumpWidget(
        MaterialApp(theme: ThemeData.dark(), home: const ProfileScreen()),
      );
      await tester.pumpAndSettle();

      expect(find.text('Morgan Blake'), findsOneWidget);
      expect(find.text('MB'), findsOneWidget);
    });

    testWidgets(
      '14. Existing users with calibrated summary render real score',
      (WidgetTester tester) async {
        final fakeRepo = _TestSummaryRepo(
          summary: const LearningSummary(
            styleScore: 82,
            streak: 4,
            recentSignals: ['Excellent balance'],
            breakdown: LearningSummaryBreakdown(
              base: 60,
              wardrobePoints: 12,
              savedPoints: 10,
              total: 82,
            ),
          ),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: ThemeData.dark(),
            home: ProfileScreen(
              displayName: 'Alexandre',
              summaryRepository: fakeRepo,
            ),
          ),
        );
        await tester.pumpAndSettle();
        await _openStyleDetails(tester);

        expect(find.text('Alexandre'), findsNWidgets(3));
        expect(find.text('82'), findsWidgets);
        expect(find.text('Current score'), findsOneWidget);
        expect(find.text('+4.2% this week'), findsNothing);
        expect(find.text('--'), findsNothing);
      },
    );

    testWidgets(
      '15. Menu actions navigate to Preferences, SavedLooks, Subscription',
      (WidgetTester tester) async {
        await tester.pumpWidget(_freshApp());

        await tester.tap(
          find.descendant(
            of: find.byType(NavigationBar),
            matching: find.text('Profile'),
          ),
        );
        await tester.pumpAndSettle();
        await _openStyleDetails(tester);

        // Test Preferences navigation
        final prefFinder = find.text('PREFERENCES');
        await tester.scrollUntilVisible(
          prefFinder,
          200,
          scrollable: find.byType(Scrollable).first,
        );
        await tester.tap(prefFinder);
        await tester.pumpAndSettle();
        expect(find.text('Style Preferences'), findsOneWidget);

        // Return to Profile
        await tester.tap(
          find.descendant(
            of: find.byType(NavigationBar),
            matching: find.text('Profile'),
          ),
        );
        await tester.pumpAndSettle();

        // Test Subscription navigation
        final subFinder = find.text('SUBSCRIPTION');
        await tester.scrollUntilVisible(
          subFinder,
          200,
          scrollable: find.byType(Scrollable).first,
        );
        await tester.tap(subFinder);
        await tester.pumpAndSettle();
        expect(find.text('Subscriptions'), findsOneWidget);
      },
    );

    testWidgets('16. Uses the approved UI-01 light theme', (tester) async {
      await tester.pumpWidget(_freshApp());

      final app = tester.widget<MaterialApp>(find.byType(MaterialApp));
      expect(app.theme?.brightness, Brightness.light);
      expect(app.theme?.scaffoldBackgroundColor, FansivibeColors.surface);
      expect(app.theme?.colorScheme.primary, FansivibeColors.primary);
    });
  });

  group('Profile Feature Widgets Tests', () {
    testWidgets('ProfileHeader renders correctly', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: const Scaffold(
            body: SingleChildScrollView(
              child: ProfileHeader(data: ProfileData.mock),
            ),
          ),
        ),
      );

      expect(find.text('Alex'), findsOneWidget);
      expect(find.text('@alex_styles'), findsOneWidget);
      expect(find.text('Member since Jan 2026'), findsOneWidget);
    });

    testWidgets('StylistLevelBadge renders with progress', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: Scaffold(
            body: StylistLevelBadge(data: ProfileData.mock.stylistLevel),
          ),
        ),
      );

      expect(find.text('Style Seeker'), findsOneWidget);
      expect(find.text('Lvl 4'), findsOneWidget);
    });

    testWidgets('ProfileStatRow renders score and rank', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: Scaffold(
            body: ProfileStatRow(score: 84, rank: ProfileData.mock.globalRank),
          ),
        ),
      );

      expect(find.text('84'), findsOneWidget);
      expect(find.text('#128'), findsOneWidget);
      expect(find.text('Style Score'), findsOneWidget);
      expect(find.text('Global Rank'), findsOneWidget);
    });

    testWidgets('StyleProgressIndicator renders correctly', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: Scaffold(
            body: StyleProgressIndicator(data: ProfileData.mock.styleProgress),
          ),
        ),
      );

      expect(find.text('XP to next level'), findsOneWidget);
      expect(find.text('3200 / 5000'), findsOneWidget);
    });

    testWidgets('AchievementGrid shows locked and unlocked', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: Scaffold(
            body: AchievementGrid(achievements: ProfileData.mock.achievements),
          ),
        ),
      );

      expect(find.text('7-Day Streak'), findsOneWidget);
      expect(find.text('Style Guru'), findsOneWidget);
      expect(find.text('Score 90+'), findsOneWidget);
      expect(find.text('20 Looks'), findsOneWidget);
      expect(find.text('Explorer'), findsOneWidget);
      expect(find.text('Trendsetter'), findsOneWidget);
    });

    testWidgets('SavedLooksRow renders looks', (WidgetTester tester) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: Scaffold(
            body: SavedLooksRow(looks: ProfileData.mock.savedLooks),
          ),
        ),
      );

      expect(find.text('Modern Minimalist'), findsOneWidget);
      expect(find.text('Weekend Casual'), findsOneWidget);
      expect(find.text('Smart Business'), findsOneWidget);
      expect(find.text('Date Night'), findsOneWidget);
    });

    testWidgets('StyleDnaCard renders all attributes', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: Scaffold(body: StyleDnaCard(data: ProfileData.mock.styleDna)),
        ),
      );

      expect(find.text('Skin Tone'), findsOneWidget);
      expect(find.text('Warm Medium'), findsOneWidget);
      expect(find.text('Face Shape'), findsOneWidget);
      expect(find.text('Oval'), findsOneWidget);
      expect(find.text('Body Type'), findsOneWidget);
      expect(find.text('Athletic'), findsOneWidget);
      expect(find.text('Style Type'), findsOneWidget);
      expect(find.text('Modern Minimalist'), findsOneWidget);
    });

    testWidgets('ProfileMenuCard renders and handles tap', (
      WidgetTester tester,
    ) async {
      bool tapped = false;
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: Scaffold(
            body: ProfileMenuCard(
              action: ProfileData.mock.menuActions.first,
              onTap: () => tapped = true,
            ),
          ),
        ),
      );

      expect(find.text('Preferences'), findsWidgets);

      await tester.tap(find.text('Preferences'));
      await tester.pump();

      expect(tapped, true);
    });

    testWidgets('ProfileMenuCard destructive action uses the error token', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: Scaffold(
            body: ProfileMenuCard(
              action: ProfileData.mock.menuActions.firstWhere(
                (action) => action.id == 'sign_out',
              ),
            ),
          ),
        ),
      );

      expect(find.text('Sign Out'), findsOneWidget);
      final icon = tester.widget<Icon>(find.byIcon(Icons.logout_rounded));
      expect(icon.color, FansivibeColors.error);
    });
  });

  group('ProfileScreen Backend Hydration Tests', () {
    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      LocalStorage.init(prefs: await SharedPreferences.getInstance());
      AuthSession.resetForTest();
      LocalStorage.pendingEphemeralResult = null;
      await AuthSession.saveSession('profile-test-token');
      UserSession.displayName = null;
      LearningService.instance.resetForTest();
    });

    tearDown(() async {
      AuthSession.resetForTest();
      await AuthSession.clearSession();
    });

    testWidgets(
      '17. ProfileScreen hydrates authoritative backend profile into Style DNA and Header',
      (WidgetTester tester) async {
        final fakeRepo = _FakeUserProfileRepository(
          profile: const UserProfile(
            displayName: 'Beatrice Portinari',
            styleProfile: UserStyleProfile(
              faceShape: 'Oval',
              skinTone: 'Olive',
              bodyType: 'Inverted Triangle',
              styleType: 'Avant-Garde',
            ),
            version: 2,
          ),
        );

        await tester.pumpWidget(
          MaterialApp(
            theme: ThemeData.dark(),
            home: ProfileScreen(
              userProfileRepository: fakeRepo,
              summaryRepository: _TestSummaryRepo(),
            ),
          ),
        );

        await tester.pumpAndSettle();
        await _openStyleDetails(tester);

        expect(find.text('Beatrice Portinari'), findsNWidgets(3));
        expect(find.textContaining('@BEATRICEPORTINARI'), findsOneWidget);
        expect(find.text('Oval'), findsNWidgets(2));
        expect(find.text('Olive'), findsNWidgets(2));
        expect(find.text('Inverted Triangle'), findsNWidgets(2));
        expect(find.text('Avant-Garde'), findsOneWidget);
        expect(find.text('ASSESSED'), findsOneWidget);
        expect(find.text('About your Style DNA'), findsOneWidget);
      },
    );

    testWidgets(
      'Style DNA shows recorded evidence without guessing confidence',
      (WidgetTester tester) async {
        final fakeRepo = _FakeUserProfileRepository(
          profile: const UserProfile(
            displayName: 'Owner',
            styleProfile: UserStyleProfile(
              faceShape: 'oval',
              skinTone: 'w02',
              bodyType: 'slim',
              hairType: 'curly',
            ),
            attributeEvidence: {
              'faceShape': UserAttributeProvenance(
                value: 'oval',
                source: 'ollama-vision-v1',
                status: 'estimated',
                confidence: 0.82,
              ),
              'skinTone': UserAttributeProvenance(value: 'w02', source: 'user'),
              'bodyType': UserAttributeProvenance(
                value: 'slim',
                source: 'user',
                confirmedByUser: true,
                confirmedAt: '2020-01-01T00:00:00Z',
              ),
              'hairType': UserAttributeProvenance(
                value: 'curly',
                source: 'legacy',
              ),
            },
            version: 2,
          ),
        );
        await tester.pumpWidget(
          MaterialApp(
            theme: ThemeData.dark(),
            home: ProfileScreen(
              userProfileRepository: fakeRepo,
              summaryRepository: _TestSummaryRepo(),
            ),
          ),
        );
        await tester.pumpAndSettle();
        await _openStyleDetails(tester);
        final disclosure = find.text('About your Style DNA');
        await tester.ensureVisible(disclosure);
        await tester.tap(disclosure);
        await tester.pumpAndSettle();

        expect(find.text('Estimated from your scan'), findsOneWidget);
        expect(find.text('Provided by you'), findsNWidgets(2));
        expect(find.text('Confirmed by you'), findsNothing);
        expect(
          find.text('Confirmation recorded, method unknown'),
          findsOneWidget,
        );
        expect(find.text('Source not recorded'), findsOneWidget);
        expect(find.text('Reported confidence 82%'), findsOneWidget);
        expect(find.textContaining('Reported confidence'), findsOneWidget);
        expect(find.textContaining('Hair density ·'), findsNothing);
        expect(find.text('DISCOVER MY STYLE DNA'), findsOneWidget);
      },
    );

    testWidgets('Style DNA correction and confirmation wait for authority', (
      tester,
    ) async {
      http.Response profile(
        String value,
        int version, {
        bool confirmed = false,
      }) {
        return http.Response(
          jsonEncode({
            'displayName': 'Owner',
            'styleProfile': {'faceShape': value},
            'version': version,
            'attributeEvidence': {
              'faceShape': {
                'value': value,
                'source': version == 3 ? 'legacy' : 'user',
                'confirmed_by_user': confirmed,
                if (confirmed) 'confirmed_at': '2026-12-02T09:00:00Z',
                if (confirmed) 'confirmation_method': 'explicit',
              },
            },
          }),
          200,
        );
      }

      final correction = Completer<http.Response>();
      final requests = <Map<String, dynamic>>[];
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'GET') return profile('Oval', 3);
            requests.add(jsonDecode(request.body) as Map<String, dynamic>);
            return requests.length == 1
                ? correction.future
                : profile('square', 5, confirmed: true);
          }),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: ProfileScreen(
            userProfileRepository: repo,
            summaryRepository: _TestSummaryRepo(),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await _openStyleDetails(tester);
      Future<void> tapLabel(String label) async {
        final target = find.text(label).last;
        await tester.ensureVisible(target);
        await tester.tap(target);
        await tester.pump();
      }

      await tapLabel('About your Style DNA');
      await tester.pumpAndSettle();
      expect(find.text('Source not recorded'), findsOneWidget);
      expect(find.text('Correct skin tone'), findsNothing);
      await tapLabel('Correct face shape');
      await tester.pumpAndSettle();
      expect(find.text('Current value: Oval'), findsOneWidget);
      expect(
        tester
            .widget<TextButton>(
              find.widgetWithText(TextButton, 'Save correction'),
            )
            .onPressed,
        isNull,
      );
      await tapLabel('Cancel');
      await tester.pumpAndSettle();
      expect(requests, isEmpty);

      await tapLabel('Correct face shape');
      await tester.pumpAndSettle();
      final dropdown = find.byType(DropdownButton<String>);
      await tester.tap(dropdown);
      await tester.pumpAndSettle();
      expect(
        find.widgetWithText(DropdownMenuItem<String>, 'Oval'),
        findsNothing,
      );
      await tapLabel('Square');
      await tester.pumpAndSettle();
      await tapLabel('Save correction');
      await tester.pump(const Duration(milliseconds: 300));
      expect(requests.single['expectedValue'], 'Oval');
      expect(requests.single['expectedVersion'], 3);
      expect(requests.single['replacementValue'], 'square');
      expect(find.byType(LinearProgressIndicator), findsOneWidget);
      expect(find.text('Face shape · Oval'), findsOneWidget);
      expect(
        tester
            .widget<TextButton>(
              find.widgetWithText(TextButton, 'Confirm face shape'),
            )
            .onPressed,
        isNull,
      );
      correction.complete(profile('square', 4));
      await tester.pumpAndSettle();
      expect(find.text('Face shape · Square'), findsOneWidget);
      expect(find.text('Correction saved.'), findsOneWidget);
      expect(find.text('Provided by you'), findsOneWidget);
      expect(find.text('Confirmed by you'), findsNothing);

      await tapLabel('Confirm face shape');
      await tester.pumpAndSettle();
      expect(requests.last, {
        'attribute': 'faceShape',
        'action': 'confirm',
        'expectedValue': 'square',
        'expectedVersion': 4,
      });
      expect(find.text('Confirmed by you'), findsOneWidget);
      expect(find.text('Confirm face shape'), findsNothing);
      expect(find.textContaining('Reported confidence'), findsNothing);
    });

    testWidgets('Style DNA reviews refreshed values and safely disposes', (
      tester,
    ) async {
      final pending = Completer<http.Response>();
      final posts = <Map<String, dynamic>>[];
      final repo = UserProfileRepositoryImpl(
        client: UserProfileClient(
          client: MockClient((request) async {
            if (request.method == 'POST') {
              posts.add(jsonDecode(request.body) as Map<String, dynamic>);
              return posts.length == 1
                  ? http.Response('{"kind":"stale_profile"}', 409)
                  : pending.future;
            }
            return http.Response(
              jsonEncode({
                'displayName': 'Owner',
                'styleProfile': {
                  'hairDensity': posts.isEmpty ? 'dense' : 'sparse',
                },
                'version': posts.isEmpty ? 3 : 4,
              }),
              200,
            );
          }),
        ),
      );
      await tester.pumpWidget(
        MaterialApp(
          theme: ThemeData.dark(),
          home: ProfileScreen(
            userProfileRepository: repo,
            summaryRepository: _TestSummaryRepo(),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await _openStyleDetails(tester);
      final disclosure = find.text('About your Style DNA');
      await tester.ensureVisible(disclosure);
      await tester.tap(disclosure);
      await tester.pumpAndSettle();
      final confirm = find.text('Confirm hair density');
      await tester.ensureVisible(confirm);
      await tester.tap(confirm);
      await tester.pumpAndSettle();
      expect(posts, hasLength(1));
      expect(posts.first['expectedValue'], 'dense');
      expect(find.text('Hair density · Sparse'), findsOneWidget);
      expect(find.textContaining('Your profile changed'), findsOneWidget);
      expect(find.text('Value confirmed.'), findsNothing);

      await tester.ensureVisible(confirm);
      await tester.tap(confirm);
      await tester.pump();
      expect(posts, hasLength(2));
      expect(posts.last['expectedValue'], 'sparse');
      expect(posts.last['expectedVersion'], 4);
      await tester.pumpWidget(const SizedBox.shrink());
      pending.complete(http.Response('{"kind":"stale_attribute"}', 409));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    });

    testWidgets(
      '18. ProfileScreen shows retry banner on network failure and falls back to cache',
      (WidgetTester tester) async {
        LocalStorage.displayName = 'Cached Persona';
        LocalStorage.userProfile = {
          'faceShape': 'Heart',
          'skinTone': 'Porcelain',
        };

        final fakeRepo = _FakeUserProfileRepository(shouldFail: true);

        await tester.pumpWidget(
          MaterialApp(
            theme: ThemeData.dark(),
            home: ProfileScreen(
              userProfileRepository: fakeRepo,
              summaryRepository: _TestSummaryRepo(),
            ),
          ),
        );

        await tester.pumpAndSettle();
        await _openStyleDetails(tester);

        expect(
          find.textContaining(
            'Could not sync profile from server. Showing local cache.',
          ),
          findsOneWidget,
        );
        expect(find.text('Heart'), findsNWidgets(2));
        expect(find.text('Porcelain'), findsNWidgets(2));
        expect(find.text('Cached Persona'), findsNWidgets(3));

        expect(fakeRepo.fetchCalls, 1);
        await tester.ensureVisible(find.text('Retry'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Retry'));
        await tester.pumpAndSettle();
        expect(fakeRepo.fetchCalls, 2);
      },
    );

    testWidgets(
      '19. ProfileScreen handles empty profile honestly with PENDING ASSESSMENT without mock fabrication',
      (WidgetTester tester) async {
        final fakeRepo = _FakeUserProfileRepository(profile: UserProfile.empty);

        await tester.pumpWidget(
          MaterialApp(
            theme: ThemeData.dark(),
            home: ProfileScreen(
              userProfileRepository: fakeRepo,
              summaryRepository: _TestSummaryRepo(),
            ),
          ),
        );

        await tester.pumpAndSettle();
        await _openStyleDetails(tester);

        expect(find.text('PENDING ASSESSMENT'), findsOneWidget);
        expect(find.text('Not analyzed yet'), findsNWidgets(2));
        expect(find.text('Pending setup'), findsOneWidget);
        expect(find.text('In progress'), findsOneWidget);
      },
    );
  });
}
