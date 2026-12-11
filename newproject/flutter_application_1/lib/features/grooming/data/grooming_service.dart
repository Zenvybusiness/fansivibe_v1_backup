import 'dart:math';

import 'package:flutter/foundation.dart';

import 'package:fansivibe/features/grooming/data/grooming_client.dart';
import 'package:fansivibe/features/grooming/data/grooming_guidance_models.dart';
import 'package:fansivibe/features/grooming/data/grooming_models.dart';
import 'package:fansivibe/features/learning/learning_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// Orchestrates the grooming analysis flow.
///
/// Submits a grooming analysis for the user's face profile, polls until the
/// backend run completes, then exposes the result. When the server is
/// unreachable or no face profile exists yet, it falls back to the offline
/// mock result so the flow never breaks.
class GroomingService extends ChangeNotifier {
  GroomingService({GroomingClient? client, LearningRepository? learning})
    : _client = client ?? GroomingClient(),
      _learning = learning;

  static final int totalStages = 5;

  final GroomingClient _client;
  LearningRepository? _learning;
  final Random _random = Random();

  bool _isProcessing = false;
  bool get isProcessing => _isProcessing;

  bool _isFailed = false;
  bool get isFailed => _isFailed;

  bool _isCompleted = false;
  bool get isCompleted => _isCompleted;

  int _completedStageCount = 0;
  int get completedStageCount => _completedStageCount;

  String? _analysisError;
  String? get analysisError => _analysisError;

  GroomingAnalysisResult? _result;
  GroomingAnalysisResult? get result => _result;

  /// Provenance parity with [HairstyleService]: true on every offline /
  /// unreachable / failed path that resolves the mock, so callers can
  /// render an honest error instead of posing mock content as real.
  bool _usedMockResult = false;
  bool get isMockResult => _usedMockResult;

  bool _disposed = false;

  String? _activeIdempotencyKey;
  String? get activeIdempotencyKey => _activeIdempotencyKey;
  void resetIdempotencyKey() => _activeIdempotencyKey = null;

  /// Raw engine snapshot of the last ephemeral analysis (D-01), held for
  /// the guest save-replay stash. Null unless the last ephemeral call
  /// returned a snapshot. Never a run id (no run exists).
  Map<String, dynamic>? _lastEphemeralSnapshot;
  Map<String, dynamic>? get lastEphemeralSnapshot => _lastEphemeralSnapshot;

  /// Wire the learning repository so the analysis uses the user's stored face
  /// profile instead of falling back to the offline mock result.
  GroomingGuidanceRequest? _guidanceRequest;
  GroomingGuidanceResult? _guidance;
  GroomingGuidanceResult? get guidance => _guidance;
  GuidanceFailure? _guidanceFailure;
  GuidanceFailure? get guidanceFailure => _guidanceFailure;
  String? _continuation;
  bool get canRefineGuidance => _continuation != null;
  bool _guidanceBusy = false;
  bool get guidanceBusy => _guidanceBusy;
  int _guidanceGeneration = 0;
  ({GuidanceQuestion question, Object value})? _lastGuidanceAnswer;
  ({GuidanceQuestion question, Object value})? get lastGuidanceAnswer =>
      _lastGuidanceAnswer;

  Future<void> evaluateGuidance(GroomingGuidanceRequest request) async {
    if (_disposed || _guidanceBusy) return;
    if (_guidanceRequest == null) {
      AuthSession.authVersion.addListener(_clearGuidanceOnAuthChange);
    }
    _guidanceRequest = request;
    await restartGuidance();
  }

  Future<void> restartGuidance() async {
    final request = _guidanceRequest;
    if (_disposed || _guidanceBusy || request == null) return;
    _continuation = null;
    _lastGuidanceAnswer = null;
    await _postGuidance(request.toJson());
  }

