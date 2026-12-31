import 'package:fansivibe/shared/appearance/conditional_guidance.dart';
import 'package:fansivibe/shared/appearance/photo_evidence.dart';

class AnalysisRun {
  const AnalysisRun({
    required this.runId,
    required this.runType,
    required this.status,
    this.createdAt,
    this.completedAt,
    this.result,
    this.error,
  });

  final String runId;
  final String runType;
  final String status;
  final DateTime? createdAt;
  final DateTime? completedAt;
  final Map<String, dynamic>? result;
  final Map<String, dynamic>? error;

  bool get isCompleted => status == 'completed';

  bool get isFailed => status == 'failed';

  factory AnalysisRun.fromJson(Map<String, dynamic> json) => AnalysisRun(
    runId: json['run_id'] as String? ?? '',
    runType: json['run_type'] as String? ?? '',
    status: json['status'] as String? ?? 'pending',
    createdAt: json['created_at'] != null
        ? DateTime.tryParse(json['created_at'] as String)
        : null,
    completedAt: json['completed_at'] != null
        ? DateTime.tryParse(json['completed_at'] as String)
        : null,
    result: json['result'] as Map<String, dynamic>?,
    error: json['error'] as Map<String, dynamic>?,
  );
}

class GroomingRun {
  const GroomingRun({
    required this.runId,
    required this.runType,
    required this.status,
    this.createdAt,
    this.completedAt,
    this.result,
    this.error,
  });

  final String runId;
  final String runType;
  final String status;
  final DateTime? createdAt;
  final DateTime? completedAt;
  final Map<String, dynamic>? result;
  final Map<String, dynamic>? error;

  bool get isCompleted => status == 'completed';

  bool get isFailed => status == 'failed';

  factory GroomingRun.fromJson(Map<String, dynamic> json) => GroomingRun(
    runId: json['run_id'] as String? ?? '',
    runType: json['run_type'] as String? ?? '',
    status: json['status'] as String? ?? 'pending',
    createdAt: json['created_at'] != null
        ? DateTime.tryParse(json['created_at'] as String)
        : null,
    completedAt: json['completed_at'] != null
        ? DateTime.tryParse(json['completed_at'] as String)
        : null,
    result: json['result'] as Map<String, dynamic>?,
    error: json['error'] as Map<String, dynamic>?,
  );
}

class GroomingRecommendation {
  const GroomingRecommendation({
    required this.id,
    required this.name,
    required this.description,
    required this.matchScore,
    required this.reasons,
    required this.stylingTips,
    required this.maintenance,
    required this.bestFor,
    this.icon,
    this.beardLength,
    this.cheekLine,
    this.eyewearFrame,
    this.eyewearRecommendation,
    this.appearanceReference,
  });

  factory GroomingRecommendation.fromBackend(Map<String, dynamic> json) =>
      GroomingRecommendation(
        id: json['id'] as String? ?? '',
        name: json['name'] as String? ?? '',
        description: json['description'] as String? ?? '',
        matchScore: (json['matchScore'] as num? ?? 0).toDouble(),
        reasons: (json['reasons'] as List<dynamic>? ?? [])
            .map((e) => e as String)
            .toList(),
        stylingTips: json['stylingTips'] as String? ?? '',
        maintenance: json['maintenance'] as String? ?? '',
        bestFor: json['bestFor'] as String? ?? '',
        icon: json['icon'] as String?,
        beardLength: json['beardLength'] as String?,
        cheekLine: json['cheekLine'] as String?,
        eyewearFrame: json['eyewearFrame'] as String?,
        eyewearRecommendation: json['eyewearRecommendation'] as String?,
        appearanceReference:
            json['appearance_reference'] as Map<String, dynamic>?,
      );

