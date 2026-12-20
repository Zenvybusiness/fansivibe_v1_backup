import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/profile/data/my_plan.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/user_session.dart';

/// My Plans: independent personal styling plans, separate from goals.
class MyPlansScreen extends StatefulWidget {
  const MyPlansScreen({
    super.key,
    this.repository,
    this.initialLookId,
    this.initialTitle,
  });

  final UserProfileRepositoryImpl? repository;

  /// Optional saved-look handoff: the plan may link this look.
  final String? initialLookId;
  final String? initialTitle;

  @override
  State<MyPlansScreen> createState() => _MyPlansScreenState();
}

class _MyPlansScreenState extends State<MyPlansScreen> {
  late final UserProfileRepositoryImpl _repository =
      widget.repository ?? UserProfileRepositoryImpl();

  UserProfile? _profile;
  bool _loading = true;
  String? _error;
  String? _message;

  bool get _authenticated => AuthSession.isAuthenticated && !isGuestUser;

  List<MyPlan> get _plans => [
    for (final raw in (_profile?.preferences['my_plans'] as List?) ?? const [])
      if (MyPlan.fromJson(raw) case final plan?) plan,
  ];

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
    setState(() {
      _profile = null;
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
        _error = profile == null ? 'Could not load your plans.' : null;
      });
    } catch (_) {
      if (!mounted || authVersion != AuthSession.authVersion.value) return;
      setState(() {
        _loading = false;
        _error = 'Could not load your plans.';
      });
    }
  }

  Future<void> _apply({
    required String action,
    String? planId,
    Map<String, Object?>? fields,
  }) async {
    final profile = _profile;
    if (!_authenticated || profile == null) {
      if (isGuestUser) {
        promptGuestSignIn(context, action: 'Sign in to save plans.');
      } else {
        _show('Sign in to save plans.');
      }
      return;
    }
    final response = await _repository.updateMyPlan(
      expectedVersion: profile.version,
      action: action,
      planId: planId,
      fields: fields,
    );
    if (!mounted) return;
    setState(() {
      _message = response.profile != null
          ? switch (action) {
              'create' => 'Plan created.',
              'remove' => 'Plan removed.',
              _ => 'Plan updated.',
            }
          : response.status == 409
          ? 'Your profile changed. Review the latest plans and try again.'
          : 'Could not save the plan. Try again.';
    });
    await _load(force: true);
  }

  void _show(String text) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));
  }

  String _nowIso() => DateTime.now().toUtc().toIso8601String();

  Future<void> _saveExecutions(MyPlan plan, List<MyPlanExecution> executions) =>
      _apply(
        action: 'edit',
        planId: plan.id,
        fields: {
          'executions': [
            for (final execution in executions) execution.toJson(),
          ],
        },
      );

  Future<void> _recordExperience(MyPlan plan) async {
    final execution = await showDialog<MyPlanExecution>(
      context: context,
      builder: (_) => _ExperienceDialog(executions: plan.executions),
    );
    if (execution == null) return;
    await _saveExecutions(plan, [...plan.executions, execution]);
  }

  Future<void> _setOutcome(
    MyPlan plan,
    MyPlanExecution execution, {
    required bool withdraw,
  }) async {
    if (withdraw) {
      final outcome = execution.outcome;
      if (outcome == null) return;
      await _saveExecutions(plan, [
        for (final item in plan.executions)
          item.executionId == execution.executionId
              ? item.withOutcome(outcome.withdrawn(at: _nowIso()))
              : item,
      ]);
      return;
    }
    final replacement = await showDialog<MyPlanOutcome>(
      context: context,
      builder: (_) => _OutcomeDialog(initial: execution.outcome),
    );
    if (replacement == null) return;
    final current = execution.outcome;
    final outcome = current == null
        ? replacement
        : current.corrected(replacement: replacement, at: _nowIso());
    await _saveExecutions(plan, [
      for (final item in plan.executions)
        item.executionId == execution.executionId
            ? item.withOutcome(outcome)
            : item,
    ]);
  }

  Widget _executionRow(MyPlan plan, MyPlanExecution execution) {
    final outcome = execution.outcome;
    final dimensions = outcome == null
        ? 0
        : MyPlanOutcome.dimensions
              .where((dimension) => outcome.valueFor(dimension) != null)
              .length;
    return Padding(
      padding: const EdgeInsets.only(bottom: 4),
      child: Row(
        children: [
          Icon(
            execution.isPartial ? Icons.timelapse : Icons.check_circle_outline,
            size: 16,
            color: FansivibeColors.primary,
          ),
          const SizedBox(width: 6),
          Expanded(
            child: Text(
              [
                execution.executedOn,
                if (execution.occasion != null) execution.occasion!,
                if (execution.isPartial) 'partial',
                if (execution.isRepeated) 'repeat',
                if (outcome != null && outcome.isWithdrawn)
                  'outcome withdrawn'
                else if (outcome != null)
                  '${outcome.overall ?? 'reflected'}${dimensions > 0 ? ' · $dimensions dimensions' : ''}',
              ].join(' · '),
              style: FansivibeTypography.bodyMedium.copyWith(fontSize: 12),
            ),
          ),
          if (outcome == null || outcome.isWithdrawn)
            TextButton(
              onPressed: () => _setOutcome(plan, execution, withdraw: false),
              child: const Text('Reflect'),
            )
          else ...[
            TextButton(
              onPressed: () => _setOutcome(plan, execution, withdraw: false),
              child: const Text('Correct'),
            ),
            TextButton(
              onPressed: () => _setOutcome(plan, execution, withdraw: true),
              child: const Text('Withdraw'),
            ),
          ],
        ],
      ),
    );
  }

  Future<void> _create({String? linkedLookId, String? title}) async {
    final fields = await showDialog<Map<String, Object?>>(
      context: context,
      builder: (_) =>
          _PlanDialog(initialTitle: title, linkedLookId: linkedLookId),
    );
    if (fields != null) await _apply(action: 'create', fields: fields);
  }

  Future<void> _edit(MyPlan plan) async {
    final fields = await showDialog<Map<String, Object?>>(
      context: context,
      builder: (_) => _PlanDialog(plan: plan),
    );
    if (fields != null) {
      await _apply(action: 'edit', planId: plan.id, fields: fields);
    }
  }

  Future<void> _remove(MyPlan plan) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Remove plan?'),
        content: Text(
          '"${plan.title}" will be removed. Looks, goals and outcomes stay.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Remove'),
          ),
        ],
      ),
    );
    if (confirmed == true) await _apply(action: 'remove', planId: plan.id);
  }

  Future<void> _changeStatus(MyPlan plan, String status) async {
    await _apply(action: 'edit', planId: plan.id, fields: {'status': status});
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: FansivibeColors.surface,
      floatingActionButton: _authenticated
          ? FloatingActionButton(
              onPressed: _create,
              child: const Icon(Icons.add),
            )
          : null,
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
                                'My Plans',
                                textAlign: TextAlign.center,
                                style: FansivibeTypography.titleLarge,
                              ),
                            ),
                            const SizedBox(width: 48),
                          ],
                        ),
                        const SizedBox(height: FansivibeSpacing.md),
                        Text(
                          'MY PLANS',
                          style: FansivibeTypography.labelSmall.copyWith(
                            color: FansivibeColors.primary,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 1.4,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'Plan your next style step',
                          style: FansivibeTypography.headlineMedium,
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Plans are separate from goals. A plan may link an existing look or goal.',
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
                        if (widget.initialLookId != null)
                          _card(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  'FROM YOUR SAVED LOOK',
                                  style: FansivibeTypography.labelSmall
                                      .copyWith(
                                        color: FansivibeColors.primary,
                                        fontWeight: FontWeight.w700,
                                        letterSpacing: 1.2,
                                      ),
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  widget.initialTitle ?? 'Saved look',
                                  style: FansivibeTypography.titleLarge,
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  'A new plan will link this look. The look and its history stay unchanged.',
                                  style: FansivibeTypography.bodyMedium,
                                ),
                                Align(
                                  alignment: Alignment.centerRight,
                                  child: TextButton(
                                    onPressed: () => _create(
                                      linkedLookId: widget.initialLookId,
                                      title: widget.initialTitle,
                                    ),
                                    child: const Text('Plan this look'),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        if (!_authenticated)
                          _card(
                            child: Text(
                              'Sign in to create and keep plans.',
                              style: FansivibeTypography.bodyMedium,
                            ),
                          ),
                        if (_loading)
                          const Padding(
                            padding: EdgeInsets.symmetric(vertical: 48),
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
                        else if (_plans.isEmpty)
                          _card(
                            child: Text(
                              'No plans yet. Create one from here or from a saved look.',
                              style: FansivibeTypography.bodyMedium,
                            ),
                          )
                        else
                          for (final plan in _plans) _planCard(plan),
                        const SizedBox(height: 80),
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

  Widget _planCard(MyPlan plan) {
    return _card(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(plan.title, style: FansivibeTypography.titleLarge),
              ),
              PopupMenuButton<String>(
                tooltip: 'Change status',
                onSelected: (status) => _changeStatus(plan, status),
                itemBuilder: (_) => [
                  for (final status in MyPlan.statuses)
                    PopupMenuItem(value: status, child: Text(status)),
                ],
                child: Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 3,
                  ),
                  decoration: BoxDecoration(
                    color: FansivibeColors.surfaceContainer,
                    borderRadius: FansivibeRadius.fullBorder,
                    border: Border.all(color: FansivibeColors.outlineVariant),
                  ),
                  child: Text(
                    plan.status.replaceAll('_', ' '),
                    style: FansivibeTypography.labelSmall.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
              ),
            ],
          ),
          if (plan.objective != null && plan.objective!.isNotEmpty) ...[
            const SizedBox(height: 4),
            Text(plan.objective!, style: FansivibeTypography.bodyMedium),
          ],
          const SizedBox(height: 6),
          Text(
            [
              if (plan.category != null) plan.category,
              if (plan.targetDate != null) 'target ${plan.targetDate}',
              if (plan.priority != null) '${plan.priority} priority',
              if (plan.budget != null)
                'budget ${plan.budget!.toStringAsFixed(0)} ${plan.currency ?? ''}',
              if (plan.steps.isNotEmpty)
                '${plan.completedSteps}/${plan.steps.length} steps',
            ].whereType<String>().join(' · '),
            style: FansivibeTypography.bodyMedium.copyWith(fontSize: 12),
          ),
          if (plan.steps.isNotEmpty) ...[
            const SizedBox(height: 8),
            for (final step in plan.steps)
              Text(
                '${step.isCompleted ? '✓' : '○'} ${step.title}',
                style: FansivibeTypography.bodyMedium.copyWith(fontSize: 12),
              ),
          ],
          if (plan.executions.isNotEmpty) ...[
            const SizedBox(height: 8),
            for (final execution in plan.executions)
              _executionRow(plan, execution),
          ],
          Wrap(
            children: [
              TextButton(
                onPressed: () => _edit(plan),
                child: const Text('Edit'),
              ),
              TextButton(
                onPressed: () => _recordExperience(plan),
                child: const Text('Record experience'),
              ),
              TextButton(
                onPressed: () => _remove(plan),
                child: const Text('Remove'),
              ),
              if (plan.linkedLookId != null)
                TextButton(
                  onPressed: () =>
                      context.pushNamed(RouteNames.profileSavedLooks),
                  child: const Text('Open look'),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _PlanDialog extends StatefulWidget {
  const _PlanDialog({this.plan, this.initialTitle, this.linkedLookId});

  final MyPlan? plan;
  final String? initialTitle;
  final String? linkedLookId;

  @override
  State<_PlanDialog> createState() => _PlanDialogState();
}

class _PlanDialogState extends State<_PlanDialog> {
  late final _title = TextEditingController(
    text: widget.plan?.title ?? widget.initialTitle ?? '',
  );
  late final _objective = TextEditingController(
    text: widget.plan?.objective ?? '',
  );
  late final _category = TextEditingController(
    text: widget.plan?.category ?? '',
  );
  late final _targetDate = TextEditingController(
    text: widget.plan?.targetDate ?? '',
  );
  late final _budget = TextEditingController(
    text: widget.plan?.budget?.toString() ?? '',
  );
  late final _requirements = TextEditingController(
    text: widget.plan?.requirements ?? '',
  );
  late final _steps = TextEditingController(
    text: widget.plan?.steps.map((s) => s.title).join('\n') ?? '',
  );
  late String _priority = widget.plan?.priority ?? 'medium';
  late String _status = widget.plan?.status ?? 'draft';
  String? _error;

  @override
  void dispose() {
    for (final controller in [
      _title,
      _objective,
      _category,
      _targetDate,
      _budget,
      _requirements,
      _steps,
    ]) {
      controller.dispose();
    }
    super.dispose();
  }

  void _submit() {
    final title = _title.text.trim();
    if (title.isEmpty) {
      setState(() => _error = 'A title is required.');
      return;
    }
    final budget = _budget.text.trim().isEmpty
        ? null
        : double.tryParse(_budget.text.trim());
    if (_budget.text.trim().isNotEmpty && budget == null) {
      setState(() => _error = 'Budget must be a number.');
      return;
    }
    final existing = {
      for (final step in widget.plan?.steps ?? const <MyPlanStep>[])
        step.title: step.isCompleted,
    };
    Navigator.pop(context, <String, Object?>{
      'title': title,
      if (widget.linkedLookId != null) 'linkedLookId': widget.linkedLookId,
      'objective': _nullIfEmpty(_objective.text),
      'category': _nullIfEmpty(_category.text),
      'targetDate': _nullIfEmpty(_targetDate.text),
      'priority': _priority,
      'status': _status,
      'budget': budget,
      'requirements': _nullIfEmpty(_requirements.text),
      'steps': [
        for (final line in _steps.text.split('\n'))
          if (line.trim().isNotEmpty)
            {
              'title': line.trim(),
              'isCompleted': existing[line.trim()] ?? false,
            },
      ],
    });
  }

  String? _nullIfEmpty(String value) {
    final clean = value.trim();
    return clean.isEmpty ? null : clean;
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(widget.plan == null ? 'New plan' : 'Edit plan'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            TextField(
              controller: _title,
              decoration: const InputDecoration(labelText: 'Title'),
            ),
            TextField(
              controller: _objective,
              maxLines: 2,
              decoration: const InputDecoration(labelText: 'Objective'),
            ),
            TextField(
              controller: _category,
              decoration: const InputDecoration(
                labelText: 'Category',
                hintText: 'e.g. occasion_preparation',
              ),
            ),
            TextField(
              controller: _targetDate,
              decoration: const InputDecoration(
                labelText: 'Target date',
                hintText: 'YYYY-MM-DD',
              ),
            ),
            DropdownButtonFormField<String>(
              initialValue: _priority,
              decoration: const InputDecoration(labelText: 'Priority'),
              items: const [
                DropdownMenuItem(value: 'low', child: Text('Low')),
                DropdownMenuItem(value: 'medium', child: Text('Medium')),
                DropdownMenuItem(value: 'high', child: Text('High')),
              ],
              onChanged: (value) =>
                  setState(() => _priority = value ?? _priority),
            ),
            DropdownButtonFormField<String>(
              initialValue: _status,
              decoration: const InputDecoration(labelText: 'Status'),
              items: [
                for (final status in MyPlan.statuses)
                  DropdownMenuItem(value: status, child: Text(status)),
              ],
              onChanged: (value) => setState(() => _status = value ?? _status),
            ),
            TextField(
              controller: _budget,
              keyboardType: const TextInputType.numberWithOptions(
                decimal: true,
              ),
              decoration: const InputDecoration(labelText: 'Budget'),
            ),
            TextField(
              controller: _requirements,
              maxLines: 2,
              decoration: const InputDecoration(labelText: 'Requirements'),
            ),
            TextField(
              controller: _steps,
              maxLines: 4,
              decoration: const InputDecoration(
                labelText: 'Preparation steps',
                hintText: 'One step per line',
              ),
            ),
            if (_error != null) ...[
              const SizedBox(height: 8),
              Text(
                _error!,
                style: const TextStyle(color: FansivibeColors.error),
              ),
            ],
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancel'),
        ),
        FilledButton(onPressed: _submit, child: const Text('Save')),
      ],
    );
  }
}

class _ExperienceDialog extends StatefulWidget {
  const _ExperienceDialog({required this.executions});

  final List<MyPlanExecution> executions;

  @override
  State<_ExperienceDialog> createState() => _ExperienceDialogState();
}

class _ExperienceDialogState extends State<_ExperienceDialog> {
  final _occasion = TextEditingController();
  final _components = TextEditingController();
  final _modifications = TextEditingController();
  late DateTime _executedOn = DateTime.now();
  bool _isPartial = false;
  bool _isRepeat = false;
  MyPlanOutcome? _outcome;

  @override
  void dispose() {
    _occasion.dispose();
    _components.dispose();
    _modifications.dispose();
    super.dispose();
  }

  List<String> _split(TextEditingController controller) => [
    for (final part in controller.text.split(','))
      if (part.trim().isNotEmpty) part.trim(),
  ];

  Future<void> _addOutcome() async {
    final outcome = await showDialog<MyPlanOutcome>(
      context: context,
      builder: (_) => _OutcomeDialog(initial: _outcome),
    );
    if (outcome != null) setState(() => _outcome = outcome);
  }

  void _submit() {
    final date = DateTime.utc(
      _executedOn.year,
      _executedOn.month,
      _executedOn.day,
    );
    Navigator.pop(
      context,
      MyPlanExecution(
        executionId: 'exec-${DateTime.now().microsecondsSinceEpoch}',
        executedOn: date.toIso8601String().substring(0, 10),
        occasion: _occasion.text.trim().isEmpty ? null : _occasion.text.trim(),
        components: _split(_components),
        modifications: _split(_modifications),
        isPartial: _isPartial,
        repeatOf: _isRepeat && widget.executions.isNotEmpty
            ? widget.executions.last.executionId
            : null,
        outcome: _outcome,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Record experience'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Executed on ${_executedOn.toIso8601String().substring(0, 10)}',
                  ),
                ),
                TextButton(
                  onPressed: () async {
                    final picked = await showDatePicker(
                      context: context,
                      initialDate: _executedOn,
                      firstDate: DateTime(2000),
                      lastDate: DateTime.now(),
                    );
                    if (picked != null) setState(() => _executedOn = picked);
                  },
                  child: const Text('Change'),
                ),
              ],
            ),
            TextField(
              controller: _occasion,
              decoration: const InputDecoration(labelText: 'Occasion'),
            ),
            TextField(
              controller: _components,
              decoration: const InputDecoration(
                labelText: 'What you actually wore or did',
                helperText: 'Separate components with commas',
              ),
            ),
            TextField(
              controller: _modifications,
              decoration: const InputDecoration(
                labelText: 'Modifications from the plan',
                helperText: 'Separate with commas',
              ),
            ),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Partial execution'),
              value: _isPartial,
              onChanged: (value) => setState(() => _isPartial = value),
            ),
            if (widget.executions.isNotEmpty)
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: const Text('Repeated experience'),
                subtitle: const Text('Links to the previous execution'),
                value: _isRepeat,
                onChanged: (value) => setState(() => _isRepeat = value),
              ),
            ListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Outcome reflection'),
              subtitle: Text(
                _outcome == null
                    ? 'Optional: rate any of the eight dimensions'
                    : '${_outcome!.overall ?? 'rated'} · '
                          '${MyPlanOutcome.dimensions.where((d) => _outcome!.valueFor(d) != null).length} dimensions',
              ),
              trailing: TextButton(
                onPressed: _addOutcome,
                child: Text(_outcome == null ? 'Add' : 'Change'),
              ),
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancel'),
        ),
        FilledButton(onPressed: _submit, child: const Text('Save')),
      ],
    );
  }
}

