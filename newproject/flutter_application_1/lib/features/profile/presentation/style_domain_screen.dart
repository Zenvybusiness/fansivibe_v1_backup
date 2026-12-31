import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/current_appearance_editor.dart';
import 'package:fansivibe/features/profile/presentation/profile_attribute_options.dart';
import 'package:fansivibe/features/profile/presentation/skin_body_editor.dart';
import 'package:fansivibe/features/profile/presentation/widgets/profile_domain_components.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/user_session.dart';

enum StyleDomain {
  hair(
    title: 'Hair Intelligence',
    eyebrow: 'HAIR INTELLIGENCE',
    heading: 'Understand your hair',
    description:
        'Review the hair characteristics already supported by your profile.',
  ),
  beard(
    title: 'Beard Intelligence',
    eyebrow: 'BEARD INTELLIGENCE',
    heading: 'Understand your beard',
    description:
        'Review your beard and grooming characteristics. Details apply only while a beard is recorded.',
  ),
  colour(
    title: 'Colour Intelligence',
    eyebrow: 'COLOUR INTELLIGENCE',
    heading: 'Understand your colouring',
    description:
        'Separate your natural colouring from the colours you prefer to wear.',
  ),
  body(
    title: 'Body & Fit Intelligence',
    eyebrow: 'BODY & FIT INTELLIGENCE',
    heading: 'Understand your fit',
    description:
        'Review body measurements, clothing sizes and fit preferences. No measurement is estimated from an ordinary photo.',
  ),
  grooming(
    title: 'Grooming Intelligence',
    eyebrow: 'GROOMING INTELLIGENCE',
    heading: 'Understand your grooming',
    description:
        'Review the grooming-related information the current User Model supports.',
  );

  const StyleDomain({
    required this.title,
    required this.eyebrow,
    required this.heading,
    required this.description,
  });

  final String title;
  final String eyebrow;
  final String heading;
  final String description;
}

class StyleDomainScreen extends StatefulWidget {
  const StyleDomainScreen({super.key, required this.domain, this.repository});

  final StyleDomain domain;
  final UserProfileRepositoryImpl? repository;

  @override
  State<StyleDomainScreen> createState() => _StyleDomainScreenState();
}

class _StyleDomainScreenState extends State<StyleDomainScreen> {
  late final UserProfileRepositoryImpl _repository =
      widget.repository ?? UserProfileRepositoryImpl();

  UserProfile? _profile;
  bool _loading = true;
  bool _busy = false;
  String? _error;
  String? _message;

  bool get _authenticated => AuthSession.isAuthenticated && !isGuestUser;

  @override
  void initState() {
    super.initState();
    UserSession.profileVersion.addListener(_onProfileChanged);
    AuthSession.authVersion.addListener(_onAuthChanged);
    if (isGuestUser) {
      LearningService.instance.load().then((_) {
        if (mounted) setState(() {});
      });
    }
    _load();
  }

  @override
  void dispose() {
    UserSession.profileVersion.removeListener(_onProfileChanged);
    AuthSession.authVersion.removeListener(_onAuthChanged);
    super.dispose();
  }

  void _onAuthChanged() {
    if (!mounted) return;
    setState(() {
      _profile = null;
      _error = null;
      _message = null;
    });
    _load();
  }

  void _onProfileChanged() {
    if (!mounted || !_authenticated) return;
    _load(force: true);
  }

  Future<void> _load({bool force = false}) async {
    final authVersion = AuthSession.authVersion.value;
    if (mounted) {
      setState(() {
        _loading = true;
        _error = null;
      });
    }
    try {
      if (!_authenticated) {
        if (mounted) setState(() => _loading = false);
        return;
      }
      final profile = await _repository.fetchProfile(forceRefresh: force);
      if (!mounted || authVersion != AuthSession.authVersion.value) return;
      setState(() {
        _profile = profile;
        _loading = false;
        _error = profile == null ? 'Could not load your information.' : null;
      });
    } catch (_) {
      if (!mounted || authVersion != AuthSession.authVersion.value) return;
      setState(() {
        _loading = false;
        _error = 'Could not load your information.';
      });
    }
  }

