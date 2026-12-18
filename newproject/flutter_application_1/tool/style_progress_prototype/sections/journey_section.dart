import 'package:fansivibe/features/home/domain/home_style_progress.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:flutter/material.dart';
import '../prototype_models.dart';
import '../prototype_shared_widgets.dart';
import '../prototype_theme.dart';

class JourneySection extends StatelessWidget {
  const JourneySection({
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
      return const AtelierLoadingView(message: 'Loading your style journey…');
    }
    if (controller.isUnavailable) {
      return AtelierUnavailableView(
        title: 'Style journey is temporarily unavailable',
        message: 'Retry to load your weekly review, milestones, and timeline.',
        onRetry: controller.retry,
      );
    }

    final review = controller.weeklyReview;
    final milestones = controller.milestones;
    final entries = controller.journey;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (review != null) ...[
          _buildWeeklyReviewCard(context, review),
          const SizedBox(height: FansivibeSpacing.md),
        ],
        if (milestones.isNotEmpty) ...[
          _buildMilestonesCard(context, milestones),
          const SizedBox(height: FansivibeSpacing.md),
        ],
        const AtelierEyebrow('Chronological timeline'),
        const SizedBox(height: FansivibeSpacing.xs),
        Text(
          'Recent records only. Older activity may be outside the available history.',
          style: Theme.of(context).textTheme.labelSmall,
        ),
        const SizedBox(height: FansivibeSpacing.sm + 4),
        if (entries.isEmpty)
          AtelierEmptyView(
            icon: Icons.timeline_rounded,
            title: 'Your style story starts here',
            message:
                'Accepted challenges, reported real-world actions, outcomes, and routine check-ins will appear chronologically.',
            actionLabel: 'Explore goals',
            onAction: () => onNavigateSection(1),
          )
        else
          for (final (idx, entry) in entries.indexed)
            _TimelineEntryRow(
              entry: entry,
              isLast: idx == entries.length - 1,
              onWithdrawAction:
                  entry.kind == 'real_world_action' &&
                      entry.linkedId != null &&
                      entry.lifecycleState != 'withdrawn'
                  ? () => controller.withdrawAction(entry.linkedId!)
                  : null,
            ),
        const SizedBox(height: FansivibeSpacing.md),
        _buildNextGuidanceCard(context),
      ],
    );
  }

  Widget _buildWeeklyReviewCard(BuildContext context, HomeWeeklyReview review) {
    final scheme = Theme.of(context).colorScheme;
    return AtelierCard(
      color: PrototypeTheme.warmAccentSurface(context),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const AtelierEyebrow('Weekly review'),
          const SizedBox(height: FansivibeSpacing.xs),
          Text(
            review.periodLabel,
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(fontSize: 18),
          ),
          const SizedBox(height: 2),
          Text(
            'Timezone: ${review.timezoneIsFallback ? "UTC (default fallback)" : review.reviewTimezone}'
            '${review.isIncompleteWeek ? " · In progress" : ""}',
            style: Theme.of(context).textTheme.labelSmall,
          ),
          const SizedBox(height: FansivibeSpacing.sm),
          Wrap(
            spacing: FansivibeSpacing.xs + 2,
            runSpacing: FansivibeSpacing.xs,
            children: [
              ChoiceChip(
                label: const Text('This week'),
                selected: controller.weeklyOffset == 0,
                onSelected: (_) => controller.selectWeeklyOffset(0),
              ),
              ChoiceChip(
                label: const Text('Last week'),
                selected: controller.weeklyOffset == 1,
                onSelected: (_) => controller.selectWeeklyOffset(1),
              ),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.sm + 4),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.sm,
            children: [
              for (final m in review.metrics)
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: FansivibeSpacing.sm + 4,
                    vertical: FansivibeSpacing.sm,
                  ),
                  decoration: BoxDecoration(
                    color: PrototypeTheme.cardSurface(context),
                    borderRadius: FansivibeRadius.smdBorder,
                    border: Border.all(color: scheme.outlineVariant),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        '${m.count} ${m.countingUnit}',
                        style: Theme.of(
                          context,
                        ).textTheme.titleLarge?.copyWith(fontSize: 17),
                      ),
                      Text(
                        '${m.label}${m.isSelfReported ? " (self-reported)" : ""}',
                        style: Theme.of(context).textTheme.labelSmall,
                      ),
                    ],
                  ),
                ),
            ],
          ),
          for (final lim in review.limitations) ...[
            const SizedBox(height: FansivibeSpacing.xs + 2),
            Text(lim, style: Theme.of(context).textTheme.labelSmall),
          ],
          if (review.reflection.prompts.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.sm + 2),
            Divider(color: scheme.outlineVariant),
            const SizedBox(height: FansivibeSpacing.xs),
            Text(
              'Optional reflection prompts',
              style: Theme.of(
                context,
              ).textTheme.bodyMedium?.copyWith(fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 4),
            for (final prompt in review.reflection.prompts)
              Padding(
                padding: const EdgeInsets.only(bottom: 2),
                child: Text(
                  '• $prompt',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ),
            if (!review.reflection.persistenceAvailable) ...[
              const SizedBox(height: 4),
              Text(
                review.reflection.statusMessage,
                style: Theme.of(context).textTheme.labelSmall,
              ),
            ],
          ],
        ],
      ),
    );
  }

  Widget _buildMilestonesCard(
    BuildContext context,
    List<HomeDerivedMilestone> milestones,
  ) {
    return AtelierCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const AtelierEyebrow('Qualified milestones'),
          const SizedBox(height: FansivibeSpacing.sm),
          for (final (idx, m) in milestones.indexed) ...[
            if (idx > 0) const SizedBox(height: FansivibeSpacing.sm),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(
                  Icons.workspace_premium_outlined,
                  size: 20,
                  color: PrototypeTheme.successColor(context),
                ),
                const SizedBox(width: FansivibeSpacing.sm),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        m.title,
                        style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                          fontWeight: FontWeight.w600,
                          fontSize: 15,
                        ),
                      ),
                      Text(
                        '${m.safeWording} · ${m.achievedDateKnown && m.achievedAt != null ? m.achievedAt!.split('T').first : "date not established"}',
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildNextGuidanceCard(BuildContext context) {
    final satisfied = controller.satisfiedActions.firstOrNull;
    return AtelierCard(
      color: PrototypeTheme.subtleSurface(context),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const AtelierEyebrow('Guidance & next steps'),
          const SizedBox(height: FansivibeSpacing.xs),
          Text(
            satisfied != null
                ? 'Carry forward what worked'
                : 'Build momentum at your pace',
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(fontSize: 17),
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          Text(
            satisfied != null
                ? 'You reported satisfaction with "${satisfied.title}". You can turn that into a gentle routine in Habits or ask the AI Stylist for complementary pieces.'
                : 'Review your active goals or ask the AI Stylist for a focused preparation step.',
            style: Theme.of(context).textTheme.bodyMedium,
          ),
          const SizedBox(height: FansivibeSpacing.sm + 2),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.xs,
            children: [
              if (satisfied != null)
                FilledButton.tonal(
                  onPressed: () => onNavigateSection(2),
                  child: const Text('Open Habits'),
                ),
              OutlinedButton.icon(
                onPressed: () => onOpenStylist(
                  satisfied != null
                      ? 'Suggest complementary outfits building on "${satisfied.title}".'
                      : 'Help me plan my next style step.',
                ),
                icon: const Icon(Icons.auto_awesome_outlined, size: 18),
                label: const Text('Ask AI Stylist'),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _TimelineEntryRow extends StatelessWidget {
  const _TimelineEntryRow({
    required this.entry,
    required this.isLast,
    this.onWithdrawAction,
  });

  final HomeJourneyEntry entry;
  final bool isLast;
  final VoidCallback? onWithdrawAction;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final icon = switch (entry.kind) {
      'routine_checkin' => Icons.repeat_rounded,
      'outcome' => Icons.thumb_up_alt_outlined,
      'real_world_action' => Icons.check_circle_outline_rounded,
      'challenge' => Icons.explore_outlined,
      _ => Icons.flag_outlined,
    };
    final dateText = MaterialLocalizations.of(
      context,
    ).formatMediumDate(entry.occurredAt.toLocal());
    final withdrawn = entry.lifecycleState == 'withdrawn';

    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SizedBox(
            width: 28,
            child: Column(
              children: [
                Container(
                  width: 26,
                  height: 26,
                  decoration: BoxDecoration(
                    color: withdrawn
                        ? scheme.surfaceContainerHigh
                        : scheme.primaryContainer,
                    shape: BoxShape.circle,
                  ),
                  child: Icon(
                    icon,
                    size: 14,
                    color: withdrawn
                        ? scheme.onSurfaceVariant
                        : scheme.onPrimaryContainer,
                  ),
                ),
                if (!isLast)
                  Expanded(
                    child: Container(width: 1.5, color: scheme.outlineVariant),
                  ),
              ],
            ),
          ),
          const SizedBox(width: FansivibeSpacing.sm),
          Expanded(
            child: Padding(
              padding: const EdgeInsets.only(bottom: FansivibeSpacing.sm + 4),
              child: AtelierCard(
                padding: const EdgeInsets.all(FansivibeSpacing.sm + 4),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(
                          child: Text(
                            entry.title,
                            style: Theme.of(context).textTheme.bodyLarge
                                ?.copyWith(
                                  fontSize: 15,
                                  fontWeight: FontWeight.w600,
                                  decoration: withdrawn
                                      ? TextDecoration.lineThrough
                                      : null,
                                ),
                          ),
                        ),
                        const SizedBox(width: FansivibeSpacing.xs),
                        AtelierPill(
                          label: entry.lifecycleState,
                          tone: withdrawn
                              ? AtelierTone.neutral
                              : AtelierTone.primary,
                        ),
                      ],
                    ),
                    const SizedBox(height: 2),
                    Text(
                      '${entry.detail} · $dateText',
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                    if (onWithdrawAction != null) ...[
                      const SizedBox(height: FansivibeSpacing.xs),
                      Align(
                        alignment: Alignment.centerLeft,
                        child: TextButton(
                          onPressed: onWithdrawAction,
                          child: const Text('Withdraw action'),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
