import 'dart:async';
import 'dart:convert';

import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/features/profile/presentation/body_appearance_dialog.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:image_picker/image_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

final _png = base64Decode(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jf9sAAAAASUVORK5CYII=',
);

XFile _file(String name) => XFile.fromData(_png, path: name, name: name);

Widget _host(OutfitScanClient client, Future<XFile?> Function() picker) =>
    MaterialApp(
      home: Scaffold(
        body: BodyAppearanceDialog(
          client: client,
          pickPhoto: picker,
          photoCollectionAvailable: true,
        ),
      ),
    );

http.Response _result(Map<String, dynamic> estimates) => http.Response(
  jsonEncode({
    'status': 'completed',
    'result': {
      'analysisKind': 'bodyAppearance',
      'skinBodyObservations': estimates,
    },
  }),
  200,
);

void main() {
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
    await AuthSession.saveSession('body-owner');
  });

  tearDown(AuthSession.resetForTest);

  testWidgets(
    'previews and replaces a chosen image, then shows a partial estimate',
    (tester) async {
      var picks = 0;
      var submits = 0;
      final client = OutfitScanClient(
        client: MockClient((request) async {
          if (request.method == 'POST') {
            submits++;
            expect(request.url.path, '/v1/analysis/body-appearance');
            expect(request.headers['Authorization'], 'Bearer body-owner');
            // Multipart bodies carry raw image bytes, so Request.body throws.
            final body = latin1.decode(request.bodyBytes);
            expect(body, contains('replacement.png'));
            expect(body, isNot(contains('capture_scope')));
            return http.Response('{"run_id":"body-run"}', 202);
          }
          expect(request.url.path, '/v1/analysis/runs/body-run');
          return _result({
            'bodyShape': {
              'status': 'estimated',
              'value': 'triangle',
              'limitations': ['Approximate classification.'],
            },
          });
        }),
      );
      await tester.pumpWidget(
        _host(client, () async {
          return _file(++picks == 1 ? 'first.png' : 'replacement.png');
        }),
      );
      await tester.tap(find.text('Choose photo'));
      await tester.pumpAndSettle();
      expect(find.byType(Image), findsOneWidget);
      expect(submits, 0);
      await tester.tap(find.text('Replace photo'));
      await tester.pumpAndSettle();
      expect(picks, 2);
      await tester.tap(find.text('Analyze photo'));
      await tester.pumpAndSettle();
      expect(find.text('Body shape: triangle'), findsOneWidget);
      expect(find.text('Body type: insufficient evidence'), findsOneWidget);
      expect(find.text('Approximate classification.'), findsOneWidget);
      expect(find.byType(Image), findsNothing);
      expect(submits, 1);
    },
  );

  testWidgets('retries a failed run and shows insufficient evidence', (
    tester,
  ) async {
    final keys = <String?>[];
    final client = OutfitScanClient(
      client: MockClient((request) async {
        if (request.method == 'POST') {
          keys.add(request.headers['Idempotency-Key']);
          return http.Response('{"run_id":"body-${keys.length}"}', 202);
        }
        return keys.length == 1
            ? http.Response('{"status":"failed"}', 200)
            : _result({});
      }),
    );
    await tester.pumpWidget(_host(client, () async => _file('body.png')));
    await tester.tap(find.text('Choose photo'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Analyze photo'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Analysis could not finish'), findsOneWidget);
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(
      find.text('Insufficient evidence for body estimates.'),
      findsOneWidget,
    );
    expect(keys.toSet().length, 2);
  });

  testWidgets('drops a late upload response after the account changes', (
    tester,
  ) async {
    final upload = Completer<http.Response>();
    var requests = 0;
    final client = OutfitScanClient(
      client: MockClient((_) {
        requests++;
        return upload.future;
      }),
    );
    await tester.pumpWidget(_host(client, () async => _file('body.png')));
    await tester.tap(find.text('Choose photo'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Analyze photo'));
    await tester.pump();
    expect(find.byType(LinearProgressIndicator), findsOneWidget);
    await tester.runAsync(() => AuthSession.saveSession('other-owner'));
    upload.complete(http.Response('{"run_id":"old-run"}', 202));
    await tester.pumpAndSettle();
    expect(
      find.text('Your account changed. Return to the editor.'),
      findsOneWidget,
    );
    expect(find.byType(Image), findsNothing);
    expect(requests, 1);
  });
}
