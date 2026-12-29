import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';

import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_engine.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

/// Coordinates state, profile hydration, routine generation, and saved-routine
/// persistence for Grooming Advisor.
///
/// Completely independent of Beard Advisor and Hairstyle Advisor.
class GroomingAdvisorController extends ChangeNotifier {
  GroomingAdvisorController({
    this.onboardingJourneyId,
    UserProfileRepository? profileRepository,
    SavedLooksClient? savedLooksClient,
  }) : _profileRepository = profileRepository ?? UserProfileRepositoryImpl(),
       _savedLooksClient = savedLooksClient ?? SavedLooksClient(),
       _boundAuthVersion = AuthSession.authVersion.value,
       _boundToken = AuthSession.token {
    AuthSession.authVersion.addListener(_handleAuthChanged);
  }

  final UserProfileRepository _profileRepository;
  final String? onboardingJourneyId;
  final SavedLooksClient _savedLooksClient;
  final Random _random = Random();

  int _boundAuthVersion;
  String? _boundToken;
  bool _disposed = false;

  // ── Journey inputs ──
  final Set<GroomingFocusArea> _focusAreas = {GroomingFocusArea.skinCare};
  Set<GroomingFocusArea> get focusAreas => Set.unmodifiable(_focusAreas);

  SkinTypeOption? _skinType;
  SkinTypeOption? get skinType => _skinType;

  final Set<SkinConcernOption> _skinConcerns = {};
  Set<SkinConcernOption> get skinConcerns => Set.unmodifiable(_skinConcerns);

  String _existingProducts = '';
  String get existingProducts => _existingProducts;

  final Set<ProductSensitivityOption> _sensitivities = {};
  Set<ProductSensitivityOption> get sensitivities =>
      Set.unmodifiable(_sensitivities);

  CurrentRoutineLevel? _currentRoutine;
  CurrentRoutineLevel? get currentRoutine => _currentRoutine;

  GroomingTimeBudget? _availableTime;
  GroomingTimeBudget? get availableTime => _availableTime;

  GroomingBudgetTier? _budgetTier;
  GroomingBudgetTier? get budgetTier => _budgetTier;

  String _preferencesNote = '';
  String get preferencesNote => _preferencesNote;

  bool _rememberDetails = true;
  bool get rememberDetails => _rememberDetails;

  // ── Profile hydration metadata ──
  bool _isLoadingProfile = false;
  bool get isLoadingProfile => _isLoadingProfile;
  bool _profileHydrated = false;
  int? _profileVersion;
  bool _hadSavedGrooming = false;
  final Set<String> _knownFromProfile = {};
  Set<String> get knownFromProfile => Set.unmodifiable(_knownFromProfile);
  GroomingProfileContext? _profileContext;
  GroomingProfileContext? get profileContext => _profileContext;

  // ── Result & save state ──
  GroomingRoutineResult? _result;
  GroomingRoutineResult? get result => _result;

  bool _isSaving = false;
  bool get isSaving => _isSaving;
  bool _routineSaved = false;
  bool get routineSaved => _routineSaved;
  String? _saveStatusMessage;
  String? get saveStatusMessage => _saveStatusMessage;
  String? _profileSyncMessage;
  String? get profileSyncMessage => _profileSyncMessage;
  GroomingProfileSyncStatus _profileSyncStatus = GroomingProfileSyncStatus.idle;
  GroomingProfileSyncStatus get profileSyncStatus => _profileSyncStatus;

  final Map<String, Future<bool>> _inFlightSaves = {};
  final Map<String, String> _pendingSaveIdempotencyKeys = {};

  void _handleAuthChanged() {
    final nextVersion = AuthSession.authVersion.value;
    final nextToken = AuthSession.token;
    if (nextVersion != _boundAuthVersion || nextToken != _boundToken) {
      _boundAuthVersion = nextVersion;
      _boundToken = nextToken;
      resetPrivateState();
    }
  }