class _OutcomeDialog extends StatefulWidget {
  const _OutcomeDialog({this.initial});

  final MyPlanOutcome? initial;

  @override
  State<_OutcomeDialog> createState() => _OutcomeDialogState();
}

class _OutcomeDialogState extends State<_OutcomeDialog> {
  static const _labels = {
    'appearanceSatisfaction': 'Appearance satisfaction',
    'confidence': 'Confidence',
    'comfort': 'Comfort',
    'maintenanceEffort': 'Maintenance effort',
    'practicalDifficulty': 'Practical difficulty',
    'contextSuitability': 'Context suitability',
    'costExperience': 'Cost experience',
    'futureIntention': 'Future intention',
  };

  late String _overall = widget.initial?.overall ?? '';
  late final Map<String, int> _dimensions = {
    for (final dimension in MyPlanOutcome.dimensions)
      if (widget.initial?.valueFor(dimension) != null)
        dimension: widget.initial!.valueFor(dimension)!,
  };
  late final _note = TextEditingController(text: widget.initial?.note ?? '');

  @override
  void dispose() {
    _note.dispose();
    super.dispose();
  }

  void _submit() {
    Navigator.pop(
      context,
      MyPlanOutcome(
        overall: _overall.isEmpty ? null : _overall,
        appearanceSatisfaction: _dimensions['appearanceSatisfaction'],
        confidence: _dimensions['confidence'],
        comfort: _dimensions['comfort'],
        maintenanceEffort: _dimensions['maintenanceEffort'],
        practicalDifficulty: _dimensions['practicalDifficulty'],
        contextSuitability: _dimensions['contextSuitability'],
        costExperience: _dimensions['costExperience'],
        futureIntention: _dimensions['futureIntention'],
        note: _note.text.trim().isEmpty ? null : _note.text.trim(),
        recordedAt:
            widget.initial?.recordedAt ??
            DateTime.now().toUtc().toIso8601String(),
      ),
    );
  }

