import 'package:flutter/material.dart';

import 'model.dart';
import 'panels.dart';
import 'progress_data.dart';

const weekdays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

Future<void> showWorkspace(BuildContext context, HomeModel model) =>
    Navigator.of(context).push(
      MaterialPageRoute<void>(builder: (_) => StyleWorkspace(model: model)),
    );

class StyleWorkspace extends StatefulWidget {
  const StyleWorkspace({super.key, required this.model});
  final HomeModel model;

  @override
  State<StyleWorkspace> createState() => _StyleWorkspaceState();
}

class _StyleWorkspaceState extends State<StyleWorkspace> {
  static const sections = ['Overview', 'Goals', 'Habits', 'Journey'];
  int section = 0;
  int weeksAgo = 0;
  HomeModel get model => widget.model;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Style Progress')),
    body: SafeArea(
      child: ListenableBuilder(
        listenable: model,
        builder: (context, _) => Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 640),
            child: ListView(
              key: ValueKey(section),
              padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
              children: [
                Wrap(
                  spacing: 8,
                  runSpacing: 4,
                  children: [
                    for (final (index, name) in sections.indexed)
                      ChoiceChip(
                        label: Text(name),
                        selected: index == section,
                        onSelected: (_) => setState(() => section = index),
                      ),
                  ],
                ),
                const SizedBox(height: 20),
                ...switch (section) {
                  0 => overview(context),
                  1 => goals(context),
                  2 => habits(context),
                  _ => journey(context),
                },
              ],
            ),
          ),
        ),
      ),
    ),
  );

  List<Widget> overview(BuildContext context) {
    final review = model.weeklyReview(weeksAgo);
    final next = model.primaryGoal;
    return [
      _heading(context, 'Weekly Style Review'),
      Text(
        'Week of ${MaterialLocalizations.of(context).formatMediumDate(review.weekStart)}',
      ),
      Wrap(
        spacing: 8,
        children: [
          TextButton(
            onPressed: () => setState(() => weeksAgo++),
            child: const Text('Previous week'),
          ),
          TextButton(
            onPressed: weeksAgo == 0 ? null : () => setState(() => weeksAgo--),
            child: const Text('Next week'),
          ),
        ],
      ),
      if (review.entries.isEmpty && review.checkIns == 0)
        const Text('No recorded progress for this week.'),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                '${review.count(ProgressKind.task)} preparation tasks completed',
              ),
              Text(
                '${review.count(ProgressKind.decision)} decisions confirmed',
              ),
              Text('${review.checkIns} scheduled check-ins completed'),
              Text(
                '${review.count(ProgressKind.action)} real-world actions reported',
              ),
              Text('${review.count(ProgressKind.outcome)} outcomes reported'),
              Text('${review.unresolved} currently unresolved goals'),
            ],
          ),
        ),
      ),
      if (next != null)
        TextButton(
          onPressed: () => showGoal(context, model, next),
          child: Text('Continue ${next.title}'),
        )
      else
        TextButton(
          onPressed: () => setState(() => section = 1),
          child: const Text('Explore goal options'),
        ),
    ];
  }

  List<Widget> goals(BuildContext context) => [
    _heading(context, 'Personal Style Roadmap'),
    if (model.goals.isEmpty)
      const Text('No goals yet. Start with something you want to work toward.'),
    for (final goal in model.goals)
      Card(
        child: ListTile(
          title: Text(goal.title),
          subtitle: Text(
            goal.cancelled
                ? 'Cancelled'
                : goal.completed
                ? 'Completed'
                : goal.paused
                ? 'Paused'
                : '${goal.done.length} of ${goal.tasks.length} preparation tasks',
          ),
          trailing: const Icon(Icons.chevron_right),
          onTap: () => showGoal(context, model, goal),
        ),
      ),
    FilledButton(
      onPressed: () => createRoadmapGoal(context, model),
      child: const Text('New goal'),
    ),
    if (model.focusedTopic case final topic?)
      OutlinedButton(
        onPressed: () => showGoal(
          context,
          model,
          model.createGoal('Plan · ${topic.label}', topic),
        ),
        child: Text('Accept suggested goal · ${topic.label}'),
      ),
    const SizedBox(height: 12),
    _heading(context, 'Style Challenges'),
    if (model.offers.isEmpty && model.challenges.isEmpty)
      const Text(
        'Confirm an interest or add a wardrobe item to see relevant challenges.',
      ),
    for (final offer in model.offers.where(
      (offer) => !model.challenges.any((item) => item.id == offer.id),
    ))
      Card(
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(offer.title, style: Theme.of(context).textTheme.titleMedium),
              for (final criterion in offer.criteria) Text(criterion),
              TextButton(
                onPressed: () => model.acceptChallenge(offer.id),
                child: const Text('Accept challenge'),
              ),
            ],
          ),
        ),
      ),
    for (final challenge in model.challenges)
      Card(
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                challenge.title,
                style: Theme.of(context).textTheme.titleMedium,
              ),
              if (challenge.complete) const Text('Challenge completed'),
              for (final (index, criterion) in challenge.criteria.indexed)
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(criterion),
                  value: challenge.checked.contains(index),
                  onChanged:
                      challenge.id == 'routine' &&
                          !challenge.checked.contains(index) &&
                          (model.routines.isEmpty ||
                              (index == 1 &&
                                  !model.routines.any(
                                    (r) => r.checkIns.isNotEmpty,
                                  )))
                      ? null
                      : (_) => model.toggleChallenge(challenge, index),
                ),
              TextButton(
                onPressed: () {
                  if (challenge.id == 'routine') {
                    setState(() => section = 2);
                    return;
                  }
                  final topic = challenge.id == 'hair'
                      ? Topic.hair
                      : Topic.outfit;
                  final destination = topic == Topic.hair
                      ? Destination.discover
                      : Destination.stylist;
                  final handoff = model.open(
                    destination,
                    topic,
                    taskIntention: challenge.title,
                  );
                  Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) =>
                          PreviewDestination(model: model, handoff: handoff),
                    ),
                  );
                },
                child: Text(switch (challenge.id) {
                  'routine' => 'Open Habits',
                  'hair' => 'Continue in Discover',
                  _ => 'Continue in AI Stylist',
                }),
              ),
            ],
          ),
        ),
      ),
  ];

  List<Widget> habits(BuildContext context) {
    final resources = <String>{
      if (model.resources == LoadState.ready) ...model.wardrobe,
      ...model.goals.map((goal) => goal.selected).nonNulls,
    };
    return [
      _heading(context, 'Habits & maintenance'),
      if (model.routines.isEmpty)
        const Text('No routines scheduled. Choose the days that work for you.'),
      Wrap(
        spacing: 8,
        runSpacing: 6,
        children: [
          FilledButton(
            onPressed: () => routineEditor(context, model),
            child: const Text('New routine'),
          ),
          OutlinedButton(
            onPressed: resources.isEmpty
                ? null
                : () => routineEditor(context, model, resources: resources),
            child: const Text('Plan maintenance'),
          ),
        ],
      ),
      if (resources.isEmpty)
        const Text(
          'Choose an appearance or add a wardrobe item to plan maintenance.',
        ),
      for (final routine in model.routines)
        _RoutineCard(model: model, routine: routine),
    ];
  }

  List<Widget> journey(BuildContext context) => [
    _heading(context, 'Milestones'),
    if (model.milestones.isEmpty)
      const Text('Milestones appear as you confirm meaningful progress.'),
    for (final milestone in model.milestones)
      ListTile(
        leading: const Icon(Icons.flag_outlined),
        title: Text(milestone),
      ),
    _heading(context, 'Journey'),
    if (model.timeline.isEmpty)
      const Text('Your confirmed activity will appear here.'),
    for (final entry in model.timeline)
      ListTile(
        title: Text(entry.detail),
        subtitle: Text(
          '${entry.kind.label} · ${MaterialLocalizations.of(context).formatMediumDate(entry.day)}',
        ),
      ),
  ];
}

