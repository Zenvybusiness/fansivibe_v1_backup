import 'package:flutter/foundation.dart';

import 'package:fansivibe/features/hairstyle/data/hairstyle_mock_data.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_engine.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/advisor_context/grooming_sensitivity_context.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

/// Coordinates state, profile reuse, refinements, comparison, and persistence
/// across the complete Hairstyle Advisor journey.
class HairstyleAdvisorController extends ChangeNotifier {
  HairstyleAdvisorController({
    this.onboardingJourneyId,
    UserProfileRepository? profileRepository,
    HairstyleService? hairstyleService,
  }) : _profileRepository = profileRepository ?? UserProfileRepositoryImpl(),
       _hairstyleService = hairstyleService ?? HairstyleService(),
       _boundAuthVersion = AuthSession.authVersion.value,
       _boundToken = AuthSession.token {
    AuthSession.authVersion.addListener(_handleAuthChanged);
  }

  final UserProfileRepository _profileRepository;
  final String? onboardingJourneyId;
  final HairstyleService _hairstyleService;

  int _boundAuthVersion;
  String? _boundToken;
  bool _disposed = false;

  // ── Journey inputs (preserved across back navigation) ──
  HairstyleIntention _intention = HairstyleIntention.findWhatSuitsMe;
  HairstyleIntention get intention => _intention;

  final Map<HairPhotoAngle, HairPhotoAttachment> _photos = {};
  Map<HairPhotoAngle, HairPhotoAttachment> get photos =>
      Map.unmodifiable(_photos);

  HairTextureOption? _texture;
  HairTextureOption? get texture => _texture;

  HairLengthOption? _currentLength;
  HairLengthOption? get currentLength => _currentLength;

  StylingPreferenceOption? _stylingPreference;
  StylingPreferenceOption? get stylingPreference => _stylingPreference;

  final Set<String> _preservedOrAvoided = {};
  Set<String> get preservedOrAvoided => Set.unmodifiable(_preservedOrAvoided);

  String _customNotes = '';
  String get customNotes => _customNotes;

  bool _rememberDetails = true;
  bool get rememberDetails => _rememberDetails;

  // ── Profile hydration metadata ──
  bool _isLoadingProfile = false;
  bool get isLoadingProfile => _isLoadingProfile;
  bool _profileHydrated = false;
  int? _profileVersion;
  bool _hadSavedHairPreferences = false;
  Map<String, dynamic> _existingHairstyleAdvisorSettings = const {};
  final Set<String> _knownFromProfile = {};
  Set<String> get knownFromProfile => Set.unmodifiable(_knownFromProfile);
  String? _profileFaceShape;
  GroomingSensitivityContext? _groomingSensitivityContext;
  GroomingSensitivityContext? _localSensitivityOverride;
  bool _hasLocalSensitivityOverride = false;
  GroomingSensitivityContext? get groomingSensitivityContext =>
      _hasLocalSensitivityOverride
      ? _localSensitivityOverride
      : _groomingSensitivityContext;
  bool get hasLocalSensitivityOverride => _hasLocalSensitivityOverride;

  // ── Recommendation & refinement state ──
  HairstyleDirectionResult? _result;
  HairstyleDirectionResult? get result => _result;

  HairstyleDirectionOption? _selectedAlternativeForCompare;
  HairstyleDirectionOption? get selectedAlternativeForCompare =>
      _selectedAlternativeForCompare;

  RefinementConflict? _activeConflict;
  RefinementConflict? get activeConflict => _activeConflict;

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
  ProfileSyncStatus _profileSyncStatus = ProfileSyncStatus.idle;
  ProfileSyncStatus get profileSyncStatus => _profileSyncStatus;

  bool get hasRequiredFrontPhoto => _photos.containsKey(HairPhotoAngle.front);

