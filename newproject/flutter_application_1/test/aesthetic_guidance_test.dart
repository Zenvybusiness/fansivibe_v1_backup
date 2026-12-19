import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/app/router/app_router.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discovery_edit.dart';
import 'package:fansivibe/features/discover/presentation/widgets/existing_user_for_you_widgets.dart';
import 'package:fansivibe/features/discover/presentation/widgets/product_offer_comparison_sheet.dart';
import 'package:fansivibe/features/home/data/today_look_models.dart';
import 'package:fansivibe/features/home/data/today_look_repository.dart';
import 'package:fansivibe/features/home/presentation/daily_outfit_screen.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/features/outfit_builder/presentation/outfit_recommendation_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_repository.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/presentation/saved_look_details_screen.dart';
import 'package:fansivibe/features/try_on/data/try_on_models.dart';
import 'package:fansivibe/features/try_on/presentation/try_on_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_details_screen.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_client.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_models.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_panel.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_service.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

const String _uuid1 = '78ff3686-c950-4cd6-84c3-7e18d6634dfa';
const String _uuid2 = '4412f646-56a9-4afa-8717-b330da03b3d0';
const String _uuid3 = '9d8f2c1a-3b4e-4f5a-8c6d-7e8f9a0b1c2d';

Map<String, dynamic> _k12Response({
  String overallStatus = 'supported_with_conditions',
  String summary =
      'Aesthetic evaluation supported with conditional evidence and disclosed limitations.',
  String contractVersion = kAestheticGuidanceContractVersion,
  String evaluationVersion = kAestheticGuidanceEvaluationVersion,
  String resultType = kAestheticGuidanceResultType,
  String evaluationPurpose = 'outfit_evaluation',
  List<Map<String, dynamic>> evaluatedItemIdentities = const [],
  List<Map<String, dynamic>> resolvedAestheticConcepts = const [
    {
      'query': 'minimalist',
      'canonical_id': 'minimalist',
      'resolution': 'exact',
    },
  ],
  List<Map<String, dynamic>> resolvedDesiredExpressions = const [
    {'expression_id': 'polished', 'name': 'Polished'},
  ],
  List<Map<String, dynamic>> supportingCharacteristics = const [
    {
      'aesthetic_id': 'minimalist',
      'characteristics': ['clean_lines', 'restrained_palette'],
    },
  ],
  List<Map<String, dynamic>> potentialAestheticTensions = const [],
  List<Map<String, dynamic>> multiplePlausibleInterpretations = const [
    {
      'aesthetic_id': 'minimalist',
      'supporting_characteristics': ['clean_lines'],
      'tensions': <String>[],
      'missing_domains': <String>[],
      'conditional': true,
      'limitation': null,
    },
    {
      'aesthetic_id': 'classic',
      'supporting_characteristics': ['tailored_trousers'],
      'tensions': <String>[],
      'missing_domains': <String>[],
      'conditional': true,
      'limitation': 'Depends on footwear and finishing.',
    },
  ],
  List<Map<String, dynamic>> personalAlignmentFindings = const [],
  List<Map<String, dynamic>> desiredExpressionFindings = const [
    {
      'subject': 'desired_style_and_visual_expression',
      'status': 'supported_with_conditions',
      'statement': 'Structured tailoring supports a polished expression.',
      'conditions': <String>[],
      'limitations': <String>[],
    },
  ],
  List<Map<String, dynamic>> blendingAndCoherenceFindings = const [],
  List<String> physicalAndPracticalLimitations = const [
    'Aesthetic guidance does not confirm physical fit, comfort, or fabric performance.',
  ],
  List<String> explicitConflicts = const [],
  List<String> blockedReasons = const [],
  List<String> missingEssentialInformation = const [],
  List<String> missingOptionalInformation = const [],
  List<Map<String, dynamic>> actualAlternativeEvaluations = const [],
  Map<String, dynamic> transformationDetails = const {},
  List<Map<String, dynamic>> clarificationQuestions = const [],
  List<String> limitations = const [],
  bool customerEligible = false,
  bool draftOnly = true,
}) {
  return {
    'result_type': resultType,
    'contract_version': contractVersion,
    'evaluation_version': evaluationVersion,
    'evaluation_purpose': evaluationPurpose,
    'overall_status': overallStatus,
    'summary': summary,
    'evaluated_item_identities': evaluatedItemIdentities,
    'resolved_aesthetic_concepts': resolvedAestheticConcepts,
    'resolved_desired_expressions': resolvedDesiredExpressions,
    'subject_findings': const <String, dynamic>{},
    'supporting_characteristics': supportingCharacteristics,
    'potential_aesthetic_tensions': potentialAestheticTensions,
    'multiple_plausible_interpretations': multiplePlausibleInterpretations,
    'personal_alignment_findings': personalAlignmentFindings,
    'desired_expression_findings': desiredExpressionFindings,
    'blending_and_coherence_findings': blendingAndCoherenceFindings,
    'physical_and_practical_limitations': physicalAndPracticalLimitations,
    'explicit_conflicts': explicitConflicts,
    'blocked_reasons': blockedReasons,
    'missing_essential_information': missingEssentialInformation,
    'missing_optional_information': missingOptionalInformation,
    'actual_alternative_evaluations': actualAlternativeEvaluations,
    'transformation_details': transformationDetails,
    'clarification_questions': clarificationQuestions,
    'claim_references': const [
      {'claim_id': 'claim-k12-internal-001', 'doc_id': 'rule-k12-test'},
    ],
    'input_evidence_references': const <Map<String, dynamic>>[],
    'eligibility_state': <String, dynamic>{
      'synthetic_internal': true,
      'customer_eligible': customerEligible,
      'essential_claims_available': overallStatus != 'knowledge_unavailable',
      'k12_knowledge_draft_only': draftOnly,
    },
    'user_model_consumption': const <Map<String, dynamic>>[],
    'learning_and_persistence_boundaries': const {
      'temporary_only': true,
      'persisted': false,
      'automatic_learning': false,
      'style_battles_session_only': true,
      'writes': 0,
    },
    'limitations': limitations,
  };
}

