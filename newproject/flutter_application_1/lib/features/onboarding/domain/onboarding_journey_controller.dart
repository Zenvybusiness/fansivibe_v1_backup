import 'package:flutter/foundation.dart';
import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class OnboardingJourneyController extends ChangeNotifier {
  OnboardingJourneyController({
    DateTime Function()? clock,
    bool Function()? featureEnabled,
    bool Function()? isGuest,
    String? Function()? sessionToken,
    ValueListenable<int>? authChanges,
  }) : _clock = clock ?? DateTime.now,
       _featureEnabled =
           featureEnabled ?? (() => AppConfig.onboarding2EnabledForBuild),
       _isGuest = isGuest ?? (() => LocalStorage.savedLocally),
       _sessionToken = sessionToken ?? (() => AuthSession.token),
       _authChanges = authChanges ?? AuthSession.authVersion {
    _ownerIdentity = _currentOwnerIdentity();
    _authChanges.addListener(_handleAuthChange);
  }

  static int _nextId = 0;
  final DateTime Function() _clock;
  final bool Function() _featureEnabled;
  final bool Function() _isGuest;
  final String? Function() _sessionToken;
  final ValueListenable<int> _authChanges;
  OnboardingJourney? _journey;
  late String _ownerIdentity;

  OnboardingJourney? get journey => _journey;

  bool get canResumeJourney {
    final current = _journey;
    return _featureEnabled() &&
        _ownerIdentity == _currentOwnerIdentity() &&
        current?.status == OnboardingJourneyStatus.active &&
        current?.firstValueStatus == FirstValueStatus.notDelivered &&
        current?.currentStep != OnboardingJourneyStep.result &&
        current != null &&
        _clock().toUtc().isBefore(current.expiresAt);
  }

  bool get canShowResult {
    final current = _journey;
    if (current == null) return false;
    return canResumeJourney ||
        (_featureEnabled() &&
            _ownerIdentity == _currentOwnerIdentity() &&
            current.status == OnboardingJourneyStatus.active &&
            current.goal != null &&
            current.assistance != null &&
            current.currentStep == OnboardingJourneyStep.result &&
            _clock().toUtc().isBefore(current.expiresAt));
  }

  bool restoreGuestJourney() {
    _syncOwnership();
    if (_scopeForCurrentOwner() != OnboardingOwnershipScope.guestDevice) {
      LocalStorage.onboardingJourneyCheckpoint = null;
      return false;
    }
    if (!_featureEnabled()) return false;

    final raw = LocalStorage.onboardingJourneyCheckpoint;
    if (raw == null) return false;
    final restored = OnboardingJourney.fromRestorationJson(raw, now: _clock());
    if (restored == null) {
      LocalStorage.onboardingJourneyCheckpoint = null;
      return false;
    }
    _journey = restored;
    notifyListeners();
    return true;
  }

  OnboardingJourney? startJourney() {
    _syncOwnership();
    if (!_featureEnabled()) return null;
    final now = _clock().toUtc();
    final scope = _scopeForCurrentOwner();
    _journey = OnboardingJourney(
      id: 'journey_${now.microsecondsSinceEpoch}_${_nextId++}',
      schemaVersion: onboardingJourneySchemaVersion,
      goal: null,
      assistance: null,
      currentStep: OnboardingJourneyStep.welcome,
      temporaryTaskContext: const {},
      answers: const {},
      skippedQuestionIdentifiers: const {},
      status: OnboardingJourneyStatus.active,
      firstValueStatus: FirstValueStatus.notDelivered,
      firstValueClassification: null,
      ownershipScope: scope,
      createdAt: now,
      updatedAt: now,
      expiresAt: now.add(onboardingJourneyRetention),
    );
    _persist();
    notifyListeners();
    return _journey;
  }

  bool advanceToGoal() {
    final current = _activeJourney();
    if (current == null ||
        current.currentStep != OnboardingJourneyStep.welcome) {
      return false;
    }
    _journey = _copy(current, currentStep: OnboardingJourneyStep.goal);
    _updated();
    return true;
  }

  bool selectGoal(OnboardingGoal goal) {
    final current = _activeJourney();
    if (current == null) return false;
    final changed = current.goal != goal;
    _journey = _copy(
      current,
      goal: goal,
      assistance: changed ? null : current.assistance,
      clearAssistance: changed,
      currentStep: OnboardingJourneyStep.assistance,
      temporaryTaskContext: changed ? const {} : current.temporaryTaskContext,
      answers: changed ? const {} : current.answers,
      skippedQuestionIdentifiers: changed
          ? const {}
          : current.skippedQuestionIdentifiers,
    );
    _updated();
    return true;
  }

  bool changeGoal(OnboardingGoal goal) => selectGoal(goal);

  bool selectAssistance(OnboardingAssistance assistance) {
    final current = _activeJourney();
    if (current == null || current.goal == null) return false;
    _journey = _copy(
      current,
      assistance: assistance,
      currentStep: OnboardingJourneyStep.context,
    );
    _updated();
    return true;
  }

  bool updateAnswer(String questionId, String? value) {
    final current = _activeJourney();
    if (current == null) return false;
    final answers = Map<String, String>.from(current.answers);
    if (value == null) {
      answers.remove(questionId);
    } else {
      answers[questionId] = value;
    }
    final skipped = Set<String>.from(current.skippedQuestionIdentifiers)
      ..remove(questionId);
    _journey = _copy(
      current,
      answers: answers,
      skippedQuestionIdentifiers: skipped,
    );
    _updated();
    return true;
  }

  bool updateTaskContext(String key, String? value) {
    final current = _activeJourney();
    if (current == null) return false;
    final context = Map<String, String>.from(current.temporaryTaskContext);
    if (value == null) {
      context.remove(key);
    } else {
      context[key] = value;
    }
    _journey = _copy(current, temporaryTaskContext: context);
    _updated();
    return true;
  }

  bool skipQuestion(String questionId) {
    final current = _activeJourney();
    if (current == null) return false;
    final answers = Map<String, String>.from(current.answers)
      ..remove(questionId);
    final skipped = Set<String>.from(current.skippedQuestionIdentifiers)
      ..add(questionId);
    _journey = _copy(
      current,
      answers: answers,
      skippedQuestionIdentifiers: skipped,
    );
    _updated();
    return true;
  }

  bool navigateBackward() {
    final current = _activeJourney();
    if (current == null || current.currentStep.index == 0) return false;
    _journey = _copy(
      current,
      currentStep: OnboardingJourneyStep.values[current.currentStep.index - 1],
    );
    _updated();
    return true;
  }

  /// Converts an anonymous in-memory journey into explicit guest ownership
  /// without discarding its progress. Authenticated journeys stay untouched.
  bool continueAsGuest() {
    if (_sessionToken()?.isNotEmpty ?? false) return false;
    final current = _activeJourney();
    if (current == null) return false;
    if (LocalStorage.savedLocally) return true;
    LocalStorage.savedLocally = true;
    _ownerIdentity = _currentOwnerIdentity();
    _journey = _copy(
      current,
      ownershipScope: OnboardingOwnershipScope.guestDevice,
    );
    _updated();
    return true;
  }

  bool skipJourney() => _finish(OnboardingJourneyStatus.skipped);

  bool completeJourney() {
    final current = _activeJourney();
    if (current == null ||
        current.firstValueStatus != FirstValueStatus.delivered) {
      return false;
    }
    final completed = _finish(OnboardingJourneyStatus.completed);
    if (completed) LocalStorage.onboardingComplete = true;
    return completed;
  }

  bool abandonJourney() => _finish(OnboardingJourneyStatus.abandoned);

  bool recordFirstValue(FirstValueClassification classification) {
    final current = _activeJourney();
    if (current == null) return false;
    _journey = _copy(
      current,
      currentStep: OnboardingJourneyStep.result,
      firstValueStatus: FirstValueStatus.delivered,
      firstValueClassification: classification,
    );
    LocalStorage.onboardingJourneyCheckpoint = null;
    _updated(persist: false);
    return true;
  }

  bool expireJourney() {
    final current = _journey;
    if (current == null || current.status != OnboardingJourneyStatus.active) {
      return false;
    }
    if (_clock().toUtc().isBefore(current.expiresAt)) return false;
    _journey = _copy(current, status: OnboardingJourneyStatus.expired);
    LocalStorage.onboardingJourneyCheckpoint = null;
    _updated(persist: false);
    return true;
  }

  void clearContext() {
    _journey = null;
    LocalStorage.onboardingJourneyCheckpoint = null;
    notifyListeners();
  }

  bool _finish(OnboardingJourneyStatus status) {
    final current = _activeJourney();
    if (current == null) return false;
    _journey = _copy(current, status: status);
    LocalStorage.onboardingJourneyCheckpoint = null;
    _updated(persist: false);
    return true;
  }

  OnboardingJourney? _activeJourney() {
    _syncOwnership();
    if (!_featureEnabled()) return null;
    final current = _journey;
    if (current == null || current.status != OnboardingJourneyStatus.active) {
      return null;
    }
    if (!_clock().toUtc().isBefore(current.expiresAt)) {
      expireJourney();
      return null;
    }
    return current;
  }

  void _updated({bool persist = true}) {
    _journey = _copy(_journey!, updatedAt: _clock().toUtc());
    if (persist) _persist();
    notifyListeners();
  }

  void _persist() {
    final current = _journey;
    if (current == null ||
        current.ownershipScope != OnboardingOwnershipScope.guestDevice ||
        current.status != OnboardingJourneyStatus.active ||
        current.firstValueStatus != FirstValueStatus.notDelivered ||
        current.currentStep == OnboardingJourneyStep.result) {
      LocalStorage.onboardingJourneyCheckpoint = null;
      return;
    }
    LocalStorage.onboardingJourneyCheckpoint = current
        .toRestorationJsonString();
  }

  OnboardingOwnershipScope _scopeForCurrentOwner() {
    final token = _sessionToken();
    if (token != null && token.isNotEmpty) {
      return OnboardingOwnershipScope.authenticatedMemory;
    }
    if (_isGuest()) return OnboardingOwnershipScope.guestDevice;
    return OnboardingOwnershipScope.anonymousMemory;
  }

  String _currentOwnerIdentity() {
    final token = _sessionToken();
    if (token != null && token.isNotEmpty) return 'authenticated:$token';
    return _isGuest() ? 'guest' : 'anonymous';
  }

  void _handleAuthChange() => _syncOwnership();

  void _syncOwnership() {
    final currentIdentity = _currentOwnerIdentity();
    if (currentIdentity == _ownerIdentity) return;
    _ownerIdentity = currentIdentity;
    final hadJourney = _journey != null;
    _journey = null;
    LocalStorage.onboardingJourneyCheckpoint = null;
    if (hadJourney) notifyListeners();
  }

  @override
  void dispose() {
    _authChanges.removeListener(_handleAuthChange);
    super.dispose();
  }
}

