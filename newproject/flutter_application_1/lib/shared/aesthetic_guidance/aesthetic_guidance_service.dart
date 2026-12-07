import 'package:flutter/foundation.dart';

import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_client.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

class AestheticGuidanceAnswerRecord {
  const AestheticGuidanceAnswerRecord({
    required this.question,
    required this.value,
  });

  final AestheticQuestion question;
  final String value;
}

/// Ephemeral, in-memory state for K12 aesthetic guidance.
///
/// Nothing is written to local storage, profiles, or the wardrobe. Auth
/// changes clear all temporary state, answers, and refinements so another
/// account can never inherit them. Stale async responses are rejected.
class AestheticGuidanceService extends ChangeNotifier {
  AestheticGuidanceService({AestheticGuidanceClient? client})
    : _client = client ?? AestheticGuidanceClient() {
    AuthSession.authVersion.addListener(_onAuthChanged);
  }

  final AestheticGuidanceClient _client;

  AestheticGuidanceResult? _result;
  AestheticGuidanceResult? _baselineResult;
  AestheticGuidanceFailure? _failure;
  AestheticGuidanceRequest? _baseRequest;
  AestheticGuidanceRequest? _activeRequest;
  bool _busy = false;
  bool _disposed = false;
  int _generation = 0;
  final List<AestheticGuidanceAnswerRecord> _answers = [];
  final Set<String> _pinnedIds = {};
  String? _activeDirection;
  String? _activeExpression;
  bool _ownedOnlyOverride = false;

  AestheticGuidanceResult? get result => _result;
  AestheticGuidanceResult? get baselineResult => _baselineResult;
  AestheticGuidanceFailure? get failure => _failure;
  AestheticGuidanceRequest? get activeRequest => _activeRequest;
  bool get busy => _busy;
  bool get hasStarted => _result != null || _failure != null || _busy;
  String? get activeDirection => _activeDirection;
  String? get activeExpression => _activeExpression;
  bool get ownedOnlyOverride => _ownedOnlyOverride;
  Set<String> get pinnedIds => Set.unmodifiable(_pinnedIds);

  /// Displays at most 3 prioritized clarification questions.
  List<AestheticQuestion> get answerableQuestions => [
    for (final q
        in _result?.clarificationQuestions ?? const <AestheticQuestion>[])
      if (q.isSupported) q,
  ].take(3).toList(growable: false);

  AestheticGuidanceAnswerRecord? get lastAnswer =>
      _answers.isEmpty ? null : _answers.last;

  Future<void> evaluate(AestheticGuidanceRequest request) async {
    final generation = ++_generation;
    _baseRequest = request;
    _activeRequest = request;
    _result = null;
    _baselineResult = null;
    _failure = null;
    _answers.clear();
    _pinnedIds
      ..clear()
      ..addAll(request.pinnedItemIds);
    _activeDirection = request.transformationDirection;
    _activeExpression = request.desiredExpression;
    _ownedOnlyOverride = request.ownedOnly || request.noPurchase;
    _busy = true;
    _notify();

    final outcome = await _client.evaluate(request);
    if (_disposed || generation != _generation) return;
    _apply(outcome, isBaseline: true);
  }

  Future<void> refine({
    String? transformationDirection,
    bool clearTransformationDirection = false,
    String? desiredExpression,
    bool clearDesiredExpression = false,
    bool? ownedOnly,
    List<String>? pinnedItemIds,
    List<String>? preserve,
  }) async {
    final base = _activeRequest ?? _baseRequest;
    if (base == null || _busy) return;

    final nextDirection = clearTransformationDirection
        ? null
        : (transformationDirection ?? _activeDirection);
    final nextExpression = clearDesiredExpression
        ? null
        : (desiredExpression ?? _activeExpression);
    final nextOwnedOnly = ownedOnly ?? _ownedOnlyOverride;
    final nextPinned = pinnedItemIds ?? _pinnedIds.toList();

    final updated = base.copyWith(
      purpose: nextDirection != null
          ? AestheticPurpose.transformation
          : base.purpose,
      transformationDirection: nextDirection,
      clearTransformationDirection: clearTransformationDirection,
      desiredExpression: nextExpression,
      clearDesiredExpression: clearDesiredExpression,
      ownedOnly: nextOwnedOnly,
      noPurchase: nextOwnedOnly ? true : base.noPurchase,
      pinnedItemIds: nextPinned,
      preservedItemIds: nextPinned,
      preserve: preserve ?? base.preserve,
    );

    final generation = ++_generation;
    _activeRequest = updated;
    _activeDirection = nextDirection;
    _activeExpression = nextExpression;
    _ownedOnlyOverride = nextOwnedOnly;
    _pinnedIds
      ..clear()
      ..addAll(nextPinned);
    _failure = null;
    _busy = true;
    _notify();

    final outcome = await _client.evaluate(updated);
    if (_disposed || generation != _generation) return;
    _apply(outcome, isBaseline: true);
  }

