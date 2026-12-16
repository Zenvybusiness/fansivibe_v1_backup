import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/shared/theme/fansivibe_layout.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:flutter/material.dart';

import 'style_progress_shared_widgets.dart';
import 'style_progress_theme.dart';

/// Habits & Routines section for Style Progress, preserving the H06-R3 Atelier
/// design with live backend persistence, dynamic weekly strip, historical
/// check-in correction, and owner-scoped maintenance linking.
class StyleProgressHabitsSection extends StatefulWidget {
  const StyleProgressHabitsSection({super.key, required this.controller});

  final HomeExperienceController controller;

  @override
  State<StyleProgressHabitsSection> createState() =>
      _StyleProgressHabitsSectionState();
}

class _StyleProgressHabitsSectionState
    extends State<StyleProgressHabitsSection> {
  final Map<String, bool> _expanded = <String, bool>{};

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
    final progress = c.experience.progress;
    final routinesSnap = c.styleRoutines;

    if (c.progressPort == null &&
        c.routinesPort == null &&
        routinesSnap == null) {
      return AtelierUnavailableView(
        title: 'Routines are not connected',
        message: 'Routine records are currently unavailable.',
        onRetry: progress.retryable ? () => c.retry(HomeSource.progress) : null,
      );
    }
    if (progress.availability == HomeAvailability.loading &&
        routinesSnap == null) {
      return const AtelierLoadingView(message: 'Loading your style routines…');
    }
    if (routinesSnap?.availability == HomeDependencyAvailability.unauthorized) {
      return const AtelierEmptyView(
        icon: Icons.lock_outline_rounded,
        title: 'Sign in required',
        message: 'Sign in to view and track your style routines.',
      );
    }
    if (routinesSnap?.availability == HomeDependencyAvailability.unavailable) {
      return AtelierUnavailableView(
        title: 'Routines are temporarily unavailable',
        message: 'Check your connection and retry to view your habits.',
        onRetry: c.retryRoutines,
      );
    }

    final routines = c.routines
        .where((r) => r.lifecycleState != HomeRoutineLifecycle.archived)
        .toList(growable: false);
    final busy = c.isMutatingRoutine;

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
              'Habits & Routines',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            FilledButton.icon(
              key: const ValueKey('home-add-routine-button'),
              onPressed: busy ? null : () => _showRoutineDialog(context),
              icon: const Icon(Icons.add_rounded, size: 18),
              label: const Text('Add routine'),
            ),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.sm + 4),
        if (routines.isEmpty)
          AtelierEmptyView(
            icon: Icons.repeat_rounded,
            title: 'No routines yet',
            message:
                'Build a gentle, voluntary care or styling habit—like garment prep or grooming check-ins.',
            actionLabel: 'Add first routine',
            onAction: busy ? null : () => _showRoutineDialog(context),
          )
        else
          for (final routine in routines) ...[
            _RoutineAtelierCard(
              routine: routine,
              expanded: _isExpanded(routine),
              busy: busy,
              weekdayLabel: _weekdayLabel,
              onToggleExpand: () => setState(
                () => _expanded[routine.routineId] = !_isExpanded(routine),
              ),
              onToggleToday: () => c.recordRoutineCheckIn(
                routine: routine,
                action: routine.streak.todayCompleted ? 'undo' : 'complete',
              ),
              onCorrectPast: () => _showCorrectCheckInDialog(context, routine),
              onEdit: () => _showRoutineDialog(context, existing: routine),
              onLifecycleChange: (state) =>
                  c.updateRoutine(routine: routine, lifecycleState: state),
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
    final res = await showDialog<_CorrectCheckInResult>(
      context: context,
      builder: (_) => const _CorrectCheckInDialog(),
    );
    if (res == null) return;
    await widget.controller.recordRoutineCheckIn(
      routine: routine,
      action: res.markCompleted ? 'correct_complete' : 'correct_undo',
      scheduledDate: res.scheduledDate,
      correctionReason: res.reason,
    );
  }

  Future<void> _showRoutineDialog(
    BuildContext context, {
    HomeStyleRoutine? existing,
  }) async {
    final wardrobeLoader = widget.controller.loadWardrobeOptions;
    final wardrobeFuture = wardrobeLoader != null
        ? wardrobeLoader()
        : Future.value(const <({String id, String label})>[]);
    final goals =
        widget.controller.styleProgress?.goals ?? const <HomeStyleGoal>[];
    final actions =
        widget.controller.styleActions?.actions
            .where((a) => !a.isWithdrawn)
            .toList(growable: false) ??
        const <HomeRealWorldAction>[];

    final res = await showDialog<_RoutineDialogResult>(
      context: context,
      builder: (_) => _RoutineEditDialog(
        existing: existing,
        weekdayLabel: _weekdayLabel,
        goals: goals,
        actions: actions,
        wardrobeFuture: wardrobeFuture,
      ),
    );
    if (res == null) return;

    if (existing == null) {
      await widget.controller.createRoutine(
        title: res.title,
        domain: res.domain,
        scheduleKind: res.scheduleKind,
        weekdays: res.weekdays,
        goalId: res.linkedType == 'goal' ? res.linkedId : null,
        linkedResourceType: res.linkedType,
        linkedResourceId: res.linkedId,
      );
    } else {
      await widget.controller.updateRoutine(
        routine: existing,
        title: res.title,
        scheduleKind: res.scheduleKind,
        weekdays: res.weekdays,
      );
    }
  }
}