OnboardingJourney _copy(
  OnboardingJourney current, {
  OnboardingGoal? goal,
  OnboardingAssistance? assistance,
  bool clearAssistance = false,
  OnboardingJourneyStep? currentStep,
  Map<String, String>? temporaryTaskContext,
  Map<String, String>? answers,
  Set<String>? skippedQuestionIdentifiers,
  OnboardingJourneyStatus? status,
  FirstValueStatus? firstValueStatus,
  FirstValueClassification? firstValueClassification,
  OnboardingOwnershipScope? ownershipScope,
  DateTime? updatedAt,
}) => OnboardingJourney(
  id: current.id,
  schemaVersion: current.schemaVersion,
  goal: goal ?? current.goal,
  assistance: clearAssistance ? null : assistance ?? current.assistance,
  currentStep: currentStep ?? current.currentStep,
  temporaryTaskContext: temporaryTaskContext ?? current.temporaryTaskContext,
  answers: answers ?? current.answers,
  skippedQuestionIdentifiers:
      skippedQuestionIdentifiers ?? current.skippedQuestionIdentifiers,
  status: status ?? current.status,
  firstValueStatus: firstValueStatus ?? current.firstValueStatus,
  firstValueClassification:
      firstValueClassification ?? current.firstValueClassification,
  ownershipScope: ownershipScope ?? current.ownershipScope,
  createdAt: current.createdAt,
  updatedAt: updatedAt ?? current.updatedAt,
  expiresAt: current.expiresAt,
);