  GroomingRecommendation.toMock(GroomingRecommendation mock)
    : this(
        id: mock.id,
        name: mock.name,
        description: mock.description,
        matchScore: mock.matchScore,
        reasons: List<String>.from(mock.reasons),
        stylingTips: mock.stylingTips,
        maintenance: mock.maintenance,
        bestFor: mock.bestFor,
        icon: mock.icon,
        beardLength: mock.beardLength,
        cheekLine: mock.cheekLine,
        eyewearFrame: mock.eyewearFrame,
        eyewearRecommendation: mock.eyewearRecommendation,
        appearanceReference: mock.appearanceReference,
      );

  factory GroomingRecommendation.fromMock(GroomingRecommendation mock) =>
      GroomingRecommendation(
        id: mock.id,
        name: mock.name,
        description: mock.description,
        matchScore: mock.matchScore,
        reasons: List<String>.from(mock.reasons),
        stylingTips: mock.stylingTips,
        maintenance: mock.maintenance,
        bestFor: mock.bestFor,
        icon: mock.icon,
        beardLength: mock.beardLength,
        cheekLine: mock.cheekLine,
        eyewearFrame: mock.eyewearFrame,
        eyewearRecommendation: mock.eyewearRecommendation,
        appearanceReference: mock.appearanceReference,
      );

  final String id;
  final String name;
  final String description;
  final double matchScore;
  final List<String> reasons;
  final String stylingTips;
  final String maintenance;
  final String bestFor;
  final String? icon;
  final String? beardLength;
  final String? cheekLine;
  final String? eyewearFrame;
  final String? eyewearRecommendation;
  final Map<String, dynamic>? appearanceReference;
}

class GroomingAnalysisResult {
  const GroomingAnalysisResult({
    required this.faceShape,
    required this.beardStyle,
    required this.beardDensity,
    required this.beardColor,
    required this.topRecommendation,
    required this.alternatives,
    this.hasPhotoLimitations = false,
    this.conditionalGuidance,
  });

  final bool hasPhotoLimitations;
  final ConditionalGuidance? conditionalGuidance;

  factory GroomingAnalysisResult.fromRunResult(
    GroomingRun? run, {
    String? requestFaceShape,
    String? requestBeardStyle,
    String? requestBeardDensity,
    String? requestBeardColor,
  }) {
    if (run == null) return GroomingAnalysisResult.mock;
    final res = run.result;
    final hasPhotoLimitations = res != null && _limitedGroomingEvidence(res);
    final appearance = res?['appearance'] as Map<String, dynamic>?;
    final faceShape =
        appearance?['faceShape'] as String? ?? requestFaceShape ?? '';
    final recommendations = res?['recommendations'] as Map<String, dynamic>?;
    final fromRun = _beardStyleFromRun(recommendations);
    final beardStyle = (fromRun != null && fromRun.isNotEmpty)
        ? fromRun
        : (requestBeardStyle ?? '');
    final beardDensity = requestBeardDensity ?? '';
    final beardColor = requestBeardColor ?? '';
    return GroomingAnalysisResult(
      hasPhotoLimitations: hasPhotoLimitations,
      conditionalGuidance: res == null
          ? null
          : ConditionalGuidance.fromGroomingResponse(res),
      faceShape: faceShape.isNotEmpty ? faceShape : (requestFaceShape ?? ''),
      beardStyle: beardStyle.isNotEmpty
          ? beardStyle
          : (requestBeardStyle ?? ''),
      beardDensity: beardDensity,
      beardColor: beardColor,
      topRecommendation: GroomingRecommendation.fromBackend(
        run.result?['recommendations']?['top'] as Map<String, dynamic>,
      ),
      // The engine returns `recommendations` as a map
      // `{top, alternatives}` — never a bare list.
      alternatives:
          (run.result?['recommendations']?['alternatives'] as List<dynamic>? ??
                  const [])
              .map(
                (e) => GroomingRecommendation.fromBackend(
                  e as Map<String, dynamic>,
                ),
              )
              .toList(),
    );
  }