class _RoutineAtelierCard extends StatelessWidget {
  const _RoutineAtelierCard({
    required this.routine,
    required this.expanded,
    required this.busy,
    required this.weekdayLabel,
    required this.onToggleExpand,
    required this.onToggleToday,
    required this.onCorrectPast,
    required this.onEdit,
    required this.onLifecycleChange,
  });

  final HomeStyleRoutine routine;
  final bool expanded;
  final bool busy;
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

    // Compute current Monday–Sunday ISO dates dynamically from local clock.
    final now = DateTime.now();
    final todayWeekday = now.weekday;
    final monday = DateTime(
      now.year,
      now.month,
      now.day,
    ).subtract(Duration(days: todayWeekday - 1));
    final weekDates = List<String>.generate(
      7,
      (i) => formatStyleProgressIsoDate(monday.add(Duration(days: i))),
      growable: false,
    );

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
                    isToday: d == todayWeekday,
                  ),
                ),
            ],
          ),
          if (routine.linkedResourceStatus == 'withdrawn') ...[
            const SizedBox(height: FansivibeSpacing.sm),
            const AtelierPill(
              label: 'Linked reported action was withdrawn.',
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
                        onPressed: busy ? null : onToggleToday,
                        icon: Icon(
                          Icons.check_circle_rounded,
                          size: 18,
                          color: StyleProgressTheme.successColor(context),
                        ),
                        label: const Text('Undo today'),
                      )
                    : FilledButton.tonalIcon(
                        onPressed: busy ? null : onToggleToday,
                        icon: const Icon(Icons.check_rounded, size: 18),
                        label: const Text('Check in today'),
                      )
              else if (routine.isActive && !streak.todayEligible)
                Text(
                  'Rest day — streak stays intact.',
                  style: Theme.of(context).textTheme.labelSmall,
                ),
              TextButton(
                onPressed: busy ? null : onEdit,
                child: const Text('Edit'),
              ),
              if (routine.isActive)
                TextButton(
                  onPressed: busy
                      ? null
                      : () => onLifecycleChange(HomeRoutineLifecycle.paused),
                  child: const Text('Pause'),
                )
              else if (routine.lifecycleState == HomeRoutineLifecycle.paused)
                TextButton(
                  onPressed: busy
                      ? null
                      : () => onLifecycleChange(HomeRoutineLifecycle.active),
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
                                  color: StyleProgressTheme.successColor(
                                    context,
                                  ),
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
                              onPressed: busy ? null : onCorrectPast,
                              child: const Text('Correct past date'),
                            ),
                          if (routine.lifecycleState !=
                              HomeRoutineLifecycle.archived)
                            TextButton(
                              onPressed: busy
                                  ? null
                                  : () => onLifecycleChange(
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
        ? StyleProgressTheme.successColor(context)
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

class _CorrectCheckInResult {
  const _CorrectCheckInResult({
    required this.scheduledDate,
    required this.markCompleted,
    this.reason,
  });
  final String scheduledDate;
  final bool markCompleted;
  final String? reason;
}

class _CorrectCheckInDialog extends StatefulWidget {
  const _CorrectCheckInDialog();

  @override
  State<_CorrectCheckInDialog> createState() => _CorrectCheckInDialogState();
}

class _CorrectCheckInDialogState extends State<_CorrectCheckInDialog> {
  late final TextEditingController _dateCtrl = TextEditingController(
    text: formatStyleProgressIsoDate(
      DateTime.now().subtract(const Duration(days: 1)),
    ),
  );
  final TextEditingController _reasonCtrl = TextEditingController();
  bool _markCompleted = true;
  String? _errorText;

  @override
  void dispose() {
    _dateCtrl.dispose();
    _reasonCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Correct past check-in'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: _dateCtrl,
              decoration: InputDecoration(
                labelText: 'Scheduled date (YYYY-MM-DD)',
                errorText: _errorText,
                suffixIcon: IconButton(
                  tooltip: 'Pick date',
                  icon: const Icon(Icons.calendar_today_outlined, size: 18),
                  onPressed: () async {
                    final now = DateTime.now();
                    final picked = await showDatePicker(
                      context: context,
                      initialDate: now.subtract(const Duration(days: 1)),
                      firstDate: DateTime(now.year - 1),
                      lastDate: now,
                    );
                    if (picked != null && mounted) {
                      _dateCtrl.text = formatStyleProgressIsoDate(picked);
                    }
                  },
                ),
              ),
              onChanged: (_) {
                if (_errorText != null) setState(() => _errorText = null);
              },
            ),
            const SizedBox(height: FansivibeSpacing.sm),
            DropdownButtonFormField<bool>(
              initialValue: _markCompleted,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Correction'),
              items: const [
                DropdownMenuItem(value: true, child: Text('Mark completed')),
                DropdownMenuItem(value: false, child: Text('Undo check-in')),
              ],
              onChanged: (v) {
                if (v != null) setState(() => _markCompleted = v);
              },
            ),
            const SizedBox(height: FansivibeSpacing.sm),
            TextField(
              controller: _reasonCtrl,
              decoration: const InputDecoration(labelText: 'Optional reason'),
            ),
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
            final date = _dateCtrl.text.trim();
            if (date.isEmpty) {
              setState(() => _errorText = 'Enter a scheduled date.');
              return;
            }
            final reason = _reasonCtrl.text.trim();
            Navigator.of(context).pop(
              _CorrectCheckInResult(
                scheduledDate: date,
                markCompleted: _markCompleted,
                reason: reason.isEmpty ? null : reason,
              ),
            );
          },
          child: const Text('Apply'),
        ),
      ],
    );
  }
}

