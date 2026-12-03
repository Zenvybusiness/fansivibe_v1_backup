import 'package:flutter/material.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';

class LearningControlsSection extends StatefulWidget {
  const LearningControlsSection({
    super.key,
    required this.repository,
    required this.profile,
    required this.onProfile,
    this.profileLoading = false,
  });

  final LearningControlRepository repository;
  final UserProfile? profile;
  final ValueChanged<UserProfile> onProfile;
  final bool profileLoading;

  @override
  State<LearningControlsSection> createState() =>
      _LearningControlsSectionState();
}

class _LearningControlsSectionState extends State<LearningControlsSection> {
  final _account = AuthSession.authVersion.value;
  UserProfile? _accepted;
  bool _busy = false;
  String? _notice;

  bool get _active =>
      mounted &&
      AuthSession.isAuthenticated &&
      _account == AuthSession.authVersion.value;

  UserProfile? get _profile {
    final incoming = widget.profile;
    final accepted = _accepted;
    return incoming != null && incoming.version > (accepted?.version ?? -1)
        ? incoming
        : accepted ?? incoming;
  }

  Future<void> _refresh({String? notice}) async {
    _notice = notice;
    final profile = await widget.repository.fetchLearningControls();
    if (!_active) return;
    if (profile?.learningControls == null || !profile!.hasServerVersion) {
      setState(() => _notice = 'Could not load learning controls. Try again.');
      return;
    }
    setState(() => _accepted = profile);
    widget.onProfile(profile);
  }

  Future<void> _run({LearningControlAction? action}) async {
    if (!_active || _busy) return;
    final version = _profile?.version;
    final confirms =
        action == LearningControlAction.resetEvidence ||
        action == LearningControlAction.resetDismissals;
    setState(() {
      _busy = !confirms;
      _notice = null;
    });
    try {
      if (action == null || version == null) {
        await _refresh();
        return;
      }
      if (action == LearningControlAction.resetEvidence ||
          action == LearningControlAction.resetDismissals) {
        final evidence = action == LearningControlAction.resetEvidence;
        final confirmed = await showDialog<bool>(
          context: context,
          builder: (context) => AlertDialog(
            title: Text(
              evidence
                  ? 'Reset behavioral learning?'
                  : 'Reset dismissed suggestions?',
            ),
            content: Text(
              evidence
                  ? 'Older evidence will stop influencing supported personalization. '
                        'Your explicit preferences, appearance, goals, lifestyle, budget, time settings, '
                        'wardrobe, favorites, saved looks and activity stay available.'
                  : 'Previously dismissed suggestions may return if they still qualify. '
                        'Your explicit preferences and removed values stay protected.',
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(context, false),
                child: const Text('Cancel'),
              ),
              FilledButton(
                onPressed: () => Navigator.pop(context, true),
                child: const Text('Reset'),
              ),
            ],
          ),
        );
        if (!_active || confirmed != true) return;
      }
      setState(() => _busy = true);
      final result = await widget.repository.updateLearningControls(
        action: action,
        expectedVersion: version,
      );
      if (!_active) return;
      final profile = result.profile;
      if (profile?.learningControls != null && profile!.hasServerVersion) {
        setState(() {
          _accepted = profile;
          _notice = switch (action) {
            LearningControlAction.enable => 'Behavioral learning enabled.',
            LearningControlAction.disable => 'Behavioral learning disabled.',
            LearningControlAction.resetEvidence => 'Behavioral learning reset.',
            LearningControlAction.resetDismissals =>
              'Dismissed suggestions reset.',
          };
        });
        widget.onProfile(profile);
      } else if (result.status == 409) {
        await _refresh(
          notice: 'Your profile changed. Review the current controls.',
        );
      } else {
        setState(() => _notice = 'Could not save the change. Try again.');
      }
    } catch (_) {
      if (_active) {
        setState(() => _notice = 'Could not reach the server. Try again.');
      }
    } finally {
      if (_active) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!_active) return const SizedBox.shrink();
    final profile = _profile;
    final control = profile?.hasServerVersion == true
        ? profile?.learningControls
        : null;
    return FansivibeCard(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Learning & personalization',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const Text(
              'Controls preference suggestions and supported personalization based on your activity. '
              'Explicit preferences stay in use. Re-enabling starts with newer evidence.',
            ),
            if (_busy || widget.profileLoading)
              const LinearProgressIndicator(
                semanticsLabel: 'Checking learning controls',
              ),
            if (control != null) ...[
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: const Text('Behavioral learning'),
                value: control.enabled,
                onChanged: _busy
                    ? null
                    : (enabled) => _run(
                        action: enabled
                            ? LearningControlAction.enable
                            : LearningControlAction.disable,
                      ),
              ),
              TextButton(
                onPressed: _busy
                    ? null
                    : () => _run(action: LearningControlAction.resetEvidence),
                child: const Text('Reset behavioral learning'),
              ),
              TextButton(
                onPressed: _busy
                    ? null
                    : () => _run(action: LearningControlAction.resetDismissals),
                child: const Text('Reset dismissed suggestions'),
              ),
            ] else if (!widget.profileLoading && !_busy)
              const Text('Learning controls are unavailable.'),
            TextButton(
              onPressed: _busy ? null : () => _run(),
              child: const Text('Refresh learning controls'),
            ),
            if (_notice != null) Text(_notice!),
          ],
        ),
      ),
    );
  }
}
