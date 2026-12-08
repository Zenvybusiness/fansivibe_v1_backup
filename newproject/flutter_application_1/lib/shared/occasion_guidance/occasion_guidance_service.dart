import 'package:flutter/foundation.dart';

import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_client.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_models.dart';

class OccasionGuidanceAnswerRecord {
  const OccasionGuidanceAnswerRecord({
    required this.question,
    required this.value,
  });

  final OccasionClarificationQuestion question;
  final String value;

  OccasionAnswerInput toInput() =>
      OccasionAnswerInput(questionId: question.questionId, value: value);
}

/// Ephemeral, in-memory state for one occasion-guidance conversation.
///
/// Continuations, answers, and corrections live only for this instance:
/// nothing is written to local storage, profiles, or the wardrobe. An auth
/// change discards the whole conversation. The initial evaluation is kept
/// verbatim because the backend binds the continuation token to it; answers
/// are replayed in order on every continued operation. Guests never receive
/// a continuation, so answer operations are unavailable to them — they
/// refine through fresh evaluations or stateless corrections instead.
class OccasionGuidanceService extends ChangeNotifier {
  OccasionGuidanceService({OccasionGuidanceClient? client})
    : _client = client ?? OccasionGuidanceClient() {
    AuthSession.authVersion.addListener(_onAuthChanged);
  }

  static const int maxAnswers = 3;

  final OccasionGuidanceClient _client;

  OccasionGuidanceResult? _result;
  OccasionGuidanceResult? _baselineResult;
  OccasionGuidanceFailure? _failure;
  OccasionGuidanceRequest? _initialRequest;
  OccasionGuidanceRequest? _activeRequest;
  String? _continuation;
  bool _busy = false;
  bool _disposed = false;
  int _generation = 0;
  final List<OccasionGuidanceAnswerRecord> _answers = [];

  OccasionGuidanceResult? get result => _result;
  OccasionGuidanceResult? get baselineResult => _baselineResult;
  OccasionGuidanceFailure? get failure => _failure;
  OccasionGuidanceRequest? get initialRequest => _initialRequest;
  OccasionGuidanceRequest? get activeRequest => _activeRequest;
  bool get busy => _busy;
  bool get hasStarted => _result != null || _failure != null || _busy;
  bool get isGuest => !AuthSession.isAuthenticated;
  bool get canAnswerMore =>
      _continuation != null && _answers.length < maxAnswers;
  List<OccasionGuidanceAnswerRecord> get answers => List.unmodifiable(_answers);
  OccasionGuidanceAnswerRecord? get lastAnswer =>
      _answers.isEmpty ? null : _answers.last;

  /// At most three prioritized clarification questions.
  List<OccasionClarificationQuestion> get answerableQuestions => [
    for (final q
        in _result?.questions ?? const <OccasionClarificationQuestion>[])
      if (q.isSupported) q,
  ].take(maxAnswers).toList(growable: false);

  Future<void> evaluate(OccasionGuidanceRequest request) async {
    final generation = ++_generation;
    _initialRequest = request;
    _activeRequest = request;
    _result = null;
    _baselineResult = null;
    _failure = null;
    _continuation = null;
    _answers.clear();
    _busy = true;
    _notify();

    final outcome = await _client.evaluate(request);
    if (_disposed || generation != _generation) return;
    _apply(outcome, isBaseline: true);
  }

  Future<void> answer(
    OccasionClarificationQuestion question,
    String value,
  ) async {
    final continuation = _continuation;
    final initial = _initialRequest;
    final trimmed = value.trim();
    if (_busy || continuation == null || initial == null) return;
    if (trimmed.isEmpty) return;
    if (!canAnswerMore) return;
    if (!answerableQuestions.any((q) => q.questionId == question.questionId)) {
      return;
    }

    final generation = ++_generation;
    _busy = true;
    _failure = null;
    _notify();

    final outcome = await _client.answer(
      initial: initial,
      answers: [for (final a in _answers) a.toInput()],
      answer: OccasionAnswerInput(
        questionId: question.questionId,
        value: trimmed,
      ),
      continuation: continuation,
    );
    if (_disposed || generation != _generation) return;
    if (outcome.result != null) {
      _answers.add(
        OccasionGuidanceAnswerRecord(question: question, value: trimmed),
      );
    }
    _apply(outcome);
  }

