import 'package:fansivibe/features/home/domain/home_style_progress.dart';
import 'package:fansivibe/shared/theme/fansivibe_layout.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:flutter/material.dart';
import '../prototype_models.dart';
import '../prototype_shared_widgets.dart';
import '../prototype_theme.dart';

class HabitsSection extends StatefulWidget {
  const HabitsSection({super.key, required this.controller});

  final StyleProgressPrototypeController controller;

  @override
  State<HabitsSection> createState() => _HabitsSectionState();
}

class _HabitsSectionState extends State<HabitsSection> {
  final Map<String, bool> _expanded = {};

  bool _isExpanded(HomeStyleRoutine r) => _expanded[r.routineId] ?? false;

  String _weekdayLabel(int weekday) => switch (weekday) {
    1 => 'Mon',
    2 => 'Tue',
    3 => 'Wed',
    4 => 'Thu',
    5 => 'Fri',
    6 => 'Sat',
    7 => 'Sun',
    _ => 'Day $weekday',
  };

  @override
  Widget build(BuildContext context) {
    final c = widget.controller;
    if (c.isLoading) {
      return const AtelierLoadingView(message: 'Loading your style routines…');
    }
    if (c.isUnavailable) {
      return AtelierUnavailableView(
        title: 'Routines are temporarily unavailable',
        message: 'Check your connection and retry to view your habits.',
        onRetry: c.retry,
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                'Habits & Routines',
                style: Theme.of(context).textTheme.titleLarge,
              ),
            ),
            FilledButton.icon(
              onPressed: () => _showRoutineDialog(context),
              icon: const Icon(Icons.add_rounded, size: 18),
              label: const Text('Add routine'),
            ),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.sm + 4),
        if (c.routines.isEmpty)
          AtelierEmptyView(
            icon: Icons.repeat_rounded,
            title: 'No routines yet',
            message:
                'Build a gentle, voluntary care or styling habit—like garment prep or grooming check-ins.',
            actionLabel: 'Add first routine',
            onAction: () => _showRoutineDialog(context),
          )
        else
          for (final routine in c.routines) ...[
            _RoutineAtelierCard(
              routine: routine,
              expanded: _isExpanded(routine),
              weekdayLabel: _weekdayLabel,
              onToggleExpand: () => setState(
                () => _expanded[routine.routineId] = !_isExpanded(routine),
              ),
              onToggleToday: () => c.toggleRoutineToday(routine.routineId),
              onCorrectPast: () => _showCorrectCheckInDialog(context, routine),
              onEdit: () => _showRoutineDialog(context, existing: routine),
              onLifecycleChange: (state) =>
                  c.updateRoutineLifecycle(routine.routineId, state),
            ),
            const SizedBox(height: FansivibeSpacing.sm + 4),
          ],
      ],
    );
  }

  Future<void> _showCorrectCheckInDialog(
    BuildContext context,
    HomeStyleRoutine routine,
  ) async {
    final dateCtrl = TextEditingController(text: '2026-12-15');
    var markCompleted = true;
    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialog) => AlertDialog(
          title: const Text('Correct past check-in'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: dateCtrl,
                decoration: const InputDecoration(
                  labelText: 'Scheduled date (YYYY-MM-DD)',
                ),
              ),
              const SizedBox(height: FansivibeSpacing.sm),
              DropdownButtonFormField<bool>(
                initialValue: markCompleted,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Correction'),
                items: const [
                  DropdownMenuItem(value: true, child: Text('Mark completed')),
                  DropdownMenuItem(value: false, child: Text('Undo check-in')),
                ],
                onChanged: (v) {
                  if (v != null) setDialog(() => markCompleted = v);
                },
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
              child: const Text('Apply'),
            ),
          ],
        ),
      ),
    );
    if (saved == true && dateCtrl.text.trim().isNotEmpty) {
      widget.controller.correctPastCheckIn(
        routineId: routine.routineId,
        scheduledDate: dateCtrl.text.trim(),
        markCompleted: markCompleted,
      );
    }
    dateCtrl.dispose();
  }

  Future<void> _showRoutineDialog(
    BuildContext context, {
    HomeStyleRoutine? existing,
  }) async {
    final titleCtrl = TextEditingController(text: existing?.title ?? '');
    var kind = existing?.activeSchedule?.kind ?? HomeScheduleKind.daily;
    final selectedWeekdays = <int>{
      ...(existing?.activeSchedule?.weekdays ?? const [1, 3, 5]),
    };
    String? linkedType = existing?.linkedResourceType;
    String? linkedId = existing?.linkedResourceId;
    String? errorText;

    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialog) => AlertDialog(
          title: Text(existing == null ? 'New style routine' : 'Edit routine'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                TextField(
                  controller: titleCtrl,
                  decoration: InputDecoration(
                    labelText: 'Routine title',
                    errorText: errorText,
                  ),
                ),
                const SizedBox(height: FansivibeSpacing.sm),
                DropdownButtonFormField<HomeScheduleKind>(
                  initialValue: kind,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Schedule'),
                  items: const [
                    DropdownMenuItem(
                      value: HomeScheduleKind.daily,
                      child: Text('Daily'),
                    ),
                    DropdownMenuItem(
                      value: HomeScheduleKind.weekly,
                      child: Text('Weekly'),
                    ),
                    DropdownMenuItem(
                      value: HomeScheduleKind.customWeekdays,
                      child: Text('Custom weekdays'),
                    ),
                  ],
                  onChanged: (v) {
                    if (v != null) setDialog(() => kind = v);
                  },
                ),
                if (kind != HomeScheduleKind.daily) ...[
                  const SizedBox(height: FansivibeSpacing.sm),
                  Wrap(
                    spacing: 6,
                    runSpacing: 4,
                    children: [
                      for (var d = 1; d <= 7; d++)
                        FilterChip(
                          label: Text(_weekdayLabel(d)),
                          selected: selectedWeekdays.contains(d),
                          onSelected: (sel) => setDialog(() {
                            if (kind == HomeScheduleKind.weekly) {
                              selectedWeekdays
                                ..clear()
                                ..add(d);
                            } else if (sel) {
                              selectedWeekdays.add(d);
                            } else if (selectedWeekdays.length > 1) {
                              selectedWeekdays.remove(d);
                            }
                          }),
                        ),
                    ],
                  ),
                ],
                const SizedBox(height: FansivibeSpacing.sm),
                DropdownButtonFormField<String?>(
                  initialValue: linkedType,
                  isExpanded: true,
                  decoration: const InputDecoration(
                    labelText: 'Optional maintenance link',
                  ),
                  items: const [
                    DropdownMenuItem<String?>(value: null, child: Text('None')),
                    DropdownMenuItem<String?>(
                      value: 'goal',
                      child: Text('Style goal'),
                    ),
                    DropdownMenuItem<String?>(
                      value: 'wardrobe_item',
                      child: Text('Wardrobe item'),
                    ),
                    DropdownMenuItem<String?>(
                      value: 'reported_action',
                      child: Text('Reported action'),
                    ),
                  ],
                  onChanged: (v) => setDialog(() {
                    linkedType = v;
                    linkedId = null;
                  }),
                ),
                if (linkedType == 'wardrobe_item') ...[
                  const SizedBox(height: FansivibeSpacing.sm),
                  DropdownButtonFormField<String?>(
                    initialValue: linkedId,
                    isExpanded: true,
                    decoration: const InputDecoration(
                      labelText: 'Wardrobe item',
                    ),
                    items: [
                      for (final (id, label)
                          in StyleProgressPrototypeController.wardrobeOptions)
                        DropdownMenuItem<String?>(
                          value: id,
                          child: Text(label),
                        ),
                    ],
                    onChanged: (v) => setDialog(() => linkedId = v),
                  ),
                ] else if (linkedType == 'goal' &&
                    widget.controller.goals.isNotEmpty) ...[
                  const SizedBox(height: FansivibeSpacing.sm),
                  DropdownButtonFormField<String?>(
                    initialValue: linkedId,
                    isExpanded: true,
                    decoration: const InputDecoration(labelText: 'Goal'),
                    items: [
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
                    onChanged: (v) => setDialog(() => linkedId = v),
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
                  setDialog(() => errorText = 'Enter a routine title.');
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
      final weekdays = kind == HomeScheduleKind.daily
          ? const [1, 2, 3, 4, 5, 6, 7]
          : (selectedWeekdays.toList()..sort());
      widget.controller.saveRoutine(
        routineId: existing?.routineId,
        title: titleCtrl.text.trim(),
        scheduleKind: kind,
        weekdays: weekdays,
        linkedResourceType: linkedType,
        linkedResourceId: linkedId,
      );
    }
    titleCtrl.dispose();
  }
}

class _RoutineAtelierCard extends StatelessWidget {
  const _RoutineAtelierCard({
    required this.routine,
    required this.expanded,
    required this.weekdayLabel,
    required this.onToggleExpand,
    required this.onToggleToday,
    required this.onCorrectPast,
    required this.onEdit,
    required this.onLifecycleChange,
  });

  final HomeStyleRoutine routine;
  final bool expanded;
  final String Function(int) weekdayLabel;
  final VoidCallback onToggleExpand;
  final VoidCallback onToggleToday;
  final VoidCallback onCorrectPast;
  final VoidCallback onEdit;
  final ValueChanged<HomeRoutineLifecycle> onLifecycleChange;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final streak = routine.streak;
    final weekly = streak.weeklySummary;
    final sched = routine.activeSchedule;
    final scheduleLabel = switch (sched?.kind) {
      HomeScheduleKind.weekly =>
        'Weekly (${weekdayLabel(sched!.weekdays.firstOrNull ?? 1)})',
      HomeScheduleKind.customWeekdays =>
        'Custom (${sched!.weekdays.map(weekdayLabel).join(", ")})',
      _ => 'Daily',
    };

    final scheduledSet = (sched?.weekdays ?? const [1, 2, 3, 4, 5, 6, 7])
        .toSet();
    final completedDates = routine.recentCheckIns
        .where((c) => c.status == 'completed')
        .map((c) => c.scheduledDate)
        .toSet();
    // Week of Dec 14 (Mon) – Dec 20 (Sun), 2026; today is Thu Dec 17 (weekday 4).
    const weekDates = [
      '2026-12-14',
      '2026-12-15',
      '2026-12-16',
      '2026-12-17',
      '2026-12-18',
      '2026-12-19',
      '2026-12-20',
    ];

    return AtelierCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      routine.title,
                      style: Theme.of(
                        context,
                      ).textTheme.titleLarge?.copyWith(fontSize: 17),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      '$scheduleLabel · ${routine.timezone}',
                      style: Theme.of(context).textTheme.labelSmall,
                    ),
                  ],
                ),
              ),
              const SizedBox(width: FansivibeSpacing.xs),
              AtelierPill(
                label: routine.lifecycleState.label,
                tone: routine.isActive
                    ? AtelierTone.primary
                    : AtelierTone.neutral,
              ),
              IconButton(
                tooltip: expanded ? 'Hide details' : 'Show details',
                onPressed: onToggleExpand,
                icon: Icon(
                  expanded
                      ? Icons.keyboard_arrow_up_rounded
                      : Icons.keyboard_arrow_down_rounded,
                ),
              ),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.sm + 2),
          Wrap(
            spacing: FansivibeSpacing.xs + 2,
            runSpacing: FansivibeSpacing.xs,
            children: [
              AtelierPill(
                label: 'Streak ${streak.currentStreak}',
                icon: Icons.local_fire_department_outlined,
                tone: streak.currentStreak > 0
                    ? AtelierTone.success
                    : AtelierTone.neutral,
              ),
              AtelierPill(
                label: 'Best ${streak.longestStreak}',
                tone: AtelierTone.neutral,
              ),
              AtelierPill(
                label:
                    '${weekly.completedDays}/${weekly.scheduledDays} this week',
                tone: AtelierTone.neutral,
              ),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.sm + 4),
          // 7-day weekly activity strip (Mon–Sun)
          Row(
            children: [
              for (var d = 1; d <= 7; d++)
                Expanded(
                  child: _WeekDayDot(
                    label: weekdayLabel(d).substring(0, 1),
                    isScheduled: scheduledSet.contains(d),
                    isCompleted: completedDates.contains(weekDates[d - 1]),
                    isToday: d == 4,
                  ),
                ),
            ],
          ),
          if (routine.linkedResourceStatus == 'withdrawn') ...[
            const SizedBox(height: FansivibeSpacing.sm),
            AtelierPill(
              label: 'Linked action withdrawn',
              icon: Icons.link_off_rounded,
              tone: AtelierTone.warning,
            ),
          ] else if (routine.linkedResourceType != null ||
              routine.goalId != null) ...[
            const SizedBox(height: FansivibeSpacing.sm),
            Text(
              'Linked maintenance: ${routine.linkedResourceType ?? "goal"}',
              style: Theme.of(context).textTheme.labelSmall,
            ),
          ],
          const SizedBox(height: FansivibeSpacing.sm + 2),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.xs,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              if (routine.isActive && streak.todayEligible)
                streak.todayCompleted
                    ? OutlinedButton.icon(
                        onPressed: onToggleToday,
                        icon: Icon(
                          Icons.check_circle_rounded,
                          size: 18,
                          color: PrototypeTheme.successColor(context),
                        ),
                        label: const Text('Undo today'),
                      )
                    : FilledButton.tonalIcon(
                        onPressed: onToggleToday,
                        icon: const Icon(Icons.check_rounded, size: 18),
                        label: const Text('Check in today'),
                      )
              else if (routine.isActive && !streak.todayEligible)
                Text(
                  'Rest day — streak stays intact.',
                  style: Theme.of(context).textTheme.labelSmall,
                ),
              TextButton(onPressed: onEdit, child: const Text('Edit')),
              if (routine.isActive)
                TextButton(
                  onPressed: () =>
                      onLifecycleChange(HomeRoutineLifecycle.paused),
                  child: const Text('Pause'),
                )
              else if (routine.lifecycleState == HomeRoutineLifecycle.paused)
                TextButton(
                  onPressed: () =>
                      onLifecycleChange(HomeRoutineLifecycle.active),
                  child: const Text('Resume'),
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
                      const SizedBox(height: FansivibeSpacing.xs),
                      const AtelierEyebrow('Recent check-ins'),
                      const SizedBox(height: FansivibeSpacing.xs),
                      if (routine.recentCheckIns.isEmpty)
                        Text(
                          'No check-ins recorded yet.',
                          style: Theme.of(context).textTheme.bodyMedium,
                        )
                      else
                        for (final c in routine.recentCheckIns.take(5))
                          Padding(
                            padding: const EdgeInsets.only(bottom: 4),
                            child: Row(
                              children: [
                                Icon(
                                  Icons.check_circle_outline_rounded,
                                  size: 16,
                                  color: PrototypeTheme.successColor(context),
                                ),
                                const SizedBox(width: FansivibeSpacing.xs + 2),
                                Text(
                                  '${c.scheduledDate} · ${c.status}',
                                  style: Theme.of(context).textTheme.bodyMedium,
                                ),
                              ],
                            ),
                          ),
                      const SizedBox(height: FansivibeSpacing.xs),
                      Wrap(
                        spacing: FansivibeSpacing.xs,
                        children: [
                          if (routine.isActive)
                            TextButton(
                              onPressed: onCorrectPast,
                              child: const Text('Correct past date'),
                            ),
                          if (routine.lifecycleState !=
                              HomeRoutineLifecycle.archived)
                            TextButton(
                              onPressed: () => onLifecycleChange(
                                HomeRoutineLifecycle.archived,
                              ),
                              child: const Text('Archive'),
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

class _WeekDayDot extends StatelessWidget {
  const _WeekDayDot({
    required this.label,
    required this.isScheduled,
    required this.isCompleted,
    required this.isToday,
  });

  final String label;
  final bool isScheduled;
  final bool isCompleted;
  final bool isToday;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final bg = isCompleted
        ? PrototypeTheme.successColor(context)
        : isScheduled
        ? scheme.surfaceContainerHigh
        : Colors.transparent;
    final fg = isCompleted
        ? Colors.white
        : isScheduled
        ? scheme.onSurface
        : scheme.onSurfaceVariant.withValues(alpha: 0.55);

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          label,
          style: Theme.of(context).textTheme.labelSmall?.copyWith(
            fontSize: 10,
            fontWeight: isToday ? FontWeight.w700 : FontWeight.w500,
            color: isToday ? scheme.primary : scheme.onSurfaceVariant,
          ),
        ),
        const SizedBox(height: 4),
        Container(
          width: 24,
          height: 24,
          decoration: BoxDecoration(
            color: bg,
            shape: BoxShape.circle,
            border: Border.all(
              color: isToday
                  ? scheme.primary
                  : isScheduled
                  ? scheme.outlineVariant
                  : scheme.outlineVariant.withValues(alpha: 0.4),
              width: isToday ? 1.8 : 1,
            ),
          ),
          child: isCompleted
              ? Icon(Icons.check_rounded, size: 14, color: fg)
              : null,
        ),
      ],
    );
  }
}
