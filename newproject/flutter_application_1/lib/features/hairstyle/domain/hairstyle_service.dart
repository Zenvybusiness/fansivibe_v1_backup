import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';

import 'package:fansivibe/features/hairstyle/data/hairstyle_client.dart';
import 'package:fansivibe/features/hairstyle/data/hairstyle_mock_data.dart';
import 'package:fansivibe/features/hairstyle/data/hairstyle_models.dart';
import 'package:fansivibe/features/hairstyle/domain/face_scan_votes.dart';
import 'package:fansivibe/features/learning/learning_repository.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/analytics/analytics_service.dart';

/// Orchestrates the hairstyle analysis flow.
///
/// Submits a hairstyle analysis for the user's face profile, polls until the
/// backend run completes, then exposes the result. When the server is
/// unreachable or no face profile exists yet, it falls back to the offline
/// mock result so the flow never breaks.
class HairstyleService extends ChangeNotifier {
  HairstyleService({
    HairstyleClient? client,
    LearningRepository? learning,
    Future<FacialProfileState?> Function()? fetchFacialProfile,
  }) : _client = client ?? HairstyleClient(),
       _learning = learning,
       _fetchFacialProfile =
           fetchFacialProfile ??
           (() => UserProfileRepositoryImpl().fetchFacialProfile(
             journey: 'hairstyle',
           )) {
    _analytics = AnalyticsService.instance;
  }

  static final int totalStages = HairstyleProcessingStage.mockStages.length;

  final HairstyleClient _client;
  LearningRepository? _learning;
  final Future<FacialProfileState?> Function() _fetchFacialProfile;
  late final AnalyticsService _analytics;
  final Random _random = Random();

  bool _isProcessing = false;
  bool get isProcessing => _isProcessing;

  int _completedStageCount = 0;
  int get completedStageCount => _completedStageCount;

  String? _analysisError;
  String? get analysisError => _analysisError;

  HairstyleAnalysisResult? _result;
  HairstyleAnalysisResult? get result => _result;

  bool _disposed = false;

  /// How the current analysis resolved — explicit REAL vs MOCK provenance.
  ///
  /// `false` only when the backend produced a real completed run; every
  /// fallback path (no face profile, unreachable, failed run) is `true`.
  bool _usedMockResult = false;
  bool get isMockResult => _usedMockResult;

  /// Terminal outcome of the last analysis ("offline" | "completed" |
  /// "failed" | "unreachable") used to report an honest run status.
  String _runOutcome = 'offline';

  /// The idempotency key last sent to `POST /v1/looks/saved` (authoritative
  /// value the `recommendation_saved` analytic must report).
  String? _lastIdempotencyKey;
  String? get lastIdempotencyKey => _lastIdempotencyKey;

  /// Whether the on-device `look_saved` signal was committed by the last save.
  bool _lastSavedSignalCommitted = false;
  bool get lastSavedSignalCommitted => _lastSavedSignalCommitted;

  final Map<String, Future<bool>> _inFlightSaves = {};
  final Map<String, String> _pendingSaveIdempotencyKeys = {};

  /// Wire the learning repository so the analysis uses the user's stored face
  /// profile instead of falling back to the offline result.
  void attachLearning(LearningRepository learning) {
    _learning = learning;
  }

  String? _activeIdempotencyKey;
  String? get activeIdempotencyKey => _activeIdempotencyKey;
  void resetIdempotencyKey() => _activeIdempotencyKey = null;

