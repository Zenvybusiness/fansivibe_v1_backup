import 'package:flutter/material.dart';

import 'model.dart';

Future<String?> askText(
  BuildContext context,
  String title,
  String label, {
  String initial = '',
}) {
  return showDialog<String>(
    context: context,
    builder: (context) {
      var value = initial;
      void submit() {
        if (value.trim().isNotEmpty) Navigator.pop(context, value.trim());
      }

      return AlertDialog(
        title: Text(title),
        content: TextFormField(
          initialValue: initial,
          autofocus: true,
          decoration: InputDecoration(labelText: label),
          onChanged: (text) => value = text,
          onFieldSubmitted: (_) => submit(),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          FilledButton(onPressed: submit, child: const Text('Confirm')),
        ],
      );
    },
  );
}

Future<void> showGoal(BuildContext context, HomeModel model, Goal goal) =>
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => _GoalScreen(model: model, goal: goal),
      ),
    );

class PreviewDestination extends StatelessWidget {
  const PreviewDestination({
    super.key,
    required this.model,
    required this.handoff,
  });
  final HomeModel model;
  final Handoff handoff;

  String get title => switch (handoff.destination) {
    Destination.discover => 'Discover',
    Destination.stylist => 'AI Stylist',
    Destination.looks => 'My Looks',
    Destination.me => 'Me',
  };

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(title)),
    body: SafeArea(
      child: ListenableBuilder(
        listenable: model,
        builder: (context, _) => ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text(
              'Simulated $title handoff',
              style: Theme.of(context).textTheme.labelLarge,
            ),
            const SizedBox(height: 12),
            if (handoff.destination == Destination.stylist) ...[
              Text(
                handoff.intention ?? handoff.topic.label,
                style: Theme.of(context).textTheme.headlineMedium,
              ),
              if (handoff.reference case final reference?) Text(reference),
              if (handoff.goalId != null)
                Text(
                  model.goalFor(handoff.goalId)?.title ?? 'Goal unavailable',
                ),
              const SizedBox(height: 12),
              const Text(
                'This preview shows the context that would be passed to AI Stylist.',
              ),
            ],
            if (handoff.destination == Destination.discover)
              ..._discover(context),
            if (handoff.destination == Destination.looks) ...[
              if (model.resources == LoadState.ready) ...[
                _list(context, 'Saved Looks', model.saved),
                _list(context, 'Wardrobe', model.wardrobe),
                OutlinedButton(
                  onPressed: model.addResource,
                  child: const Text('Add sample wardrobe item'),
                ),
                _list(context, 'History', model.history),
              ] else if (model.resources == LoadState.loading)
                const LinearProgressIndicator(
                  semanticsLabel: 'Loading personal resources',
                )
              else ...[
                const Text('Personal resources are temporarily unavailable.'),
                TextButton(
                  onPressed: () => model.refreshResources(),
                  child: const Text('Retry'),
                ),
              ],
            ],
            if (handoff.destination == Destination.me) ...[
              Text(
                model.owner == 'guest' ? 'Guest preview' : model.owner,
                style: Theme.of(context).textTheme.headlineMedium,
              ),
              SwitchListTile(
                title: const Text('Use recent exploration'),
                subtitle: const Text('Only applies within this preview.'),
                value: model.learning,
                onChanged: model.setLearning,
              ),
              ListTile(
                title: const Text('Styling upkeep'),
                subtitle: Text(model.upkeep ?? 'Unconfirmed'),
                trailing: const Icon(Icons.edit_outlined),
                onTap: () async {
                  final answer = await askText(
                    context,
                    'Correct styling upkeep',
                    'Current preference',
                  );
                  if (answer != null && context.mounted) {
                    model.answerUpkeep(answer);
                  }
                },
              ),
              if (model.preferences.isNotEmpty)
                _list(
                  context,
                  'Confirmed interests',
                  model.preferences.map((topic) => topic.label),
                ),
              TextButton(
                onPressed: () {
                  model.load(
                    model.scenario == Scenario.account
                        ? Scenario.guest
                        : Scenario.account,
                  );
                  Navigator.of(context).pop();
                },
                child: const Text('Switch sample account'),
              ),
            ],
          ],
        ),
      ),
    ),
  );

  List<Widget> _discover(BuildContext context) {
    final names = handoff.topic == Topic.hair
        ? hairReferences
        : [
            handoff.reference ??
                (handoff.topic == Topic.explore
                    ? 'Easy layers, considered details'
                    : handoff.topic.label),
          ];
    return [
      Text(
        handoff.topic.label,
        style: Theme.of(context).textTheme.headlineMedium,
      ),
      if (handoff.intention case final intention?) Text(intention),
      for (final name in names)
        Card(
          child: ListTile(
            title: Text(name),
            trailing: const Icon(Icons.chevron_right),
            onTap: () {
              model.view(handoff.topic, name);
              Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => _ReferenceScreen(
                    model: model,
                    topic: handoff.topic,
                    reference: name,
                  ),
                ),
              );
            },
          ),
        ),
    ];
  }

  Widget _list(BuildContext context, String title, Iterable<String> values) =>
      Padding(
        padding: const EdgeInsets.symmetric(vertical: 10),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, style: Theme.of(context).textTheme.titleLarge),
            if (values.isEmpty) const Text('Nothing here yet.'),
            for (final value in values)
              Padding(
                padding: const EdgeInsets.only(top: 5),
                child: Text(value),
              ),
          ],
        ),
      );
}

