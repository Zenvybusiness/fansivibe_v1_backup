import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:flutter/material.dart';

class PracticalConstraintsEditor extends StatefulWidget {
  const PracticalConstraintsEditor({super.key, required this.repository});

  final UserProfileRepositoryImpl repository;

  @override
  State<PracticalConstraintsEditor> createState() =>
      _PracticalConstraintsEditorState();
}

class _PracticalConstraintsEditorState
    extends State<PracticalConstraintsEditor> {
  static const _fields = {
    'minBudget': ('Minimum budget', 1000000, false),
    'maxBudget': ('Maximum budget', 1000000, false),
    'dailyStylingMinutes': ('Daily styling (minutes per day)', 1440, true),
    'weeklyMaintenanceMinutes': (
      'Recurring upkeep (minutes per week)',
      10080,
      true,
    ),
  };
  static const _notes = {
    'appearanceBoundaries': 'Appearance boundaries',
    'practicalRestrictions': 'Practical restrictions',
  };
  final _form = GlobalKey<FormState>();
  final _account = AuthSession.authVersion.value;
  final _inputs = {
    for (final key in [..._fields.keys, ..._notes.keys])
      key: TextEditingController(),
  };
  UserProfile? _profile;
  String? _currency;
  String? _message;
  bool _busy = false;
  bool _conflict = false;
  bool _closed = false;

  bool get _active =>
      mounted && !_closed && AuthSession.authVersion.value == _account;

  @override
  void initState() {
    super.initState();
    AuthSession.authVersion.addListener(_invalidate);
    _load();
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_invalidate);
    for (final input in _inputs.values) {
      input.dispose();
    }
    super.dispose();
  }

  void _invalidate() => setState(() {
    _closed = true;
    _profile = null;
    for (final input in _inputs.values) {
      input.clear();
    }
  });

  Object? _saved(String key) {
    final prefs = _profile?.preferences ?? const <String, dynamic>{};
    return prefs[key] ?? (key == 'maxBudget' ? prefs['max_budget'] : null);
  }

  void _hydrate(UserProfile profile) {
    _profile = profile;
    _currency = _saved('budgetCurrency') as String?;
    for (final input in _inputs.entries) {
      input.value.text = _saved(input.key)?.toString() ?? '';
    }
  }

  Future<void> _load() async {
    setState(() => _busy = true);
    final profile = await widget.repository.fetchPracticalConstraints();
    if (!_active) return;
    setState(() {
      _busy = false;
      if (profile == null || profile.budgetCurrencyOptions.isEmpty) {
        _message = 'Could not load practical constraints. Try refreshing.';
        return;
      }
      if (_conflict) {
        final draft = {
          for (final input in _inputs.entries)
            if (_value(input.key) != _saved(input.key))
              input.key: input.value.text,
        };
        final currencyChanged = _currency != _saved('budgetCurrency');
        final draftCurrency = _currency;
        _hydrate(profile);
        for (final entry in draft.entries) {
          _inputs[entry.key]!.text = entry.value;
        }
        if (currencyChanged) _currency = draftCurrency;
        final prefs = profile.preferences;
        _message =
            'Refreshed saved values: minimum ${prefs['minBudget'] ?? 'unset'}, '
            'maximum ${_saved('maxBudget') ?? 'unset'}, currency ${prefs['budgetCurrency'] ?? 'unknown'}, '
            'daily ${prefs['dailyStylingMinutes'] ?? 'unset'} min, weekly '
            '${prefs['weeklyMaintenanceMinutes'] ?? 'unset'} min. '
            'Appearance boundaries: ${prefs['appearanceBoundaries'] ?? 'unset'}. '
            'Practical restrictions: ${prefs['practicalRestrictions'] ?? 'unset'}. '
            'Review your draft before saving.';
      } else {
        _hydrate(profile);
        _message = null;
      }
      _conflict = false;
    });
  }

  Object? _value(String key) {
    final raw = _inputs[key]!.text.trim();
    if (_notes.containsKey(key)) return raw.isEmpty ? null : raw;
    return _fields[key]!.$3 ? int.tryParse(raw) : double.tryParse(raw);
  }

  Future<void> _save() async {
    final profile = _profile;
    if (!_active ||
        _busy ||
        _conflict ||
        profile == null ||
        !(_form.currentState?.validate() ?? false)) {
      return;
    }
    final minimum = _value('minBudget') as num?;
    final maximum = _value('maxBudget') as num?;
    if (minimum != null &&
        (_currency == null || maximum != null && minimum > maximum)) {
      setState(
        () => _message = _currency == null
            ? 'Choose a currency for the minimum budget.'
            : 'Minimum budget must be at most the maximum budget.',
      );
      return;
    }
    final patch = <String, dynamic>{
      for (final key in _inputs.keys)
        if (_saved(key) != _value(key)) key: _value(key),
      if (_saved('budgetCurrency') != _currency) 'budgetCurrency': _currency,
    };
    if (patch.isEmpty) return;
    final retainsAmounts =
        _currency != null &&
        patch.containsKey('budgetCurrency') &&
        ((_saved('minBudget') != null && minimum != null) ||
            (_saved('maxBudget') != null && maximum != null));
    if (retainsAmounts) {
      final confirmed = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('Confirm amounts in the new currency'),
          content: Text(
            'Minimum: ${minimum ?? 'unset'}. Maximum: ${maximum ?? 'unset'}. '
            'Save these amounts in $_currency? Enter different amounts in the editor if needed.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(context, true),
              child: const Text('Confirm amounts'),
            ),
          ],
        ),
      );
      if (!_active) return;
      if (confirmed != true) return;
      patch.addAll({'minBudget': minimum, 'maxBudget': maximum});
    }
    setState(() {
      _busy = true;
      _message = null;
    });
    final result = await widget.repository.updatePracticalConstraints(
      expectedVersion: profile.version,
      constraints: patch,
    );
    if (!_active) return;
    setState(() {
      _busy = false;
      if (result.profile case final accepted?) {
        _hydrate(accepted);
        _message = 'Practical constraints saved.';
      } else {
        _conflict = result.status == 409;
        _message = _conflict
            ? 'Preferences changed elsewhere. Refresh and review before saving again.'
            : 'Could not save. Your draft is still here.';
      }
    });
  }

  Widget _field(String key) {
    final (label, maximum, integer) = _fields[key]!;
    return TextFormField(
      key: ValueKey(key),
      controller: _inputs[key],
      readOnly: _busy,
      keyboardType: TextInputType.numberWithOptions(decimal: !integer),
      decoration: InputDecoration(labelText: label),
      validator: (text) {
        if (text == null || text.trim().isEmpty) return null;
        final number = _value(key) as num?;
        if (number == null ||
            !number.isFinite ||
            number < 0 ||
            number > maximum) {
          return integer
              ? 'Enter whole minutes from 0 to $maximum.'
              : 'Enter an amount from 0 to $maximum.';
        }
        return null;
      },
    );
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('Practical constraints'),
    scrollable: true,
    content: SizedBox(
      width: 420,
      child: _closed
          ? const Text('Your account changed. Close this editor.')
          : Form(
              key: _form,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Text(
                    'These optional amounts describe a general shopping budget. Discovery searches have their own budget. Leave a field blank if unknown. Zero is an explicit constraint.',
                  ),
                  if (_busy) const LinearProgressIndicator(),
                  if (_profile != null) ...[
                    DropdownButtonFormField<String>(
                      key: ValueKey(_currency),
                      initialValue: _currency ?? '',
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'Budget currency',
                      ),
                      items: [
                        const DropdownMenuItem(
                          value: '',
                          child: Text('Unknown currency'),
                        ),
                        for (final option
                            in _profile!.budgetCurrencyOptions.entries)
                          DropdownMenuItem(
                            value: option.key,
                            child: Text('${option.key} · ${option.value}'),
                          ),
                      ],
                      onChanged: _busy
                          ? null
                          : (value) => setState(
                              () => _currency = value == '' ? null : value,
                            ),
                    ),
                    for (final key in _fields.keys) _field(key),
                    for (final entry in _notes.entries)
                      TextFormField(
                        key: ValueKey(entry.key),
                        controller: _inputs[entry.key],
                        readOnly: _busy,
                        minLines: 1,
                        maxLines: 3,
                        decoration: InputDecoration(labelText: entry.value),
                        validator: (text) =>
                            (text?.trim().runes.length ?? 0) > 500
                            ? 'Enter up to 500 characters.'
                            : null,
                      ),
                    const Text(
                      'Daily styling is preparation. Weekly upkeep is separate from the low, medium or high maintenance preference.',
                    ),
                  ],
                  if (_message case final message?)
                    Semantics(liveRegion: true, child: Text(message)),
                ],
              ),
            ),
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: const Text('Close'),
      ),
      if (!_closed && !_busy)
        if (_conflict || _profile == null)
          FilledButton(
            onPressed: _load,
            child: const Text('Refresh constraints'),
          )
        else
          FilledButton(onPressed: _save, child: const Text('Save constraints')),
    ],
  );
}