  Widget _dimensionRow(String dimension) => Padding(
    padding: const EdgeInsets.only(bottom: 4),
    child: Row(
      children: [
        Expanded(child: Text(_labels[dimension]!)),
        DropdownButton<int>(
          value: _dimensions[dimension] ?? 0,
          items: const [
            DropdownMenuItem(value: 0, child: Text('Not rated')),
            DropdownMenuItem(value: 1, child: Text('1')),
            DropdownMenuItem(value: 2, child: Text('2')),
            DropdownMenuItem(value: 3, child: Text('3')),
            DropdownMenuItem(value: 4, child: Text('4')),
            DropdownMenuItem(value: 5, child: Text('5')),
          ],
          onChanged: (value) => setState(() {
            if (value == null || value == 0) {
              _dimensions.remove(dimension);
            } else {
              _dimensions[dimension] = value;
            }
          }),
        ),
      ],
    ),
  );

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Outcome'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            DropdownButton<String>(
              isExpanded: true,
              value: _overall,
              items: const [
                DropdownMenuItem(value: '', child: Text('Overall: not set')),
                DropdownMenuItem(value: 'positive', child: Text('Positive')),
                DropdownMenuItem(value: 'mixed', child: Text('Mixed')),
                DropdownMenuItem(value: 'negative', child: Text('Negative')),
                DropdownMenuItem(
                  value: 'prefer_not_to_answer',
                  child: Text('Prefer not to answer'),
                ),
              ],
              onChanged: (value) => setState(() => _overall = value ?? ''),
            ),
            const SizedBox(height: 8),
            for (final dimension in MyPlanOutcome.dimensions)
              _dimensionRow(dimension),
            const SizedBox(height: 8),
            TextField(
              controller: _note,
              maxLength: 500,
              maxLines: 2,
              decoration: const InputDecoration(labelText: 'Note'),
            ),
            Text(
              '5 is most favourable except effort and difficulty, where 5 is most demanding.',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancel'),
        ),
        FilledButton(onPressed: _submit, child: const Text('Save')),
      ],
    );
  }
}