  /// Clears all user-specific in-memory state on account switch or sign-out.
  void resetPrivateState() {
    _focusAreas
      ..clear()
      ..add(GroomingFocusArea.skinCare);
    _skinType = null;
    _skinConcerns.clear();
    _existingProducts = '';
    _sensitivities.clear();
    _currentRoutine = null;
    _availableTime = null;
    _budgetTier = null;
    _preferencesNote = '';
    _rememberDetails = true;
    _profileHydrated = false;
    _profileVersion = null;
    _hadSavedGrooming = false;
    _knownFromProfile.clear();
    _profileContext = null;
    _result = null;
    _routineSaved = false;
    _saveStatusMessage = null;
    _profileSyncMessage = null;
    _profileSyncStatus = GroomingProfileSyncStatus.idle;
    _inFlightSaves.clear();
    _pendingSaveIdempotencyKeys.clear();
    _profileRepository.clearCache();
    _safeNotify();
  }

  /// Hydrates ONLY `settings['groomingAdvisor']`, never touching beard or hair fields.
  Future<void> loadExistingProfileIfNeeded() async {
    _handleAuthChanged();
    if (_profileHydrated || _isLoadingProfile) return;
    if (!AuthSession.isAuthenticated || isGuestUser) {
      _profileHydrated = true;
      return;
    }

    final requestAuthVersion = AuthSession.authVersion.value;
    final requestToken = AuthSession.token;
    _isLoadingProfile = true;
    _safeNotify();

    try {
      final profile = await _profileRepository.fetchProfile();
      if (_disposed ||
          requestAuthVersion != AuthSession.authVersion.value ||
          requestToken != AuthSession.token) {
        return;
      }
      if (profile != null) {
        _hydrateFromProfile(profile);
      }
      _profileHydrated = true;
    } finally {
      _isLoadingProfile = false;
      _safeNotify();
    }
  }

  void _hydrateFromProfile(UserProfile profile) {
    _profileVersion = profile.version;
    _profileContext = _extractReadOnlyCrossFeatureContext(profile);
    final saved = profile.settings['groomingAdvisor'];
    if (saved is! Map) return;
    _hadSavedGrooming = true;

    if (saved['focusAreas'] is List) {
      final parsed = (saved['focusAreas'] as List)
          .whereType<String>()
          .map(GroomingFocusArea.fromCode)
          .whereType<GroomingFocusArea>()
          .toList();
      if (parsed.isNotEmpty) {
        _focusAreas
          ..clear()
          ..addAll(parsed);
        _knownFromProfile.add('focusAreas');
      }
    }

    if (_skinType == null) {
      final parsedSkin = SkinTypeOption.fromCode(saved['skinType'] as String?);
      if (parsedSkin != null) {
        _skinType = parsedSkin;
        _knownFromProfile.add('skinType');
      }
    }

    if (_skinConcerns.isEmpty && saved['skinConcerns'] is List) {
      for (final code in (saved['skinConcerns'] as List).whereType<String>()) {
        final parsed = SkinConcernOption.fromCode(code);
        if (parsed != null) _skinConcerns.add(parsed);
      }
      if (_skinConcerns.isNotEmpty) _knownFromProfile.add('skinConcerns');
    }

    if (_existingProducts.isEmpty && saved['existingProducts'] is String) {
      _existingProducts = saved['existingProducts'] as String;
    }

    if (_sensitivities.isEmpty && saved['sensitivities'] is List) {
      for (final code in (saved['sensitivities'] as List).whereType<String>()) {
        final parsed = ProductSensitivityOption.fromCode(code);
        if (parsed != null) _sensitivities.add(parsed);
      }
      if (_sensitivities.isNotEmpty) _knownFromProfile.add('sensitivities');
    }

    if (_currentRoutine == null) {
      final parsedRoutine = CurrentRoutineLevel.fromCode(
        saved['currentRoutine'] as String?,
      );
      if (parsedRoutine != null) {
        _currentRoutine = parsedRoutine;
        _knownFromProfile.add('currentRoutine');
      }
    }

    if (_availableTime == null) {
      final parsedTime = GroomingTimeBudget.fromCode(
        saved['availableTime'] as String?,
      );
      if (parsedTime != null) {
        _availableTime = parsedTime;
        _knownFromProfile.add('availableTime');
      }
    }

    if (_budgetTier == null) {
      final parsedBudget = GroomingBudgetTier.fromCode(
        saved['budgetTier'] as String?,
      );
      if (parsedBudget != null) {
        _budgetTier = parsedBudget;
        _knownFromProfile.add('budgetTier');
      }
    }

    if (_preferencesNote.isEmpty && saved['preferencesNote'] is String) {
      _preferencesNote = saved['preferencesNote'] as String;
    }
  }