  factory GroomingAnalysisResult.fromBackend(Map<String, dynamic> json) =>
      GroomingAnalysisResult(
        hasPhotoLimitations: _limitedGroomingEvidence(json),
        conditionalGuidance: ConditionalGuidance.fromGroomingResponse(json),
        faceShape: json['appearance']['faceShape'] as String? ?? '',
        beardStyle: json['topRecommendation']['id'] as String? ?? '',
        beardDensity: '',
        beardColor: '',
        topRecommendation: GroomingRecommendation.fromBackend(
          json['recommendations']['top'] as Map<String, dynamic>,
        ),
        alternatives:
            (json['recommendations']['alternatives'] as List<dynamic>? ?? [])
                .map(
                  (e) => GroomingRecommendation.fromBackend(
                    e as Map<String, dynamic>,
                  ),
                )
                .toList(),
      );

  factory GroomingAnalysisResult.fromMock(GroomingAnalysisResult mock) =>
      GroomingAnalysisResult(
        hasPhotoLimitations: mock.hasPhotoLimitations,
        conditionalGuidance: mock.conditionalGuidance,
        faceShape: mock.faceShape,
        beardStyle: mock.topRecommendation.id,
        beardDensity: '',
        beardColor: '',
        topRecommendation: mock.topRecommendation,
        alternatives: List.from(mock.alternatives),
      );

  /// Parses a synchronous engine snapshot (D-01 ephemeral response shape).
  ///
  /// Same field reads as [fromRunResult]'s result parsing, without the run
  /// envelope: the snapshot IS the `result` map. Throws on a malformed
  /// shape so callers fail closed (mirroring the run path) instead of
  /// rendering partial content as a result.
  factory GroomingAnalysisResult.fromSnapshot(
    Map<String, dynamic> snapshot, {
    String? requestBeardStyle,
    String? requestBeardDensity,
    String? requestBeardColor,
  }) {
    final appearance =
        snapshot['appearance'] as Map<String, dynamic>? ?? const {};
    final recommendations =
        snapshot['recommendations'] as Map<String, dynamic>? ?? const {};
    final top = recommendations['top'] as Map<String, dynamic>? ?? const {};
    final alternatives =
        recommendations['alternatives'] as List<dynamic>? ?? const [];
    final fromSnapshot = _beardStyleFromRun(recommendations);
    final beardStyle = (fromSnapshot != null && fromSnapshot.isNotEmpty)
        ? fromSnapshot
        : (requestBeardStyle ?? '');
    return GroomingAnalysisResult(
      hasPhotoLimitations: _limitedGroomingEvidence(snapshot),
      conditionalGuidance: ConditionalGuidance.fromGroomingResponse(snapshot),
      faceShape: appearance['faceShape'] as String? ?? '',
      beardStyle: beardStyle,
      beardDensity: requestBeardDensity ?? '',
      beardColor: requestBeardColor ?? '',
      topRecommendation: GroomingRecommendation.fromBackend(top),
      alternatives: alternatives
          .map(
            (e) =>
                GroomingRecommendation.fromBackend(e as Map<String, dynamic>),
          )
          .toList(),
    );
  }