  bool get canShowDirection =>
      _texture != null && _currentLength != null && _stylingPreference != null;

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
    _intention = HairstyleIntention.findWhatSuitsMe;
    _photos.clear();
    _texture = null;
    _currentLength = null;
    _stylingPreference = null;
    _preservedOrAvoided.clear();
    _customNotes = '';
    _rememberDetails = true;
    _profileHydrated = false;
    _profileVersion = null;
    _hadSavedHairPreferences = false;
    _existingHairstyleAdvisorSettings = const {};
    _knownFromProfile.clear();
    _profileFaceShape = null;
    _groomingSensitivityContext = null;
    _localSensitivityOverride = null;
    _hasLocalSensitivityOverride = false;
    _result = null;
    _selectedAlternativeForCompare = null;
    _activeConflict = null;
    _directionSaved = false;
    _barberGuideSaved = false;
    _saveStatusMessage = null;
    _profileSyncMessage = null;
    _profileSyncStatus = ProfileSyncStatus.idle;
    _profileRepository.clearCache();
    _safeNotify();
  }

  /// Inspects the authenticated user's existing profile and preselects any
  /// current hair attributes without overwriting unsaved user edits.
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
    _groomingSensitivityContext =
        GroomingSensitivityContext.fromProfileSettings(profile.settings);
    final style = profile.styleProfile;
    if (style.faceShape != null &&
        style.faceShape!.trim().isNotEmpty &&
        style.faceShape!.toLowerCase() != 'unknown') {
      _profileFaceShape = style.faceShape!.trim();
    }

    if (_texture == null) {
      final parsedTexture = HairTextureOption.fromProfileValue(style.hairType);
      if (parsedTexture != null) {
        _texture = parsedTexture;
        _knownFromProfile.add('texture');
      }
    }

    if (_currentLength == null) {
      final rawLength = style.appearanceValue('hairLengthCategory') as String?;
      final parsedLength = HairLengthOption.fromProfileValue(rawLength);
      if (parsedLength != null) {
        _currentLength = parsedLength;
        _knownFromProfile.add('length');
      }
    }

    final savedHairstyle = profile.settings['hairstyleAdvisor'];
    if (savedHairstyle is Map) {
      _existingHairstyleAdvisorSettings = Map<String, dynamic>.from(
        savedHairstyle,
      );
    }

    if (_stylingPreference == null) {
      final rawEffort = savedHairstyle is Map
          ? savedHairstyle['hairStylingEffort'] as String?
          : null;
      final parsedEffort = StylingPreferenceOption.fromHairStylingEffort(
        rawEffort,
      );
      if (parsedEffort != null) {
        _stylingPreference = parsedEffort;
        _knownFromProfile.add('styling');
      } else {
        final rawMaint =
            profile.preferences['maintenancePreference'] as String? ??
            profile.preferences['maintenance_preference'] as String?;
        final legacyHint =
            StylingPreferenceOption.fromLegacyMaintenancePreference(rawMaint);
        if (legacyHint != null) {
          _stylingPreference = legacyHint;
        }
      }
    }

    if (_preservedOrAvoided.isEmpty) {
      final savedHairPrefs =
          profile.settings['hairPreferences'] ??
          profile.preferences['hairPreferences'];
      if (savedHairPrefs is List) {
        for (final item in savedHairPrefs.whereType<String>()) {
          if (HairPreservationOptions.all.contains(item)) {
            _preservedOrAvoided.add(item);
          }
        }
        if (_preservedOrAvoided.isNotEmpty) {
          _hadSavedHairPreferences = true;
          _knownFromProfile.add('preferences');
        }
      }
    }
  }

  // ── Photo mutations (Screen 3) ──
  void setPhoto(HairPhotoAngle angle, Uint8List bytes, String filename) {
    _photos[angle] = HairPhotoAttachment(
      angle: angle,
      bytes: bytes,
      filename: filename,
      attachedAt: DateTime.now(),
    );
    _safeNotify();
  }

  void removePhoto(HairPhotoAngle angle) {
    _photos.remove(angle);
    _safeNotify();
  }

  // ── Intention & Form mutations (Screen 2 & 4) ──
  void selectIntention(HairstyleIntention option) {
    if (_intention == option) return;
    _intention = option;
    _directionSaved = false;
    _barberGuideSaved = false;
    _safeNotify();
  }

  void selectTexture(HairTextureOption option) {
    if (_texture == option) return;
    _texture = option;
    _knownFromProfile.remove('texture');
    _directionSaved = false;
    _barberGuideSaved = false;
    _safeNotify();
  }

  void selectLength(HairLengthOption option) {
    if (_currentLength == option) return;
    _currentLength = option;
    _knownFromProfile.remove('length');
    _directionSaved = false;
    _barberGuideSaved = false;
    _safeNotify();
  }

  void selectStylingPreference(StylingPreferenceOption option) {
    if (_stylingPreference == option) return;
    _stylingPreference = option;
    _knownFromProfile.remove('styling');
    _directionSaved = false;
    _barberGuideSaved = false;
    _safeNotify();
  }

  void togglePreservedPreference(String label) {
    if (_preservedOrAvoided.contains(label)) {
      _preservedOrAvoided.remove(label);
    } else {
      _preservedOrAvoided.add(label);
    }
    _knownFromProfile.remove('preferences');
    _activeConflict = null;
    _directionSaved = false;
    _barberGuideSaved = false;
    _safeNotify();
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
    _directionSaved = false;
    _barberGuideSaved = false;
    _safeNotify();
  }

  /// Clears any session-only sensitivity override, restoring profile-derived
  /// Grooming sensitivity context if present.
  void clearLocalSensitivityOverride() {
    _localSensitivityOverride = null;
    _hasLocalSensitivityOverride = false;
    _directionSaved = false;
    _barberGuideSaved = false;
    _safeNotify();
  }

  /// Generates/updates the personalized recommendation and optionally persists
  /// confirmed hair details to the authenticated user's profile.
  Future<HairstyleDirectionResult> generateDirection() async {
    _handleAuthChanged();
    final generated = HairstyleAdvisorEngine.recommend(
      texture: _texture,
      currentLength: _currentLength,
      stylingPreference: _stylingPreference,
      preservedOrAvoided: _preservedOrAvoided,
      intention: _intention,
      customNotes: _customNotes,
      authorizedFaceShape: _profileFaceShape,
      photoCount: _photos.length,
      knownFromProfile: _knownFromProfile,
      groomingSensitivities: groomingSensitivityContext,
    );
    _result = generated;
    _selectedAlternativeForCompare = generated.alternatives.isNotEmpty
        ? generated.alternatives.first
        : null;
    _activeConflict = null;
    _directionSaved = false;
    _barberGuideSaved = false;
    _saveStatusMessage = null;
    _safeNotify();

    if (_rememberDetails) {
      await _persistHairProfileIfAuthorized();
    } else {
      _profileSyncStatus = ProfileSyncStatus.sessionOnly;
      _profileSyncMessage =
          'Details used for this session only (not saved to profile).';
      _safeNotify();
    }
    return generated;
  }

  Future<void> _persistHairProfileIfAuthorized() async {
    if (!AuthSession.isAuthenticated || isGuestUser) {
      _profileSyncStatus = ProfileSyncStatus.sessionOnly;
      _profileSyncMessage =
          'Session-only: sign in to save your hair details to your profile.';
      _safeNotify();
      return;
    }

    var currentExpectedVersion =
        _profileVersion ?? _profileRepository.cachedProfile?.version;

    // Never overwrite existing profile attributes with empty/not-sure values.
    final stylePatch = <String, dynamic>{
      if (_texture != null && _texture != HairTextureOption.notSure)
        'hairType': _texture!.code,
      if (_currentLength != null && _currentLength != HairLengthOption.notSure)
        'hairLengthCategory': _currentLength!.code,
    };
    if (stylePatch.isNotEmpty && currentExpectedVersion != null) {
      stylePatch['expectedVersion'] = currentExpectedVersion;
    }

    final shouldSyncHairPrefs =
        _preservedOrAvoided.isNotEmpty || _hadSavedHairPreferences;

    final cachedAdvisorSettings =
        _profileRepository.cachedProfile?.settings['hairstyleAdvisor'];
    final existingAdvisorSettings = <String, dynamic>{
      if (cachedAdvisorSettings is Map)
        ...Map<String, dynamic>.from(cachedAdvisorSettings)
      else
        ..._existingHairstyleAdvisorSettings,
    };

    final settingsPatch = <String, dynamic>{
      if (_stylingPreference != null)
        'hairstyleAdvisor': <String, dynamic>{
          ...existingAdvisorSettings,
          'hairStylingEffort': _stylingPreference!.code,
        },
      if (shouldSyncHairPrefs) 'hairPreferences': _preservedOrAvoided.toList(),
    };

    if (stylePatch.isEmpty && settingsPatch.isEmpty) {
      _profileSyncStatus = ProfileSyncStatus.noUpdates;
      _profileSyncMessage = 'No confirmed profile updates to sync.';
      _safeNotify();
      return;
    }

    var attemptedCount = 0;
    var succeededCount = 0;
    var styleSucceeded = false;
    var settingsSucceeded = false;

    if (stylePatch.isNotEmpty) {
      attemptedCount++;
      var styleUpdated = await _profileRepository.updateStyleAttributes(
        stylePatch,
      );
      if (styleUpdated == null &&
          stylePatch.containsKey('hairLengthCategory') &&
          !_disposed) {
        final refreshed = await _profileRepository.fetchProfile(
          forceRefresh: true,
        );
        if (refreshed != null && refreshed.version != currentExpectedVersion) {
          _profileVersion = refreshed.version;
          currentExpectedVersion = refreshed.version;
          stylePatch['expectedVersion'] = refreshed.version;
          styleUpdated = await _profileRepository.updateStyleAttributes(
            stylePatch,
          );
        }
      }
      if (styleUpdated != null) {
        styleSucceeded = true;
        succeededCount++;
        _profileVersion = styleUpdated.version;
        currentExpectedVersion = styleUpdated.version;
      }
    }

    if (settingsPatch.isNotEmpty) {
      attemptedCount++;
      final settingsPayload = <String, dynamic>{
        ...settingsPatch,
        if (currentExpectedVersion != null)
          'expectedVersion': currentExpectedVersion,
      };
      var settingsUpdated = await _profileRepository.updateSettings(
        settingsPayload,
      );
      if (settingsUpdated == null &&
          currentExpectedVersion != null &&
          !_disposed) {
        final refreshed = await _profileRepository.fetchProfile(
          forceRefresh: true,
        );
        if (refreshed != null && refreshed.version != currentExpectedVersion) {
          _profileVersion = refreshed.version;
          currentExpectedVersion = refreshed.version;
          settingsPayload['expectedVersion'] = refreshed.version;
          settingsUpdated = await _profileRepository.updateSettings(
            settingsPayload,
          );
        }
      }
      if (settingsUpdated != null) {
        settingsSucceeded = true;
        succeededCount++;
        _profileVersion = settingsUpdated.version;
        currentExpectedVersion = settingsUpdated.version;
        final updatedAdvisor = settingsUpdated.settings['hairstyleAdvisor'];
        if (updatedAdvisor is Map) {
          _existingHairstyleAdvisorSettings = Map<String, dynamic>.from(
            updatedAdvisor,
          );
        } else if (settingsPatch['hairstyleAdvisor'] is Map) {
          _existingHairstyleAdvisorSettings = Map<String, dynamic>.from(
            settingsPatch['hairstyleAdvisor'] as Map,
          );
        }
        _hadSavedHairPreferences = _preservedOrAvoided.isNotEmpty;
      }
    }

    // Only confirm fields in _knownFromProfile when their own persistence succeeded.
    if (styleSucceeded) {
      if (_texture != null && _texture != HairTextureOption.notSure) {
        _knownFromProfile.add('texture');
      }
      if (_currentLength != null &&
          _currentLength != HairLengthOption.notSure) {
        _knownFromProfile.add('length');
      }
    }
    if (settingsSucceeded) {
      if (_stylingPreference != null) {
        _knownFromProfile.add('styling');
      }
      if (_preservedOrAvoided.isNotEmpty) {
        _knownFromProfile.add('preferences');
      } else {
        _knownFromProfile.remove('preferences');
      }
    }

    if (succeededCount == attemptedCount) {
      _profileSyncStatus = ProfileSyncStatus.synced;
      _profileSyncMessage = 'Hair details saved to your profile.';
    } else if (succeededCount > 0) {
      _profileSyncStatus = ProfileSyncStatus.partial;
      _profileSyncMessage =
          'Some hair details were saved to your profile, but others could not be synced (kept for this session).';
    } else {
      _profileSyncStatus = ProfileSyncStatus.failed;
      _profileSyncMessage =
          'Saved for this session only (remote profile sync unavailable).';
    }
    _safeNotify();
  }

  // ── Refinement (Screen 6) ──
  RefinementConflict? checkRefinementConflict(HairstyleRefinement candidate) {
    final conflict = HairstyleAdvisorEngine.detectConflict(
      requested: candidate,
      preservedOrAvoided: _preservedOrAvoided,
    );
    _activeConflict = conflict;
    _safeNotify();
    return conflict;
  }

  void relaxConstraint(String preferenceLabel) {
    _preservedOrAvoided.remove(preferenceLabel);
    _activeConflict = null;
    _safeNotify();
  }

  /// Applies [refinement] to the current direction if no protected preference
  /// conflict exists. Returns `true` when applied.
  bool applyRefinement(HairstyleRefinement refinement) {
    final current = _result;
    final currentDirection = current?.currentDirection;
    if (current == null || currentDirection == null) return false;
    final conflict = HairstyleAdvisorEngine.detectConflict(
      requested: refinement,
      preservedOrAvoided: _preservedOrAvoided,
    );
    if (conflict != null) {
      _activeConflict = conflict;
      _safeNotify();
      return false;
    }
    _activeConflict = null;
    final updatedPrimary = HairstyleAdvisorEngine.applyRefinement(
      option: currentDirection,
      refinement: refinement,
      preservedOrAvoided: _preservedOrAvoided,
      texture: _texture,
      stylingPreference: _stylingPreference,
      intention: _intention,
      customNotes: _customNotes,
      authorizedFaceShape: _profileFaceShape,
      groomingSensitivities: groomingSensitivityContext,
    );
    _result = HairstyleDirectionResult(
      currentDirection: updatedPrimary,
      alternatives: current.alternatives,
      knownInfo: current.knownInfo,
      userProvidedInfo: current.userProvidedInfo,
      assumptions: current.assumptions,
      unknownInfo: current.unknownInfo,
      limitationNote: current.limitationNote,
    );
    _directionSaved = false;
    _barberGuideSaved = false;
    _safeNotify();
    return true;
  }

  // ── Alternatives & Comparison (Screens 7 & 9) ──
  void selectAlternativeForComparison(HairstyleDirectionOption alternative) {
    _selectedAlternativeForCompare = alternative;
    _safeNotify();
  }

  /// Promotes [chosen] to `currentDirection` while keeping the previous
  /// `currentDirection` available in `alternatives`.
  void useDirection(HairstyleDirectionOption chosen) {
    final current = _result;
    final currentDirection = current?.currentDirection;
    if (current == null || currentDirection == null) return;
    if (chosen.entry.id == currentDirection.entry.id) return;

    final updatedAlternatives = <HairstyleDirectionOption>[
      currentDirection,
      for (final alt in current.alternatives)
        if (alt.entry.id != chosen.entry.id) alt,
    ];

    _result = HairstyleDirectionResult(
      currentDirection: chosen,
      alternatives: updatedAlternatives,
      knownInfo: current.knownInfo,
      userProvidedInfo: current.userProvidedInfo,
      assumptions: current.assumptions,
      unknownInfo: current.unknownInfo,
      limitationNote: current.limitationNote,
    );
    _selectedAlternativeForCompare = updatedAlternatives.isNotEmpty
        ? updatedAlternatives.first
        : null;
    _directionSaved = false;
    _barberGuideSaved = false;
    _safeNotify();
  }

  // ── Barber Guide (Screen 8) ──
  BarberGuideData? buildBarberGuide() {
    final current = _result;
    final currentDirection = current?.currentDirection;
    if (current == null || currentDirection == null) return null;
    return HairstyleAdvisorEngine.buildBarberGuide(
      direction: currentDirection,
      texture: _texture,
      currentLength: _currentLength,
      stylingPreference: _stylingPreference,
      preservedOrAvoided: _preservedOrAvoided,
      customNotes: _customNotes,
      groomingSensitivities: groomingSensitivityContext,
    );
  }

  /// Persists the selected direction (or barber guide) via `POST /v1/looks/saved`
  /// when authenticated, or discloses session-only state for guests/offline.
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
      final rec = HairstyleRecommendation(
        id: option.entry.id,
        name: option.entry.name,
        description: option.entry.tagline,
        matchScore: 0,
        reasons: option.whyThisDirection,
        stylingTips: option.entry.stylingTips,
        maintenance: option.entry.maintenance,
        bestFor: option.entry.bestFor,
        advisorSnapshot: {
          'overallAppearance': option.entry.overallAppearance,
          'tradeOffs': option.tradeOffs,
          'refinement': {
            'topLength': option.refinement.topLength.code,
            'topLengthLabel': option.refinement.topLength.label,
            'sideTransition': option.refinement.sideTransition.code,
            'sideTransitionLabel': option.refinement.sideTransition.label,
            'neckline': option.refinement.neckline.code,
            'necklineLabel': option.refinement.neckline.label,
            'finish': option.refinement.finish.code,
            'finishLabel': option.refinement.finish.label,
          },
          if (guide != null)
            'barberGuide': {
              'instructions': guide.instructions,
              'hairCharacteristics': guide.hairCharacteristics,
              'preservedPreferences': guide.preservedPreferences,
              'maintenanceGuidance': guide.maintenanceGuidance,
              'stylingRoutine': guide.stylingRoutine,
              'confirmWithBarber': guide.confirmWithBarber,
            },
          'savedFrom': fromBarberGuide ? 'barber_guide' : 'direction',
          'haircutCompleted': false,
        },
      );

      final savedRemotely = await _hairstyleService.saveLook(
        recommendation: rec,
        title: option.entry.name,
        resolveLookIdFromRecommendation: false,
      );

      if (savedRemotely) {
        if (fromBarberGuide) {
          _barberGuideSaved = true;
        } else {
          _directionSaved = true;
        }
        _saveStatusMessage = fromBarberGuide
            ? 'Barber guide saved to your account (haircut not yet marked completed).'
            : 'Hairstyle direction saved to your account.';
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
    _hairstyleService.dispose();
    super.dispose();
  }
}
