import 'package:fansivibe/features/home/domain/home_style_progress.dart';
import 'package:fansivibe/shared/theme/fansivibe_layout.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:flutter/material.dart';
import '../prototype_models.dart';
import '../prototype_shared_widgets.dart';
import '../prototype_theme.dart';

class GoalsSection extends StatefulWidget {
  const GoalsSection({
    super.key,
    required this.controller,
    required this.onNavigateSection,
    required this.onOpenStylist,
  });

  final StyleProgressPrototypeController controller;
  final ValueChanged<int> onNavigateSection;
  final ValueChanged<String?> onOpenStylist;

  @override
  State<GoalsSection> createState() => _GoalsSectionState();
}

class _GoalsSectionState extends State<GoalsSection> {
  String _filter = 'all';
  final Map<String, bool> _expanded = {};

  bool _isExpanded(HomeStyleGoal goal) =>
      _expanded[goal.goalId] ??
      (goal.status == HomeGoalStatus.inProgress ||
          goal.status == HomeGoalStatus.planned);

  @override
  Widget build(BuildContext context) {
    final c = widget.controller;
    if (c.isLoading) {
      return const AtelierLoadingView(message: 'Loading your style goals…');
    }
    if (c.isUnavailable) {
      return AtelierUnavailableView(
        title: 'Could not load style goals',
        message: 'Check your connection and retry to manage goals and tasks.',
        onRetry: c.retry,
      );
    }

    final filteredGoals = switch (_filter) {
      'active' => c.goals.where(
        (g) =>
            g.status == HomeGoalStatus.inProgress ||
            g.status == HomeGoalStatus.planned,
      ),
      'paused' => c.goals.where((g) => g.status == HomeGoalStatus.paused),
      'completed' => c.goals.where((g) => g.status == HomeGoalStatus.completed),
      _ => c.goals,
    }.toList(growable: false);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                'Goals & Preparation',
                style: Theme.of(context).textTheme.titleLarge,
              ),
            ),
            FilledButton.icon(
              onPressed: () => _showGoalDialog(context),
              icon: const Icon(Icons.add_rounded, size: 18),
              label: const Text('New goal'),
            ),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.sm),
        if (c.goals.isNotEmpty) ...[
          Wrap(
            spacing: FansivibeSpacing.xs + 2,
            runSpacing: FansivibeSpacing.xs,
            children: [
              for (final (key, label) in const [
                ('all', 'All'),
                ('active', 'Active'),
                ('paused', 'Paused'),
                ('completed', 'Completed'),
              ])
                ChoiceChip(
                  label: Text(label),
                  selected: _filter == key,
                  onSelected: (_) => setState(() => _filter = key),
                ),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.md),
        ],
        if (c.goals.isEmpty)
          AtelierEmptyView(
            icon: Icons.flag_outlined,
            title: 'No goals yet',
            message:
                'Start with one outfit, grooming, or wardrobe direction you want to prepare for.',
            actionLabel: 'Create first goal',
            onAction: () => _showGoalDialog(context),
          )
        else if (filteredGoals.isEmpty)
          AtelierCard(
            color: PrototypeTheme.subtleSurface(context),
            child: Text(
              'No goals in this state.',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          )
        else
          for (final goal in filteredGoals) ...[
            _GoalAtelierCard(
              goal: goal,
              expanded: _isExpanded(goal),
              onToggleExpand: () =>
                  setState(() => _expanded[goal.goalId] = !_isExpanded(goal)),
              onEdit: () => _showGoalDialog(context, existing: goal),
              onStatusChange: (status) =>
                  c.updateGoal(goalId: goal.goalId, status: status),
              onAddTask: () => _showAddTaskDialog(context, goal),
              onToggleTask: (task) => c.togglePreparationTask(
                goalId: goal.goalId,
                taskId: task.taskId,
              ),
            ),
            const SizedBox(height: FansivibeSpacing.sm + 4),
          ],
        const SizedBox(height: FansivibeSpacing.md),
        _buildChallengesSection(context),
        const SizedBox(height: FansivibeSpacing.lg),
        _buildActionsSection(context),
      ],
    );
  }

  Widget _buildChallengesSection(BuildContext context) {
    final c = widget.controller;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const AtelierEyebrow('Style challenges'),
        const SizedBox(height: FansivibeSpacing.sm),
        if (c.challengeSuggestions.isEmpty && c.challenges.isEmpty)
          AtelierCard(
            color: PrototypeTheme.subtleSurface(context),
            child: Text(
              'Optional style challenges appear here when relevant to your goals.',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          ),
        for (final s in c.challengeSuggestions) ...[
          AtelierCard(
            color: PrototypeTheme.warmAccentSurface(context),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const AtelierPill(
                  label: 'Suggested challenge',
                  icon: Icons.explore_outlined,
                  tone: AtelierTone.primary,
                ),
                const SizedBox(height: FansivibeSpacing.sm),
                Text(
                  s.title,
                  style: Theme.of(
                    context,
                  ).textTheme.titleLarge?.copyWith(fontSize: 17),
                ),
                const SizedBox(height: FansivibeSpacing.xs),
                Text(
                  s.description,
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
                const SizedBox(height: FansivibeSpacing.sm + 4),
                Wrap(
                  spacing: FansivibeSpacing.sm,
                  runSpacing: FansivibeSpacing.xs,
                  children: [
                    FilledButton(
                      onPressed: () => c.acceptChallenge(s.challengeKey),
                      child: const Text('Accept challenge'),
                    ),
                    TextButton(
                      onPressed: () =>
                          c.dismissChallengeSuggestion(s.challengeKey),
                      child: const Text('Dismiss'),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: FansivibeSpacing.sm),
        ],
        for (final ch in c.challenges) ...[
          AtelierCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(
                      child: Text(
                        ch.title,
                        style: Theme.of(
                          context,
                        ).textTheme.titleLarge?.copyWith(fontSize: 17),
                      ),
                    ),
                    const SizedBox(width: FansivibeSpacing.sm),
                    AtelierPill(
                      label: ch.status.label,
                      tone: ch.isCompleted
                          ? AtelierTone.success
                          : ch.isActive
                          ? AtelierTone.primary
                          : AtelierTone.neutral,
                    ),
                  ],
                ),
                const SizedBox(height: FansivibeSpacing.xs),
                Text(
                  '${ch.progressCompleted} of ${ch.progressTotal} steps confirmed',
                  style: Theme.of(context).textTheme.labelSmall,
                ),
                const SizedBox(height: FansivibeSpacing.xs + 2),
                AtelierProgressBar(
                  ratio: ch.progressTotal == 0
                      ? 0
                      : ch.progressCompleted / ch.progressTotal,
                ),
                const SizedBox(height: FansivibeSpacing.xs),
                for (final step in ch.activities)
                  CheckboxListTile(
                    contentPadding: EdgeInsets.zero,
                    dense: true,
                    controlAffinity: ListTileControlAffinity.leading,
                    title: Text(step.label),
                    value: step.completed,
                    onChanged: !ch.isActive
                        ? null
                        : (_) => c.toggleChallengeStep(
                            challengeId: ch.challengeId,
                            stepId: step.stepId,
                          ),
                  ),
                const SizedBox(height: FansivibeSpacing.xs),
                Wrap(
                  spacing: FansivibeSpacing.xs,
                  runSpacing: FansivibeSpacing.xs,
                  children: [
                    if (ch.isActive && ch.allStepsCompleted)
                      FilledButton(
                        onPressed: () => c.updateChallengeStatus(
                          ch.challengeId,
                          HomeChallengeStatus.completed,
                        ),
                        child: const Text('Confirm completion'),
                      ),
                    if (ch.isActive)
                      TextButton(
                        onPressed: () => c.updateChallengeStatus(
                          ch.challengeId,
                          HomeChallengeStatus.paused,
                        ),
                        child: const Text('Pause'),
                      ),
                    if (ch.isPaused)
                      TextButton(
                        onPressed: () => c.updateChallengeStatus(
                          ch.challengeId,
                          HomeChallengeStatus.active,
                        ),
                        child: const Text('Resume'),
                      ),
                    if (!ch.isCompleted)
                      TextButton(
                        onPressed: () => c.updateChallengeStatus(
                          ch.challengeId,
                          HomeChallengeStatus.withdrawn,
                        ),
                        child: const Text('Withdraw'),
                      ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: FansivibeSpacing.sm),
        ],
      ],
    );
  }

  Widget _buildActionsSection(BuildContext context) {
    final c = widget.controller;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            const Expanded(
              child: AtelierEyebrow('Real-world actions & outcomes'),
            ),
            OutlinedButton.icon(
              onPressed: () => _showReportActionDialog(context),
              icon: const Icon(Icons.check_circle_outline_rounded, size: 18),
              label: const Text('Report action'),
            ),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.sm),
        if (c.actions.isEmpty)
          AtelierCard(
            color: PrototypeTheme.subtleSurface(context),
            child: Text(
              'No real-world actions reported yet. Record when you wear an outfit or test a cut.',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          )
        else
          for (final action in c.actions) ...[
            AtelierCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(
                        child: Text(
                          action.title,
                          style: Theme.of(
                            context,
                          ).textTheme.titleLarge?.copyWith(fontSize: 17),
                        ),
                      ),
                      const SizedBox(width: FansivibeSpacing.sm),
                      AtelierPill(
                        label: action.lifecycleState,
                        tone: action.isWithdrawn
                            ? AtelierTone.neutral
                            : AtelierTone.primary,
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${action.actionType.label} · Customer-reported (${action.datePrecision.label})',
                    style: Theme.of(context).textTheme.labelSmall,
                  ),
                  if (action.outcome != null &&
                      !action.outcome!.isWithdrawn) ...[
                    const SizedBox(height: FansivibeSpacing.sm),
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(FansivibeSpacing.sm + 4),
                      decoration: BoxDecoration(
                        color: PrototypeTheme.subtleSurface(context),
                        borderRadius: FansivibeRadius.smdBorder,
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Outcome: ${action.outcome!.outcome.label}',
                            style: Theme.of(context).textTheme.bodyMedium
                                ?.copyWith(fontWeight: FontWeight.w600),
                          ),
                          if (action.outcome!.feedbackNote != null) ...[
                            const SizedBox(height: 2),
                            Text(
                              action.outcome!.feedbackNote!,
                              style: Theme.of(context).textTheme.bodyMedium,
                            ),
                          ],
                          if (action.nextAction.kind != 'none') ...[
                            const SizedBox(height: FansivibeSpacing.xs + 2),
                            Text(
                              'Next: ${action.nextAction.title} — ${action.nextAction.description}',
                              style: Theme.of(context).textTheme.labelSmall,
                            ),
                            if (action.nextAction.destination != null)
                              Align(
                                alignment: Alignment.centerLeft,
                                child: TextButton(
                                  onPressed: () {
                                    if (action.nextAction.destination ==
                                        'style_progress_habits') {
                                      widget.onNavigateSection(2);
                                    } else {
                                      widget.onOpenStylist(
                                        action.nextAction.editableDraft,
                                      );
                                    }
                                  },
                                  child: Text(action.nextAction.title),
                                ),
                              ),
                          ],
                        ],
                      ),
                    ),
                  ],
                  const SizedBox(height: FansivibeSpacing.xs + 2),
                  Wrap(
                    spacing: FansivibeSpacing.xs,
                    runSpacing: FansivibeSpacing.xs,
                    children: [
                      if (!action.isWithdrawn &&
                          (action.outcome == null ||
                              action.outcome!.isWithdrawn))
                        FilledButton.tonal(
                          onPressed: () => _showOutcomeDialog(context, action),
                          child: const Text('Record outcome'),
                        ),
                      if (!action.isWithdrawn &&
                          action.outcome != null &&
                          !action.outcome!.isWithdrawn) ...[
                        TextButton(
                          onPressed: () => _showOutcomeDialog(
                            context,
                            action,
                            existing: action.outcome,
                          ),
                          child: const Text('Edit outcome'),
                        ),
                        TextButton(
                          onPressed: () => c.withdrawOutcome(action.actionId),
                          child: const Text('Withdraw outcome'),
                        ),
                      ],
                      if (!action.isWithdrawn) ...[
                        TextButton(
                          onPressed: () => _showReportActionDialog(
                            context,
                            existing: action,
                          ),
                          child: const Text('Edit action'),
                        ),
                        TextButton(
                          onPressed: () => c.withdrawAction(action.actionId),
                          child: const Text('Withdraw action'),
                        ),
                      ],
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: FansivibeSpacing.sm),
          ],
      ],
    );
  }

  Future<void> _showGoalDialog(
    BuildContext context, {
    HomeStyleGoal? existing,
  }) async {
    var category = existing?.category ?? 'personal_style';
    var priority = existing?.priority ?? HomeGoalPriority.medium;
    final outcomeCtrl = TextEditingController(
      text: existing?.desiredOutcome ?? '',
    );
    final dateCtrl = TextEditingController(text: existing?.targetDate ?? '');
    String? errorText;

    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialog) => AlertDialog(
          title: Text(existing == null ? 'New style goal' : 'Edit style goal'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                DropdownButtonFormField<String>(
                  initialValue: category,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Category'),
                  items: [
                    for (final (id, label)
                        in StyleProgressPrototypeController.categories)
                      DropdownMenuItem(value: id, child: Text(label)),
                  ],
                  onChanged: existing != null
                      ? null
                      : (v) {
                          if (v != null) setDialog(() => category = v);
                        },
                ),
                const SizedBox(height: FansivibeSpacing.sm),
                TextField(
                  controller: outcomeCtrl,
                  decoration: InputDecoration(
                    labelText: 'Desired outcome',
                    errorText: errorText,
                  ),
                  maxLines: 2,
                ),
                const SizedBox(height: FansivibeSpacing.sm),
                DropdownButtonFormField<HomeGoalPriority>(
                  initialValue: priority,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Priority'),
                  items: [
                    for (final p in HomeGoalPriority.values)
                      DropdownMenuItem(value: p, child: Text(p.label)),
                  ],
                  onChanged: (v) {
                    if (v != null) setDialog(() => priority = v);
                  },
                ),
                if (existing == null) ...[
                  const SizedBox(height: FansivibeSpacing.sm),
                  TextField(
                    controller: dateCtrl,
                    decoration: const InputDecoration(
                      labelText: 'Optional target date (YYYY-MM-DD)',
                    ),
                  ),
                ],
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () {
                if (outcomeCtrl.text.trim().isEmpty) {
                  setDialog(() => errorText = 'Describe your goal first.');
                  return;
                }
                Navigator.of(ctx).pop(true);
              },
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );

    if (saved == true) {
      if (existing == null) {
        widget.controller.createGoal(
          category: category,
          desiredOutcome: outcomeCtrl.text.trim(),
          priority: priority,
          targetDate: dateCtrl.text.trim(),
        );
      } else {
        widget.controller.updateGoal(
          goalId: existing.goalId,
          desiredOutcome: outcomeCtrl.text.trim(),
          priority: priority,
        );
      }
    }
    outcomeCtrl.dispose();
    dateCtrl.dispose();
  }

  Future<void> _showAddTaskDialog(
    BuildContext context,
    HomeStyleGoal goal,
  ) async {
    final ctrl = TextEditingController();
    String? errorText;
    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialog) => AlertDialog(
          title: const Text('Add preparation step'),
          content: TextField(
            controller: ctrl,
            decoration: InputDecoration(
              labelText: 'Step description',
              errorText: errorText,
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () {
                if (ctrl.text.trim().isEmpty) {
                  setDialog(() => errorText = 'Enter a preparation step.');
                  return;
                }
                Navigator.of(ctx).pop(true);
              },
              child: const Text('Add'),
            ),
          ],
        ),
      ),
    );
    if (saved == true) {
      widget.controller.addPreparationTask(
        goalId: goal.goalId,
        title: ctrl.text.trim(),
      );
    }
    ctrl.dispose();
  }

  Future<void> _showReportActionDialog(
    BuildContext context, {
    HomeRealWorldAction? existing,
  }) async {
    var actionType = existing?.actionType ?? HomeActionType.woreSelectedOutfit;
    var precision = existing?.datePrecision ?? HomeActionDatePrecision.exact;
    final titleCtrl = TextEditingController(text: existing?.title ?? '');
    final dateCtrl = TextEditingController(
      text: existing?.occurredOn ?? '2026-12-17',
    );
    String? goalId = existing?.goalId;
    String? errorText;

    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialog) => AlertDialog(
          title: Text(
            existing == null ? 'Report real-world action' : 'Edit action',
          ),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                if (existing == null)
                  DropdownButtonFormField<HomeActionType>(
                    initialValue: actionType,
                    isExpanded: true,
                    decoration: const InputDecoration(labelText: 'Action type'),
                    items: [
                      for (final t in HomeActionType.values)
                        DropdownMenuItem(value: t, child: Text(t.label)),
                    ],
                    onChanged: (v) {
                      if (v != null) setDialog(() => actionType = v);
                    },
                  ),
                const SizedBox(height: FansivibeSpacing.sm),
                TextField(
                  controller: titleCtrl,
                  decoration: InputDecoration(
                    labelText: 'What did you do?',
                    errorText: errorText,
                  ),
                ),
                const SizedBox(height: FansivibeSpacing.sm),
                DropdownButtonFormField<HomeActionDatePrecision>(
                  initialValue: precision,
                  isExpanded: true,
                  decoration: const InputDecoration(
                    labelText: 'Date precision',
                  ),
                  items: [
                    for (final p in HomeActionDatePrecision.values)
                      DropdownMenuItem(value: p, child: Text(p.label)),
                  ],
                  onChanged: (v) {
                    if (v != null) setDialog(() => precision = v);
                  },
                ),
                if (precision == HomeActionDatePrecision.exact) ...[
                  const SizedBox(height: FansivibeSpacing.sm),
                  TextField(
                    controller: dateCtrl,
                    decoration: const InputDecoration(
                      labelText: 'Date (YYYY-MM-DD)',
                    ),
                  ),
                ],
                if (existing == null && widget.controller.goals.isNotEmpty) ...[
                  const SizedBox(height: FansivibeSpacing.sm),
                  DropdownButtonFormField<String?>(
                    initialValue: goalId,
                    isExpanded: true,
                    decoration: const InputDecoration(
                      labelText: 'Optional linked goal',
                    ),
                    items: [
                      const DropdownMenuItem<String?>(
                        value: null,
                        child: Text('None'),
                      ),
                      for (final g in widget.controller.goals)
                        DropdownMenuItem<String?>(
                          value: g.goalId,
                          child: Text(
                            g.desiredOutcome,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                    ],
                    onChanged: (v) => setDialog(() => goalId = v),
                  ),
                ],
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () {
                if (titleCtrl.text.trim().isEmpty) {
                  setDialog(() => errorText = 'Describe what you did.');
                  return;
                }
                Navigator.of(ctx).pop(true);
              },
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );

    if (saved == true) {
      if (existing == null) {
        widget.controller.reportAction(
          actionType: actionType,
          title: titleCtrl.text.trim(),
          precision: precision,
          occurredOn: precision == HomeActionDatePrecision.exact
              ? dateCtrl.text.trim()
              : null,
          goalId: goalId,
        );
      } else {
        widget.controller.correctAction(
          actionId: existing.actionId,
          title: titleCtrl.text.trim(),
          precision: precision,
          occurredOn: precision == HomeActionDatePrecision.exact
              ? dateCtrl.text.trim()
              : null,
        );
      }
    }
    titleCtrl.dispose();
    dateCtrl.dispose();
  }

  Future<void> _showOutcomeDialog(
    BuildContext context,
    HomeRealWorldAction action, {
    HomeStyleOutcome? existing,
  }) async {
    var choice = existing?.outcome ?? HomeOutcomeChoice.satisfied;
    final noteCtrl = TextEditingController(text: existing?.feedbackNote ?? '');
    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialog) => AlertDialog(
          title: Text(existing == null ? 'Record outcome' : 'Edit outcome'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              DropdownButtonFormField<HomeOutcomeChoice>(
                initialValue: choice,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'How did it go?'),
                items: [
                  for (final c in HomeOutcomeChoice.values)
                    DropdownMenuItem(value: c, child: Text(c.label)),
                ],
                onChanged: (v) {
                  if (v != null) setDialog(() => choice = v);
                },
              ),
              const SizedBox(height: FansivibeSpacing.sm),
              TextField(
                controller: noteCtrl,
                decoration: const InputDecoration(labelText: 'Optional note'),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.of(ctx).pop(true),
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );
    if (saved == true) {
      final note = noteCtrl.text.trim();
      widget.controller.recordOrEditOutcome(
        actionId: action.actionId,
        choice: choice,
        feedbackNote: note.isEmpty ? null : note,
      );
    }
    noteCtrl.dispose();
  }
}

