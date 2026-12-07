import 'package:flutter/foundation.dart';

import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_client.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_models.dart';

class GarmentGuidanceAnswerRecord {
  const GarmentGuidanceAnswerRecord({
    required this.question,
    required this.value,
  });

  final GarmentGuidanceQuestion question;
  final String value;
}

/// Ephemeral, in-memory state for one garment-guidance conversation.
///
/// Answers and continuations live only for this instance: nothing is written
/// to local storage, profiles, or the wardrobe, and a session change discards
/// the conversation so another account can never inherit it.
class GarmentGuidanceService extends ChangeNotifier {
  GarmentGuidanceService({GarmentGuidanceClient? client})
    : _client = client ?? GarmentGuidanceClient() {
    AuthSession.authVersion.addListener(_onAuthChanged);
  }

  final GarmentGuidanceClient _client;

  GarmentGuidanceResult? _result;
  GarmentGuidanceFailure? _failure;
  GarmentGuidanceRequest? _request;
  String? _continuation;
  bool _busy = false;
  bool _disposed = false;
  int _generation = 0;
  final List<GarmentGuidanceAnswerRecord> _answers = [];

  GarmentGuidanceResult? get result => _result;
  GarmentGuidanceFailure? get failure => _failure;
  bool get busy => _busy;
  bool get hasStarted => _result != null || _failure != null || _busy;
  bool get canAnswerMore => _continuation != null;

  List<GarmentGuidanceQuestion> get answerableQuestions => [
    for (final question
        in _result?.questions ?? const <GarmentGuidanceQuestion>[])
      if (question.isSupported && question.prompt.isNotEmpty) question,
  ];

  GarmentGuidanceAnswerRecord? get lastAnswer =>
      _answers.isEmpty ? null : _answers.last;

  Future<void> evaluate(GarmentGuidanceRequest request) async {
    if (_busy) return;
    final generation = ++_generation;
    _result = null;
    _failure = null;
    _request = request;
    _continuation = null;
    _answers.clear();
    _busy = true;
    _notify();

    final outcome = await _client.evaluate(request);
    if (_disposed || generation != _generation) return;
    _apply(outcome);
  }

  Future<void> answer(GarmentGuidanceQuestion question, String value) async {
    final continuation = _continuation;
    final request = _request;
    if (_busy || continuation == null || request == null) return;
    if (value.trim().isEmpty) return;
    if (!answerableQuestions.any((item) => item.id == question.id)) return;

    final generation = ++_generation;
    _busy = true;
    _failure = null;
    _notify();

    final outcome = await _client.answer(
      continuation: continuation,
      initial: request,
      questionId: question.id,
      value: value.trim(),
      answers: [
        for (final answer in _answers)
          {'key': answer.question.id, 'value': answer.value},
      ],
    );
    if (_disposed || generation != _generation) return;
    if (outcome.result != null) {
      _answers.add(
        GarmentGuidanceAnswerRecord(question: question, value: value.trim()),
      );
    }
    _apply(outcome);
  }

  /// Drops the live conversation when the garment, intent, or account changes.
  void reset() {
    _generation++;
    _clear();
    _notify();
  }

  void _apply(GarmentGuidanceOutcome outcome) {
    _busy = false;
    if (outcome.result != null) {
      _result = outcome.result;
      _failure = null;
      _continuation = outcome.continuation;
    } else {
      _failure = outcome.failure;
      if (outcome.failure?.kind == GarmentGuidanceFailureKind.expired) {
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
    _failure = null;
    _request = null;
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