  static GroomingProfileContext? _extractReadOnlyCrossFeatureContext(
    UserProfile profile,
  ) {
    final style = profile.styleProfile;

    String? cleanAttr(String? raw) {
      if (raw == null) return null;
      final trimmed = raw.trim();
      if (trimmed.isEmpty) return null;
      final lower = trimmed.toLowerCase();
      if (lower == 'not_sure' || lower == 'unknown') return null;
      return trimmed;
    }

    final hairType = cleanAttr(style.hairType);
    final hairLengthCategory = cleanAttr(
      style.appearanceValue('hairLengthCategory') as String?,
    );

    final rawHairPrefs =
        profile.settings['hairPreferences'] ??
        profile.preferences['hairPreferences'];
    final hairPreferences = rawHairPrefs is List
        ? rawHairPrefs
              .whereType<String>()
              .map((s) => s.trim())
              .where((s) => s.isNotEmpty)
              .toList(growable: false)
        : const <String>[];

    final hairstyleSettings = profile.settings['hairstyleAdvisor'];
    final hairStylingEffort = hairstyleSettings is Map
        ? cleanAttr(hairstyleSettings['hairStylingEffort'] as String?)
        : null;

    final beardPresent = style.appearanceValue('beardPresent') as bool?;
    final beardLengthCategory = cleanAttr(
      style.appearanceValue('beardLengthCategory') as String?,
    );

    final beardSettings = profile.settings['beardAdvisor'];
    final beardConstraints =
        beardSettings is Map && beardSettings['constraints'] is List
        ? (beardSettings['constraints'] as List)
              .whereType<String>()
              .map((s) => s.trim())
              .where((s) => s.isNotEmpty)
              .toList(growable: false)
        : const <String>[];
    final beardGoal = beardSettings is Map
        ? cleanAttr(beardSettings['beardGoal'] as String?)
        : null;
    final beardMaintenanceTime = beardSettings is Map
        ? cleanAttr(beardSettings['maintenanceTime'] as String?)
        : null;

    final ctx = GroomingProfileContext(
      hairType: hairType,
      hairLengthCategory: hairLengthCategory,
      hairPreferences: hairPreferences,
      hairStylingEffort: hairStylingEffort,
      beardPresent: beardPresent,
      beardLengthCategory: beardLengthCategory,
      beardConstraints: beardConstraints,
      beardGoal: beardGoal,
      beardMaintenanceTime: beardMaintenanceTime,
    );
    return (ctx.hasHairContext || ctx.hasBeardContext) ? ctx : null;
  }

  // ── Input mutations ──
  void toggleFocusArea(GroomingFocusArea area) {
    if (_focusAreas.contains(area)) {
      if (_focusAreas.length > 1) {
        _focusAreas.remove(area);
      }
    } else {
      _focusAreas.add(area);
    }
    _knownFromProfile.remove('focusAreas');
    _routineSaved = false;
    _safeNotify();
  }

  void selectSkinType(SkinTypeOption option) {
    if (_skinType == option) return;
    _skinType = option;
    _knownFromProfile.remove('skinType');
    _routineSaved = false;
    _safeNotify();
  }

  void toggleSkinConcern(SkinConcernOption concern) {
    if (concern == SkinConcernOption.none) {
      _skinConcerns
        ..clear()
        ..add(SkinConcernOption.none);
    } else {
      _skinConcerns.remove(SkinConcernOption.none);
      if (_skinConcerns.contains(concern)) {
        _skinConcerns.remove(concern);
      } else {
        _skinConcerns.add(concern);
      }
    }
    _knownFromProfile.remove('skinConcerns');
    _routineSaved = false;
    _safeNotify();
  }

  void setExistingProducts(String value) {
    _existingProducts = value;
    _safeNotify();
  }

