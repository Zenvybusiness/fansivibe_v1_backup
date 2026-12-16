import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/shared/theme/fansivibe_layout.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:flutter/material.dart';

import 'style_progress_shared_widgets.dart';
import 'style_progress_theme.dart';

/// Goals, preparation tasks, style challenges, and real-world actions section
/// for Style Progress, preserving the H06-R3 Atelier design with live backend
/// mutations via [HomeExperienceController].
class StyleProgressGoalsSection extends StatefulWidget {
  const StyleProgressGoalsSection({
    super.key,
    required this.controller,
    required this.onNavigateSection,
    required this.onOpenDestination,
  });

  final HomeExperienceController controller;
  final ValueChanged<int> onNavigateSection;
  final Future<void> Function(String destination, {String? editableDraft})
  onOpenDestination;

  @override
  State<StyleProgressGoalsSection> createState() =>
      _StyleProgressGoalsSectionState();
}

class _StyleProgressGoalsSectionState extends State<StyleProgressGoalsSection> {
  static const _categories = <(String id, String label)>[
    ('hair', 'Hair'),
    ('beard', 'Beard'),
    ('personal_style', 'Personal Style'),
    ('wardrobe', 'Wardrobe'),
    ('occasion', 'Occasion'),
    ('clothing_fit', 'Clothing Fit'),
    ('skin_appearance', 'Skin Appearance'),
    ('other', 'Other'),
  ];

  String _filter = 'all';
  final Map<String, bool> _expanded = <String, bool>{};

  bool _isExpanded(HomeStyleGoal goal) =>
      _expanded[goal.goalId] ??
      (goal.status == HomeGoalStatus.inProgress ||
          goal.status == HomeGoalStatus.planned);

