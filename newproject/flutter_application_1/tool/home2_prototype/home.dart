import 'package:flutter/material.dart';

import 'model.dart';
import 'panels.dart';
import 'workspace.dart';

const _icons = [
  Icons.content_cut,
  Icons.checkroom_outlined,
  Icons.fact_check_outlined,
  Icons.event_outlined,
  Icons.spa_outlined,
  Icons.explore_outlined,
];
const _tabs = ['Home', 'Discover', 'AI Stylist', 'My Looks', 'Me'];
const _tabIcons = [
  Icons.home_outlined,
  Icons.explore_outlined,
  Icons.auto_awesome_outlined,
  Icons.bookmark_border,
  Icons.person_outline,
];

class HomePreview extends StatefulWidget {
  const HomePreview({super.key, this.model});
  final HomeModel? model;

  @override
  State<HomePreview> createState() => _HomePreviewState();
}

class _HomePreviewState extends State<HomePreview> {
  late final model = widget.model ?? HomeModel();
  final intention = TextEditingController();
  final scroll = ScrollController();

  @override
  void dispose() {
    intention.dispose();
    scroll.dispose();
    if (widget.model == null) model.dispose();
    super.dispose();
  }

  void open(
    Destination destination,
    Topic topic, {
    String? reference,
    String? goalId,
  }) {
    final handoff = model.open(
      destination,
      topic,
      reference: reference,
      goalId: goalId,
    );
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => PreviewDestination(model: model, handoff: handoff),
      ),
    );
  }

  void heroAction(HeroContent hero) {
    if (hero.goalId != null) {
      showGoal(context, model, model.goalFor(hero.goalId)!);
    } else {
      open(
        switch (hero.label) {
          'YOUR INTENTION' => Destination.stylist,
          'FROM YOUR WARDROBE' => Destination.looks,
          _ => Destination.discover,
        },
        hero.topic,
        reference: hero.reference,
      );
    }
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: model,
    builder: (context, _) {
      final theme = Theme.of(context);
      final hero = model.hero;
      return Scaffold(
        body: SafeArea(
          bottom: false,
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 640),
              child: ListView(
                controller: scroll,
                padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          'FANSIVIBE',
                          style: theme.textTheme.titleLarge,
                        ),
                      ),
                      IconButton(
                        tooltip: 'Notifications',
                        onPressed: () => showDialog<void>(
                          context: context,
                          builder: (context) => const AlertDialog(
                            title: Text('Notifications'),
                            content: Text('You’re all caught up.'),
                          ),
                        ),
                        icon: const Icon(Icons.notifications_none),
                      ),
                      IconButton(
                        tooltip: 'Profile',
                        onPressed: () => open(Destination.me, Topic.explore),
                        icon: const Icon(Icons.account_circle_outlined),
                      ),
                      PopupMenuButton<Scenario>(
                        tooltip: 'Developer scenarios',
                        icon: const Icon(Icons.science_outlined),
                        onSelected: (value) {
                          intention.clear();
                          model.load(value);
                          if (scroll.hasClients) scroll.jumpTo(0);
                        },
                        itemBuilder: (_) => Scenario.values
                            .map(
                              (item) => PopupMenuItem(
                                value: item,
                                child: Text(item.label),
                              ),
                            )
                            .toList(),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Text(
                    model.owner == 'guest'
                        ? 'Make it yours.'
                        : 'Welcome, ${model.owner}.',
                    style: theme.textTheme.headlineLarge,
                  ),
                  if (model.primaryGoal != null || model.todayCheckIns > 0)
                    TextButton(
                      key: const ValueKey('home-progress-indicator'),
                      onPressed: () => showWorkspace(context, model),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          if (model.primaryGoal case final goal?)
                            LinearProgressIndicator(
                              value: goal.progress,
                              semanticsLabel:
                                  '${goal.done.length} of ${goal.tasks.length} preparation tasks complete',
                            ),
                          Text(
                            model.todayCheckIns == 0
                                ? 'View your progress'
                                : '${model.todayCheckIns} routine check-ins today',
                          ),
                        ],
                      ),
                    ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: intention,
                    minLines: 1,
                    maxLines: 2,
                    textInputAction: TextInputAction.go,
                    onSubmitted: (_) => submitIntention(),
                    decoration: InputDecoration(
                      labelText: 'Your intention',
                      suffixIcon: IconButton(
                        tooltip: 'Send intention to AI Stylist',
                        onPressed: submitIntention,
                        icon: const Icon(Icons.arrow_forward),
                      ),
                    ),
                  ),
                  const SizedBox(height: 24),
                  _Hero(
                    hero: hero,
                    saved: model.saved.contains(hero.reference),
                    onOpen: () => heroAction(hero),
                    onSave: hero.reference == null
                        ? null
                        : () => model.toggleSaved(hero.topic, hero.reference!),
                    onDismiss: hero.label == 'RECENT EXPLORATION'
                        ? () => model.dismiss(hero.topic)
                        : null,
                  ),
                  const SizedBox(height: 24),
                  Text(
                    'Quick Assistance',
                    style: theme.textTheme.headlineSmall,
                  ),
                  const SizedBox(height: 8),
                  LayoutBuilder(
                    builder: (context, constraints) {
                      final columns =
                          constraints.maxWidth < 370 ||
                              MediaQuery.textScalerOf(context).scale(14) > 19
                          ? 2
                          : 3;
                      return Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: Topic.values.map((topic) {
                          final active = topic == model.focusedTopic;
                          return SizedBox(
                            width:
                                (constraints.maxWidth - 8 * (columns - 1)) /
                                columns,
                            child: OutlinedButton(
                              style: active
                                  ? OutlinedButton.styleFrom(
                                      backgroundColor:
                                          theme.colorScheme.primaryContainer,
                                    )
                                  : null,
                              onPressed: () => open(
                                topic == Topic.hair || topic == Topic.explore
                                    ? Destination.discover
                                    : Destination.stylist,
                                topic,
                              ),
                              child: Padding(
                                padding: const EdgeInsets.symmetric(
                                  vertical: 10,
                                ),
                                child: Column(
                                  children: [
                                    Icon(_icons[topic.index]),
                                    const SizedBox(height: 4),
                                    Text(
                                      topic.label,
                                      textAlign: TextAlign.center,
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          );
                        }).toList(),
                      );
                    },
                  ),
                  const SizedBox(height: 24),
                  Text(
                    'Personal Style Space',
                    style: theme.textTheme.headlineSmall,
                  ),
                  _ResourceSpace(
                    model: model,
                    onOpen: () => open(Destination.looks, Topic.explore),
                  ),
                  const SizedBox(height: 18),
                  Text('Style Progress', style: theme.textTheme.headlineSmall),
                  _AdaptiveValue(model: model),
                ],
              ),
            ),
          ),
        ),
        bottomNavigationBar: SafeArea(
          top: false,
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: List.generate(
              _tabs.length,
              (index) => Expanded(
                child: Semantics(
                  selected: index == 0,
                  button: true,
                  child: InkWell(
                    onTap: index == 0
                        ? () => scroll.hasClients ? scroll.jumpTo(0) : null
                        : () => open(
                            Destination.values[index - 1],
                            model.focusedTopic ?? Topic.explore,
                          ),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 8),
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(_tabIcons[index]),
                          Text(
                            _tabs[index],
                            textAlign: TextAlign.center,
                            style: theme.textTheme.labelSmall,
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      );
    },
  );

  void submitIntention() {
    if (intention.text.trim().isEmpty) return;
    model.setIntention(intention.text);
    FocusScope.of(context).unfocus();
    open(Destination.stylist, model.explicitTopic ?? Topic.explore);
  }
}

class _Hero extends StatelessWidget {
  const _Hero({
    required this.hero,
    required this.saved,
    required this.onOpen,
    required this.onSave,
    required this.onDismiss,
  });
  final HeroContent hero;
  final bool saved;
  final VoidCallback onOpen;
  final VoidCallback? onSave;
  final VoidCallback? onDismiss;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      margin: EdgeInsets.zero,
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Stack(
            children: [
              AspectRatio(
                aspectRatio: 1.62,
                child: Image.asset(
                  'assets/images/${hero.topic.image}',
                  fit: BoxFit.cover,
                  alignment: const Alignment(0, -0.25),
                  semanticLabel:
                      'Editorial illustration for ${hero.topic.label}',
                  errorBuilder: (_, _, _) =>
                      ColoredBox(color: theme.colorScheme.surfaceContainerHigh),
                ),
              ),
              if (onSave != null)
                Positioned(
                  right: 10,
                  top: 10,
                  child: Material(
                    color: theme.colorScheme.surface,
                    shape: const CircleBorder(),
                    child: IconButton(
                      tooltip: saved ? 'Remove saved hero' : 'Save hero',
                      isSelected: saved,
                      onPressed: onSave,
                      icon: const Icon(Icons.bookmark_border),
                      selectedIcon: const Icon(Icons.bookmark),
                    ),
                  ),
                ),
            ],
          ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(hero.label, style: theme.textTheme.labelMedium),
                const SizedBox(height: 5),
                Text(hero.title, style: theme.textTheme.headlineMedium),
                const SizedBox(height: 6),
                Text(hero.description),
                if (hero.reason case final reason?)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(reason, style: theme.textTheme.bodySmall),
                  ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 8,
                  runSpacing: 4,
                  children: [
                    FilledButton(onPressed: onOpen, child: Text(hero.cta)),
                    if (onDismiss != null)
                      TextButton(
                        onPressed: onDismiss,
                        child: const Text('Less like this'),
                      ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _ResourceSpace extends StatelessWidget {
  const _ResourceSpace({required this.model, required this.onOpen});
  final HomeModel model;
  final VoidCallback onOpen;

  @override
  Widget build(BuildContext context) => Card(
    margin: const EdgeInsets.only(top: 8),
    child: Padding(
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (model.resources == LoadState.loading)
            const LinearProgressIndicator(
              semanticsLabel: 'Loading personal resources',
            )
          else if (model.resources == LoadState.unavailable)
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Personal resources are temporarily unavailable.'),
                TextButton(
                  onPressed: () => model.refreshResources(),
                  child: const Text('Retry'),
                ),
              ],
            )
          else
            Wrap(
              spacing: 8,
              runSpacing: 4,
              children: [
                ActionChip(
                  label: Text('Saved Looks · ${model.saved.length}'),
                  onPressed: onOpen,
                ),
                ActionChip(
                  label: Text('Wardrobe · ${model.wardrobe.length}'),
                  onPressed: onOpen,
                ),
                ActionChip(
                  label: Text('History · ${model.history.length}'),
                  onPressed: onOpen,
                ),
              ],
            ),
          TextButton(onPressed: onOpen, child: const Text('View All')),
        ],
      ),
    ),
  );
}

class _AdaptiveValue extends StatelessWidget {
  const _AdaptiveValue({required this.model});
  final HomeModel model;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Card(
        child: ListTile(
          title: const Text('Open Style Progress'),
          subtitle: Text(
            model.goals.isEmpty
                ? 'Set a goal or plan a routine.'
                : '${model.weeklyReview().unresolved} open goals · ${model.todayCheckIns} check-ins today',
          ),
          trailing: const Icon(Icons.chevron_right),
          onTap: () => showWorkspace(context, model),
        ),
      ),
      if (model.needsUpkeep)
        Card(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  model.upkeep == null
                      ? 'How much styling time works for you?'
                      : 'Does your usual styling routine still work for you?',
                ),
                Wrap(
                  spacing: 8,
                  children: [
                    TextButton(
                      onPressed: () => model.answerUpkeep('Low upkeep'),
                      child: const Text('Keep it simple'),
                    ),
                    TextButton(
                      onPressed: () => model.answerUpkeep('Open to styling'),
                      child: const Text('Open to styling'),
                    ),
                    TextButton(
                      onPressed: model.skipUpkeep,
                      child: const Text('Skip'),
                    ),
                    TextButton(
                      onPressed: () => model.skipUpkeep(dismiss: true),
                      child: const Text('Dismiss'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        )
      else if (model.focusedTopic == Topic.hair && model.upkeep != null)
        const Padding(
          padding: EdgeInsets.symmetric(vertical: 10),
          child: Text(
            'Before a cut, compare front length and fringe shape. Those details can change the upkeep.',
          ),
        ),
      OutlinedButton(
        onPressed: () => createRoadmapGoal(context, model),
        child: const Text('New goal'),
      ),
    ],
  );
}