  void toggleSensitivity(ProductSensitivityOption option) {
    if (option == ProductSensitivityOption.noneKnown) {
      _sensitivities
        ..clear()
        ..add(ProductSensitivityOption.noneKnown);
    } else {
      _sensitivities.remove(ProductSensitivityOption.noneKnown);
      if (_sensitivities.contains(option)) {
        _sensitivities.remove(option);
      } else {
        _sensitivities.add(option);
      }
    }
    _knownFromProfile.remove('sensitivities');
    _routineSaved = false;
    _safeNotify();
  }

  void selectCurrentRoutine(CurrentRoutineLevel option) {
    if (_currentRoutine == option) return;
    _currentRoutine = option;
    _knownFromProfile.remove('currentRoutine');
    _routineSaved = false;
    _safeNotify();
  }

  void selectAvailableTime(GroomingTimeBudget option) {
    if (_availableTime == option) return;
    _availableTime = option;
    _knownFromProfile.remove('availableTime');
    _routineSaved = false;
    _safeNotify();
  }

  void selectBudgetTier(GroomingBudgetTier option) {
    if (_budgetTier == option) return;
    _budgetTier = option;
    _knownFromProfile.remove('budgetTier');
    _routineSaved = false;
    _safeNotify();
  }

  void setPreferencesNote(String value) {
    _preferencesNote = value;
    _safeNotify();
  }

  void setRememberDetails(bool value) {
    _rememberDetails = value;
    _safeNotify();
  }

  Future<GroomingRoutineResult> generateRoutine() async {
    _handleAuthChanged();
    final generated = GroomingAdvisorEngine.generate(
      focusAreas: _focusAreas,
      skinType: _skinType,
      skinConcerns: _skinConcerns,
      existingProducts: _existingProducts,
      sensitivities: _sensitivities,
      currentRoutine: _currentRoutine,
      availableTime: _availableTime,
      budgetTier: _budgetTier,
      preferencesNote: _preferencesNote,
      knownFromProfile: _knownFromProfile,
      profileContext: _profileContext,
    );

    _result = generated;
    _routineSaved = false;
    _saveStatusMessage = null;
    _safeNotify();

    await _persistGroomingProfileIfAuthorized();
    return generated;
  }

  Future<void> _persistGroomingProfileIfAuthorized() async {
    if (!_rememberDetails) {
      _profileSyncStatus = GroomingProfileSyncStatus.idle;
      _profileSyncMessage =
          'Remember details is off — kept for this session only.';
      _safeNotify();
      return;
    }

    if (!AuthSession.isAuthenticated || isGuestUser) {
      _profileSyncStatus = GroomingProfileSyncStatus.sessionOnly;
      _profileSyncMessage =
          'Guest session — grooming details are kept for this session only.';
      _safeNotify();
      return;
    }

    final groomingSettings = <String, dynamic>{
      'focusAreas': _focusAreas.map((e) => e.code).toList(),
      if (_skinType != null && _skinType != SkinTypeOption.notSure)
        'skinType': _skinType!.code,
      if (_skinConcerns.isNotEmpty || _hadSavedGrooming)
        'skinConcerns': _skinConcerns.map((e) => e.code).toList(),
      if (_existingProducts.trim().isNotEmpty || _hadSavedGrooming)
        'existingProducts': _existingProducts.trim(),
      if (_sensitivities.isNotEmpty || _hadSavedGrooming)
        'sensitivities': _sensitivities.map((e) => e.code).toList(),
      if (_currentRoutine != null) 'currentRoutine': _currentRoutine!.code,
      if (_availableTime != null) 'availableTime': _availableTime!.code,
      if (_budgetTier != null) 'budgetTier': _budgetTier!.code,
      if (_preferencesNote.trim().isNotEmpty || _hadSavedGrooming)
        'preferencesNote': _preferencesNote.trim(),
    };

    var currentExpectedVersion = _profileVersion;
    final payload = <String, dynamic>{
      'groomingAdvisor': groomingSettings,
      if (currentExpectedVersion != null)
        'expectedVersion': currentExpectedVersion,
    };

    var updated = await _profileRepository.updateSettings(payload);
    if (updated == null && currentExpectedVersion != null && !_disposed) {
      final refreshed = await _profileRepository.fetchProfile(
        forceRefresh: true,
      );
      if (refreshed != null && refreshed.version != currentExpectedVersion) {
        _profileVersion = refreshed.version;
        payload['expectedVersion'] = refreshed.version;
        updated = await _profileRepository.updateSettings(payload);
      }
    }

    if (updated != null) {
      _profileVersion = updated.version;
      _hadSavedGrooming = true;
      _knownFromProfile.add('focusAreas');
      if (_skinType != null && _skinType != SkinTypeOption.notSure) {
        _knownFromProfile.add('skinType');
      }
      if (_skinConcerns.isNotEmpty) _knownFromProfile.add('skinConcerns');
      if (_sensitivities.isNotEmpty) _knownFromProfile.add('sensitivities');
      if (_currentRoutine != null) _knownFromProfile.add('currentRoutine');
      if (_availableTime != null) _knownFromProfile.add('availableTime');
      if (_budgetTier != null) _knownFromProfile.add('budgetTier');
      _profileSyncStatus = GroomingProfileSyncStatus.synced;
      _profileSyncMessage = 'Grooming details saved to your profile.';
    } else {
      _profileSyncStatus = GroomingProfileSyncStatus.failed;
      _profileSyncMessage =
          'Saved for this session only (remote profile sync unavailable).';
    }
    _safeNotify();
  }