class _RoutineDialogResult {
  const _RoutineDialogResult({
    required this.title,
    required this.domain,
    required this.scheduleKind,
    required this.weekdays,
    this.linkedType,
    this.linkedId,
  });
  final String title;
  final String domain;
  final HomeScheduleKind scheduleKind;
  final List<int> weekdays;
  final String? linkedType;
  final String? linkedId;
}

class _RoutineEditDialog extends StatefulWidget {
  const _RoutineEditDialog({
    this.existing,
    required this.weekdayLabel,
    required this.goals,
    required this.actions,
    required this.wardrobeFuture,
  });

  final HomeStyleRoutine? existing;
  final String Function(int) weekdayLabel;
  final List<HomeStyleGoal> goals;
  final List<HomeRealWorldAction> actions;
  final Future<List<({String id, String label})>> wardrobeFuture;

  @override
  State<_RoutineEditDialog> createState() => _RoutineEditDialogState();
}

class _RoutineEditDialogState extends State<_RoutineEditDialog> {
  late final TextEditingController _titleCtrl = TextEditingController(
    text: widget.existing?.title ?? '',
  );
  late HomeScheduleKind _kind =
      widget.existing?.activeSchedule?.kind ?? HomeScheduleKind.daily;
  late final Set<int> _selectedWeekdays = <int>{
    ...(widget.existing?.activeSchedule?.weekdays ?? const [1, 3, 5]),
  };
  late String? _linkedType = widget.existing?.linkedResourceType;
  late String? _linkedId = widget.existing?.linkedResourceId;
  String? _errorText;

