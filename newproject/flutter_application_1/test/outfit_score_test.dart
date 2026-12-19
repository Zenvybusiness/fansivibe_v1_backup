import 'package:flutter_test/flutter_test.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/shared/outfit_score/outfit_score.dart';

import 'outfit_builder_api_test.dart' show wireOutfit;

void main() {
  test(
    'compatibility uses the declared scale and an explicit unavailable state',
    () {
      expect(
        compatibilityText(normalizedOutfitScore(0)),
        'Compatibility 0/100',
      );
      expect(
        compatibilityText(normalizedOutfitScore(1)),
        'Compatibility 100/100',
      );
      expect(
        compatibilityText(normalizedOutfitScore(.436)),
        'Compatibility 44/100',
      );
      for (final invalid in [null, '43', 43, -1, double.nan, double.infinity]) {
        expect(
          compatibilityText(normalizedOutfitScore(invalid)),
          'Compatibility unavailable',
        );
      }
      expect(compatibilityText(normalizedOutfitScore(.145)), 'Compatibility 15/100');
    expect(contributionText(5), '+5 points');
      expect(contributionText(-2.5), '-2.5 points');
      expect(contributionText(0), '0 points');
      expect(contributionText(null), 'Unavailable');
    },
  );

  test('new and known legacy snapshots keep their score units', () {
    final wire = wireOutfit();
    const semantics = OutfitScoreSemantics(rankingPoints: 87);
    final modern = {...wire, 'scoreSemantics': semantics.toJson()};
    final rec = OutfitRecommendation.fromJson(modern);
    expect(rec.matchScore, .87);
    expect(rec.scoreSemantics?.rankingPoints, 87);
    expect(
      rec.toCandidate().toRecommendation().scoreSemantics?.rankingPoints,
      87,
    );
    final swap = OutfitSlotSwapResponse.fromJson({
      'outfit': modern,
      'compatibilityScore': .87,
      'previousCompatibilityScore': 0,
      'replacedSlot': 'tops',
      'replacementGarmentId': 'replacement',
      'reasons': <String>[],
    });
    expect(swap.compatibilityScore, .87);
    expect(swap.previousCompatibilityScore, 0);
    expect(savedCompatibilityPoints(rec.snapshot, 'outfit'), 87);
    expect(savedCompatibilityPoints(wire, 'outfit'), 87);
    expect(savedCompatibilityPoints({'matchScore': .87}, 'outfit'), isNull);
    expect(savedCompatibilityPoints({'matchScore': 1}, 'daily'), 1);
    final unsupported = {
      ...modern,
      'scoreSemantics': {...semantics.toJson(), 'version': 2},
    };
    expect(OutfitRecommendation.fromJson(unsupported).matchScore, isNull);
    expect(savedCompatibilityPoints(unsupported, 'outfit'), isNull);
    final candidate = OutfitCandidate.fromJson({
      ...unsupported, 'id': 'unsupported', 'occasion': 'office',
      'scoreBreakdown': {'totalScore': .87, 'occasionMatch': 5},
    });
    expect(candidate.scoreBreakdown, isNull);

    expect(
      savedCompatibilityPoints({...modern, 'matchScore': .5}, 'outfit'),
      isNull,
    );
    expect(
      OutfitRecommendation.fromJson(wire..remove('matchScore')).matchScore,
      isNull,
    );
    expect(ScoreBreakdown.fromJson({'totalScore': 0}).feedbackBonus, isNull);
  });
}