  /// Saves the generated grooming routine independently from saved beard looks
  /// (`sourceContext: 'grooming'`, `advisorKind: 'grooming'`).
  Future<bool> saveCurrentRoutine() async {
    if (_isSaving) return false;
    final routine = _result;
    if (routine == null) return false;

    _isSaving = true;
    _saveStatusMessage = null;
    _safeNotify();

    try {
      if (!AuthSession.isAuthenticated || isGuestUser) {
        _routineSaved = true;
        _saveStatusMessage =
            'Saved for this session. Sign in to save to your account.';
        return false;
      }

      final title = '${_focusAreas.map((e) => e.label).join(' & ')} Routine';
      final snapshot = <String, dynamic>{
        'advisorKind': 'grooming',
        'description': routine.summary,
        'reasons': routine.knownInfo,
        'groomingAdvisorSnapshot': {
          'focusAreas': _focusAreas.map((e) => e.label).toList(),
          'dailySteps': routine.dailySteps.map((s) => s.toJson()).toList(),
          'weeklySteps': routine.weeklySteps.map((s) => s.toJson()).toList(),
          'monthlySteps': routine.monthlySteps.map((s) => s.toJson()).toList(),
          'safetyDisclaimer': routine.safetyDisclaimer,
          if (routine.limitationNote != null)
            'limitationNote': routine.limitationNote,
          if (routine.budgetAdjustments.isNotEmpty)
            'budgetAdjustments': routine.budgetAdjustments
                .map((a) => a.toJson())
                .toList(),
        },
      };

      final signature = jsonEncode({'title': title, 's': snapshot});
      final existing = _inFlightSaves[signature];
      if (existing != null) {
        return await existing;
      }

      final idempotencyKey = _pendingSaveIdempotencyKeys.putIfAbsent(
        signature,
        () =>
            'grooming-${DateTime.now().microsecondsSinceEpoch}-${_random.nextInt(0xffffffff)}',
      );

      final future = _savedLooksClient.saveAdvisorLook(
        lookId: null,
        title: title,
        sourceContext: 'grooming',
        snapshot: snapshot,
        idempotencyKey: idempotencyKey,
      );
      _inFlightSaves[signature] = future;

      final savedRemotely = await future;
      _inFlightSaves.remove(signature);

      if (savedRemotely) {
        _pendingSaveIdempotencyKeys.remove(signature);
        _routineSaved = true;
        _saveStatusMessage = 'Grooming routine saved to your account.';
      } else {
        _saveStatusMessage =
            'Saved for this session only (remote save unavailable).';
      }
      return savedRemotely;
    } finally {
      _isSaving = false;
      _safeNotify();
    }
  }

  void _safeNotify() {
    if (_disposed) return;
    notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    AuthSession.authVersion.removeListener(_handleAuthChanged);
    _savedLooksClient.dispose();
    super.dispose();
  }
}
