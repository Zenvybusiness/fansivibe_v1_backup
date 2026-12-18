import 'package:fansivibe/features/home/domain/home_style_progress.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:flutter/material.dart';
import '../prototype_models.dart';
import '../prototype_shared_widgets.dart';
import '../prototype_theme.dart';

class OverviewSection extends StatelessWidget {
  const OverviewSection({
    super.key,
    required this.controller,
    required this.onNavigateSection,
    required this.onOpenStylist,
  });

  final StyleProgressPrototypeController controller;
  final ValueChanged<int> onNavigateSection;
  final ValueChanged<String?> onOpenStylist;

  @override
  Widget build(BuildContext context) {
    if (controller.isLoading) {
      return const AtelierLoadingView(message: 'Loading your style progress…');
    }
    if (controller.isUnavailable) {
      return AtelierUnavailableView(
        title: 'Style progress is temporarily unavailable',
        message:
            'We could not load your goals, routines, and milestones right now.',
        onRetry: controller.retry,
      );
    }

    final activeGoals = controller.activeGoals;
    final focusGoal = activeGoals.firstOrNull;
    final activeRoutines = controller.activeRoutines;
    final todayRoutines = activeRoutines
        .where((r) => r.streak.todayEligible)
        .toList(growable: false);
    final nextAction = controller.nextUsefulAction;
    final milestone = controller.milestones.firstOrNull;
    final review = controller.weeklyReview;
    final suggestion = controller.challengeSuggestions.firstOrNull;

    final isEmpty =
        controller.goals.isEmpty &&
        controller.routines.isEmpty &&
        controller.actions.isEmpty &&
        controller.challenges.isEmpty;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (controller.isPartial) ...[
          AtelierCard(
            color: PrototypeTheme.warningSurface(context),
            borderColor: PrototypeTheme.warningColor(
              context,
            ).withValues(alpha: 0.35),
            padding: const EdgeInsets.all(FansivibeSpacing.sm + 4),
            child: Row(
              children: [
                Icon(
                  Icons.info_outline_rounded,
                  size: 18,
                  color: PrototypeTheme.warningColor(context),
                ),
                const SizedBox(width: FansivibeSpacing.sm),
                Expanded(
                  child: Text(
                    'Showing verified records. Some progress sources are still syncing.',
                    style: Theme.of(context).textTheme.bodyMedium,
                  ),
                ),
                TextButton(
                  onPressed: controller.retry,
                  child: const Text('Retry'),
                ),
              ],
            ),
          ),
          const SizedBox(height: FansivibeSpacing.md),
        ],
        _buildPersonalizedHero(context, focusGoal, isEmpty),
        const SizedBox(height: FansivibeSpacing.md),
        if (nextAction != null) ...[
          _buildNextActionCard(context, nextAction),
          const SizedBox(height: FansivibeSpacing.md),
        ],
        if (isEmpty)
          AtelierEmptyView(
            icon: Icons.auto_awesome_outlined,
            title: 'Your style workspace is ready',
            message:
                'Set a personal style goal or a gentle care routine to track preparation, habits, and real-world outcomes at your own pace.',
            actionLabel: 'Create your first goal',
            onAction: () => onNavigateSection(1),
          )
        else ...[
          _buildProgressIndicators(context),
          if (activeGoals.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.md),
            _buildActiveGoalsPreview(context, activeGoals),
          ],
          if (todayRoutines.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.md),
            _buildTodayRoutinesCard(context, todayRoutines),
          ],
          if (milestone != null || review != null) ...[
            const SizedBox(height: FansivibeSpacing.md),
            _buildMilestoneAndReview(context, milestone, review),
          ],
          if (suggestion != null) ...[
            const SizedBox(height: FansivibeSpacing.md),
            _buildChallengeSuggestion(context, suggestion),
          ],
        ],
        const SizedBox(height: FansivibeSpacing.md),
        _buildStylistAssistanceCard(context, focusGoal),
      ],
    );
  }

  Widget _buildPersonalizedHero(
    BuildContext context,
    HomeStyleGoal? focusGoal,
    bool isEmpty,
  ) {
    final scheme = Theme.of(context).colorScheme;
    final headline = isEmpty
        ? 'Shape your personal style intentionally'
        : focusGoal != null
        ? focusGoal.desiredOutcome
        : 'Keeping your look effortless';
    final subtitle = isEmpty
        ? 'Your goals, care routines, and real-world reflections live here.'
        : focusGoal != null
        ? '${atelierCategoryMeta(focusGoal.category).label} focus · ${focusGoal.preparationProgress.completedTasks} of ${focusGoal.preparationProgress.totalActiveTasks} preparation steps ready'
        : '${controller.activeRoutines.length} active routines · ${controller.activeActions.length} real-world actions recorded';

    return Container(
      decoration: BoxDecoration(
        color: scheme.primaryContainer,
        borderRadius: FansivibeRadius.mdBorder,
        border: Border.all(color: scheme.primary.withValues(alpha: 0.18)),
      ),
      padding: const EdgeInsets.all(FansivibeSpacing.lg),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: FansivibeSpacing.xs,
            runSpacing: FansivibeSpacing.xs,
            alignment: WrapAlignment.spaceBetween,
            children: [
              AtelierPill(
                label: focusGoal != null ? 'Current focus' : 'Personal atelier',
                icon: focusGoal != null
                    ? atelierCategoryMeta(focusGoal.category).icon
                    : Icons.auto_awesome_outlined,
                tone: AtelierTone.primary,
              ),
              if (focusGoal?.targetDate != null)
                AtelierPill(
                  label: 'Target ${focusGoal!.targetDate}',
                  icon: Icons.calendar_today_outlined,
                  tone: AtelierTone.neutral,
                ),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.md),
          Text(
            headline,
            style: Theme.of(context).textTheme.headlineMedium?.copyWith(
              color: scheme.onPrimaryContainer,
              fontSize: 24,
            ),
          ),
          const SizedBox(height: FansivibeSpacing.xs + 2),
          Text(
            subtitle,
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
              color: scheme.onPrimaryContainer.withValues(alpha: 0.85),
            ),
          ),
          if (focusGoal != null &&
              focusGoal.preparationProgress.totalActiveTasks > 0) ...[
            const SizedBox(height: FansivibeSpacing.md),
            AtelierProgressBar(
              ratio: focusGoal.preparationProgress.ratio,
              height: 8,
              color: scheme.primary,
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildNextActionCard(
    BuildContext context,
    HomeNextUsefulAction nextAction,
  ) {
    final scheme = Theme.of(context).colorScheme;
    return AtelierCard(
      color: PrototypeTheme.warmAccentSurface(context),
      borderColor: scheme.outlineVariant,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const AtelierEyebrow('Next useful step'),
          const SizedBox(height: FansivibeSpacing.xs),
          Text(
            nextAction.title,
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(fontSize: 18),
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          Text(
            nextAction.description,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
          const SizedBox(height: FansivibeSpacing.sm + 4),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.xs,
            children: [
              FilledButton(
                onPressed: () {
                  if (nextAction.destination == 'style_progress_habits') {
                    onNavigateSection(2);
                  } else if (nextAction.destination == 'style_progress_goals') {
                    onNavigateSection(1);
                  } else {
                    onOpenStylist(nextAction.editableDraft);
                  }
                },
                child: const Text('Open'),
              ),
              if (nextAction.dismissible)
                TextButton(
                  onPressed: controller.dismissNextAction,
                  child: const Text('Dismiss'),
                ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildProgressIndicators(BuildContext context) {
    final totalTasks = controller.totalPrepTasks;
    final doneTasks = controller.completedPrepTasks;
    final prepRatio = totalTasks == 0 ? 0.0 : doneTasks / totalTasks;

    final eligibleToday = controller.routinesEligibleToday;
    final doneToday = controller.routinesCompletedToday;
    final routineRatio = eligibleToday == 0 ? 0.0 : doneToday / eligibleToday;

    return LayoutBuilder(
      builder: (context, constraints) {
        final textScale = MediaQuery.textScalerOf(context).scale(16) / 16;
        final twoColumns = constraints.maxWidth >= 340 && textScale <= 1.35;
        final prepCard = AtelierCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const AtelierEyebrow('Goal preparation'),
              const SizedBox(height: FansivibeSpacing.xs),
              Text(
                '$doneTasks of $totalTasks steps',
                style: Theme.of(
                  context,
                ).textTheme.titleLarge?.copyWith(fontSize: 18),
              ),
              const SizedBox(height: FansivibeSpacing.sm),
              AtelierProgressBar(ratio: prepRatio),
              const SizedBox(height: FansivibeSpacing.xs + 2),
              Text(
                '${controller.activeGoals.length} active ${controller.activeGoals.length == 1 ? "goal" : "goals"}',
                style: Theme.of(context).textTheme.labelSmall,
              ),
            ],
          ),
        );

        final routineCard = AtelierCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const AtelierEyebrow('Today’s routines'),
              const SizedBox(height: FansivibeSpacing.xs),
              Text(
                eligibleToday > 0
                    ? '$doneToday of $eligibleToday done'
                    : '${controller.activeRoutines.length} active',
                style: Theme.of(
                  context,
                ).textTheme.titleLarge?.copyWith(fontSize: 18),
              ),
              const SizedBox(height: FansivibeSpacing.sm),
              AtelierProgressBar(
                ratio: routineRatio,
                color: PrototypeTheme.successColor(context),
              ),
              const SizedBox(height: FansivibeSpacing.xs + 2),
              Text(
                eligibleToday > 0
                    ? '${eligibleToday - doneToday} remaining today'
                    : 'Rest day for routines',
                style: Theme.of(context).textTheme.labelSmall,
              ),
            ],
          ),
        );

        if (!twoColumns) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              prepCard,
              const SizedBox(height: FansivibeSpacing.sm),
              routineCard,
            ],
          );
        }

        return Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(child: prepCard),
            const SizedBox(width: FansivibeSpacing.sm),
            Expanded(child: routineCard),
          ],
        );
      },
    );
  }

  Widget _buildActiveGoalsPreview(
    BuildContext context,
    List<HomeStyleGoal> activeGoals,
  ) {
    final scheme = Theme.of(context).colorScheme;
    return AtelierCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Expanded(child: AtelierEyebrow('Active goals')),
              TextButton(
                onPressed: () => onNavigateSection(1),
                child: const Text('See all'),
              ),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          for (final (idx, goal) in activeGoals.take(3).indexed) ...[
            if (idx > 0)
              Divider(
                height: FansivibeSpacing.md,
                color: scheme.outlineVariant,
              ),
            InkWell(
              borderRadius: FansivibeRadius.smBorder,
              onTap: () => onNavigateSection(1),
              child: Padding(
                padding: const EdgeInsets.symmetric(
                  vertical: FansivibeSpacing.xs,
                ),
                child: Row(
                  children: [
                    Container(
                      width: 36,
                      height: 36,
                      decoration: BoxDecoration(
                        color: scheme.surfaceContainerHigh,
                        borderRadius: FansivibeRadius.smBorder,
                      ),
                      child: Icon(
                        atelierCategoryMeta(goal.category).icon,
                        size: 18,
                        color: scheme.primary,
                      ),
                    ),
                    const SizedBox(width: FansivibeSpacing.sm + 2),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            goal.desiredOutcome,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: Theme.of(context).textTheme.bodyLarge
                                ?.copyWith(
                                  fontWeight: FontWeight.w600,
                                  fontSize: 15,
                                ),
                          ),
                          Text(
                            '${goal.status.label} · ${goal.preparationProgress.completedTasks}/${goal.preparationProgress.totalActiveTasks} prep',
                            style: Theme.of(context).textTheme.labelSmall,
                          ),
                        ],
                      ),
                    ),
                    const Icon(Icons.chevron_right_rounded, size: 20),
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildTodayRoutinesCard(
    BuildContext context,
    List<HomeStyleRoutine> todayRoutines,
  ) {
    return AtelierCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Expanded(child: AtelierEyebrow('Today’s check-ins')),
              TextButton(
                onPressed: () => onNavigateSection(2),
                child: const Text('Habits'),
              ),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          for (final routine in todayRoutines)
            Padding(
              padding: const EdgeInsets.only(bottom: FansivibeSpacing.xs + 2),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          routine.title,
                          style: Theme.of(context).textTheme.bodyLarge
                              ?.copyWith(
                                fontSize: 15,
                                fontWeight: FontWeight.w600,
                              ),
                        ),
                        Text(
                          'Streak: ${routine.streak.currentStreak} · Best: ${routine.streak.longestStreak}',
                          style: Theme.of(context).textTheme.labelSmall,
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: FansivibeSpacing.sm),
                  routine.streak.todayCompleted
                      ? OutlinedButton.icon(
                          onPressed: () =>
                              controller.toggleRoutineToday(routine.routineId),
                          icon: Icon(
                            Icons.check_circle_rounded,
                            size: 18,
                            color: PrototypeTheme.successColor(context),
                          ),
                          label: const Text('Undo'),
                        )
                      : FilledButton.tonal(
                          onPressed: () =>
                              controller.toggleRoutineToday(routine.routineId),
                          child: const Text('Check in'),
                        ),
                ],
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildMilestoneAndReview(
    BuildContext context,
    HomeDerivedMilestone? milestone,
    HomeWeeklyReview? review,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (milestone != null)
          AtelierCard(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                AtelierPill(
                  label: 'Milestone',
                  icon: Icons.workspace_premium_outlined,
                  tone: AtelierTone.success,
                ),
                const SizedBox(width: FansivibeSpacing.sm + 2),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        milestone.title,
                        style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                          fontWeight: FontWeight.w600,
                          fontSize: 15,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        milestone.safeWording,
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        if (milestone != null && review != null)
          const SizedBox(height: FansivibeSpacing.sm),
        if (review != null)
          AtelierCard(
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const AtelierEyebrow('Weekly review'),
                      const SizedBox(height: 2),
                      Text(
                        review.periodLabel,
                        style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ],
                  ),
                ),
                TextButton(
                  onPressed: () => onNavigateSection(3),
                  child: const Text('Review'),
                ),
              ],
            ),
          ),
      ],
    );
  }

  Widget _buildChallengeSuggestion(
    BuildContext context,
    HomeChallengeSuggestion suggestion,
  ) {
    return AtelierCard(
      color: PrototypeTheme.subtleSurface(context),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const AtelierEyebrow('Optional challenge'),
          const SizedBox(height: FansivibeSpacing.xs),
          Text(
            suggestion.title,
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(fontSize: 17),
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          Text(
            suggestion.description,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
          const SizedBox(height: FansivibeSpacing.sm + 4),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.xs,
            children: [
              FilledButton(
                onPressed: () =>
                    controller.acceptChallenge(suggestion.challengeKey),
                child: const Text('Accept challenge'),
              ),
              TextButton(
                onPressed: () => controller.dismissChallengeSuggestion(
                  suggestion.challengeKey,
                ),
                child: const Text('Dismiss'),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildStylistAssistanceCard(
    BuildContext context,
    HomeStyleGoal? focusGoal,
  ) {
    final scheme = Theme.of(context).colorScheme;
    final draft = focusGoal != null
        ? 'Help me prepare for my goal: ${focusGoal.desiredOutcome}'
        : 'Help me choose a focused style goal for this week.';
    return AtelierCard(
      color: PrototypeTheme.subtleSurface(context),
      child: Row(
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(
              color: scheme.primaryContainer,
              borderRadius: FansivibeRadius.smdBorder,
            ),
            child: Icon(
              Icons.auto_awesome_outlined,
              color: scheme.onPrimaryContainer,
              size: 20,
            ),
          ),
          const SizedBox(width: FansivibeSpacing.sm + 4),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Ask AI Stylist',
                  style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                    fontWeight: FontWeight.w600,
                    fontSize: 15,
                  ),
                ),
                Text(
                  'Opens an editable draft without sending automatically.',
                  style: Theme.of(context).textTheme.labelSmall,
                ),
              ],
            ),
          ),
          const SizedBox(width: FansivibeSpacing.xs),
          OutlinedButton(
            onPressed: () => onOpenStylist(draft),
            child: const Text('Ask'),
          ),
        ],
      ),
    );
  }
}
