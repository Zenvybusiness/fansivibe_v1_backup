import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

import '../domain/home_customer_context.dart';
import '../domain/home_style_progress.dart';

/// HTTP client for H05.5-B Style Progress endpoints (`/v1/style-progress`).
class StyleProgressClient {
  StyleProgressClient({http.Client? client})
    : _client = client ?? http.Client();

  static String get baseUrl => AppConfig.resolvedApiBaseUrl;
  static const String _devTokenDefault = String.fromEnvironment(
    'FANSIVIBE_DEV_TOKEN',
    defaultValue: 'dev',
  );
  static const Duration _timeout = Duration(seconds: 12);

  final http.Client _client;

  static String get _token => AuthSession.effectiveToken(_devTokenDefault);

  Map<String, String> get _headers => {'Authorization': 'Bearer $_token'};

  Map<String, String> get _jsonHeaders => {
    'Authorization': 'Bearer $_token',
    'Content-Type': 'application/json; charset=UTF-8',
  };

  Future<({int status, Map<String, dynamic>? body})> getSnapshot() =>
      _send(() => _client.get(Uri.parse('$baseUrl/v1/style-progress'), headers: _headers));

  Future<({int status, Map<String, dynamic>? body})> getUnifiedProgress({
    String? timezone,
    int weekOffset = 0,
    Set<String> dismissedKeys = const {},
    String? explicitIntention,
  }) {
    final uri = Uri.parse('$baseUrl/v1/style-progress/unified').replace(
      queryParameters: {
        if (timezone != null && timezone.trim().isNotEmpty) 'timezone': timezone.trim(),
        'weekOffset': '$weekOffset',
        if (dismissedKeys.isNotEmpty) 'dismissedKeys': dismissedKeys.join(','),
        if (explicitIntention != null && explicitIntention.trim().isNotEmpty)
          'explicitIntention': explicitIntention.trim(),
      },
    );
    return _send(() => _client.get(uri, headers: _headers));
  }

  Future<({int status, Map<String, dynamic>? body})> getWeeklyReview({
    String? timezone,
    int weekOffset = 0,
  }) {
    final uri = Uri.parse('$baseUrl/v1/style-progress/weekly-review').replace(
      queryParameters: {
        if (timezone != null && timezone.trim().isNotEmpty) 'timezone': timezone.trim(),
        'weekOffset': '$weekOffset',
      },
    );
    return _send(() => _client.get(uri, headers: _headers));
  }