  Future<void> togglePinnedItem(String itemId) async {
    final next = Set<String>.from(_pinnedIds);
    if (next.contains(itemId)) {
      next.remove(itemId);
    } else {
      next.add(itemId);
    }
    await refine(pinnedItemIds: next.toList());
  }

  Future<void> answer(AestheticQuestion question, String value) async {
    final request = _activeRequest;
    if (_busy || request == null) return;
    final trimmed = value.trim();
    if (trimmed.isEmpty) return;
    if (!answerableQuestions.any((q) => q.questionId == question.questionId)) {
      return;
    }

    final generation = ++_generation;
    _busy = true;
    _failure = null;
    _notify();

    final outcome = await _client.answer(
      baseRequest: request,
      questionId: question.questionId,
      value: trimmed,
    );
    if (_disposed || generation != _generation) return;
    if (outcome.result != null) {
      _answers.add(
        AestheticGuidanceAnswerRecord(question: question, value: trimmed),
      );
    }
    _apply(outcome);
  }

  Future<void> correctTemporaryItem({
    required String itemId,
    required AestheticCorrectionChanges changes,
  }) async {
    final request = _activeRequest;
    if (_busy || request == null) return;

    final generation = ++_generation;
    _busy = true;
    _failure = null;
    _notify();

    final outcome = await _client.correct(
      baseRequest: request,
      itemId: itemId,
      changes: changes,
    );
    if (_disposed || generation != _generation) return;
    _apply(outcome);
  }

  Future<void> evaluateAlternatives(
    List<AestheticAlternativeInput> alternatives,
  ) async {
    final request = _activeRequest;
    if (_busy || request == null || alternatives.isEmpty) return;

    final generation = ++_generation;
    _busy = true;
    _failure = null;
    _notify();

    final outcome = await _client.evaluateAlternatives(
      baseRequest: request,
      alternatives: alternatives,
    );
    if (_disposed || generation != _generation) return;
    _apply(outcome, isAlternative: true);
  }

  /// Restores the last valid baseline evaluation if an alternative
  /// failed or returned `no_alternative`.
  void restoreBaseline() {
    if (_baselineResult == null) return;
    _result = _baselineResult;
    _failure = null;
    _notify();
  }

  void reset() {
    _generation++;
    _clear();
    _notify();
  }

  void _apply(
    AestheticGuidanceOutcome outcome, {
    bool isBaseline = false,
    bool isAlternative = false,
  }) {
    _busy = false;
    if (outcome.result != null) {
      final parsed = outcome.result!;
      _result = parsed;
      _failure = null;
      if (isBaseline &&
          parsed.overallStatus !=
              AestheticGuidanceStatus.knowledgeUnavailable) {
        _baselineResult = parsed;
      }
      if (isAlternative && _baselineResult == null) {
        _baselineResult = parsed;
      }
    } else {
      _failure = outcome.failure;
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
    _baseRequest = null;
    _activeRequest = null;
    _busy = false;
    _answers.clear();
    _pinnedIds.clear();
    _activeDirection = null;
    _activeExpression = null;
    _ownedOnlyOverride = false;
  }

  @override
  void dispose() {
    _disposed = true;
    AuthSession.authVersion.removeListener(_onAuthChanged);
    super.dispose();
  }
}
