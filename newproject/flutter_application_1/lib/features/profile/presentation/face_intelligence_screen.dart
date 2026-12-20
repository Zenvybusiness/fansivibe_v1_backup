import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/current_appearance_editor.dart';
import 'package:fansivibe/features/profile/presentation/profile_attribute_options.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/user_session.dart';

/// Face Intelligence detail page.
///
/// Reviews existing supported characteristics only: it reads the
/// authoritative M2 profile and shared facial subjects, reuses existing
/// editors and attribute actions, and never creates new attributes.
class FaceIntelligenceScreen extends StatefulWidget {
  const FaceIntelligenceScreen({
    super.key,
    this.repository,
    this.fetchFacialProfile,
  });

  final UserProfileRepositoryImpl? repository;
  final Future<FacialProfileState?> Function()? fetchFacialProfile;

  @override
  State<FaceIntelligenceScreen> createState() => _FaceIntelligenceScreenState();
}

class _FaceIntelligenceScreenState extends State<FaceIntelligenceScreen> {
  late final UserProfileRepositoryImpl _repository =
      widget.repository ?? UserProfileRepositoryImpl();

  UserProfile? _profile;
  FacialProfileState? _facial;
  bool _loading = true;
  bool _busy = false;
  bool _refreshInFlight = false;
  String? _error;
  String? _message;