class _ReferenceScreen extends StatelessWidget {
  const _ReferenceScreen({
    required this.model,
    required this.topic,
    required this.reference,
  });
  final HomeModel model;
  final Topic topic;
  final String reference;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Reference preview')),
    body: SafeArea(
      child: ListenableBuilder(
        listenable: model,
        builder: (context, _) => ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text(reference, style: Theme.of(context).textTheme.headlineMedium),
            const SizedBox(height: 8),
            const Text('Sample reference for the Home journey.'),
            const SizedBox(height: 10),
            OutlinedButton(
              onPressed: () => model.toggleSaved(topic, reference),
              child: Text(
                model.saved.contains(reference)
                    ? 'Remove saved reference'
                    : 'Save reference',
              ),
            ),
            OutlinedButton(
              onPressed: model.preferences.contains(topic)
                  ? null
                  : () => model.confirm(topic),
              child: Text(
                model.preferences.contains(topic)
                    ? 'Interest confirmed'
                    : 'Confirm this interest',
              ),
            ),
            if (topic == Topic.hair)
              for (final option in hairReferences.where(
                (name) => name != reference,
              ))
                OutlinedButton(
                  onPressed: () {
                    model.view(topic, option);
                    Navigator.of(context).pushReplacement(
                      MaterialPageRoute<void>(
                        builder: (_) => _ReferenceScreen(
                          model: model,
                          topic: topic,
                          reference: option,
                        ),
                      ),
                    );
                  },
                  child: Text('Review $option'),
                ),
            FilledButton(
              onPressed: () {
                final goal =
                    model.goals
                        .where((goal) => goal.topic == topic && !goal.completed)
                        .firstOrNull ??
                    model.createGoal(
                      topic == Topic.hair
                          ? 'Plan a haircut'
                          : 'Prepare my look',
                      topic,
                    );
                model.select(goal, reference);
                showGoal(context, model, goal);
              },
              child: const Text('Choose this reference'),
            ),
            TextButton(
              onPressed: () {
                model.dismiss(topic, exclude: true);
                Navigator.pop(context);
              },
              child: const Text('Exclude this topic'),
            ),
            TextButton(
              onPressed: () {
                final handoff = model.open(
                  Destination.stylist,
                  topic,
                  reference: reference,
                );
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) =>
                        PreviewDestination(model: model, handoff: handoff),
                  ),
                );
              },
              child: const Text('Ask AI Stylist about this reference'),
            ),
          ],
        ),
      ),
    ),
  );
}

