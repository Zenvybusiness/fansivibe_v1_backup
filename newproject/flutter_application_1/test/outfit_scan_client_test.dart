import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

Future<void> _initPrefs() async {
  SharedPreferences.setMockInitialValues({});
  LocalStorage.init(prefs: await SharedPreferences.getInstance());
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    await _initPrefs();
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  tearDown(() async {
    AuthSession.resetForTest();
    await AuthSession.clearSession();
  });

  group('OutfitScanClient Canonical Configuration & D-AUTH-1 Auth', () {
    test('baseUrl uses canonical configuration with fallback', () {
      expect(OutfitScanClient.baseUrl, isNotEmpty);
      expect(
        OutfitScanClient.baseUrl,
        anyOf(
          equals('http://localhost:8000'),
          contains('http'),
        ),
      );
    });

    test('devToken falls back to canonical default when logged out', () {
      expect(AuthSession.isAuthenticated, isFalse);
      expect(OutfitScanClient.devToken, equals('dev'));
    });

    test('devToken resolves session token when authenticated (D-AUTH-1)',
        () async {
      await AuthSession.saveSession('user-session-token-xyz');
      expect(AuthSession.isAuthenticated, isTrue);
      expect(OutfitScanClient.devToken, equals('user-session-token-xyz'));
    });
  });

  group('OutfitScanClient.submitOutfitAnalysis', () {
    test('submits multipart request with canonical url and auth header',
        () async {
      await AuthSession.saveSession('active-jwt-token');

      // Web-safe: XFile backed by temp bytes (client reads bytes, no dart:io
      // File in lib). Temp dir creation stays test-only (VM).
      final tempDir = Directory.systemTemp.createTempSync('scan_test_');
      final testFile = File('${tempDir.path}/test_outfit.jpg')
        ..writeAsBytesSync([1, 2, 3, 4]);
      final xFile = XFile(testFile.path);

      final client = OutfitScanClient(
        client: MockClient((request) async {
          expect(request.url.path, equals('/v1/analysis/outfit'));
          expect(
            request.headers['Authorization'],
            equals('Bearer active-jwt-token'),
          );
          expect(
            request.headers['content-type'],
            contains('multipart/form-data'),
          );
          return http.Response(
            jsonEncode({'run_id': 'run-outfit-abc'}),
            202,
          );
        }),
      );

      final runId = await client.submitOutfitAnalysis(xFile);
      expect(runId, equals('run-outfit-abc'));

      // Web-safe bytes path also works (Chrome Web upload).
      final bytesRunId = await client.submitOutfitAnalysisBytes(
        Uint8List.fromList([1, 2, 3, 4]),
        filename: 'test_outfit.jpg',
      );
      expect(bytesRunId, equals('run-outfit-abc'));

      // Empty bytes fail closed without network.
      final emptyRunId = await client.submitOutfitAnalysisBytes(
        Uint8List(0),
        filename: 'empty.jpg',
      );
      expect(emptyRunId, isNull);

      // Cleanup
      tempDir.deleteSync(recursive: true);
    });

    test('returns null gracefully on rejection or network failure', () async {
      final tempDir = Directory.systemTemp.createTempSync('scan_test_');
      final testFile = File('${tempDir.path}/test_outfit.jpg')
        ..writeAsBytesSync([1, 2, 3, 4]);
      final xFile = XFile(testFile.path);

      final errorClient = OutfitScanClient(
        client: MockClient((request) async {
          return http.Response(jsonEncode({'error': 'invalid media'}), 422);
        }),
      );

      final runId = await errorClient.submitOutfitAnalysis(xFile);
      expect(runId, isNull);

      tempDir.deleteSync(recursive: true);
    });
  });

  group('OutfitScanClient.submitBodyAppearanceBytes', () {
    test('posts multipart body request with owner token and key', () async {
      await AuthSession.saveSession('body-owner-token');

      final client = OutfitScanClient(
        client: MockClient((request) async {
          expect(request.url.path, equals('/v1/analysis/body-appearance'));
          expect(
            request.headers['Authorization'],
            equals('Bearer body-owner-token'),
          );
          expect(request.headers['Idempotency-Key'], equals('body-key-1'));
          expect(
            request.headers['content-type'],
            contains('multipart/form-data'),
          );
          return http.Response(jsonEncode({'run_id': 'body-run-1'}), 202);
        }),
      );

      final runId = await client.submitBodyAppearanceBytes(
        Uint8List.fromList([1, 2, 3, 4]),
        filename: 'body.png',
        idempotencyKey: 'body-key-1',
      );
      expect(runId, equals('body-run-1'));

      final empty = await client.submitBodyAppearanceBytes(
        Uint8List(0),
        filename: 'body.png',
        idempotencyKey: 'body-key-1',
      );
      expect(empty, isNull);
    });

    test('returns null on rejection and after the account changes', () async {
      await AuthSession.saveSession('body-owner-token');

      final reject = OutfitScanClient(
        client: MockClient((_) async => http.Response('{"error":"x"}', 422)),
      );
      expect(
        await reject.submitBodyAppearanceBytes(
          Uint8List.fromList([1, 2, 3, 4]),
          filename: 'body.png',
          idempotencyKey: 'body-key-2',
        ),
        isNull,
      );

      final upload = Completer<http.Response>();
      var requests = 0;
      final late = OutfitScanClient(
        client: MockClient((_) {
          requests++;
          return upload.future;
        }),
      );
      final pending = late.submitBodyAppearanceBytes(
        Uint8List.fromList([1, 2, 3, 4]),
        filename: 'body.png',
        idempotencyKey: 'body-key-3',
      );
      await AuthSession.saveSession('other-owner-token');
      upload.complete(http.Response(jsonEncode({'run_id': 'stale'}), 202));
      expect(await pending, isNull);
      expect(requests, 1);
    });
  });

  group('OutfitScanClient.getAnalysisRun', () {
    test('polls analysis run with canonical url and auth header', () async {
      await AuthSession.saveSession('poll-jwt-token');

      final client = OutfitScanClient(
        client: MockClient((request) async {
          expect(
            request.url.path,
            equals('/v1/analysis/runs/test-run-123'),
          );
          expect(
            request.headers['Authorization'],
            equals('Bearer poll-jwt-token'),
          );
          return http.Response(
            jsonEncode({
              'run_id': 'test-run-123',
              'status': 'completed',
              'result': {'score': 95},
            }),
            200,
          );
        }),
      );

      final result = await client.getAnalysisRun('test-run-123');
      expect(result.statusCode, equals(200));
      expect(result.isCompleted, isTrue);
      expect(result.data?['result']?['score'], equals(95));
    });

    test('handles 401 unauthorized canonically through AuthSession', () async {
      await AuthSession.saveSession('expired-jwt-token');
      expect(AuthSession.isAuthenticated, isTrue);

      var expiredFired = false;
      AuthSession.onSessionExpired = () {
        expiredFired = true;
      };

      final client = OutfitScanClient(
        client: MockClient((request) async {
          return http.Response(
            jsonEncode({'detail': 'Token expired'}),
            401,
          );
        }),
      );

      final result = await client.getAnalysisRun('expired-run');
      expect(result.statusCode, equals(401));
      expect(AuthSession.isAuthenticated, isFalse);
      expect(expiredFired, isTrue);
    });
  });

  group('OutfitScanClient P0 error-shape hardening (Phase 1 Step 1)', () {
    OutfitScanClient runClient(Object body, int status) {
      return OutfitScanClient(
        client: MockClient((request) async {
          final payload = body is String ? body : jsonEncode(body);
          return http.Response(payload, status);
        }),
      );
    }

    test('structured Map error resolves the typed details reason', () async {
      final client = runClient({
        'run_id': 'run-1',
        'status': 'failed',
        'error': {
          'code': 'PROCESSING_FAILURE',
          'message': "We couldn't finish this request. Please try again.",
          'details': {'run_id': 'run-1', 'reason': 'analyzer_unavailable'},
        },
      }, 200);

      final result = await client.getAnalysisRun('run-1');
      expect(result.isFailed, isTrue);
      expect(result.error, equals('analyzer_unavailable'));
    });

    test('Map error without reason falls back to message', () async {
      final client = runClient({
        'run_id': 'run-1',
        'status': 'failed',
        'error': {'code': 'PROCESSING_FAILURE', 'message': 'Broken.'},
      }, 200);

      final result = await client.getAnalysisRun('run-1');
      expect(result.isFailed, isTrue);
      expect(result.error, equals('Broken.'));
    });

    test('legacy string error passes through; other shapes yield null', () async {
      final stringClient = runClient(
        {'run_id': 'run-1', 'status': 'failed', 'error': 'boom'},
        200,
      );
      expect(
        (await stringClient.getAnalysisRun('run-1')).error,
        equals('boom'),
      );

      final intClient = runClient(
        {'run_id': 'run-1', 'status': 'failed', 'error': 42},
        200,
      );
      final intResult = await intClient.getAnalysisRun('run-1');
      expect(intResult.isFailed, isTrue);
      expect(intResult.error, isNull);
    });

    test('malformed top-level JSON resolves to the unreachable path', () async {
      final client = runClient('[1, 2, 3]', 200);

      final result = await client.getAnalysisRun('run-1');
      expect(result.statusCode, equals(0));
      expect(result.data, isNull);
    });

    test('non-string run_id resolves null instead of throwing', () async {
      final client = runClient({'run_id': 12345}, 202);

      final tempDir = Directory.systemTemp.createTempSync('scan_p0_');
      final testFile = File('${tempDir.path}/test_outfit.jpg')
        ..writeAsBytesSync([1, 2, 3, 4]);
      try {
        final runId =
            await client.submitOutfitAnalysis(XFile(testFile.path));
        expect(runId, isNull);
      } finally {
        tempDir.deleteSync(recursive: true);
      }
    });
  });

  group('Outfit-Scan Implementation Hygiene', () {
    test('no hardcoded localhost or raw dev-token in screens', () {
      final scanScreenFile =
          File('lib/features/outfit_scan/presentation/outfit_scan_screen.dart');
      final procScreenFile = File(
          'lib/features/outfit_scan/presentation/outfit_processing_screen.dart');

      if (scanScreenFile.existsSync()) {
        final content = scanScreenFile.readAsStringSync();
        expect(content.contains('http://localhost'), isFalse);
        expect(content.contains('http://127.0.0.1'), isFalse);
        expect(content.contains("effectiveToken('dev')"), isFalse);
      }

      if (procScreenFile.existsSync()) {
        final content = procScreenFile.readAsStringSync();
        expect(content.contains('http://localhost'), isFalse);
        expect(content.contains('http://127.0.0.1'), isFalse);
        expect(content.contains("effectiveToken('dev')"), isFalse);
        expect(content.contains("static const _baseUrl"), isFalse);
      }
    });

    test('sniffs PNG and WebP MIME type from magic bytes when filename has no extension', () async {
      final capturedTypes = <String>[];
      final client = OutfitScanClient(
        client: MockClient((request) async {
          capturedTypes.add(String.fromCharCodes(request.bodyBytes));
          return http.Response(jsonEncode({'run_id': 'run-mime'}), 202);
        }),
      );
      final pngBytes = Uint8List.fromList([
        0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00, 0x00, 0x00,
      ]);
      final webpBytes = Uint8List.fromList([
        0x52, 0x49, 0x46, 0x46, 0x00, 0x00, 0x00, 0x00, 0x57, 0x45, 0x42, 0x50,
      ]);

      expect(
        await client.submitGuestOutfitBytes(
          pngBytes,
          filename: 'photo',
          guestToken: 'guest-token-000000000000000000000000',
          idempotencyKey: 'k-png',
        ),
        'run-mime',
      );
      expect(
        await client.submitGuestOutfitBytes(
          webpBytes,
          filename: 'photo',
          guestToken: 'guest-token-000000000000000000000000',
          idempotencyKey: 'k-webp',
        ),
        'run-mime',
      );
      expect(capturedTypes[0], contains('content-type: image/png'));
      expect(capturedTypes[1], contains('content-type: image/webp'));
    });
  });
}