  Future<({int status, Map<String, dynamic>? body})> createGoal(
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.post(
      Uri.parse('$baseUrl/v1/style-progress/goals'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> updateGoal(
    String goalId,
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.patch(
      Uri.parse('$baseUrl/v1/style-progress/goals/$goalId'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> createTask(
    String goalId,
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.post(
      Uri.parse('$baseUrl/v1/style-progress/goals/$goalId/tasks'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> updateTask(
    String taskId,
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.patch(
      Uri.parse('$baseUrl/v1/style-progress/tasks/$taskId'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> listRoutines({
    bool includeArchived = false,
  }) => _send(
    () => _client.get(
      Uri.parse(
        '$baseUrl/v1/style-progress/routines?includeArchived=$includeArchived',
      ),
      headers: _headers,
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> createRoutine(
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.post(
      Uri.parse('$baseUrl/v1/style-progress/routines'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> updateRoutine(
    String routineId,
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.patch(
      Uri.parse('$baseUrl/v1/style-progress/routines/$routineId'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> recordCheckIn(
    String routineId,
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.post(
      Uri.parse('$baseUrl/v1/style-progress/routines/$routineId/check-ins'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  // H05.5-D · Challenges, Actions, Outcomes & Journey

  Future<({int status, Map<String, dynamic>? body})> getChallenges() =>
      _send(() => _client.get(Uri.parse('$baseUrl/v1/style-progress/challenges'), headers: _headers));

  Future<({int status, Map<String, dynamic>? body})> acceptOrDismissChallenge(
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.post(
      Uri.parse('$baseUrl/v1/style-progress/challenges'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> updateChallenge(
    String challengeId,
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.patch(
      Uri.parse('$baseUrl/v1/style-progress/challenges/$challengeId'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> listActions() =>
      _send(() => _client.get(Uri.parse('$baseUrl/v1/style-progress/actions'), headers: _headers));

  Future<({int status, Map<String, dynamic>? body})> reportAction(
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.post(
      Uri.parse('$baseUrl/v1/style-progress/actions'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> correctOrWithdrawAction(
    String actionId,
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.patch(
      Uri.parse('$baseUrl/v1/style-progress/actions/$actionId'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> reportOutcome(
    String actionId,
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.post(
      Uri.parse('$baseUrl/v1/style-progress/actions/$actionId/outcome'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> correctOrWithdrawOutcome(
    String outcomeId,
    Map<String, dynamic> payload,
  ) => _send(
    () => _client.patch(
      Uri.parse('$baseUrl/v1/style-progress/outcomes/$outcomeId'),
      headers: _jsonHeaders,
      body: jsonEncode(payload),
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> getJourney({
    int limit = 50,
    int offset = 0,
  }) => _send(
    () => _client.get(
      Uri.parse('$baseUrl/v1/style-progress/journey?limit=$limit&offset=$offset'),
      headers: _headers,
    ),
  );

  Future<({int status, Map<String, dynamic>? body})> _send(
    Future<http.Response> Function() request,
  ) async {
    try {
      final response = await request().timeout(_timeout);
      Map<String, dynamic>? decoded;
      if (response.body.isNotEmpty) {
        final raw = jsonDecode(response.body);
        if (raw is Map<String, dynamic>) {
          decoded = raw;
        }
      }
      return (status: response.statusCode, body: decoded);
    } on TimeoutException {
      return (status: 0, body: null);
    } on SocketException {
      return (status: 0, body: null);
    } on FormatException {
      return (status: 0, body: null);
    } catch (_) {
      return (status: 0, body: null);
    }
  }
}

/// Owner-scoped, auth-epoch-guarded implementation of [HomeStyleProgressPort].
class AdaptiveHomeStyleProgressPort
    implements HomeStyleProgressPort, HomeRoutinesPort, HomeUnifiedProgressPort {
  AdaptiveHomeStyleProgressPort({
    required this.currentEpoch,
    required this.isAuthenticated,
    StyleProgressClient? client,
  }) : _client = client ?? StyleProgressClient();

  final int Function() currentEpoch;
  final bool Function() isAuthenticated;
  final StyleProgressClient _client;

  bool _sameSession(int epoch) => isAuthenticated() && currentEpoch() == epoch;

  @override
  Future<HomeStyleProgressSnapshot> loadProgress({required int epoch}) async {
    if (!_sameSession(epoch)) {
      return HomeStyleProgressSnapshot.unauthorized(epoch: epoch);
    }
    final res = await _client.getSnapshot();
    if (!_sameSession(epoch)) {
      return HomeStyleProgressSnapshot.unauthorized(epoch: epoch);
    }
    if (res.status == 401 || res.status == 403) {
      return HomeStyleProgressSnapshot.unauthorized(epoch: epoch);
    }
    final body = res.body;
    if (res.status != 200 || body == null) {
      return HomeStyleProgressSnapshot.unavailable(
        epoch: epoch,
        errorReason: 'http_${res.status}',
      );
    }
    final version = (body['profileVersion'] as num?)?.toInt();
    final rawGoals = body['goals'];
    if (version == null || rawGoals is! List) {
      return HomeStyleProgressSnapshot.unavailable(
        epoch: epoch,
        errorReason: 'malformed_payload',
      );
    }
    final goals = <HomeStyleGoal>[
      for (final item in rawGoals)
        if (HomeStyleGoal.fromJson(item) case final g?) g,
    ];
    return HomeStyleProgressSnapshot(
      availability: goals.isEmpty
          ? HomeDependencyAvailability.empty
          : HomeDependencyAvailability.ready,
      epoch: epoch,
      profileVersion: version,
      goals: List.unmodifiable(goals),
    );
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleGoal>> createGoal({
    required int epoch,
    required int expectedVersion,
    required String category,
    required String desiredOutcome,
    HomeGoalPriority? priority,
    int? priorityRank,
    String? targetDate,
    String? idempotencyKey,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
        errorMessage: 'Sign in to save your goals.',
      );
    }
    final res = await _client.createGoal({
      'expectedVersion': expectedVersion,
      'category': category,
      'desiredOutcome': desiredOutcome,
      if (priority != null) 'priority': priority.wireValue,
      if (priorityRank != null) 'priorityRank': priorityRank,
      if (targetDate != null) 'targetDate': targetDate,
      if (idempotencyKey != null) 'idempotencyKey': idempotencyKey,
    });
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
        errorMessage: 'Account changed during save.',
      );
    }
    return _mapGoalMutation(res);
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleGoal>> updateGoal({
    required int epoch,
    required String goalId,
    required int expectedVersion,
    String? desiredOutcome,
    HomeGoalPriority? priority,
    int? priorityRank,
    HomeGoalStatus? status,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
        errorMessage: 'Sign in to update your goals.',
      );
    }
    final res = await _client.updateGoal(goalId, {
      'expectedVersion': expectedVersion,
      if (desiredOutcome != null) 'desiredOutcome': desiredOutcome,
      if (priority != null) 'priority': priority.wireValue,
      if (priorityRank != null) 'priorityRank': priorityRank,
      if (status != null) 'status': status.wireValue,
    });
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
        errorMessage: 'Account changed during update.',
      );
    }
    return _mapGoalMutation(res);
  }

  @override
  Future<
    HomeStyleProgressMutationResult<
      ({HomePreparationTask task, HomePreparationProgress progress})
    >
  >
  createTask({
    required int epoch,
    required String goalId,
    required String title,
    String? description,
    String? idempotencyKey,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
        errorMessage: 'Sign in to add preparation tasks.',
      );
    }
    final res = await _client.createTask(goalId, {
      'title': title,
      if (description != null) 'description': description,
      if (idempotencyKey != null) 'idempotencyKey': idempotencyKey,
    });
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
        errorMessage: 'Account changed during save.',
      );
    }
    return _mapTaskMutation(res);
  }

  @override
  Future<
    HomeStyleProgressMutationResult<
      ({HomePreparationTask task, HomePreparationProgress progress})
    >
  >
  updateTask({
    required int epoch,
    required String taskId,
    required int expectedVersion,
    bool? isCompleted,
    String? title,
    String? lifecycleState,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
        errorMessage: 'Sign in to update preparation tasks.',
      );
    }
    final res = await _client.updateTask(taskId, {
      'expectedVersion': expectedVersion,
      if (isCompleted != null) 'isCompleted': isCompleted,
      if (title != null) 'title': title,
      if (lifecycleState != null) 'lifecycleState': lifecycleState,
    });
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
        errorMessage: 'Account changed during update.',
      );
    }
    return _mapTaskMutation(res);
  }

  HomeStyleProgressMutationResult<HomeStyleGoal> _mapGoalMutation(
    ({int status, Map<String, dynamic>? body}) res,
  ) {
    if (res.status == 401 || res.status == 403) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
        errorMessage: 'Sign in required.',
      );
    }
    if (res.status == 409) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        staleConflict: true,
        errorMessage: 'Your goals changed elsewhere. Refresh and try again.',
      );
    }
    if (res.status == 422 || res.status == 404) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        validationError: true,
        errorMessage: 'Could not apply goal change. Check the fields and try again.',
      );
    }
    final body = res.body;
    final goal = body == null ? null : HomeStyleGoal.fromJson(body['goal']);
    final version = body == null ? null : (body['profileVersion'] as num?)?.toInt();
    if (res.status != 200 || goal == null || version == null) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Could not reach the server. Your changes were not saved.',
      );
    }
    return HomeStyleProgressMutationResult(
      ok: true,
      profileVersion: version,
      value: goal,
    );
  }

  HomeStyleProgressMutationResult<
    ({HomePreparationTask task, HomePreparationProgress progress})
  >
  _mapTaskMutation(({int status, Map<String, dynamic>? body}) res) {
    if (res.status == 401 || res.status == 403) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
        errorMessage: 'Sign in required.',
      );
    }
    if (res.status == 409) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        staleConflict: true,
        errorMessage: 'This task changed elsewhere. Refresh and try again.',
      );
    }
    if (res.status == 422 || res.status == 404) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        validationError: true,
        errorMessage: 'Could not update this preparation task.',
      );
    }
    final body = res.body;
    final task = body == null ? null : HomePreparationTask.fromJson(body['task']);
    final rawProgress = body?['preparationProgress'];
    if (res.status != 200 ||
        task == null ||
        rawProgress is! Map<String, dynamic>) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Could not reach the server. Your task was not updated.',
      );
    }
    return HomeStyleProgressMutationResult(
      ok: true,
      value: (
        task: task,
        progress: HomePreparationProgress.fromJson(rawProgress),
      ),
    );
  }

  @override
  Future<HomeRoutinesSnapshot> loadRoutines({required int epoch}) async {
    if (!_sameSession(epoch)) {
      return HomeRoutinesSnapshot.unauthorized(epoch: epoch);
    }
    final res = await _client.listRoutines();
    if (!_sameSession(epoch)) {
      return HomeRoutinesSnapshot.unauthorized(epoch: epoch);
    }
    if (res.status == 401 || res.status == 403) {
      return HomeRoutinesSnapshot.unauthorized(epoch: epoch);
    }
    final body = res.body;
    final rawList = body?['routines'];
    if (res.status != 200 || rawList is! List<dynamic>) {
      return HomeRoutinesSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: epoch,
        errorReason: 'Unable to load routines right now.',
      );
    }
    final routines = rawList
        .map(HomeStyleRoutine.fromJson)
        .whereType<HomeStyleRoutine>()
        .toList(growable: false);
    return HomeRoutinesSnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      routines: routines,
    );
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleRoutine>> createRoutine({
    required int epoch,
    required String title,
    required String domain,
    required HomeScheduleKind scheduleKind,
    List<int>? weekdays,
    String timezone = 'UTC',
    String? description,
    String? goalId,
    String? linkedResourceId,
    String? linkedResourceType,
    String? linkedResourceRevision,
    String? idempotencyKey,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
      );
    }
    final res = await _client.createRoutine({
      'title': title,
      'domain': domain,
      'scheduleKind': scheduleKind.wireValue,
      if (weekdays != null) 'weekdays': weekdays,
      'timezone': timezone,
      if (description != null) 'description': description,
      if (goalId != null) 'goalId': goalId,
      if (linkedResourceId != null) 'linkedResourceId': linkedResourceId,
      if (linkedResourceType != null) 'linkedResourceType': linkedResourceType,
      if (linkedResourceRevision != null) 'linkedResourceRevision': linkedResourceRevision,
      if (idempotencyKey != null) 'idempotencyKey': idempotencyKey,
    });
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
      );
    }
    if (res.status == 401 || res.status == 403) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
      );
    }
    if (res.status == 409) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        staleConflict: true,
        errorMessage: 'This routine request conflicted with existing state.',
      );
    }
    if (res.status == 422 || res.status == 404) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        validationError: true,
        errorMessage: 'Check routine details and schedule selection.',
      );
    }
    final routine = res.body == null
        ? null
        : HomeStyleRoutine.fromJson(res.body!['routine']);
    if (res.status != 200 || routine == null) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Could not reach the server. Your routine was not saved.',
      );
    }
    return HomeStyleProgressMutationResult(ok: true, value: routine);
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleRoutine>> updateRoutine({
    required int epoch,
    required String routineId,
    required int expectedVersion,
    String? title,
    String? description,
    HomeRoutineLifecycle? lifecycleState,
    HomeScheduleKind? scheduleKind,
    List<int>? weekdays,
    String? timezone,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
      );
    }
    final res = await _client.updateRoutine(routineId, {
      'expectedVersion': expectedVersion,
      if (title != null) 'title': title,
      if (description != null) 'description': description,
      if (lifecycleState != null) 'lifecycleState': lifecycleState.wireValue,
      if (scheduleKind != null) 'scheduleKind': scheduleKind.wireValue,
      if (weekdays != null) 'weekdays': weekdays,
      if (timezone != null) 'timezone': timezone,
    });
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
      );
    }
    if (res.status == 401 || res.status == 403) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
      );
    }
    if (res.status == 409) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        staleConflict: true,
        errorMessage: 'This routine changed elsewhere. Refresh and try again.',
      );
    }
    if (res.status == 422 || res.status == 404) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        validationError: true,
        errorMessage: 'Could not update this routine.',
      );
    }
    final routine = res.body == null
        ? null
        : HomeStyleRoutine.fromJson(res.body!['routine']);
    if (res.status != 200 || routine == null) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Could not reach the server. Your routine was not updated.',
      );
    }
    return HomeStyleProgressMutationResult(ok: true, value: routine);
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleRoutine>> recordCheckIn({
    required int epoch,
    required String routineId,
    required String action,
    String? scheduledDate,
    String? correctionReason,
    String? idempotencyKey,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
      );
    }
    final res = await _client.recordCheckIn(routineId, {
      'action': action,
      if (scheduledDate != null) 'scheduledDate': scheduledDate,
      if (correctionReason != null) 'correctionReason': correctionReason,
      if (idempotencyKey != null) 'idempotencyKey': idempotencyKey,
    });
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
      );
    }
    if (res.status == 401 || res.status == 403) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        unauthorized: true,
      );
    }
    if (res.status == 409) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        staleConflict: true,
        errorMessage: 'This routine is paused or conflicted. Refresh and try again.',
      );
    }
    if (res.status == 422 || res.status == 404) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        validationError: true,
        errorMessage: 'This date is not eligible for check-in.',
      );
    }
    final routine = res.body == null
        ? null
        : HomeStyleRoutine.fromJson(res.body!['routine']);
    if (res.status != 200 || routine == null) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Could not reach the server. Your check-in was not recorded.',
      );
    }
    return HomeStyleProgressMutationResult(ok: true, value: routine);
  }

  @override
  Future<HomeUnifiedProgressSnapshot> loadUnifiedProgress({
    required int epoch,
    int weekOffset = 0,
    Set<String> dismissedKeys = const {},
    String? explicitIntention,
  }) async {
    if (!_sameSession(epoch)) {
      return HomeUnifiedProgressSnapshot(
        availability: HomeDependencyAvailability.unauthorized,
        epoch: epoch,
        dataStatus: 'unavailable',
      );
    }
    final res = await _client.getUnifiedProgress(
      weekOffset: weekOffset,
      dismissedKeys: dismissedKeys,
      explicitIntention: explicitIntention,
    );
    if (!_sameSession(epoch) || res.status == 401 || res.status == 403) {
      return HomeUnifiedProgressSnapshot(
        availability: HomeDependencyAvailability.unauthorized,
        epoch: epoch,
        dataStatus: 'unavailable',
      );
    }
    if (res.status != 200 || res.body == null) {
      return HomeUnifiedProgressSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: epoch,
        dataStatus: 'unavailable',
        errorReason: 'Unified style progress is temporarily unavailable.',
      );
    }
    final parsed = HomeUnifiedProgressSnapshot.fromApiJson(res.body!, epoch: epoch);
    return parsed ??
        HomeUnifiedProgressSnapshot(
          availability: HomeDependencyAvailability.unavailable,
          epoch: epoch,
          dataStatus: 'unavailable',
          errorReason: 'Invalid unified style progress payload.',
        );
  }

  @override
  Future<HomeWeeklyReview?> loadWeeklyReview({
    required int epoch,
    required int weekOffset,
  }) async {
    if (!_sameSession(epoch)) return null;
    final res = await _client.getWeeklyReview(weekOffset: weekOffset);
    if (!_sameSession(epoch) || res.status != 200 || res.body == null) {
      return null;
    }
    return HomeWeeklyReview.fromJson(res.body!);
  }
}