  /// Runs the analysis and returns the result.
  ///
  /// When [imageBytes] are supplied (real face-scan photo held in memory by
  /// the scan screen), they are uploaded as a real multipart `image` part and
  /// analyzed by the backend appearance analyzer. Otherwise the stored face
  /// profile path is used. Drives [completedStageCount] forward as real
  /// transitions happen: the pipeline completes when the backend run is
  /// finished (or when the offline fallback has produced its result). When
  /// the backend is reachable but the run ends in `failed`, [analysisError]
  /// is set so callers can surface the typed failure; the offline fallback
  /// still resolves so the flow never breaks (documented Stage 6-7 design
  /// decision). A backend-produced real analysis is never marked as mock.
  Future<HairstyleAnalysisResult> runAnalysis({
    Uint8List? imageBytes,
    String? imageFilename,
    String? imageContentType,
    String? idempotencyKey,
  }) async {
    final effectiveKey =
        idempotencyKey ??
        (_activeIdempotencyKey ??= newHairstyleIdempotencyKey());
    _isProcessing = true;
    _completedStageCount = 0;
    _analysisError = null;
    _result = null;
    _runOutcome = 'offline';
    _safeNotify();

    HairstyleAnalysisResult resolved;
    if (imageBytes != null && imageBytes.isNotEmpty) {
      resolved = await _resolveBackendRun(
        _client.submitHairstyleAnalysis(
          imageBytes: imageBytes,
          imageFilename: imageFilename,
          imageContentType: imageContentType,
          idempotencyKey: effectiveKey,
        ),
      );
    } else if (AuthSession.isAuthenticated) {
      resolved = await _runAuthenticatedProfile(effectiveKey);
    } else {
      final faceShape = _learning?.face?.faceShape;

      if (faceShape == null || faceShape.isEmpty) {
        _usedMockResult = true;
        resolved = HairstyleAnalysisResult.mock;
      } else {
        resolved = await _resolveBackendRun(
          _client.submitHairstyleAnalysis(idempotencyKey: effectiveKey),
        );
      }
    }

    if (_analysisError == null && !_usedMockResult) {
      _activeIdempotencyKey = null;
    }

    // Emit appearance_scan_completed exactly once per analysis run with an
    // honest run status (offline mock resolution never reports "failed").
    _analytics.emitAppearanceScanCompleted(
      runStatus: _getRunStatus(),
      errorCode: _analysisError,
      pollAttempts: 0,
    );

    if (_disposed) return resolved;

    _result = resolved;
    _completedStageCount = totalStages;
    _isProcessing = false;
    _safeNotify();
    return resolved;
  }

  Future<HairstyleAnalysisResult> _runAuthenticatedProfile(String key) async {
    final authVersion = AuthSession.authVersion.value;
    final state = await _fetchFacialProfile();
    if (_disposed || authVersion != AuthSession.authVersion.value) {
      return _profileFailure('Your account changed. Open Hairstyle again.');
    }
    final assessment = state?.assessment;
    if (assessment == null) {
      return _profileFailure(
        'Could not check your facial profile. Try again or capture new photos.',
      );
    }
    if (!assessment.canReuseFacialProfile || assessment.needsFacialScan) {
      return _profileFailure(
        assessment.outdatedSubjects.isNotEmpty
            ? 'Your facial profile is outdated. Go back and capture new photos.'
            : 'More facial detail is needed. Go back and capture facial photos.',
      );
    }
    final result = await _resolveBackendRun(
      _client.submitHairstyleAnalysis(idempotencyKey: key),
      authVersion: authVersion,
    );
    if (authVersion != AuthSession.authVersion.value) {
      return _profileFailure('Your account changed. Open Hairstyle again.');
    }
    if (_usedMockResult && _analysisError == null) {
      return _profileFailure(
        'Could not finish hairstyle analysis. Try again or capture new photos.',
      );
    }
    return result;
  }

  HairstyleAnalysisResult _profileFailure(String message) {
    _runOutcome = 'failed';
    _usedMockResult = true;
    _analysisError = message;
    return HairstyleAnalysisResult.mock;
  }

  /// Raw engine snapshot of the last ephemeral analysis (D-01), held for
  /// the guest save-replay stash. Null unless the last ephemeral call
  /// returned a snapshot. Never a run id (no run exists).
  Map<String, dynamic>? _lastEphemeralSnapshot;
  Map<String, dynamic>? get lastEphemeralSnapshot => _lastEphemeralSnapshot;