  String? _value(String key) {
    final profile = _profile;
    if (profile != null) {
      final scalar = profile.styleProfile.scalarValue(key);
      if (scalar != null) return scalar;
      final appearance = profile.styleProfile.appearanceValue(key);
      if (appearance != null) return appearance.toString();
    }
    final local = LocalStorage.userProfile[key];
    if (local is String) return local;
    if (key == 'hairType') return LearningService.instance.face?.hairType;
    if (key == 'hairDensity') return LearningService.instance.face?.hairDensity;
    return null;
  }

  Object? _appearance(String key) =>
      _profile?.styleProfile.appearanceValue(key);

  bool? _boolValue(String key) {
    final value = _appearance(key);
    return value is bool ? value : null;
  }

  Object? _preference(String key) => _profile?.preferences[key];

  String? _status(String wireKey) => _authenticated
      ? profileAttributeStatus(_profile?.attributeEvidence[wireKey])
      : _value(wireKey) == null
      ? 'Not assessed'
      : 'On this device';

  List<(String, String)> _details(UserAttributeProvenance? evidence) {
    if (evidence == null) return const [];
    return [
      ('Source', evidence.source),
      ('Observed', evidence.observedAt ?? 'Not reported'),
      (
        'Confirmed',
        evidence.confirmedAt ?? (evidence.confirmedByUser ? 'Yes' : 'No'),
      ),
      if (evidence.confidence != null)
        ('Confidence', evidence.confidence!.toStringAsFixed(2)),
      if (evidence.evidenceQuality != null)
        ('Evidence quality', humanizeProfileKey(evidence.evidenceQuality)),
      if (evidence.limitations.isNotEmpty)
        ('Limitations', evidence.limitations.join('; ')),
    ];
  }

  void _signInNotice() {
    if (isGuestUser) {
      promptGuestSignIn(context, action: 'Sign in to save your information.');
    } else {
      _showMessage('Sign in to save your information.');
    }
  }

