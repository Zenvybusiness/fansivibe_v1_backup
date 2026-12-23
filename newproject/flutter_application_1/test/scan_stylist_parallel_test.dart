import 'dart:async';
import 'dart:io';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/features/outfit_scan/presentation/outfit_scan_screen.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/features/outfit_scan/data/scan_stylist_client.dart';
import 'package:fansivibe/features/outfit_scan/presentation/outfit_processing_screen.dart';
import 'package:fansivibe/features/outfit_scan/presentation/scan_stylist_screen.dart';

class _ContextClient extends ScanStylistClient {
  Map<String, String> answers = {};
  int version = 0;
  bool analysisComplete = false;
  bool failSave = false;
  @override
  Future<Map<String, dynamic>?> load(String runId) async => view;
  @override
  Future<Map<String, dynamic>?> save(
    String runId,
    Map<String, String> values,
    int expected,
  ) async {
    if (failSave) return null;
    expect(expected, version);
    answers = {...values};
    version++;
    return view;
  }

  Map<String, dynamic> get view => {
    'answers': answers,
    'effectiveAnswers': answers,
    'version': version,
    'suggestions': analysisComplete
        ? const ['Observed garment and answers combined']
        : const <String>[],
    'nextQuestion': const [
      'comfort',
      'occasion',
      'style',
    ].where((key) => !answers.containsKey(key)).firstOrNull,
  };
}

class _AnalysisClient extends OutfitScanClient {
  final responses = <Completer<OutfitAnalysisRunResult>>[];
  final guestResponses = <Completer<OutfitAnalysisRunResult>>[];
  @override
  Future<OutfitAnalysisRunResult> getAnalysisRun(String runId) {
    final next = Completer<OutfitAnalysisRunResult>();
    responses.add(next);
    return next.future;
  }

  @override
  Future<OutfitAnalysisRunResult> getGuestAnalysisRun(
    String runId,
    String guestToken,
  ) {
    final next = Completer<OutfitAnalysisRunResult>();
    guestResponses.add(next);
    return next.future;
  }
}

class _UploadClient extends OutfitScanClient {
  final accepted = Completer<String?>();
  int submissions = 0;
  @override
  Future<String?> submitOutfitAnalysisBytes(
    Uint8List bytes, {
    String filename = 'outfit_scan.jpg',
    String? idempotencyKey,
  }) {
    submissions++;
    return accepted.future;
  }

  @override
  Future<String?> submitGuestOutfitBytes(
    Uint8List bytes, {
    required String filename,
    required String guestToken,
    required String idempotencyKey,
  }) {
    submissions++;
    expect(guestToken.length, greaterThanOrEqualTo(32));
    return accepted.future;
  }
}