Widget _heading(BuildContext context, String title) =>
    Text(title, style: Theme.of(context).textTheme.headlineSmall);

Future<void> createRoadmapGoal(BuildContext context, HomeModel model) async {
  var topic = model.focusedTopic ?? Topic.explore;
  var name = '';
  final result = await showDialog<({String name, Topic topic})>(
    context: context,
    builder: (context) => AlertDialog(
      title: const Text('New style goal'),
      scrollable: true,
      content: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          TextField(
            decoration: const InputDecoration(labelText: 'Goal name'),
            onChanged: (value) => name = value,
          ),
          DropdownButtonFormField<Topic>(
            initialValue: topic,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Goal topic'),
            items: Topic.values
                .map(
                  (item) =>
                      DropdownMenuItem(value: item, child: Text(item.label)),
                )
                .toList(),
            onChanged: (value) => topic = value!,
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancel'),
        ),
        FilledButton(
          onPressed: () {
            if (name.trim().isNotEmpty) {
              Navigator.pop(context, (name: name, topic: topic));
            }
          },
          child: const Text('Create goal'),
        ),
      ],
    ),
  );
  if (result != null && context.mounted) {
    await showGoal(context, model, model.createGoal(result.name, result.topic));
  }
}

class _RoutineCard extends StatelessWidget {
  const _RoutineCard({required this.model, required this.routine});
  final HomeModel model;
  final Routine routine;

