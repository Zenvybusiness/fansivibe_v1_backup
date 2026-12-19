import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/shared/outfit_explanation/outfit_occasion_explanation.dart';

import 'outfit_builder_api_test.dart' show wireOutfit;

const _trace = {
  'version': 1,
  'effectiveOccasion': 'travel',
  'occasionSource': 'request',
  'confirmedPreferences': ['office'],
  'temporaryPreferences': <String>[],
  'applicable': true,
  'evaluated': true,
  'disposition': 'positive_alignment',
  'contributions': [
    {
      'code': 'office',
      'sources': ['confirmed_preference'],
    },
  ],
  'rawPoints': 5.0,
  'ruleId': 'legacy_category_occasion_v1',
  'provenance': 'legacy_scoring_rule',
  'limitations': ['Category rule only.'],
  'summary':
      'Requested occasion: Travel. Category rule supports Office (from your saved preferences).',
};

void main() {
  test(
    'Compose conversion and swap preserve live and snapshot attribution',
    () {
      final snapshot = wireOutfit()..['occasionExplanation'] = _trace;
      final candidate = OutfitCandidate.fromJson({
        ...snapshot,
        'id': 'candidate',
        'occasion': 'travel',
        'snapshot': snapshot,
      });
      final recommendation = candidate.toRecommendation();
      expect(recommendation.occasionSummary, _trace['summary']);
      expect(recommendation.occasionExplanation?.confirmedPreferences, [
        'office',
      ]);
      expect(recommendation.occasionExplanation?.contributions.single.sources, [
        'confirmed_preference',
      ]);
      expect(recommendation.snapshot['occasionExplanation'], _trace);
      final swap = OutfitSlotSwapResponse.fromJson({
        'outfit': snapshot,
        'replacedSlot': 'tops',
        'replacementGarmentId': 'item-id',
        'compatibilityScore': 0.87,
        'reasons': ['Requested occasion: Travel.'],
      });
      expect(swap.outfit.occasionSummary, recommendation.occasionSummary);
      expect(swap.outfit.toJson()['occasionExplanation'], _trace);
    },
  );

  test(
    'legacy response and saved history do not promote unsupported claims',
    () {
      final wire = wireOutfit();
      final recommendation = OutfitRecommendation.fromJson(wire);
      expect(
        recommendation.occasionSummary,
        contains('suitability was not recorded'),
      );
      expect(
        recommendation.displayReasons,
        isNot(contains('Picked for a Office occasion')),
      );
      final candidate = OutfitCandidate.fromJson({
        ...wire,
        'id': 'candidate',
        'occasion': 'office',
      });
      expect(
        candidate.toRecommendation().occasionMatch,
        isNot(contains('Matched for')),
      );
      expect(
        OutfitOccasionExplanation.savedSummary(wire),
        contains('suitability was not recorded'),
      );
      final saved = {...wire, 'occasionExplanation': _trace};
      expect(
        OutfitOccasionExplanation.savedSummary(saved),
        'Saved explanation (unverified): ${_trace['summary']}',
      );
      expect(wire['occasionMatch'], 'Matched for Office across 3 categories.');
    },
  );
}