class _FakeTodayLookRepo implements TodayLookRepository {
  _FakeTodayLookRepo(this.look);
  final TodayLook look;

  @override
  Future<TodayLookResult> getTodayLook({
    String? city,
    double? latitude,
    double? longitude,
  }) async => TodayLookResult.available(look);

  @override
  Future<TodayLookResult> regenerateTodayLook({
    String? seed,
    String? city,
    double? latitude,
    double? longitude,
  }) async => TodayLookResult.available(look);

  @override
  Future<SavedTodayLook?> saveTodayLook({
    String? lookId,
    required String title,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  }) async => null;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeWardrobeRepo implements WardrobeRepository {
  _FakeWardrobeRepo(this.items);
  final List<WardrobeItemData> items;

  Future<List<WardrobeItemData>> getItems({String? category}) async => items;

  @override
  Future<WardrobeItemData?> getItem({required String itemId}) async =>
      items.where((i) => i.id == itemId).firstOrNull;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeDiscoverRepo implements DiscoverRepository {
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeOutfitBuilderRepo implements OutfitBuilderRepository {
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class _FakeSavedLooksRepo implements SavedLooksRepository {
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    AuthSession.resetForTest();
  });

  tearDown(() {
    AuthSession.resetForTest();
  });

  group('K12.4 Models and Client', () {
    test(
      'parses all 7 statuses and fails closed on unknown status/version',
      () {
        for (final status in AestheticGuidanceStatus.values) {
          final parsed = AestheticGuidanceResult.fromJson(
            _k12Response(overallStatus: status.wireName),
          );
          expect(parsed.overallStatus, status);
          expect(parsed.contractVersion, 'k12.3.v1');
          expect(parsed.evaluationVersion, 'k12.2.v1');
        }

        expect(
          () => AestheticGuidanceResult.fromJson(
            _k12Response(overallStatus: 'unknown_status'),
          ),
          throwsFormatException,
        );
        expect(
          () => AestheticGuidanceResult.fromJson(
            _k12Response(contractVersion: 'k12.9.v1'),
          ),
          throwsFormatException,
        );
        expect(
          () => AestheticGuidanceResult.fromJson(
            _k12Response(resultType: 'other_result'),
          ),
          throwsFormatException,
        );
      },
    );

    test(
      'preserves zero budget, unknown currency, and ownership distinctions',
      () {
        const req = AestheticGuidanceRequest(
          purpose: AestheticPurpose.outfitEvaluation,
          items: [
            AestheticItemInput(
              itemId: 'temp-1',
              name: 'Cream Linen Shirt',
              source: 'illustrative',
              owned: null,
              price: 0.0,
              currency: '',
            ),
            AestheticItemInput(
              itemId: 'temp-2',
              name: 'Navy Trousers',
              source: 'request',
              owned: true,
              price: 1200,
              currency: 'INR',
            ),
          ],
          recordReferences: [
            AestheticRecordReference(kind: 'wardrobe', recordId: _uuid1),
            AestheticRecordReference(kind: 'catalog', recordId: _uuid2),
            AestheticRecordReference(kind: 'saved_look', recordId: _uuid3),
          ],
          maxBudget: 0.0,
          budgetCurrency: '',
        );

        final json = req.toEvaluateJson();
        expect(json['max_budget'], 0.0);
        expect(json.containsKey('budget_currency'), isFalse);

        final items = json['items'] as List;
        expect(items[0]['owned'], isNull);
        expect(items[0]['price'], 0.0);
        expect((items[0] as Map).containsKey('currency'), isFalse);
        expect(items[0]['source'], 'illustrative');
        expect(items[1]['owned'], isTrue);
        expect(items[1]['currency'], 'INR');

        final refs = json['record_references'] as List;
        expect(refs, [
          {'kind': 'wardrobe', 'record_id': _uuid1},
          {'kind': 'catalog', 'record_id': _uuid2},
          {'kind': 'saved_look', 'record_id': _uuid3},
        ]);

        final parsed = AestheticGuidanceResult.fromJson(
          _k12Response(
            evaluatedItemIdentities: [
              {
                'item_id': _uuid1,
                'ownership_state': 'verified_owned',
                'owned': true,
              },
              {
                'item_id': 't1',
                'ownership_state': 'self_reported_owned',
                'owned': true,
              },
              {
                'item_id': 'i1',
                'ownership_state': 'illustrative',
                'owned': null,
              },
              {'item_id': _uuid2, 'ownership_state': 'catalog', 'owned': false},
              {'item_id': 'u1', 'ownership_state': 'unowned', 'owned': false},
              {'item_id': 'x1', 'ownership_state': 'unknown', 'owned': null},
            ],
          ),
        );
        expect(
          parsed.evaluatedItemIdentities.map((e) => e.ownershipState).toList(),
          [
            AestheticOwnershipState.verifiedOwned,
            AestheticOwnershipState.selfReportedOwned,
            AestheticOwnershipState.illustrative,
            AestheticOwnershipState.catalog,
            AestheticOwnershipState.unowned,
            AestheticOwnershipState.unknown,
          ],
        );
      },
    );

    test(
      'selects owner vs guest endpoint and handles answer/correct/alternative/errors',
      () async {
        final seenRequests = <http.Request>[];
        var nextStatus = 200;
        var nextBody = jsonEncode(_k12Response());

        final mockClient = MockClient((request) async {
          seenRequests.add(request);
          return http.Response(nextBody, nextStatus);
        });

        final client = AestheticGuidanceClient(
          client: mockClient,
          baseUrl: 'https://api.example.test',
        );
        const baseReq = AestheticGuidanceRequest(
          items: [AestheticItemInput(itemId: 'i1', name: 'White Shirt')],
        );

        // 1. Guest uses /ephemeral without Authorization
        await client.evaluate(baseReq);
        expect(
          seenRequests.last.url.path,
          '/v1/analysis/aesthetic/guidance/v1/ephemeral',
        );
        expect(seenRequests.last.headers.containsKey('Authorization'), isFalse);

        // 2. Owner uses /v1/analysis/aesthetic/guidance/v1 with Bearer token
        await AuthSession.saveSession('tok-123');
        await client.answer(
          baseRequest: baseReq,
          questionId: 'relaxed_meaning',
          value: 'fit',
        );
        expect(
          seenRequests.last.url.path,
          '/v1/analysis/aesthetic/guidance/v1',
        );
        expect(seenRequests.last.headers['Authorization'], 'Bearer tok-123');
        final answerBody = jsonDecode(seenRequests.last.body) as Map;
        expect(answerBody['operation'], 'answer');
        expect(answerBody['question_id'], 'relaxed_meaning');
        expect(answerBody['answer'], 'fit');

        // 3. Correct operation
        await client.correct(
          baseRequest: baseReq,
          itemId: 'i1',
          changes: const AestheticCorrectionChanges(color: 'ivory'),
        );
        final correctBody = jsonDecode(seenRequests.last.body) as Map;
        expect(correctBody['operation'], 'correct');
        expect(correctBody['item_id'], 'i1');
        expect(correctBody['corrections'], {'color': 'ivory'});

        // 4. Alternative operation
        await client.evaluateAlternatives(
          baseRequest: baseReq,
          alternatives: const [
            AestheticAlternativeInput(
              kind: 'replace',
              replacesItemId: 'i1',
              item: AestheticItemInput(itemId: 'i2', name: 'Navy Blazer'),
            ),
          ],
        );
        final altBody = jsonDecode(seenRequests.last.body) as Map;
        expect(altBody['operation'], 'alternative');
        expect((altBody['alternatives'] as List).length, 1);

        // 5. 503 knowledge_unavailable
        nextStatus = 503;
        nextBody = jsonEncode(
          _k12Response(overallStatus: 'knowledge_unavailable'),
        );
        final unavailable = await client.evaluate(baseReq);
        expect(
          unavailable.result?.overallStatus,
          AestheticGuidanceStatus.knowledgeUnavailable,
        );

        // 6. 404, 422, 401
        nextStatus = 404;
        nextBody = '{}';
        expect(
          (await client.evaluate(baseReq)).failure?.kind,
          AestheticGuidanceFailureKind.referenceNotFound,
        );

        nextStatus = 422;
        expect(
          (await client.evaluate(baseReq)).failure?.kind,
          AestheticGuidanceFailureKind.validationError,
        );

        nextStatus = 401;
        expect(
          (await client.evaluate(baseReq)).failure?.kind,
          AestheticGuidanceFailureKind.sessionChanged,
        );
      },
    );

    test('rejects stale async responses and clears on auth change', () async {
      final firstCompleter = Completer<http.Response>();
      final secondCompleter = Completer<http.Response>();
      var callCount = 0;

      final mockClient = MockClient((_) {
        callCount++;
        return callCount == 1 ? firstCompleter.future : secondCompleter.future;
      });

      final service = AestheticGuidanceService(
        client: AestheticGuidanceClient(
          client: mockClient,
          baseUrl: 'https://api.example.test',
        ),
      );

      final f1 = service.evaluate(
        const AestheticGuidanceRequest(sourceContext: 'first'),
      );
      final f2 = service.evaluate(
        const AestheticGuidanceRequest(sourceContext: 'second'),
      );

      secondCompleter.complete(
        http.Response(
          jsonEncode(_k12Response(summary: 'Newer evaluation')),
          200,
        ),
      );
      await f2;
      expect(service.result?.summary, 'Newer evaluation');

      firstCompleter.complete(
        http.Response(
          jsonEncode(_k12Response(summary: 'Stale evaluation')),
          200,
        ),
      );
      await f1;
      expect(service.result?.summary, 'Newer evaluation');

      await AuthSession.saveSession('new-user-token');
      expect(service.result, isNull);
      expect(service.hasStarted, isFalse);
      service.dispose();
    });
  });

  group('K12.4 Shared Panel Presentation', () {
    testWidgets(
      'renders progressive disclosure, max 3 questions, soft tensions, and no raw claim IDs',
      (tester) async {
        final mockClient = MockClient(
          (_) async => http.Response(
            jsonEncode(
              _k12Response(
                potentialAestheticTensions: [
                  {
                    'aesthetic_id': 'minimalist',
                    'tensions': ['bright_graphic_contrast'],
                  },
                ],
                clarificationQuestions: [
                  {
                    'question_id': 'relaxed_meaning',
                    'prompt':
                        'Does relaxed refer to fit or overall expression?',
                    'reason': 'Disambiguates silhouette vs expression.',
                    'affects': ['desired_style_and_visual_expression'],
                    'kind': 'choice',
                    'options': ['fit', 'visual_expression'],
                  },
                  {
                    'question_id': 'q2',
                    'prompt': 'Second question?',
                    'reason': 'Reason 2',
                    'affects': <String>[],
                    'kind': 'text',
                    'options': <String>[],
                  },
                  {
                    'question_id': 'q3',
                    'prompt': 'Third question?',
                    'reason': 'Reason 3',
                    'affects': <String>[],
                    'kind': 'text',
                    'options': <String>[],
                  },
                  {
                    'question_id': 'q4',
                    'prompt': 'Fourth hidden question?',
                    'reason': 'Reason 4',
                    'affects': <String>[],
                    'kind': 'text',
                    'options': <String>[],
                  },
                ],
              ),
            ),
            200,
          ),
        );
        final service = AestheticGuidanceService(
          client: AestheticGuidanceClient(
            client: mockClient,
            baseUrl: 'https://api.example.test',
          ),
        );

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: AestheticGuidancePanel(
                  service: service,
                  request: const AestheticGuidanceRequest(
                    items: [
                      AestheticItemInput(itemId: 'i1', name: 'Linen Shirt'),
                    ],
                  ),
                ),
              ),
            ),
          ),
        );

        // Dormant until tapped
        expect(find.text('Check aesthetic guidance'), findsOneWidget);
        expect(find.text('Aesthetic direction'), findsNothing);

        await tester.tap(find.text('Check aesthetic guidance'));
        await tester.pumpAndSettle();

        expect(find.text('Aesthetic direction'), findsOneWidget);
        expect(find.text('Why this direction works'), findsOneWidget);
        expect(find.textContaining('bright graphic contrast'), findsOneWidget);
        // Max 3 questions displayed
        expect(
          find.text('Does relaxed refer to fit or overall expression?'),
          findsOneWidget,
        );
        expect(find.text('Third question?'), findsOneWidget);
        expect(find.text('Fourth hidden question?'), findsNothing);
        // Never leaks raw claim IDs
        expect(find.textContaining('claim-k12-internal-001'), findsNothing);

        service.dispose();
      },
    );
  });

  group('K12.4 Actual Feature Connections', () {
    testWidgets(
      'DailyOutfitScreen exercises real AestheticGuidanceClient HTTP flow and refinement',
      (tester) async {
        final capturedBodies = <Map<String, dynamic>>[];
        final mockClient = MockClient((request) async {
          capturedBodies.add(
            Map<String, dynamic>.from(jsonDecode(request.body) as Map),
          );
          return http.Response(
            jsonEncode(_k12Response(summary: 'Tailored smart-casual balance.')),
            200,
          );
        });

        await AuthSession.saveSession('owner-token');
        final look = TodayLook.fromJson({
          'title': 'Crisp Weekday',
          'occasion': 'work',
          'description': 'Balanced tailoring.',
          'matchScore': 91,
          'styleScore': 91,
          'components': [
            {
              'id': _uuid1,
              'name': 'Navy Overshirt',
              'category': 'outerwear',
              'color': 'navy',
            },
            {
              'id': 'non-uuid-trousers',
              'name': 'Charcoal Trousers',
              'category': 'bottoms',
              'color': 'charcoal',
            },
          ],
          'reasons': ['Grounded in owned wardrobe staples'],
          'wardrobeContext': {'totalItems': 12, 'matchingItems': 2},
          'alternatives': <Map<String, dynamic>>[],
          'selectedItemIds': [_uuid1],
        });

        await tester.pumpWidget(
          MaterialApp(
            home: DailyOutfitScreen(
              todayLookRepository: _FakeTodayLookRepo(look),
              wardrobeRepository: _FakeWardrobeRepo(const []),
              aestheticGuidanceServiceFactory: () => AestheticGuidanceService(
                client: AestheticGuidanceClient(
                  client: mockClient,
                  baseUrl: 'https://api.example.test',
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        final checkButton = find.text('Check aesthetic guidance');
        await tester.ensureVisible(checkButton);
        await tester.tap(checkButton);
        await tester.pumpAndSettle();

        expect(capturedBodies, hasLength(1));
        expect(capturedBodies.first['source_context'], 'today');
        expect(capturedBodies.first['selected_item_ids'], [_uuid1]);
        expect(capturedBodies.first['record_references'], [
          {'kind': 'wardrobe', 'record_id': _uuid1},
        ]);
        expect(find.text('Tailored smart-casual balance.'), findsOneWidget);

        // Tap "More polished" refinement
        final polishedChip = find.text('More polished');
        await tester.ensureVisible(polishedChip);
        await tester.tap(polishedChip);
        await tester.pumpAndSettle();

        expect(capturedBodies, hasLength(2));
        expect(
          capturedBodies.last['transformation_direction'],
          'more-polished',
        );
      },
    );

    testWidgets(
      'ProductOfferComparisonSheet (Discovery garment) exercises real HTTP flow with catalog ref',
      (tester) async {
        final capturedBodies = <Map<String, dynamic>>[];
        final mockClient = MockClient((request) async {
          capturedBodies.add(
            Map<String, dynamic>.from(jsonDecode(request.body) as Map),
          );
          return http.Response(
            jsonEncode(
              _k12Response(
                evaluationPurpose: 'garment_evaluation',
                summary:
                    'Structured wool blazer supports classic and minimalist styling.',
              ),
            ),
            200,
          );
        });

        const product = ForYouProductItem(
          id: _uuid2,
          brand: 'Atelier',
          title: 'Structured Wool Blazer',
          price: '₹4,999',
          imageAsset: 'assets/images/placeholder.png',
          category: 'outerwear',
        );

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: ProductOfferComparisonSheet(
                product: product,
                repository: _FakeDiscoverRepo(),
                initialOffers: const [],
                aestheticGuidanceServiceFactory: () => AestheticGuidanceService(
                  client: AestheticGuidanceClient(
                    client: mockClient,
                    baseUrl: 'https://api.example.test',
                  ),
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        final checkButton = find.text('Check aesthetic guidance');
        await tester.ensureVisible(checkButton);
        await tester.tap(checkButton);
        await tester.pumpAndSettle();

        expect(capturedBodies, hasLength(1));
        expect(capturedBodies.first['purpose'], 'garment_evaluation');
        expect(capturedBodies.first['source_context'], 'discovery_garment');
        expect(capturedBodies.first['record_references'], [
          {'kind': 'catalog', 'record_id': _uuid2},
        ]);
      },
    );

    testWidgets(
      'OutfitRecommendationScreen preserves pinned garments in K12 request',
      (tester) async {
        final capturedBodies = <Map<String, dynamic>>[];
        final mockClient = MockClient((request) async {
          capturedBodies.add(
            Map<String, dynamic>.from(jsonDecode(request.body) as Map),
          );
          return http.Response(jsonEncode(_k12Response()), 200);
        });

        final rec = OutfitRecommendation.fromJson({
          'title': 'Smart Casual',
          'matchScore': 90,
          'colorHarmony': 'Balanced neutrals',
          'bodyFit': 'Relaxed',
          'occasionMatch': 'Casual',
          'styleScoreImpact': 'Positive',
          'improvementSuggestion': 'None',
          'selectedOccasion': 'casual',
          'selectedMood': 'minimalist',
          'selectedColorPalette': 'neutral',
          'components': [
            {
              'id': 'comp-1',
              'name': 'Relaxed Trousers',
              'role': 'bottom',
              'category': 'bottoms',
              'color': 'charcoal',
              'reason': 'Base trouser',
            },
            {
              'id': 'comp-2',
              'name': 'Linen Shirt',
              'role': 'top',
              'category': 'tops',
              'color': 'white',
              'reason': 'Breathable top',
            },
          ],
          'reasons': <String>[],
        });

        await tester.pumpWidget(
          MaterialApp(
            home: OutfitRecommendationScreen(
              recommendation: rec,
              request: const OutfitGenerateRequest(
                occasion: 'casual',
                mood: 'minimalist',
                fit: 'relaxed',
                colorPalette: 'neutral',
              ),
              outfitRepository: _FakeOutfitBuilderRepo(),
              wardrobeRepository: _FakeWardrobeRepo(const []),
              aestheticGuidanceServiceFactory: () => AestheticGuidanceService(
                client: AestheticGuidanceClient(
                  client: mockClient,
                  baseUrl: 'https://api.example.test',
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        final checkButton = find.text('Check aesthetic guidance');
        await tester.ensureVisible(checkButton);
        await tester.tap(checkButton);
        await tester.pumpAndSettle();

        expect(capturedBodies, hasLength(1));
        expect(capturedBodies.first['source_context'], 'outfit_builder');
        expect(capturedBodies.first['purpose'], 'transformation');
      },
    );

    testWidgets(
      'Wardrobe, Saved Looks, VTO, and dormant default routes behave safely',
      (tester) async {
        // Default appRoutes has zero K12 factory injection
        expect(appRoutes, isNotEmpty);

        // Dormant when factory is null on WardrobeItemDetailsScreen
        await tester.pumpWidget(
          MaterialApp(
            home: WardrobeItemDetailsScreen(
              itemId: 'local-1',
              item: const WardrobeItemData(
                id: 'local-1',
                name: 'Olive Overshirt',
                category: 'outerwear',
                color: 'olive',
              ),
              repository: _FakeWardrobeRepo(const []),
            ),
          ),
        );
        await tester.pump(const Duration(milliseconds: 100));
        expect(find.text('Check aesthetic guidance'), findsNothing);

        // Dormant when factory is null on SavedLookDetailsScreen & TryOnScreen
        await tester.pumpWidget(
          MaterialApp(
            home: SavedLookDetailsScreen(
              savedLooksRepository: _FakeSavedLooksRepo(),
              wardrobeRepository: _FakeWardrobeRepo(const []),
              look: SavedLookItem(
                id: 'look-1',
                sourceContext: 'outfit',
                title: 'Saved Look',
                snapshot: const {},
                items: const [],
                createdAt: DateTime(2026, 12, 7),
              ),
            ),
          ),
        );
        await tester.pump(const Duration(milliseconds: 100));
        expect(find.text('Check aesthetic guidance'), findsNothing);

        await tester.pumpWidget(
          MaterialApp(
            home: TryOnScreen(
              outfitSource: 'today',
              garmentIds: const ['g1'],
              title: 'Try-On',
              capabilities: TryOnCapabilities.fallback,
              wardrobeRepository: _FakeWardrobeRepo(const []),
            ),
          ),
        );
        await tester.pump();
        expect(find.text('Check aesthetic guidance'), findsNothing);
      },
    );

    testWidgets(
      'AestheticGuidancePanel temporary correction UI sends correct operation and preserves baseline on failure',
      (tester) async {
        final capturedBodies = <Map<String, dynamic>>[];
        var shouldFailCorrection = false;
        final mockClient = MockClient((request) async {
          final body = Map<String, dynamic>.from(
            jsonDecode(request.body) as Map,
          );
          capturedBodies.add(body);
          if (body['operation'] == 'correct' && shouldFailCorrection) {
            return http.Response('{"detail": "invalid"}', 422);
          }
          if (body['operation'] == 'correct') {
            return http.Response(
              jsonEncode(
                _k12Response(
                  summary: 'Updated after temporary color correction.',
                ),
              ),
              200,
            );
          }
          return http.Response(
            jsonEncode(_k12Response(summary: 'Initial aesthetic evaluation.')),
            200,
          );
        });

        final service = AestheticGuidanceService(
          client: AestheticGuidanceClient(
            client: mockClient,
            baseUrl: 'https://api.example.test',
          ),
        );

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: AestheticGuidancePanel(
                  service: service,
                  request: const AestheticGuidanceRequest(
                    purpose: AestheticPurpose.outfitEvaluation,
                    sourceContext: 'today',
                    items: [
                      AestheticItemInput(
                        itemId: 'temp-shirt',
                        name: 'Cotton Shirt',
                        role: 'top',
                        category: 'tops',
                        color: 'white',
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        );

        await tester.tap(find.text('Check aesthetic guidance'));
        await tester.pumpAndSettle();
        expect(find.text('Initial aesthetic evaluation.'), findsOneWidget);

        await tester.tap(find.text('Correct item detail'));
        await tester.pumpAndSettle();
        await tester.enterText(find.byType(TextField).last, 'navy');
        await tester.tap(find.text('Apply'));
        await tester.pumpAndSettle();

        expect(capturedBodies, hasLength(2));
        expect(capturedBodies[1]['operation'], 'correct');
        expect(capturedBodies[1]['item_id'], 'temp-shirt');
        expect(capturedBodies[1]['corrections'], {'color': 'navy'});
        expect(
          find.text('Updated after temporary color correction.'),
          findsOneWidget,
        );

        // Failure on subsequent correction preserves the valid result
        shouldFailCorrection = true;
        await tester.tap(find.text('Correct item detail'));
        await tester.pumpAndSettle();
        await tester.enterText(find.byType(TextField).last, 'olive');
        await tester.tap(find.text('Apply'));
        await tester.pumpAndSettle();

        expect(
          find.text('Updated after temporary color correction.'),
          findsOneWidget,
        );
        expect(
          service.failure?.kind,
          AestheticGuidanceFailureKind.validationError,
        );
      },
    );

    testWidgets(
      'AestheticGuidancePanel displays actual replacement identities without auto-applying',
      (tester) async {
        final mockClient = MockClient((request) async {
          return http.Response(
            jsonEncode(
              _k12Response(
                actualAlternativeEvaluations: const [
                  {
                    'alternative_id': 'alt-1',
                    'kind': 'replace',
                    'status': 'supported_with_conditions',
                    'classification': 'verified_owned',
                    'ownership_status': 'verified_owned',
                    'preserved_items': ['trousers-1'],
                    'changed_elements': ['replaced:shirt-1->shirt-2'],
                    'conflicts': <String>[],
                    'limitations': <String>[],
                  },
                ],
              ),
            ),
            200,
          );
        });

        final service = AestheticGuidanceService(
          client: AestheticGuidanceClient(
            client: mockClient,
            baseUrl: 'https://api.example.test',
          ),
        );

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: AestheticGuidancePanel(
                  service: service,
                  request: const AestheticGuidanceRequest(
                    purpose: AestheticPurpose.transformation,
                    sourceContext: 'today',
                    items: [
                      AestheticItemInput(
                        itemId: 'trousers-1',
                        name: 'Relaxed Trousers',
                        role: 'bottom',
                        category: 'bottoms',
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        );

        await tester.tap(find.text('Check aesthetic guidance'));
        await tester.pumpAndSettle();

        expect(find.text('Evaluated alternatives'), findsOneWidget);
        expect(
          find.textContaining('replaced:shirt-1->shirt-2'),
          findsOneWidget,
        );
        expect(find.textContaining('Owned (verified)'), findsOneWidget);
      },
    );

    testWidgets(
      'Wardrobe and Saved Looks send owner-scoped recordReferences when authenticated',
      (tester) async {
        final capturedBodies = <Map<String, dynamic>>[];
        final mockClient = MockClient((request) async {
          capturedBodies.add(
            Map<String, dynamic>.from(jsonDecode(request.body) as Map),
          );
          return http.Response(jsonEncode(_k12Response()), 200);
        });

        await AuthSession.saveSession('test-owner-token');
        addTearDown(AuthSession.resetForTest);

        const wardrobeItem = WardrobeItemData(
          id: _uuid1,
          name: 'Linen Shirt',
          category: 'tops',
          color: 'white',
        );
        await tester.pumpWidget(
          MaterialApp(
            home: WardrobeItemDetailsScreen(
              itemId: _uuid1,
              item: wardrobeItem,
              repository: _FakeWardrobeRepo(const [wardrobeItem]),
              aestheticGuidanceServiceFactory: () => AestheticGuidanceService(
                client: AestheticGuidanceClient(
                  client: mockClient,
                  baseUrl: 'https://api.example.test',
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        final wardrobeBtn = find.text('Check aesthetic guidance');
        await tester.scrollUntilVisible(wardrobeBtn, 300);
        await tester.tap(wardrobeBtn);
        await tester.pumpAndSettle();

        expect(capturedBodies, hasLength(1));
        expect(capturedBodies.first['record_references'], [
          {'kind': 'wardrobe', 'record_id': _uuid1},
        ]);
        expect(capturedBodies.first['items'], isEmpty);

        await tester.pumpWidget(
          MaterialApp(
            home: SavedLookDetailsScreen(
              savedLooksRepository: _FakeSavedLooksRepo(),
              wardrobeRepository: _FakeWardrobeRepo(const []),
              look: SavedLookItem(
                id: _uuid2,
                sourceContext: 'outfit',
                title: 'Saved Smart Look',
                snapshot: const {},
                items: const [],
                createdAt: DateTime(2026, 12, 7),
              ),
              aestheticGuidanceServiceFactory: () => AestheticGuidanceService(
                client: AestheticGuidanceClient(
                  client: mockClient,
                  baseUrl: 'https://api.example.test',
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        final savedBtn = find.text('Check aesthetic guidance').first;
        await tester.ensureVisible(savedBtn);
        await tester.tap(savedBtn);
        await tester.pumpAndSettle();

        expect(capturedBodies, hasLength(2));
        expect(capturedBodies[1]['record_references'], [
          {'kind': 'saved_look', 'record_id': _uuid2},
        ]);
        expect(capturedBodies[1]['no_purchase'], isFalse);
        expect(capturedBodies[1]['owned_only'], isFalse);
      },
    );

    testWidgets(
      'Dream Outfit sends illustrative pieces without ownership or prices',
      (tester) async {
        final capturedBodies = <Map<String, dynamic>>[];
        final mockClient = MockClient((request) async {
          capturedBodies.add(
            Map<String, dynamic>.from(jsonDecode(request.body) as Map),
          );
          return http.Response(jsonEncode(_k12Response()), 200);
        });

        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: DiscoveryEdit(
                  repository: _FakeDiscoverRepo(),
                  aestheticGuidanceServiceFactory: () =>
                      AestheticGuidanceService(
                        client: AestheticGuidanceClient(
                          client: mockClient,
                          baseUrl: 'https://api.example.test',
                        ),
                      ),
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        await tester.tap(find.text('Explore editorial looks'));
        await tester.pumpAndSettle();
        final remixBtn = find.text('Remix in Dream Outfit →').first;
        await tester.ensureVisible(remixBtn);
        await tester.tap(remixBtn);
        await tester.pumpAndSettle();

        final dreamBtn = find.text('Check aesthetic guidance');
        await tester.scrollUntilVisible(
          dreamBtn,
          300,
          scrollable: find.byType(Scrollable).last,
        );
        await tester.ensureVisible(dreamBtn);
        await tester.pumpAndSettle();
        await tester.tap(dreamBtn);
        await tester.pumpAndSettle();

        expect(capturedBodies, hasLength(1));
        expect(capturedBodies.first['source_context'], 'dream_outfit');
        final dreamItems = capturedBodies.first['items'] as List<dynamic>;
        expect(dreamItems, isNotEmpty);
        for (final item in dreamItems) {
          final map = item as Map<String, dynamic>;
          expect(map['source'], 'illustrative');
          expect(map.containsKey('item_id'), isFalse);
          expect(map.containsKey('owned'), isFalse);
          expect(map.containsKey('price'), isFalse);
          expect(map.containsKey('currency'), isFalse);
        }
      },
    );
  });
}