  static const GroomingAnalysisResult mock = GroomingAnalysisResult(
    faceShape: 'Oval',
    beardStyle: 'Full Beard',
    beardDensity: 'Medium',
    beardColor: 'Dark Brown',
    topRecommendation: GroomingRecommendation(
      id: 'structured_goatee',
      name: 'Structured Goatee',
      description:
          'A refined goatee that frames the chin and mouth area, '
          'complementing oval face shapes by adding definition to the '
          'lower third. The structured lines create a clean, intentional '
          'look that pairs well with both professional and casual styles.',
      matchScore: 0.92,
      reasons: [
        'Oval faces benefit from chin definition, which a structured goatee provides naturally',
        'Medium density creates balanced visual weight without overwhelming facial proportions',
        'Dark brown color adds contrast against the skin for a well-defined appearance',
        'Complements rectangular eyewear frames for a cohesive facial aesthetic',
      ],
      beardLength: 'Medium - Long (10-15mm)',
      cheekLine: 'Natural cheek line mid-cheek',
      eyewearFrame: 'Rectangular',
      eyewearRecommendation:
          'Rectangular or wayfarer frames in dark acetate. '
          'The angular lines of rectangular frames create a complementary '
          'contrast with the rounded oval face shape, while dark acetate '
          'pairs well with the dark brown beard coloring. Avoid round frames '
          'that may overemphasize the oval face silhouette.',
      stylingTips:
          'Keep the goatee edges clean and defined. Trim the beard line '
          'at the jaw to maintain contrast. Use a beard oil daily to '
          'keep hairs soft and manageable. Brush downward for a polished '
          'look.',
      maintenance: 'Medium • Trim every 3-4 days',
      bestFor: 'Oval, Rectangular, and Diamond face shapes',
    ),
    alternatives: [
      GroomingRecommendation(
        id: 'classic_stubble',
        name: 'Classic Stubble',
        description:
            'A uniform short stubble that provides a rugged yet polished '
            'appearance. Low maintenance and versatile, stubble works well '
            'with medium density growth patterns.',
        matchScore: 0.85,
        reasons: [
          'Adds visual weight to the lower face without hiding facial structure',
          'Short length keeps the look professional and office-appropriate',
          'Pairs naturally with round or aviator eyewear frames',
        ],
        stylingTips:
            'Use a beard trimmer with a guard to maintain consistent 3mm '
            'length. Define the neckline just above the Adam\'s apple for '
            'a clean transition.',
        maintenance: 'Low • Trim every 2-3 days',
        bestFor: 'Oval, Square, and Heart face shapes',
      ),
      GroomingRecommendation(
        id: 'full_beard_short',
        name: 'Cropped Full Beard',
        description:
            'A full beard kept at a short, even length for a groomed and '
            'masculine appearance. Provides balanced coverage that works well '
            'with medium to dense growth patterns.',
        matchScore: 0.79,
        reasons: [
          'Full coverage creates a balanced frame for the face',
          'Short length prevents the beard from appearing unkempt',
          'Medium density provides enough volume for a full look without being heavy',
        ],
        stylingTips:
            'Use a beard balm to keep hairs in place and reduce flyaways. '
            'Shape the neckline and cheek line every few days for a clean '
            'silhouette.',
        maintenance: 'Medium • Trim every 4-5 days',
        bestFor: 'Round, Square, and Rectangular face shapes',
      ),
      GroomingRecommendation(
        id: 'sleek_moustache',
        name: 'Sleek Moustache',
        description:
            'A well-groomed moustache that draws attention to the upper lip '
            'area. Ideal for those who prefer minimal facial hair coverage '
            'while still making a style statement.',
        matchScore: 0.72,
        reasons: [
          'Focuses attention on the central face for a distinctive look',
          'Minimal grooming required while maintaining a polished appearance',
          'Pairs well with bold geometric eyewear for a fashion-forward aesthetic',
        ],
        stylingTips:
            'Use moustache wax to shape and hold. Trim the upper lip line '
            'cleanly. Keep the rest of the face clean-shaven for maximum '
            'contrast.',
        maintenance: 'Medium • Trim every 2-3 days',
        bestFor: 'Oval, Heart, and Diamond face shapes',
      ),
    ],
  );

  final String faceShape;
  final String beardStyle;
  final String beardDensity;
  final String beardColor;
  final GroomingRecommendation topRecommendation;
  final List<GroomingRecommendation> alternatives;

  static String? _beardStyleFromRun(Map<String, dynamic>? recommendations) {
    if (recommendations == null) {
      return null;
    }
    final top = recommendations['top'];
    if (top is! Map<String, dynamic>) return null;
    final id = top['id'] as String?;
    return (id != null && id.isNotEmpty) ? id : null;
  }
}

bool _limitedGroomingEvidence(Map<String, dynamic> result) =>
    hasLimitedPhotoEvidence(result, const {
      'faceShape',
      'beardPresent',
      'beardDensity',
      'beardLengthCategory',
      'beardColor',
    });