void main() {
  testWidgets('guest upload opens stylist directly without processing route', (
    tester,
  ) async {
    SharedPreferences.setMockInitialValues({'saved_locally': true});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    addTearDown(LocalStorage.resetForTest);
    final uploader = _UploadClient();
    final bytes = File(
      'assets/images/discover_look_modern_classics.jpg',
    ).readAsBytesSync();
    final router = GoRouter(
      routes: [
        GoRoute(
          path: '/',
          builder: (_, __) => OutfitScanScreen(
            client: uploader,
            pickImage: (_) async => XFile.fromData(bytes, name: 'outfit.jpg'),
          ),
          routes: [
            GoRoute(
              path: 'stylist',
              name: RouteNames.scanStylist,
              builder: (_, __) => const Scaffold(body: Text('Stylist opened')),
            ),
          ],
        ),
      ],
    );
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    await tester.ensureVisible(find.text('Choose from Gallery'));
    await tester.tap(find.text('Choose from Gallery'));
    await tester.pump();
    await tester.ensureVisible(find.text('Analyze Photo'));
    await tester.tap(find.text('Analyze Photo'));
    await tester.pump();
    expect(uploader.submissions, 1);
    expect(find.text('Stylist opened'), findsNothing);
    uploader.accepted.complete('guest-run');
    await tester.pump();
    await tester.pump();
    expect(find.text('Stylist opened'), findsOneWidget);
    expect(find.text('Analysing Your Look'), findsNothing);
  });
  testWidgets(
    'upload acceptance opens stylist without polling for completion',
    (tester) async {
      final uploader = _UploadClient();
      final bytes = File(
        'assets/images/discover_look_modern_classics.jpg',
      ).readAsBytesSync();
      final router = GoRouter(
        routes: [
          GoRoute(
            path: '/',
            builder: (_, __) => OutfitScanScreen(
              client: uploader,
              pickImage: (_) async => XFile.fromData(bytes, name: 'outfit.jpg'),
            ),
            routes: [
              GoRoute(
                path: 'stylist',
                name: RouteNames.scanStylist,
                builder: (_, __) =>
                    const Scaffold(body: Text('Stylist opened')),
              ),
            ],
          ),
        ],
      );
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.ensureVisible(find.text('Choose from Gallery'));
      await tester.tap(find.text('Choose from Gallery'));
      await tester.pump();
      await tester.ensureVisible(find.text('Analyze Photo'));
      await tester.tap(find.text('Analyze Photo'));
      await tester.pump();
      expect(uploader.submissions, 1);
      expect(find.text('Stylist opened'), findsNothing);
      uploader.accepted.complete('run-1');
      await tester.pump();
      await tester.pump();
      expect(find.text('Stylist opened'), findsOneWidget);
    },
  );
  testWidgets(
    'answers persist while analysis runs and Continue opens processing screen when pending',
    (tester) async {
      final contextClient = _ContextClient();
      final analysisClient = _AnalysisClient();
      Object? processingExtra;
      final router = GoRouter(
        routes: [
          GoRoute(
            path: '/',
            builder: (_, __) => ScanStylistScreen(
              snapshot: const {},
              runId: 'run-1',
              client: contextClient,
              analysisClient: analysisClient,
            ),
            routes: [
              GoRoute(
                path: 'processing',
                name: RouteNames.scanProcessing,
                builder: (_, state) {
                  processingExtra = state.extra;
                  return const Scaffold(body: Text('Analysing Your Outfit'));
                },
              ),
              GoRoute(
                path: 'analysis',
                name: RouteNames.scanAnalysis,
                builder: (_, __) => const Scaffold(body: Text('Final analysis')),
              ),
            ],
          ),
        ],
      );
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.pump();
      expect(find.text('Analysing your outfit...'), findsOneWidget);
      await tester.ensureVisible(find.text('Just right'));
      await tester.pump();
      await tester.tap(find.text('Just right'));
      await tester.pump();
      await tester.ensureVisible(find.text('Work'));
      await tester.pump();
      await tester.tap(find.text('Work'));
      await tester.pump();
      await tester.ensureVisible(find.text('Minimal'));
      await tester.pump();
      await tester.tap(find.text('Minimal'));
      await tester.pump();
      await tester.ensureVisible(find.text('Too loose'));
      await tester.pump();
      await tester.tap(find.text('Too loose'));
      await tester.pump();
      expect(contextClient.answers, {
        'comfort': 'Too loose',
        'occasion': 'Work',
        'style': 'Minimal',
      });
      // Initial poll still pending; tap Continue twice to verify duplicate guard.
      await tester.ensureVisible(find.text('Continue'));
      await tester.pump();
      await tester.tap(find.text('Continue'));
      await tester.tap(find.text('Continue'), warnIfMissed: false);
      await tester.pump();
      // Complete the status check inside Continue as pending -> processing screen.
      analysisClient.responses.last.complete(
        const OutfitAnalysisRunResult(
          statusCode: 200,
          data: {'status': 'pending'},
        ),
      );
      await tester.pump();
      await tester.pump();
      expect(find.text('Analysing Your Outfit'), findsOneWidget);
      expect(find.text('Final analysis'), findsNothing);
      expect((processingExtra as dynamic).runId, 'run-1');
      expect((processingExtra as dynamic).autoOpenResult, isTrue);
      expect((processingExtra as dynamic).answers['comfort'], 'Too loose');
    },
  );
  testWidgets(
    'Continue navigates directly to result when analysis is already complete',
    (tester) async {
      final contextClient = _ContextClient();
      final analysisClient = _AnalysisClient();
      Object? received;
      final router = GoRouter(
        routes: [
          GoRoute(
            path: '/',
            builder: (_, __) => ScanStylistScreen(
              snapshot: const {},
              runId: 'run-2',
              client: contextClient,
              analysisClient: analysisClient,
            ),
            routes: [
              GoRoute(
                path: 'processing',
                name: RouteNames.scanProcessing,
                builder: (_, __) =>
                    const Scaffold(body: Text('Analysing Your Outfit')),
              ),
              GoRoute(
                path: 'analysis',
                name: RouteNames.scanAnalysis,
                builder: (_, state) {
                  received = state.extra;
                  return const Scaffold(body: Text('Final analysis'));
                },
              ),
            ],
          ),
        ],
      );
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.pump();
      contextClient.analysisComplete = true;
      analysisClient.responses.first.complete(
        const OutfitAnalysisRunResult(
          statusCode: 200,
          data: {
            'status': 'completed',
            'result': {
              'garment': {'description': 'Blue shirt'},
            },
          },
        ),
      );
      await tester.pump();
      await tester.ensureVisible(find.text('Continue'));
      await tester.pump();
      await tester.tap(find.text('Continue'));
      await tester.pump();
      await tester.pump();
      expect(find.text('Final analysis'), findsOneWidget);
      expect(find.text('Analysing Your Outfit'), findsNothing);
      expect(
        (received as dynamic).snapshot['garment']['description'],
        'Blue shirt',
      );
    },
  );
  testWidgets(
    'OutfitProcessingScreen auto-opens result when pending job completes',
    (tester) async {
      final contextClient = _ContextClient()..analysisComplete = true;
      final analysisClient = _AnalysisClient();
      Object? received;
      final router = GoRouter(
        routes: [
          GoRoute(
            path: '/',
            builder: (_, __) => OutfitProcessingScreen(
              runId: 'run-auto',
              client: analysisClient,
              stylistClient: contextClient,
              answers: const {'comfort': 'Just right', 'occasion': 'Work'},
              autoOpenResult: true,
            ),
            routes: [
              GoRoute(
                path: 'analysis',
                name: RouteNames.scanAnalysis,
                builder: (_, state) {
                  received = state.extra;
                  return const Scaffold(body: Text('Final analysis'));
                },
              ),
            ],
          ),
        ],
      );
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.pump();
      expect(find.text('Analysing Your Outfit'), findsOneWidget);
      analysisClient.responses.first.complete(
        const OutfitAnalysisRunResult(
          statusCode: 200,
          data: {
            'status': 'completed',
            'result': {
              'garment': {'description': 'White shirt'},
            },
          },
        ),
      );
      await tester.pump();
      await tester.pump();
      expect(find.text('Final analysis'), findsOneWidget);
      expect(
        (received as dynamic).snapshot['garment']['description'],
        'White shirt',
      );
      expect((received as dynamic).runId, 'run-auto');
    },
  );
  testWidgets('upload failure displays visible error with selected image', (
    tester,
  ) async {
    final uploader = _UploadClient();
    final bytes = File(
      'assets/images/discover_look_modern_classics.jpg',
    ).readAsBytesSync();
    await tester.pumpWidget(
      MaterialApp(
        home: OutfitScanScreen(
          client: uploader,
          pickImage: (_) async => XFile.fromData(bytes, name: 'outfit.jpg'),
        ),
      ),
    );
    await tester.ensureVisible(find.text('Choose from Gallery'));
    await tester.tap(find.text('Choose from Gallery'));
    await tester.pump();
    await tester.ensureVisible(find.text('Analyze Photo'));
    await tester.tap(find.text('Analyze Photo'));
    await tester.pump();
    uploader.accepted.complete(null);
    await tester.pump();
    expect(
      find.text('Could not upload your outfit. Please retry.'),
      findsOneWidget,
    );
  });
  testWidgets('failed analysis retry without image does not stay waiting', (
    tester,
  ) async {
    final contextClient = _ContextClient();
    final analysisClient = _AnalysisClient();
    await tester.pumpWidget(
      MaterialApp(
        home: ScanStylistScreen(
          snapshot: const {},
          runId: 'run-1',
          client: contextClient,
          analysisClient: analysisClient,
        ),
      ),
    );
    await tester.pump();
    analysisClient.responses.first.complete(
      const OutfitAnalysisRunResult(statusCode: 404),
    );
    await tester.pump();
    await tester.pump();
    expect(
      find.text('Outfit analysis failed. Your answers are saved.'),
      findsOneWidget,
    );
    await tester.ensureVisible(find.text('Retry analysis'));
    await tester.tap(find.text('Retry analysis'));
    await tester.pump();
    expect(find.text('Preparing your style insights...'), findsNothing);
    expect(
      find.text('Outfit analysis failed. Your answers are saved.'),
      findsOneWidget,
    );
  });

  testWidgets('answer persistence failure displays visible error on Continue', (
    tester,
  ) async {
    final contextClient = _ContextClient();
    final analysisClient = _AnalysisClient();
    final router = GoRouter(
      routes: [
        GoRoute(
          path: '/',
          builder: (_, __) => ScanStylistScreen(
            snapshot: const {},
            runId: 'run-fail-save',
            client: contextClient,
            analysisClient: analysisClient,
          ),
          routes: [
            GoRoute(
              path: 'processing',
              name: RouteNames.scanProcessing,
              builder: (_, __) =>
                  const Scaffold(body: Text('Analysing Your Outfit')),
            ),
          ],
        ),
      ],
    );
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    await tester.pump();
    await tester.ensureVisible(find.text('Just right'));
    await tester.tap(find.text('Just right'));
    await tester.pump();
    contextClient.failSave = true;
    await tester.ensureVisible(find.text('Continue'));
    await tester.tap(find.text('Continue'));
    await tester.pump();
    expect(find.text('Analysing Your Outfit'), findsNothing);
    expect(
      find.text(
        'Could not save or load your answers. Reload them before continuing.',
      ),
      findsOneWidget,
    );
  });

  testWidgets('missing job ID shows visible error on Continue', (tester) async {
    final router = GoRouter(
      routes: [
        GoRoute(
          path: '/',
          builder: (_, __) => const ScanStylistScreen(snapshot: {}),
          routes: [
            GoRoute(
              path: 'analysis',
              name: RouteNames.scanAnalysis,
              builder: (_, __) => const Scaffold(body: Text('Final analysis')),
            ),
          ],
        ),
      ],
    );
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    await tester.pump();
    await tester.ensureVisible(find.text('Continue'));
    await tester.tap(find.text('Continue'));
    await tester.pump();
    expect(find.text('Final analysis'), findsNothing);
    expect(
      find.text(
        'Could not save or load your answers. Reload them before continuing.',
      ),
      findsOneWidget,
    );
  });

  testWidgets('guest Continue routes pending job to processing screen', (
    tester,
  ) async {
    final contextClient = _ContextClient();
    final analysisClient = _AnalysisClient();
    Object? processingExtra;
    const token = 'guest-token-0123456789abcdef0123456789abcdef';
    final router = GoRouter(
      routes: [
        GoRoute(
          path: '/',
          builder: (_, __) => ScanStylistScreen(
            snapshot: const {},
            runId: 'guest-run-1',
            guestToken: token,
            client: contextClient,
            analysisClient: analysisClient,
          ),
          routes: [
            GoRoute(
              path: 'processing',
              name: RouteNames.scanProcessing,
              builder: (_, state) {
                processingExtra = state.extra;
                return const Scaffold(body: Text('Analysing Your Outfit'));
              },
            ),
          ],
        ),
      ],
    );
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    await tester.pump();
    await tester.ensureVisible(find.text('Continue'));
    await tester.tap(find.text('Continue'));
    await tester.pump();
    analysisClient.guestResponses.last.complete(
      const OutfitAnalysisRunResult(
        statusCode: 200,
        data: {'status': 'pending'},
      ),
    );
    await tester.pump();
    await tester.pump();
    expect(find.text('Analysing Your Outfit'), findsOneWidget);
    expect((processingExtra as dynamic).runId, 'guest-run-1');
    expect((processingExtra as dynamic).guestToken, token);
    expect((processingExtra as dynamic).autoOpenResult, isTrue);
  });

  testWidgets(
    'OutfitProcessingScreen shows processing indicator for processing status',
    (tester) async {
      final analysisClient = _AnalysisClient();
      await tester.pumpWidget(
        MaterialApp(
          home: OutfitProcessingScreen(
            runId: 'run-proc',
            client: analysisClient,
            autoOpenResult: true,
          ),
        ),
      );
      await tester.pump();
      analysisClient.responses.first.complete(
        const OutfitAnalysisRunResult(
          statusCode: 200,
          data: {'status': 'processing'},
        ),
      );
      await tester.pump();
      expect(find.text('Analysing outfit observations…'), findsOneWidget);
      expect(find.text('Analysis failed'), findsNothing);
      await tester.pumpWidget(const SizedBox());
    },
  );
}
