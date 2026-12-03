import 'package:fansivibe/features/profile/data/structured_goal.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:flutter/material.dart';

class StructuredGoalsEditor extends StatefulWidget {
  const StructuredGoalsEditor({super.key, required this.repository});

  final StructuredGoalRepository repository;

  @override
  State<StructuredGoalsEditor> createState() => _StructuredGoalsEditorState();
}

class _StructuredGoalsEditorState extends State<StructuredGoalsEditor> {
  static const _priorities = ['low', 'medium', 'high'];
  static const _statuses = ['planned', 'in_progress', 'completed', 'paused'];
  final _account = AuthSession.authVersion.value;
  final _form = GlobalKey<FormState>();
  final _outcome = TextEditingController();
  final _criteria = TextEditingController();
  static const _goalTextLabels = {
    'desiredChanges': 'Desired changes',
    'preserveCharacteristics': 'Characteristics to preserve',
    'acceptableTradeoffs': 'Acceptable tradeoffs',
  };
  final _goalText = {
    for (final field in _goalTextLabels.keys) field: TextEditingController(),
  };
  UserProfile? _profile;
  StructuredGoal? _original;
  String? _category, _subject, _priority, _date;
  String _status = 'planned';
  String? _message;
  bool _editing = false;
  bool _busy = false;
  bool _needsRefresh = false;
  bool _invalidated = false;
  bool _reviewRefreshed = false;

  bool get _active => mounted && _account == AuthSession.authVersion.value;