/// Adapts [StyleProgressClient] to [HomeChallengesAndOutcomesPort] with auth-epoch guards.
class AdaptiveHomeChallengesAndOutcomesPort implements HomeChallengesAndOutcomesPort {
  AdaptiveHomeChallengesAndOutcomesPort({
    required StyleProgressClient client,
    required int Function() currentAuthEpoch,
    required bool Function() isAuthenticated,
  }) : _client = client,
       _currentAuthEpoch = currentAuthEpoch,
       _isAuthenticated = isAuthenticated;

  final StyleProgressClient _client;
  final int Function() _currentAuthEpoch;
  final bool Function() _isAuthenticated;

  bool _sameSession(int epoch) =>
      _isAuthenticated() && _currentAuthEpoch() == epoch;

  @override
  Future<HomeChallengesSnapshot> loadChallenges({required int epoch}) async {
    if (!_sameSession(epoch)) {
      return HomeChallengesSnapshot(
        availability: HomeDependencyAvailability.unauthorized,
        epoch: epoch,
      );
    }
    final res = await _client.getChallenges();
    if (!_sameSession(epoch) || res.status == 401 || res.status == 403) {
      return HomeChallengesSnapshot(
        availability: HomeDependencyAvailability.unauthorized,
        epoch: epoch,
      );
    }
    if (res.status != 200 || res.body == null) {
      return HomeChallengesSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: epoch,
        errorReason: 'Style challenges are temporarily unavailable.',
      );
    }
    final body = res.body!;
    final eligible = <HomeChallengeSuggestion>[];
    final unavailable = <HomeChallengeSuggestion>[];
    final challenges = <HomeStyleChallenge>[];
    if (body['eligibleSuggestions'] is List) {
      for (final raw in body['eligibleSuggestions'] as List) {
        final item = HomeChallengeSuggestion.fromJson(raw);
        if (item != null) eligible.add(item);
      }
    }
    if (body['unavailableSuggestions'] is List) {
      for (final raw in body['unavailableSuggestions'] as List) {
        final item = HomeChallengeSuggestion.fromJson(raw);
        if (item != null) unavailable.add(item);
      }
    }
    if (body['challenges'] is List) {
      for (final raw in body['challenges'] as List) {
        final item = HomeStyleChallenge.fromJson(raw);
        if (item != null) challenges.add(item);
      }
    }
    return HomeChallengesSnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      eligibleSuggestions: List.unmodifiable(eligible),
      unavailableSuggestions: List.unmodifiable(unavailable),
      challenges: List.unmodifiable(challenges),
    );
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleChallenge>> acceptOrDismissChallenge({
    required int epoch,
    required String challengeKey,
    required String action,
    required bool explicitlyAccepted,
    String? goalId,
    String? linkedResourceId,
    String? linkedResourceType,
    String? linkedResourceRevision,
    String? idempotencyKey,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(ok: false, unauthorized: true);
    }
    final res = await _client.acceptOrDismissChallenge({
      'challengeKey': challengeKey,
      'action': action,
      'explicitlyAccepted': explicitlyAccepted,
      if (goalId != null) 'goalId': goalId,
      if (linkedResourceId != null) 'linkedResourceId': linkedResourceId,
      if (linkedResourceType != null) 'linkedResourceType': linkedResourceType,
      if (linkedResourceRevision != null) 'linkedResourceRevision': linkedResourceRevision,
      if (idempotencyKey != null) 'idempotencyKey': idempotencyKey,
    });
    if (!_sameSession(epoch) || res.status == 401 || res.status == 403) {
      return const HomeStyleProgressMutationResult(ok: false, unauthorized: true);
    }
    if (res.status == 409) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        staleConflict: true,
        errorMessage: 'Challenge state changed. Refresh and try again.',
      );
    }
    if (res.status == 422 || res.status == 404) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        validationError: true,
        errorMessage: 'Could not update challenge.',
      );
    }
    final ch = res.body == null ? null : HomeStyleChallenge.fromJson(res.body!['challenge']);
    if (res.status != 200 || ch == null) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Could not reach the server.',
      );
    }
    return HomeStyleProgressMutationResult(ok: true, value: ch);
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeStyleChallenge>> updateChallenge({
    required int epoch,
    required String challengeId,
    required int expectedVersion,
    String? action,
    String? stepId,
    bool? stepCompleted,
    bool? evidenceConfirmed,
    String? customerConfirmationNote,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(ok: false, unauthorized: true);
    }
    final res = await _client.updateChallenge(challengeId, {
      'expectedVersion': expectedVersion,
      if (action != null) 'action': action,
      if (stepId != null) 'stepId': stepId,
      if (stepCompleted != null) 'stepCompleted': stepCompleted,
      if (evidenceConfirmed != null) 'evidenceConfirmed': evidenceConfirmed,
      if (customerConfirmationNote != null) 'customerConfirmationNote': customerConfirmationNote,
    });
    if (!_sameSession(epoch) || res.status == 401 || res.status == 403) {
      return const HomeStyleProgressMutationResult(ok: false, unauthorized: true);
    }
    if (res.status == 409) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        staleConflict: true,
        errorMessage: 'Challenge changed or criteria are incomplete. Refresh and try again.',
      );
    }
    if (res.status == 422 || res.status == 404) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        validationError: true,
        errorMessage: 'Could not update challenge.',
      );
    }
    final ch = res.body == null ? null : HomeStyleChallenge.fromJson(res.body!['challenge']);
    if (res.status != 200 || ch == null) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Could not reach the server.',
      );
    }
    return HomeStyleProgressMutationResult(ok: true, value: ch);
  }

  @override
  Future<HomeActionsSnapshot> loadActions({required int epoch}) async {
    if (!_sameSession(epoch)) {
      return HomeActionsSnapshot(
        availability: HomeDependencyAvailability.unauthorized,
        epoch: epoch,
      );
    }
    final res = await _client.listActions();
    if (!_sameSession(epoch) || res.status == 401 || res.status == 403) {
      return HomeActionsSnapshot(
        availability: HomeDependencyAvailability.unauthorized,
        epoch: epoch,
      );
    }
    if (res.status != 200 || res.body == null) {
      return HomeActionsSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: epoch,
        errorReason: 'Reported actions are temporarily unavailable.',
      );
    }
    final items = <HomeRealWorldAction>[];
    final rawList = res.body!['items'];
    if (rawList is List) {
      for (final raw in rawList) {
        final item = HomeRealWorldAction.fromJson(raw);
        if (item != null) items.add(item);
      }
    }
    return HomeActionsSnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      actions: List.unmodifiable(items),
    );
  }

  HomeStyleProgressMutationResult<HomeRealWorldAction> _parseActionMutation(
    int epoch,
    ({int status, Map<String, dynamic>? body}) res,
  ) {
    if (!_sameSession(epoch) || res.status == 401 || res.status == 403) {
      return const HomeStyleProgressMutationResult(ok: false, unauthorized: true);
    }
    if (res.status == 409) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        staleConflict: true,
        errorMessage: 'Record changed or already reported. Refresh and try again.',
      );
    }
    if (res.status == 422 || res.status == 404) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        validationError: true,
        errorMessage: 'Please check your input and try again.',
      );
    }
    final item = res.body == null ? null : HomeRealWorldAction.fromJson(res.body!['item']);
    if (res.status != 200 || item == null) {
      return const HomeStyleProgressMutationResult(
        ok: false,
        errorMessage: 'Could not reach the server.',
      );
    }
    return HomeStyleProgressMutationResult(ok: true, value: item);
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>> reportAction({
    required int epoch,
    required HomeActionType actionType,
    required String title,
    required HomeActionDatePrecision datePrecision,
    String? occurredOn,
    String? approximatePeriod,
    String? goalId,
    String? challengeId,
    String? idempotencyKey,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(ok: false, unauthorized: true);
    }
    final res = await _client.reportAction({
      'actionType': actionType.wireValue,
      'title': title,
      'explicitlyConfirmed': true,
      'datePrecision': datePrecision.wireValue,
      if (occurredOn != null) 'occurredOn': occurredOn,
      if (approximatePeriod != null) 'approximatePeriod': approximatePeriod,
      if (goalId != null) 'goalId': goalId,
      if (challengeId != null) 'challengeId': challengeId,
      if (idempotencyKey != null) 'idempotencyKey': idempotencyKey,
    });
    return _parseActionMutation(epoch, res);
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>> correctOrWithdrawAction({
    required int epoch,
    required String actionId,
    required int expectedVersion,
    required String operation,
    String? title,
    String? datePrecision,
    String? occurredOn,
    String? approximatePeriod,
    String? correctionReason,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(ok: false, unauthorized: true);
    }
    final res = await _client.correctOrWithdrawAction(actionId, {
      'expectedVersion': expectedVersion,
      'operation': operation,
      if (title != null) 'title': title,
      if (datePrecision != null) 'datePrecision': datePrecision,
      if (occurredOn != null) 'occurredOn': occurredOn,
      if (approximatePeriod != null) 'approximatePeriod': approximatePeriod,
      if (correctionReason != null) 'correctionReason': correctionReason,
    });
    return _parseActionMutation(epoch, res);
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>> reportOutcome({
    required int epoch,
    required String actionId,
    required HomeOutcomeChoice outcome,
    String? feedbackNote,
    String? idempotencyKey,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(ok: false, unauthorized: true);
    }
    final res = await _client.reportOutcome(actionId, {
      'outcome': outcome.wireValue,
      if (feedbackNote != null) 'feedbackNote': feedbackNote,
      if (idempotencyKey != null) 'idempotencyKey': idempotencyKey,
    });
    return _parseActionMutation(epoch, res);
  }

  @override
  Future<HomeStyleProgressMutationResult<HomeRealWorldAction>> correctOrWithdrawOutcome({
    required int epoch,
    required String outcomeId,
    required int expectedVersion,
    required String operation,
    HomeOutcomeChoice? outcome,
    String? feedbackNote,
    String? correctionReason,
  }) async {
    if (!_sameSession(epoch)) {
      return const HomeStyleProgressMutationResult(ok: false, unauthorized: true);
    }
    final res = await _client.correctOrWithdrawOutcome(outcomeId, {
      'expectedVersion': expectedVersion,
      'operation': operation,
      if (outcome != null) 'outcome': outcome.wireValue,
      if (feedbackNote != null) 'feedbackNote': feedbackNote,
      if (correctionReason != null) 'correctionReason': correctionReason,
    });
    return _parseActionMutation(epoch, res);
  }

  @override
  Future<HomeJourneySnapshot> loadJourney({required int epoch}) async {
    if (!_sameSession(epoch)) {
      return HomeJourneySnapshot(
        availability: HomeDependencyAvailability.unauthorized,
        epoch: epoch,
      );
    }
    final res = await _client.getJourney();
    if (!_sameSession(epoch) || res.status == 401 || res.status == 403) {
      return HomeJourneySnapshot(
        availability: HomeDependencyAvailability.unauthorized,
        epoch: epoch,
      );
    }
    if (res.status != 200 || res.body == null) {
      return HomeJourneySnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: epoch,
        errorReason: 'Style Journey is temporarily unavailable.',
      );
    }
    final entries = <HomeJourneyEntry>[];
    final rawItems = res.body!['items'];
    if (rawItems is List) {
      for (final raw in rawItems) {
        final item = HomeJourneyEntry.fromJson(raw);
        if (item != null) entries.add(item);
      }
    }
    return HomeJourneySnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      entries: List.unmodifiable(entries),
      total: (res.body!['total'] as num?)?.toInt() ?? entries.length,
    );
  }
}