  /// Applies a temporary correction. With a live continuation the verbatim
  /// initial evaluation is replayed (the token is bound to it) and prior
  /// answers are preserved; without one (guest), the current active request
  /// is corrected statelessly and the correction is merged into it so later
  /// checks keep the temporary requirement.
  Future<void> correct({
    required Map<String, dynamic> corrections,
    String? itemId,
  }) async {
    final active = _activeRequest;
    if (_busy || active == null || corrections.isEmpty) return;

    final generation = ++_generation;
    _busy = true;
    _failure = null;
    _notify();

    final continuation = _continuation;
    final outcome = await _client.correct(
      evaluation: continuation != null ? (_initialRequest ?? active) : active,
      corrections: corrections,
      itemId: itemId,
      continuation: continuation,
      answers: continuation != null
          ? [for (final a in _answers) a.toInput()]
          : const [],
    );
    if (_disposed || generation != _generation) return;
    final success = outcome.result != null;
    _apply(outcome, keepContinuationIfAbsent: true);
    if (success && itemId == null) {
      _activeRequest = _mergeEvaluationCorrections(active, corrections);
    }
  }

  /// Evaluates actual supplied alternatives. With a live continuation the
  /// backend rebinds the token to evaluation+alternatives, so the initial
  /// request is updated to match; stateless calls merge into the active
  /// request instead.
  Future<void> evaluateAlternatives(
    List<OccasionAlternativeInput> alternatives,
  ) async {
    final active = _activeRequest;
    if (_busy || active == null || alternatives.isEmpty) return;

    final generation = ++_generation;
    _busy = true;
    _failure = null;
    _notify();

    final continuation = _continuation;
    final outcome = await _client.evaluateAlternatives(
      evaluation: continuation != null ? (_initialRequest ?? active) : active,
      alternatives: alternatives,
      continuation: continuation,
      answers: continuation != null
          ? [for (final a in _answers) a.toInput()]
          : const [],
    );
    if (_disposed || generation != _generation) return;
    final success = outcome.result != null;
    _apply(outcome, keepContinuationIfAbsent: true);
    if (success) {
      final merged = (continuation != null ? _initialRequest : active);
      if (merged != null) {
        final updated = merged.copyWith(alternatives: alternatives);
        _activeRequest = updated;
        if (continuation != null) _initialRequest = updated;
      }
    }
  }

  /// Restores the last baseline evaluation after a failed alternative check.
  void restoreBaseline() {
    if (_baselineResult == null || _disposed) return;
    _result = _baselineResult;
    _failure = null;
    _notify();
  }

  void reset() {
    _generation++;
    _clear();
    _notify();
  }

  OccasionGuidanceRequest _mergeEvaluationCorrections(
    OccasionGuidanceRequest base,
    Map<String, dynamic> corrections,
  ) {
    OccasionExposure? exposure;
    final rawExposure = corrections['exposure'];
    if (rawExposure is String) {
      for (final e in OccasionExposure.values) {
        if (e.wireName == rawExposure) exposure = e;
      }
    }
    final rawPrep = corrections['preparation_time_minutes'];
    final rawBudget = corrections['max_budget'];
    final rawOwned = corrections['owned_only'];
    return base.copyWith(
      exposure: exposure ?? base.exposure,
      preparationTimeMinutes: rawPrep is num
          ? rawPrep.toInt()
          : base.preparationTimeMinutes,
      maxBudget: rawBudget is num ? rawBudget.toDouble() : base.maxBudget,
      ownedOnly: rawOwned is bool ? rawOwned : base.ownedOnly,
    );
  }

  void _apply(
    OccasionGuidanceOutcome outcome, {
    bool isBaseline = false,
    bool keepContinuationIfAbsent = false,
  }) {
    _busy = false;
    if (outcome.result != null) {
      _result = outcome.result;
      _failure = null;
      if (keepContinuationIfAbsent) {
        _continuation = outcome.continuation ?? _continuation;
      } else {
        _continuation = outcome.continuation;
      }
      if (isBaseline && !outcome.result!.isUnavailable) {
        _baselineResult = outcome.result;
      }
    } else {
      _failure = outcome.failure;
      if (outcome.failure?.kind == OccasionGuidanceFailureKind.expired) {
        _continuation = null;
      }
    }
    _notify();
  }

  void _onAuthChanged() {
    _generation++;
    _clear();
    _notify();
  }

  void _notify() {
    if (!_disposed) notifyListeners();
  }

  void _clear() {
    _result = null;
    _baselineResult = null;
    _failure = null;
    _initialRequest = null;
    _activeRequest = null;
    _continuation = null;
    _busy = false;
    _answers.clear();
  }

  @override
  void dispose() {
    _disposed = true;
    _generation++;
    AuthSession.authVersion.removeListener(_onAuthChanged);
    super.dispose();
  }
}
