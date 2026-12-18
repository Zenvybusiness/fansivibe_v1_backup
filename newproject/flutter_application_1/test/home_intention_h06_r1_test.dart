import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/app/router/home_foundation_binding.dart';
import 'package:fansivibe/features/assistant/data/assistant_client.dart';
import 'package:fansivibe/features/assistant/domain/assistant_service.dart';
import 'package:fansivibe/features/assistant/presentation/assistant_screen.dart';
import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

const bool _capture = bool.fromEnvironment('HOME_CAPTURE');
final _boundaryKey = GlobalKey();

Future<void> _captureShot(WidgetTester t, String name) async {
  if (!_capture) return;
  await t.runAsync(() async {
    final boundary =
        _boundaryKey.currentContext!.findRenderObject()
            as RenderRepaintBoundary;
    final image = await boundary.toImage(pixelRatio: 2);
    final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
    final dir = Directory('../../docs/validation/H06_R1');
    if (!dir.existsSync()) dir.createSync(recursive: true);
    await File(
      '${dir.path}/$name.png',
    ).writeAsBytes(bytes!.buffer.asUint8List());
    image.dispose();
  });
}

class _StubHomeRepo implements HomeExperienceRepository {
  @override
  Future<HomeSummary> read(HomeSource source, HomeCustomer customer) async =>
      HomeSummary.ready(DateTime(2026, 12, 17), count: 2);
}

class _StubContextPort implements HomeContextPort {
  _StubContextPort(this.context);
  final HomeCustomerContext context;

  @override
  Future<HomeCustomerContext> readContext(HomeCustomer customer) async =>
      context;

