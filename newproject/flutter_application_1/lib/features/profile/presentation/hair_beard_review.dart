import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:flutter/material.dart';

const _labels = {
  'hairType': 'Hair type',
  'hairDensity': 'Hair density',
  'hairLengthCategory': 'Hair length',
  'hairColor': 'Hair color',
  'hairlineBoundaryShape': 'Hairline contour',
  'beardPresent': 'Beard presence',
  'beardDensity': 'Beard density',
  'beardColor': 'Beard color',
  'beardLengthCategory': 'Beard length',
};
const _beardDetails = {
  'currentBeardStyleId',
  'beardDensity',
  'beardColor',
  'beardLengthCategory',
};

class HairBeardReviewButton extends StatefulWidget {
  const HairBeardReviewButton({
    super.key,
    this.runId,
    this.observations,
    this.repository,
  });

  final String? runId;
  final Object? observations;
  final UserProfileRepositoryImpl? repository;

  @override
  State<HairBeardReviewButton> createState() => _HairBeardReviewButtonState();
}

class _HairBeardReviewButtonState extends State<HairBeardReviewButton> {
  final _resultAccount = AuthSession.authVersion.value;

  @override
  Widget build(BuildContext context) {
    final raw = widget.observations;
    final runId = widget.runId;
    if (raw is! Map || runId == null || runId.isEmpty) {
      return const SizedBox.shrink();
    }
    final eligible = <String, UserAttributeProvenance>{};
    for (final key in _labels.keys) {
      final item = raw[key];
      if (item is Map<String, dynamic> &&
          item['source_run_id'] == runId &&
          item['status'] == 'estimated' &&
          (key == 'beardPresent'
              ? item['value'] is bool
              : item['value'] is String)) {
        eligible[key] = UserAttributeProvenance.fromJson(item);
      }
    }
    if (eligible.isEmpty) return const SizedBox.shrink();
    return ValueListenableBuilder(
      valueListenable: AuthSession.authVersion,
      builder: (context, version, _) {
        if (version != _resultAccount ||
            !AuthSession.isAuthenticated ||
            isGuestUser) {
          return const SizedBox.shrink();
        }
        return OutlinedButton(
          onPressed: () => showDialog<void>(
            context: context,
            builder: (_) => _ReviewDialog(
              runId: runId,
              observations: eligible,
              repository: widget.repository ?? UserProfileRepositoryImpl(),
            ),
          ),
          child: const Text('Review hair and beard estimates'),
        );
      },
    );
  }
}

class _ReviewDialog extends StatefulWidget {
  const _ReviewDialog({
    required this.runId,
    required this.observations,
    required this.repository,
  });

  final String runId;
  final Map<String, UserAttributeProvenance> observations;
  final UserProfileRepositoryImpl repository;

  @override
  State<_ReviewDialog> createState() => _ReviewDialogState();
}

class _ReviewDialogState extends State<_ReviewDialog> {
  final _selected = <String, Object>{};
  final _account = AuthSession.authVersion.value;
  UserProfile? _profile;
  bool _busy = true;
  bool _accountChanged = false;
  String? _message;

