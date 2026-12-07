import 'package:flutter/foundation.dart';

import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_client.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_models.dart';

class ColorGuidanceAnswerRecord {
  const ColorGuidanceAnswerRecord({
    required this.question,
    required this.value,
  });

  final ColorGuidanceQuestion question;
  final String value;
}

/// Ephemeral, in-memory state for one color-guidance conversation.
///
/// Answers and continuations live only for this instance: nothing is written
/// to local storage, profiles, or the wardrobe, and a session change discards
/// the conversation so another account can never inherit it.
class ColorGuidanceService extends ChangeNotifier {
  ColorGuidanceService({ColorGuidanceClient? client})
    : _client = client ?? ColorGuidanceClient() {
    AuthSession.authVersion.addListener(_onAuthChanged);
  }

  final ColorGuidanceClient _client;

  ColorGuidanceResult? _result;
  ColorGuidanceFailure? _failure;
  String? _continuation;
  bool _busy = false;
  bool _disposed = false;
  int _generation = 0;
  final List<ColorGuidanceAnswerRecord> _answers = [];

  ColorGuidanceResult? get result => _result;
  ColorGuidanceFailure? get failure => _failure;
  bool get busy => _busy;
  bool get hasStarted => _result != null || _failure != null || _busy;
  bool get canAnswerMore => _continuation != null;

  List<ColorGuidanceQuestion> get answerableQuestions => [
    for (final question
        in _result?.questions ?? const <ColorGuidanceQuestion>[])
      if (question.isSupported && question.prompt.isNotEmpty) question,
  ];

  ColorGuidanceAnswerRecord? get lastAnswer =>
      _answers.isEmpty ? null : _answers.last;

  Future<void> evaluate(ColorGuidanceRequest request) async {
    if (_busy) return;
    final generation = ++_generation;
    _result = null;
    _failure = null;
    _continuation = null;
    _answers.clear();
    _busy = true;
    _notify();

    final outcome = await _client.evaluate(request);
    if (_disposed || generation != _generation) return;
    _apply(outcome);
  }

  Future<void> answer(ColorGuidanceQuestion question, String value) async {
    final continuation = _continuation;
    if (_busy || continuation == null || value.trim().isEmpty) return;
    if (!answerableQuestions.any((item) => item.id == question.id)) return;

    final generation = ++_generation;
    _busy = true;
    _failure = null;
    _notify();

    final outcome = await _client.answer(
      continuation: continuation,
      questionId: question.id,
      value: value.trim(),
    );
    if (_disposed || generation != _generation) return;
    if (outcome.result != null) {
      _answers.add(
        ColorGuidanceAnswerRecord(question: question, value: value.trim()),
      );
    }
    _apply(outcome);
  }

  /// Drops the live conversation when the outfit, palette, or intent changes.
  void reset() {
    _generation++;
    _clear();
  }

  void _apply(ColorGuidanceOutcome outcome) {
    _busy = false;
    if (outcome.result != null) {
      _result = outcome.result;
      _failure = null;
      _continuation = outcome.continuation;
    } else {
      _failure = outcome.failure;
      if (outcome.failure?.kind == ColorGuidanceFailureKind.expired) {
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
