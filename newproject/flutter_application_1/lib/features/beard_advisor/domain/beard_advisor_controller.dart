import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';

import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_engine.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/advisor_context/grooming_sensitivity_context.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

/// Coordinates state, profile hydration, recommendations, refinements,
/// barber guide generation, and saved-look persistence for Beard Advisor.
///
/// Completely independent of Grooming Advisor and Hairstyle Advisor.
class BeardAdvisorController extends ChangeNotifier {
  BeardAdvisorController({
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
  BeardGoal _goal = BeardGoal.maintainCurrent;
  BeardGoal get goal => _goal;

  BeardCurrentLength? _currentLength;
  BeardCurrentLength? get currentLength => _currentLength;

  BeardCoverageOption? _coverage;
  BeardCoverageOption? get coverage => _coverage;

  BeardGrowthDirectionOption? _growthDirection;
  BeardGrowthDirectionOption? get growthDirection => _growthDirection;

  String _currentHabits = '';
  String get currentHabits => _currentHabits;

  BeardAppearanceStyle? _appearanceStyle;
  BeardAppearanceStyle? get appearanceStyle => _appearanceStyle;

  BeardMaintenanceTime? _maintenanceTime;
  BeardMaintenanceTime? get maintenanceTime => _maintenanceTime;

  final Set<String> _constraints = {};
  Set<String> get constraints => Set.unmodifiable(_constraints);

  String _customNotes = '';
  String get customNotes => _customNotes;

  bool _rememberDetails = true;
  bool get rememberDetails => _rememberDetails;

  // ── Profile hydration metadata ──
  bool _isLoadingProfile = false;
  bool get isLoadingProfile => _isLoadingProfile;
  bool _profileHydrated = false;
  int? _profileVersion;
  bool _hadSavedBeardConstraints = false;
  final Set<String> _knownFromProfile = {};
  Set<String> get knownFromProfile => Set.unmodifiable(_knownFromProfile);
  GroomingSensitivityContext? _groomingSensitivityContext;
  GroomingSensitivityContext? _localSensitivityOverride;
  bool _hasLocalSensitivityOverride = false;
  GroomingSensitivityContext? get groomingSensitivityContext =>
      _hasLocalSensitivityOverride
      ? _localSensitivityOverride
      : _groomingSensitivityContext;
  bool get hasLocalSensitivityOverride => _hasLocalSensitivityOverride;

  // ── Recommendation & refinement state ──
  BeardDirectionResult? _result;
  BeardDirectionResult? get result => _result;

  BeardRefinementConflict? _activeConflict;
  BeardRefinementConflict? get activeConflict => _activeConflict;

  // ── Save & persistence feedback ──
  bool _isSaving = false;
  bool get isSaving => _isSaving;
  bool _directionSaved = false;
  bool get directionSaved => _directionSaved;
  bool _barberGuideSaved = false;
  bool get barberGuideSaved => _barberGuideSaved;
  String? _saveStatusMessage;
  String? get saveStatusMessage => _saveStatusMessage;
  String? _profileSyncMessage;
  String? get profileSyncMessage => _profileSyncMessage;
  BeardProfileSyncStatus _profileSyncStatus = BeardProfileSyncStatus.idle;
  BeardProfileSyncStatus get profileSyncStatus => _profileSyncStatus;

  final Map<String, Future<bool>> _inFlightSaves = {};
  final Map<String, String> _pendingSaveIdempotencyKeys = {};

  bool get canGenerateRecommendation =>
      _currentLength != null &&
      _appearanceStyle != null &&
      _maintenanceTime != null;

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
    _goal = BeardGoal.maintainCurrent;
    _currentLength = null;
    _coverage = null;
    _growthDirection = null;
    _currentHabits = '';
    _appearanceStyle = null;
    _maintenanceTime = null;
    _constraints.clear();
    _customNotes = '';
    _rememberDetails = true;
    _profileHydrated = false;
    _profileVersion = null;
    _hadSavedBeardConstraints = false;
    _knownFromProfile.clear();
    _groomingSensitivityContext = null;
    _localSensitivityOverride = null;
    _hasLocalSensitivityOverride = false;
    _result = null;
    _activeConflict = null;
    _directionSaved = false;
    _barberGuideSaved = false;
    _saveStatusMessage = null;
    _profileSyncMessage = null;
    _profileSyncStatus = BeardProfileSyncStatus.idle;
    _inFlightSaves.clear();
    _pendingSaveIdempotencyKeys.clear();
    _profileRepository.clearCache();
    _safeNotify();
  }

  /// Hydrates only beard-specific fields from the user's profile without
  /// touching Grooming Advisor or Hairstyle data.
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

  static int? _validProfileVersion(UserProfile? profile) {
    if (profile == null || profile.isLocalFallback || profile.version <= 0) {
      return null;
    }
    return profile.version;
  }

  void _hydrateFromProfile(UserProfile profile) {
    _profileVersion = _validProfileVersion(profile);
    _groomingSensitivityContext =
        GroomingSensitivityContext.fromProfileSettings(profile.settings);
    final style = profile.styleProfile;

    if (_currentLength == null) {
      final beardPresent = style.appearanceValue('beardPresent') as bool?;
      final beardLengthCategory =
          style.appearanceValue('beardLengthCategory') as String?;
      final parsedLength = BeardCurrentLength.fromProfile(
        beardPresent: beardPresent,
        beardLengthCategory: beardLengthCategory,
      );
      if (parsedLength != null) {
        _currentLength = parsedLength;
        _knownFromProfile.add('length');
      }
    }

    if (_coverage == null) {
      final rawCoverage =
          style.appearanceValue('beardCoveragePattern') as String?;
      final parsedCoverage = BeardCoverageOption.fromProfileValue(rawCoverage);
      if (parsedCoverage != null) {
        _coverage = parsedCoverage;
        _knownFromProfile.add('coverage');
      }
    }

    if (_growthDirection == null) {
      final rawDir = style.appearanceValue('beardGrowthDirection') as String?;
      final parsedDir = BeardGrowthDirectionOption.fromProfileValue(rawDir);
      if (parsedDir != null) {
        _growthDirection = parsedDir;
        _knownFromProfile.add('growthDirection');
      }
    }

    final savedBeard = profile.settings['beardAdvisor'];
    if (savedBeard is Map) {
      final savedGoal = BeardGoal.fromCode(savedBeard['beardGoal'] as String?);
      if (savedGoal != null) {
        _goal = savedGoal;
        _knownFromProfile.add('goal');
      }
      if (_appearanceStyle == null) {
        final savedStyle = BeardAppearanceStyle.fromCode(
          savedBeard['appearanceStyle'] as String?,
        );
        if (savedStyle != null) {
          _appearanceStyle = savedStyle;
          _knownFromProfile.add('appearanceStyle');
        }
      }
      if (_maintenanceTime == null) {
        final savedTime = BeardMaintenanceTime.fromCode(
          savedBeard['maintenanceTime'] as String?,
        );
        if (savedTime != null) {
          _maintenanceTime = savedTime;
          _knownFromProfile.add('maintenanceTime');
        }
      }
      if (_currentHabits.isEmpty && savedBeard['currentHabits'] is String) {
        _currentHabits = savedBeard['currentHabits'] as String;
      }
      if (_constraints.isEmpty && savedBeard['constraints'] is List) {
        for (final item
            in (savedBeard['constraints'] as List).whereType<String>()) {
          if (BeardConstraintOptions.all.contains(item)) {
            _constraints.add(item);
          }
        }
        if (_constraints.isNotEmpty) {
          _hadSavedBeardConstraints = true;
          _knownFromProfile.add('constraints');
        }
      }
    }
  }

  // ── Input mutations ──
  void selectGoal(BeardGoal option) {
    if (_goal == option) return;
    _goal = option;
    _knownFromProfile.remove('goal');
    if (option == BeardGoal.cleanShaven && _currentLength == null) {
      _currentLength = BeardCurrentLength.cleanShaven;
    }
    _invalidateSaved();
  }

  void selectCurrentLength(BeardCurrentLength option) {
    if (_currentLength == option) return;
    _currentLength = option;
    _knownFromProfile.remove('length');
    _invalidateSaved();
  }

  void selectCoverage(BeardCoverageOption option) {
    if (_coverage == option) return;
    _coverage = option;
    _knownFromProfile.remove('coverage');
    _invalidateSaved();
  }

  void selectGrowthDirection(BeardGrowthDirectionOption option) {
    if (_growthDirection == option) return;
    _growthDirection = option;
    _knownFromProfile.remove('growthDirection');
    _invalidateSaved();
  }

  void setCurrentHabits(String value) {
    _currentHabits = value;
    _safeNotify();
  }

  void selectAppearanceStyle(BeardAppearanceStyle option) {
    if (_appearanceStyle == option) return;
    _appearanceStyle = option;
    _knownFromProfile.remove('appearanceStyle');
    _invalidateSaved();
  }

  void selectMaintenanceTime(BeardMaintenanceTime option) {
    if (_maintenanceTime == option) return;
    _maintenanceTime = option;
    _knownFromProfile.remove('maintenanceTime');
    _invalidateSaved();
  }

  void toggleConstraint(String label) {
    if (_constraints.contains(label)) {
      _constraints.remove(label);
    } else {
      _constraints.add(label);
    }
    _knownFromProfile.remove('constraints');
    _activeConflict = null;
    _invalidateSaved();
  }

  void setCustomNotes(String value) {
    _customNotes = value;
    _safeNotify();
  }

  void setRememberDetails(bool value) {
    _rememberDetails = value;
    _safeNotify();
  }

  /// Overrides Grooming-derived sensitivity context for this session only
  /// without modifying canonical `settings['groomingAdvisor']`.
  void setLocalSensitivityOverride(GroomingSensitivityContext? override) {
    _localSensitivityOverride = override?.copyWith(isLocalOverride: true);
    _hasLocalSensitivityOverride = true;
    _invalidateSaved();
  }

  /// Clears any session-only sensitivity override, restoring profile-derived
  /// Grooming sensitivity context if present.
  void clearLocalSensitivityOverride() {
    _localSensitivityOverride = null;
    _hasLocalSensitivityOverride = false;
    _invalidateSaved();
  }

  void _invalidateSaved() {
    _directionSaved = false;
    _barberGuideSaved = false;
    _safeNotify();
  }

  /// Generates beard recommendations and optionally persists confirmed beard
  /// details to the authenticated user's profile.
  Future<BeardDirectionResult> generateRecommendation() async {
    _handleAuthChanged();
    final generated = BeardAdvisorEngine.recommend(
      goal: _goal,
      currentLength: _currentLength,
      coverage: _coverage,
      growthDirection: _growthDirection,
      currentHabits: _currentHabits,
      appearanceStyle: _appearanceStyle,
      maintenanceTime: _maintenanceTime,
      constraints: _constraints,
      customNotes: _customNotes,
      knownFromProfile: _knownFromProfile,
      groomingSensitivities: groomingSensitivityContext,
    );

    _result = generated;
    _activeConflict = null;
    _directionSaved = false;
    _barberGuideSaved = false;
    _saveStatusMessage = null;
    _safeNotify();

    await _persistBeardProfileIfAuthorized();
    return generated;
  }

  Future<void> _persistBeardProfileIfAuthorized() async {
    if (!_rememberDetails) {
      _profileSyncStatus = BeardProfileSyncStatus.idle;
      _profileSyncMessage =
          'Remember details is off — kept for this session only.';
      _safeNotify();
      return;
    }

    if (!AuthSession.isAuthenticated || isGuestUser) {
      _profileSyncStatus = BeardProfileSyncStatus.sessionOnly;
      _profileSyncMessage =
          'Guest session — beard details are kept for this session only.';
      _safeNotify();
      return;
    }

    final requestAuthVersion = AuthSession.authVersion.value;
    final requestToken = AuthSession.token;
    bool isStaleContext() =>
        _disposed ||
        requestAuthVersion != AuthSession.authVersion.value ||
        requestToken != AuthSession.token ||
        !AuthSession.isAuthenticated ||
        isGuestUser ||
        !_rememberDetails;

    var currentExpectedVersion =
        _profileVersion ??
        _validProfileVersion(_profileRepository.cachedProfile);
    final stylePatch = <String, dynamic>{};

    if (_currentLength == BeardCurrentLength.cleanShaven) {
      stylePatch['beardPresent'] = false;
    } else {
      if (_currentLength != null &&
          _currentLength != BeardCurrentLength.notSure &&
          _currentLength!.profileValue != null) {
        stylePatch['beardPresent'] = true;
        stylePatch['beardLengthCategory'] = _currentLength!.profileValue;
      }
      if (_coverage != null &&
          _coverage != BeardCoverageOption.notSure &&
          _coverage!.profileValue != null) {
        stylePatch['beardCoveragePattern'] = _coverage!.profileValue;
      }
      if (_growthDirection != null &&
          _growthDirection != BeardGrowthDirectionOption.notSure &&
          _growthDirection!.profileValue != null) {
        stylePatch['beardGrowthDirection'] = _growthDirection!.profileValue;
      }
    }

    final shouldSyncConstraints =
        _constraints.isNotEmpty || _hadSavedBeardConstraints;
    final beardAdvisorSettings = <String, dynamic>{
      'beardGoal': _goal.code,
      if (_appearanceStyle != null) 'appearanceStyle': _appearanceStyle!.code,
      if (_maintenanceTime != null) 'maintenanceTime': _maintenanceTime!.code,
      if (_currentHabits.trim().isNotEmpty)
        'currentHabits': _currentHabits.trim(),
      if (shouldSyncConstraints) 'constraints': _constraints.toList(),
    };

    var attemptedCount = 0;
    var succeededCount = 0;
    var styleSucceeded = false;
    var settingsSucceeded = false;

    if (stylePatch.isNotEmpty) {
      attemptedCount++;
      final payload = <String, dynamic>{
        ...stylePatch,
        if (currentExpectedVersion != null)
          'expectedVersion': currentExpectedVersion,
      };
      var styleUpdated = await _profileRepository.updateStyleAttributes(
        payload,
      );
      if (isStaleContext()) return;
      if (styleUpdated == null) {
        final refreshed = await _profileRepository.fetchProfile(
          forceRefresh: true,
        );
        if (isStaleContext()) return;
        final refreshedVersion = _validProfileVersion(refreshed);
        if (refreshedVersion != null &&
            refreshedVersion != currentExpectedVersion) {
          _profileVersion = refreshedVersion;
          currentExpectedVersion = refreshedVersion;
          payload['expectedVersion'] = refreshedVersion;
          styleUpdated = await _profileRepository.updateStyleAttributes(
            payload,
          );
          if (isStaleContext()) return;
        }
      }
      if (styleUpdated != null) {
        styleSucceeded = true;
        succeededCount++;
        final updatedVersion = _validProfileVersion(styleUpdated);
        if (updatedVersion != null) {
          _profileVersion = updatedVersion;
          currentExpectedVersion = updatedVersion;
        }
      }
    }

    attemptedCount++;
    final settingsPayload = <String, dynamic>{
      'beardAdvisor': beardAdvisorSettings,
      if (currentExpectedVersion != null)
        'expectedVersion': currentExpectedVersion,
    };
    var settingsUpdated = await _profileRepository.updateSettings(
      settingsPayload,
    );
    if (isStaleContext()) return;
    if (settingsUpdated == null && currentExpectedVersion != null) {
      final refreshed = await _profileRepository.fetchProfile(
        forceRefresh: true,
      );
      if (isStaleContext()) return;
      final refreshedVersion = _validProfileVersion(refreshed);
      if (refreshedVersion != null &&
          refreshedVersion != currentExpectedVersion) {
        _profileVersion = refreshedVersion;
        currentExpectedVersion = refreshedVersion;
        settingsPayload['expectedVersion'] = refreshedVersion;
        settingsUpdated = await _profileRepository.updateSettings(
          settingsPayload,
        );
        if (isStaleContext()) return;
      }
    }
    if (settingsUpdated != null) {
      settingsSucceeded = true;
      succeededCount++;
      final updatedVersion = _validProfileVersion(settingsUpdated);
      if (updatedVersion != null) {
        _profileVersion = updatedVersion;
        currentExpectedVersion = updatedVersion;
      }
      _hadSavedBeardConstraints = _constraints.isNotEmpty;
    }

    if (styleSucceeded) {
      if (_currentLength != null &&
          _currentLength != BeardCurrentLength.notSure) {
        _knownFromProfile.add('length');
      }
      if (_coverage != null && _coverage != BeardCoverageOption.notSure) {
        _knownFromProfile.add('coverage');
      }
      if (_growthDirection != null &&
          _growthDirection != BeardGrowthDirectionOption.notSure) {
        _knownFromProfile.add('growthDirection');
      }
    }
    if (settingsSucceeded) {
      _knownFromProfile.add('goal');
      if (_appearanceStyle != null) _knownFromProfile.add('appearanceStyle');
      if (_maintenanceTime != null) _knownFromProfile.add('maintenanceTime');
      if (_constraints.isNotEmpty) {
        _knownFromProfile.add('constraints');
      } else {
        _knownFromProfile.remove('constraints');
      }
    }

    if (succeededCount == attemptedCount) {
      _profileSyncStatus = BeardProfileSyncStatus.synced;
      _profileSyncMessage = 'Beard details saved to your profile.';
    } else if (succeededCount > 0) {
      _profileSyncStatus = BeardProfileSyncStatus.partial;
      _profileSyncMessage =
          'Some beard details were saved to your profile, while others could not be synced (kept for this session).';
    } else {
      _profileSyncStatus = BeardProfileSyncStatus.failed;
      _profileSyncMessage =
          'Saved for this session only (remote profile sync unavailable).';
    }
    _safeNotify();
  }

  // ── Refinement & Alternatives ──
  bool applyRefinement(BeardRefinement refinement) {
    final current = _result;
    final currentDirection = current?.currentDirection;
    if (current == null || currentDirection == null) return false;
    final conflict = BeardAdvisorEngine.detectConflict(
      requested: refinement,
      constraints: _constraints,
    );
    if (conflict != null) {
      _activeConflict = conflict;
      _safeNotify();
      return false;
    }
    _activeConflict = null;
    final updatedPrimary = BeardAdvisorEngine.applyRefinement(
      option: currentDirection,
      refinement: refinement,
      goal: _goal,
      coverage: _coverage,
      growthDirection: _growthDirection,
      appearanceStyle: _appearanceStyle,
      maintenanceTime: _maintenanceTime,
      constraints: _constraints,
      unknownInfo: current.unknownInfo,
      groomingSensitivities: groomingSensitivityContext,
    );
    _result = BeardDirectionResult(
      currentDirection: updatedPrimary,
      alternatives: current.alternatives,
      knownInfo: current.knownInfo,
      userProvidedInfo: current.userProvidedInfo,
      unknownInfo: current.unknownInfo,
      limitationNote: current.limitationNote,
      hasEligibleRecommendation: current.hasEligibleRecommendation,
    );
    _invalidateSaved();
    return true;
  }

  void relaxConstraint(String constraintLabel) {
    _constraints.remove(constraintLabel);
    _activeConflict = null;
    _safeNotify();
  }

  void useDirection(BeardDirectionOption chosen) {
    final current = _result;
    final currentDirection = current?.currentDirection;
    if (current == null || currentDirection == null) return;
    if (chosen.entry.id == currentDirection.entry.id) return;

    final updatedAlternatives = <BeardDirectionOption>[
      currentDirection,
      for (final alt in current.alternatives)
        if (alt.entry.id != chosen.entry.id) alt,
    ];

    _result = BeardDirectionResult(
      currentDirection: chosen,
      alternatives: updatedAlternatives,
      knownInfo: current.knownInfo,
      userProvidedInfo: current.userProvidedInfo,
      unknownInfo: current.unknownInfo,
      limitationNote: current.limitationNote,
      hasEligibleRecommendation: current.hasEligibleRecommendation,
    );
    _invalidateSaved();
  }

  BeardBarberGuideData? buildBarberGuide() {
    final currentDirection = _result?.currentDirection;
    if (currentDirection == null) return null;
    return BeardAdvisorEngine.buildBarberGuide(
      direction: currentDirection,
      currentLength: _currentLength,
      coverage: _coverage,
      growthDirection: _growthDirection,
      constraints: _constraints,
      customNotes: _customNotes,
    );
  }

  /// Saves the selected beard direction / barber guide to Saved Looks
  /// (`sourceContext: 'grooming'`, `advisorKind: 'beard'`).
  Future<bool> saveCurrentDirection({bool fromBarberGuide = false}) async {
    if (_isSaving) return false;
    final current = _result;
    final option = current?.currentDirection;
    if (current == null || option == null) return false;

    _isSaving = true;
    _saveStatusMessage = null;
    _safeNotify();

    try {
      if (!AuthSession.isAuthenticated || isGuestUser) {
        if (fromBarberGuide) {
          _barberGuideSaved = true;
        } else {
          _directionSaved = true;
        }
        _saveStatusMessage =
            'Saved for this session. Sign in to save to your account.';
        return false;
      }

      final guide = buildBarberGuide();
      final snapshot = <String, dynamic>{
        'advisorKind': 'beard',
        'id': option.entry.id,
        'name': option.entry.name,
        'description': option.entry.tagline,
        'reasons': option.whySuitable,
        'maintenance': option.entry.maintenanceCadence,
        'beardAdvisorSnapshot': {
          'styleId': option.entry.id,
          'assetPath': option.entry.assetPath,
          if (option.entry.sideAssetPath != null)
            'sideAssetPath': option.entry.sideAssetPath,
          'overallAppearance': option.entry.overallAppearance,
          'tradeOffs': option.tradeOffs,
          'maintenanceRequirements': option.maintenanceRequirements,
          'refinement': {
            'length': option.refinement.length.label,
            'cheekLine': option.refinement.cheekLine.label,
            'neckline': option.refinement.neckline.label,
            'sideburnTransition': option.refinement.sideburnTransition.label,
            'finish': option.refinement.finish.label,
          },
          if (guide != null)
            'barberGuide': {
              'practicalInstructions': guide.practicalInstructions,
              'whatToPreserve': guide.whatToPreserve,
              'whatToChange': guide.whatToChange,
              'maintenanceSchedule': guide.maintenanceSchedule,
              'confirmWithBarber': guide.confirmWithBarber,
            },
          'savedFrom': fromBarberGuide ? 'barber_guide' : 'direction',
        },
      };

      final signature = jsonEncode({'title': option.entry.name, 's': snapshot});
      final existing = _inFlightSaves[signature];
      if (existing != null) {
        return await existing;
      }

      final idempotencyKey = _pendingSaveIdempotencyKeys.putIfAbsent(
        signature,
        () =>
            'beard-${DateTime.now().microsecondsSinceEpoch}-${_random.nextInt(0xffffffff)}',
      );

      final future = _savedLooksClient.saveAdvisorLook(
        lookId: null,
        title: option.entry.name,
        sourceContext: 'grooming',
        snapshot: snapshot,
        idempotencyKey: idempotencyKey,
      );
      _inFlightSaves[signature] = future;

      final savedRemotely = await future;
      _inFlightSaves.remove(signature);

      if (savedRemotely) {
        _pendingSaveIdempotencyKeys.remove(signature);
        if (fromBarberGuide) {
          _barberGuideSaved = true;
        } else {
          _directionSaved = true;
        }
        _saveStatusMessage = fromBarberGuide
            ? 'Beard barber guide saved to your account.'
            : 'Beard style saved to your account.';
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
