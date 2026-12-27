import 'profile_attribute_options.dart';
import 'current_appearance_editor.dart';
import 'skin_body_editor.dart';
import 'practical_constraints_editor.dart';
import 'structured_goals_editor.dart';
import 'preference_suggestions_section.dart';
import 'learning_controls_section.dart';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:fansivibe/features/assistant/data/assistant_client.dart';
import 'package:fansivibe/features/assistant/data/models.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/profile_mocks.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/user_session.dart';

/// UI label → backend occasion code (P1-2).
///
/// Exact matches against the frozen knowledge occasion vocabulary only
/// (`casual`/`formal`/`business`/`date`/`party`/`travel`/`workout`/`other`/
/// `office` — the codes R36 appends and generation consumes). Labels with
/// no counterpart (`Smart Casual`, `Streetwear`) have no entry: no code is
/// invented for them and they stay local-only (truthfully reported).
const Map<String, String> occasionLabelToCode = {
  'Casual': 'casual',
  'Business': 'business',
  'Formal': 'formal',
};

/// Backend occasion code → UI label (P2-6).
const Map<String, String> occasionCodeToLabel = {
  'casual': 'Casual',
  'business': 'Business',
  'formal': 'Formal',
};

class PreferencesScreen extends StatefulWidget {
  const PreferencesScreen({
    super.key,
    this.preferencesClient,
    this.userProfileRepository,
  });

  /// Injectable for tests; when null the screen owns its own client.
  final AssistantClient? preferencesClient;
  final UserProfileRepository? userProfileRepository;

  @override
  State<PreferencesScreen> createState() => _PreferencesScreenState();
}

class _PreferencesScreenState extends State<PreferencesScreen> {
  late LearningService _learningService;
  late final AssistantClient _client;
  late final UserProfileRepository _userProfileRepo;
  GlobalKey<FormState> _detailsFormKey = GlobalKey<FormState>();
  Map<String, dynamic> _savedDetails = {};
  int _detailsRevision = 0;
  String _savedBudgetText = '';
  bool _hasPracticalConstraints = false;
  final TextEditingController _goalsController = TextEditingController();
  final TextEditingController _dislikesController = TextEditingController();
  final TextEditingController _budgetController = TextEditingController();
  List<PreferenceOption> _preferences = [];
  String? _selectedOccasion;
  String? _selectedArchetype;
  String? _faceShape;
  String? _skinTone;
  String? _bodyType;
  String? _hairType;
  String? _hairDensity;
  String? _maintenancePreference;
  String? _statusMessage;
  bool _syncing = false;
  bool _isError = false;
  bool _openingAppearance = false;
  bool _versionConflict = false;
  bool _profileLoading = false;
  Map<String, Map<String, String>> _stylePreferenceOptions = {};
  Map<String, List<String>> _stylePreferences = {};
  Map<String, List<String>> _savedStylePreferences = {};
  String? _stylePreferenceNotice;
  Map<String, Map<String, String>> _lifestyleOptions = {};
  String? _lifestyleRoutine;
  Map<String, List<String>> _lifestyle = {};
  Map<String, List<String>> _savedLifestyle = {};
  String? _savedLifestyleRoutine;
  String _savedLifestyleNote = '';
  String _savedCulturalRequirements = '';
  final TextEditingController _lifestyleNoteController =
      TextEditingController();
  final TextEditingController _culturalRequirementsController =
      TextEditingController();

  static const List<String> _stylePreferenceFields = [
    'preferredAesthetics',
    'dislikedAesthetics',
    'neverRecommendAesthetics',
    'preferredColors',
    'dislikedColors',
    'excludedColors',
    'preferredMaterials',
    'excludedMaterials',
    'preferredPatterns',
    'dislikedPatterns',
    'preferredGarmentCategories',
    'excludedGarmentCategories',
  ];

  static const Map<String, String> _stylePreferenceOpposites = {
    'preferredAesthetics': 'dislikedAesthetics',
    'dislikedAesthetics': 'preferredAesthetics',
    'neverRecommendAesthetics': 'preferredAesthetics',
    'preferredColors': 'dislikedColors',
    'dislikedColors': 'preferredColors',
    'preferredMaterials': 'excludedMaterials',
    'excludedMaterials': 'preferredMaterials',
    'preferredPatterns': 'dislikedPatterns',
    'dislikedPatterns': 'preferredPatterns',
    'preferredGarmentCategories': 'excludedGarmentCategories',
    'excludedGarmentCategories': 'preferredGarmentCategories',
  };

  static const Map<String, String> _stylePreferenceLabels = {
    'preferredAesthetics': 'Preferred aesthetics',
    'dislikedAesthetics': 'Disliked aesthetics',
    'neverRecommendAesthetics': 'Never recommend aesthetics',
    'preferredColors': 'Preferred colors',
    'dislikedColors': 'Disliked colors',
    'excludedColors': 'Never recommend colors',
    'preferredMaterials': 'Preferred materials',
    'excludedMaterials': 'Excluded materials',
    'preferredPatterns': 'Preferred patterns',
    'dislikedPatterns': 'Disliked patterns',
    'preferredGarmentCategories': 'Preferred garment categories',
    'excludedGarmentCategories': 'Excluded garment categories',
  };

  static const Map<String, String> _stylePreferenceHints = {
    'preferredAesthetics': 'Styles you want to see more of.',
    'dislikedAesthetics': 'Styles you avoid, without making them off-limits.',
    'neverRecommendAesthetics':
        'Permanently exclude these styles from recommendations. Owned wardrobe items are never hidden or deleted.',
    'preferredColors': 'Colors you enjoy wearing.',
    'dislikedColors': 'Colors you would rather avoid.',
    'excludedColors': 'Colors that are off-limits for recommendations.',
    'preferredMaterials': 'Materials you prefer.',
    'excludedMaterials': 'Materials that are off-limits for you.',
    'preferredPatterns': 'Patterns you enjoy wearing.',
    'dislikedPatterns': 'Patterns you would rather avoid.',
    'preferredGarmentCategories': 'Garment categories you prefer.',
    'excludedGarmentCategories': 'Garment categories that are off-limits for you.',
  };

  static const List<String> _lifestyleCollectionFields = [
    'workEnvironment',
    'regularActivities',
    'comfortRequirements',
    'dressRequirements',
    'climateContext',
  ];

  static const Map<String, String> _lifestyleLabels = {
    'workEnvironment': 'Work environment',
    'regularActivities': 'Regular activities',
    'comfortRequirements': 'Comfort requirements',
    'dressRequirements': 'Everyday dress requirements',
    'climateContext': 'Climate context',
  };

  static const Map<String, String> _lifestyleHints = {
    'workEnvironment': 'Where you usually spend your working time.',
    'regularActivities': 'Activities you do regularly, not just today.',
    'comfortRequirements': 'Practical needs you want clothing to meet.',
    'dressRequirements':
        'Recurring requirements, not a specific event dress code.',
    'climateContext':
        'The climate you usually dress for, not today\'s weather.',
  };