  void _showMessage(String text) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));
  }

  Future<void> _editScalar({
    required ProfileAttribute attribute,
    required Map<String, String?> options,
    required String label,
  }) async {
    final profile = _profile;
    if (!_authenticated || profile == null) {
      _signInNotice();
      return;
    }
    final current = profile.styleProfile.scalarValue(attribute.name);
    final entries = options.entries
        .where((e) => e.value != null)
        .map((e) => MapEntry(e.key, attribute.normalize(e.value!)))
        .toList();
    var selected = entries.any((e) => e.value == current) ? current : null;
    final picked = await showDialog<String>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) => AlertDialog(
          title: Text(label),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                current == null
                    ? 'Choose the closest supported option.'
                    : 'Confirm the saved value or choose a correction.',
                style: FansivibeTypography.bodyMedium,
              ),
              const SizedBox(height: 16),
              DropdownButtonFormField<String>(
                initialValue: selected,
                isExpanded: true,
                decoration: InputDecoration(labelText: label),
                items: [
                  for (final entry in entries)
                    DropdownMenuItem(
                      value: entry.value,
                      child: Text(entry.key),
                    ),
                ],
                onChanged: (value) => setDialogState(() => selected = value),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: selected == null
                  ? null
                  : () => Navigator.pop(dialogContext, selected),
              child: Text(
                current == null
                    ? 'Save'
                    : selected == current
                    ? 'Confirm'
                    : 'Correct',
              ),
            ),
          ],
        ),
      ),
    );
    if (picked == null || !mounted) return;
    setState(() => _busy = true);
    ProfileAttributeActionResult result;
    try {
      if (current == null) {
        final updated = await _repository.updateStyleAttributes({
          attribute.name: picked,
          'expectedVersion': profile.version,
        });
        result = updated == null
            ? ProfileAttributeActionResult.failed
            : ProfileAttributeActionResult.saved;
      } else {
        result = await _repository.applyAttributeAction(
          attribute: attribute,
          reviewed: profile,
          replacement: picked == current ? null : picked,
        );
      }
    } catch (_) {
      result = ProfileAttributeActionResult.failed;
    }
    if (!mounted) return;
    setState(() {
      _busy = false;
      _message = switch (result) {
        ProfileAttributeActionResult.saved => '$label saved.',
        ProfileAttributeActionResult.changed =>
          'Your profile changed. Review the latest value and try again.',
        ProfileAttributeActionResult.missing =>
          'This value is no longer available to review.',
        ProfileAttributeActionResult.invalid => 'That value is not supported.',
        ProfileAttributeActionResult.timedOut =>
          'The request timed out. Try again.',
        ProfileAttributeActionResult.sessionEnded =>
          'Your session ended. Sign in again.',
        ProfileAttributeActionResult.failed =>
          'Could not save $label. Try again.',
      };
    });
    await _load(force: true);
  }

  Future<void> _openAppearanceEditor() async {
    final profile = _profile;
    if (!_authenticated || profile == null) {
      _signInNotice();
      return;
    }
    if (!profile.hasServerVersion || profile.isLocalFallback) {
      _showMessage('Could not load current appearance. Try again.');
      return;
    }
    await showDialog<void>(
      context: context,
      builder: (_) =>
          CurrentAppearanceEditor(profile: profile, repository: _repository),
    );
    if (mounted) await _load(force: true);
  }

  Future<void> _openBodyEditor() async {
    final profile = _profile;
    if (!_authenticated || profile == null) {
      _signInNotice();
      return;
    }
    if (!profile.hasServerVersion || profile.isLocalFallback) {
      _showMessage('Could not load your body details. Try again.');
      return;
    }
    await showDialog<void>(
      context: context,
      builder: (_) => SkinBodyEditor(profile: profile, repository: _repository),
    );
    if (mounted) await _load(force: true);
  }

  Widget _action(String label, {VoidCallback? onPressed}) =>
      TextButton(onPressed: onPressed, child: Text(label));

  Widget _scalarCard({
    required String id,
    required IconData icon,
    required String title,
    required String keyName,
    required ProfileAttribute attribute,
    required Map<String, String?> options,
  }) {
    final value = _value(keyName);
    final evidence = _profile?.attributeEvidence[keyName];
    return ProfileCharacteristicCard(
      id: id,
      icon: icon,
      title: title,
      value: value,
      status: _status(keyName),
      details: _details(evidence),
      actions: [
        _action(
          'Review / correct',
          onPressed: _busy
              ? null
              : () => _editScalar(
                  attribute: attribute,
                  options: options,
                  label: title,
                ),
        ),
      ],
    );
  }

  Widget _appearanceCard({
    required String id,
    required IconData icon,
    required String title,
    required String keyName,
    List<Widget> extraActions = const [],
  }) {
    final evidence = _profile?.attributeEvidence[keyName];
    return ProfileCharacteristicCard(
      id: id,
      icon: icon,
      title: title,
      value: _value(keyName),
      status: _status(keyName),
      details: _details(evidence),
      actions: [
        _action('Edit', onPressed: _openAppearanceEditor),
        ...extraActions,
      ],
    );
  }

  Widget _bodyCard({
    required String id,
    required IconData icon,
    required String title,
    required String? value,
    String? status,
  }) {
    return ProfileCharacteristicCard(
      id: id,
      icon: icon,
      title: title,
      value: value,
      status: status ?? (value == null ? 'Not assessed' : 'Self-reported'),
      actions: [_action('Edit body details', onPressed: _openBodyEditor)],
    );
  }

  Widget _unsupported({
    required String id,
    required IconData icon,
    required String title,
    required String reason,
    List<Widget> actions = const [],
  }) {
    return ProfileCharacteristicCard(
      id: id,
      icon: icon,
      title: title,
      value: 'Not collected by the current User Model',
      status: 'Not supported yet',
      details: [('Reason', reason)],
      actions: actions,
    );
  }

  ({String? value, String? status}) _detail(String key) {
    final map = _profile?.styleDnaDetails ?? const <String, Object?>{};
    if (!map.containsKey(key)) return (value: null, status: 'Not assessed');
    final raw = map[key];
    if (raw == null) return (value: 'Removed by you', status: 'Removed');
    final text = raw.toString().trim();
    return (value: text.isEmpty ? null : text, status: 'Customer-reported');
  }

  Widget _detailCard({
    required String id,
    required IconData icon,
    required String title,
    required String keyName,
    List<Widget> extraActions = const [],
  }) {
    final state = _detail(keyName);
    return ProfileCharacteristicCard(
      id: id,
      icon: icon,
      title: title,
      value: state.value,
      status: state.status,
      actions: [
        _action('Edit', onPressed: () => _editDetail(keyName, title)),
        ...extraActions,
      ],
    );
  }

  Future<void> _editDetail(String key, String title) async {
    final profile = _profile;
    if (!_authenticated || profile == null) {
      _signInNotice();
      return;
    }
    final details = profile.styleDnaDetails;
    final hasValue = details.containsKey(key);
    final current = details[key];
    final result = await showDialog<({bool remove, String? text})>(
      context: context,
      builder: (_) => _DetailEditDialog(
        title: title,
        initialValue: current is String ? current : null,
        canRemove: hasValue,
      ),
    );
    if (result == null || !mounted) return;
    await _persistDetail(key, title, result.remove ? null : result.text);
  }

  Future<void> _persistDetail(String key, String title, Object? value) async {
    final profile = _profile;
    if (profile == null) return;
    final response = await _repository.updateStyleDnaDetails(
      expectedVersion: profile.version,
      details: {key: value},
    );
    if (!mounted) return;
    setState(() {
      _message = response.status == 200 && response.profile != null
          ? '$title saved.'
          : response.status == 409
          ? 'Your profile changed. Review the latest value and try again.'
          : 'Could not save $title. Try again.';
    });
    await _load(force: true);
  }

  List<Widget> _hairCards() => [
    _scalarCard(
      id: 'hair-texture',
      icon: Icons.waves_rounded,
      title: 'Hair texture',
      keyName: 'hairType',
      attribute: ProfileAttribute.hairType,
      options: ProfileAttributeOptions.hairTypeOptions,
    ),
    _scalarCard(
      id: 'hair-density',
      icon: Icons.grain_rounded,
      title: 'Hair density',
      keyName: 'hairDensity',
      attribute: ProfileAttribute.hairDensity,
      options: ProfileAttributeOptions.hairDensityOptions,
    ),
    _appearanceCard(
      id: 'strand-thickness',
      icon: Icons.line_weight_rounded,
      title: 'Strand thickness',
      keyName: 'hairTexture',
    ),
    _appearanceCard(
      id: 'current-hair-length',
      icon: Icons.straighten_rounded,
      title: 'Current hair length',
      keyName: 'hairLengthCategory',
    ),
    _appearanceCard(
      id: 'hairline',
      icon: Icons.horizontal_rule_rounded,
      title: 'Hairline',
      keyName: 'hairlineBoundaryShape',
      extraActions: [
        _action(
          'Photo assessment',
          onPressed: () => context.pushNamed(RouteNames.hairstyle),
        ),
      ],
    ),
    _appearanceCard(
      id: 'growth-direction',
      icon: Icons.trending_up_rounded,
      title: 'Growth direction',
      keyName: 'hairGrowthDirection',
    ),
    _appearanceCard(
      id: 'current-hairstyle',
      icon: Icons.content_cut_rounded,
      title: 'Current hairstyle',
      keyName: 'currentHairstyleId',
    ),
    _detailCard(
      id: 'hair-condition',
      icon: Icons.healing_rounded,
      title: 'Hair condition',
      keyName: 'hairCondition',
    ),
    _detailCard(
      id: 'styling-behaviour',
      icon: Icons.brush_rounded,
      title: 'Styling behaviour',
      keyName: 'stylingBehaviour',
    ),
    _detailCard(
      id: 'change-tolerance',
      icon: Icons.swap_horiz_rounded,
      title: 'Change tolerance',
      keyName: 'changeTolerance',
    ),
  ];

  List<Widget> _beardCards() {
    final noBeard = _boolValue('beardPresent') == false;
    String? conditional(String key) =>
        noBeard ? 'Not applicable right now' : _value(key);
    final note = noBeard
        ? Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(
              'No beard is recorded now. Details show "Not applicable right now" but remain editable; this says nothing about future beard interest.',
              style: FansivibeTypography.bodyMedium,
            ),
          )
        : const SizedBox.shrink();
    return [
      note,
      _appearanceCard(
        id: 'beard-presence',
        icon: Icons.face_retouching_natural_rounded,
        title: 'Beard presence',
        keyName: 'beardPresent',
        extraActions: [
          _action(
            'Grooming advisor',
            onPressed: () => context.pushNamed(RouteNames.grooming),
          ),
        ],
      ),
      for (final card in [
        (
          'beard-length',
          Icons.straighten_rounded,
          'Current length',
          'beardLengthCategory',
        ),
        (
          'beard-coverage',
          Icons.grid_on_rounded,
          'Coverage',
          'beardCoveragePattern',
        ),
        ('beard-density', Icons.grain_rounded, 'Density', 'beardDensity'),
        (
          'beard-growth-direction',
          Icons.trending_up_rounded,
          'Growth direction',
          'beardGrowthDirection',
        ),
        (
          'beard-style',
          Icons.content_cut_rounded,
          'Current beard style',
          'currentBeardStyleId',
        ),
        ('beard-colour', Icons.palette_outlined, 'Beard colour', 'beardColor'),
      ])
        ProfileCharacteristicCard(
          id: card.$1,
          icon: card.$2,
          title: card.$3,
          value: conditional(card.$4),
          status: noBeard ? 'Not applicable' : _status(card.$4),
          actions: [_action('Edit', onPressed: _openAppearanceEditor)],
        ),
      _detailCard(
        id: 'moustache',
        icon: Icons.face_outlined,
        title: 'Moustache characteristics',
        keyName: 'moustacheCharacteristics',
      ),
    ];
  }

  List<Widget> _colourCards() {
    final explicit = _preference('explicit_style_preferences');
    final preferred = explicit is Map ? explicit['preferredColors'] : null;
    final disliked = explicit is Map ? explicit['dislikedColors'] : null;
    final preferences = [
      if (preferred is List && preferred.isNotEmpty)
        'Prefer: ${preferred.join(', ')}',
      if (disliked is List && disliked.isNotEmpty)
        'Avoid: ${disliked.join(', ')}',
    ].join(' · ');
    return [
      _scalarCard(
        id: 'skin-tone',
        icon: Icons.palette_outlined,
        title: 'Skin tone',
        keyName: 'skinTone',
        attribute: ProfileAttribute.skinTone,
        options: ProfileAttributeOptions.skinToneOptions,
      ),
      _bodyCard(
        id: 'undertone',
        icon: Icons.thermostat_rounded,
        title: 'Undertone',
        value: _value('skinUndertone'),
      ),
      _appearanceCard(
        id: 'natural-hair-colour',
        icon: Icons.color_lens_outlined,
        title: 'Natural hair colour',
        keyName: 'hairColor',
      ),
      _detailCard(
        id: 'eye-colour',
        icon: Icons.visibility_outlined,
        title: 'Eye colour',
        keyName: 'eyeColour',
      ),
      _unsupported(
        id: 'natural-contrast',
        icon: Icons.contrast_rounded,
        title: 'Natural contrast',
        reason:
            'No contrast attribute or contrast score is stored. Contrast is not invented.',
      ),
      ProfileCharacteristicCard(
        id: 'colour-preferences',
        icon: Icons.favorite_border,
        title: 'Your colour preferences',
        value: preferences.isEmpty ? null : preferences,
        status: 'Explicit preferences',
        actions: [
          _action(
            'Preferences',
            onPressed: () => context.pushNamed(RouteNames.profilePreferences),
          ),
        ],
      ),
      ProfileCharacteristicCard(
        id: 'colour-harmony',
        icon: Icons.auto_awesome_outlined,
        title: 'Colour harmony understanding',
        value: 'Knowledge-backed guidance is not active',
        status: 'Gated',
        details: const [
          (
            'Reason',
            'Colour guidance exists behind dormant K9 knowledge gates and is not production-enabled.',
          ),
        ],
      ),
    ];
  }

  List<Widget> _bodyCards() {
    final style = _profile?.styleProfile;
    final savedMeasurements = UserStyleProfile.measurementFields
        .where((key) => style?.appearanceValue(key) != null)
        .length;
    final sizes = _preference('clothingSizes');
    final fits = _preference('preferredFitsByCategory');
    final proportions = _profile?.bodyProportions;
    return [
      _bodyCard(
        id: 'body-shape',
        icon: Icons.accessibility_new_rounded,
        title: 'Body shape',
        value: _value('bodyShape'),
      ),
      _scalarCard(
        id: 'body-type',
        icon: Icons.person_outline_rounded,
        title: 'Body type',
        keyName: 'bodyType',
        attribute: ProfileAttribute.bodyType,
        options: ProfileAttributeOptions.bodyTypeOptions,
      ),
      _bodyCard(
        id: 'proportions',
        icon: Icons.aspect_ratio_rounded,
        title: 'Body proportions',
        value: proportions == null || proportions.isEmpty
            ? null
            : formatProfileValue(proportions),
        status: proportions == null || proportions.isEmpty
            ? null
            : 'Derived from saved measurements',
      ),
      _bodyCard(
        id: 'shoulders',
        icon: Icons.open_with_rounded,
        title: 'Shoulder characteristics',
        value: () {
          final parts = [
            if (_value('shoulderWidthCm') != null)
              'width ${_value('shoulderWidthCm')} cm',
            if (_value('shoulderSlope') != null)
              'slope ${_value('shoulderSlope')}',
          ];
          return parts.isEmpty ? null : parts.join(' · ');
        }(),
      ),
      _bodyCard(
        id: 'torso-leg',
        icon: Icons.straighten_rounded,
        title: 'Torso-to-leg proportions',
        value: _value('torsoLegProportion'),
      ),
      _bodyCard(
        id: 'measurements',
        icon: Icons.square_foot_rounded,
        title: 'Existing body measurements',
        value:
            '$savedMeasurements of ${UserStyleProfile.measurementFields.length} saved',
      ),
      _bodyCard(
        id: 'clothing-sizes',
        icon: Icons.checkroom_rounded,
        title: 'Clothing sizes',
        value: sizes is List ? '${sizes.length} saved size contexts' : null,
      ),
      _bodyCard(
        id: 'fit-preferences',
        icon: Icons.tune_rounded,
        title: 'Fit preferences',
        value: fits is Map ? '${fits.length} categories saved' : null,
      ),
      _weightCard(),
      _detailCard(
        id: 'fit-difficulties',
        icon: Icons.report_problem_outlined,
        title: 'Fit difficulties',
        keyName: 'fitDifficulties',
      ),
    ];
  }

  Widget _weightCard() {
    final map = _profile?.styleDnaDetails ?? const <String, Object?>{};
    final raw = map['weightKg'];
    final value = raw is num
        ? '${raw.toStringAsFixed(1)} kg'
        : map.containsKey('weightKg')
        ? 'Removed by you'
        : null;
    return ProfileCharacteristicCard(
      id: 'weight',
      icon: Icons.monitor_weight_outlined,
      title: 'Weight',
      value: value,
      status: map.containsKey('weightKg')
          ? (raw == null ? 'Removed' : 'Customer-reported')
          : 'Not assessed',
      details: const [
        ('Storage', 'Kilograms; pounds are converted for entry only'),
      ],
      actions: [_action('Edit', onPressed: _editWeight)],
    );
  }

  Future<void> _editWeight() async {
    final profile = _profile;
    if (!_authenticated || profile == null) {
      _signInNotice();
      return;
    }
    final raw = profile.styleDnaDetails['weightKg'];
    final hasValue = profile.styleDnaDetails.containsKey('weightKg');
    final result = await showDialog<({bool remove, double? kg})>(
      context: context,
      builder: (_) => _WeightDialog(
        initialKg: raw is num ? raw.toDouble() : null,
        canRemove: hasValue,
      ),
    );
    if (result == null || !mounted) return;
    await _persistDetail(
      'weightKg',
      'Weight',
      result.remove ? null : result.kg,
    );
  }

  List<Widget> _groomingCards() {
    final goals = [
      ...?(_profile?.structuredGoals.where(
        (goal) =>
            const {'hair', 'beard', 'skin_appearance'}.contains(goal.category),
      )),
    ];
    final restrictions = [
      if (_preference('practicalRestrictions') is String &&
          (_preference('practicalRestrictions') as String).isNotEmpty)
        _preference('practicalRestrictions'),
      if (_preference('maxBudget') != null)
        'budget ${_preference('maxBudget')}',
    ].join(' · ');
    return [
      _detailCard(
        id: 'grooming-routine',
        icon: Icons.event_repeat_rounded,
        title: 'Current grooming routine',
        keyName: 'groomingRoutine',
        extraActions: [
          _action(
            'Grooming advisor',
            onPressed: () => context.pushNamed(RouteNames.grooming),
          ),
        ],
      ),
      ProfileCharacteristicCard(
        id: 'skin-concerns',
        icon: Icons.face_retouching_natural_outlined,
        title: 'Cosmetic skin concerns',
        value:
            [
              _value('skinSurfaceAppearance'),
              _value('skinVisibleTexture'),
              _value('skinToneEvenness'),
            ].whereType<String>().isEmpty
            ? null
            : [
                _value('skinSurfaceAppearance'),
                _value('skinVisibleTexture'),
                _value('skinToneEvenness'),
              ].whereType<String>().join(' · '),
        status: 'Self-reported descriptors',
        details: const [
          (
            'Scope',
            'Surface appearance descriptors only; no medical diagnosis is made.',
          ),
        ],
        actions: [_action('Edit body details', onPressed: _openBodyEditor)],
      ),
      _detailCard(
        id: 'haircare',
        icon: Icons.content_cut_rounded,
        title: 'Haircare practices',
        keyName: 'haircarePractices',
      ),
      _detailCard(
        id: 'beard-care',
        icon: Icons.spa_outlined,
        title: 'Beard care practices',
        keyName: 'beardCarePractices',
      ),
      _detailCard(
        id: 'products',
        icon: Icons.shopping_bag_outlined,
        title: 'Current products',
        keyName: 'currentProducts',
      ),
      ProfileCharacteristicCard(
        id: 'available-time',
        icon: Icons.schedule_rounded,
        title: 'Available grooming time',
        value: () {
          final minutes =
              _preference('dailyStylingMinutes') ??
              _preference('daily_styling_minutes');
          return minutes == null ? null : '$minutes minutes per day';
        }(),
        status: 'Customer-reported',
        actions: [
          _action(
            'Edit preferences',
            onPressed: () => context.pushNamed(RouteNames.profilePreferences),
          ),
        ],
      ),
      ProfileCharacteristicCard(
        id: 'grooming-goals',
        icon: Icons.track_changes,
        title: 'Grooming goals',
        value: goals.isEmpty
            ? (_preference('appearanceGoals') as String?)
            : goals
                  .map((g) => '${humanizeProfileKey(g.category)}: ${g.outcome}')
                  .join(' · '),
        status: 'Customer-authored',
        actions: [
          _action(
            'Edit goals',
            onPressed: () => context.pushNamed(RouteNames.profilePreferences),
          ),
        ],
      ),
      ProfileCharacteristicCard(
        id: 'grooming-restrictions',
        icon: Icons.block_outlined,
        title: 'Personal restrictions',
        value: restrictions.isEmpty ? null : restrictions,
        status: 'Customer-authored',
        actions: [
          _action(
            'Edit preferences',
            onPressed: () => context.pushNamed(RouteNames.profilePreferences),
          ),
        ],
      ),
    ];
  }

  List<Widget> _cards() => switch (widget.domain) {
    StyleDomain.hair => _hairCards(),
    StyleDomain.beard => _beardCards(),
    StyleDomain.colour => _colourCards(),
    StyleDomain.body => _bodyCards(),
    StyleDomain.grooming => _groomingCards(),
  };

  @override
  Widget build(BuildContext context) {
    return ProfileDomainPage(
      title: widget.domain.title,
      eyebrow: widget.domain.eyebrow,
      heading: widget.domain.heading,
      description: widget.domain.description,
      onBack: () => context.canPop()
          ? context.pop()
          : context.goNamed(RouteNames.profile),
      children: [
        if (!_authenticated) ...[
          ProfileCharacteristicCard(
            id: 'guest-boundary',
            icon: Icons.lock_outline,
            title: 'On this device',
            value: 'Sign in to sync your details and back them up.',
            status: 'Guest',
            actions: [_action('Sign in', onPressed: _signInNotice)],
          ),
        ],
        if (_message != null) ...[
          Text(
            _message!,
            style: FansivibeTypography.bodyMedium.copyWith(
              color: FansivibeColors.primary,
            ),
          ),
          const SizedBox(height: 8),
        ],
        if (_loading)
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 48),
            child: Center(child: CircularProgressIndicator()),
          )
        else if (_error != null)
          ProfileCharacteristicCard(
            id: 'load-error',
            icon: Icons.error_outline,
            title: 'Could not load information',
            value: _error,
            status: 'Error',
            actions: [_action('Retry', onPressed: () => _load())],
          )
        else
          ..._cards(),
      ],
    );
  }
}