  /// Runs a synchronous ephemeral guest analysis (D-01, no polling).
  ///
  /// Guest-only path: submits the image to the unauthenticated ephemeral
  /// endpoint and parses the returned engine snapshot with the existing
  /// [HairstyleAnalysisResult.fromRunResult] parser — no run id is ever
  /// invented (there is no analysis run). Stage/analytics/mock-fallback
  /// semantics mirror [runAnalysis] so callers keep one contract:
  /// a real snapshot resolves honestly, every failure sets
  /// [analysisError] with user-facing copy and falls back to mock.
  Future<HairstyleAnalysisResult> runEphemeralAnalysis({
    Uint8List? imageBytes,
    String? imageFilename,
    String? imageContentType,
  }) async {
    _isProcessing = true;
    _completedStageCount = 0;
    _analysisError = null;
    _result = null;
    _runOutcome = 'offline';
    _safeNotify();

    HairstyleAnalysisResult resolved;
    if (imageBytes == null || imageBytes.isEmpty) {
      _usedMockResult = true;
      _lastEphemeralSnapshot = null;
      _analysisError = 'No photo to analyze. Please capture or pick one first.';
      resolved = HairstyleAnalysisResult.mock;
    } else {
      final outcome = await _client.submitHairstyleEphemeral(
        imageBytes: imageBytes,
        imageFilename: imageFilename,
        imageContentType: imageContentType,
      );
      final snapshot = outcome.snapshot;
      if (snapshot == null) {
        _runOutcome = 'failed';
        _usedMockResult = true;
        _lastEphemeralSnapshot = null;
        _analysisError = _describeEphemeralReason(outcome.failureReason);
        resolved = HairstyleAnalysisResult.mock;
      } else {
        try {
          resolved = HairstyleAnalysisResult.fromRunResult(snapshot);
          _runOutcome = 'completed';
          _usedMockResult = false;
          _lastEphemeralSnapshot = snapshot;
        } catch (_) {
          _runOutcome = 'failed';
          _usedMockResult = true;
          _lastEphemeralSnapshot = null;
          _analysisError = 'Hairstyle analysis failed. Please try again.';
          resolved = HairstyleAnalysisResult.mock;
        }
      }
    }

    _analytics.emitAppearanceScanCompleted(
      runStatus: _getRunStatus(),
      errorCode: _analysisError,
      pollAttempts: 0,
    );

    if (_disposed) return resolved;

    _result = resolved;
    _completedStageCount = totalStages;
    _isProcessing = false;
    _safeNotify();
    return resolved;
  }

  /// Maps an ephemeral failure reason to the same user-facing copy the
  /// run-based path uses ([_describeError] parity for analyzer reasons).
  String _describeEphemeralReason(String? reason) {
    if (reason == 'no_face_detected' ||
        reason == 'ambiguous_subject' ||
        reason == 'low_confidence') {
      return 'Please choose a photo with a person visible.';
    }
    if (reason == 'rate_limited') {
      return 'Too many requests. Please wait a moment and try again.';
    }
    if (reason == 'service_unavailable' || reason == 'unreachable') {
      return 'Analysis is temporarily unavailable. Please try again later.';
    }
    if (reason == 'empty_image') {
      return 'No photo to analyze. Please capture or pick one first.';
    }
    return 'Hairstyle analysis failed. Please try again.';
  }

  /// Runs guided multi-angle analysis (FRONT/LEFT/RIGHT).
  ///
  /// Each view is submitted through the existing single-image endpoint and
  /// polled to a terminal run; [aggregateFaceScanVotes] then picks the
  /// majority view deterministically. Returns the majority view's typed
  /// backend result, or null with [analysisError] set when too few views
  /// are valid or they disagree (explicit ambiguity — never a guess, never
  /// mock). Only safe metadata is logged (byte lengths, run ids, elapsed).
  Future<HairstyleAnalysisResult?> runMultiAngleAnalysis({
    required Uint8List frontBytes,
    String? frontName,
    required Uint8List leftBytes,
    String? leftName,
    required Uint8List rightBytes,
    String? rightName,
  }) async {
    _isProcessing = true;
    _completedStageCount = 0;
    _analysisError = null;
    _result = null;
    _runOutcome = 'offline';
    _safeNotify();

    final stopwatch = Stopwatch()..start();
    debugPrint(
      'Multi-angle submit: bytes(front=${frontBytes.length},'
      'left=${leftBytes.length},right=${rightBytes.length})',
    );
    final views = [
      (frontBytes, frontName ?? 'face_front.jpg'),
      (leftBytes, leftName ?? 'face_left.jpg'),
      (rightBytes, rightName ?? 'face_right.jpg'),
    ];
    final runs = <AnalysisRun?>[];
    for (final view in views) {
      final runId = await _client.submitHairstyleAnalysis(
        imageBytes: view.$1,
        imageFilename: view.$2,
      );
      if (runId == null) {
        runs.add(null);
        continue;
      }
      debugPrint('Multi-angle run accepted: run_id=$runId');
      runs.add(await _client.pollAnalysisRun(runId: runId));
    }
    stopwatch.stop();
    debugPrint(
      'Multi-angle polling done: elapsed_ms=${stopwatch.elapsedMilliseconds}',
    );

    final winner = aggregateFaceScanVotes(runs);
    if (winner == null) {
      _runOutcome = 'failed';
      _usedMockResult = true;
      _analysisError =
          'The three views didn\'t give a clear answer. Please retake '
          'them in good light, facing the guide.';
      _isProcessing = false;
      _safeNotify();
      return null;
    }
    // A winning run without a payload carries no result to render.
    if (winner.result == null) {
      _runOutcome = 'failed';
      _usedMockResult = true;
      _analysisError =
          'Hairstyle analysis returned no result. Please try again.';
      _isProcessing = false;
      _safeNotify();
      return null;
    }
    final resolved = hairstyleResultFromRun(winner);
    _analytics.emitAppearanceScanCompleted(
      runStatus: 'completed',
      errorCode: null,
      pollAttempts: 0,
    );
    if (_disposed) return resolved;
    _result = resolved;
    _runOutcome = 'completed';
    _usedMockResult = false;
    _completedStageCount = totalStages;
    _isProcessing = false;
    _safeNotify();
    return resolved;
  }