  static const List<String> _allOccasions = [
    'Casual',
    'Smart Casual',
    'Business',
    'Formal',
    'Streetwear',
  ];

  static const Map<String, String?> _maintenanceOptions = {
    'Not set': null,
    'Low': 'low',
    'Medium': 'medium',
    'High': 'high',
  };

  @override
  void initState() {
    super.initState();
    _learningService = LearningService.instance;
    _client = widget.preferencesClient ?? AssistantClient();
    _userProfileRepo =
        widget.userProfileRepository ?? UserProfileRepositoryImpl();
    AuthSession.authVersion.addListener(_reloadProfile);
    UserSession.profileVersion.addListener(_onSharedProfileChanged);
    _reloadProfile();
  }

  /// Refresh a clean screen after an authoritative profile or goal write.
  /// Unsaved customer edits are never discarded by this listener.
  void _onSharedProfileChanged() {
    if (!mounted || _syncing) return;
    final hasUnsavedEdits =
        _budgetController.text != _savedBudgetText ||
        _detailChanges().isNotEmpty ||
        _stylePreferenceChanges().isNotEmpty ||
        _lifestyleChanges().isNotEmpty;
    if (hasUnsavedEdits) return;
    _reloadProfile();
  }

  void _reloadProfile() {
    final authVersion = AuthSession.authVersion.value;
    final revision = ++_detailsRevision;
    final profile = _userProfileRepo.cachedProfile;
    final local = !AuthSession.isAuthenticated
        ? LocalStorage.userProfile
        : null;
    setState(() {
      _profileLoading = AuthSession.isAuthenticated;
      _syncing = false;
      _openingAppearance = false;
      _isError = false;
      _versionConflict = false;
      _statusMessage = null;
      _selectedArchetype = _initialArchetype(profile);
      _selectedOccasion = _initialOccasion(profile);
      _preferences = _buildPreferences();
      _hydrateDetails(
        profile ??
            (local == null
                ? null
                : UserProfile(
                    displayName: '',
                    styleProfile: UserStyleProfile.fromJson(local),
                    preferences: Map<String, dynamic>.from(
                      local['profilePreferences'] as Map? ?? const {},
                    ),
                    version: 0,
                  )),
      );
    });
    _learningService.load().then((_) async {
      if (!mounted || revision != _detailsRevision) return;
      if (!AuthSession.isAuthenticated &&
          widget.userProfileRepository == null) {
        return;
      }
      UserProfile? profile;
      try {
        profile = await _userProfileRepo.fetchProfile();
      } catch (_) {
        profile = null;
      }
      if (mounted &&
          authVersion == AuthSession.authVersion.value &&
          revision == _detailsRevision) {
        setState(() => _profileLoading = false);
      }
      if (!mounted ||
          authVersion != AuthSession.authVersion.value ||
          profile == null ||
          revision != _detailsRevision ||
          _syncing ||
          _budgetController.text != _savedBudgetText ||
          _detailChanges().isNotEmpty ||
          _stylePreferenceChanges().isNotEmpty ||
          _lifestyleChanges().isNotEmpty) {
        return;
      }
      setState(() {
        _selectedArchetype = _initialArchetype(profile);
        _selectedOccasion = _initialOccasion(profile);
        _preferences = _buildPreferences();
        _hydrateDetails(profile);
      });
    });
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_reloadProfile);
    UserSession.profileVersion.removeListener(_onSharedProfileChanged);
    _goalsController.dispose();
    _dislikesController.dispose();
    _budgetController.dispose();
    _lifestyleNoteController.dispose();
    _culturalRequirementsController.dispose();
    super.dispose();
  }

  static String _normalizeArchetype(String val) {
    final lower = val.trim().toLowerCase();
    if (lower.contains('minimal')) return 'Minimalist';
    if (lower.contains('classic')) return 'Classic';
    if (lower.contains('street')) return 'Street Style';
    if (lower.contains('bold')) return 'Bold';
    if (lower.contains('trend')) return 'Trendy';
    if (lower.contains('natural')) return 'Natural';
    if (lower.contains('bohem')) return 'Bohemian';
    if (lower.contains('edgy')) return 'Edgy';
    if (lower.contains('athleis') || lower.contains('sport')) {
      return 'Athleisure';
    }
    for (final arch in ProfileAttributeOptions.allArchetypes) {
      if (arch.toLowerCase() == lower) return arch;
    }
    return val;
  }

  static String? _normalizeCode(String? value, Map<String, String?> options) {
    if (value == null || value.trim().isEmpty) return null;
    final lower = value.trim().toLowerCase();
    final canonical = lower == 'rectangle' ? 'rectangular' : lower;
    for (final option in options.values) {
      if (option != null && option.toLowerCase() == canonical) return option;
    }
    return value.trim();
  }

  static Map<String, String?> _optionsWithCurrent(
    Map<String, String?> options,
    String? value,
  ) {
    final result = Map<String, String?>.from(options);
    if (value != null && !options.values.contains(value)) {
      result['$value (existing)'] = value;
    }
    return result;
  }

  void _hydrateDetails(UserProfile? profile) {
    final style = profile?.styleProfile ?? const UserStyleProfile();
    _faceShape = _normalizeCode(
      style.faceShape,
      ProfileAttributeOptions.faceShapeOptions,
    );
    _skinTone = _normalizeCode(
      style.skinTone,
      ProfileAttributeOptions.skinToneOptions,
    );
    _bodyType = _normalizeCode(
      style.bodyType,
      ProfileAttributeOptions.bodyTypeOptions,
    );
    _hairType = _normalizeCode(
      style.hairType,
      ProfileAttributeOptions.hairTypeOptions,
    );
    _hairDensity = _normalizeCode(
      style.hairDensity,
      ProfileAttributeOptions.hairDensityOptions,
    );
    final prefs = profile?.preferences ?? const <String, dynamic>{};
    _maintenancePreference = _normalizeCode(
      prefs['maintenancePreference'] as String? ??
          prefs['maintenance_preference'] as String?,
      _maintenanceOptions,
    );
    _goalsController.text =
        (prefs['appearanceGoals'] ?? prefs['appearance_goals'] ?? '')
            .toString();
    _dislikesController.text = (prefs['dislikes'] ?? '').toString();
    final budget = prefs['maxBudget'] ?? prefs['max_budget'];
    _hasPracticalConstraints =
        profile?.budgetCurrencyOptions.isNotEmpty == true &&
        AuthSession.isAuthenticated &&
        !isGuestUser &&
        _userProfileRepo is UserProfileRepositoryImpl;
    _budgetController.text = budget is num ? budget.toString() : '';
    _stylePreferenceOptions = {
      for (final entry in (profile?.stylePreferenceOptions ?? const {}).entries)
        entry.key: Map<String, String>.from(entry.value),
    };
    final rawStylePreferences = prefs['stylePreferences'];
    _stylePreferences = {
      for (final field in _stylePreferenceFields)
        field: rawStylePreferences is Map && rawStylePreferences[field] is List
            ? (rawStylePreferences[field] as List).whereType<String>().toList(
                growable: true,
              )
            : <String>[],
    };
    _savedStylePreferences = _cloneStylePreferences();
    _stylePreferenceNotice = null;
    _lifestyleOptions = {
      for (final entry in (profile?.lifestyleOptions ?? const {}).entries)
        entry.key: Map<String, String>.from(entry.value),
    };
    final rawLifestyle = prefs['lifestyle'];
    final lifestyle = rawLifestyle is Map
        ? Map<String, dynamic>.from(rawLifestyle)
        : const <String, dynamic>{};
    final routine = lifestyle['dailyRoutine'];
    _lifestyleRoutine = routine is String && routine.isNotEmpty
        ? routine
        : null;
    _lifestyle = {
      for (final field in _lifestyleCollectionFields)
        field: lifestyle[field] is List
            ? (lifestyle[field] as List).whereType<String>().toList(
                growable: true,
              )
            : <String>[],
    };
    _lifestyleNoteController.text = (lifestyle['lifestyleNote'] ?? '')
        .toString();
    _culturalRequirementsController.text =
        (lifestyle['culturalRequirements'] ?? '').toString();
    _savedLifestyle = _cloneLifestyle();
    _savedLifestyleRoutine = _lifestyleRoutine;
    _savedLifestyleNote = _lifestyleNoteController.text.trim();
    _savedCulturalRequirements = _culturalRequirementsController.text.trim();
    _savedBudgetText = _budgetController.text;
    _savedDetails = _detailValues();
    _detailsFormKey = GlobalKey<FormState>();
  }

  Map<String, List<String>> _cloneStylePreferences() => {
    for (final entry in _stylePreferences.entries)
      entry.key: List<String>.from(entry.value),
  };

  Map<String, List<String>> _stylePreferenceChanges() => {
    for (final field in _stylePreferenceFields)
      if (!listEquals(
        _stylePreferences[field] ?? const <String>[],
        _savedStylePreferences[field] ?? const <String>[],
      ))
        field: List<String>.from(_stylePreferences[field] ?? const []),
  };

  void _applySuggestionReview(UserProfile profile) {
    final raw = profile.preferences['stylePreferences'];
    setState(() {
      _profileLoading = false;
      _detailsRevision++;
      for (final field in _stylePreferenceFields) {
        final values = raw is Map ? raw[field] : null;
        final saved = _savedStylePreferences[field] ?? const <String>[];
        final draft = _stylePreferences[field] ?? const <String>[];
        final accepted = values is List
            ? values.whereType<String>().toList()
            : <String>[];
        final removed = saved.toSet().difference(draft.toSet());
        _stylePreferences[field] = {
          ...accepted.where((value) => !removed.contains(value)),
          ...draft.where((value) => !saved.contains(value)),
        }.toList();
        _savedStylePreferences[field] = accepted;
      }
    });
  }

  Map<String, List<String>> _cloneLifestyle() => {
    for (final entry in _lifestyle.entries)
      entry.key: List<String>.from(entry.value),
  };

  Map<String, dynamic> _lifestyleChanges() {
    final changes = <String, dynamic>{};
    if (_lifestyleRoutine != _savedLifestyleRoutine) {
      changes['dailyRoutine'] = _lifestyleRoutine;
    }
    for (final field in _lifestyleCollectionFields) {
      final current = _lifestyle[field] ?? const <String>[];
      final saved = _savedLifestyle[field] ?? const <String>[];
      if (!listEquals(current, saved)) {
        changes[field] = List<String>.from(current);
      }
    }
    final note = _lifestyleNoteController.text.trim();
    if (note != _savedLifestyleNote) {
      changes['lifestyleNote'] = note.isEmpty ? null : note;
    }
    final cultural = _culturalRequirementsController.text.trim();
    if (cultural != _savedCulturalRequirements) {
      changes['culturalRequirements'] = cultural.isEmpty ? null : cultural;
    }
    return changes;
  }

  void _toggleLifestyle(String field, String value) {
    if (_syncing) return;
    setState(() {
      final selected = _lifestyle.putIfAbsent(field, () => <String>[]);
      if (selected.contains(value)) {
        selected.remove(value);
      } else {
        selected.add(value);
      }
    });
  }

  void _clearLifestyleGroup(String field) {
    if (_syncing) return;
    setState(() => _lifestyle[field] = <String>[]);
  }

  void _toggleStylePreference(String field, String value) {
    if (_syncing) return;
    setState(() {
      final selected = _stylePreferences.putIfAbsent(field, () => <String>[]);
      final opposite = _stylePreferenceOpposites[field];
      if (selected.contains(value)) {
        selected.remove(value);
        _stylePreferenceNotice = null;
      } else {
        selected.add(value);
        final moved =
            (opposite != null &&
                (_stylePreferences[opposite]?.remove(value) ?? false)) ||
            ((field == 'excludedColors' || field == 'preferredColors') &&
                (_stylePreferences[field == 'excludedColors'
                    ? 'preferredColors'
                    : 'excludedColors']?.remove(value) ?? false)) ||
            (field == 'preferredAesthetics' &&
                (_stylePreferences['neverRecommendAesthetics']?.remove(value) ??
                    false));
        _stylePreferenceNotice = moved
            ? 'Moved ${value.replaceAll('_', ' ')} to '
                  '${_stylePreferenceLabels[field]!.toLowerCase()}.'
            : null;
      }
    });
  }

  void _clearStylePreferenceGroup(String field) {
    if (_syncing) return;
    setState(() {
      _stylePreferences[field] = <String>[];
      _stylePreferenceNotice = null;
    });
  }

  void _refreshAfterConflict() {
    setState(() {
      _stylePreferences = {
        for (final entry in _savedStylePreferences.entries)
          entry.key: List<String>.from(entry.value),
      };
      _lifestyle = _cloneLifestyle();
      _lifestyleRoutine = _savedLifestyleRoutine;
      _lifestyleNoteController.text = _savedLifestyleNote;
      _culturalRequirementsController.text = _savedCulturalRequirements;
      _versionConflict = false;
      _isError = false;
      _statusMessage = null;
    });
    _reloadProfile();
  }

  Map<String, dynamic> _detailValues() {
    final goals = _goalsController.text.trim();
    final dislikes = _dislikesController.text.trim();
    return {
      'faceShape': _faceShape,
      'skinTone': _skinTone,
      'bodyType': _bodyType,
      'hairType': _hairType,
      'hairDensity': _hairDensity,
      'appearanceGoals': goals.isEmpty ? null : goals,
      'dislikes': dislikes.isEmpty ? null : dislikes,
      'maintenancePreference': _maintenancePreference,
      if (!_hasPracticalConstraints)
        'maxBudget': double.tryParse(_budgetController.text.trim()),
    };
  }

  Map<String, dynamic> _detailChanges() => {
    for (final entry in _detailValues().entries)
      if (_savedDetails[entry.key] != entry.value) entry.key: entry.value,
  };

  Future<void> _saveDetails() async {
    if (_syncing || !(_detailsFormKey.currentState?.validate() ?? false)) {
      return;
    }
    final changes = _detailChanges();
    final stylePreferenceChanges = _stylePreferenceChanges();
    final lifestyleChanges = _lifestyleChanges();
    if (changes.isEmpty &&
        stylePreferenceChanges.isEmpty &&
        lifestyleChanges.isEmpty) {
      return;
    }
    _detailsRevision++;
    final stylePatch = <String, dynamic>{};
    final preferencePatch = <String, dynamic>{};
    for (final entry in changes.entries) {
      final patch = switch (entry.key) {
        'appearanceGoals' ||
        'dislikes' ||
        'maintenancePreference' ||
        'maxBudget' => preferencePatch,
        _ => stylePatch,
      };
      patch[entry.key] = entry.value;
    }

    final authVersion = AuthSession.authVersion.value;
    final guest = isGuestUser || !AuthSession.isAuthenticated;
    setState(() {
      _syncing = true;
      _isError = false;
      _versionConflict = false;
      _statusMessage = 'Saving profile details…';
    });
    var failed = false;
    var versionConflict = false;
    UserProfile? latest;
    try {
      if (stylePatch.isNotEmpty) {
        final updated = await _userProfileRepo.updateStyleAttributes(
          stylePatch,
        );
        if (!mounted || authVersion != AuthSession.authVersion.value) return;
        failed = updated == null;
        if (!failed) _savedDetails.addAll(stylePatch);
      }
      if (!failed && stylePreferenceChanges.isNotEmpty) {
        final cached = _userProfileRepo.cachedProfile;
        final styleRepo = _userProfileRepo is StylePreferenceRepository
            ? _userProfileRepo as StylePreferenceRepository
            : null;
        if (guest ||
            cached == null ||
            !cached.hasServerVersion ||
            styleRepo == null) {
          failed = true;
        } else {
          final result = await styleRepo.updateStylePreferences(
            expectedVersion: cached.version,
            preferences: stylePreferenceChanges,
          );
          if (!mounted || authVersion != AuthSession.authVersion.value) return;
          if (result.status == 409) {
            failed = true;
            versionConflict = true;
          } else if (result.profile == null) {
            failed = true;
          } else {
            latest = result.profile;
            _savedStylePreferences = _cloneStylePreferences();
          }
        }
      }
      if (!failed && lifestyleChanges.isNotEmpty) {
        final cached = _userProfileRepo.cachedProfile;
        final lifestyleRepo = _userProfileRepo is LifestyleRepository
            ? _userProfileRepo as LifestyleRepository
            : null;
        if (guest ||
            cached == null ||
            !cached.hasServerVersion ||
            lifestyleRepo == null) {
          failed = true;
        } else {
          final result = await lifestyleRepo.updateLifestyle(
            expectedVersion: cached.version,
            lifestyle: lifestyleChanges,
          );
          if (!mounted || authVersion != AuthSession.authVersion.value) return;
          if (result.status == 409) {
            failed = true;
            versionConflict = true;
          } else if (result.profile == null) {
            failed = true;
          } else {
            latest = result.profile;
            _savedLifestyle = _cloneLifestyle();
            _savedLifestyleRoutine = _lifestyleRoutine;
            _savedLifestyleNote = _lifestyleNoteController.text.trim();
            _savedCulturalRequirements =
                _culturalRequirementsController.text.trim();
          }
        }
      }
      if (!failed && preferencePatch.isNotEmpty) {
        final updated = await _userProfileRepo.updatePreferenceFields(
          preferencePatch,
        );
        if (!mounted || authVersion != AuthSession.authVersion.value) return;
        failed = updated == null;
        if (!failed) latest = updated;
      }
      if (!failed && latest != null) _hydrateDetails(latest);
    } catch (_) {
      failed = true;
    }
    if (!mounted || authVersion != AuthSession.authVersion.value) return;
    setState(() {
      _syncing = false;
      _isError = failed;
      _versionConflict = versionConflict;
      _statusMessage = failed
          ? versionConflict
                ? 'Preferences changed elsewhere. Refresh and try again.'
                : 'Sync failed — could not update profile details.'
          : guest
          ? 'Saved: profile details (this device only)'
          : 'Synced: profile details';
    });
  }

  Future<void> _openCurrentAppearance({bool skinBody = false}) async {
    final authVersion = AuthSession.authVersion.value;
    setState(() => _openingAppearance = true);
    UserProfile? profile;
    try {
      profile = await _userProfileRepo.fetchProfile(forceRefresh: true);
    } catch (_) {
      // A failed refresh cannot provide an authoritative version to edit.
    }
    if (!mounted || authVersion != AuthSession.authVersion.value) return;
    setState(() => _openingAppearance = false);
    if (profile == null ||
        !profile.hasServerVersion ||
        profile.isLocalFallback) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Could not load current appearance. Try again.'),
        ),
      );
      return;
    }
    await showDialog<void>(
      context: context,
      builder: (_) => skinBody
          ? SkinBodyEditor(profile: profile!, repository: _userProfileRepo)
          : CurrentAppearanceEditor(
              profile: profile!,
              repository: _userProfileRepo,
            ),
    );
  }

  Widget _detailDropdown({
    required String label,
    required String? value,
    required Map<String, String?> options,
    required ValueChanged<String?> onChanged,
    String keyPrefix = 'profileDetail',
  }) {
    final items = _optionsWithCurrent(options, value);
    return DropdownButtonFormField<String?>(
      key: ValueKey('${keyPrefix}_${label.replaceAll(' ', '')}'),
      initialValue: value,
      isExpanded: true,
      items: [
        for (final entry in items.entries)
          DropdownMenuItem<String?>(
            value: entry.value,
            child: Text(entry.key, overflow: TextOverflow.ellipsis),
          ),
      ],
      onChanged: _syncing ? null : onChanged,
      decoration: InputDecoration(
        labelText: label,
        filled: true,
        fillColor: FansivibeColors.surface,
        border: OutlineInputBorder(borderRadius: FansivibeRadius.baseBorder),
      ),
      dropdownColor: FansivibeColors.surface,
    );
  }

  List<String> get _visibleStylePreferenceFields => [
    for (final field in _stylePreferenceFields)
      if (_stylePreferenceOptions.containsKey(field) ||
          (_stylePreferences[field]?.isNotEmpty ?? false))
        field,
  ];

  Widget _stylePreferenceGroup(String field) {
    final theme = Theme.of(context);
    final options = _stylePreferenceOptions[field] ?? const <String, String>{};
    final selected = _stylePreferences[field] ?? const <String>[];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                _stylePreferenceLabels[field]!,
                style: theme.textTheme.titleSmall?.copyWith(
                  fontWeight: FontWeight.w600,
                  color: FansivibeColors.textPrimary,
                ),
              ),
            ),
            if (selected.isNotEmpty)
              TextButton(
                key: ValueKey('stylePreferenceClear_$field'),
                onPressed: _syncing
                    ? null
                    : () => _clearStylePreferenceGroup(field),
                child: const Text('Clear'),
              ),
          ],
        ),
        Text(
          _stylePreferenceHints[field]!,
          style: theme.textTheme.bodySmall?.copyWith(
            color: FansivibeColors.textSecondary,
          ),
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final entry in options.entries)
              FilterChip(
                key: ValueKey('stylePreference_${field}_${entry.key}'),
                label: Text(entry.value),
                selected: selected.contains(entry.key),
                onSelected: _syncing
                    ? null
                    : (_) => _toggleStylePreference(field, entry.key),
              ),
          ],
        ),
        if (selected.isEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 8),
            child: Text(
              'None selected',
              style: theme.textTheme.bodySmall?.copyWith(
                color: FansivibeColors.textSecondary,
              ),
            ),
          ),
        const SizedBox(height: 12),
      ],
    );
  }

  Widget _lifestyleChipGroup(String field) {
    final theme = Theme.of(context);
    final options = _lifestyleOptions[field] ?? const <String, String>{};
    final selected = _lifestyle[field] ?? const <String>[];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                _lifestyleLabels[field]!,
                style: theme.textTheme.titleSmall?.copyWith(
                  fontWeight: FontWeight.w600,
                  color: FansivibeColors.textPrimary,
                ),
              ),
            ),
            if (selected.isNotEmpty)
              TextButton(
                key: ValueKey('lifestyleClear_$field'),
                onPressed: _syncing ? null : () => _clearLifestyleGroup(field),
                child: const Text('Clear'),
              ),
          ],
        ),
        Text(
          _lifestyleHints[field]!,
          style: theme.textTheme.bodySmall?.copyWith(
            color: FansivibeColors.textSecondary,
          ),
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final entry in options.entries)
              FilterChip(
                key: ValueKey('lifestyle_${field}_${entry.key}'),
                label: Text(entry.value),
                selected: selected.contains(entry.key),
                onSelected: _syncing
                    ? null
                    : (_) => _toggleLifestyle(field, entry.key),
              ),
          ],
        ),
        if (selected.isEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 8),
            child: Text(
              'None selected',
              style: theme.textTheme.bodySmall?.copyWith(
                color: FansivibeColors.textSecondary,
              ),
            ),
          ),
        const SizedBox(height: 12),
      ],
    );
  }

  String? _initialArchetype([UserProfile? profile]) {
    final current = profile ?? _userProfileRepo.cachedProfile;
    final fromProfile = current?.styleProfile.styleType;
    if (fromProfile != null && fromProfile.isNotEmpty) {
      return _normalizeArchetype(fromProfile);
    }
    if (current != null && !current.isLocalFallback) return null;
    final fromLearning = _learningService.styleType;
    if (fromLearning != null && fromLearning.isNotEmpty) {
      return _normalizeArchetype(fromLearning);
    }
    final fromStorage = LocalStorage.vibe;
    if (fromStorage != null && fromStorage.isNotEmpty) {
      return _normalizeArchetype(fromStorage);
    }
    return null;
  }

  String? _initialOccasion([UserProfile? profile]) {
    final saved =
        profile?.preferences['preferredOccasions'] ??
        profile?.preferences['preferred_occasions'];
    final currentOccasions = saved is List
        ? saved.whereType<String>()
        : _learningService.preferredOccasions;
    for (final occ in currentOccasions.toList().reversed) {
      if (_allOccasions.contains(occ)) {
        return occ;
      }
      final mapped = occasionCodeToLabel[occ];
      if (mapped != null && _allOccasions.contains(mapped)) {
        return mapped;
      }
    }
    return null;
  }

  List<PreferenceOption> _buildPreferences() {
    final currentArchetype = _selectedArchetype ?? 'Not set';
    final archetypeIdx = ProfileAttributeOptions.allArchetypes.indexOf(
      currentArchetype,
    );
    final selectedArchetypeIndex = archetypeIdx;

    final currentOccasion = _selectedOccasion ?? 'Not set';
    final occasionIdx = _allOccasions.indexOf(currentOccasion);
    final selectedOccasionIndex = occasionIdx;

    return [
      PreferenceOption(
        label: 'Style Archetype',
        value: currentArchetype,
        options: ProfileAttributeOptions.allArchetypes,
        selectedIndex: selectedArchetypeIndex,
      ),
      PreferenceOption(
        label: 'Occasion Focus',
        value: currentOccasion,
        options: _allOccasions,
        selectedIndex: selectedOccasionIndex,
      ),
    ];
  }

  Future<void> _onArchetypeSelected(String value) async {
    if (_syncing) return;
    _detailsRevision++;

    final normalized = _normalizeArchetype(value);
    final previousArchetype = _selectedArchetype;

    if (isGuestUser || !AuthSession.isAuthenticated) {
      _learningService.setStyleType(normalized);
      LocalStorage.vibe = normalized;
      setState(() {
        _selectedArchetype = normalized;
        _preferences = _buildPreferences();
        _isError = false;
        _statusMessage = 'Saved: $normalized (this device only)';
      });
      return;
    }

    setState(() {
      _syncing = true;
      _selectedArchetype = normalized;
      _preferences = _buildPreferences();
      _isError = false;
      _statusMessage = 'Syncing $normalized…';
    });

    final authVersion = AuthSession.authVersion.value;
    final updated = await _userProfileRepo.updateStyleType(normalized);
    if (!mounted || authVersion != AuthSession.authVersion.value) return;

    if (updated != null) {
      final accepted = _initialArchetype(updated);
      if (accepted == normalized) {
        _learningService.setStyleType(normalized);
        LocalStorage.vibe = normalized;
      }
      setState(() {
        _syncing = false;
        _selectedArchetype = accepted;
        _preferences = _buildPreferences();
        _isError = accepted != normalized;
        _statusMessage = accepted == normalized
            ? 'Synced: $normalized'
            : 'Style archetype changed. Review the current value.';
      });
    } else {
      setState(() {
        _syncing = false;
        _selectedArchetype = previousArchetype;
        _preferences = _buildPreferences();
        _isError = true;
        _statusMessage = 'Sync failed — could not update style archetype.';
      });
    }
  }

  Future<void> _onOccasionSelected(String value) => _onOptionSelected(value);

  Future<void> _onOptionSelected(String value) async {
    // While a preference mutation is pending, ignore taps to prevent conflicting
    // duplicate/rapid mutations from creating silently-local state divergence (P2-6).
    if (_syncing) return;
    _detailsRevision++;

    if (value == _selectedOccasion) {
      final previousOccasion = _selectedOccasion;
      if (isGuestUser || !AuthSession.isAuthenticated) {
        _learningService.replacePreferredOccasions(const []);
        setState(() {
          _selectedOccasion = null;
          _preferences = _buildPreferences();
          _isError = false;
          _statusMessage = 'Cleared occasion focus (this device only)';
        });
        return;
      }

      setState(() {
        _syncing = true;
        _selectedOccasion = null;
        _preferences = _buildPreferences();
        _isError = false;
        _statusMessage = 'Clearing occasion focus…';
      });
      final authVersion = AuthSession.authVersion.value;
      final cleared =
          (await _userProfileRepo.updatePreferredOccasions(const [])) != null;
      if (!mounted || authVersion != AuthSession.authVersion.value) return;
      if (cleared) {
        _learningService.replacePreferredOccasions(const []);
        setState(() {
          _syncing = false;
          _isError = false;
          _statusMessage = 'Cleared occasion focus';
        });
      } else {
        setState(() {
          _syncing = false;
          _selectedOccasion = previousOccasion;
          _preferences = _buildPreferences();
          _isError = true;
          _statusMessage = 'Could not clear occasion focus.';
        });
      }
      return;
    }

    final code = occasionLabelToCode[value];
    if (code == null) {
      // No backend counterpart exists — nothing truthful to send (P1-2:
      // no invented codes). Local-only, reported as such.
      _learningService.addPreferredOccasion(value);
      setState(() {
        _selectedOccasion = value;
        _preferences = _buildPreferences();
        _isError = false;
        _statusMessage = 'Saved: $value (this device only)';
      });
      return;
    }

    final previousOccasion = _selectedOccasion;

    // Phase 2.1 guests: preferences persist on-device only — the sync
    // call below would 401 without a session, so it is skipped and the
    // status says so honestly instead of rolling back a valid choice.
    if (isGuestUser) {
      _learningService.addPreferredOccasion(value);
      setState(() {
        _selectedOccasion = value;
        _preferences = _buildPreferences();
        _isError = false;
        _statusMessage = 'Saved: $value (this device only)';
      });
      return;
    }

    // Instant-save UX: highlight selected chip immediately and show syncing indicator.
    setState(() {
      _syncing = true;
      _selectedOccasion = value;
      _preferences = _buildPreferences();
      _isError = false;
      _statusMessage = 'Syncing $value…';
    });

    final authVersion = AuthSession.authVersion.value;
    final result = await _client.syncPreferredOccasion(code: code);
    if (!mounted || authVersion != AuthSession.authVersion.value) return;

    switch (result) {
      case PreferenceSyncResult.synced:
        _learningService.addPreferredOccasion(value);
        setState(() {
          _syncing = false;
          _isError = false;
          _statusMessage = 'Synced: $value';
        });
      case PreferenceSyncResult.alreadySynced:
        _learningService.addPreferredOccasion(value);
        setState(() {
          _syncing = false;
          _isError = false;
          _statusMessage = 'Already synced: $value';
        });
      case PreferenceSyncResult.networkError:
        _learningService.addPreferredOccasion(value);
        setState(() {
          _syncing = false;
          _isError = false;
          _statusMessage = 'No connection — saved on this device.';
        });
      case PreferenceSyncResult.unknown:
        _learningService.addPreferredOccasion(value);
        setState(() {
          _syncing = false;
          _isError = false;
          _statusMessage = 'Sync failed — saved on this device.';
        });
      case PreferenceSyncResult.unauthorized:
        // Do not pretend the server accepted the change: roll back selection truthfully.
        setState(() {
          _syncing = false;
          _selectedOccasion = previousOccasion;
          _preferences = _buildPreferences();
          _isError = true;
          _statusMessage = 'Session expired — sign in again to sync.';
        });
      case PreferenceSyncResult.invalidInput:
        setState(() {
          _syncing = false;
          _selectedOccasion = previousOccasion;
          _preferences = _buildPreferences();
          _isError = true;
          _statusMessage = 'Could not sync: unsupported value.';
        });
      case PreferenceSyncResult.rateLimited:
        setState(() {
          _syncing = false;
          _selectedOccasion = previousOccasion;
          _preferences = _buildPreferences();
          _isError = true;
          _statusMessage = 'Too many requests — try again shortly.';
        });
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      backgroundColor: Theme.of(context).scaffoldBackgroundColor,
      appBar: AppBar(
        title: const Text('Preferences'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_rounded),
          onPressed: () => Navigator.of(context).pop(),
        ),
      ),
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final horizontalPadding = maxWidth > 600 ? 48.0 : 20.0;
            final contentMaxWidth = maxWidth > 600 ? 520.0 : double.infinity;

            return SingleChildScrollView(
              physics: const BouncingScrollPhysics(),
              child: Center(
                child: ConstrainedBox(
                  constraints: BoxConstraints(maxWidth: contentMaxWidth),
                  child: Padding(
                    padding: EdgeInsets.symmetric(
                      horizontal: horizontalPadding,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const SizedBox(height: 8),
                        Text(
                          'Style Preferences',
                          style: theme.textTheme.headlineMedium?.copyWith(
                            fontWeight: FontWeight.w600,
                            color: FansivibeColors.textPrimary,
                          ),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'Customize your style profile',
                          style: theme.textTheme.bodyMedium?.copyWith(
                            color: FansivibeColors.textSecondary,
                          ),
                        ),
                        const SizedBox(height: 24),
                        FansivibeCard(
                          child: Column(
                            children: [
                              for (int i = 0; i < _preferences.length; i++) ...[
                                _PreferenceTile(
                                  preference: _preferences[i],
                                  onOptionSelected: (val) {
                                    if (_preferences[i].label ==
                                        'Occasion Focus') {
                                      _onOccasionSelected(val);
                                    } else {
                                      _onArchetypeSelected(val);
                                    }
                                  },
                                  isSyncing: _syncing,
                                ),
                                if (i < _preferences.length - 1)
                                  Divider(
                                    height: 1,
                                    color: FansivibeColors.accentGold
                                        .withValues(alpha: 0.1),
                                  ),
                              ],
                            ],
                          ),
                        ),
                        if (_stylePreferenceOptions.isNotEmpty &&
                            _userProfileRepo is StylePreferenceRepository) ...[
                          const SizedBox(height: 24),
                          Text(
                            'Style identity',
                            style: theme.textTheme.titleLarge?.copyWith(
                              fontWeight: FontWeight.w600,
                              color: FansivibeColors.textPrimary,
                            ),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'Choose what you love, what you avoid, and what is off-limits. Every selection is optional.',
                            style: theme.textTheme.bodySmall?.copyWith(
                              color: FansivibeColors.textSecondary,
                            ),
                          ),
                          const SizedBox(height: 12),
                          FansivibeCard(
                            child: Padding(
                              padding: const EdgeInsets.all(16),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.stretch,
                                children: [
                                  for (
                                    int i = 0;
                                    i < _visibleStylePreferenceFields.length;
                                    i++
                                  ) ...[
                                    _stylePreferenceGroup(
                                      _visibleStylePreferenceFields[i],
                                    ),
                                    if (i < _visibleStylePreferenceFields.length - 1)
                                      Divider(
                                        height: 1,
                                        color: FansivibeColors.accentGold
                                            .withValues(alpha: 0.1),
                                      ),
                                  ],
                                ],
                              ),
                            ),
                          ),
                          if (_stylePreferenceNotice != null)
                            Padding(
                              padding: const EdgeInsets.only(top: 8),
                              child: Text(
                                _stylePreferenceNotice!,
                                style: theme.textTheme.bodySmall?.copyWith(
                                  color: FansivibeColors.textSecondary,
                                ),
                              ),
                            ),
                          if (AuthSession.isAuthenticated &&
                              !isGuestUser &&
                              _userProfileRepo
                                      .cachedProfile
                                      ?.learningControls
                                      ?.enabled !=
                                  false &&
                              _userProfileRepo
                                  is PreferenceSuggestionRepository) ...[
                            const SizedBox(height: 12),
                            PreferenceSuggestionsSection(
                              key: ValueKey(AuthSession.authVersion.value),
                              repository:
                                  _userProfileRepo
                                      as PreferenceSuggestionRepository,
                              profileVersion:
                                  _userProfileRepo.cachedProfile?.version,
                              editsPending:
                                  _syncing ||
                                  _stylePreferenceChanges().isNotEmpty,
                              onReviewed: _applySuggestionReview,
                            ),
                          ],
                        ],
                        if (AuthSession.isAuthenticated &&
                            !isGuestUser &&
                            _userProfileRepo is LearningControlRepository) ...[
                          const SizedBox(height: 24),
                          LearningControlsSection(
                            key: ValueKey(
                              'learning-${AuthSession.authVersion.value}',
                            ),
                            repository:
                                _userProfileRepo as LearningControlRepository,
                            profile: _userProfileRepo.cachedProfile,
                            profileLoading: _profileLoading,
                            onProfile: _applySuggestionReview,
                          ),
                        ],
                        if (_lifestyleOptions.isNotEmpty &&
                            _userProfileRepo is LifestyleRepository) ...[
                          const SizedBox(height: 24),
                          Text(
                            'Lifestyle & everyday requirements',
                            style: theme.textTheme.titleLarge?.copyWith(
                              fontWeight: FontWeight.w600,
                              color: FansivibeColors.textPrimary,
                            ),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'Optional practical details your stylist can use. They describe your usual circumstances, not a specific day.',
                            style: theme.textTheme.bodySmall?.copyWith(
                              color: FansivibeColors.textSecondary,
                            ),
                          ),
                          const SizedBox(height: 12),
                          FansivibeCard(
                            child: Padding(
                              padding: const EdgeInsets.all(16),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.stretch,
                                children: [
                                  _detailDropdown(
                                    keyPrefix: 'lifestyle',
                                    label: 'Daily routine',
                                    value: _lifestyleRoutine,
                                    options: {
                                      'Not set': null,
                                      for (final entry
                                          in (_lifestyleOptions['dailyRoutine'] ??
                                                  const <String, String>{})
                                              .entries)
                                        entry.value: entry.key,
                                    },
                                    onChanged: (value) => setState(
                                      () => _lifestyleRoutine = value,
                                    ),
                                  ),
                                  const SizedBox(height: 16),
                                  for (
                                    int i = 0;
                                    i < _lifestyleCollectionFields.length;
                                    i++
                                  ) ...[
                                    _lifestyleChipGroup(
                                      _lifestyleCollectionFields[i],
                                    ),
                                    if (i <
                                        _lifestyleCollectionFields.length - 1)
                                      Divider(
                                        height: 1,
                                        color: FansivibeColors.accentGold
                                            .withValues(alpha: 0.1),
                                      ),
                                  ],
                                  TextFormField(
                                    key: const ValueKey('lifestyleNote'),
                                    controller: _lifestyleNoteController,
                                    readOnly: _syncing,
                                    maxLines: 2,
                                    validator: (value) =>
                                        (value?.trim().runes.length ?? 0) > 500
                                        ? 'Enter up to 500 characters.'
                                        : null,
                                    decoration: const InputDecoration(
                                      labelText: 'Lifestyle note (optional)',
                                      hintText:
                                          'Anything else your stylist should know?',
                                      border: OutlineInputBorder(),
                                    ),
                                  ),
                                  const SizedBox(height: 12),
                                  TextFormField(
                                    key: const ValueKey(
                                      'culturalRequirements',
                                    ),
                                    controller: _culturalRequirementsController,
                                    readOnly: _syncing,
                                    maxLines: 2,
                                    validator: (value) =>
                                        (value?.trim().runes.length ?? 0) > 500
                                        ? 'Enter up to 500 characters.'
                                        : null,
                                    decoration: const InputDecoration(
                                      labelText:
                                          'Cultural requirements (optional)',
                                      hintText:
                                          'Requirements you choose to share, such as coverage or avoid materials',
                                      border: OutlineInputBorder(),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ],
                        const SizedBox(height: 24),
                        Text(
                          'Appearance & Preferences',
                          style: theme.textTheme.titleLarge?.copyWith(
                            fontWeight: FontWeight.w600,
                            color: FansivibeColors.textPrimary,
                          ),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'Set the details your stylist uses to tailor recommendations.',
                          style: theme.textTheme.bodySmall?.copyWith(
                            color: FansivibeColors.textSecondary,
                          ),
                        ),
                        const SizedBox(height: 12),
                        FansivibeCard(
                          child: Form(
                            key: _detailsFormKey,
                            child: Padding(
                              padding: const EdgeInsets.all(16),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.stretch,
                                children: [
                                  _detailDropdown(
                                    label: 'Face shape',
                                    value: _faceShape,
                                    options: ProfileAttributeOptions
                                        .faceShapeOptions,
                                    onChanged: (value) =>
                                        setState(() => _faceShape = value),
                                  ),
                                  const SizedBox(height: 12),
                                  _detailDropdown(
                                    label: 'Skin tone',
                                    value: _skinTone,
                                    options:
                                        ProfileAttributeOptions.skinToneOptions,
                                    onChanged: (value) =>
                                        setState(() => _skinTone = value),
                                  ),
                                  const SizedBox(height: 12),
                                  _detailDropdown(
                                    label: 'Body type',
                                    value: _bodyType,
                                    options:
                                        ProfileAttributeOptions.bodyTypeOptions,
                                    onChanged: (value) =>
                                        setState(() => _bodyType = value),
                                  ),
                                  const SizedBox(height: 12),
                                  _detailDropdown(
                                    label: 'Hair type',
                                    value: _hairType,
                                    options:
                                        ProfileAttributeOptions.hairTypeOptions,
                                    onChanged: (value) =>
                                        setState(() => _hairType = value),
                                  ),
                                  const SizedBox(height: 12),
                                  _detailDropdown(
                                    label: 'Hair density',
                                    value: _hairDensity,
                                    options: ProfileAttributeOptions
                                        .hairDensityOptions,
                                    onChanged: (value) =>
                                        setState(() => _hairDensity = value),
                                  ),
                                  if (AuthSession.isAuthenticated &&
                                      !isGuestUser)
                                    Align(
                                      alignment: Alignment.centerLeft,
                                      child: TextButton(
                                        onPressed:
                                            _syncing || _openingAppearance
                                            ? null
                                            : _openCurrentAppearance,
                                        child: Text(
                                          _openingAppearance
                                              ? 'Loading current appearance…'
                                              : 'Edit current hair and beard',
                                        ),
                                      ),
                                    ),
                                  if (AuthSession.isAuthenticated &&
                                      !isGuestUser)
                                    Align(
                                      alignment: Alignment.centerLeft,
                                      child: TextButton(
                                        onPressed:
                                            _syncing || _openingAppearance
                                            ? null
                                            : () => _openCurrentAppearance(
                                                skinBody: true,
                                              ),
                                        child: const Text(
                                          'Edit skin and body details',
                                        ),
                                      ),
                                    ),
                                  const SizedBox(height: 12),
                                  TextFormField(
                                    key: const ValueKey(
                                      'profileDetail_appearanceGoals',
                                    ),
                                    controller: _goalsController,
                                    readOnly: _syncing,
                                    maxLines: 2,
                                    validator: (value) =>
                                        (value?.trim().runes.length ?? 0) > 500
                                        ? 'Enter up to 500 characters.'
                                        : null,
                                    decoration: const InputDecoration(
                                      labelText: 'Appearance goals',
                                      hintText:
                                          'What would you like to refine?',
                                      border: OutlineInputBorder(),
                                    ),
                                  ),
                                  if (_userProfileRepo
                                      case final StructuredGoalRepository goals
                                      when AuthSession.isAuthenticated &&
                                          !isGuestUser)
                                    Align(
                                      alignment: Alignment.centerLeft,
                                      child: TextButton(
                                        onPressed: _syncing
                                            ? null
                                            : () => showDialog<void>(
                                                context: context,
                                                builder: (_) =>
                                                    StructuredGoalsEditor(
                                                      repository: goals,
                                                    ),
                                              ),
                                        child: const Text(
                                          'Manage structured goals',
                                        ),
                                      ),
                                    ),
                                  const SizedBox(height: 12),
                                  TextFormField(
                                    key: const ValueKey(
                                      'profileDetail_dislikes',
                                    ),
                                    controller: _dislikesController,
                                    readOnly: _syncing,
                                    maxLength: 500,
                                    maxLines: 2,
                                    decoration: const InputDecoration(
                                      labelText: 'Dislikes',
                                      hintText: 'Anything you want to avoid?',
                                      border: OutlineInputBorder(),
                                    ),
                                  ),
                                  const SizedBox(height: 12),
                                  _detailDropdown(
                                    label: 'Maintenance',
                                    value: _maintenancePreference,
                                    options: _maintenanceOptions,
                                    onChanged: (value) => setState(
                                      () => _maintenancePreference = value,
                                    ),
                                  ),
                                  const SizedBox(height: 12),
                                  if (_hasPracticalConstraints)
                                    OutlinedButton(
                                      onPressed: _syncing
                                          ? null
                                          : () => showDialog<void>(
                                              context: context,
                                              builder: (_) =>
                                                  PracticalConstraintsEditor(
                                                    repository:
                                                        _userProfileRepo
                                                            as UserProfileRepositoryImpl,
                                                  ),
                                            ),
                                      child: const Text(
                                        'Practical constraints',
                                      ),
                                    )
                                  else
                                    TextFormField(
                                      key: const ValueKey(
                                        'profileDetail_maxBudget',
                                      ),
                                      controller: _budgetController,
                                      readOnly: _syncing,
                                      keyboardType:
                                          const TextInputType.numberWithOptions(
                                            decimal: true,
                                          ),
                                      decoration: const InputDecoration(
                                        labelText: 'Budget limit',
                                        hintText: 'e.g. 5000',
                                        border: OutlineInputBorder(),
                                      ),
                                      validator: (value) {
                                        final raw = value?.trim() ?? '';
                                        if (raw.isEmpty) return null;
                                        final amount = double.tryParse(raw);
                                        if (amount == null ||
                                            !amount.isFinite ||
                                            amount < 0 ||
                                            amount > 1000000) {
                                          return 'Enter an amount between 0 and 1,000,000.';
                                        }
                                        return null;
                                      },
                                    ),
                                  const SizedBox(height: 16),
                                  ElevatedButton.icon(
                                    onPressed: _syncing ? null : _saveDetails,
                                    icon: const Icon(Icons.save_rounded),
                                    label: Text(
                                      _syncing
                                          ? 'Saving…'
                                          : 'Save profile details',
                                    ),
                                    style: ElevatedButton.styleFrom(
                                      backgroundColor:
                                          FansivibeColors.accentGold,
                                      foregroundColor:
                                          FansivibeColors.background,
                                      shape: RoundedRectangleBorder(
                                        borderRadius:
                                            FansivibeRadius.baseBorder,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(height: 32),
                        if (_statusMessage != null)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 8.0),
                            child: Text(
                              _statusMessage!,
                              style: theme.textTheme.bodySmall?.copyWith(
                                color: _syncing
                                    ? FansivibeColors.textSecondary
                                    : _isError
                                    ? FansivibeColors.error
                                    : FansivibeColors.successContainer,
                                fontWeight: FontWeight.w500,
                              ),
                            ),
                          ),
                        if (_versionConflict)
                          Align(
                            alignment: Alignment.centerLeft,
                            child: TextButton(
                              onPressed: _syncing
                                  ? null
                                  : _refreshAfterConflict,
                              child: const Text('Refresh profile'),
                            ),
                          ),
                        const SizedBox(height: 32),
                      ],
                    ),
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}

class _PreferenceTile extends StatelessWidget {
  const _PreferenceTile({
    required this.preference,
    required this.onOptionSelected,
    this.isSyncing = false,
  });

  final PreferenceOption preference;
  final void Function(String) onOptionSelected;
  final bool isSyncing;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            preference.label,
            style: theme.textTheme.bodyLarge?.copyWith(
              fontWeight: FontWeight.w600,
              color: FansivibeColors.textPrimary,
            ),
          ),
          const SizedBox(height: 8),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: List.generate(preference.options.length, (i) {
                final isSelected = i == preference.selectedIndex;
                return Padding(
                  padding: const EdgeInsets.only(right: 8),
                  child: GestureDetector(
                    onTap: isSyncing
                        ? null
                        : () => onOptionSelected(preference.options[i]),
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 16,
                        vertical: 8,
                      ),
                      decoration: BoxDecoration(
                        color: isSelected
                            ? FansivibeColors.accentGold
                            : FansivibeColors.accentGold.withValues(alpha: 0.1),
                        borderRadius: FansivibeRadius.baseBorder,
                        border: Border.all(
                          color: isSelected
                              ? FansivibeColors.accentGold
                              : FansivibeColors.accentGold.withValues(
                                  alpha: 0.2,
                                ),
                        ),
                      ),
                      child: Text(
                        preference.options[i],
                        style: theme.textTheme.bodySmall?.copyWith(
                          fontWeight: FontWeight.w600,
                          color: isSelected
                              ? FansivibeColors.background
                              : FansivibeColors.accentGold,
                        ),
                      ),
                    ),
                  ),
                );
              }),
            ),
          ),
        ],
      ),
    );
  }
}