  Future<void> answerGuidance(GuidanceQuestion question, Object value) async {
    final receipt = _continuation;
    if (_disposed || _guidanceBusy || receipt == null) return;
    final offered =
        _guidance?.questions.any((item) => item.key == question.key) ?? false;
    if (!offered && _lastGuidanceAnswer?.question.key != question.key) return;
    await _postGuidance(
      {
        'operation': 'answer',
        'contract_version': 'k8r4.v1',
        'continuation': receipt,
        'answer': {'key': question.key, 'value': value},
      },
      answer: (question: question, value: value),
    );
  }

  Future<void> _postGuidance(
    Map<String, Object?> request, {
    ({GuidanceQuestion question, Object value})? answer,
  }) async {
    final generation = ++_guidanceGeneration;
    _guidanceBusy = true;
    _guidanceFailure = null;
    _safeNotify();
    try {
      final response = await _client.postGuidance(request);
      if (_disposed || generation != _guidanceGeneration) return;
      _guidance = response.result;
      _continuation = response.continuation;
      _lastGuidanceAnswer = _continuation == null ? null : answer;
    } on GuidanceFailure catch (failure) {
      if (_disposed || generation != _guidanceGeneration) return;
      _guidanceFailure = failure;
      if (failure == GuidanceFailure.expired ||
          failure == GuidanceFailure.sessionChanged) {
        _continuation = null;
        _lastGuidanceAnswer = null;
      }
    } finally {
      if (!_disposed && generation == _guidanceGeneration) {
        _guidanceBusy = false;
        _safeNotify();
      }
    }
  }

  void _clearGuidanceOnAuthChange() {
    _guidanceGeneration++;
    _guidance = null;
    _continuation = null;
    _lastGuidanceAnswer = null;
    _guidanceBusy = false;
    _guidanceFailure = GuidanceFailure.sessionChanged;
    _safeNotify();
  }

  void attachLearning(LearningRepository learning) {
    _learning = learning;
  }

  /// Runs the analysis and returns the result.
  ///
  /// Drives [completedStageCount] forward as real transitions happen: the
  /// pipeline completes when the backend run is finished (or when the offline
  /// fallback has produced its result). When the backend is reachable but the
  /// run ends in `failed`, [analysisError] is set so callers can surface the
  /// typed failure; the offline fallback still resolves so the flow never
  /// breaks (documented Stage 6-7 design decision).
  Future<GroomingAnalysisResult> runAnalysis({
    String? faceShape,
    String? beardStyle,
    String? beardDensity,
    String? beardColor,
    String? idempotencyKey,
    String? journey,
  }) async {
    final effectiveKey =
        idempotencyKey ??
        (_activeIdempotencyKey ??= newGroomingIdempotencyKey());
    _isProcessing = true;
    _completedStageCount = 0;
    _analysisError = null;
    _result = null;
    _usedMockResult = false;
    _isFailed = false;
    _isCompleted = false;
    _safeNotify();

    // ponytail: mock stays the return value for now (callers + tests
    // pin the type), but every mock path now sets _usedMockResult and
    // _analysisError so UI can fail closed instead of posing success.
    GroomingAnalysisResult resolved = GroomingAnalysisResult.mock;
    final storedFaceShape = _learning?.face?.faceShape;
    final effectiveFaceShape =
        (storedFaceShape != null && storedFaceShape.isNotEmpty)
        ? storedFaceShape
        : (faceShape != null && faceShape.isNotEmpty ? faceShape : null);

    final hasFaceShape =
        effectiveFaceShape != null && effectiveFaceShape.isNotEmpty;
    final hasManualInputs =
        (beardStyle != null && beardStyle.isNotEmpty) ||
        (beardDensity != null && beardDensity.isNotEmpty) ||
        (beardColor != null && beardColor.isNotEmpty);

    if (!hasFaceShape && !hasManualInputs) {
      _usedMockResult = true;
      _analysisError = 'No face profile yet. Complete a face scan first.';
      resolved = GroomingAnalysisResult.mock;
    } else {
      final runId = await _client.submitGroomingAnalysis(
        faceShape: effectiveFaceShape,
        beardStyle: beardStyle,
        beardDensity: beardDensity,
        beardColor: beardColor,
        idempotencyKey: effectiveKey,
        journey: journey,
      );
      if (runId == null) {
        _usedMockResult = true;
        _analysisError =
            _client.lastSubmitError ??
            'Grooming service unreachable. Please try again.';
        resolved = GroomingAnalysisResult.mock;
      } else {
        final run = await _client.pollGroomingRun(runId: runId);
        if (run != null && run.isFailed) {
          _analysisError =
              run.error?['message'] as String? ??
              'Grooming analysis failed. Please try again.';
          _isFailed = true;
          _usedMockResult = true;
          resolved = GroomingAnalysisResult.mock;
        } else if (run == null) {
          _analysisError = 'Grooming service unreachable. Please try again.';
          _usedMockResult = true;
          resolved = GroomingAnalysisResult.mock;
        } else if (run.result == null) {
          _analysisError =
              'Grooming analysis returned no result. Please try again.';
          _usedMockResult = true;
          resolved = GroomingAnalysisResult.mock;
        } else {
          try {
            _usedMockResult = false;
            resolved = GroomingAnalysisResult.fromRunResult(
              run,
              requestFaceShape: effectiveFaceShape,
              requestBeardStyle: beardStyle,
              requestBeardDensity: beardDensity,
              requestBeardColor: beardColor,
            );
          } catch (_) {
            _analysisError = 'Grooming analysis failed. Please try again.';
            _usedMockResult = true;
            resolved = GroomingAnalysisResult.mock;
          }
        }
        _isCompleted = true;
      }
    }

    if (_analysisError == null && !_usedMockResult) {
      _activeIdempotencyKey = null;
    }

    if (_disposed) return resolved;

    _result = resolved;
    _isProcessing = false;
    _completedStageCount = totalStages;
    _safeNotify();
    return resolved;
  }