class _GoalAtelierCard extends StatelessWidget {
  const _GoalAtelierCard({
    required this.goal,
    required this.expanded,
    required this.onToggleExpand,
    required this.onEdit,
    required this.onStatusChange,
    required this.onAddTask,
    required this.onToggleTask,
  });

  final HomeStyleGoal goal;
  final bool expanded;
  final VoidCallback onToggleExpand;
  final VoidCallback onEdit;
  final ValueChanged<HomeGoalStatus> onStatusChange;
  final VoidCallback onAddTask;
  final ValueChanged<HomePreparationTask> onToggleTask;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final meta = atelierCategoryMeta(goal.category);
    final progress = goal.preparationProgress;

    final statusTone = switch (goal.status) {
      HomeGoalStatus.completed => AtelierTone.success,
      HomeGoalStatus.inProgress => AtelierTone.primary,
      HomeGoalStatus.paused => AtelierTone.warning,
      _ => AtelierTone.neutral,
    };

    return AtelierCard(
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
                  color: scheme.primaryContainer,
                  borderRadius: FansivibeRadius.smdBorder,
                ),
                child: Icon(
                  meta.icon,
                  size: 20,
                  color: scheme.onPrimaryContainer,
                ),
              ),
              const SizedBox(width: FansivibeSpacing.sm + 4),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      goal.desiredOutcome,
                      style: Theme.of(
                        context,
                      ).textTheme.titleLarge?.copyWith(fontSize: 17),
                    ),
                    const SizedBox(height: 4),
                    Wrap(
                      spacing: FansivibeSpacing.xs + 2,
                      runSpacing: FansivibeSpacing.xs,
                      children: [
                        AtelierPill(label: goal.status.label, tone: statusTone),
                        AtelierPill(
                          label: '${goal.priority?.label ?? "Medium"} priority',
                          tone: AtelierTone.neutral,
                        ),
                        if (goal.targetDate != null)
                          AtelierPill(
                            label: goal.targetDate!,
                            icon: Icons.calendar_today_outlined,
                            tone: AtelierTone.neutral,
                          ),
                      ],
                    ),
                  ],
                ),
              ),
              IconButton(
                tooltip: expanded
                    ? 'Collapse preparation'
                    : 'Expand preparation',
                onPressed: onToggleExpand,
                icon: Icon(
                  expanded
                      ? Icons.keyboard_arrow_up_rounded
                      : Icons.keyboard_arrow_down_rounded,
                ),
              ),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.sm + 4),
          Row(
            children: [
              Expanded(
                child: AtelierProgressBar(
                  ratio: progress.ratio,
                  color: goal.status == HomeGoalStatus.completed
                      ? PrototypeTheme.successColor(context)
                      : scheme.primary,
                ),
              ),
              const SizedBox(width: FansivibeSpacing.sm),
              Text(
                '${progress.completedTasks}/${progress.totalActiveTasks} prep',
                style: Theme.of(context).textTheme.labelSmall,
              ),
            ],
          ),
          AnimatedSize(
            duration: FansivibeLayout.feedbackDuration,
            curve: Curves.easeOutCubic,
            child: expanded
                ? Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const SizedBox(height: FansivibeSpacing.sm),
                      Divider(color: scheme.outlineVariant),
                      if (goal.tasks.isEmpty)
                        Padding(
                          padding: const EdgeInsets.symmetric(
                            vertical: FansivibeSpacing.xs,
                          ),
                          child: Text(
                            'No preparation steps yet.',
                            style: Theme.of(context).textTheme.bodyMedium,
                          ),
                        )
                      else
                        for (final task in goal.tasks)
                          CheckboxListTile(
                            contentPadding: EdgeInsets.zero,
                            dense: true,
                            controlAffinity: ListTileControlAffinity.leading,
                            title: Text(
                              task.title,
                              style: TextStyle(
                                decoration: task.isCompleted
                                    ? TextDecoration.lineThrough
                                    : null,
                              ),
                            ),
                            value: task.isCompleted,
                            onChanged: (_) => onToggleTask(task),
                          ),
                      Wrap(
                        spacing: FansivibeSpacing.xs,
                        runSpacing: FansivibeSpacing.xs,
                        children: [
                          if (goal.status != HomeGoalStatus.cancelled)
                            TextButton.icon(
                              onPressed: onAddTask,
                              icon: const Icon(Icons.add_rounded, size: 18),
                              label: const Text('Add step'),
                            ),
                          TextButton(
                            onPressed: onEdit,
                            child: const Text('Edit'),
                          ),
                          if (goal.status == HomeGoalStatus.planned ||
                              goal.status == HomeGoalStatus.paused)
                            TextButton(
                              onPressed: () =>
                                  onStatusChange(HomeGoalStatus.inProgress),
                              child: Text(
                                goal.status == HomeGoalStatus.paused
                                    ? 'Resume'
                                    : 'Start',
                              ),
                            ),
                          if (goal.status == HomeGoalStatus.inProgress ||
                              goal.status == HomeGoalStatus.planned)
                            TextButton(
                              onPressed: () =>
                                  onStatusChange(HomeGoalStatus.paused),
                              child: const Text('Pause'),
                            ),
                          if (goal.status != HomeGoalStatus.completed &&
                              goal.status != HomeGoalStatus.cancelled)
                            TextButton(
                              onPressed: () =>
                                  onStatusChange(HomeGoalStatus.completed),
                              child: const Text('Complete'),
                            ),
                          if (goal.status != HomeGoalStatus.cancelled &&
                              goal.status != HomeGoalStatus.completed)
                            TextButton(
                              onPressed: () =>
                                  onStatusChange(HomeGoalStatus.cancelled),
                              child: const Text('Cancel goal'),
                            ),
                        ],
                      ),
                    ],
                  )
                : const SizedBox.shrink(),
          ),
        ],
      ),
    );
  }
}