  @override
  Widget build(BuildContext context) {
    final c = widget.controller;
    final progress = c.experience.progress;
    final snapshot = c.styleProgress;

    if (c.progressPort == null) {
      return AtelierUnavailableView(
        title: 'Style goals are not connected',
        message: 'Goal records are currently unavailable.',
        onRetry: progress.retryable ? () => c.retry(HomeSource.progress) : null,
      );
    }
    if (progress.availability == HomeAvailability.loading) {
      return const AtelierLoadingView(message: 'Loading your style goals…');
    }
    if (snapshot == null ||
        snapshot.availability == HomeDependencyAvailability.unavailable) {
      return AtelierUnavailableView(
        title: 'Could not load style goals',
        message: 'Check your connection and retry to manage goals and tasks.',
        onRetry: () => c.retry(HomeSource.progress),
      );
    }
    if (snapshot.availability == HomeDependencyAvailability.unauthorized) {
      return const AtelierEmptyView(
        icon: Icons.lock_outline_rounded,
        title: 'Sign in required',
        message: 'Sign in to view and manage your style goals.',
      );
    }

    final goals = snapshot.goals;
    final filteredGoals = switch (_filter) {
      'active' => goals.where(
        (g) =>
            g.status == HomeGoalStatus.inProgress ||
            g.status == HomeGoalStatus.planned,
      ),
      'paused' => goals.where((g) => g.status == HomeGoalStatus.paused),
      'completed' => goals.where((g) => g.status == HomeGoalStatus.completed),
      _ => goals,
    }.toList(growable: false);

    final mutating = c.isMutatingProgress;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Wrap(
          spacing: FansivibeSpacing.sm,
          runSpacing: FansivibeSpacing.xs,
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text(
              'Goals & Preparation',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            FilledButton.icon(
              onPressed: mutating ? null : () => _showGoalDialog(context),
              icon: const Icon(Icons.add_rounded, size: 18),
              label: const Text('New goal'),
            ),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.sm),
        if (goals.isNotEmpty) ...[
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
        if (goals.isEmpty)
          AtelierEmptyView(
            icon: Icons.flag_outlined,
            title: 'No goals yet',
            message:
                'Start with one outfit, grooming, or wardrobe direction you want to prepare for.',
            actionLabel: 'Create first goal',
            onAction: mutating ? null : () => _showGoalDialog(context),
          )
        else if (filteredGoals.isEmpty)
          AtelierCard(
            color: StyleProgressTheme.subtleSurface(context),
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
              busy: mutating,
              onToggleExpand: () =>
                  setState(() => _expanded[goal.goalId] = !_isExpanded(goal)),
              onEdit: () => _showGoalDialog(context, existing: goal),
              onStatusChange: (status) =>
                  c.updateStyleGoal(goalId: goal.goalId, status: status),
              onAddTask: () => _showAddTaskDialog(context, goal),
              onToggleTask: (task) =>
                  c.togglePreparationTask(goalId: goal.goalId, task: task),
            ),
            const SizedBox(height: FansivibeSpacing.sm + 4),
          ],
        const SizedBox(height: FansivibeSpacing.md),
        _buildChallengesSection(context),
        const SizedBox(height: FansivibeSpacing.lg),
        _buildActionsSection(context, goals),
      ],
    );
  }

  Widget _buildChallengesSection(BuildContext context) {
    final c = widget.controller;
    final challengesSnap = c.styleChallenges;
    final suggestions =
        challengesSnap?.eligibleSuggestions ??
        const <HomeChallengeSuggestion>[];
    final challenges =
        challengesSnap?.challenges ?? const <HomeStyleChallenge>[];
    final busy = c.isMutatingChallenge;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const AtelierEyebrow('Style challenges'),
        const SizedBox(height: FansivibeSpacing.sm),
        if (challengesSnap?.availability ==
            HomeDependencyAvailability.unavailable)
          AtelierUnavailableView(
            title: 'Challenges unavailable',
            message: 'Retry to load optional style challenges.',
            onRetry: c.retryChallenges,
          )
        else if (suggestions.isEmpty && challenges.isEmpty)
          AtelierCard(
            color: StyleProgressTheme.subtleSurface(context),
            child: Text(
              'Optional style challenges appear here when relevant to your goals.',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          )
        else ...[
          for (final s in suggestions) ...[
            AtelierCard(
              color: StyleProgressTheme.warmAccentSurface(context),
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
                        onPressed: busy
                            ? null
                            : () => c.acceptOrDismissChallenge(
                                challengeKey: s.challengeKey,
                                action: 'accept',
                              ),
                        child: const Text('Accept challenge'),
                      ),
                      TextButton(
                        onPressed: busy
                            ? null
                            : () => c.acceptOrDismissChallenge(
                                challengeKey: s.challengeKey,
                                action: 'dismiss',
                              ),
                        child: const Text('Dismiss'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: FansivibeSpacing.sm),
          ],
          for (final ch in challenges) ...[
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
                      onChanged: busy || !ch.isActive
                          ? null
                          : (_) => c.updateChallenge(
                              challengeId: ch.challengeId,
                              expectedVersion: ch.version,
                              stepId: step.stepId,
                              stepCompleted: !step.completed,
                            ),
                    ),
                  const SizedBox(height: FansivibeSpacing.xs),
                  Wrap(
                    spacing: FansivibeSpacing.xs,
                    runSpacing: FansivibeSpacing.xs,
                    children: [
                      if (ch.isActive && ch.allStepsCompleted)
                        FilledButton(
                          onPressed: busy
                              ? null
                              : () => c.updateChallenge(
                                  challengeId: ch.challengeId,
                                  expectedVersion: ch.version,
                                  action: 'complete',
                                ),
                          child: const Text('Confirm completion'),
                        ),
                      if (ch.isActive)
                        TextButton(
                          onPressed: busy
                              ? null
                              : () => c.updateChallenge(
                                  challengeId: ch.challengeId,
                                  expectedVersion: ch.version,
                                  action: 'pause',
                                ),
                          child: const Text('Pause'),
                        ),
                      if (ch.isPaused)
                        TextButton(
                          onPressed: busy
                              ? null
                              : () => c.updateChallenge(
                                  challengeId: ch.challengeId,
                                  expectedVersion: ch.version,
                                  action: 'resume',
                                ),
                          child: const Text('Resume'),
                        ),
                      if (!ch.isCompleted &&
                          ch.status != HomeChallengeStatus.withdrawn)
                        TextButton(
                          onPressed: busy
                              ? null
                              : () => c.updateChallenge(
                                  challengeId: ch.challengeId,
                                  expectedVersion: ch.version,
                                  action: 'withdraw',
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
      ],
    );
  }

  Widget _buildActionsSection(BuildContext context, List<HomeStyleGoal> goals) {
    final c = widget.controller;
    final actionsSnap = c.styleActions;
    final actions = actionsSnap?.actions ?? const <HomeRealWorldAction>[];
    final busy = c.isMutatingAction;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Wrap(
          spacing: FansivibeSpacing.sm,
          runSpacing: FansivibeSpacing.xs,
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            const AtelierEyebrow('Real-world actions & outcomes'),
            OutlinedButton.icon(
              onPressed: busy
                  ? null
                  : () => _showReportActionDialog(context, goals: goals),
              icon: const Icon(Icons.check_circle_outline_rounded, size: 18),
              label: const Text('Report action'),
            ),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.sm),
        if (actionsSnap?.availability == HomeDependencyAvailability.unavailable)
          AtelierUnavailableView(
            title: 'Actions unavailable',
            message: 'Retry to load your real-world actions and outcomes.',
            onRetry: c.retryActions,
          )
        else if (actions.isEmpty)
          AtelierCard(
            color: StyleProgressTheme.subtleSurface(context),
            child: Text(
              'No real-world actions reported yet. Record when you wear an outfit or test a cut.',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          )
        else
          for (final action in actions) ...[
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
                        color: StyleProgressTheme.subtleSurface(context),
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
                                    final dest = action.nextAction.destination!;
                                    if (dest == 'style_progress_habits') {
                                      widget.onNavigateSection(2);
                                    } else if (dest == 'style_progress_goals') {
                                      widget.onNavigateSection(1);
                                    } else if (dest ==
                                        'style_progress_journey') {
                                      widget.onNavigateSection(3);
                                    } else {
                                      widget.onOpenDestination(
                                        dest,
                                        editableDraft:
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
                          onPressed: busy
                              ? null
                              : () => _showOutcomeDialog(context, action),
                          child: const Text('Record outcome'),
                        ),
                      if (!action.isWithdrawn &&
                          action.outcome != null &&
                          !action.outcome!.isWithdrawn) ...[
                        TextButton(
                          onPressed: busy
                              ? null
                              : () => _showOutcomeDialog(
                                  context,
                                  action,
                                  existing: action.outcome,
                                ),
                          child: const Text('Edit outcome'),
                        ),
                        TextButton(
                          onPressed: busy
                              ? null
                              : () => c.correctOrWithdrawOutcome(
                                  outcomeId: action.outcome!.outcomeId,
                                  expectedVersion: action.outcome!.version,
                                  operation: 'withdraw',
                                ),
                          child: const Text('Withdraw outcome'),
                        ),
                      ],
                      if (!action.isWithdrawn) ...[
                        TextButton(
                          onPressed: busy
                              ? null
                              : () => _showReportActionDialog(
                                  context,
                                  goals: goals,
                                  existing: action,
                                ),
                          child: const Text('Edit action'),
                        ),
                        TextButton(
                          onPressed: busy
                              ? null
                              : () => c.correctOrWithdrawAction(
                                  actionId: action.actionId,
                                  expectedVersion: action.version,
                                  operation: 'withdraw',
                                ),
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
    final res = await showDialog<_GoalDialogResult>(
      context: context,
      builder: (_) =>
          _GoalEditDialog(categories: _categories, existing: existing),
    );
    if (res == null) return;
    if (existing == null) {
      await widget.controller.createStyleGoal(
        category: res.category,
        desiredOutcome: res.desiredOutcome,
        priority: res.priority,
        targetDate: res.targetDate,
      );
    } else {
      await widget.controller.updateStyleGoal(
        goalId: existing.goalId,
        desiredOutcome: res.desiredOutcome,
        priority: res.priority,
      );
    }
  }

  Future<void> _showAddTaskDialog(
    BuildContext context,
    HomeStyleGoal goal,
  ) async {
    final title = await showDialog<String>(
      context: context,
      builder: (_) => const _AddTaskDialog(),
    );
    if (title == null || title.isEmpty) return;
    await widget.controller.createPreparationTask(
      goalId: goal.goalId,
      title: title,
    );
  }

  Future<void> _showReportActionDialog(
    BuildContext context, {
    required List<HomeStyleGoal> goals,
    HomeRealWorldAction? existing,
  }) async {
    final res = await showDialog<_ActionDialogResult>(
      context: context,
      builder: (_) => _ReportActionDialog(goals: goals, existing: existing),
    );
    if (res == null) return;
    if (existing == null) {
      await widget.controller.reportRealWorldAction(
        actionType: res.actionType,
        title: res.title,
        datePrecision: res.precision,
        occurredOn: res.occurredOn,
        approximatePeriod: res.approximatePeriod,
        goalId: res.goalId,
      );
    } else {
      await widget.controller.correctOrWithdrawAction(
        actionId: existing.actionId,
        expectedVersion: existing.version,
        operation: 'correct',
        title: res.title,
        datePrecision: res.precision.wireValue,
        occurredOn: res.occurredOn,
        approximatePeriod: res.approximatePeriod,
      );
    }
  }

  Future<void> _showOutcomeDialog(
    BuildContext context,
    HomeRealWorldAction action, {
    HomeStyleOutcome? existing,
  }) async {
    final res = await showDialog<_OutcomeDialogResult>(
      context: context,
      builder: (_) => _OutcomeEditDialog(existing: existing),
    );
    if (res == null) return;
    if (existing == null) {
      await widget.controller.reportOutcome(
        actionId: action.actionId,
        outcome: res.choice,
        feedbackNote: res.feedbackNote,
      );
    } else {
      await widget.controller.correctOrWithdrawOutcome(
        outcomeId: existing.outcomeId,
        expectedVersion: existing.version,
        operation: 'correct',
        outcome: res.choice,
        feedbackNote: res.feedbackNote,
      );
    }
  }
}

class _GoalAtelierCard extends StatelessWidget {
  const _GoalAtelierCard({
    required this.goal,
    required this.expanded,
    required this.busy,
    required this.onToggleExpand,
    required this.onEdit,
    required this.onStatusChange,
    required this.onAddTask,
    required this.onToggleTask,
  });

  final HomeStyleGoal goal;
  final bool expanded;
  final bool busy;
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
                      ? StyleProgressTheme.successColor(context)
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
                            onChanged: busy ? null : (_) => onToggleTask(task),
                          ),
                      Wrap(
                        spacing: FansivibeSpacing.xs,
                        runSpacing: FansivibeSpacing.xs,
                        children: [
                          if (goal.status != HomeGoalStatus.cancelled)
                            TextButton.icon(
                              onPressed: busy ? null : onAddTask,
                              icon: const Icon(Icons.add_rounded, size: 18),
                              label: const Text('Add step'),
                            ),
                          TextButton(
                            onPressed: busy ? null : onEdit,
                            child: const Text('Edit'),
                          ),
                          if (goal.status == HomeGoalStatus.planned ||
                              goal.status == HomeGoalStatus.paused)
                            TextButton(
                              onPressed: busy
                                  ? null
                                  : () => onStatusChange(
                                      HomeGoalStatus.inProgress,
                                    ),
                              child: Text(
                                goal.status == HomeGoalStatus.paused
                                    ? 'Resume'
                                    : 'Start',
                              ),
                            ),
                          if (goal.status == HomeGoalStatus.inProgress ||
                              goal.status == HomeGoalStatus.planned)
                            TextButton(
                              onPressed: busy
                                  ? null
                                  : () => onStatusChange(HomeGoalStatus.paused),
                              child: const Text('Pause'),
                            ),
                          if (goal.status != HomeGoalStatus.completed &&
                              goal.status != HomeGoalStatus.cancelled)
                            TextButton(
                              onPressed: busy
                                  ? null
                                  : () => onStatusChange(
                                      HomeGoalStatus.completed,
                                    ),
                              child: const Text('Complete'),
                            ),
                          if (goal.status != HomeGoalStatus.cancelled &&
                              goal.status != HomeGoalStatus.completed)
                            TextButton(
                              onPressed: busy
                                  ? null
                                  : () => onStatusChange(
                                      HomeGoalStatus.cancelled,
                                    ),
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

class _GoalDialogResult {
  const _GoalDialogResult({
    required this.category,
    required this.desiredOutcome,
    required this.priority,
    this.targetDate,
  });
  final String category;
  final String desiredOutcome;
  final HomeGoalPriority priority;
  final String? targetDate;
}

class _GoalEditDialog extends StatefulWidget {
  const _GoalEditDialog({required this.categories, this.existing});
  final List<(String id, String label)> categories;
  final HomeStyleGoal? existing;

  @override
  State<_GoalEditDialog> createState() => _GoalEditDialogState();
}

class _GoalEditDialogState extends State<_GoalEditDialog> {
  late String _category = widget.existing?.category ?? 'personal_style';
  late HomeGoalPriority _priority =
      widget.existing?.priority ?? HomeGoalPriority.medium;
  late final TextEditingController _outcomeCtrl = TextEditingController(
    text: widget.existing?.desiredOutcome ?? '',
  );
  late final TextEditingController _dateCtrl = TextEditingController(
    text: widget.existing?.targetDate ?? '',
  );
  String? _errorText;

  @override
  void dispose() {
    _outcomeCtrl.dispose();
    _dateCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final existing = widget.existing;
    return AlertDialog(
      title: Text(existing == null ? 'New style goal' : 'Edit style goal'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            DropdownButtonFormField<String>(
              initialValue: _category,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Category'),
              items: [
                for (final (id, label) in widget.categories)
                  DropdownMenuItem(value: id, child: Text(label)),
              ],
              onChanged: existing != null
                  ? null
                  : (v) {
                      if (v != null) setState(() => _category = v);
                    },
            ),
            const SizedBox(height: FansivibeSpacing.sm),
            TextField(
              controller: _outcomeCtrl,
              decoration: InputDecoration(
                labelText: 'Desired outcome',
                errorText: _errorText,
              ),
              maxLines: 2,
              onChanged: (_) {
                if (_errorText != null) setState(() => _errorText = null);
              },
            ),
            const SizedBox(height: FansivibeSpacing.sm),
            DropdownButtonFormField<HomeGoalPriority>(
              initialValue: _priority,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Priority'),
              items: [
                for (final p in HomeGoalPriority.values)
                  DropdownMenuItem(value: p, child: Text(p.label)),
              ],
              onChanged: (v) {
                if (v != null) setState(() => _priority = v);
              },
            ),
            if (existing == null) ...[
              const SizedBox(height: FansivibeSpacing.sm),
              TextField(
                controller: _dateCtrl,
                decoration: InputDecoration(
                  labelText: 'Optional target date (YYYY-MM-DD)',
                  suffixIcon: IconButton(
                    tooltip: 'Pick target date',
                    icon: const Icon(Icons.calendar_today_outlined, size: 18),
                    onPressed: () async {
                      final now = DateTime.now();
                      final picked = await showDatePicker(
                        context: context,
                        initialDate: now,
                        firstDate: now,
                        lastDate: DateTime(now.year + 3),
                      );
                      if (picked != null && mounted) {
                        _dateCtrl.text = formatStyleProgressIsoDate(picked);
                      }
                    },
                  ),
                ),
              ),
            ],
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Cancel'),
        ),
        FilledButton(
          onPressed: () {
            final outcome = _outcomeCtrl.text.trim();
            if (outcome.isEmpty) {
              setState(() => _errorText = 'Describe your goal first.');
              return;
            }
            final date = _dateCtrl.text.trim();
            Navigator.of(context).pop(
              _GoalDialogResult(
                category: _category,
                desiredOutcome: outcome,
                priority: _priority,
                targetDate: date.isEmpty ? null : date,
              ),
            );
          },
          child: const Text('Save'),
        ),
      ],
    );
  }
}

class _AddTaskDialog extends StatefulWidget {
  const _AddTaskDialog();

  @override
  State<_AddTaskDialog> createState() => _AddTaskDialogState();
}

class _AddTaskDialogState extends State<_AddTaskDialog> {
  final TextEditingController _ctrl = TextEditingController();
  String? _errorText;

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Add preparation step'),
      content: TextField(
        controller: _ctrl,
        decoration: InputDecoration(
          labelText: 'Step description',
          errorText: _errorText,
        ),
        onChanged: (_) {
          if (_errorText != null) setState(() => _errorText = null);
        },
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Cancel'),
        ),
        FilledButton(
          onPressed: () {
            final title = _ctrl.text.trim();
            if (title.isEmpty) {
              setState(() => _errorText = 'Enter a preparation step.');
              return;
            }
            Navigator.of(context).pop(title);
          },
          child: const Text('Add'),
        ),
      ],
    );
  }
}

class _ActionDialogResult {
  const _ActionDialogResult({
    required this.actionType,
    required this.title,
    required this.precision,
    this.occurredOn,
    this.approximatePeriod,
    this.goalId,
  });
  final HomeActionType actionType;
  final String title;
  final HomeActionDatePrecision precision;
  final String? occurredOn;
  final String? approximatePeriod;
  final String? goalId;
}

class _ReportActionDialog extends StatefulWidget {
  const _ReportActionDialog({required this.goals, this.existing});
  final List<HomeStyleGoal> goals;
  final HomeRealWorldAction? existing;

  @override
  State<_ReportActionDialog> createState() => _ReportActionDialogState();
}

class _ReportActionDialogState extends State<_ReportActionDialog> {
  late HomeActionType _actionType =
      widget.existing?.actionType ?? HomeActionType.woreSelectedOutfit;
  late HomeActionDatePrecision _precision =
      widget.existing?.datePrecision ?? HomeActionDatePrecision.exact;
  late final TextEditingController _titleCtrl = TextEditingController(
    text: widget.existing?.title ?? '',
  );
  late final TextEditingController _dateCtrl = TextEditingController(
    text:
        widget.existing?.occurredOn ??
        formatStyleProgressIsoDate(DateTime.now()),
  );
  late final TextEditingController _approxCtrl = TextEditingController(
    text: widget.existing?.approximatePeriod ?? '',
  );
  late String? _goalId = widget.existing?.goalId;
  String? _errorText;

  @override
  void dispose() {
    _titleCtrl.dispose();
    _dateCtrl.dispose();
    _approxCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final existing = widget.existing;
    return AlertDialog(
      title: Text(
        existing == null ? 'Report real-world action' : 'Edit action',
      ),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (existing == null)
              DropdownButtonFormField<HomeActionType>(
                initialValue: _actionType,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Action type'),
                items: [
                  for (final t in HomeActionType.values)
                    DropdownMenuItem(value: t, child: Text(t.label)),
                ],
                onChanged: (v) {
                  if (v != null) setState(() => _actionType = v);
                },
              ),
            const SizedBox(height: FansivibeSpacing.sm),
            TextField(
              controller: _titleCtrl,
              decoration: InputDecoration(
                labelText: 'What did you do?',
                errorText: _errorText,
              ),
              onChanged: (_) {
                if (_errorText != null) setState(() => _errorText = null);
              },
            ),
            const SizedBox(height: FansivibeSpacing.sm),
            DropdownButtonFormField<HomeActionDatePrecision>(
              initialValue: _precision,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Date precision'),
              items: [
                for (final p in HomeActionDatePrecision.values)
                  DropdownMenuItem(value: p, child: Text(p.label)),
              ],
              onChanged: (v) {
                if (v != null) setState(() => _precision = v);
              },
            ),
            if (_precision == HomeActionDatePrecision.exact) ...[
              const SizedBox(height: FansivibeSpacing.sm),
              TextField(
                controller: _dateCtrl,
                decoration: InputDecoration(
                  labelText: 'Date (YYYY-MM-DD)',
                  suffixIcon: IconButton(
                    tooltip: 'Pick date',
                    icon: const Icon(Icons.calendar_today_outlined, size: 18),
                    onPressed: () async {
                      final now = DateTime.now();
                      final picked = await showDatePicker(
                        context: context,
                        initialDate: now,
                        firstDate: DateTime(now.year - 2),
                        lastDate: now,
                      );
                      if (picked != null && mounted) {
                        _dateCtrl.text = formatStyleProgressIsoDate(picked);
                      }
                    },
                  ),
                ),
              ),
            ] else if (_precision == HomeActionDatePrecision.approximate) ...[
              const SizedBox(height: FansivibeSpacing.sm),
              TextField(
                controller: _approxCtrl,
                decoration: const InputDecoration(
                  labelText: 'Approximate period (e.g. Earlier this week)',
                ),
              ),
            ],
            if (existing == null && widget.goals.isNotEmpty) ...[
              const SizedBox(height: FansivibeSpacing.sm),
              DropdownButtonFormField<String?>(
                initialValue: _goalId,
                isExpanded: true,
                decoration: const InputDecoration(
                  labelText: 'Optional linked goal',
                ),
                items: [
                  const DropdownMenuItem<String?>(
                    value: null,
                    child: Text('None'),
                  ),
                  for (final g in widget.goals)
                    DropdownMenuItem<String?>(
                      value: g.goalId,
                      child: Text(
                        g.desiredOutcome,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                ],
                onChanged: (v) => setState(() => _goalId = v),
              ),
            ],
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Cancel'),
        ),
        FilledButton(
          onPressed: () {
            final title = _titleCtrl.text.trim();
            if (title.isEmpty) {
              setState(() => _errorText = 'Describe what you did.');
              return;
            }
            final date = _dateCtrl.text.trim();
            final approx = _approxCtrl.text.trim();
            Navigator.of(context).pop(
              _ActionDialogResult(
                actionType: _actionType,
                title: title,
                precision: _precision,
                occurredOn:
                    _precision == HomeActionDatePrecision.exact &&
                        date.isNotEmpty
                    ? date
                    : null,
                approximatePeriod:
                    _precision == HomeActionDatePrecision.approximate &&
                        approx.isNotEmpty
                    ? approx
                    : null,
                goalId: _goalId,
              ),
            );
          },
          child: const Text('Save'),
        ),
      ],
    );
  }
}

class _OutcomeDialogResult {
  const _OutcomeDialogResult({required this.choice, this.feedbackNote});
  final HomeOutcomeChoice choice;
  final String? feedbackNote;
}

class _OutcomeEditDialog extends StatefulWidget {
  const _OutcomeEditDialog({this.existing});
  final HomeStyleOutcome? existing;

  @override
  State<_OutcomeEditDialog> createState() => _OutcomeEditDialogState();
}

class _OutcomeEditDialogState extends State<_OutcomeEditDialog> {
  late HomeOutcomeChoice _choice =
      widget.existing?.outcome ?? HomeOutcomeChoice.satisfied;
  late final TextEditingController _noteCtrl = TextEditingController(
    text: widget.existing?.feedbackNote ?? '',
  );

  @override
  void dispose() {
    _noteCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final existing = widget.existing;
    return AlertDialog(
      title: Text(existing == null ? 'Record outcome' : 'Edit outcome'),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          DropdownButtonFormField<HomeOutcomeChoice>(
            initialValue: _choice,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'How did it go?'),
            items: [
              for (final c in HomeOutcomeChoice.values)
                DropdownMenuItem(value: c, child: Text(c.label)),
            ],
            onChanged: (v) {
              if (v != null) setState(() => _choice = v);
            },
          ),
          const SizedBox(height: FansivibeSpacing.sm),
          TextField(
            controller: _noteCtrl,
            decoration: const InputDecoration(labelText: 'Optional note'),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Cancel'),
        ),
        FilledButton(
          onPressed: () {
            final note = _noteCtrl.text.trim();
            Navigator.of(context).pop(
              _OutcomeDialogResult(
                choice: _choice,
                feedbackNote: note.isEmpty ? null : note,
              ),
            );
          },
          child: const Text('Save'),
        ),
      ],
    );
  }
}
