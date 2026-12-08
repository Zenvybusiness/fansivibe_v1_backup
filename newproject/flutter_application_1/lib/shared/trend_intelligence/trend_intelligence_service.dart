import 'package:flutter/foundation.dart';

import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_client.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_models.dart';

class _CachedTrendEvaluation {
  const _CachedTrendEvaluation(this.result, this.cachedAt);

  final TrendEvaluationResult result;
  final DateTime cachedAt;
}

/// Request lifecycle & owner-isolated state manager for K14.3 Trend
/// Intelligence.
///
/// Handles duplicate request prevention, loading state, safe retry, stale
/// asynchronous response rejection, widget disposal, and automatic clearing
/// on authentication changes (sign-out or account switch).
class TrendIntelligenceService extends ChangeNotifier {
  TrendIntelligenceService({
    TrendIntelligenceClient? client,
    DateTime Function()? clock,
    Duration maxCacheAge = const Duration(minutes: 15),
  }) : _client = client ?? TrendIntelligenceClient(),
       _clock = clock ?? (() => DateTime.now().toUtc()),
       _maxCacheAge = maxCacheAge {
    AuthSession.authVersion.addListener(_onAuthChanged);
  }

  final TrendIntelligenceClient _client;
  final DateTime Function() _clock;
  final Duration _maxCacheAge;
  final Map<String, _CachedTrendEvaluation> _cache = {};

  TrendEvaluationResult? _result;
  TrendIntelligenceFailure? _failure;
  TrendEvaluationRequest? _activeRequest;
  bool _busy = false;
  bool _disposed = false;
  int _generation = 0;

  TrendEvaluationResult? get result => _result;
  TrendIntelligenceFailure? get failure => _failure;
  TrendEvaluationRequest? get activeRequest => _activeRequest;
  bool get busy => _busy;
  bool get hasStarted => _result != null || _failure != null || _busy;
  bool get isGuest => !AuthSession.isAuthenticated;

  Future<void> evaluate(
    TrendEvaluationRequest request, {
    bool forceRefresh = false,
  }) async {
    if (_disposed) return;

    final query = request.conceptQuery.trim();
    if (query.isEmpty) {
      _generation++;
      _activeRequest = null;
      _busy = false;
      _result = null;
      _failure = const TrendIntelligenceFailure(
        TrendIntelligenceFailureKind.invalidRequest,
      );
      _notify();
      return;
    }

    // Duplicate request prevention while an identical request is in flight.
    if (_busy && _activeRequest?.fingerprint == request.fingerprint) {
      return;
    }

    final authVersion = AuthSession.authVersion.value;
    final cacheKey = '$authVersion::${request.fingerprint}';
    final cachedEntry = _cache[cacheKey];
    if (!forceRefresh && cachedEntry != null) {
      if (_isCacheEntryFresh(cachedEntry)) {
        _generation++;
        _activeRequest = request;
        _result = cachedEntry.result;
        _failure = null;
        _busy = false;
        _notify();
        return;
      }
      _cache.remove(cacheKey);
    }

    final generation = ++_generation;
    _activeRequest = request;
    _result = null;
    _failure = null;
    _busy = true;
    _notify();

    final outcome = await _client.evaluate(request);
    if (_disposed ||
        generation != _generation ||
        authVersion != AuthSession.authVersion.value) {
      return;
    }

    _busy = false;
    if (outcome.failure != null) {
      _result = outcome.result;
      _failure = outcome.failure;
    } else if (outcome.result != null) {
      final result = outcome.result!;
      _result = result;
      _failure = null;
      if (result.freshness?.isStale != true) {
        _cache[cacheKey] = _CachedTrendEvaluation(result, _clock());
      } else {
        _cache.remove(cacheKey);
      }
    } else {
      _result = null;
      _failure = const TrendIntelligenceFailure(
        TrendIntelligenceFailureKind.invalidResponse,
      );
    }
    _notify();
  }

  Future<void> retry() async {
    final req = _activeRequest;
    if (req == null || _busy || _disposed) return;
    await evaluate(req, forceRefresh: true);
  }

  void reset() {
    if (_disposed) return;
    _generation++;
    _activeRequest = null;
    _result = null;
    _failure = null;
    _busy = false;
    _notify();
  }

  void _onAuthChanged() {
    if (_disposed) return;
    _generation++;
    _activeRequest = null;
    _result = null;
    _failure = null;
    _busy = false;
    _cache.clear();
    _notify();
  }

  bool _isCacheEntryFresh(_CachedTrendEvaluation entry) {
    if (entry.result.freshness?.isStale == true) {
      return false;
    }
    final age = _clock().difference(entry.cachedAt);
    return !age.isNegative && age <= _maxCacheAge;
  }

  void _notify() {
    if (!_disposed) {
      notifyListeners();
    }
  }

  @override
  void dispose() {
    if (_disposed) return;
    _disposed = true;
    AuthSession.authVersion.removeListener(_onAuthChanged);
    _cache.clear();
    super.dispose();
  }
}