  @override
  Future<HomeCustomerContext?> persistQuestionAnswer({
    required HomeCustomer customer,
    required HomeContextualQuestion question,
    required String value,
  }) async => null;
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
    await AuthSession.saveSession('tok-1');
  });

  tearDown(() async {
    await AuthSession.clearSession();
  });

  Future<({AssistantService service, List<Map<String, dynamic>> apiCalls})>
  mountHomeWithRouter(
    WidgetTester t, {
    required http.Response Function(Map<String, dynamic> body, int callIndex)
    onChat,
  }) async {
    t.view.devicePixelRatio = 1;
    t.view.physicalSize = const Size(390, 844);
    addTearDown(() {
      t.view.resetPhysicalSize();
      t.view.resetDevicePixelRatio();
    });

    final apiCalls = <Map<String, dynamic>>[];
    final client = AssistantClient(
      client: MockClient((request) async {
        final decoded = jsonDecode(request.body) as Map<String, dynamic>;
        apiCalls.add(decoded);
        return onChat(decoded, apiCalls.length);
      }),
    );
    final service = AssistantService(client: client);
    addTearDown(service.dispose);

    HomeCustomer currentCustomer() => (
      epoch: AuthSession.authVersion.value,
      authenticated: AuthSession.isAuthenticated,
      name: 'Avery',
    );

    final router = GoRouter(
      initialLocation: '/home',
      routes: buildAppRoutes(
        adaptiveHomeEnabled: true,
        isolatedAssistantService: service,
        isolatedHomeFoundation: () => HomeFoundationScreen(
          repository: _StubHomeRepo(),
          currentCustomer: currentCustomer,
          sessionChanges: AuthSession.authVersion,
          contextPort: _StubContextPort(
            HomeCustomerContext(
              customer: currentCustomer(),
              checkedAt: DateTime(2026, 12, 17),
              profileAvailability: HomeDependencyAvailability.ready,
              eventsAvailability: HomeDependencyAvailability.ready,
            ),
          ),
          now: () => DateTime(2026, 12, 17),
          navigate: navigateFromHome,
        ),
      ),
    );
    addTearDown(router.dispose);

    await t.pumpWidget(
      RepaintBoundary(
        key: _boundaryKey,
        child: MaterialApp.router(
          debugShowCheckedModeBanner: false,
          theme: FansivibeTheme.lightTheme,
          routerConfig: router,
        ),
      ),
    );
    await t.pumpAndSettle();
    return (service: service, apiCalls: apiCalls);
  }

  testWidgets(
    'Typing, editing, clearing, and whitespace submission never alter Home hero',
    (t) async {
      final mounted = await mountHomeWithRouter(
        t,
        onChat: (_, _) => http.Response('{"intent":"unknown","text":"?"}', 200),
      );

      expect(find.text('Revisit your saved looks'), findsOneWidget);
      expect(find.text('CURRENT INTENTION'), findsNothing);

      // Typing meaningless text without submission
      await t.enterText(
        find.byKey(const ValueKey('home-intention')),
        'dfasasasd',
      );
      await t.pump();
      await _captureShot(t, 'home-draft-meaningless');
      expect(find.text('Revisit your saved looks'), findsOneWidget);
      expect(find.text('CURRENT INTENTION'), findsNothing);

      // Editing draft
      await t.enterText(
        find.byKey(const ValueKey('home-intention')),
        'Need a clean haircut',
      );
      await t.pump();
      expect(find.text('Revisit your saved looks'), findsOneWidget);
      expect(find.text('CURRENT INTENTION'), findsNothing);

      // Clearing draft
      await t.enterText(find.byKey(const ValueKey('home-intention')), '');
      await t.pump();
      expect(find.text('Revisit your saved looks'), findsOneWidget);

      // Whitespace-only submit opens Stylist without calling backend or mutating hero
      await t.enterText(find.byKey(const ValueKey('home-intention')), '   ');
      await t.pump();
      await t.tap(find.byTooltip('Open AI Stylist'));
      await t.pumpAndSettle();
      expect(find.byType(AssistantScreen), findsOneWidget);
      expect(mounted.apiCalls, isEmpty);

      await t.binding.handlePopRoute();
      await t.pumpAndSettle();
      expect(find.text('Revisit your saved looks'), findsOneWidget);
      expect(find.text('CURRENT INTENTION'), findsNothing);
    },
  );

  testWidgets(
    'Meaningless, greeting, and unrelated inputs do not replace Home focus',
    (t) async {
      await mountHomeWithRouter(
        t,
        onChat: (body, _) {
          final messages = body['messages'] as List<dynamic>;
          final last = messages.last as Map<String, dynamic>;
          final text = last['content'] as String;
          if (text == 'hello') {
            return http.Response(
              jsonEncode({
                'intent': 'greeting',
                'text': 'Hello! How can I help?',
              }),
              200,
            );
          }
          return http.Response(
            jsonEncode({
              'intent': 'unknown',
              'text': 'I did not catch that.',
              'clarifications': [
                {'label': 'What should I wear?', 'value': 'outfit'},
              ],
            }),
            200,
          );
        },
      );

      for (final input in [
        'dfasasasd',
        'hello',
        'what is the weather on mars',
      ]) {
        await t.enterText(find.byKey(const ValueKey('home-intention')), input);
        await t.pump();
        await t.tap(find.byTooltip('Send to AI Stylist'));
        await t.pumpAndSettle();
        expect(find.byType(AssistantScreen), findsOneWidget);

        await t.binding.handlePopRoute();
        await t.pumpAndSettle();
        if (input == 'dfasasasd') {
          await _captureShot(t, 'home-after-meaningless-submit');
        }
        expect(find.text('Revisit your saved looks'), findsOneWidget);
        expect(find.text('CURRENT INTENTION'), findsNothing);
        expect(find.text(input), findsNothing);
      }
    },
  );

  testWidgets(
    'Ambiguous outfit request preserves Home until clarified in AI Stylist',
    (t) async {
      await mountHomeWithRouter(
        t,
        onChat: (_, callIndex) {
          if (callIndex == 1) {
            return http.Response(
              jsonEncode({
                'intent': 'outfit',
                'text': 'What occasion are you dressing for?',
                'clarifications': [
                  {'label': 'Office', 'value': 'office'},
                  {'label': 'Casual', 'value': 'casual'},
                ],
              }),
              200,
            );
          }
          return http.Response(
            jsonEncode({
              'intent': 'outfit',
              'text': 'Here is an office look.',
              'cards': [
                {
                  'id': 'look-1',
                  'title': 'Charcoal Blazer',
                  'subtitle': 'Office look',
                  'referenceId': 'look-1',
                },
              ],
              'outfitIntelligence': {
                'selectedItemIds': ['t1', 'b1'],
                'outfitComposition': {
                  'topIds': ['t1'],
                  'bottomIds': ['b1'],
                  'outerwearIds': <String>[],
                  'footwearIds': <String>[],
                  'accessoryIds': <String>[],
                  'styleScore': 88,
                },
                'occasion': 'office',
                'stylingRationale': 'Balanced layers',
                'compatibilityRationale': 'Fits office dress code',
                'confidence': 0.9,
                'explanation': 'Office ready',
                'dataAvailability': 'full',
              },
            }),
            200,
          );
        },
      );

      // Submit ambiguous outfit request
      await t.enterText(
        find.byKey(const ValueKey('home-intention')),
        'I need an outfit',
      );
      await t.pump();
      await t.tap(find.byTooltip('Send to AI Stylist'));
      await t.pumpAndSettle();

      // Clarify inside AI Stylist
      expect(find.text('Office'), findsOneWidget);
      await t.tap(find.text('Office'));
      await t.pumpAndSettle();

      // Return to Home -> now updated with validated customer-facing title
      await t.binding.handlePopRoute();
      await t.pumpAndSettle();
      await _captureShot(t, 'home-validated-intention');
      expect(find.text('CURRENT INTENTION'), findsOneWidget);
      expect(find.text('Outfit direction for office & work'), findsOneWidget);
      expect(find.text('I need an outfit'), findsNothing);
    },
  );

  testWidgets(
    'AI failure preserves previous valid state and retry updates Home on recovery',
    (t) async {
      var calls = 0;
      await mountHomeWithRouter(
        t,
        onChat: (_, _) {
          calls++;
          if (calls == 1) return http.Response('', 503);
          return http.Response(
            jsonEncode({
              'intent': 'hairstyle',
              'text': 'Your top pick is Textured Crop.',
              'cards': [
                {
                  'id': 'hair-1',
                  'title': 'Textured Crop',
                  'subtitle': 'Clean sides',
                  'referenceId': 'textured_crop',
                },
              ],
            }),
            200,
          );
        },
      );

      await t.enterText(
        find.byKey(const ValueKey('home-intention')),
        'Suggest a haircut for oval face',
      );
      await t.pump();
      await t.tap(find.byTooltip('Send to AI Stylist'));
      await t.pumpAndSettle();

      expect(find.text('Retry request'), findsOneWidget);

      await t.tap(find.text('Retry request'));
      await t.pumpAndSettle();
      await t.binding.handlePopRoute();
      await t.pumpAndSettle();

      expect(find.text('CURRENT INTENTION'), findsOneWidget);
      expect(find.text('Hairstyle: Textured Crop'), findsOneWidget);
      expect(find.text('Suggest a haircut for oval face'), findsNothing);
    },
  );

  test('Validations, account switching, and logout isolation', () async {
    var customer = (epoch: 1, authenticated: true, name: 'Avery');
    final session = ValueNotifier<int>(1);
    addTearDown(session.dispose);

    final controller = HomeExperienceController(
      repository: _StubHomeRepo(),
      currentCustomer: () => customer,
      sessionChanges: session,
    );
    addTearDown(controller.dispose);
    await controller.refresh();

    // Validated wardrobe intention
    controller.applyStylistOutcome(
      const StylistOutcome(
        intent: 'wardrobe',
        epoch: 1,
        hasCards: true,
        occasion: 'formal',
      ),
    );
    expect(controller.experience.hero.label, 'CURRENT INTENTION');
    expect(
      controller.experience.hero.title,
      'Wardrobe outfit for formal events',
    );
    expect(
      controller.experience.hero.action.destination,
      HomeDestination.wardrobe,
    );

    // Editing draft afterwards does not clear validated intention
    controller.updateIntentionDraft('dfasasasd');
    expect(
      controller.experience.hero.title,
      'Wardrobe outfit for formal events',
    );

    // Account switch clears validated intention and rejects stale epoch outcomes
    customer = (epoch: 2, authenticated: true, name: 'Jordan');
    session.value = 2;
    expect(controller.experience.intention, isNull);
    expect(controller.experience.hero.title, 'Quiet luxury');

    controller.applyStylistOutcome(
      const StylistOutcome(
        intent: 'hairstyle',
        epoch: 1,
        hasCards: true,
        primaryCardTitle: 'Stale Cut',
      ),
    );
    expect(controller.experience.intention, isNull);

    // Logout clears state and rejects unauthenticated outcomes
    controller.applyStylistOutcome(
      const StylistOutcome(
        intent: 'grooming',
        epoch: 2,
        hasCards: true,
        primaryCardTitle: 'Short Beard',
      ),
    );
    expect(controller.experience.hero.title, 'Grooming: Short Beard');

    customer = (epoch: 3, authenticated: false, name: 'Guest');
    session.value = 3;
    expect(controller.experience.intention, isNull);
    expect(controller.experience.hero.title, 'Quiet luxury');
  });

  test(
    'Intention completion, cancellation, replacement, and outdated handling',
    () async {
      var currentTime = DateTime(2026, 12, 17, 10, 0);
      final customer = (epoch: 1, authenticated: true, name: 'Avery');
      final session = ValueNotifier<int>(1);
      addTearDown(session.dispose);

      final controller = HomeExperienceController(
        repository: _StubHomeRepo(),
        currentCustomer: () => customer,
        sessionChanges: session,
        now: () => currentTime,
      );
      addTearDown(controller.dispose);
      await controller.refresh();

      // 1. Validated intention applied
      final seq1 = controller.nextIntentionSequence();
      controller.applyStylistOutcome(
        StylistOutcome(
          intent: 'hairstyle',
          epoch: 1,
          sequence: seq1,
          hasCards: true,
          primaryCardTitle: 'Textured Crop',
        ),
      );
      expect(controller.experience.hero.title, 'Hairstyle: Textured Crop');

      // 2. Replacement by another valid intention
      final seq2 = controller.nextIntentionSequence();
      controller.applyStylistOutcome(
        StylistOutcome(
          intent: 'grooming',
          epoch: 1,
          sequence: seq2,
          hasCards: true,
          primaryCardTitle: 'Short Beard',
        ),
      );
      expect(controller.experience.hero.title, 'Grooming: Short Beard');

      // Non-actionable outcome does not replace active intention
      controller.applyStylistOutcome(
        const StylistOutcome(
          intent: 'clarify',
          epoch: 1,
          hasClarifications: true,
        ),
      );
      expect(controller.experience.hero.title, 'Grooming: Short Beard');

      // 3. Completion clears intention and reverts to fallback
      controller.completeValidatedIntention();
      expect(controller.experience.intention, isNull);
      expect(controller.experience.hero.title, 'Quiet luxury');

      // 4. Cancellation clears intention without mutating saved state
      final seq3 = controller.nextIntentionSequence();
      controller.applyStylistOutcome(
        StylistOutcome(
          intent: 'wardrobe',
          epoch: 1,
          sequence: seq3,
          hasCards: true,
          occasion: 'casual',
        ),
      );
      expect(
        controller.experience.hero.title,
        'Wardrobe outfit for casual wear',
      );
      controller.cancelValidatedIntention();
      expect(controller.experience.intention, isNull);
      expect(controller.experience.hero.title, 'Quiet luxury');

      // 5. Outdated intention handling (> 24 hours)
      final seq4 = controller.nextIntentionSequence();
      controller.applyStylistOutcome(
        StylistOutcome(
          intent: 'outfit',
          epoch: 1,
          sequence: seq4,
          hasCards: true,
          occasion: 'office',
        ),
      );
      expect(
        controller.experience.hero.title,
        'Outfit direction for office & work',
      );

      currentTime = currentTime.add(const Duration(hours: 25));
      expect(controller.validatedIntention, isNull);
      expect(controller.experience.intention, isNull);
      expect(controller.experience.hero.title, 'Quiet luxury');
    },
  );

  test(
    'Delayed AI responses cannot overwrite a newer valid intention or cleared state',
    () async {
      final customer = (epoch: 1, authenticated: true, name: 'Avery');
      final session = ValueNotifier<int>(1);
      addTearDown(session.dispose);

      final controller = HomeExperienceController(
        repository: _StubHomeRepo(),
        currentCustomer: () => customer,
        sessionChanges: session,
        now: () => DateTime(2026, 12, 17, 10, 0),
      );
      addTearDown(controller.dispose);
      await controller.refresh();

      // Request 1 issued first, Request 2 issued second and completes first
      final seq1 = controller.nextIntentionSequence();
      final seq2 = controller.nextIntentionSequence();

      controller.applyStylistOutcome(
        StylistOutcome(
          intent: 'hairstyle',
          epoch: 1,
          sequence: seq2,
          hasCards: true,
          primaryCardTitle: 'Textured Crop',
        ),
      );
      expect(controller.experience.hero.title, 'Hairstyle: Textured Crop');

      // Delayed response from Request 1 arrives later -> must NOT overwrite
      controller.applyStylistOutcome(
        StylistOutcome(
          intent: 'grooming',
          epoch: 1,
          sequence: seq1,
          hasCards: true,
          primaryCardTitle: 'Stale Beard',
        ),
      );
      expect(controller.experience.hero.title, 'Hairstyle: Textured Crop');

      // Request 3 issued, then user cancels before it arrives -> delayed response rejected
      final seq3 = controller.nextIntentionSequence();
      controller.cancelValidatedIntention();
      controller.applyStylistOutcome(
        StylistOutcome(
          intent: 'outfit',
          epoch: 1,
          sequence: seq3,
          hasCards: true,
          occasion: 'formal',
        ),
      );
      expect(controller.experience.intention, isNull);
      expect(controller.experience.hero.title, 'Quiet luxury');
    },
  );

  test(
    'Contextual relevance of hero images, titles, descriptions, and actions',
    () async {
      final customer = (epoch: 1, authenticated: true, name: 'Avery');
      final session = ValueNotifier<int>(1);
      addTearDown(session.dispose);

      final controller = HomeExperienceController(
        repository: _StubHomeRepo(),
        currentCustomer: () => customer,
        sessionChanges: session,
        now: () => DateTime(2026, 12, 17, 10, 0),
      );
      addTearDown(controller.dispose);
      await controller.refresh();

      // Hairstyle
      controller.applyStylistOutcome(
        const StylistOutcome(
          intent: 'hairstyle',
          epoch: 1,
          hasCards: true,
          primaryCardTitle: 'Classic Taper',
        ),
      );
      var hero = controller.experience.hero;
      expect(hero.imageAsset, 'assets/images/ui04a-component-references.webp');
      expect(hero.title, 'Hairstyle: Classic Taper');
      expect(hero.description, contains('hairstyle shapes'));
      expect(hero.ctaLabel, 'Open Hairstyle');
      expect(hero.action.destination, HomeDestination.hairstyle);

      // Grooming
      controller.applyStylistOutcome(
        const StylistOutcome(
          intent: 'grooming',
          epoch: 1,
          hasCards: true,
          primaryCardTitle: 'Clean Stubble',
        ),
      );
      hero = controller.experience.hero;
      expect(hero.imageAsset, 'assets/images/ui04a-grooming-references.webp');
      expect(hero.title, 'Grooming: Clean Stubble');
      expect(hero.description, contains('grooming'));
      expect(hero.ctaLabel, 'Open Grooming');
      expect(hero.action.destination, HomeDestination.grooming);

      // Wardrobe (casual -> wardrobe editorial image)
      controller.applyStylistOutcome(
        const StylistOutcome(
          intent: 'wardrobe',
          epoch: 1,
          hasCards: true,
          occasion: 'casual',
        ),
      );
      hero = controller.experience.hero;
      expect(hero.imageAsset, 'assets/images/wp3_wardrobe_layers_v1_768.webp');
      expect(hero.title, 'Wardrobe outfit for casual wear');
      expect(hero.description, contains('pieces you already own'));
      expect(hero.ctaLabel, 'Open Wardrobe');
      expect(hero.action.destination, HomeDestination.wardrobe);

      // Outfit (office -> interview-ready image)
      controller.applyStylistOutcome(
        const StylistOutcome(
          intent: 'outfit',
          epoch: 1,
          hasCards: true,
          occasion: 'office',
        ),
      );
      hero = controller.experience.hero;
      expect(hero.imageAsset, 'assets/images/ui04a-interview-ready.webp');
      expect(hero.title, 'Outfit direction for office & work');
      expect(hero.description, contains('office & work'));
      expect(hero.ctaLabel, 'Build an Outfit');
      expect(hero.action.destination, HomeDestination.outfit);

      // Outfit (date -> editorial references image)
      controller.applyStylistOutcome(
        const StylistOutcome(
          intent: 'outfit',
          epoch: 1,
          hasCards: true,
          occasion: 'date',
        ),
      );
      hero = controller.experience.hero;
      expect(hero.imageAsset, 'assets/images/ui04a-editorial-references.webp');
      expect(hero.title, 'Outfit direction for date night');
      expect(hero.description, contains('date night'));
      expect(hero.ctaLabel, 'Build an Outfit');
      expect(hero.action.destination, HomeDestination.outfit);
    },
  );

  testWidgets(
    'Mounted sequential replacement and async delayed AssistantService response',
    (t) async {
      await mountHomeWithRouter(
        t,
        onChat: (_, callIndex) {
          if (callIndex == 1) {
            return http.Response(
              jsonEncode({
                'intent': 'grooming',
                'text': 'Initial grooming',
                'cards': [
                  {'id': 'g1', 'title': 'Short Beard', 'subtitle': 'Initial'},
                ],
              }),
              200,
            );
          }
          return http.Response(
            jsonEncode({
              'intent': 'hairstyle',
              'text': 'Your top pick is Textured Crop.',
              'cards': [
                {'id': 'h1', 'title': 'Textured Crop', 'subtitle': 'New'},
              ],
            }),
            200,
          );
        },
      );

      await t.enterText(
        find.byKey(const ValueKey('home-intention')),
        'Beard style',
      );
      await t.pump();
      await t.tap(find.byTooltip('Send to AI Stylist'));
      await t.pumpAndSettle();
      await t.binding.handlePopRoute();
      await t.pumpAndSettle();
      expect(find.text('Grooming: Short Beard'), findsOneWidget);

      await t.enterText(
        find.byKey(const ValueKey('home-intention')),
        'Haircut style',
      );
      await t.pump();
      await t.tap(find.byTooltip('Send to AI Stylist'));
      await t.pumpAndSettle();
      await t.binding.handlePopRoute();
      await t.pumpAndSettle();
      expect(find.text('Hairstyle: Textured Crop'), findsOneWidget);
      expect(find.text('Grooming: Short Beard'), findsNothing);
    },
  );

  test(
    'AssistantService generation guard drops delayed response on newer request',
    () async {
      final firstCompleter = Completer<http.Response>();
      final secondCompleter = Completer<http.Response>();
      var calls = 0;

      final client = AssistantClient(
        client: MockClient((_) {
          calls++;
          return calls == 1 ? firstCompleter.future : secondCompleter.future;
        }),
      );
      final service = AssistantService(client: client);
      addTearDown(service.dispose);

      final epoch = AuthSession.authVersion.value;
      final customer = (epoch: epoch, authenticated: true, name: 'Avery');
      final session = ValueNotifier<int>(epoch);
      addTearDown(session.dispose);
      final controller = HomeExperienceController(
        repository: _StubHomeRepo(),
        currentCustomer: () => customer,
        sessionChanges: session,
      );
      addTearDown(controller.dispose);
      await controller.refresh();

      // Start delayed request 1
      final seq1 = controller.nextIntentionSequence();
      final f1 = service.sendRequested(
        StylistRequest(
          StylistTask.ask,
          'Beard style',
          epoch,
          sequence: seq1,
          onOutcome: controller.applyStylistOutcome,
        ),
      );

      // Clear/reset service (simulating new session/request) and issue request 2
      service.clear();
      final seq2 = controller.nextIntentionSequence();
      final f2 = service.sendRequested(
        StylistRequest(
          StylistTask.ask,
          'Haircut style',
          epoch,
          sequence: seq2,
          onOutcome: controller.applyStylistOutcome,
        ),
      );

      // Request 2 completes first
      secondCompleter.complete(
        http.Response(
          jsonEncode({
            'intent': 'hairstyle',
            'text': 'Textured Crop',
            'cards': [
              {'id': 'h1', 'title': 'Textured Crop', 'subtitle': 'New'},
            ],
          }),
          200,
        ),
      );
      await f2;
      expect(controller.experience.hero.title, 'Hairstyle: Textured Crop');

      // Delayed Request 1 resolves afterwards -> must NOT overwrite
      firstCompleter.complete(
        http.Response(
          jsonEncode({
            'intent': 'grooming',
            'text': 'Stale Beard',
            'cards': [
              {'id': 'g1', 'title': 'Stale Beard', 'subtitle': 'Old'},
            ],
          }),
          200,
        ),
      );
      await f1;
      expect(controller.experience.hero.title, 'Hairstyle: Textured Crop');
    },
  );
}