class _DetailEditDialog extends StatefulWidget {
  const _DetailEditDialog({
    required this.title,
    required this.initialValue,
    required this.canRemove,
  });

  final String title;
  final String? initialValue;
  final bool canRemove;

  @override
  State<_DetailEditDialog> createState() => _DetailEditDialogState();
}

class _DetailEditDialogState extends State<_DetailEditDialog> {
  late final TextEditingController _controller = TextEditingController(
    text: widget.initialValue ?? '',
  );

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(widget.title),
      content: TextField(
        controller: _controller,
        maxLength: 500,
        decoration: const InputDecoration(
          hintText: 'Describe in your own words',
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancel'),
        ),
        if (widget.canRemove)
          TextButton(
            onPressed: () => Navigator.pop(context, (remove: true, text: null)),
            child: const Text('Remove'),
          ),
        FilledButton(
          onPressed: () {
            final text = _controller.text.trim();
            if (text.isEmpty) return;
            Navigator.pop(context, (remove: false, text: text));
          },
          child: const Text('Save'),
        ),
      ],
    );
  }
}

class _WeightDialog extends StatefulWidget {
  const _WeightDialog({required this.initialKg, required this.canRemove});

  final double? initialKg;
  final bool canRemove;

  @override
  State<_WeightDialog> createState() => _WeightDialogState();
}

