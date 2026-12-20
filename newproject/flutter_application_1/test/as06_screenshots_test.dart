import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_controller.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_direction_screen.dart';
import 'package:fansivibe/features/beard_advisor/presentation/beard_goal_screen.dart';
import 'package:fansivibe/features/events/data/event_models.dart';
import 'package:fansivibe/features/events/data/events_repository.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_advisor_routine_screen.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/grooming_focus_screen.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/stylist/presentation/stylist_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _NoopProfileRepo extends UserProfileRepositoryImpl {
  @override
  Future<UserProfile?> fetchProfile({bool forceRefresh = false}) async => null;
}

class _FakeWardrobeRepo implements WardrobeRepository {
  @override
  Future<List<WardrobeItemData>> listItems({
    String? category,
    String? color,
    String? sortBy,
    String? order,
    int page = 1,
    int pageSize = 50,
  }) async => const [];

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeEventsRepo implements EventsRepository {
  @override
  Future<EventListPage> listEvents({
    String? fromDate,
    String sort = 'event_date',
    String order = 'asc',
    int page = 1,
    int pageSize = 20,
  }) async => const EventListPage(items: [], total: 0, page: 1, pageSize: 20);

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

Future<void> _saveCapture(
  WidgetTester tester,
  GlobalKey key,
  String filename,
) async {
  await tester.runAsync(() async {
    for (final widget in tester.widgetList<Image>(find.byType(Image))) {
      await precacheImage(widget.image, key.currentContext!);
    }
  });
  await tester.pumpAndSettle();

  await tester.runAsync(() async {
    final boundary =
        key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
    final image = await boundary.toImage(pixelRatio: 2.0);
    final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
    image.dispose();
    final dir = Directory('../../docs/validation/AS06');
    if (!dir.existsSync()) dir.createSync(recursive: true);
    await File(
      '${dir.path}/$filename',
    ).writeAsBytes(bytes!.buffer.asUint8List());
  });
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUpAll(() async {
    for (final pair in [
      ('Inter', 'assets/fonts/Inter-Variable.ttf'),
      ('Noto Serif', 'assets/fonts/NotoSerif-Variable.ttf'),
      ('MaterialIcons', 'fonts/MaterialIcons-Regular.otf'),
    ]) {
      await (FontLoader(pair.$1)..addFont(rootBundle.load(pair.$2))).load();
    }
  });

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
  });

  testWidgets('verify AS06 hero assets decode cleanly', (tester) async {
    await tester.runAsync(() async {
      for (final asset in const [
        'assets/images/discover_cat_beards.jpg',
        'assets/images/discover_cat_grooming.jpg',
      ]) {
        final data = await rootBundle.load(asset);
        expect(data.lengthInBytes, greaterThan(0), reason: '$asset is empty');
        final codec = await ui.instantiateImageCodec(data.buffer.asUint8List());
        final frame = await codec.getNextFrame();
        expect(frame.image.width, greaterThan(0));
        expect(frame.image.height, greaterThan(0));
        frame.image.dispose();
        codec.dispose();
      }
    });
  });

  testWidgets('capture AS06 Beard and Grooming Advisor screenshots', (
    tester,
  ) async {
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final beardController = BeardAdvisorController(
      profileRepository: _NoopProfileRepo(),
    );
    beardController.selectGoal(BeardGoal.reshapeStyle);
    beardController.selectCurrentLength(BeardCurrentLength.short);
    beardController.selectCoverage(BeardCoverageOption.even);
    beardController.selectAppearanceStyle(BeardAppearanceStyle.wellGroomed);
    beardController.selectMaintenanceTime(BeardMaintenanceTime.moderate);
    await beardController.generateRecommendation();

    final groomingController = GroomingAdvisorController(
      profileRepository: _NoopProfileRepo(),
    );
    groomingController.toggleFocusArea(GroomingFocusArea.beardCare);
    groomingController.selectSkinType(SkinTypeOption.combination);
    groomingController.selectAvailableTime(GroomingTimeBudget.balanced);
    await groomingController.generateRoutine();

    final darkColors = ColorScheme.fromSeed(
      seedColor: const Color(0xFF204735),
      brightness: Brightness.dark,
    );
    final darkTheme = ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      colorScheme: darkColors,
      fontFamily: 'Inter',
    );

    Future<void> captureScreen(
      Widget screen,
      String filename, {
      double width = 390,
      double height = 844,
      ThemeMode themeMode = ThemeMode.light,
    }) async {
      tester.view.physicalSize = Size(width, height);
      tester.view.devicePixelRatio = 1.0;
      final key = GlobalKey();
      await tester.pumpWidget(
        MaterialApp(
          debugShowCheckedModeBanner: false,
          theme: FansivibeTheme.lightTheme,
          darkTheme: darkTheme,
          themeMode: themeMode,
          home: RepaintBoundary(key: key, child: screen),
        ),
      );
      await tester.pumpAndSettle();
      await _saveCapture(tester, key, filename);
    }

    // 390px Light mode required captures
    await captureScreen(
      BeardGoalScreen(controller: beardController),
      'beard_goal_390.png',
    );
    await captureScreen(
      BeardDirectionScreen(controller: beardController),
      'beard_direction_390.png',
    );
    await captureScreen(
      GroomingFocusScreen(controller: groomingController),
      'grooming_focus_390.png',
    );
    await captureScreen(
      GroomingAdvisorRoutineScreen(controller: groomingController),
      'grooming_routine_390.png',
    );

    // Both entry cards together on StylistScreen (390px light)
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1.0;
    final stylistKey = GlobalKey();
    final stylistScroll = ScrollController();
    await tester.pumpWidget(
      MaterialApp(
        debugShowCheckedModeBanner: false,
        theme: FansivibeTheme.lightTheme,
        home: RepaintBoundary(
          key: stylistKey,
          child: StylistScreen(
            wardrobeRepository: _FakeWardrobeRepo(),
            eventsRepository: _FakeEventsRepo(),
            scrollController: stylistScroll,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Grooming Advisor'));
    await tester.pumpAndSettle();
    expect(find.text('Beard Advisor'), findsOneWidget);
    expect(find.text('Grooming Advisor'), findsOneWidget);
    await _saveCapture(tester, stylistKey, 'stylist_entry_cards_390.png');
    stylistScroll.dispose();

    // Dark-mode captures for each advisor (390px)
    await captureScreen(
      BeardGoalScreen(controller: beardController),
      'beard_goal_390_dark.png',
      themeMode: ThemeMode.dark,
    );
    await captureScreen(
      GroomingFocusScreen(controller: groomingController),
      'grooming_focus_390_dark.png',
      themeMode: ThemeMode.dark,
    );

    // 320px and 430px responsive checks
    await captureScreen(
      BeardGoalScreen(controller: beardController),
      'beard_goal_320.png',
      width: 320,
    );
    await captureScreen(
      BeardGoalScreen(controller: beardController),
      'beard_goal_430.png',
      width: 430,
    );
    await captureScreen(
      GroomingFocusScreen(controller: groomingController),
      'grooming_focus_320.png',
      width: 320,
    );
    await captureScreen(
      GroomingFocusScreen(controller: groomingController),
      'grooming_focus_430.png',
      width: 430,
    );

    beardController.dispose();
    groomingController.dispose();
  });
}
