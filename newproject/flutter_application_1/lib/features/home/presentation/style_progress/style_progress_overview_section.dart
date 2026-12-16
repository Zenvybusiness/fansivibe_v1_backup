import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:flutter/material.dart';

import 'style_progress_shared_widgets.dart';
import 'style_progress_theme.dart';

/// Overview section for Style Progress, preserving the H06-R3 Atelier layout
/// with live backend data from [HomeExperienceController].
class StyleProgressOverviewSection extends StatelessWidget {
  const StyleProgressOverviewSection({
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
  Widget build(BuildContext context) {
    final progress = controller.experience.progress;
    final snapshot = controller.styleProgress;

    if (controller.progressPort == null) {
      final msg = switch (progress.availability) {
        HomeAvailability.loading => 'Loading progress…',
        HomeAvailability.empty => 'No progress recorded yet.',
        HomeAvailability.unavailable => 'Progress records are unavailable.',
        HomeAvailability.ready => 'Progress records available.',
      };
      return progress.availability == HomeAvailability.empty
          ? AtelierEmptyView(
              icon: Icons.auto_awesome_outlined,
              title: 'Style Progress',
              message: msg,
            )
          : AtelierUnavailableView(
              title: 'Style progress is not connected',
              message: msg,
              onRetry: progress.retryable
                  ? () => controller.retry(HomeSource.progress)
                  : null,
            );
    }
    if (progress.availability == HomeAvailability.loading) {
      return const AtelierLoadingView(message: 'Loading your style progress…');
    }
    if (snapshot == null ||
        snapshot.availability == HomeDependencyAvailability.unavailable) {
      return AtelierUnavailableView(
        title: 'Style progress is temporarily unavailable',
        message: 'Progress records are unavailable.',
        onRetry: () => controller.retry(HomeSource.progress),
      );
    }
    if (snapshot.availability == HomeDependencyAvailability.unauthorized) {
      return const AtelierEmptyView(
        icon: Icons.lock_outline_rounded,
        title: 'Sign in required',
        message: 'Sign in to view your saved style goals and preparation.',
      );
    }

    final unified = controller.unifiedProgress;
    final isPartialOrUnavailable =
        unified != null &&
        (unified.dataStatus == 'partial' ||
            unified.dataStatus == 'unavailable' ||
            unified.availability == HomeDependencyAvailability.unavailable);

    final activeGoals = snapshot.goals.where((g) => g.isActive).toList();
    final focusGoal = activeGoals.firstOrNull;
    final activeRoutines = controller.activeRoutines;
    final todayRoutines = activeRoutines
        .where((r) => r.streak.todayEligible)
        .toList(growable: false);

    final dismissed = controller.dismissedNextActionKeys;
    final nextAction = unified?.nextActions
        .where((a) => !dismissed.contains(a.actionKey))
        .firstOrNull;
    final milestone = unified?.qualifiedMilestones.firstOrNull;
    final review = unified?.weeklyReview;

    final challengesSnap = controller.styleChallenges;
    final suggestion = challengesSnap?.eligibleSuggestions.firstOrNull;
    final activeActions =
        controller.styleActions?.actions
            .where((a) => !a.isWithdrawn)
            .toList(growable: false) ??
        const <HomeRealWorldAction>[];
    final activeChallenges =
        challengesSnap?.challenges
            .where((c) => c.isActive)
            .toList(growable: false) ??
        const <HomeStyleChallenge>[];

    final isEmpty =
        snapshot.goals.isEmpty &&
        controller.routines.isEmpty &&
        activeActions.isEmpty &&
        activeChallenges.isEmpty;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (isPartialOrUnavailable) ...[
          AtelierCard(
            color: StyleProgressTheme.warningSurface(context),
            borderColor: StyleProgressTheme.warningColor(
              context,
            ).withValues(alpha: 0.35),
            padding: const EdgeInsets.all(FansivibeSpacing.sm + 4),
            child: Row(
              children: [
                Icon(
                  Icons.info_outline_rounded,
                  size: 18,
                  color: StyleProgressTheme.warningColor(context),
                ),
                const SizedBox(width: FansivibeSpacing.sm),
                Expanded(
                  child: Text(
                    unified.errorReason ??
                        'Showing verified records. Some progress sources are still syncing.',
                    style: Theme.of(context).textTheme.bodyMedium,
                  ),
                ),
                TextButton(
                  onPressed: controller.retryUnifiedProgress,
                  child: const Text('Retry'),
                ),
              ],
            ),
          ),
          const SizedBox(height: FansivibeSpacing.md),
        ],
        _buildPersonalizedHero(
          context,
          focusGoal,
          isEmpty,
          activeRoutines.length,
          activeActions.length,
        ),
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
          _buildProgressIndicators(
            context,
            snapshot: snapshot,
            activeGoals: activeGoals,
            activeRoutines: activeRoutines,
            unified: unified,
          ),
          if (activeGoals.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.md),
            _buildActiveGoalsPreview(context, activeGoals),
          ],
          if (todayRoutines.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.md),
            _buildTodayRoutinesCard(context, todayRoutines),
          ],
        ],
        if (milestone != null || review != null) ...[
          const SizedBox(height: FansivibeSpacing.md),
          _buildMilestoneAndReview(context, milestone, review),
        ],
        if (suggestion != null) ...[
          const SizedBox(height: FansivibeSpacing.md),
          _buildChallengeSuggestion(context, suggestion),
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
    int activeRoutinesCount,
    int activeActionsCount,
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
        : '$activeRoutinesCount active routines · $activeActionsCount real-world actions recorded';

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
      color: StyleProgressTheme.warmAccentSurface(context),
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
                  final dest = nextAction.destination;
                  if (dest == 'style_progress_habits') {
                    onNavigateSection(2);
                  } else if (dest == 'style_progress_goals') {
                    onNavigateSection(1);
                  } else if (dest == 'style_progress_journey') {
                    onNavigateSection(3);
                  } else {
                    onOpenDestination(
                      dest,
                      editableDraft: nextAction.editableDraft,
                    );
                  }
                },
                child: const Text('Open'),
              ),
              if (nextAction.dismissible)
                TextButton(
                  onPressed: () =>
                      controller.dismissNextUsefulAction(nextAction.actionKey),
                  child: const Text('Dismiss'),
                ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildProgressIndicators(
    BuildContext context, {
    required HomeStyleProgressSnapshot snapshot,
    required List<HomeStyleGoal> activeGoals,
    required List<HomeStyleRoutine> activeRoutines,
    required HomeUnifiedProgressSnapshot? unified,
  }) {
    final totalTasks = snapshot.goals.fold<int>(
      0,
      (sum, g) => sum + g.preparationProgress.totalActiveTasks,
    );
    final doneTasks = snapshot.goals.fold<int>(
      0,
      (sum, g) => sum + g.preparationProgress.completedTasks,
    );
    final prepRatio = totalTasks == 0 ? 0.0 : doneTasks / totalTasks;

    final eligibleToday =
        unified?.measures.routinesEligibleToday ??
        activeRoutines.where((r) => r.streak.todayEligible).length;
    final doneToday =
        unified?.measures.routinesCompletedToday ??
        activeRoutines.where((r) => r.streak.todayCompleted).length;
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
                '${activeGoals.length} active ${activeGoals.length == 1 ? "goal" : "goals"}',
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
                    : '${activeRoutines.length} active',
                style: Theme.of(
                  context,
                ).textTheme.titleLarge?.copyWith(fontSize: 18),
              ),
              const SizedBox(height: FansivibeSpacing.sm),
              AtelierProgressBar(
                ratio: routineRatio,
                color: StyleProgressTheme.successColor(context),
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
    final busy = controller.isMutatingRoutine;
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
                          onPressed: busy
                              ? null
                              : () => controller.recordRoutineCheckIn(
                                  routine: routine,
                                  action: 'undo',
                                ),
                          icon: Icon(
                            Icons.check_circle_rounded,
                            size: 18,
                            color: StyleProgressTheme.successColor(context),
                          ),
                          label: const Text('Undo'),
                        )
                      : FilledButton.tonal(
                          onPressed: busy
                              ? null
                              : () => controller.recordRoutineCheckIn(
                                  routine: routine,
                                  action: 'complete',
                                ),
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
                const AtelierPill(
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
    final busy = controller.isMutatingChallenge;
    return AtelierCard(
      color: StyleProgressTheme.subtleSurface(context),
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
                onPressed: busy
                    ? null
                    : () => controller.acceptOrDismissChallenge(
                        challengeKey: suggestion.challengeKey,
                        action: 'accept',
                      ),
                child: const Text('Accept challenge'),
              ),
              TextButton(
                onPressed: busy
                    ? null
                    : () => controller.acceptOrDismissChallenge(
                        challengeKey: suggestion.challengeKey,
                        action: 'dismiss',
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
      color: StyleProgressTheme.subtleSurface(context),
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
            onPressed: () => onOpenDestination('stylist', editableDraft: draft),
            child: const Text('Ask'),
          ),
        ],
      ),
    );
  }
}