class _WeightDialogState extends State<_WeightDialog> {
  static const _lbPerKg = 2.20462262;
  late final TextEditingController _controller = TextEditingController(
    text: widget.initialKg?.toStringAsFixed(1) ?? '',
  );
  bool _usePounds = false;
  String? _error;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _submit() {
    final entered = double.tryParse(_controller.text.trim());
    if (entered == null || !entered.isFinite || entered <= 0) {
      setState(() => _error = 'Enter a positive weight.');
      return;
    }
    final kg = _usePounds ? entered / _lbPerKg : entered;
    if (kg < 20 || kg > 400) {
      setState(() => _error = 'Weight must be between 20 and 400 kg.');
      return;
    }
    Navigator.pop(context, (
      remove: false,
      kg: double.parse(kg.toStringAsFixed(2)),
    ));
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Weight'),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Stored in kilograms. Pounds are converted for entry only.',
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _controller,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: InputDecoration(
              labelText: 'Weight',
              suffixText: _usePounds ? 'lb' : 'kg',
            ),
          ),
          const SizedBox(height: 8),
          SegmentedButton<bool>(
            segments: const [
              ButtonSegment(value: false, label: Text('kg')),
              ButtonSegment(value: true, label: Text('lb')),
            ],
            selected: {_usePounds},
            onSelectionChanged: (selection) =>
                setState(() => _usePounds = selection.first),
          ),
          if (_error != null) ...[
            const SizedBox(height: 8),
            Text(_error!, style: const TextStyle(color: FansivibeColors.error)),
          ],
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancel'),
        ),
        if (widget.canRemove)
          TextButton(
            onPressed: () => Navigator.pop(context, (remove: true, kg: null)),
            child: const Text('Remove'),
          ),
        FilledButton(onPressed: _submit, child: const Text('Save')),
      ],
    );
  }
}