  /// Runs a synchronous ephemeral guest analysis (D-01, no polling).
  ///
  /// Guest-only path: the grounding face profile travels in the request
  /// (guests own no stored profile — [faceShape] is a user-chosen option
  /// id, never invented) and the returned engine snapshot is parsed with
  /// the existing [GroomingAnalysisResult.fromSnapshot] parser. No run id
  /// is ever invented. Stage/error/mock-fallback semantics mirror
  /// [runAnalysis] so callers keep one contract.
  Future<GroomingAnalysisResult> runEphemeralAnalysis({
    required String faceShape,
    String? beardStyle,
    String? beardDensity,
    String? beardColor,
    String skinTone = '',
    String bodyType = '',
    String styleType = '',
  }) async {
    _isProcessing = true;
    _completedStageCount = 0;
    _analysisError = null;
    _result = null;
    _usedMockResult = false;
    _isFailed = false;
    _isCompleted = false;
    _safeNotify();

    GroomingAnalysisResult resolved = GroomingAnalysisResult.mock;
    final outcome = await _client.submitGroomingEphemeral(
      faceShape: faceShape,
      beardStyle: beardStyle,
      skinTone: skinTone,
      bodyType: bodyType,
      styleType: styleType,
    );
    final snapshot = outcome.snapshot;
    if (snapshot == null) {
      _analysisError = _describeEphemeralReason(outcome.failureReason);
      _isFailed = true;
      _usedMockResult = true;
      _lastEphemeralSnapshot = null;
    } else {
      try {
        resolved = GroomingAnalysisResult.fromSnapshot(
          snapshot,
          requestBeardStyle: beardStyle,
          requestBeardDensity: beardDensity,
          requestBeardColor: beardColor,
        );
        _usedMockResult = false;
        _lastEphemeralSnapshot = snapshot;
      } catch (_) {
        _analysisError = 'Grooming analysis failed. Please try again.';
        _isFailed = true;
        _usedMockResult = true;
        _lastEphemeralSnapshot = null;
        resolved = GroomingAnalysisResult.mock;
      }
    }
    _isCompleted = true;

    if (_disposed) return resolved;

    _result = resolved;
    _isProcessing = false;
    _completedStageCount = totalStages;
    _safeNotify();
    return resolved;
  }

