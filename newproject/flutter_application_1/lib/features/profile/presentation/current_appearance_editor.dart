import 'package:flutter/material.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

class CurrentAppearanceEditor extends StatefulWidget {
  const CurrentAppearanceEditor({
    super.key,
    required this.profile,
    required this.repository,
  });

  final UserProfile profile;
  final UserProfileRepository repository;

  @override
  State<CurrentAppearanceEditor> createState() =>
      _CurrentAppearanceEditorState();
}

class _CurrentAppearanceEditorState extends State<CurrentAppearanceEditor> {
  static const _hair = {
    'hairTexture': 'Strand thickness',
    'hairLengthCategory': 'Current hair length',
    'hairColor': 'Visible hair color',
    'hairlineBoundaryShape': 'Visible hairline contour',
    'currentHairstyleId': 'Current hairstyle',
  };
  static const _beard = {
    'beardPresent': 'Do you currently have a beard?',
    'currentBeardStyleId': 'Current beard style',
    'beardDensity': 'Current beard density',
    'beardColor': 'Visible beard color',
    'beardLengthCategory': 'Current beard length',
  };
  static const _guidance = {
    'hairTexture': 'Choose the thickness of an individual strand.',
    'hairLengthCategory':
        'Choose the closest description of how long your hair looks today.',
    'hairlineBoundaryShape':
        'Choose the closest shape along the visible edge of your hair.',
    'currentHairstyleId':
        'Leave unset if your current cut is absent from the catalog.',
    'currentBeardStyleId': 'Choose the style you wear now.',
    'beardLengthCategory':
        'Choose the closest description, from stubble to long.',
  };

  late UserProfile _profile = widget.profile;
  late Map<String, Object?> _draft = _values(_profile);
  final int _authVersion = AuthSession.authVersion.value;
  bool _saving = false;
  bool _accountChanged = false;
  String? _message;
  int _presenceRevision = 0;

  Map<String, Object?> _values(UserProfile profile) => {
    for (final key in UserStyleProfile.currentAppearanceFields)
      key: profile.styleProfile.appearanceValue(key),
  };

  @override
  void initState() {
    super.initState();
    AuthSession.authVersion.addListener(_invalidate);
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_invalidate);
    super.dispose();
  }

  void _invalidate() => setState(() => _accountChanged = true);

  Future<void> _change(String key, Object? value) async {
    if (key == 'beardPresent' &&
        value == false &&
        _beard.keys.any((field) => field != key && _draft[field] != null)) {
      final confirmed = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('Remove current beard details?'),
          content: const Text(
            'Saving no beard will clear your current beard style, density, color and length.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Cancel'),
            ),
            TextButton(
              onPressed: () => Navigator.pop(context, true),
              child: const Text('Remove details'),
            ),
          ],
        ),
      );
      if (!mounted || _accountChanged) return;
      if (confirmed != true) {
        setState(() => _presenceRevision++);
        return;
      }
      for (final field in _beard.keys) {
        _draft[field] = null;
      }
    }
    setState(() {
      _draft[key] = value;
      _message = null;
    });
  }

  Future<void> _save() async {
    final original = _values(_profile);
    final patch = <String, dynamic>{
      for (final entry in _draft.entries)
        if (original[entry.key] != entry.value) entry.key: entry.value,
    };
    if (_saving || _accountChanged || patch.isEmpty) return;
    setState(() {
      _saving = true;
      _message = null;
    });
    UserProfile? accepted;
    try {
      accepted = await widget.repository.updateStyleAttributes({
        ...patch,
        'expectedVersion': _profile.version,
      });
    } catch (_) {
      // Keep the draft available after a transport failure.
    }
    if (!mounted || _authVersion != AuthSession.authVersion.value) return;
    setState(() {
      _saving = false;
      if (accepted == null) {
        _message =
            'Could not save. Try again, or reopen this editor to reload your profile.';
        return;
      }
      _profile = accepted;
      _draft = _values(accepted);
      _message = 'Current appearance saved.';
    });
  }

  Widget _selector(String key, String label) {
    final selected = _draft[key];
    final options = <Object, String>{
      if (key == 'beardPresent') ...{true: 'Yes', false: 'No'},
      ...?_profile.currentAppearanceOptions[key],
    };
    if (selected != null) {
      options.putIfAbsent(selected, () => '$selected (saved)');
    }
    // Use a non-null menu value for explicit clearing, distinct from false.
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: DropdownButtonFormField<Object>(
        key: ValueKey(
          '$key:$selected:${key == 'beardPresent' ? _presenceRevision : 0}',
        ),
        initialValue: selected ?? '',
        isExpanded: true,
        decoration: InputDecoration(
          labelText: label,
          helperText: _guidance[key],
          helperMaxLines: 3,
          border: const OutlineInputBorder(),
        ),
        items: [
          const DropdownMenuItem(value: '', child: Text('Not set')),
          for (final option in options.entries)
            DropdownMenuItem(
              value: option.key,
              child: Text(option.value, overflow: TextOverflow.ellipsis),
            ),
        ],
        onChanged:
            _saving ||
                (key != 'beardPresent' &&
                    _beard.containsKey(key) &&
                    _draft['beardPresent'] == false)
            ? null
            : (value) => _change(key, value == '' ? null : value),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Current hair and beard'),
      content: _accountChanged
          ? const Text(
              'Your account changed. Close this editor and open it again.',
            )
          : SizedBox(
              width: 440,
              child: ListView(
                shrinkWrap: true,
                children: [
                  Text('Hair', style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 8),
                  for (final field in _hair.entries)
                    _selector(field.key, field.value),
                  Text('Beard', style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 8),
                  for (final field in _beard.entries)
                    _selector(field.key, field.value),
                ],
              ),
            ),
      actions: [
        if (!_accountChanged && _message != null)
          Semantics(liveRegion: true, child: Text(_message!)),
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Close'),
        ),
        if (!_accountChanged)
          FilledButton(
            onPressed: _saving ? null : _save,
            child: Text(_saving ? 'Saving…' : 'Save'),
          ),
      ],
    );
  }
}