  bool get _authenticated =>
      AuthSession.isAuthenticated && !isGuestUser;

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
      _facial = null;
      _error = null;
      _message = null;
    });
    _load();
  }

  void _onProfileChanged() {
    if (!mounted || !_authenticated || _refreshInFlight) return;
    _refreshInFlight = true;
    _load(force: true).whenComplete(() => _refreshInFlight = false);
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
        if (!mounted || authVersion != AuthSession.authVersion.value) return;
        setState(() {
          _profile = null;
          _facial = null;
          _loading = false;
        });
        return;
      }
      final profile = await _repository.fetchProfile(forceRefresh: force);
      final facial = widget.fetchFacialProfile != null
          ? await widget.fetchFacialProfile!()
          : await _repository.fetchFacialProfile();
      if (!mounted || authVersion != AuthSession.authVersion.value) return;
      setState(() {
        _profile = profile;
        _facial = facial;
        _loading = false;
        _error = profile == null ? 'Could not load your face information.' : null;
      });
    } catch (_) {
      if (!mounted || authVersion != AuthSession.authVersion.value) return;
      setState(() {
        _loading = false;
        _error = 'Could not load your face information.';
      });
    }
  }

  String? _local(String key) {
    final map = LocalStorage.userProfile;
    return map[key] is String ? map[key] as String : null;
  }

  String? _styleValue(String key) {
    final profile = _profile;
    if (profile != null) {
      final scalar = profile.styleProfile.scalarValue(key);
      if (scalar != null) return scalar;
      return profile.styleProfile.appearanceValue(key)?.toString();
    }
    return _local(key) ?? LearningService.instance.face?.faceShape;
  }

  String? get _faceShape {
    final profile = _profile;
    if (profile != null && profile.isAuthoritativeServerProfile) {
      return profile.resolvedFaceShape;
    }
    return profile?.resolvedFaceShape ??
        LearningService.instance.face?.faceShape ??
        _local('faceShape');
  }

  UserAttributeProvenance? _provenance(String key) =>
      _profile?.attributeEvidence[key];

  FacialSubjectEvidence? _subject(String key) =>
      _facial?.profile.subjects[key];

  String _statusLabel(Object? evidence) {
    if (evidence is UserAttributeProvenance) {
      if (evidence.isUserProtected) return 'Confirmed';
      if (evidence.isPotentiallyOutdated) return 'Possibly outdated';
      if (evidence.isInsufficientEvidence) return 'Insufficient evidence';
      if (evidence.isEstimatedOrInferred) return 'Estimated · review';
      if (evidence.isUnknown) return 'Needs review';
      return 'Recorded';
    }
    if (evidence is FacialSubjectEvidence) {
      return switch (evidence.status) {
        'confirmed' => 'Confirmed',
        'estimated' => 'Estimated · review',
        'inferred' => 'Inferred · review',
        'insufficient_evidence' => 'Insufficient evidence',
        'outdated' => 'Possibly outdated',
        _ => 'Not assessed',
      };
    }
    return 'Not assessed';
  }

  String _formatValue(Object? value) {
    if (value == null) return 'Not assessed';
    if (value is Map) {
      final parts = <String>[];
      value.forEach((key, item) {
        if (item == null) return;
        final formatted = _formatValue(item);
        if (formatted == 'Not assessed') return;
        parts.add('${_human(key)}: $formatted');
      });
      return parts.isEmpty ? 'Not assessed' : parts.join(' · ');
    }
    if (value is List) {
      final parts = value.map(_formatValue).where((e) => e != 'Not assessed');
      return parts.isEmpty ? 'Not assessed' : parts.join(', ');
    }
    if (value is bool) return value ? 'Yes' : 'No';
    final text = value.toString().replaceAll('_', ' ').trim();
    return text.isEmpty ? 'Not assessed' : text;
  }

  String _human(Object? key) {
    final text = (key ?? '').toString();
    if (text.isEmpty) return '';
    final spaced = text
        .replaceAll('_', ' ')
        .replaceAllMapped(RegExp(r'([a-z])([A-Z])'), (m) => '${m[1]} ${m[2]}');
    return spaced[0].toUpperCase() + spaced.substring(1);
  }

  Future<void> _editFaceShape() async {
    final profile = _profile;
    if (!_authenticated || profile == null) {
      _signInNotice();
      return;
    }
    final current = _faceShape;
    final options = ProfileAttributeOptions.faceShapeOptions.entries
        .where((entry) => entry.value != null)
        .toList();
    var selected = options.any((entry) => entry.value == current)
        ? current
        : null;
    final picked = await showDialog<String>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) => AlertDialog(
          title: const Text('Face shape'),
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
              const SizedBox(height: FansivibeSpacing.md),
              DropdownButtonFormField<String>(
                initialValue: selected,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Face shape'),
                items: [
                  for (final option in options)
                    DropdownMenuItem(
                      value: option.value,
                      child: Text(option.key),
                    ),
                ],
                onChanged: (value) =>
                    setDialogState(() => selected = value),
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
          'faceShape': picked,
          'expectedVersion': profile.version,
        });
        result = updated == null
            ? ProfileAttributeActionResult.failed
            : ProfileAttributeActionResult.saved;
      } else {
        result = await _repository.applyAttributeAction(
          attribute: ProfileAttribute.faceShape,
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
        ProfileAttributeActionResult.saved => 'Face shape saved.',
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
          'Could not save face shape. Try again.',
      };
    });
    await _load(force: true);
  }

  Future<void> _editAppearanceDetails() async {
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

  void _signInNotice() {
    if (isGuestUser) {
      promptGuestSignIn(context, action: 'Sign in to save face details.');
    } else {
      _showMessage('Sign in to save face details.');
    }
  }

  void _showMessage(String text) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: FansivibeColors.surface,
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
                      vertical: FansivibeSpacing.sm,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Row(
                          children: [
                            IconButton(
                              tooltip: 'Back',
                              onPressed: () => context.canPop()
                                  ? context.pop()
                                  : context.goNamed(RouteNames.profile),
                              icon: const Icon(Icons.arrow_back),
                            ),
                            Expanded(
                              child: Text(
                                'Face Intelligence',
                                textAlign: TextAlign.center,
                                style: FansivibeTypography.titleLarge,
                              ),
                            ),
                            const SizedBox(width: 48),
                          ],
                        ),
                        const SizedBox(height: FansivibeSpacing.md),
                        Text(
                          'FACE INTELLIGENCE',
                          style: FansivibeTypography.labelSmall.copyWith(
                            color: FansivibeColors.primary,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 1.4,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'Understand your face',
                          style: FansivibeTypography.headlineMedium,
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Review, confirm and correct the characteristics already supported by your profile.',
                          style: FansivibeTypography.bodyMedium,
                        ),
                        const SizedBox(height: FansivibeSpacing.lg),
                        if (_message != null) ...[
                          Text(
                            _message!,
                            style: FansivibeTypography.bodyMedium.copyWith(
                              color: FansivibeColors.primary,
                            ),
                          ),
                          const SizedBox(height: FansivibeSpacing.sm),
                        ],
                        if (_loading)
                          const Padding(
                            padding: EdgeInsets.symmetric(vertical: 48),
                            child: Center(child: CircularProgressIndicator()),
                          )
                        else if (_error != null)
                          _ErrorCard(message: _error!, onRetry: () => _load())
                        else ...[
                          if (!_authenticated) ...[
                            _GuestNotice(onSignIn: _signInNotice),
                            const SizedBox(height: FansivibeSpacing.md),
                          ],
                          _characteristicCard(
                            id: 'face-shape',
                            icon: Icons.face_outlined,
                            title: 'Face shape',
                            value: _faceShape,
                            status: _statusLabel(_provenance('faceShape') ?? _subject('face_shape')),
                            actions: [
                              _action(
                                'Review / correct',
                                onPressed: _busy ? null : _editFaceShape,
                              ),
                              _action('Face scan', onPressed: _openFaceScan),
                            ],
                          ),
                          _facialSubjectCard(
                            id: 'face-proportions',
                            icon: Icons.aspect_ratio_rounded,
                            title: 'Face proportions',
                            subjectKey: 'face_proportions',
                            actions: [_action('Face scan', onPressed: _openFaceScan)],
                          ),
                          _manualFieldCard(
                            id: 'forehead',
                            icon: Icons.vertical_align_top_rounded,
                            title: 'Forehead',
                            keyName: 'foreheadHeightCategory',
                          ),
                          _manualFieldCard(
                            id: 'jawline',
                            icon: Icons.rounded_corner_rounded,
                            title: 'Jawline',
                            keyName: 'jawlineShape',
                          ),
                          _manualFieldCard(
                            id: 'chin',
                            icon: Icons.keyboard_arrow_down_rounded,
                            title: 'Chin',
                            keyName: 'chinShape',
                          ),
                          _manualFieldCard(
                            id: 'cheekbones',
                            icon: Icons.change_history_rounded,
                            title: 'Cheekbones',
                            keyName: 'cheekboneProminence',
                          ),
                          _facialSubjectCard(
                            id: 'facial-features',
                            icon: Icons.visibility_outlined,
                            title: 'Facial features',
                            subjectKey: 'facial_landmarks',
                            extraSubjectKey: 'facial_symmetry',
                            actions: [_action('Face scan', onPressed: _openFaceScan)],
                          ),
                          _assessmentQualityCard(),
                        ],
                        const SizedBox(height: FansivibeSpacing.lg),
                        Text(
                          'Your characteristics help guide recommendations. They do not restrict what you can wear.',
                          style: FansivibeTypography.bodyMedium,
                        ),
                        const SizedBox(height: FansivibeSpacing.lg),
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

  void _openFaceScan() => context.pushNamed(RouteNames.hairstyle);

  Widget _action(String label, {VoidCallback? onPressed}) => TextButton(
    onPressed: onPressed,
    child: Text(label),
  );

  Widget _manualFieldCard({
    required String id,
    required IconData icon,
    required String title,
    required String keyName,
  }) {
    return _characteristicCard(
      id: id,
      icon: icon,
      title: title,
      value: _styleValue(keyName),
      status: _statusLabel(_provenance(keyName)),
      actions: [
        _action(
          'Edit',
          onPressed: _authenticated ? _editAppearanceDetails : _signInNotice,
        ),
      ],
    );
  }

  Widget _facialSubjectCard({
    required String id,
    required IconData icon,
    required String title,
    required String subjectKey,
    String? extraSubjectKey,
    List<Widget> actions = const [],
  }) {
    final subject = _subject(subjectKey);
    final extra = extraSubjectKey == null ? null : _subject(extraSubjectKey);
    final value = subject == null && extra == null
        ? 'Not assessed'
        : [subject, extra]
              .whereType<FacialSubjectEvidence>()
              .map((e) => _formatValue(e.value))
              .where((e) => e != 'Not assessed')
              .join(' · ');
    return _characteristicCard(
      id: id,
      icon: icon,
      title: title,
      value: value.isEmpty ? null : value,
      status: _statusLabel(subject ?? extra),
      details: _evidenceDetails(subject, extra),
      actions: actions,
    );
  }

  List<(String, String)> _evidenceDetails(
    FacialSubjectEvidence? subject, [
    FacialSubjectEvidence? extra,
  ]) {
    final evidence = subject ?? extra;
    if (evidence == null) return const [];
    return [
      ('Source', evidence.source),
      ('Confidence', evidence.confidence?.toStringAsFixed(2) ?? 'Not reported'),
      ('Evidence quality', _human(evidence.evidenceQuality)),
      (
        'Assessed',
        evidence.analysisTimestamp ?? 'Unknown (freshness unverified)',
      ),
      ('Confirmed by you', evidence.confirmedByUser ? 'Yes' : 'No'),
      if (evidence.limitations.isNotEmpty)
        ('Limitations', evidence.limitations.join('; ')),
    ];
  }

  Widget _assessmentQualityCard() {
    final face = _subject('face_shape');
    final provenance = _provenance('faceShape');
    final details = <(String, String)>[
      ('Facial source', face?.source ?? 'No facial assessment available'),
      ('Facial state', _statusLabel(face)),
      (
        'Facial confidence',
        face?.confidence?.toStringAsFixed(2) ?? 'Not reported',
      ),
      (
        'Evidence quality',
        face == null ? 'Not reported' : _human(face.evidenceQuality),
      ),
      (
        'Assessed at',
        face?.analysisTimestamp ?? 'Unknown (freshness unverified)',
      ),
      if (provenance != null) ...[
        ('Profile source', provenance.source),
        ('Profile state', _statusLabel(provenance)),
        ('Profile observed at', provenance.observedAt ?? 'Not reported'),
        ('Profile confirmed at', provenance.confirmedAt ?? 'Not confirmed'),
      ],
      if (face != null && face.limitations.isNotEmpty)
        ('Limitations', face.limitations.join('; ')),
    ];
    return _characteristicCard(
      id: 'assessment-quality',
      icon: Icons.verified_outlined,
      title: 'Assessment quality',
      value: face == null && provenance == null
          ? 'No assessment yet'
          : 'Source, state and uncertainty are shown separately',
      status: null,
      details: details,
      actions: [_action('Face scan', onPressed: _openFaceScan)],
    );
  }

  Widget _characteristicCard({
    required String id,
    required IconData icon,
    required String title,
    required String? value,
    required String? status,
    List<(String, String)> details = const [],
    List<Widget> actions = const [],
  }) {
    return Container(
      key: ValueKey('face-characteristic-$id'),
      margin: const EdgeInsets.only(bottom: FansivibeSpacing.sm + 4),
      padding: const EdgeInsets.all(FansivibeSpacing.md),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.mdBorder,
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: FansivibeColors.primaryContainer,
                  borderRadius: FansivibeRadius.smdBorder,
                ),
                child: Icon(icon, color: FansivibeColors.primary, size: 20),
              ),
              const SizedBox(width: FansivibeSpacing.sm + 4),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(title, style: FansivibeTypography.titleLarge),
                    const SizedBox(height: 2),
                    Text(
                      value ?? 'Not assessed',
                      style: FansivibeTypography.bodyMedium.copyWith(
                        color: FansivibeColors.onSurface,
                      ),
                    ),
                    if (status != null) ...[
                      const SizedBox(height: 6),
                      // Stacked rather than trailing so long states wrap
                      // instead of overflowing at narrow widths or large text.
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 3,
                        ),
                        decoration: BoxDecoration(
                          color: FansivibeColors.surfaceContainer,
                          borderRadius: FansivibeRadius.fullBorder,
                          border: Border.all(
                            color: FansivibeColors.outlineVariant,
                          ),
                        ),
                        child: Text(
                          status,
                          style: FansivibeTypography.labelSmall.copyWith(
                            fontSize: 10,
                            color: FansivibeColors.secondary,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
          if (details.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.sm + 4),
            for (final detail in details)
              Padding(
                padding: const EdgeInsets.only(bottom: 3),
                child: Text(
                  '${detail.$1}: ${detail.$2}',
                  style: FansivibeTypography.bodyMedium.copyWith(fontSize: 12),
                ),
              ),
          ],
          if (actions.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.xs),
            Wrap(spacing: 4, children: actions),
          ],
        ],
      ),
    );
  }
}

class _ErrorCard extends StatelessWidget {
  const _ErrorCard({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(FansivibeSpacing.md),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.baseBorder,
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(message, style: FansivibeTypography.bodyMedium),
          const SizedBox(height: FansivibeSpacing.sm),
          TextButton(onPressed: onRetry, child: const Text('Retry')),
        ],
      ),
    );
  }
}

class _GuestNotice extends StatelessWidget {
  const _GuestNotice({required this.onSignIn});

  final VoidCallback onSignIn;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(FansivibeSpacing.md),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.baseBorder,
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.lock_outline, color: FansivibeColors.primary),
              const SizedBox(width: FansivibeSpacing.sm + 4),
              Expanded(
                child: Text(
                  'On this device only. Sign in to sync face details and back them up.',
                  style: FansivibeTypography.bodyMedium,
                ),
              ),
            ],
          ),
          Align(
            alignment: Alignment.centerRight,
            child: TextButton(onPressed: onSignIn, child: const Text('Sign in')),
          ),
        ],
      ),
    );
  }
}
