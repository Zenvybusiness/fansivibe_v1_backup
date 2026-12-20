import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/privacy_information.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/learning_controls_section.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/user_session.dart';

/// Personal data and privacy: transparency, personalization controls, data
/// access and handoffs to existing correction/removal/erasure surfaces.
class PrivacyScreen extends StatefulWidget {
  const PrivacyScreen({super.key, this.repository});

  final UserProfileRepositoryImpl? repository;

  @override
  State<PrivacyScreen> createState() => _PrivacyScreenState();
}

class _PrivacyScreenState extends State<PrivacyScreen> {
  late final UserProfileRepositoryImpl _repository =
      widget.repository ?? UserProfileRepositoryImpl();

  UserProfile? _profile;
  bool _loading = true;
  String? _error;
  bool _exporting = false;
  bool _savingPrivacy = false;

  Future<void> _manageAssessments() async {
    final account = AuthSession.authVersion.value;
    try {
      final records = await _repository.assessmentRecords();
      if (!mounted || account != AuthSession.authVersion.value) return;
      final selected = await showDialog<String>(context: context, builder: (context) => AlertDialog(
        title: const Text('Appearance assessments'),
        content: SizedBox(width: 400, child: SingleChildScrollView(child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (records.isEmpty) const Text('No available image assessments.'),
            for (final record in records)
              ListTile(title: Text('${record['run_type']} assessment'),
                subtitle: Text('${record['created_at'] ?? 'Date unknown'}'),
                onTap: () => Navigator.pop(context, record['run_id'] as String)),
          ],
        ))),
        actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel'))],
      ));
      if (!mounted || selected == null || account != AuthSession.authVersion.value) return;
      final confirmed = await showDialog<bool>(context: context, builder: (context) => AlertDialog(
        title: const Text('Remove assessment?'),
        content: const Text('Remove this assessment and its unconfirmed dependent values. Independently confirmed characteristics and original photo references remain.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
          TextButton(onPressed: () => Navigator.pop(context, true), child: const Text('Remove')),
        ],
      ));
      if (!mounted || confirmed != true || account != AuthSession.authVersion.value) return;
      final success = await _repository.removeAssessment(selected, _profile!.version);
      if (!mounted || account != AuthSession.authVersion.value) return;
      await _load(force: true);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(
        success ? 'Assessment removed.' : 'Assessment could not be removed. Review and retry.',
      )));
    } catch (_) {
      if (mounted && account == AuthSession.authVersion.value) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Assessment management unavailable.')));
      }
    }
  }

  bool _permission(String key) {
    final value = _profile?.preferences['privacy_controls'];
    return value == null || (value is Map && value[key] == true);
  }

  Future<void> _savePrivacy({bool? persistent, bool? crossTab}) async {
    final profile = _profile;
    if (!_authenticated || _savingPrivacy || profile == null || !profile.hasServerVersion) return;
    final account = AuthSession.authVersion.value;
    setState(() => _savingPrivacy = true);
    try {
      final result = await _repository.updatePrivacyControls(
        expectedVersion: profile.version,
        persistent: persistent ?? _permission('persistentPersonalization'),
        crossTab: crossTab ?? _permission('crossTabPersonalization'),
      );
      if (!mounted || account != AuthSession.authVersion.value) return;
      if (result.profile != null) {
        setState(() => _profile = result.profile);
      } else {
        if (result.status == 409) await _load(force: true);
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(
          result.status == 409 ? 'Your profile changed. Review the current controls and retry.' : 'Could not save permissions. Please retry.',
        )));
      }
    } finally {
      if (mounted) setState(() => _savingPrivacy = false);
    }
  }

  bool get _authenticated => AuthSession.isAuthenticated && !isGuestUser;

  @override
  void initState() {
    super.initState();
    UserSession.profileVersion.addListener(_onProfileChanged);
    AuthSession.authVersion.addListener(_onAuthChanged);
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
    setState(() => _profile = null);
    _load();
  }

  void _onProfileChanged() {
    if (!mounted || !_authenticated) return;
    _load(force: true);
  }

  Future<void> _load({bool force = false}) async {
    final authVersion = AuthSession.authVersion.value;
    if (mounted) setState(() => _loading = true);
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

  Future<void> _copyProfileData() async {
    if (!_authenticated || _exporting) return;
    final authVersion = AuthSession.authVersion.value;
    setState(() => _exporting = true);
    try {
      final data = await _repository.exportPersonalData();
      if (!mounted || !_authenticated || authVersion != AuthSession.authVersion.value) return;
      await Clipboard.setData(ClipboardData(
        text: const JsonEncoder.withIndent('  ').convert(data),
      ));
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Personal data export copied as JSON, including its scope.')),
      );
    } catch (_) {
      if (!mounted || authVersion != AuthSession.authVersion.value) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Export failed. Nothing was copied. Please retry.')),
      );
    } finally {
      if (mounted) setState(() => _exporting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final profile = _profile;
    final style = profile?.styleProfile;
    final assessed = [
      style?.faceShape,
      style?.skinTone,
      style?.bodyType,
      style?.styleType,
    ].where((value) => value != null && value.trim().isNotEmpty).length;
    final preferenceGroups =
        (profile?.preferences['explicit_style_preferences'] as Map?)
            ?.values
            .where((value) => value is List && value.isNotEmpty)
            .length ??
        0;
    final measurements = UserStyleProfile.measurementFields
        .where((key) => style?.appearanceValue(key) != null)
        .length;
    final lifestyle = (profile?.preferences['lifestyle'] as Map?)
            ?.values
            .where((value) => value is List ? value.isNotEmpty : value != null)
            .length ??
        0;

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
                                'Personal Data & Privacy',
                                textAlign: TextAlign.center,
                                style: FansivibeTypography.titleLarge,
                              ),
                            ),
                            const SizedBox(width: 48),
                          ],
                        ),
                        const SizedBox(height: FansivibeSpacing.md),
                        Text(
                          'YOUR INFORMATION',
                          style: FansivibeTypography.labelSmall.copyWith(
                            color: FansivibeColors.primary,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 1.4,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'Understand and control your data',
                          style: FansivibeTypography.headlineMedium,
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Review what is stored, how it is used, and what you can change.',
                          style: FansivibeTypography.bodyMedium,
                        ),
                        const SizedBox(height: FansivibeSpacing.lg),
                        if (_loading)
                          const Padding(
                            padding: EdgeInsets.symmetric(vertical: 40),
                            child: Center(child: CircularProgressIndicator()),
                          )
                        else if (_error != null)
                          _card(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(_error!),
                                TextButton(
                                  onPressed: () => _load(),
                                  child: const Text('Retry'),
                                ),
                              ],
                            ),
                          )
                        else if (!_authenticated)
                          _card(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'You are browsing on this device.',
                                  style: FansivibeTypography.titleLarge,
                                ),
                                const Text(
                                  'Sign in to review account information and manage personalization.',
                                ),
                                Align(
                                  alignment: Alignment.centerRight,
                                  child: TextButton(
                                    onPressed: () => promptGuestSignIn(
                                      context,
                                      action: 'Sign in to manage privacy.',
                                    ),
                                    child: const Text('Sign in'),
                                  ),
                                ),
                              ],
                            ),
                          )
                        else ...[
                          _card(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'What is stored',
                                  style: FansivibeTypography.titleLarge,
                                ),
                                const SizedBox(height: 6),
                                _row('Account name', profile?.displayName),
                                _row(
                                  'Style DNA values',
                                  '$assessed of 4 primary values',
                                ),
                                _row('Preference groups', '$preferenceGroups set'),
                                _row(
                                  'Goals',
                                  '${profile?.structuredGoals.length ?? 0} saved',
                                ),
                                _row('Measurements', '$measurements saved'),
                                _row('Lifestyle fields', '$lifestyle set'),
                                if (profile != null)
                                  ExpansionTile(
                                    tilePadding: EdgeInsets.zero,
                                    title: const Text('Review individual information'),
                                    children: [
                                      for (final item in privacyInformation(profile))
                                        ExpansionTile(
                                          title: Text(item.name),
                                          subtitle: Text(item.value, maxLines: 2, overflow: TextOverflow.ellipsis),
                                          children: [
                                            SelectableText(item.value),
                                            Text(item.details),
                                          ],
                                        ),
                                      TextButton(
                                        onPressed: () => context.pushNamed(RouteNames.profileStyleDna),
                                        child: const Text('Review and correct Style DNA'),
                                      ),
                                      TextButton(
                                        onPressed: () => context.pushNamed(RouteNames.profilePreferences),
                                        child: const Text('Review and correct preferences'),
                                      ),
                                    ],
                                  ),
                                const SizedBox(height: 4),
                                Text(
                                  'Saved looks, plans, executions and outcomes are owned by their own records and managed in their screens.',
                                  style: FansivibeTypography.bodyMedium.copyWith(
                                    fontSize: 12,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          _card(child: Column(children: [
                            SwitchListTile.adaptive(
                              contentPadding: EdgeInsets.zero,
                              title: const Text('Persistent personalization'),
                              subtitle: const Text('Use saved personal context in supported recommendations. Your records remain available to review.'),
                              value: _permission('persistentPersonalization'),
                              onChanged: _savingPrivacy ? null : (value) => _savePrivacy(persistent: value),
                            ),
                            SwitchListTile.adaptive(
                              contentPadding: EdgeInsets.zero,
                              title: const Text('Cross-tab personalization'),
                              subtitle: const Text('Reuse personal context across supported styling journeys. Current-task inputs remain available.'),
                              value: _permission('crossTabPersonalization'),
                              onChanged: _savingPrivacy ? null : (value) => _savePrivacy(crossTab: value),
                            ),
                            const Text('These permissions do not authorize personal-data AI training. Photo assessment permission is requested in its assessment flow.'),
                          ])),
                          LearningControlsSection(
                            repository: _repository,
                            profile: profile,
                            profileLoading: _loading,
                            onProfile: (updated) =>
                                setState(() => _profile = updated),
                          ),
                          const SizedBox(height: FansivibeSpacing.md),
                          _card(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'Access your data',
                                  style: FansivibeTypography.titleLarge,
                                ),
                                const Text(
                                  'Export your account records, profile, looks, plans, outcomes and supported history as JSON. The export lists its scope and exclusions. Image files, credentials, backups and external processor records are not included.',
                                ),
                                Align(
                                  alignment: Alignment.centerRight,
                                  child: TextButton.icon(
                                    onPressed: _exporting ? null : _copyProfileData,
                                    icon: const Icon(Icons.copy_all_outlined),
                                    label: Text(_exporting ? 'Preparing export…' : 'Copy personal data export'),
                                  ),
                                ),
                              ],
                            ),
                          ),
                          _card(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'Photos and assessments',
                                  style: FansivibeTypography.titleLarge,
                                ),
                                const Text(
                                  'Original appearance photos cannot currently be deleted individually. New saved appearance photo collection is unavailable. You can remove an assessment and keep independently confirmed characteristics.',
                                ),
                                const Text('Username editing and profile photo upload are temporarily unavailable. Your existing identity and initials remain available.'),
                                TextButton(onPressed: _manageAssessments, child: const Text('Manage assessments')),
                                Wrap(
                                  spacing: 4,
                                  children: [
                                    TextButton(
                                      onPressed: () => context.pushNamed(
                                        RouteNames.profileStyleDna,
                                      ),
                                      child: const Text('Style DNA'),
                                    ),
                                    TextButton(
                                      onPressed: () => context.pushNamed(
                                        RouteNames.profileSettings,
                                      ),
                                      child: const Text('Account settings'),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          ),
                          _card(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'Correct or remove information',
                                  style: FansivibeTypography.titleLarge,
                                ),
                                const Text(
                                  'Each record has its own lifecycle. Removal, learning reset, evidence withdrawal and permanent deletion are different.',
                                ),
                                Wrap(
                                  spacing: 4,
                                  children: [
                                    TextButton(
                                      onPressed: () => context.pushNamed(
                                        RouteNames.profilePreferences,
                                      ),
                                      child: const Text('Preferences'),
                                    ),
                                    TextButton(
                                      onPressed: () => context.pushNamed(
                                        RouteNames.profileSavedLooks,
                                      ),
                                      child: const Text('Saved Looks'),
                                    ),
                                    TextButton(
                                      onPressed: () => context.pushNamed(
                                        RouteNames.profileMyPlans,
                                      ),
                                      child: const Text('My Plans'),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          ),
                          _card(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'Account',
                                  style: FansivibeTypography.titleLarge,
                                ),
                                const Text(
                                  'Sign out or delete your account from settings. Deletion is confirmed only after the backend responds, and backup or external-processor retention cannot be confirmed here.',
                                ),
                                Align(
                                  alignment: Alignment.centerRight,
                                  child: TextButton(
                                    onPressed: () => context.pushNamed(
                                      RouteNames.profileSettings,
                                    ),
                                    child: const Text('Open account settings'),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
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

  Widget _row(String label, String? value) => Padding(
    padding: const EdgeInsets.only(bottom: 4),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SizedBox(
          width: 140,
          child: Text(
            label,
            style: FansivibeTypography.bodyMedium.copyWith(
              color: FansivibeColors.onSurface,
              fontWeight: FontWeight.w700,
            ),
          ),
        ),
        Expanded(
          child: Text(
            value ?? 'Unknown',
            style: FansivibeTypography.bodyMedium,
          ),
        ),
      ],
    ),
  );

  Widget _card({required Widget child}) => Container(
    margin: const EdgeInsets.only(bottom: FansivibeSpacing.sm + 4),
    padding: const EdgeInsets.all(FansivibeSpacing.md),
    decoration: BoxDecoration(
      color: FansivibeColors.surfaceContainerLow,
      borderRadius: FansivibeRadius.mdBorder,
      border: Border.all(color: FansivibeColors.outlineVariant),
    ),
    child: child,
  );
}