  @override
  void initState() {
    super.initState();
    AuthSession.authVersion.addListener(_invalidate);
    _load();
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_invalidate);
    super.dispose();
  }

  void _invalidate() => setState(() => _accountChanged = true);
  bool get _active => mounted && _account == AuthSession.authVersion.value;

  Future<void> _load() async {
    setState(() {
      _busy = true;
      _profile = null;
      _selected.clear();
      _message = null;
    });
    final profile = await widget.repository.fetchProfile(forceRefresh: true);
    if (!_active) return;
    setState(() {
      _busy = false;
      if (profile == null ||
          !profile.hasServerVersion ||
          profile.isLocalFallback) {
        _message = 'Could not load your current profile.';
      } else {
        _profile = profile;
      }
    });
  }

  Object? _current(String key) =>
      _profile?.styleProfile.scalarValue(key) ??
      _profile?.styleProfile.appearanceValue(key);

  String _label(Object? value, String key) {
    if (value == null) return 'Not set';
    if (value is bool) return value ? 'Yes' : 'No';
    return _profile?.currentAppearanceOptions[key]?[value] ??
        value.toString().replaceAll('_', ' ');
  }

  Future<void> _save() async {
    final profile = _profile;
    if (_busy || !_active || profile == null || _selected.isEmpty) return;
    final effectiveBeard =
        _selected['beardPresent'] ?? _current('beardPresent');
    if (effectiveBeard == false && _beardDetails.any(_selected.containsKey)) {
      setState(
        () => _message =
            'Choose beard presence Yes or deselect the beard details.',
      );
      return;
    }
    setState(() {
      _busy = true;
      _message = null;
    });
    var clearConfirmed = false;
    if (_selected['beardPresent'] == false &&
        _beardDetails.any((key) => _current(key) != null)) {
      clearConfirmed =
          await showDialog<bool>(
            context: context,
            builder: (context) => AlertDialog(
              title: const Text('Remove current beard details?'),
              content: const Text(
                'Saving No will clear your current beard style, density, color and length.',
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.pop(context, false),
                  child: const Text('Cancel'),
                ),
                TextButton(
                  onPressed: () => Navigator.pop(context, true),
                  child: const Text('Remove details'),
                ),
              ],
            ),
          ) ==
          true;
      if (!_active) return;
      if (!clearConfirmed) {
        setState(() => _busy = false);
        return;
      }
    }
    final accepted = await widget.repository.reviewHairBeard(
      runId: widget.runId,
      expectedVersion: profile.version,
      confirmBeardClear: clearConfirmed,
      selections: _selected.map(
        (key, value) => MapEntry(
          key,
          value == widget.observations[key]!.value ? null : value,
        ),
      ),
    );
    if (!_active) return;
    setState(() {
      _busy = false;
      _profile = accepted;
      if (accepted != null) _selected.clear();
      _message = accepted == null
          ? 'Could not save. Reload your profile and review the estimates again. Older scans may require a new photo.'
          : 'Selected details saved to your profile.';
    });
  }

  Widget _observation(String key, UserAttributeProvenance evidence) {
    final value = evidence.value;
    final selected = _selected[key];
    final options = <Object, String>{
      if (key == 'beardPresent') ...{true: 'Yes', false: 'No'},
      ...?_profile?.currentAppearanceOptions[key],
    };
    options.putIfAbsent(value, () => _label(value, key));
    final current = _current(key);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        CheckboxListTile(
          contentPadding: EdgeInsets.zero,
          title: Text(_labels[key]!),
          subtitle: Text(
            'Image estimate: ${_label(value, key)}\n'
            'Current profile: ${_label(current, key)}'
            '${current != null && current != value ? ' (different)' : ''}\n'
            'Confidence: Unknown\n${evidence.limitations.join(' ')}',
          ),
          value: selected != null,
          onChanged: _busy
              ? null
              : (checked) => setState(() {
                  if (checked == true) {
                    _selected[key] = value;
                  } else {
                    _selected.remove(key);
                  }
                }),
        ),
        if (selected != null)
          DropdownButtonFormField<Object>(
            key: ValueKey('$key:$selected'),
            initialValue: selected,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Value to save'),
            items: [
              for (final choice in options.entries)
                DropdownMenuItem(value: choice.key, child: Text(choice.value)),
            ],
            onChanged: _busy
                ? null
                : (option) {
                    if (option != null) setState(() => _selected[key] = option);
                  },
          ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('Review hair and beard estimates'),
    content: SizedBox(
      width: 450,
      child: _accountChanged
          ? const Text('Your account changed. Close this review.')
          : _profile == null
          ? Text(_busy ? 'Loading current profile…' : _message ?? '')
          : ListView(
              shrinkWrap: true,
              children: [
                for (final entry in widget.observations.entries)
                  _observation(entry.key, entry.value),
                if (_message != null)
                  Semantics(liveRegion: true, child: Text(_message!)),
              ],
            ),
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: const Text('Close'),
      ),
      if (!_accountChanged && !_busy && _profile == null)
        TextButton(onPressed: _load, child: const Text('Reload profile')),
      if (!_accountChanged && _profile != null)
        FilledButton(
          onPressed: _busy || _selected.isEmpty ? null : _save,
          child: Text(_busy ? 'Saving…' : 'Save selected'),
        ),
    ],
  );
}
