import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/features/profile/data/user_profile_models.dart';

void main() {
  group('Authoritative face-shape resolution', () {
    UserAttributeProvenance evidence({
      required String value,
      bool confirmed = false,
      String? entryMethod,
      String source = 'user',
    }) => UserAttributeProvenance(
      value: value,
      source: source,
      confirmedByUser: confirmed,
      confirmationMethod: confirmed ? 'explicit' : null,
      entryMethod: entryMethod,
    );

    SharedFacialProfile facial(String value, {String status = 'estimated'}) =>
        SharedFacialProfile(
          subjects: {
            'face_shape': FacialSubjectEvidence(
              value: value,
              status: status,
              source: 'vision',
            ),
          },
        );

    UserProfile profile({
      String? face,
      UserAttributeProvenance? provenance,
      SharedFacialProfile? facialProfile,
    }) => UserProfile(
      displayName: 'Owner',
      styleProfile: UserStyleProfile(faceShape: face),
      attributeEvidence: {
        if (provenance != null) 'face_shape': provenance,
      },
      facialProfile: facialProfile,
      version: 3,
      hasServerVersion: true,
    );

    test('confirmed scalar wins over a conflicting facial subject', () {
      expect(
        profile(
          face: 'oval',
          provenance: evidence(value: 'oval', confirmed: true),
          facialProfile: facial('square'),
        ).resolvedFaceShape,
        'oval',
      );
    });

    test('explicit correction wins before explicit confirmation', () {
      expect(
        profile(
          face: 'oval',
          provenance: evidence(value: 'oval', entryMethod: 'explicit_correction'),
          facialProfile: facial('square'),
        ).resolvedFaceShape,
        'oval',
      );
    });

    test('usable facial subject wins over an unconfirmed scalar', () {
      expect(
        profile(
          face: 'oval',
          provenance: evidence(value: 'oval'),
          facialProfile: facial('square'),
        ).resolvedFaceShape,
        'square',
      );
    });

    test('unusable facial subject leaves the stored scalar', () {
      expect(
        profile(
          face: 'oval',
          facialProfile: facial('square', status: 'outdated'),
        ).resolvedFaceShape,
        'oval',
      );
    });

    test('missing information resolves to null without a default', () {
      expect(profile().resolvedFaceShape, isNull);
    });

    test('authoritative facial shape outranks the subject for reuse', () {
      final state = FacialProfileState(
        profile: facial('square'),
        assessment: FacialProfileAssessment.fromJson({
          'journey': 'grooming',
          'canReuseFacialProfile': true,
          'needsFacialScan': false,
          'needsJourneyAnalysis': false,
          'journeyCompleted': true,
          'recommendedAction': 'reuse',
        }),
        authoritativeFaceShape: 'oval',
      );
      expect(state.resolvedFaceShape, 'oval');
    });

    test('no authoritative shape keeps the shared subject', () {
      final state = FacialProfileState(
        profile: facial('square'),
        assessment: FacialProfileAssessment.fromJson({'journey': 'grooming'}),
      );
      expect(state.resolvedFaceShape, 'square');
    });
  });

  group('Provenance state interpretation', () {
    UserAttributeProvenance provenance({
      String? status,
      bool confirmed = false,
      String? entryMethod,
      String source = 'user',
    }) => UserAttributeProvenance(
      value: 'oval',
      source: source,
      status: status,
      confirmedByUser: confirmed,
      confirmationMethod: confirmed ? 'explicit' : null,
      entryMethod: entryMethod,
    );

    test('estimated is distinct from insufficient and outdated', () {
      final estimated = provenance(status: 'estimated');
      expect(estimated.isEstimatedOrInferred, isTrue);
      expect(estimated.isInsufficientEvidence, isFalse);
      expect(estimated.isPotentiallyOutdated, isFalse);
      expect(
        provenance(status: 'insufficient_evidence').isInsufficientEvidence,
        isTrue,
      );
      expect(provenance(status: 'outdated').isPotentiallyOutdated, isTrue);
    });

    test('missing status remains unknown and is never confirmed', () {
      final missing = provenance();
      expect(missing.isUnknown, isTrue);
      expect(missing.hasExplicitConfirmation, isFalse);
    });

    test('explicit correction and confirmation are protected', () {
      expect(
        provenance(entryMethod: 'explicit_correction').isUserProtected,
        isTrue,
      );
      expect(provenance(confirmed: true).isUserProtected, isTrue);
      expect(provenance(status: 'estimated').isUserProtected, isFalse);
    });
  });
}
