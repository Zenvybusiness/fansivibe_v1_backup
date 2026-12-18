import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:fansivibe/features/discover/data/discover_client.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/domain/discovery_edit.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discovery_edit.dart';

void main() {
  test('pair meanings and candidate cap stay distinct', () {
    expect(styleBattles.length, 6);
    expect(
      styleBattles.where((pair) => pair.scopedReaction).single.id,
      'color',
    );
    final color = styleBattles.first;
    expect(color.direction(BattleChoice.a), 'Navy overshirt');
    expect(color.direction(BattleChoice.b), 'Olive overshirt');
    expect(color.direction(BattleChoice.both), contains('and'));
    expect(color.direction(BattleChoice.neither), isNull);
    expect(color.direction(BattleChoice.skip), isNull);
    expect(qualifiesForInrCap(price: 500, currency: 'INR', cap: 500), isTrue);
    for (final invalid in [null, double.nan, -1.0, 500.01]) {
      expect(
        qualifiesForInrCap(price: invalid, currency: 'INR', cap: 500),
        isFalse,
      );
    }
    for (final currency in ['', 'USD']) {
      expect(
        qualifiesForInrCap(price: 1, currency: currency, cap: 500),
        isFalse,
      );
    }
  });

  testWidgets('optional battle skip and repeat do not become dislikes', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(800, 1200);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: DiscoveryEdit(repository: DiscoverRepositoryImpl()),
        ),
      ),
    );
    expect(find.text('Dream Outfit'), findsOneWidget);
    expect(find.text('Choose A'), findsNothing);
    await tester.tap(find.text('Style Battles'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Skip'));
    await tester.tap(find.text('Skip'));
    await tester.pumpAndSettle();
    expect(find.text('Skipped. No preference recorded.'), findsOneWidget);
    final next = find.text('Try another comparison');
    await tester.ensureVisible(next);
    await tester.tap(next);
    await tester.pumpAndSettle();
    expect(find.text('Style Battles · Pattern'), findsOneWidget);
    final neither = find.text('Neither');
    await tester.ensureVisible(neither);
    await tester.tap(neither);
    await tester.pumpAndSettle();
    expect(
      find.text('Neither look selected for this session.'),
      findsOneWidget,
    );
  });

  testWidgets('catalog cap excludes unknown, foreign and over-cap prices', (
    tester,
  ) async {
    final client = DiscoverClient(
      client: MockClient((request) async {
        expect(request.url.queryParameters['currency'], 'INR');
        expect(request.url.queryParameters['max_price'], '500.0');
        expect(request.url.queryParameters['include_synthetic'], 'false');
        return http.Response(
          jsonEncode({
            'items': [
              {
                'id': 'known',
                'title': 'Qualifying shirt',
                'price': 450,
                'currency': 'INR',
                'availability': true,
              },
              {
                'id': 'over',
                'title': 'Over cap shirt',
                'price': 501,
                'currency': 'INR',
                'availability': true,
              },
              {
                'id': 'unknown',
                'title': 'Unknown price shirt',
                'currency': 'INR',
                'availability': true,
              },
              {
                'id': 'foreign',
                'title': 'USD shirt',
                'price': 12,
                'currency': 'USD',
                'availability': true,
              },
              {
                'id': 'unclear',
                'title': 'Unknown currency shirt',
                'price': 12,
                'availability': true,
              },
            ],
          }),
          200,
        );
      }),
    );
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: DiscoveryEdit(
            repository: DiscoverRepositoryImpl(client: client),
          ),
        ),
      ),
    );
    await tester.tap(find.text('Budget Discovery'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField), '500');
    final search = find.text('Search within cap');
    await tester.ensureVisible(search);
    await tester.tap(search);
    await tester.pumpAndSettle();
    expect(find.text('Qualifying shirt'), findsOneWidget);
    expect(find.text('Over cap shirt'), findsNothing);
    expect(find.text('Unknown price shirt'), findsNothing);
    expect(find.text('USD shirt'), findsNothing);
    expect(find.text('Unknown currency shirt'), findsNothing);
  });

  testWidgets(
    'dream outfit updates explanation, saves draft and jumps to budget',
    (tester) async {
      tester.view.physicalSize = const Size(800, 1200);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DiscoveryEdit(repository: DiscoverRepositoryImpl()),
          ),
        ),
      );
      await tester.tap(find.text('Dream Outfit'));
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Brown loafers add a polished finish'),
        findsOneWidget,
      );

      await tester.tap(find.text('Brown loafers'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Off-white canvas trainers').last);
      await tester.pumpAndSettle();
      expect(
        find.textContaining('Canvas trainers keep the look relaxed'),
        findsOneWidget,
      );

      final saveLook = find.text('Save this look');
      await tester.ensureVisible(saveLook);
      await tester.tap(saveLook);
      await tester.pumpAndSettle();

      final moreAffordable = find.text('More affordable');
      await tester.ensureVisible(moreAffordable);
      await tester.tap(moreAffordable);
      await tester.pumpAndSettle();
      expect(find.text('Look expensive for less'), findsOneWidget);
    },
  );

  testWidgets(
    'style dna reveal supports disagree and clear without profile write',
    (tester) async {
      tester.view.physicalSize = const Size(800, 1200);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: DiscoveryEdit(repository: DiscoverRepositoryImpl()),
          ),
        ),
      );
      await tester.tap(find.text('Style Battles'));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Choose A'));
      await tester.tap(find.text('Choose A'));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Love this color'));
      await tester.tap(find.text('Love this color'));
      await tester.pumpAndSettle();

      await tester.ensureVisible(find.text('Reveal my session picks'));
      await tester.tap(find.text('Reveal my session picks'));
      await tester.pumpAndSettle();
      expect(find.text('Your Discovery direction'), findsOneWidget);
      expect(find.text('Navy overshirt'), findsOneWidget);
      expect(
        find.text(
          'Sign in from Profile to review or save permanent preferences.',
        ),
        findsOneWidget,
      );

      await tester.tap(find.text('Disagree'));
      await tester.pumpAndSettle();
      expect(find.text('No outfit direction selected yet.'), findsOneWidget);
    },
  );

  test(
    'WP4B contracts preserve battle eligibility, skip safety and dream outfit slots',
    () {
      expect(wp4AssetRegistry.length, 16);
      for (final asset in wp4AssetRegistry) {
        expect(asset.provenance, 'ai_generated_editorial_indian_male');
        expect(asset.responsiveVariants, [320, 640]);
        expect(asset.isIllustrative, isTrue);
      }

      final color = styleBattles.first;
      final skipContract = color.toOutcomeContract(
        choice: BattleChoice.skip,
        reactionTag: null,
        accountScoped: false,
        authVersion: 0,
      );
      expect(skipContract.comparisonId, 'wp4_battle_color_navy_olive_v1');
      expect(skipContract.isNegativeEvidence, isFalse);
      expect(skipContract.scopedAttributeSignal, isNull);
      expect(skipContract.overallLookSignal, isNull);

      final colorPick = color.toOutcomeContract(
        choice: BattleChoice.a,
        reactionTag: 'Love this color',
        accountScoped: false,
        authVersion: 0,
      );
      expect(
        colorPick.evidenceEligibility,
        BattleEvidenceEligibility.scopedAttribute,
      );
      expect(colorPick.scopedAttributeSignal, 'Navy overshirt');

      final rejected = color.toOutcomeContract(
        choice: BattleChoice.a,
        reactionTag: 'Not my style',
        accountScoped: false,
        authVersion: 0,
      );
      expect(rejected.reactionTag, 'Not my style');
      expect(rejected.scopedAttributeSignal, isNull);
      expect(rejected.overallLookSignal, isNull);
      expect(rejected.isNegativeEvidence, isFalse);

      final pattern = styleBattles[1];
      final patternPick = pattern.toOutcomeContract(
        choice: BattleChoice.both,
        reactionTag: null,
        accountScoped: true,
        authVersion: 2,
      );
      expect(
        patternPick.evidenceEligibility,
        BattleEvidenceEligibility.overallLookOnly,
      );
      expect(patternPick.scopedAttributeSignal, isNull);
      expect(patternPick.overallLookSignal, contains('and'));

      final incomplete = buildDreamOutfitContract(
        pieces: {
          'Top': 'Pale blue oxford shirt',
          'Bottom': 'Navy straight trousers',
          'Footwear': dreamUnselectedLabel,
          'Layer': 'No layer',
          'Accessory': 'Brown leather watch',
        },
        wearIntent: false,
        savedInSession: false,
        accountScoped: false,
        authVersion: 0,
      );
      expect(incomplete.isComplete, isFalse);
      expect(incomplete.missingRequiredSlots, [DreamOutfitSlot.footwear]);
      expect(
        incomplete.pieces[DreamOutfitSlot.accessory]?.targetId,
        'illustrative_accessory_brown_leather_watch',
      );
    },
  );

  testWidgets(
    'dream outfit supports accessories, incomplete state and inspiration cards',
    (tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: DiscoveryEdit(repository: DiscoverRepositoryImpl()),
            ),
          ),
        ),
      );
      await tester.tap(find.text('Explore editorial looks'));
      await tester.pumpAndSettle();
      expect(find.text('Courtyard Fusion'), findsOneWidget);
      expect(find.text('Boulevard Smart Casual'), findsOneWidget);

      await tester.tap(find.text('Courtyard Fusion'));
      await tester.pumpAndSettle();
      expect(find.text('Build your dream outfit'), findsAtLeastNWidgets(1));
      expect(find.text('Accessory'), findsOneWidget);
      expect(find.text('Brown leather watch'), findsOneWidget);
      expect(
        find.text('Illustrative draft · Complete base outfit'),
        findsOneWidget,
      );

      await tester.tap(find.text('Brown loafers'));
      await tester.pumpAndSettle();
      await tester.tap(find.text(dreamUnselectedLabel).last);
      await tester.pumpAndSettle();
      expect(find.text('Incomplete draft · Missing footwear'), findsOneWidget);
      expect(
        find.textContaining('Add footwear to complete the base outfit.'),
        findsOneWidget,
      );
    },
  );

  testWidgets(
    'style battle shows immediate takeaway and desktop layout renders cleanly',
    (tester) async {
      tester.view.physicalSize = const Size(1280, 900);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: DiscoveryEdit(repository: DiscoverRepositoryImpl()),
            ),
          ),
        ),
      );
      await tester.tap(find.text('Style Battles'));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Choose A'));
      await tester.tap(find.text('Choose A'));
      await tester.pumpAndSettle();
      expect(find.textContaining('Session takeaway:'), findsOneWidget);
      expect(find.text('Explore matching catalog looks'), findsOneWidget);
      expect(find.text('Build around this'), findsOneWidget);
    },
  );
}