  /// Submits [submitFuture] then polls to a terminal run, mapping the
  /// outcome to a result with honest mock provenance. Shared by the image
  /// and profile-reference submit paths so polling/failed handling stays
  /// identical (30 attempts, 600 ms interval live in the client).
  Future<HairstyleAnalysisResult> _resolveBackendRun(
    Future<String?> submitFuture, {
    int? authVersion,
  }) async {
    final runId = await submitFuture;
    if (authVersion != null && authVersion != AuthSession.authVersion.value) {
      return _profileFailure('Your account changed. Open Hairstyle again.');
    }
    if (runId == null) {
      _runOutcome = 'unreachable';
      _usedMockResult = true;
      return HairstyleAnalysisResult.mock;
    }
    final run = await _client.pollAnalysisRun(runId: runId);
    if (run != null && run.isFailed) {
      _runOutcome = 'failed';
      _usedMockResult = true;
      _analysisError = _describeError(run.error);
      return HairstyleAnalysisResult.mock;
    } else if (run != null) {
      // A completed run without a payload is a failure, never a result:
      // parsing it would fall back to mock while marked real.
      if (run.result == null) {
        _runOutcome = 'failed';
        _usedMockResult = true;
        _analysisError =
            'Hairstyle analysis returned no result. Please try again.';
        return HairstyleAnalysisResult.mock;
      }
      _runOutcome = 'completed';
      _usedMockResult = false;
      return hairstyleResultFromRun(run);
    } else {
      _runOutcome = 'unreachable';
      _usedMockResult = true;
      return HairstyleAnalysisResult.mock;
    }
  }

  String _getRunStatus() {
    switch (_runOutcome) {
      case 'failed':
      case 'unreachable':
        return 'failed';
      case 'completed':
      case 'offline':
        return 'completed';
      default:
        return 'completed';
    }
  }

  /// Maps a failed-run `error` (`{code, message, details?}`) to user copy.
  ///
  /// The backend analyzer is the single authority on image suitability
  /// (OllamaVisionAppearanceAdapter → CreateHairstyleImageRun fails the
  /// run with `details.reason`): `no_face_detected` (car/building/
  /// landscape/object/screenshot without a person), `ambiguous_subject`
  /// and `low_confidence` all mean "no usable person visible" and map to
  /// the validation message so the user picks another photo instead of
  /// seeing a fabricated success. Service outages keep their honest
  /// retry copy. Otherwise the backend message wins verbatim.
  String _describeError(Map<String, dynamic>? error) {
    final details = error?['details'];
    final reason = details is Map ? details['reason'] as String? : null;
    if (reason == 'no_face_detected' ||
        reason == 'ambiguous_subject' ||
        reason == 'low_confidence') {
      return 'Please choose a photo with a person visible.';
    }
    if (reason == 'analyzer_unavailable') {
      return 'Analysis is temporarily unavailable. Please try again later.';
    }
    if (reason == 'analyzer_timeout') {
      return 'Analysis timed out. Please try again.';
    }
    if (error == null) return 'Hairstyle analysis failed. Please try again.';
    final message = error['message'] as String?;
    final code = error['code'] as String?;
    if (message != null && message.isNotEmpty) return message;
    if (code != null && code.isNotEmpty) return code;
    return 'Hairstyle analysis failed. Please try again.';
  }