class _GoalScreen extends StatelessWidget {
  const _GoalScreen({required this.model, required this.goal});
  final HomeModel model;
  final Goal goal;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Style Progress')),
    body: SafeArea(
      child: ListenableBuilder(
        listenable: model,
        builder: (context, _) => ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text(goal.title, style: Theme.of(context).textTheme.headlineMedium),
            if (goal.selected case final reference?)
              Text('Selected reference · $reference'),
            if (goal.paused && !goal.cancelled) const Text('Paused'),
            if (goal.cancelled) const Text('Cancelled'),
            const SizedBox(height: 12),
            LinearProgressIndicator(
              value: goal.progress,
              semanticsLabel: 'Preparation progress',
            ),
            Text(
              '${goal.done.length} of ${goal.tasks.length} preparation tasks',
            ),
            if (goal.milestone) const Text('Preparation milestone reached'),
            for (final (index, task) in goal.tasks.indexed)
              CheckboxListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(task),
                value: goal.done.contains(index),
                onChanged: goal.cancelled || goal.completed
                    ? null
                    : (_) => model.toggleTask(goal, index),
              ),
            if (!goal.cancelled)
              Wrap(
                spacing: 8,
                runSpacing: 4,
                children: [
                  if (!goal.completed) ...[
                    OutlinedButton(
                      onPressed: () => model.pause(goal),
                      child: Text(goal.paused ? 'Resume goal' : 'Pause goal'),
                    ),
                    OutlinedButton(
                      onPressed: goal.paused
                          ? null
                          : () => model.prioritize(goal),
                      child: const Text('Prioritize goal'),
                    ),
                    TextButton(
                      onPressed: () => _edit(context),
                      child: const Text('Edit goal'),
                    ),
                    TextButton(
                      onPressed: () async {
                        final title = await askText(
                          context,
                          'Add preparation task',
                          'Task',
                        );
                        if (title != null && context.mounted) {
                          model.addTask(goal, title);
                        }
                      },
                      child: const Text('Add task'),
                    ),
                    TextButton(
                      onPressed: () => _cancel(context),
                      child: const Text('Cancel goal'),
                    ),
                  ],
                  OutlinedButton(
                    onPressed: () => model.complete(goal),
                    child: Text(
                      goal.completed ? 'Reopen goal' : 'Mark goal complete',
                    ),
                  ),
                ],
              ),
            const SizedBox(height: 14),
            Text(
              'Real-world action',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            Text(goal.action ?? 'No action reported.'),
            OutlinedButton(
              onPressed: goal.cancelled ? null : () => _report(context, false),
              child: Text(
                goal.action == null
                    ? 'Report action'
                    : 'Correct reported action',
              ),
            ),
            if (goal.action != null) ...[
              Text(goal.outcome ?? 'Outcome feedback is optional.'),
              OutlinedButton(
                onPressed: goal.cancelled ? null : () => _report(context, true),
                child: Text(
                  goal.outcome == null
                      ? 'Give outcome feedback'
                      : 'Correct outcome feedback',
                ),
              ),
            ],
            TextButton(
              onPressed: () =>
                  Navigator.of(context).popUntil((route) => route.isFirst),
              child: const Text('Return Home'),
            ),
          ],
        ),
      ),
    ),
  );

  Future<void> _edit(BuildContext context) async {
    final name = await askText(
      context,
      'Edit goal',
      'Goal name',
      initial: goal.title,
    );
    if (name != null && context.mounted && !model.editGoal(goal, name)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Choose a different name for this goal.')),
      );
    }
  }

  Future<void> _cancel(BuildContext context) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Cancel this goal?'),
        content: const Text(
          'It will leave your active roadmap. Confirmed activity stays in Journey.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Keep goal'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Cancel goal'),
          ),
        ],
      ),
    );
    if (confirmed == true && context.mounted) model.cancel(goal);
  }

  Future<void> _report(BuildContext context, bool outcome) async {
    final text = await askText(
      context,
      outcome ? 'Outcome feedback' : 'Report real-world action',
      outcome ? 'How did it go?' : 'What did you do?',
    );
    if (text != null && context.mounted) {
      model.report(goal, text, outcome: outcome);
    }
  }
}
