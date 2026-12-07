import 'package:flutter/foundation.dart';

import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_client.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_models.dart';

class OutfitGuidanceAnswerRecord {
  const OutfitGuidanceAnswerRecord({
    required this.question,
    required this.value,
  });

  final OutfitQuestion question;
  final String value;
}

/// Ephemeral, in-memory state for K11 outfit guidance.
///
/// Nothing is written to local storage, profiles, or the wardrobe. Auth
/// changes clear all temporary state, answers, and refinements so another
/// account can never inherit them. Stale async responses are rejected.
class OutfitGuidanceService extends ChangeNotifier {
  OutfitGuidanceService({OutfitGuidanceClient? client})
    : _client = client ?? OutfitGuidanceClient() {
    AuthSession.authVersion.addListener(_onAuthChanged);
  }

  final OutfitGuidanceClient _client;

  OutfitGuidanceResult? _result;
  OutfitGuidanceResult? _baselineResult;
  OutfitGuidanceFailure? _failure;
  OutfitGuidanceRequest? _baseRequest;
  OutfitGuidanceRequest? _activeRequest;
  bool _busy = false;
  bool _disposed = false;
  int _generation = 0;
  final List<OutfitGuidanceAnswerRecord> _answers = [];
  final Set<String> _pinnedIds = {};
  String? _activeDirection;
  bool _ownedOnlyOverride = false;

  OutfitGuidanceResult? get result => _result;
  OutfitGuidanceResult? get baselineResult => _baselineResult;
  OutfitGuidanceFailure? get failure => _failure;
  OutfitGuidanceRequest? get activeRequest => _activeRequest;
  bool get busy => _busy;
  bool get hasStarted => _result != null || _failure != null || _busy;
  String? get activeDirection => _activeDirection;
  bool get ownedOnlyOverride => _ownedOnlyOverride;
  Set<String> get pinnedIds => Set.unmodifiable(_pinnedIds);

  List<OutfitQuestion> get answerableQuestions => [
    for (final q in _result?.clarificationQuestions ?? const <OutfitQuestion>[])
      if (q.isSupported) q,
  ];

  OutfitGuidanceAnswerRecord? get lastAnswer =>
      _answers.isEmpty ? null : _answers.last;

  Future<void> evaluate(OutfitGuidanceRequest request) async {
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
    _activeDirection = request.desiredDirection;
    _ownedOnlyOverride = request.ownedOnly || request.noPurchase;
    _busy = true;
    _notify();

    final outcome = await _client.evaluate(request);
    if (_disposed || generation != _generation) return;
    _apply(outcome, isBaseline: true);
  }

  Future<void> refine({
    String? desiredDirection,
    bool clearDirection = false,
    bool? ownedOnly,
    List<String>? pinnedItemIds,
  }) async {
    final base = _activeRequest ?? _baseRequest;
    if (base == null || _busy) return;

    final nextDirection = clearDirection
        ? null
        : (desiredDirection ?? _activeDirection);
    final nextOwnedOnly = ownedOnly ?? _ownedOnlyOverride;
    final nextPinned = pinnedItemIds ?? _pinnedIds.toList();

    final updated = base.copyWith(
      operation: OutfitOperation.evaluate,
      desiredDirection: nextDirection,
      clearDesiredDirection: clearDirection,
      ownedOnly: nextOwnedOnly,
      noPurchase: nextOwnedOnly ? true : base.noPurchase,
      pinnedItemIds: nextPinned,
      preservedItemIds: nextPinned,
    );

    final generation = ++_generation;
    _activeRequest = updated;
    _activeDirection = nextDirection;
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

  Future<void> answer(OutfitQuestion question, String value) async {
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
        OutfitGuidanceAnswerRecord(question: question, value: trimmed),
      );
    }
    _apply(outcome);
  }

  Future<void> correctTemporaryItem({
    required String itemId,
    required OutfitCorrectionChanges changes,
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

  Future<void> evaluateAlternative(OutfitAlternativeInput alternative) async {
    final request = _activeRequest;
    if (_busy || request == null) return;

    final generation = ++_generation;
    _busy = true;
    _failure = null;
    _notify();

    final outcome = await _client.evaluateAlternative(
      baseRequest: request,
      alternative: alternative,
    );
    if (_disposed || generation != _generation) return;
    _apply(outcome, isAlternative: true);
  }

  /// Restores the last valid baseline outfit evaluation if an alternative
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
    OutfitGuidanceOutcome outcome, {
    bool isBaseline = false,
    bool isAlternative = false,
  }) {
    _busy = false;
    if (outcome.result != null) {
      final parsed = outcome.result!;
      _result = parsed;
      _failure = null;
      if (isBaseline &&
          parsed.overallStatus != OutfitGuidanceStatus.knowledgeUnavailable) {
        _baselineResult = parsed;
      }
      // If an alternative returned no_alternative/blocked/conflict, keep
      // _baselineResult intact so the user can still view/restore the original.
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
    _ownedOnlyOverride = false;
  }

  @override
  void dispose() {
    _disposed = true;
    _generation++;
    AuthSession.authVersion.removeListener(_onAuthChanged);
    super.dispose();
  }
}