  /// Lists the user's analysis runs (summary rows).
  ///
  /// Returns an empty list when the backend is unreachable.
  Future<List<AnalysisRun>> listRuns() async {
    final page = await _client.listRuns();
    return page?.items ?? const [];
  }

  Future<AnalysisRun?> getRun(String runId) =>
      _client.getAnalysisRun(runId: runId);

  /// Lists the user's saved looks (endpoint #24).
  ///
  /// Returns an empty list when the backend is unreachable, matching the
  /// app-wide graceful fallback behavior.
  Future<List<SavedLook>> listSavedLooks() async {
    final page = await _client.listSavedLooks();
    return page?.items ?? const [];
  }

  /// Saves a recommendation to the user's saved looks.
  ///
  /// Uses an idempotency key so retries never create duplicates. Concurrent
  /// calls for the same logical save coalesce onto the in-flight request,
  /// retries after a failed request reuse the same idempotency key, and
  /// genuinely new saves generate a fresh key. Returns true only when the
  /// backend confirms the save.
  Future<bool> saveLook({
    required HairstyleRecommendation recommendation,
    required String title,
    bool resolveLookIdFromRecommendation = true,
  }) {
    final snapshot = recommendation.toJson();
    final signature = jsonEncode({
      'lookId': resolveLookIdFromRecommendation ? recommendation.id : null,
      'title': title,
      'snapshot': snapshot,
    });
    final inFlight = _inFlightSaves[signature];
    if (inFlight != null) {
      return inFlight;
    }

    final idempotencyKey = _pendingSaveIdempotencyKeys.putIfAbsent(
      signature,
      () =>
          '${DateTime.now().microsecondsSinceEpoch}-${_random.nextInt(0xffffffff)}',
    );
    _lastIdempotencyKey = idempotencyKey;
    _lastSavedSignalCommitted = false;

    final future = _executeSaveLook(
      recommendation: recommendation,
      title: title,
      snapshot: snapshot,
      signature: signature,
      idempotencyKey: idempotencyKey,
      resolveLookIdFromRecommendation: resolveLookIdFromRecommendation,
    );
    _inFlightSaves[signature] = future;
    return future;
  }

  Future<bool> _executeSaveLook({
    required HairstyleRecommendation recommendation,
    required String title,
    required Map<String, dynamic> snapshot,
    required String signature,
    required String idempotencyKey,
    required bool resolveLookIdFromRecommendation,
  }) async {
    try {
      final ok = await _client.saveLook(
        lookId: resolveLookIdFromRecommendation ? recommendation.id : null,
        title: title,
        snapshot: snapshot,
        idempotencyKey: idempotencyKey,
      );
      if (ok) {
        _pendingSaveIdempotencyKeys.remove(signature);
        _learning?.addSavedLook(recommendation.name);
        _lastSavedSignalCommitted = _learning != null;
      }
      return ok;
    } finally {
      _inFlightSaves.remove(signature);
    }
  }

  void _safeNotify() {
    if (_disposed) return;
    notifyListeners();
  }

  /// Test-only hook: mark the pipeline finished with [result].
  @visibleForTesting
  void completeWith(HairstyleAnalysisResult result) {
    _usedMockResult = identical(result, HairstyleAnalysisResult.mock);
    _runOutcome = _usedMockResult ? 'offline' : 'completed';
    _result = result;
    _completedStageCount = totalStages;
    _isProcessing = false;
    _safeNotify();
  }

  /// Test-only hook: simulate a backend `failed` run.
  @visibleForTesting
  void setAnalysisError(String message) {
    _runOutcome = 'failed';
    _usedMockResult = true;
    _analysisError = message;
    _completedStageCount = totalStages;
    _isProcessing = false;
    _safeNotify();
  }

  @override
  void dispose() {
    _disposed = true;
    _client.dispose();
    super.dispose();
  }
}