  @override
  void dispose() {
    _titleCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final existing = widget.existing;
    return AlertDialog(
      title: Text(existing == null ? 'New style routine' : 'Edit routine'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            TextField(
              key: const ValueKey('routine-title-input'),
              controller: _titleCtrl,
              decoration: InputDecoration(
                labelText: 'Routine title',
                errorText: _errorText,
              ),
              onChanged: (_) {
                if (_errorText != null) setState(() => _errorText = null);
              },
            ),
            const SizedBox(height: FansivibeSpacing.sm),
            DropdownButtonFormField<HomeScheduleKind>(
              initialValue: _kind,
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
                if (v != null) setState(() => _kind = v);
              },
            ),
            if (_kind != HomeScheduleKind.daily) ...[
              const SizedBox(height: FansivibeSpacing.sm),
              Wrap(
                spacing: 6,
                runSpacing: 4,
                children: [
                  for (var d = 1; d <= 7; d++)
                    FilterChip(
                      label: Text(widget.weekdayLabel(d)),
                      selected: _selectedWeekdays.contains(d),
                      onSelected: (sel) => setState(() {
                        if (_kind == HomeScheduleKind.weekly) {
                          _selectedWeekdays
                            ..clear()
                            ..add(d);
                        } else if (sel) {
                          _selectedWeekdays.add(d);
                        } else if (_selectedWeekdays.length > 1) {
                          _selectedWeekdays.remove(d);
                        }
                      }),
                    ),
                ],
              ),
            ],
            if (existing == null) ...[
              const SizedBox(height: FansivibeSpacing.sm),
              // Selected-appearance maintenance linking remains deferred
              // pending an authoritative contract; only supported types shown.
              DropdownButtonFormField<String?>(
                initialValue: _linkedType,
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
                onChanged: (v) => setState(() {
                  _linkedType = v;
                  _linkedId = null;
                }),
              ),
              if (_linkedType == 'wardrobe_item') ...[
                const SizedBox(height: FansivibeSpacing.sm),
                FutureBuilder<List<({String id, String label})>>(
                  future: widget.wardrobeFuture,
                  builder: (context, snap) {
                    if (snap.connectionState == ConnectionState.waiting) {
                      return const LinearProgressIndicator();
                    }
                    final items =
                        snap.data ?? const <({String id, String label})>[];
                    if (items.isEmpty) {
                      return Text(
                        'No saved wardrobe items available to link.',
                        style: Theme.of(context).textTheme.labelSmall,
                      );
                    }
                    final validId = items.any((i) => i.id == _linkedId)
                        ? _linkedId
                        : null;
                    return DropdownButtonFormField<String?>(
                      initialValue: validId,
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'Wardrobe item',
                      ),
                      items: [
                        for (final item in items)
                          DropdownMenuItem<String?>(
                            value: item.id,
                            child: Text(
                              item.label,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                      ],
                      onChanged: (v) => setState(() => _linkedId = v),
                    );
                  },
                ),
              ] else if (_linkedType == 'goal' && widget.goals.isNotEmpty) ...[
                const SizedBox(height: FansivibeSpacing.sm),
                DropdownButtonFormField<String?>(
                  initialValue: widget.goals.any((g) => g.goalId == _linkedId)
                      ? _linkedId
                      : null,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Goal'),
                  items: [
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
                  onChanged: (v) => setState(() => _linkedId = v),
                ),
              ] else if (_linkedType == 'reported_action' &&
                  widget.actions.isNotEmpty) ...[
                const SizedBox(height: FansivibeSpacing.sm),
                DropdownButtonFormField<String?>(
                  initialValue:
                      widget.actions.any((a) => a.actionId == _linkedId)
                      ? _linkedId
                      : null,
                  isExpanded: true,
                  decoration: const InputDecoration(
                    labelText: 'Reported action',
                  ),
                  items: [
                    for (final a in widget.actions)
                      DropdownMenuItem<String?>(
                        value: a.actionId,
                        child: Text(
                          a.title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                  ],
                  onChanged: (v) => setState(() => _linkedId = v),
                ),
              ],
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
          key: const ValueKey('routine-save-button'),
          onPressed: () {
            final title = _titleCtrl.text.trim();
            if (title.isEmpty) {
              setState(() => _errorText = 'Enter a routine title.');
              return;
            }
            final weekdays = _kind == HomeScheduleKind.daily
                ? const [1, 2, 3, 4, 5, 6, 7]
                : (_selectedWeekdays.toList()..sort());
            Navigator.of(context).pop(
              _RoutineDialogResult(
                title: title,
                domain: existing?.domain ?? 'personal_style',
                scheduleKind: _kind,
                weekdays: weekdays,
                linkedType: _linkedId != null ? _linkedType : null,
                linkedId: _linkedId,
              ),
            );
          },
          child: const Text('Save'),
        ),
      ],
    );
  }
}
