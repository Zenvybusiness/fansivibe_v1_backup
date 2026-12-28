import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:fansivibe/features/assistant/presentation/assistant_screen.dart';
import 'package:fansivibe/features/assistant/domain/assistant_service.dart';
import 'package:fansivibe/shared/stylist_request.dart';
import 'package:fansivibe/app/router/home_foundation_binding.dart';
import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/home/presentation/home_daily_controller.dart';
import 'package:fansivibe/features/home/presentation/home_foundation_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

// Real sockets created by the mounted shell have idle timers in Flutter's
// fake clock. Close those clients explicitly before disposing the test.
class _MountedHttp extends HttpOverrides {
  final clients = <HttpClient>[];
  @override
  HttpClient createHttpClient(SecurityContext? context) {
    final client = super.createHttpClient(context);
    clients.add(client);
    return client;
  }

  void close() {
    for (final client in clients) {
      client.close(force: true);
    }
  }
}

void main() {
  testWidgets(
    'isolated HTTP daily look, snapshot persistence, reload and removal',
    (tester) async {
      final previousPlatform = debugDefaultTargetPlatformOverride;
      debugDefaultTargetPlatformOverride = TargetPlatform.linux;
      const base = AppConfig.apiBaseUrl;
      expect(base, 'http://127.0.0.1:18080');
      expect(AppConfig.adaptiveHomeEnabled, isTrue);
      HttpOverrides.global = null;
      SharedPreferences.setMockInitialValues({});
      final client = http.Client();
      late Map<String, String> headers;
      await tester.runAsync(() async {
        LocalStorage.init(prefs: await SharedPreferences.getInstance());

        final nonce = DateTime.now().microsecondsSinceEpoch;
        final reg = await client.post(
          Uri.parse('$base/v1/auth/register'),
          headers: {
            'Content-Type': 'application/json',
            'Idempotency-Key': 'daily-$nonce',
          },
          body: jsonEncode({
            'email': 'daily-$nonce@example.com',
            'displayName': 'Daily Fixture',
            'password': 'Test-$nonce!a',
          }),
        );
        expect(reg.statusCode, anyOf(200, 201));
        final token = jsonDecode(reg.body)['accessToken'] as String;
        headers = {
          'Authorization': 'Bearer $token',
          'Content-Type': 'application/json',
        };
        await AuthSession.saveSession(token);
      });
      try {
        await tester.runAsync(() async {
          final screen = buildHomeFoundation(null) as HomeFoundationScreen;
          final daily = HomeDailyController(
            screen.dailySources!,
            screen.currentCustomer,
          );
          final owner = screen.currentCustomer();
          expect(
            (await daily.sources.today.getTodayLook()).noneAvailable,
            isTrue,
          );
          Future<void> checkTurn(
            StylistTask task,
            String message, {
            String? occasion,
            Set<String>? owned,
          }) async {
            final service = AssistantService();
            try {
              await service.sendRequested(
                StylistRequest(task, message, owner.epoch, occasion: occasion),
              );
              expect(service.failedRequest, isNull, reason: task.name);
              expect(service.messages.first.text, message);
              final answer = service.messages.last;
              expect(answer.pending, isFalse);
              expect(answer.isOffline, isFalse);
              expect(answer.text, isNotEmpty);
              if (task == StylistTask.hair) {
                expect(answer.cards.first.kind, 'hairstyle');
                expect(answer.text, contains('length'));
              }
              if (task == StylistTask.ask) expect(answer.text, isNot(message));
              if (task == StylistTask.outfit) {
                expect(answer.outfitIntelligence, isNull);
                expect(answer.text.contains('No verified catalogue'), isTrue);
              }
              if (owned != null) {
                if (owned.length < 2) {
                  expect(answer.outfitIntelligence, isNull);
                  expect(
                    answer.cards.first.title,
                    owned.isEmpty ? 'Empty Wardrobe' : 'Incomplete Wardrobe',
                  );
                } else {
                  final ids = answer.outfitIntelligence!.selectedItemIds;
                  expect(ids.length, greaterThanOrEqualTo(2));
                  expect(owned.containsAll(ids), isTrue);
                  expect(answer.cards.first.componentIds, ids);
                }
              }
            } finally {
              service.dispose();
            }
          }

          await checkTurn(StylistTask.ask, '  Hello  ');
          await checkTurn(
            StylistTask.wardrobe,
            'Use my wardrobe',
            occasion: 'casual',
            owned: {},
          );
          final update = await client.patch(
            Uri.parse('$base/v1/users/me'),
            headers: headers,
            body: jsonEncode({
              'styleType': 'Modern Classic',
              'styleProfile': {'faceShape': 'oval', 'hairType': 'curly'},
            }),
          );
          expect(update.statusCode, 200);
          final disabled = await client.post(
            Uri.parse('$base/v1/users/me/learning-controls'),
            headers: headers,
            body: jsonEncode({
              'action': 'disable',
              'expectedVersion': jsonDecode(update.body)['version'],
            }),
          );
          expect(disabled.statusCode, 200);
          expect(
            jsonDecode(disabled.body)['learningControls']['enabled'],
            false,
          );
          final actual = await screen.contextPort!.readContext(owner);
          expect(
            actual.confirmedFacts['faceShape']?.isUsableForPersonalization,
            isTrue,
          );
          expect(actual.styleType.isUsableForPersonalization, isTrue);
          await checkTurn(
            StylistTask.hair,
            'Suggest hairstyle ideas using my face shape.',
          );
          await checkTurn(
            StylistTask.outfit,
            'Build an outfit for office.',
            occasion: 'office',
          );
          final ids = <String>{};
          for (final item in [
            ('Tee', 'tops', 'black'),
            ('Jeans', 'bottoms', 'white'),
            ('Sneakers', 'footwear', 'white'),
          ]) {
            final response = await client.post(
              Uri.parse('$base/v1/wardrobe/items'),
              headers: headers,
              body: jsonEncode({
                'name': item.$1,
                'category': item.$2,
                'color': item.$3,
              }),
            );
            expect(response.statusCode, anyOf(200, 201));
            ids.add(jsonDecode(response.body)['id'] as String);
            if (ids.length == 1 || ids.length == 3) {
              await checkTurn(
                StylistTask.wardrobe,
                'Use only my wardrobe',
                occasion: 'casual',
                owned: ids,
              );
            }
          }
          await daily.refresh();
          final context = await screen.contextPort!.readContext(owner);
          final look = daily.eligible(context);
          expect(look, isNotNull);
          expect(ids.containsAll(look!.selectedItemIds), isTrue);
          expect(daily.insight, isNotEmpty);
          await daily.check(look);
          expect(daily.savedId, isNull);
          await daily.toggle(look);
          expect(daily.savedId, isNotNull);
          final saved = daily.savedId;
          await daily.check(look);
          expect(daily.savedId, saved);
          await daily.toggle(look);
          await daily.check(look);
          expect(daily.checked, isTrue);
          expect(daily.savedId, isNull);
          daily.dispose();
        });
        final sockets = _MountedHttp();
        HttpOverrides.global = sockets;
        final service = AssistantService();
        final router = GoRouter(
          initialLocation: '/home',
          routes: buildAppRoutes(isolatedAssistantService: service),
        );
        try {
          await tester.pumpWidget(
            MaterialApp.router(
              theme: FansivibeTheme.lightTheme,
              routerConfig: router,
            ),
          );
          for (var i = 0; i < 12; i++) {
            await tester.runAsync(
              () => Future<void>.delayed(const Duration(milliseconds: 100)),
            );
            await tester.pump(const Duration(milliseconds: 100));
          }
          await tester.enterText(
            find.byKey(const ValueKey('home-intention')),
            '  Hello  ',
          );
          await tester.pump();
          await tester.tap(find.byTooltip('Send to AI Stylist'));
          await tester.pump();
          for (var i = 0; i < 60; i++) {
            await tester.runAsync(
              () => Future<void>.delayed(const Duration(milliseconds: 100)),
            );
            await tester.pump(const Duration(milliseconds: 100));
            if (service.messages.length == 2 && !service.isSending) break;
          }
          await tester.pump(const Duration(milliseconds: 500));
          expect(find.byType(AssistantScreen), findsOneWidget);
          expect(service.messages.length, 2);
          expect(service.messages.first.text, '  Hello  ');
          expect(service.failedRequest, isNull);
          expect(service.messages.last.isOffline, isFalse);
          expect(service.messages.last.text, isNotEmpty);
          expect(find.text(service.messages.last.text), findsOneWidget);
        } finally {
          await tester.pumpWidget(const SizedBox.shrink());
          router.dispose();
          service.dispose();
          HttpOverrides.global = null;
          sockets.close();
          await tester.pump();
          await tester.pump(const Duration(seconds: 30));
        }
      } finally {
        await tester.runAsync(() async {
          final deleted = await client.delete(
            Uri.parse('$base/v1/users/me'),
            headers: headers,
          );
          client.close();
          await AuthSession.clearSession();
          expect(deleted.statusCode, anyOf(200, 204));
        });
        debugDefaultTargetPlatformOverride = previousPlatform;
      }
    },
    skip: !const bool.fromEnvironment('H05_5F_LIVE_HTTP'),
  );
}