  @override
  void initState() {
    super.initState();
    AuthSession.authVersion.addListener(_invalidate);
    _load();
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_invalidate);
    _outcome.dispose();
    _criteria.dispose();
    for (final controller in _goalText.values) {
      controller.dispose();
    }
    super.dispose();
  }

  void _invalidate() => setState(() {
    _invalidated = true;
    _profile = null;
    _original = null;
    _outcome.clear();
    _criteria.clear();
    for (final controller in _goalText.values) {
      controller.clear();
    }
  });

  Future<void> _load() async {
    setState(() {
      _busy = true;
      _message = null;
    });
    UserProfile? profile;
    try {
      profile = await widget.repository.fetchStructuredGoalProfile();
    } catch (_) {
      // Leave any draft in place until the server is available.
    }
    if (!_active) return;
    setState(() {
      _busy = false;
      if (profile == null) {
        _message = 'Could not load your goals. Try again.';
        return;
      }
      _profile = profile;
      _reviewRefreshed = _editing && _needsRefresh;
      _needsRefresh = false;
    });
  }

  void _begin([StructuredGoal? goal]) => setState(() {
    _original = goal;
    _category = goal?.category;
    _subject = goal?.subject;
    _priority = goal?.priority;
    _date = goal?.targetDate;
    _status = goal?.status ?? 'planned';
    _outcome.text = goal?.outcome ?? '';
    _criteria.text = goal?.successCriteria ?? '';
    final saved = goal?.toJson();
    for (final entry in _goalText.entries) {
      entry.value.text = saved?[entry.key] ?? '';
    }
    _editing = true;
    _reviewRefreshed = false;
    _message = null;
  });

  Future<void> _chooseDate() async {
    final chosen = await showDatePicker(
      context: context,
      initialDate: _date == null ? DateTime.now() : DateTime.parse(_date!),
      firstDate: DateTime(1),
      lastDate: DateTime(9999, 12, 31),
    );
    if (!_active || chosen == null) return;
    setState(() => _date = chosen.toIso8601String().split('T').first);
  }

  Map<String, String?> _values() => {
    'category': _category,
    'targetSubject': _subject,
    'desiredOutcome': _outcome.text.trim(),
    'priority': _priority,
    'targetDate': _date,
    'successCriteria': _criteria.text.trim().isEmpty
        ? null
        : _criteria.text.trim(),
    for (final entry in _goalText.entries)
      entry.key: entry.value.text.trim().isEmpty
          ? null
          : entry.value.text.trim(),
    'status': _status,
  };

  Future<void> _save() async {
    if (!(_form.currentState?.validate() ?? false)) return;
    final original = _original;
    final values = _values();
    final before = original?.toJson();
    await _write({
      'action': original == null ? 'create' : 'edit',
      if (original != null) 'goalId': original.id,
      'fields': {
        for (final entry in values.entries)
          if (before == null || entry.value != before[entry.key])
            entry.key: entry.value,
      },
    });
  }

  Future<void> _remove(StructuredGoal goal) async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Remove this goal?'),
        content: Text(goal.outcome),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Remove goal'),
          ),
        ],
      ),
    );
    if (!_active || confirm != true) return;
    await _write({'action': 'remove', 'goalId': goal.id});
  }

  Future<void> _write(Map<String, Object?> edit) async {
    final profile = _profile;
    if (!_active || _busy || _needsRefresh || profile == null) return;
    setState(() {
      _busy = true;
      _message = null;
    });
    var response = (status: 0, profile: null as UserProfile?);
    try {
      response = await widget.repository.updateStructuredGoal(
        expectedVersion: profile.version,
        edit: edit,
      );
    } catch (_) {
      // Retain the draft after a transport failure.
    }
    if (!_active) return;
    setState(() {
      _busy = false;
      final accepted = response.profile;
      if (accepted != null) {
        _profile = accepted;
        _editing = false;
        _original = null;
        _message = edit['action'] == 'remove' ? 'Goal removed.' : 'Goal saved.';
      } else if (response.status == 409 || response.status == 404) {
        _needsRefresh = true;
        _message =
            'Your goals may have changed. Reload, review the current values, then save again.';
      } else {
        _message = response.status == 422
            ? 'Could not save this goal. Check the fields and the 20-goal limit.'
            : 'Could not save. Your draft is still here.';
      }
    });
  }

  String _label(String key) {
    final text = key
        .replaceAllMapped(
          RegExp(r'[A-Z]'),
          (match) => ' ${match[0]!.toLowerCase()}',
        )
        .replaceAll('_', ' ');
    return text.isEmpty ? key : '${text[0].toUpperCase()}${text.substring(1)}';
  }

  Widget _select(
    String label,
    String? current,
    Iterable<String> values,
    ValueChanged<String?> changed, {
    bool optional = false,
  }) => DropdownButtonFormField<String>(
    key: ValueKey((label, current)),
    initialValue: current ?? (optional ? '' : null),
    isExpanded: true,
    decoration: InputDecoration(labelText: label),
    items: [
      if (optional) const DropdownMenuItem(value: '', child: Text('Not set')),
      for (final value in values)
        DropdownMenuItem(value: value, child: Text(_label(value))),
    ],
    onChanged: _busy ? null : (value) => changed(value == '' ? null : value),
    validator: (value) => !optional && value == null ? 'Choose $label.' : null,
  );

  String _summary(StructuredGoal goal) => [
    _label(goal.category),
    _label(goal.status),
    if (goal.subject != null) _label(goal.subject!),
    if (goal.priority != null) '${_label(goal.priority!)} priority',
    if (goal.targetDate != null) goal.targetDate!,
    for (final entry in _goalTextLabels.entries)
      if (goal.toJson()[entry.key] case final value?) '${entry.value}: $value',
    if (goal.successCriteria != null) 'Success: ${goal.successCriteria}',
  ].join(' · ');

  StructuredGoal? get _currentGoal {
    for (final goal in _profile?.structuredGoals ?? const <StructuredGoal>[]) {
      if (goal.id == _original?.id) return goal;
    }
    return null;
  }

  Widget _editor(UserProfile profile) {
    final current = _currentGoal;
    return Form(
      key: _form,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (_reviewRefreshed && _original != null)
            Text(
              current == null
                  ? 'This goal was removed. Return to your goals to continue.'
                  : 'Current saved goal: ${current.outcome}\n${_summary(current)}',
            ),
          if (_reviewRefreshed && _original == null) ...[
            const Text('Review your current goals before adding another.'),
            for (final goal in profile.structuredGoals) Text(goal.outcome),
          ],
          _select(
            'Category',
            _category,
            profile.structuredGoalSubjects.keys,
            (value) => setState(() {
              _category = value;
              if (!(profile.structuredGoalSubjects[value]?.contains(_subject) ??
                  false)) {
                _subject = null;
              }
            }),
          ),
          if (profile.structuredGoalSubjects[_category] case final subjects?
              when subjects.isNotEmpty)
            _select(
              'Target subject',
              _subject,
              subjects,
              (value) => setState(() => _subject = value),
              optional: true,
            ),
          TextFormField(
            controller: _outcome,
            readOnly: _busy,
            minLines: 1,
            maxLines: 3,
            decoration: const InputDecoration(labelText: 'Desired outcome'),
            validator: (value) {
              final text = value?.trim() ?? '';
              if (text.isEmpty) return 'Describe your desired outcome.';
              return text.runes.length > 500
                  ? 'Enter up to 500 characters.'
                  : null;
            },
          ),
          for (final entry in _goalTextLabels.entries)
            TextFormField(
              controller: _goalText[entry.key],
              readOnly: _busy,
              minLines: 1,
              maxLines: 3,
              decoration: InputDecoration(
                labelText: '${entry.value} (optional)',
              ),
              validator: (value) => (value?.trim().runes.length ?? 0) > 500
                  ? 'Enter up to 500 characters.'
                  : null,
            ),
          _select(
            'Priority',
            _priority,
            _priorities,
            (value) => setState(() => _priority = value),
            optional: true,
          ),
          Wrap(
            spacing: 8,
            children: [
              TextButton(
                onPressed: _busy ? null : _chooseDate,
                child: Text(_date ?? 'Set target date'),
              ),
              if (_date != null)
                TextButton(
                  onPressed: _busy ? null : () => setState(() => _date = null),
                  child: const Text('Clear date'),
                ),
            ],
          ),
          TextFormField(
            controller: _criteria,
            readOnly: _busy,
            minLines: 1,
            maxLines: 3,
            decoration: const InputDecoration(
              labelText: 'Success criteria (optional)',
            ),
            validator: (value) => (value?.trim().runes.length ?? 0) > 500
                ? 'Enter up to 500 characters.'
                : null,
          ),
          _select(
            'Status',
            _status,
            _statuses,
            (value) => setState(() => _status = value!),
          ),
          if (_original == null)
            const Text(
              'New goals start as Planned unless you choose another status.',
            ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final profile = _profile;
    return AlertDialog(
      title: Text(
        _editing && !_invalidated
            ? (_original == null ? 'Add goal' : 'Edit goal')
            : 'Structured goals',
      ),
      scrollable: true,
      content: SizedBox(
        width: 450,
        child: _invalidated
            ? const Text('Your account changed. Close this editor.')
            : profile == null
            ? Text(_busy ? 'Loading your goals…' : _message ?? '')
            : Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (_busy) const LinearProgressIndicator(),
                  if (_message != null)
                    Semantics(liveRegion: true, child: Text(_message!)),
                  if (_editing)
                    _editor(profile)
                  else if (profile.structuredGoals.isEmpty)
                    const Text('No structured goals yet.')
                  else
                    for (final goal in profile.structuredGoals)
                      ListTile(
                        title: Text(goal.outcome),
                        subtitle: Text(_summary(goal)),
                        onTap: _busy || _needsRefresh
                            ? null
                            : () => _begin(goal),
                        trailing: IconButton(
                          tooltip: 'Remove goal',
                          icon: const Icon(Icons.delete_outline),
                          onPressed: _busy || _needsRefresh
                              ? null
                              : () => _remove(goal),
                        ),
                      ),
                ],
              ),
      ),
      actions: [
        TextButton(
          onPressed: () {
            if (_editing && !_invalidated && !_busy) {
              setState(() {
                _editing = false;
                _original = null;
              });
            } else {
              Navigator.pop(context);
            }
          },
          child: Text(
            _editing && !_invalidated && !_busy ? 'Back to goals' : 'Close',
          ),
        ),
        if (!_invalidated && !_busy && (_needsRefresh || profile == null))
          FilledButton(onPressed: _load, child: const Text('Reload goals'))
        else if (!_invalidated && !_busy && profile != null)
          if (_editing)
            FilledButton(
              onPressed: _original != null && _currentGoal == null
                  ? null
                  : _save,
              child: const Text('Save goal'),
            )
          else
            FilledButton(
              onPressed: profile.structuredGoals.length >= 20
                  ? null
                  : () => _begin(),
              child: const Text('Add goal'),
            ),
      ],
    );
  }
}