  /// Maps an ephemeral failure reason to user-facing copy.
  String _describeEphemeralReason(String? reason) {
    if (reason == 'rate_limited') {
      return 'Too many requests. Please wait a moment and try again.';
    }
    if (reason == 'service_unavailable' || reason == 'unreachable') {
      return 'Grooming service unreachable. Please try again.';
    }
    if (reason != null && reason.isNotEmpty && reason != 'request_failed') {
      return 'Grooming analysis failed ($reason). Please try again.';
    }
    return 'Grooming analysis failed. Please try again.';
  }

  /// Lists the user's analysis runs (summary rows).
  ///
  /// Returns an empty list when the backend is unreachable.
  Future<List<GroomingRecommendation>> listRuns() async {
    final runs = await _client.listRuns();
    if (runs == null) return const [];
    return runs
        .map(
          (e) => e != null
              ? GroomingRecommendation.fromBackend({
                  'id': e['run_id'] as String?,
                  'name': e['run_type'] as String? ?? '',
                  'description': '',
                  'matchScore': 0.0,
                  'reasons': <dynamic>[],
                  'stylingTips': '',
                  'maintenance': '',
                  'bestFor': '',
                  'icon': null,
                })
              : const GroomingRecommendation(
                  id: '',
                  name: '',
                  description: '',
                  matchScore: 0.0,
                  reasons: [],
                  stylingTips: '',
                  maintenance: '',
                  bestFor: '',
                ),
        )
        .toList(growable: false);
  }

  /// Lists the user's saved looks (endpoint #24).
  ///
  /// Returns an empty list when the backend is unreachable, matching the
  /// app-wide graceful fallback behavior.
  Future<List<dynamic>> listSavedLooks() async {
    final looks = await _client.listSavedLooks();
    if (looks == null) return const [];
    return looks;
  }

  /// Saves a grooming recommendation to the user's saved looks.
  ///
  /// Uses an idempotency key so retries never create duplicates. Returns true
  /// when the backend accepted the save.
  Future<bool> saveGroomingLook({
    required GroomingRecommendation recommendation,
    required String title,
  }) async {
    final account = AuthSession.authVersion.value;
    final token = AuthSession.token;
    final idempotencyKey =
        '${DateTime.now().microsecondsSinceEpoch}-${_random.nextInt(0xffffffff)}';
    final ok = await _client.saveGroomingLook(
      lookId: recommendation.id,
      title: title,
      snapshot: {
        'lookId': recommendation.id,
        'title': recommendation.name,
        'matchScore': recommendation.matchScore,
        'reasons': recommendation.reasons,
        'stylingTips': recommendation.stylingTips,
        'maintenance': recommendation.maintenance,
        'bestFor': recommendation.bestFor,
        'icon': recommendation.icon,
      },
      idempotencyKey: idempotencyKey,
    );
    if (_disposed ||
        account != AuthSession.authVersion.value ||
        token != AuthSession.token) {
      return false;
    }
    if (ok) {
      _learning?.recordSignal('look_saved', recommendation.name);
    }
    return ok;
  }

  void _safeNotify() {
    if (_disposed) return;
    notifyListeners();
  }

  /// Test-only hook: mark the pipeline finished with [result].
  @visibleForTesting
  void completeWith(GroomingAnalysisResult result) {
    _usedMockResult = identical(result, GroomingAnalysisResult.mock);
    _result = result;
    _completedStageCount = totalStages;
    _isProcessing = false;
    _safeNotify();
  }

  /// Test-only hook: simulate a backend `failed` run.
  @visibleForTesting
  void setAnalysisError(String message) {
    _usedMockResult = true;
    _analysisError = message;
    _completedStageCount = totalStages;
    _isProcessing = false;
    _safeNotify();
  }

  @override
  void dispose() {
    _disposed = true;
    if (_guidanceRequest != null) {
      AuthSession.authVersion.removeListener(_clearGuidanceOnAuthChange);
    }
    _guidanceRequest = null;
    _guidance = null;
    _continuation = null;
    _lastGuidanceAnswer = null;
    _client.dispose();
    super.dispose();
  }
}