  @override
  Widget build(BuildContext context) {
    final paused = model.routinePaused(routine);
    final streak = routine.streaks(model.today);
    final weekStart = model.weeklyReview().weekStart;
    final thisWeek = routine.checkIns
        .where((day) => !day.isBefore(weekStart))
        .length;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(routine.title, style: Theme.of(context).textTheme.titleMedium),
            if (routine.resource case final resource?)
              Text('Maintenance · $resource'),
            Text(
              paused
                  ? 'Paused'
                  : model
                        .selectedDays(routine)
                        .map((day) => weekdays[day - 1])
                        .join(' · '),
            ),
            Text(
              'Current streak ${streak.current} · Longest ${streak.longest}',
            ),
            Text('$thisWeek check-ins this week'),
            const SizedBox(height: 6),
            Wrap(
              spacing: 8,
              runSpacing: 4,
              children: [
                if (routine.checkIns.contains(model.today) ||
                    (!paused && routine.eligible(model.today)))
                  FilledButton(
                    onPressed: () => model.checkIn(routine, model.today),
                    child: Text(
                      routine.checkIns.contains(model.today)
                          ? 'Undo today’s check-in'
                          : 'Check in today',
                    ),
                  )
                else if (!paused)
                  const Text('Today is a rest day.'),
                TextButton(
                  onPressed: () => model.pauseRoutine(routine),
                  child: Text(paused ? 'Resume routine' : 'Pause routine'),
                ),
                TextButton(
                  onPressed: () =>
                      routineEditor(context, model, routine: routine),
                  child: const Text('Edit schedule'),
                ),
                TextButton(
                  onPressed: () => _correct(context),
                  child: const Text('Correct check-ins'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  void _correct(BuildContext context) {
    showDialog<void>(
      context: context,
      builder: (context) => ListenableBuilder(
        listenable: model,
        builder: (context, _) => AlertDialog(
          title: const Text('Recent scheduled days'),
          scrollable: true,
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              for (var offset = 1; offset <= 7; offset++)
                if (model.today.subtract(Duration(days: offset)) case final day
                    when routine.eligible(day))
                  CheckboxListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text(
                      MaterialLocalizations.of(context).formatMediumDate(day),
                    ),
                    value: routine.checkIns.contains(day),
                    onChanged: (_) => model.checkIn(routine, day),
                  ),
              if (!List.generate(
                7,
                (index) => model.today.subtract(Duration(days: index + 1)),
              ).any(routine.eligible))
                const Text('No scheduled days to correct in the past week.'),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Done'),
            ),
          ],
        ),
      ),
    );
  }
}

Future<void> routineEditor(
  BuildContext context,
  HomeModel model, {
  Routine? routine,
  Set<String> resources = const {},
}) async {
  var name = '';
  var resource = resources.firstOrNull;
  var days = routine == null
      ? <int>{DateTime.monday}
      : {...model.selectedDays(routine)};
  final result =
      await showDialog<({String name, String? resource, Set<int> days})>(
        context: context,
        builder: (context) => StatefulBuilder(
          builder: (context, update) => AlertDialog(
            scrollable: true,
            title: Text(
              routine != null
                  ? 'Edit schedule'
                  : resources.isEmpty
                  ? 'New routine'
                  : 'Plan maintenance',
            ),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (routine == null)
                  TextField(
                    decoration: const InputDecoration(
                      labelText: 'Routine name',
                    ),
                    onChanged: (value) => name = value,
                  ),
                if (resources.isNotEmpty)
                  DropdownButtonFormField<String>(
                    initialValue: resource,
                    isExpanded: true,
                    decoration: const InputDecoration(
                      labelText: 'Appearance or garment',
                    ),
                    items: resources
                        .map(
                          (item) => DropdownMenuItem(
                            value: item,
                            child: Text(item, overflow: TextOverflow.ellipsis),
                          ),
                        )
                        .toList(),
                    onChanged: (value) => resource = value,
                  ),
                Wrap(
                  spacing: 6,
                  children: [
                    TextButton(
                      onPressed: () =>
                          update(() => days = {1, 2, 3, 4, 5, 6, 7}),
                      child: const Text('Daily'),
                    ),
                    TextButton(
                      onPressed: () =>
                          update(() => days = {model.today.weekday}),
                      child: const Text('Weekly'),
                    ),
                  ],
                ),
                const Text('Choose or adjust your scheduled days.'),
                Wrap(
                  spacing: 5,
                  children: [
                    for (final (index, label) in weekdays.indexed)
                      FilterChip(
                        label: Text(label),
                        selected: days.contains(index + 1),
                        onSelected: (selected) => update(() {
                          if (selected) {
                            days.add(index + 1);
                          } else {
                            days.remove(index + 1);
                          }
                        }),
                      ),
                  ],
                ),
              ],
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(context),
                child: const Text('Cancel'),
              ),
              FilledButton(
                onPressed: days.isEmpty
                    ? null
                    : () {
                        if (routine != null || name.trim().isNotEmpty) {
                          Navigator.pop(context, (
                            name: name,
                            resource: resource,
                            days: days,
                          ));
                        }
                      },
                child: const Text('Save schedule'),
              ),
            ],
          ),
        ),
      );
  if (result == null || !context.mounted) return;
  if (routine == null) {
    model.createRoutine(result.name, result.days, resource: result.resource);
  } else {
    model.changeSchedule(routine, result.days);
  }
}
