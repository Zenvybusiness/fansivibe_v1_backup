import 'dart:async';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../shared/components/fansi_editorial.dart';
import '../../../shared/utils/guest_mode.dart';
import '../../../shared/theme/fansivibe_radius.dart';
import '../domain/home_experience.dart';
import 'home_experience_controller.dart';
import 'home_daily_controller.dart';
import 'widgets/home_daily_value.dart';
import 'widgets/daily_planning_actions.dart';
import '../../../app/router/route_names.dart';

typedef HomeNavigate =
    FutureOr<void> Function(BuildContext context, HomeAction action);

class HomeFoundationScreen extends StatefulWidget {
  const HomeFoundationScreen({
    super.key,
    required this.repository,
    required this.currentCustomer,
    required this.sessionChanges,
    required this.navigate,
    this.dailySources,
    this.contextPort,
    this.knowledgePort,
    this.behaviouralPort,
    this.progressPort,
    this.challengesPort,
    this.loadWardrobeOptions,
    this.now = DateTime.now,
  });

  final HomeExperienceRepository repository;
  final HomeCustomer Function() currentCustomer;
  final Listenable sessionChanges;
  final HomeNavigate navigate;
  final HomeDailySources? dailySources;
  final HomeContextPort? contextPort;
  final HomeKnowledgePort? knowledgePort;
  final HomeBehaviouralEvidencePort? behaviouralPort;
  final HomeStyleProgressPort? progressPort;
  final HomeChallengesAndOutcomesPort? challengesPort;
  final Future<List<({String id, String label})>> Function()?
  loadWardrobeOptions;
  final DateTime Function() now;

  @override
  State<HomeFoundationScreen> createState() => _HomeFoundationScreenState();
}

class _HomeFoundationScreenState extends State<HomeFoundationScreen> {
  late final HomeExperienceController _controller;
  final _input = TextEditingController();
  GoRouterDelegate? _location;
  bool _wasHome = true;
  late int _epoch;
  HomeDailyController? _daily;
  Future<void> _refresh() async {
    await Future.wait([
      _controller.refresh(),
      if (_daily != null) _daily!.refresh(),
    ]);
  }

  void _ownerChanged() {
    if (_daily?.saving == true) _daily?.clear();
    _daily?.refresh();
  }

  @override
  void initState() {
    super.initState();
    _epoch = widget.currentCustomer().epoch;
    _controller = HomeExperienceController(
      repository: widget.repository,
      currentCustomer: widget.currentCustomer,
      sessionChanges: widget.sessionChanges,
      contextPort: widget.contextPort,
      knowledgePort: widget.knowledgePort,
      behaviouralPort: widget.behaviouralPort,
      progressPort: widget.progressPort,
      challengesPort: widget.challengesPort,
      loadWardrobeOptions: widget.loadWardrobeOptions,
      now: widget.now,
    )..addListener(_clearOldDraft);
    if (widget.dailySources case final sources?) {
      _daily = HomeDailyController(sources, widget.currentCustomer);
      widget.sessionChanges.addListener(_ownerChanged);
    }
    _refresh();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final location = GoRouter.maybeOf(context)?.routerDelegate;
    if (_location == location) return;
    _location?.removeListener(_locationChanged);
    _location = location;
    _wasHome = location?.currentConfiguration.last.matchedLocation == '/home';
    location?.addListener(_locationChanged);
  }

  void _locationChanged() {
    final isHome =
        _location?.currentConfiguration.last.matchedLocation == '/home';
    if (isHome && !_wasHome) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted && _wasHome) _refresh();
      });
    }
    _wasHome = isHome;
  }

  void _clearOldDraft() {
    final epoch = _controller.experience.customer.epoch;
    if (epoch == _epoch) return;
    _epoch = epoch;
    _input.clear();
  }

  @override
  void dispose() {
    _location?.removeListener(_locationChanged);
    widget.sessionChanges.removeListener(_ownerChanged);
    _daily?.dispose();
    _controller.removeListener(_clearOldDraft);
    _controller.dispose();
    _input.dispose();
    super.dispose();
  }

  Future<void> _open(HomeAction action) async {
    if (!action.enabled) return;
    if (action.destination == HomeDestination.progress) {
      await Navigator.of(context).push<void>(
        MaterialPageRoute(
          builder: (_) => HomeProgressWorkspace(
            controller: _controller,
            onOpenDestination: (dest) => widget.navigate(context, dest),
          ),
        ),
      );
      if (mounted) await _controller.refresh();
      return;
    }
    await widget.navigate(context, action);
    if (mounted && _location == null) await _refresh();
  }

  bool _opening = false;

  Future<void> _assist(StylistTask task, {HomeAction? guided}) async {
    if (_opening) return;
    _opening = true;
    try {
      final model = _controller.experience;
      final owner = model.customer;
      final text = _input.text;
      if (task == StylistTask.ask && text.trim().isEmpty) {
        await _open(const HomeAction(HomeDestination.stylist));
        return;
      }
      if (!owner.authenticated) {
        if (guided != null) {
          await _open(guided);
        } else {
          promptGuestSignIn(context, action: 'Sign in to ask your Stylist.');
        }
        return;
      }
      String? occasion;
      if (task == StylistTask.wardrobe) {
        final availability = model.resources[HomeSource.wardrobe]?.availability;
        if (availability == HomeAvailability.empty) {
          await context.pushNamed(RouteNames.wardrobeAddItem);
          return;
        }
        if (availability != HomeAvailability.ready) {
          await _open(const HomeAction(HomeDestination.wardrobe));
          return;
        }
        occasion = model.context?.taskLocalOccasion;
        if (!HomeSufficiencyEvaluator.occasions.contains(occasion)) {
          occasion = 'today';
        }
      } else if (guided != null) {
        final mode = const HomeSufficiencyEvaluator().quickMode(
          model,
          task == StylistTask.hair
              ? HomeTaskDomain.hair
              : HomeTaskDomain.outfitCreation,
        );
        if (mode == QuickMode.guided) {
          await _open(guided);
          return;
        }
        if (mode == QuickMode.unavailable) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: const Text(
                'Stylist cannot verify all your outfit constraints. Review preferences before choosing a look.',
              ),
              action: SnackBarAction(
                label: 'Review',
                onPressed: () {
                  if (mounted &&
                      widget.currentCustomer().epoch == owner.epoch) {
                    context.pushNamed(RouteNames.profilePreferences);
                  }
                },
              ),
            ),
          );
          return;
        }
        if (mode == QuickMode.faceIdeas) {
          final proceed = await showDialog<bool>(
            context: context,
            builder: (c) => AlertDialog(
              title: const Text('Use face shape for ideas?'),
              content: const Text(
                'Stylist can suggest shapes. Hair length, density and upkeep still need checking.',
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.pop(c, false),
                  child: const Text('Guided workflow'),
                ),
                FilledButton(
                  onPressed: () => Navigator.pop(c, true),
                  child: const Text('Ask Stylist'),
                ),
              ],
            ),
          );
          if (!mounted ||
              widget.currentCustomer().epoch != owner.epoch ||
              proceed == null) {
            return;
          }
          if (!proceed) {
            await _open(guided);
            return;
          }
        }
        if (task == StylistTask.outfit) {
          occasion = model.context?.taskLocalOccasion;
          if (mode == QuickMode.occasion) {
            occasion = await showModalBottomSheet<String>(
              context: context,
              useSafeArea: true,
              builder: (c) => SafeArea(
                child: ListView(
                  shrinkWrap: true,
                  children: [
                    const ListTile(
                      title: Text(
                        'Which occasion should Stylist dress you for?',
                      ),
                    ),
                    for (final value in HomeSufficiencyEvaluator.occasions)
                      ListTile(
                        title: Text(
                          value[0].toUpperCase() + value.substring(1),
                        ),
                        onTap: () => Navigator.pop(c, value),
                      ),
                  ],
                ),
              ),
            );
            if (occasion == null) return;
            if (!mounted || widget.currentCustomer().epoch != owner.epoch) {
              return;
            }
            _controller.setTaskLocalOccasion(occasion);
          }
        }
      }
      if (!mounted || widget.currentCustomer().epoch != owner.epoch) return;
      final message = switch (task) {
        StylistTask.ask => text,
        StylistTask.hair => 'Suggest hairstyle ideas using my face shape.',
        StylistTask.outfit =>
          'Build an outfit for $occasion using my style preferences.',
        StylistTask.wardrobe =>
          'Build an outfit for $occasion using only my wardrobe.',
      };
      if (task == StylistTask.ask) {
        _controller.recordSubmittedIntention(message);
      }
      await _open(
        HomeAction(
          HomeDestination.stylist,
          request: StylistRequest(
            task,
            message,
            owner.epoch,
            occasion: occasion,
            sequence: task == StylistTask.ask
                ? _controller.nextIntentionSequence()
                : null,
            onOutcome: task == StylistTask.ask
                ? _controller.applyStylistOutcome
                : null,
          ),
        ),
      );
      if (task == StylistTask.ask &&
          mounted &&
          widget.currentCustomer().epoch == owner.epoch) {
        _input.clear();
        _controller.updateIntentionDraft('');
      }
    } finally {
      _opening = false;
    }
  }

  void _quick(HomeAction action) {
    if (action.destination == HomeDestination.hairstyle) {
      _assist(StylistTask.hair, guided: action);
    } else if (action.destination == HomeDestination.outfit) {
      _assist(StylistTask.outfit, guided: action);
    } else {
      _open(action);
    }
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: Listenable.merge([_controller, _daily]),
    builder: (context, _) {
      final theme = Theme.of(context);
      final daily = _daily;
      final model = _controller.compose(
        dailyEligible: (context) => daily?.eligible(context) != null,
      );
      final dailyPrimary = model.dailyPrimary;
      final event = model.context?.upcomingOccasions.firstOrNull;
      final wardrobe = model.resources[HomeSource.wardrobe]?.availability;
      final name = model.customer.authenticated ? model.customer.name : null;
      return Scaffold(
        body: SafeArea(
          bottom: false,
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 640),
              child: RefreshIndicator(
                onRefresh: _refresh,
                child: ListView(
                  physics: const AlwaysScrollableScrollPhysics(),
                  padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
                  children: [
                    FansiBrandHeader(
                      actions: [
                        IconButton(
                          tooltip: 'Profile',
                          onPressed: () =>
                              _open(const HomeAction(HomeDestination.profile)),
                          icon: const Icon(Icons.account_circle_outlined),
                        ),
                      ],
                    ),
                    const SizedBox(height: 16),
                    Text(
                      name == null || name.isEmpty
                          ? 'Make it yours.'
                          : 'Welcome, $name.',
                      style: theme.textTheme.headlineLarge,
                    ),
                    if (model.progress.availability == HomeAvailability.ready)
                      TextButton(
                        onPressed: () =>
                            _open(const HomeAction(HomeDestination.progress)),
                        child: const Text('View your progress'),
                      ),
                    const SizedBox(height: 12),
                    if (model.contextTags.any(
                      (tag) => !tag.contains(model.hero.title),
                    )) ...[
                      Wrap(
                        spacing: 6,
                        runSpacing: 6,
                        children: [
                          for (final tag in model.contextTags.where(
                            (tag) => !tag.contains(model.hero.title),
                          ))
                            Chip(
                              visualDensity: VisualDensity.compact,
                              label: Text(tag),
                            ),
                        ],
                      ),
                      const SizedBox(height: 10),
                    ],
                    TextField(
                      key: const ValueKey('home-intention'),
                      controller: _input,
                      minLines: 1,
                      maxLines: 2,
                      textInputAction: TextInputAction.send,
                      onChanged: _controller.updateIntentionDraft,
                      onSubmitted: (_) => _assist(StylistTask.ask),
                      decoration: InputDecoration(
                        labelText: 'Your intention',
                        hintText: 'Ask Stylist',
                        floatingLabelBehavior: FloatingLabelBehavior.always,
                        suffixIcon: ValueListenableBuilder<TextEditingValue>(
                          valueListenable: _input,
                          builder: (context, value, _) => IconButton(
                            tooltip: value.text.trim().isEmpty
                                ? 'Open AI Stylist'
                                : 'Send to AI Stylist',
                            onPressed: () => _assist(StylistTask.ask),
                            icon: const Icon(Icons.send_rounded),
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 24),
                    if (!dailyPrimary)
                      _EditorialHero(
                        hero: model.hero,
                        open: () => _open(model.hero.action),
                      ),
                    if (model.hero.reason?.scope == 'emerging_interest' &&
                        !dailyPrimary &&
                        model.hero.referenceId != null)
                      TextButton(
                        onPressed: () => _controller.dismissOpportunity(
                          'interest_${model.hero.referenceId}',
                          subjectId: model.hero.referenceId,
                          domain: model.emergingInterests
                              .where(
                                (i) => i.subjectId == model.hero.referenceId,
                              )
                              .firstOrNull
                              ?.domain,
                        ),
                        child: const Text('Not interested'),
                      ),
                    if (daily != null && model.customer.authenticated) ...[
                      DailyValue(
                        daily: daily,
                        model: model,
                        retry: _refresh,
                        onChanged: () =>
                            _controller.retry(HomeSource.savedLooks),
                      ),
                      if (event != null && model.hero.action.event == null)
                        FansiActionRow(
                          icon: Icons.event_outlined,
                          title: event.title,
                          subtitle:
                              'Plan my look · ${event.displayDate ?? event.eventDate}',
                          onTap: () => _open(
                            HomeAction(
                              HomeDestination.outfit,
                              event: event,
                              epoch: model.customer.epoch,
                            ),
                          ),
                        ),
                      if (model.context?.eventsAvailability ==
                          HomeDependencyAvailability.unavailable)
                        TextButton(
                          onPressed: _refresh,
                          child: const Text('Occasions unavailable. Retry'),
                        ),
                      if (model.context?.eventsPartialCoverage == true)
                        const Text('Showing available occasions only.'),
                      if (model.context?.eventsAvailability ==
                              HomeDependencyAvailability.empty &&
                          model.context?.eventsPartialCoverage == false)
                        Align(
                          alignment: Alignment.centerLeft,
                          child: TextButton.icon(
                            onPressed: () =>
                                context.pushNamed(RouteNames.eventAdd),
                            icon: const Icon(Icons.event_available_outlined),
                            label: const Text('Create an Event'),
                          ),
                        ),
                    ],
                    const SizedBox(height: 24),
                    Text(
                      'Quick Assistance',
                      style: theme.textTheme.headlineSmall,
                    ),
                    const SizedBox(height: 8),
                    _Assistance(
                      actions: model.assistance,
                      open: _quick,
                      model: model,
                    ),
                    const SizedBox(height: 8),
                    FansiActionRow(
                      icon: Icons.checkroom_outlined,
                      title: 'Build with Your Wardrobe',
                      subtitle: wardrobe == HomeAvailability.empty
                          ? 'Add your first garment to start.'
                          : 'Create outfits using pieces you already own.',
                      onTap: () => _assist(StylistTask.wardrobe),
                    ),
                    if (daily != null)
                      const DailyPlanningActions(showScan: false),
                    const SizedBox(height: 24),
                    Text(
                      'Personal Style Space',
                      style: theme.textTheme.headlineSmall,
                    ),
                    Card(
                      margin: const EdgeInsets.only(top: 8),
                      child: Column(
                        children: [
                          for (final (source, destination) in const [
                            (HomeSource.savedLooks, HomeDestination.savedLooks),
                            (HomeSource.wardrobe, HomeDestination.wardrobe),
                            (HomeSource.history, HomeDestination.history),
                          ])
                            _ResourceRow(
                              destination: destination,
                              summary: model.resources[source]!,
                              authenticated: model.customer.authenticated,
                              open: () => _open(HomeAction(destination)),
                              retry: () => _controller.retry(source),
                            ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 20),
                    if (daily != null) ...[
                      if (model.customer.authenticated &&
                          wardrobe == HomeAvailability.empty)
                        TextButton(
                          onPressed: () =>
                              context.pushNamed(RouteNames.wardrobeAddItem),
                          child: const Text('Add your first garment'),
                        ),
                      if (wardrobe == HomeAvailability.ready)
                        FansiActionRow(
                          icon: Icons.checkroom_outlined,
                          title: 'Build with your wardrobe',
                          subtitle:
                              daily.insight ?? 'Choose pieces you already own',
                          onTap: () => _assist(StylistTask.wardrobe),
                        ),
                      if (!model.customer.authenticated)
                        TextButton(
                          onPressed: () => context.goNamed(RouteNames.wardrobe),
                          child: const Text('Open wardrobe'),
                        ),
                      HomeInspiration(
                        daily: daily,
                        open: () =>
                            _open(const HomeAction(HomeDestination.discover)),
                      ),
                      const SizedBox(height: 16),
                    ],
                    if (model.activeQuestion case final question?) ...[
                      _ContextualQuestionCard(
                        question: question,
                        saving: _controller.isSavingQuestion,
                        errorText: model.questionError,
                        onSelect: (value) =>
                            _controller.answerQuestion(question, value),
                        onDismiss: () =>
                            _controller.dismissQuestion(question.id),
                        onClearTaskLocal:
                            question.isTaskLocal &&
                                question.answeredValue != null
                            ? _controller.clearTaskLocalOccasion
                            : null,
                      ),
                      const SizedBox(height: 16),
                    ],
                    if (model.insights.isNotEmpty) ...[
                      Text(
                        'Style Insights',
                        style: theme.textTheme.headlineSmall,
                      ),
                      const SizedBox(height: 8),
                      for (final insight in model.insights)
                        Card(
                          margin: const EdgeInsets.only(bottom: 8),
                          child: Padding(
                            padding: const EdgeInsets.all(14),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  insight.claimScope.label,
                                  style: theme.textTheme.labelSmall,
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  insight.title,
                                  style: theme.textTheme.titleMedium,
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  insight.body,
                                  style: theme.textTheme.bodyMedium,
                                ),
                                if (insight.destination != null &&
                                    insight.ctaLabel != null) ...[
                                  const SizedBox(height: 8),
                                  TextButton(
                                    onPressed: () =>
                                        _open(HomeAction(insight.destination!)),
                                    child: Text(insight.ctaLabel!),
                                  ),
                                ],
                              ],
                            ),
                          ),
                        ),
                      const SizedBox(height: 12),
                    ],
                    if (model.knowledgeAvailability ==
                        HomeDependencyAvailability.unavailable) ...[
                      Card(
                        margin: const EdgeInsets.only(bottom: 12),
                        child: ListTile(
                          title: const Text('Fashion knowledge unavailable'),
                          subtitle: const Text(
                            'General inspiration remains available while knowledge reconnects.',
                          ),
                          trailing: TextButton(
                            onPressed: _controller.retryKnowledge,
                            child: const Text('Retry'),
                          ),
                        ),
                      ),
                    ],
                    Text(
                      'Style Progress',
                      style: theme.textTheme.headlineSmall,
                    ),
                    Card(
                      margin: const EdgeInsets.only(top: 8),
                      child: ListTile(
                        title: Text(
                          _controller.unifiedProgress != null
                              ? _controller.adaptiveProgressSummary.headline
                              : model.adaptive.first.destination.label,
                        ),
                        subtitle: Text(
                          _controller.unifiedProgress != null
                              ? _controller.adaptiveProgressSummary.detail
                              : _homeProgressSummaryText(
                                  model.progress,
                                  _controller.styleProgress,
                                  _controller.styleRoutines,
                                  _controller.styleChallenges,
                                  _controller.styleActions,
                                ),
                        ),
                        trailing: const Icon(Icons.chevron_right),
                        onTap: () => _open(model.adaptive.first),
                      ),
                    ),
                    if (daily != null && model.customer.authenticated)
                      HomeActivity(daily: daily),
                    if (daily == null)
                      for (final action in model.adaptive.skip(1))
                        Card(
                          margin: const EdgeInsets.only(top: 8),
                          child: ListTile(
                            title: Text(action.destination.label),
                            trailing: const Icon(Icons.chevron_right),
                            onTap: () => _open(action),
                          ),
                        ),
                  ],
                ),
              ),
            ),
          ),
        ),
      );
    },
  );
}

class _EditorialHero extends StatelessWidget {
  const _EditorialHero({required this.hero, required this.open});
  final HomeHero hero;
  final VoidCallback open;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      margin: EdgeInsets.zero,
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          AspectRatio(
            aspectRatio: 1.62,
            child: Image.asset(
              hero.imageAsset,
              fit: BoxFit.cover,
              excludeFromSemantics: true,
              errorBuilder: (_, _, _) =>
                  ColoredBox(color: theme.colorScheme.surfaceContainerHigh),
            ),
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
                if (hero.reason case final reason?
                    when hero.action.event == null)
                  Text(reason.label, style: theme.textTheme.bodySmall),
                const SizedBox(height: 10),
                FilledButton(
                  onPressed: hero.action.enabled ? open : null,
                  child: Text(hero.ctaLabel),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _Assistance extends StatelessWidget {
  const _Assistance({
    required this.actions,
    required this.open,
    required this.model,
  });
  final HomeExperience model;
  final List<HomeAction> actions;
  final ValueChanged<HomeAction> open;

  static const icons = {
    HomeDestination.hairstyle: Icons.content_cut,
    HomeDestination.outfit: Icons.checkroom_outlined,
    HomeDestination.lookCheck: Icons.fact_check_outlined,
    HomeDestination.occasion: Icons.event_outlined,
    HomeDestination.grooming: Icons.spa_outlined,
    HomeDestination.discover: Icons.explore_outlined,
  };

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, limits) {
      final columns =
          limits.maxWidth >= 370 &&
              MediaQuery.textScalerOf(context).scale(14) <= 19
          ? 3
          : 2;
      return Wrap(
        spacing: 8,
        runSpacing: 8,
        children: [
          for (final action in actions)
            SizedBox(
              width: (limits.maxWidth - 8 * (columns - 1)) / columns,
              child: OutlinedButton(
                style: OutlinedButton.styleFrom(
                  side: action.emphasized
                      ? BorderSide(
                          color: Theme.of(context).colorScheme.primary,
                          width: 1.5,
                        )
                      : null,
                  shape: RoundedRectangleBorder(
                    borderRadius: FansivibeRadius.smdBorder,
                  ),
                ),
                onPressed: action.enabled ? () => open(action) : null,
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: 10),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(icons[action.destination]),
                      const SizedBox(height: 4),
                      Text(switch (action.destination) {
                        HomeDestination.outfit => 'Build an Outfit',
                        HomeDestination.lookCheck => 'Scan My Outfit',
                        HomeDestination.occasion => 'Style an Event',
                        _ => action.destination.label,
                      }, textAlign: TextAlign.center),
                      if ((action.destination == HomeDestination.hairstyle ||
                              action.destination == HomeDestination.outfit) &&
                          const HomeSufficiencyEvaluator().quickMode(
                                model,
                                action.destination == HomeDestination.hairstyle
                                    ? HomeTaskDomain.hair
                                    : HomeTaskDomain.outfitCreation,
                              ) ==
                              QuickMode.direct)
                        Text(
                          'Ask Stylist',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                    ],
                  ),
                ),
              ),
            ),
        ],
      );
    },
  );
}

class _ResourceRow extends StatelessWidget {
  const _ResourceRow({
    required this.destination,
    required this.summary,
    required this.authenticated,
    required this.open,
    required this.retry,
  });
  final HomeDestination destination;
  final HomeSummary summary;
  final bool authenticated;
  final VoidCallback open;
  final VoidCallback retry;

  @override
  Widget build(BuildContext context) {
    final description = !authenticated
        ? 'Sign in to view account records.'
        : switch (summary.availability) {
            HomeAvailability.loading => 'Loading…',
            HomeAvailability.empty => 'No items yet',
            HomeAvailability.unavailable => 'Summary unavailable',
            HomeAvailability.ready =>
              summary.count == null
                  ? 'Items available'
                  : '${summary.count} saved',
          };
    return ListTile(
      title: Text(destination.label),
      subtitle: Text(description),
      onTap: authenticated ? open : null,
      trailing: summary.retryable
          ? IconButton(
              tooltip: 'Retry ${destination.label}',
              onPressed: retry,
              icon: const Icon(Icons.refresh),
            )
          : authenticated
          ? const Icon(Icons.chevron_right)
          : null,
    );
  }
}

String _progressText(HomeSummary progress) => switch (progress.availability) {
  HomeAvailability.loading => 'Loading progress…',
  HomeAvailability.empty => 'No progress recorded yet.',
  HomeAvailability.unavailable => 'Progress records are unavailable.',
  HomeAvailability.ready => 'Progress records available.',
};

class HomeProgressWorkspace extends StatefulWidget {
  const HomeProgressWorkspace({
    super.key,
    required this.controller,
    this.onOpenDestination,
    this.initialSection = 0,
  });
  final HomeExperienceController controller;
  final FutureOr<void> Function(HomeAction action)? onOpenDestination;
  final int initialSection;

  @override
  State<HomeProgressWorkspace> createState() => _HomeProgressWorkspaceState();
}

class _HomeProgressWorkspaceState extends State<HomeProgressWorkspace> {
  static const _sections = ['Overview', 'Goals', 'Habits', 'Journey'];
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

  late int _selection = widget.initialSection.clamp(0, 3);

  String _formatIsoDate(DateTime dt) {
    final y = dt.year.toString().padLeft(4, '0');
    final m = dt.month.toString().padLeft(2, '0');
    final d = dt.day.toString().padLeft(2, '0');
    return '$y-$m-$d';
  }

  Future<void> _openDestination(
    String destination, {
    String? editableDraft,
  }) async {
    switch (destination) {
      case 'style_progress_goals':
      case 'goals':
        setState(() => _selection = 1);
      case 'style_progress_habits':
      case 'habits':
        setState(() => _selection = 2);
      case 'style_progress_journey':
      case 'journey':
        setState(() => _selection = 3);
      case 'stylist':
        final nav = widget.onOpenDestination;
        if (nav == null) return;
        final epoch = widget.controller.experience.customer.epoch;
        final draft = editableDraft?.trim();
        await nav(
          HomeAction(
            HomeDestination.stylist,
            epoch: epoch,
            handoff: (draft != null && draft.isNotEmpty)
                ? HomeStylistHandoff(intention: draft, authEpoch: epoch)
                : null,
          ),
        );
      case 'discover':
        await widget.onOpenDestination?.call(
          const HomeAction(HomeDestination.discover),
        );
      case 'wardrobe':
        await widget.onOpenDestination?.call(
          const HomeAction(HomeDestination.wardrobe),
        );
      case 'profile':
        await widget.onOpenDestination?.call(
          const HomeAction(HomeDestination.profile),
        );
      default:
        setState(() => _selection = 1);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Style Progress'),
      actions: [
        if (widget.controller.progressPort != null)
          IconButton(
            tooltip: 'Refresh progress',
            onPressed: () => widget.controller.retry(HomeSource.progress),
            icon: const Icon(Icons.refresh),
          ),
      ],
    ),
    body: SafeArea(
      child: ListenableBuilder(
        listenable: widget.controller,
        builder: (context, _) {
          final progress = widget.controller.experience.progress;
          final snapshot = widget.controller.styleProgress;
          final mutating = widget.controller.isMutatingProgress;
          final mutationError = widget.controller.progressMutationError;
          final mutationSuccess = widget.controller.progressMutationSuccess;

          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(20, 16, 20, 8),
                child: Wrap(
                  spacing: 8,
                  runSpacing: 6,
                  children: [
                    for (final (index, section) in _sections.indexed)
                      ChoiceChip(
                        label: Text(section),
                        selected: index == _selection,
                        onSelected: (_) => setState(() => _selection = index),
                      ),
                  ],
                ),
              ),
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(20, 8, 20, 20),
                  children: [
                    Text(
                      _sections[_selection],
                      semanticsLabel: '${_sections[_selection]} status',
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                    const SizedBox(height: 8),
                    if (mutationError != null) ...[
                      Card(
                        color: Theme.of(context).colorScheme.errorContainer,
                        child: Padding(
                          padding: const EdgeInsets.all(12),
                          child: Row(
                            children: [
                              Expanded(child: Text(mutationError)),
                              TextButton(
                                onPressed: () => widget.controller.retry(
                                  HomeSource.progress,
                                ),
                                child: const Text('Refresh'),
                              ),
                            ],
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                    ] else if (mutationSuccess != null) ...[
                      Card(
                        child: Padding(
                          padding: const EdgeInsets.all(12),
                          child: Text(mutationSuccess),
                        ),
                      ),
                      const SizedBox(height: 12),
                    ],
                    ...switch (_selection) {
                      0 => _buildOverview(context, progress, snapshot),
                      1 => _buildGoals(context, progress, snapshot, mutating),
                      2 => _buildHabits(
                        context,
                        widget.controller.styleRoutines,
                        widget.controller.isMutatingRoutine,
                      ),
                      _ => _buildJourney(
                        context,
                        widget.controller.styleJourney,
                      ),
                    },
                  ],
                ),
              ),
            ],
          );
        },
      ),
    ),
  );

  List<Widget> _buildOverview(
    BuildContext context,
    HomeSummary progress,
    HomeStyleProgressSnapshot? snapshot,
  ) {
    if (widget.controller.progressPort == null) {
      return [
        Text(_progressText(progress)),
        if (progress.retryable)
          TextButton(
            onPressed: () => widget.controller.retry(HomeSource.progress),
            child: const Text('Retry'),
          ),
      ];
    }
    if (progress.availability == HomeAvailability.loading) {
      return const [Text('Loading style progress…')];
    }
    if (snapshot == null ||
        snapshot.availability == HomeDependencyAvailability.unavailable) {
      return [
        Text(_progressText(progress)),
        if (progress.retryable)
          TextButton(
            onPressed: () => widget.controller.retry(HomeSource.progress),
            child: const Text('Retry'),
          ),
      ];
    }
    if (snapshot.availability == HomeDependencyAvailability.unauthorized) {
      return const [
        Text('Sign in to view your saved style goals and preparation.'),
      ];
    }
    final activeGoals = snapshot.goals.where((g) => g.isActive).toList();
    final totalTasks = snapshot.goals.fold<int>(
      0,
      (sum, g) => sum + g.preparationProgress.totalActiveTasks,
    );
    final doneTasks = snapshot.goals.fold<int>(
      0,
      (sum, g) => sum + g.preparationProgress.completedTasks,
    );
    final challengesSnap = widget.controller.styleChallenges;
    final activeChallenges =
        challengesSnap?.challenges.where((c) => c.isActive).toList() ??
        const <HomeStyleChallenge>[];
    final completedChallenges =
        challengesSnap?.challenges.where((c) => c.isCompleted).toList() ??
        const <HomeStyleChallenge>[];
    final topSuggestion = challengesSnap?.eligibleSuggestions.firstOrNull;
    final actionsSnap = widget.controller.styleActions;
    final activeActions =
        actionsSnap?.actions.where((a) => !a.isWithdrawn).toList() ??
        const <HomeRealWorldAction>[];
    final satisfiedActions = activeActions
        .where(
          (a) =>
              a.outcome != null &&
              !a.outcome!.isWithdrawn &&
              a.outcome!.outcome == HomeOutcomeChoice.satisfied,
        )
        .toList();

    final unified = widget.controller.unifiedProgress;
    final topNext = unified?.nextActions.firstOrNull;
    final recentMilestone = unified?.qualifiedMilestones.firstOrNull;
    final roadmap = unified?.roadmap;
    final activeRoutines = widget.controller.activeRoutines;
    final eligibleTodayCount =
        unified?.measures.routinesEligibleToday ??
        activeRoutines.where((r) => r.streak.todayEligible).length;
    final completedTodayCount =
        unified?.measures.routinesCompletedToday ??
        activeRoutines.where((r) => r.streak.todayCompleted).length;

    return [
      if (unified != null &&
          (unified.dataStatus == 'unavailable' ||
              unified.availability ==
                  HomeDependencyAvailability.unavailable)) ...[
        Card(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    unified.errorReason ??
                        'Unified progress summary is temporarily unavailable.',
                  ),
                ),
                TextButton(
                  onPressed: widget.controller.retryUnifiedProgress,
                  child: const Text('Retry'),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
      ] else if (unified != null && unified.dataStatus == 'partial') ...[
        Card(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Row(
              children: [
                const Expanded(
                  child: Text(
                    'Some progress sources are temporarily unavailable. Showing verified records only.',
                  ),
                ),
                TextButton(
                  onPressed: widget.controller.retryUnifiedProgress,
                  child: const Text('Retry'),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
      ],
      if (topNext != null) ...[
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'NEXT USEFUL ACTION',
                  style: Theme.of(context).textTheme.labelSmall,
                ),
                const SizedBox(height: 4),
                Text(
                  topNext.title,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: 4),
                Text(topNext.description),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  children: [
                    FilledButton.tonal(
                      onPressed: () => _openDestination(
                        topNext.destination,
                        editableDraft: topNext.editableDraft,
                      ),
                      child: const Text('Open'),
                    ),
                    if (topNext.dismissible)
                      TextButton(
                        onPressed: () => widget.controller
                            .dismissNextUsefulAction(topNext.actionKey),
                        child: const Text('Dismiss'),
                      ),
                  ],
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
      ],
      if (snapshot.goals.isEmpty &&
          activeChallenges.isEmpty &&
          activeActions.isEmpty &&
          activeRoutines.isEmpty)
        const Text('No goals yet. Create a goal in Goals to start preparing.')
      else
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('${activeGoals.length} active goals'),
                const SizedBox(height: 4),
                Text('$doneTasks of $totalTasks preparation tasks completed'),
                const SizedBox(height: 4),
                Text(
                  '${activeRoutines.length} active routines'
                  '${eligibleTodayCount > 0 ? " · $completedTodayCount/$eligibleTodayCount scheduled today" : ""}',
                ),
                const SizedBox(height: 4),
                Text(
                  '${activeChallenges.length} active challenges · ${completedChallenges.length} completed',
                ),
                const SizedBox(height: 4),
                Text(
                  '${activeActions.length} real-world actions reported · ${satisfiedActions.length} satisfied outcomes',
                ),
              ],
            ),
          ),
        ),
      if (roadmap != null &&
          (roadmap.activeGoals.isNotEmpty ||
              roadmap.pausedGoals.isNotEmpty ||
              roadmap.completedGoals.isNotEmpty ||
              roadmap.optionalDirections.isNotEmpty)) ...[
        const SizedBox(height: 12),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'PERSONAL ROADMAP',
                  style: Theme.of(context).textTheme.labelSmall,
                ),
                const SizedBox(height: 6),
                for (final g in roadmap.activeGoals)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 4),
                    child: Text(
                      '${g.isCurrentFocus ? "Focus · " : ""}${g.title} (${g.prepCompleted}/${g.prepTotal} prep)',
                    ),
                  ),
                for (final g in roadmap.pausedGoals)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 4),
                    child: Text('Paused · ${g.title}'),
                  ),
                for (final g in roadmap.completedGoals)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 4),
                    child: Text('Completed · ${g.title}'),
                  ),
                for (final d in roadmap.optionalDirections)
                  Padding(
                    padding: const EdgeInsets.only(top: 6),
                    child: Text(
                      'Optional direction (not an accepted goal): ${d.title}',
                    ),
                  ),
              ],
            ),
          ),
        ),
      ],
      if (recentMilestone != null) ...[
        const SizedBox(height: 12),
        Card(
          child: ListTile(
            title: Text('Milestone: ${recentMilestone.title}'),
            subtitle: Text(recentMilestone.safeWording),
          ),
        ),
      ],
      if (unified?.weeklyReview != null) ...[
        const SizedBox(height: 12),
        Card(
          child: ListTile(
            title: const Text('Weekly Review'),
            subtitle: Text(unified!.weeklyReview!.periodLabel),
            trailing: TextButton(
              onPressed: () => setState(() => _selection = 3),
              child: const Text('Review'),
            ),
          ),
        ),
      ],
      if (topSuggestion != null) ...[
        const SizedBox(height: 12),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'OPTIONAL CHALLENGE',
                  style: Theme.of(context).textTheme.labelSmall,
                ),
                const SizedBox(height: 4),
                Text(
                  topSuggestion.title,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: 4),
                Text(topSuggestion.description),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  children: [
                    FilledButton(
                      onPressed: widget.controller.isMutatingChallenge
                          ? null
                          : () => widget.controller.acceptOrDismissChallenge(
                              challengeKey: topSuggestion.challengeKey,
                              action: 'accept',
                              explicitlyAccepted: true,
                            ),
                      child: const Text('Accept challenge'),
                    ),
                    TextButton(
                      onPressed: widget.controller.isMutatingChallenge
                          ? null
                          : () => widget.controller.acceptOrDismissChallenge(
                              challengeKey: topSuggestion.challengeKey,
                              action: 'dismiss',
                              explicitlyAccepted: false,
                            ),
                      child: const Text('Dismiss'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ],
      if (satisfiedActions.isNotEmpty) ...[
        const SizedBox(height: 12),
        Card(
          child: ListTile(
            title: const Text('Maintenance opportunity'),
            subtitle: Text(
              'You reported satisfaction with "${satisfiedActions.first.title}". Set a voluntary schedule in Habits if you want to maintain it.',
            ),
            trailing: TextButton(
              onPressed: () => setState(() => _selection = 2),
              child: const Text('Open Habits'),
            ),
          ),
        ),
      ],
      if (widget.onOpenDestination != null &&
          topNext?.destination != 'stylist') ...[
        const SizedBox(height: 12),
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton.icon(
            onPressed: () => _openDestination(
              'stylist',
              editableDraft: activeGoals.isNotEmpty
                  ? 'Help me with my goal: ${activeGoals.first.desiredOutcome}'
                  : null,
            ),
            icon: const Icon(Icons.auto_awesome_outlined, size: 18),
            label: const Text('Ask AI Stylist'),
          ),
        ),
      ],
    ];
  }

  List<Widget> _buildGoals(
    BuildContext context,
    HomeSummary progress,
    HomeStyleProgressSnapshot? snapshot,
    bool mutating,
  ) {
    if (widget.controller.progressPort == null) {
      return [
        Text(_progressText(progress)),
        if (progress.retryable)
          TextButton(
            onPressed: () => widget.controller.retry(HomeSource.progress),
            child: const Text('Retry'),
          ),
      ];
    }
    if (snapshot == null || progress.availability == HomeAvailability.loading) {
      return const [Text('Loading goals…')];
    }
    if (snapshot.availability == HomeDependencyAvailability.unauthorized) {
      return const [Text('Sign in to manage your style goals.')];
    }
    if (snapshot.availability == HomeDependencyAvailability.unavailable) {
      return [
        const Text('Could not load your style goals.'),
        TextButton(
          onPressed: () => widget.controller.retry(HomeSource.progress),
          child: const Text('Retry'),
        ),
      ];
    }

    return [
      if (snapshot.goals.isEmpty)
        const Text(
          'No goals yet. Start with something you want to work toward.',
        )
      else
        for (final goal in snapshot.goals)
          _GoalCard(
            goal: goal,
            mutating: mutating,
            onEdit: () => _showGoalDialog(context, existing: goal),
            onStatusChange: (status) => widget.controller.updateStyleGoal(
              goalId: goal.goalId,
              status: status,
            ),
            onAddTask: () => _showAddTaskDialog(context, goal),
            onToggleTask: (task) => widget.controller.togglePreparationTask(
              goalId: goal.goalId,
              task: task,
            ),
          ),
      const SizedBox(height: 12),
      FilledButton(
        onPressed: mutating ? null : () => _showGoalDialog(context),
        child: const Text('New goal'),
      ),
      const SizedBox(height: 20),
      ..._buildChallengesSection(context),
      const SizedBox(height: 20),
      ..._buildActionsSection(context, snapshot.goals),
    ];
  }

  List<Widget> _buildChallengesSection(BuildContext context) {
    final challengesSnap = widget.controller.styleChallenges;
    final mutating = widget.controller.isMutatingChallenge;
    final err = widget.controller.challengeMutationError;
    final ok = widget.controller.challengeMutationSuccess;
    return [
      Text('Style Challenges', style: Theme.of(context).textTheme.titleMedium),
      const SizedBox(height: 8),
      if (err != null) ...[
        Text(err, style: TextStyle(color: Theme.of(context).colorScheme.error)),
        const SizedBox(height: 6),
      ] else if (ok != null) ...[
        Text(ok),
        const SizedBox(height: 6),
      ],
      if (challengesSnap == null)
        const Text('Challenges load when connected.')
      else if (challengesSnap.availability ==
          HomeDependencyAvailability.unavailable)
        TextButton(
          onPressed: widget.controller.retryChallenges,
          child: const Text('Retry challenges'),
        )
      else ...[
        for (final suggestion in challengesSnap.eligibleSuggestions)
          Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    suggestion.title,
                    style: Theme.of(context).textTheme.titleSmall,
                  ),
                  const SizedBox(height: 4),
                  Text(suggestion.description),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    children: [
                      FilledButton(
                        onPressed: mutating
                            ? null
                            : () => widget.controller.acceptOrDismissChallenge(
                                challengeKey: suggestion.challengeKey,
                                action: 'accept',
                                explicitlyAccepted: true,
                              ),
                        child: const Text('Accept challenge'),
                      ),
                      TextButton(
                        onPressed: mutating
                            ? null
                            : () => widget.controller.acceptOrDismissChallenge(
                                challengeKey: suggestion.challengeKey,
                                action: 'dismiss',
                                explicitlyAccepted: false,
                              ),
                        child: const Text('Dismiss'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        for (final challenge in challengesSnap.challenges.where(
          (c) => c.status != HomeChallengeStatus.withdrawn,
        ))
          Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          challenge.title,
                          style: Theme.of(context).textTheme.titleSmall,
                        ),
                      ),
                      Chip(label: Text(challenge.status.label)),
                    ],
                  ),
                  Text(
                    '${challenge.progressCompleted} of ${challenge.progressTotal} steps confirmed',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  for (final step in challenge.activities)
                    CheckboxListTile(
                      contentPadding: EdgeInsets.zero,
                      title: Text(step.label),
                      value: step.completed,
                      onChanged: mutating || !challenge.isActive
                          ? null
                          : (val) => widget.controller.updateChallenge(
                              challengeId: challenge.challengeId,
                              expectedVersion: challenge.version,
                              stepId: step.stepId,
                              stepCompleted: val ?? !step.completed,
                              evidenceConfirmed: true,
                            ),
                    ),
                  Wrap(
                    spacing: 8,
                    children: [
                      if (challenge.isActive && challenge.allStepsCompleted)
                        FilledButton(
                          onPressed: mutating
                              ? null
                              : () => widget.controller.updateChallenge(
                                  challengeId: challenge.challengeId,
                                  expectedVersion: challenge.version,
                                  action: 'complete',
                                  evidenceConfirmed: true,
                                ),
                          child: const Text('Confirm completion'),
                        ),
                      if (challenge.isActive)
                        TextButton(
                          onPressed: mutating
                              ? null
                              : () => widget.controller.updateChallenge(
                                  challengeId: challenge.challengeId,
                                  expectedVersion: challenge.version,
                                  action: 'pause',
                                ),
                          child: const Text('Pause'),
                        ),
                      if (challenge.isPaused)
                        TextButton(
                          onPressed: mutating
                              ? null
                              : () => widget.controller.updateChallenge(
                                  challengeId: challenge.challengeId,
                                  expectedVersion: challenge.version,
                                  action: 'resume',
                                ),
                          child: const Text('Resume'),
                        ),
                      if (!challenge.isCompleted)
                        TextButton(
                          onPressed: mutating
                              ? null
                              : () => widget.controller.updateChallenge(
                                  challengeId: challenge.challengeId,
                                  expectedVersion: challenge.version,
                                  action: 'withdraw',
                                ),
                          child: const Text('Withdraw'),
                        ),
                    ],
                  ),
                ],
              ),
            ),
          ),
      ],
    ];
  }

  List<Widget> _buildActionsSection(
    BuildContext context,
    List<HomeStyleGoal> goals,
  ) {
    final actionsSnap = widget.controller.styleActions;
    final mutating = widget.controller.isMutatingAction;
    final err = widget.controller.actionMutationError;
    final ok = widget.controller.actionMutationSuccess;
    return [
      Text(
        'Real-World Actions & Outcomes',
        style: Theme.of(context).textTheme.titleMedium,
      ),
      const SizedBox(height: 8),
      if (err != null) ...[
        Text(err, style: TextStyle(color: Theme.of(context).colorScheme.error)),
        const SizedBox(height: 6),
      ] else if (ok != null) ...[
        Text(ok),
        const SizedBox(height: 6),
      ],
      Align(
        alignment: Alignment.centerLeft,
        child: OutlinedButton.icon(
          key: const ValueKey('home-report-action-button'),
          onPressed: mutating
              ? null
              : () => _showReportActionDialog(context, goals),
          icon: const Icon(Icons.check_circle_outline),
          label: const Text('Report real-world action'),
        ),
      ),
      const SizedBox(height: 8),
      if (actionsSnap == null)
        const Text('Reported actions load when connected.')
      else if (actionsSnap.availability ==
          HomeDependencyAvailability.unavailable)
        TextButton(
          onPressed: widget.controller.retryActions,
          child: const Text('Retry actions'),
        )
      else if (actionsSnap.actions.isEmpty)
        const Text('No real-world actions reported yet.')
      else
        for (final action in actionsSnap.actions)
          Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          action.title,
                          style: Theme.of(context).textTheme.titleSmall,
                        ),
                      ),
                      Chip(label: Text(action.lifecycleState)),
                    ],
                  ),
                  Text(
                    '${action.actionType.label} · Customer-reported (${action.datePrecision.label})',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  if (action.outcome != null &&
                      !action.outcome!.isWithdrawn) ...[
                    const SizedBox(height: 6),
                    Text(
                      'Outcome: ${action.outcome!.outcome.label}'
                      '${action.outcome!.feedbackNote != null ? " — ${action.outcome!.feedbackNote}" : ""}',
                    ),
                    if (action.nextAction.kind != 'none')
                      Padding(
                        padding: const EdgeInsets.only(top: 4),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Next: ${action.nextAction.title} — ${action.nextAction.description}',
                              style: Theme.of(context).textTheme.bodySmall,
                            ),
                            if (action.nextAction.destination != null)
                              TextButton(
                                onPressed: () => _openDestination(
                                  action.nextAction.destination!,
                                  editableDraft:
                                      action.nextAction.editableDraft,
                                ),
                                child: Text(action.nextAction.title),
                              ),
                          ],
                        ),
                      ),
                  ],
                  const SizedBox(height: 6),
                  Wrap(
                    spacing: 8,
                    children: [
                      if (!action.isWithdrawn &&
                          (action.outcome == null ||
                              action.outcome!.isWithdrawn))
                        FilledButton.tonal(
                          onPressed: mutating
                              ? null
                              : () => _showOutcomeDialog(context, action),
                          child: const Text('Record outcome'),
                        ),
                      if (!action.isWithdrawn &&
                          action.outcome != null &&
                          !action.outcome!.isWithdrawn) ...[
                        TextButton(
                          onPressed: mutating
                              ? null
                              : () => _showOutcomeDialog(
                                  context,
                                  action,
                                  existing: action.outcome,
                                ),
                          child: const Text('Edit outcome'),
                        ),
                        TextButton(
                          onPressed: mutating
                              ? null
                              : () =>
                                    widget.controller.correctOrWithdrawOutcome(
                                      outcomeId: action.outcome!.outcomeId,
                                      expectedVersion: action.outcome!.version,
                                      operation: 'withdraw',
                                    ),
                          child: const Text('Withdraw outcome'),
                        ),
                      ],
                      if (!action.isWithdrawn) ...[
                        TextButton(
                          onPressed: mutating
                              ? null
                              : () => _showReportActionDialog(
                                  context,
                                  goals,
                                  existing: action,
                                ),
                          child: const Text('Edit action'),
                        ),
                        TextButton(
                          onPressed: mutating
                              ? null
                              : () => widget.controller.correctOrWithdrawAction(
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
          ),
    ];
  }

  List<Widget> _buildJourney(
    BuildContext context,
    HomeJourneySnapshot? snapshot,
  ) {
    final unified = widget.controller.unifiedProgress;
    final weeklyReview = unified?.weeklyReview;
    final qualifiedMilestones =
        unified?.qualifiedMilestones ?? const <HomeDerivedMilestone>[];

    final widgets = <Widget>[];
    if (weeklyReview != null) {
      widgets.add(
        Card(
          margin: const EdgeInsets.only(bottom: 12),
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'WEEKLY REVIEW',
                  style: Theme.of(context).textTheme.labelSmall,
                ),
                const SizedBox(height: 4),
                Text(
                  weeklyReview.periodLabel,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: 4),
                Text(
                  'Timezone: ${weeklyReview.timezoneIsFallback ? "UTC (default fallback)" : weeklyReview.reviewTimezone}${weeklyReview.isIncompleteWeek ? " · In progress" : ""}',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  children: [
                    ChoiceChip(
                      label: const Text('This week'),
                      selected: widget.controller.weeklyReviewWeekOffset == 0,
                      onSelected: (_) =>
                          widget.controller.selectWeeklyReviewOffset(0),
                    ),
                    ChoiceChip(
                      label: const Text('Last week'),
                      selected: widget.controller.weeklyReviewWeekOffset == 1,
                      onSelected: (_) =>
                          widget.controller.selectWeeklyReviewOffset(1),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                if (weeklyReview.dataStatus == 'unavailable')
                  Padding(
                    padding: const EdgeInsets.only(bottom: 4),
                    child: Row(
                      children: [
                        const Expanded(
                          child: Text(
                            'Weekly review metrics are currently unavailable.',
                          ),
                        ),
                        TextButton(
                          onPressed: widget.controller.retryUnifiedProgress,
                          child: const Text('Retry'),
                        ),
                      ],
                    ),
                  )
                else
                  for (final m in weeklyReview.metrics)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 4),
                      child: Text(
                        '${m.label}: ${m.count} ${m.countingUnit}${m.isSelfReported ? " (self-reported)" : ""}',
                      ),
                    ),
                for (final lim in weeklyReview.limitations)
                  Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Text(
                      lim,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ),
                if (weeklyReview.reflection.prompts.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  Text(
                    'Optional reflection prompts: ${weeklyReview.reflection.prompts.join(" · ")}',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  if (!weeklyReview.reflection.persistenceAvailable)
                    Padding(
                      padding: const EdgeInsets.only(top: 2),
                      child: Text(
                        weeklyReview.reflection.statusMessage,
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ),
                ],
              ],
            ),
          ),
        ),
      );
    }

    if (qualifiedMilestones.isNotEmpty) {
      widgets.add(
        Card(
          margin: const EdgeInsets.only(bottom: 12),
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'QUALIFIED MILESTONES',
                  style: Theme.of(context).textTheme.labelSmall,
                ),
                const SizedBox(height: 6),
                for (final m in qualifiedMilestones)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: Text(
                      '${m.title} — ${m.safeWording}${m.achievedDateKnown && m.achievedAt != null ? " (${m.achievedAt!.split('T').first})" : " (date not established)"}',
                    ),
                  ),
              ],
            ),
          ),
        ),
      );
    }

    if (snapshot == null) {
      widgets.add(const Text('Loading journey...'));
      return widgets;
    }
    if (snapshot.availability == HomeDependencyAvailability.unauthorized) {
      widgets.add(const Text('Sign in to view your Style Journey.'));
      return widgets;
    }
    if (snapshot.availability == HomeDependencyAvailability.unavailable) {
      widgets.addAll([
        Text(
          snapshot.errorReason ?? 'Style Journey is temporarily unavailable.',
        ),
        TextButton(
          onPressed: widget.controller.retryJourney,
          child: const Text('Retry'),
        ),
      ]);
      return widgets;
    }
    widgets.add(
      const Text(
        'Recent records only. Older activity may be outside the available history.',
      ),
    );
    if (snapshot.total > snapshot.entries.length) {
      widgets.add(
        Text(
          'Showing ${snapshot.entries.length} of ${snapshot.total} recent records.',
        ),
      );
    }
    if (snapshot.entries.isEmpty) {
      widgets.add(
        const Text(
          'Your accepted challenges, reported actions, outcomes, and check-ins will appear here.',
        ),
      );
      return widgets;
    }
    widgets.addAll([
      for (final entry in snapshot.entries)
        Card(
          margin: const EdgeInsets.only(bottom: 8),
          child: ListTile(
            title: Text(entry.title),
            subtitle: Text(
              '${entry.detail} · ${MaterialLocalizations.of(context).formatMediumDate(entry.occurredAt.toLocal())}',
            ),
            trailing: Text(entry.lifecycleState),
          ),
        ),
    ]);
    return widgets;
  }

  Future<void> _showReportActionDialog(
    BuildContext context,
    List<HomeStyleGoal> goals, {
    HomeRealWorldAction? existing,
  }) async {
    final res =
        await showDialog<
          ({
            HomeActionType actionType,
            String title,
            HomeActionDatePrecision precision,
            String? occurredOn,
            String? approximatePeriod,
            String? goalId,
            String? reason,
          })
        >(
          context: context,
          builder: (_) => _ReportActionDialog(
            goals: goals,
            existing: existing,
            formatIsoDate: _formatIsoDate,
          ),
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
        correctionReason: res.reason,
      );
    }
  }

  Future<void> _showOutcomeDialog(
    BuildContext context,
    HomeRealWorldAction action, {
    HomeStyleOutcome? existing,
  }) async {
    var choice = existing?.outcome ?? HomeOutcomeChoice.satisfied;
    final noteController = TextEditingController(
      text: existing?.feedbackNote ?? '',
    );
    final res = await showDialog<({HomeOutcomeChoice choice, String? note})>(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: Text(
            existing == null ? 'Optional outcome feedback' : 'Edit outcome',
          ),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                DropdownButtonFormField<HomeOutcomeChoice>(
                  initialValue: choice,
                  isExpanded: true,
                  decoration: const InputDecoration(
                    labelText: 'How did it go?',
                  ),
                  items: [
                    for (final c in HomeOutcomeChoice.values)
                      DropdownMenuItem(value: c, child: Text(c.label)),
                  ],
                  onChanged: (v) {
                    if (v != null) setDialogState(() => choice = v);
                  },
                ),
                TextField(
                  controller: noteController,
                  decoration: const InputDecoration(labelText: 'Optional note'),
                  maxLength: 500,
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
                final note = noteController.text.trim();
                Navigator.of(
                  context,
                ).pop((choice: choice, note: note.isEmpty ? null : note));
              },
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );
    noteController.dispose();
    if (res == null) return;
    if (existing == null) {
      await widget.controller.reportOutcome(
        actionId: action.actionId,
        outcome: res.choice,
        feedbackNote: res.note,
      );
    } else {
      await widget.controller.correctOrWithdrawOutcome(
        outcomeId: existing.outcomeId,
        expectedVersion: existing.version,
        operation: 'correct',
        outcome: res.choice,
        feedbackNote: res.note,
      );
    }
  }

  Future<void> _showGoalDialog(
    BuildContext context, {
    HomeStyleGoal? existing,
  }) async {
    final result =
        await showDialog<
          ({String category, String outcome, HomeGoalPriority priority})
        >(
          context: context,
          builder: (_) =>
              _GoalEditDialog(categories: _categories, existing: existing),
        );
    if (result == null) return;
    if (existing == null) {
      await widget.controller.createStyleGoal(
        category: result.category,
        desiredOutcome: result.outcome,
        priority: result.priority,
      );
    } else {
      await widget.controller.updateStyleGoal(
        goalId: existing.goalId,
        desiredOutcome: result.outcome,
        priority: result.priority,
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

  List<Widget> _buildHabits(
    BuildContext context,
    HomeRoutinesSnapshot? snapshot,
    bool mutating,
  ) {
    final routines = snapshot?.routines ?? const <HomeStyleRoutine>[];
    final err = widget.controller.routineMutationError;
    final ok = widget.controller.routineMutationSuccess;
    return [
      if (err != null) ...[
        Card(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Text(
              err,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          ),
        ),
        const SizedBox(height: 8),
      ] else if (ok != null) ...[
        Card(
          child: Padding(padding: const EdgeInsets.all(12), child: Text(ok)),
        ),
        const SizedBox(height: 8),
      ],
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          key: const ValueKey('home-add-routine-button'),
          onPressed: mutating ? null : () => _showRoutineDialog(context),
          icon: const Icon(Icons.add),
          label: const Text('Add routine'),
        ),
      ),
      const SizedBox(height: 12),
      if (snapshot == null)
        const Text('Loading routines...')
      else if (snapshot.availability == HomeDependencyAvailability.unavailable)
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              snapshot.errorReason ?? 'Routines are temporarily unavailable.',
            ),
            TextButton(
              onPressed: widget.controller.retryRoutines,
              child: const Text('Retry'),
            ),
          ],
        )
      else if (routines.isEmpty)
        const Text('No persistent routines yet. Add one you choose to follow.')
      else
        for (final routine in routines)
          _buildRoutineCard(context, routine, mutating),
    ];
  }

  Widget _buildRoutineCard(
    BuildContext context,
    HomeStyleRoutine routine,
    bool mutating,
  ) {
    final streak = routine.streak;
    final weekly = streak.weeklySummary;
    final sched = routine.activeSchedule;
    final scheduleLabel = switch (sched?.kind) {
      HomeScheduleKind.weekly =>
        'Weekly (${_weekdayLabel(sched!.weekdays.firstOrNull ?? 1)})',
      HomeScheduleKind.customWeekdays =>
        'Custom (${sched!.weekdays.map(_weekdayLabel).join(", ")})',
      _ => 'Daily',
    };

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    routine.title,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
                Chip(label: Text(routine.lifecycleState.label)),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              '$scheduleLabel · ${routine.timezone}',
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 6),
            Text(
              'Current streak ${streak.currentStreak} · Longest ${streak.longestStreak}',
              style: Theme.of(context).textTheme.bodyMedium,
            ),
            Text(
              'This week: ${weekly.completedDays} / ${weekly.scheduledDays} scheduled',
              style: Theme.of(context).textTheme.bodySmall,
            ),
            if (routine.linkedResourceStatus == 'withdrawn')
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  'Linked reported action was withdrawn.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              )
            else if (routine.linkedResourceType != null ||
                routine.goalId != null)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  'Linked maintenance: ${routine.linkedResourceType ?? 'goal'}',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ),
            if (routine.recentCheckIns.isNotEmpty) ...[
              const SizedBox(height: 6),
              Text(
                'Recent check-ins: ${routine.recentCheckIns.take(5).map((c) => '${c.scheduledDate} (${c.status})').join(', ')}',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
            if (routine.isActive &&
                streak.todayEligible &&
                !streak.todayCompleted)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  'Open for today — check in when completed.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              )
            else if (routine.isActive && !streak.todayEligible)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  'Rest day — unscheduled days do not break your streak.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 4,
              children: [
                if (routine.isActive && streak.todayEligible)
                  FilledButton.tonal(
                    key: ValueKey('routine-checkin-${routine.routineId}'),
                    onPressed: mutating
                        ? null
                        : () => widget.controller.recordRoutineCheckIn(
                            routine: routine,
                            action: streak.todayCompleted ? 'undo' : 'complete',
                          ),
                    child: Text(
                      streak.todayCompleted ? 'Undo today' : 'Check in today',
                    ),
                  ),
                if (routine.isActive)
                  TextButton(
                    onPressed: mutating
                        ? null
                        : () => _showCorrectCheckInDialog(context, routine),
                    child: const Text('Correct past date'),
                  ),
                TextButton(
                  onPressed: mutating
                      ? null
                      : () => _showRoutineDialog(context, existing: routine),
                  child: const Text('Edit'),
                ),
                if (routine.isActive)
                  TextButton(
                    onPressed: mutating
                        ? null
                        : () => widget.controller.updateRoutine(
                            routine: routine,
                            lifecycleState: HomeRoutineLifecycle.paused,
                          ),
                    child: const Text('Pause'),
                  )
                else if (routine.isPaused)
                  TextButton(
                    onPressed: mutating
                        ? null
                        : () => widget.controller.updateRoutine(
                            routine: routine,
                            lifecycleState: HomeRoutineLifecycle.active,
                          ),
                    child: const Text('Resume'),
                  ),
                TextButton(
                  onPressed: mutating
                      ? null
                      : () => widget.controller.updateRoutine(
                          routine: routine,
                          lifecycleState: HomeRoutineLifecycle.archived,
                        ),
                  child: const Text('Archive'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  static String _weekdayLabel(int day) => switch (day) {
    1 => 'Mon',
    2 => 'Tue',
    3 => 'Wed',
    4 => 'Thu',
    5 => 'Fri',
    6 => 'Sat',
    7 => 'Sun',
    _ => 'Day',
  };

  Future<void> _showCorrectCheckInDialog(
    BuildContext context,
    HomeStyleRoutine routine,
  ) async {
    final res =
        await showDialog<({DateTime date, String action, String? reason})>(
          context: context,
          builder: (_) => _CorrectCheckInDialog(
            routine: routine,
            formatIsoDate: _formatIsoDate,
          ),
        );
    if (res == null) return;
    await widget.controller.recordRoutineCheckIn(
      routine: routine,
      action: res.action,
      scheduledDate: _formatIsoDate(res.date),
      correctionReason: res.reason,
    );
  }

  Future<void> _showRoutineDialog(
    BuildContext context, {
    HomeStyleRoutine? existing,
  }) async {
    List<({String id, String label})> wardrobeOptions = const [];
    if (existing == null && widget.controller.loadWardrobeOptions != null) {
      try {
        wardrobeOptions = await widget.controller.loadWardrobeOptions!.call();
      } catch (_) {
        wardrobeOptions = const [];
      }
    }
    if (!context.mounted) return;
    final goals =
        widget.controller.styleProgress?.goals ?? const <HomeStyleGoal>[];
    final actions =
        (widget.controller.styleActions?.actions ??
                const <HomeRealWorldAction>[])
            .where((a) => !a.isWithdrawn)
            .toList(growable: false);
    final res =
        await showDialog<
          ({
            String title,
            String domain,
            HomeScheduleKind kind,
            List<int> weekdays,
            String timezone,
            String? goalId,
            String? linkedResourceType,
            String? linkedResourceId,
          })
        >(
          context: context,
          builder: (_) => _RoutineEditDialog(
            existing: existing,
            goals: goals,
            wardrobeItems: wardrobeOptions,
            reportedActions: actions,
          ),
        );
    if (res == null) return;
    if (existing == null) {
      await widget.controller.createRoutine(
        title: res.title,
        domain: res.domain,
        scheduleKind: res.kind,
        weekdays: res.kind == HomeScheduleKind.daily ? null : res.weekdays,
        timezone: res.timezone,
        goalId: res.goalId,
        linkedResourceType: res.linkedResourceType,
        linkedResourceId: res.linkedResourceId,
      );
    } else {
      await widget.controller.updateRoutine(
        routine: existing,
        title: res.title,
        scheduleKind: res.kind,
        weekdays: res.kind == HomeScheduleKind.daily ? null : res.weekdays,
        timezone: res.timezone,
      );
    }
  }
}

class _GoalEditDialog extends StatefulWidget {
  const _GoalEditDialog({required this.categories, this.existing});

  final List<(String, String)> categories;
  final HomeStyleGoal? existing;

  @override
  State<_GoalEditDialog> createState() => _GoalEditDialogState();
}

class _GoalEditDialogState extends State<_GoalEditDialog> {
  late String _category;
  late HomeGoalPriority _priority;
  late final TextEditingController _outcomeController;
  String? _validationError;

  @override
  void initState() {
    super.initState();
    _category = widget.existing?.category ?? 'hair';
    _priority = widget.existing?.priority ?? HomeGoalPriority.medium;
    _outcomeController = TextEditingController(
      text: widget.existing?.desiredOutcome ?? '',
    );
  }

  @override
  void dispose() {
    _outcomeController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: Text(widget.existing == null ? 'New goal' : 'Edit goal'),
    content: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        if (widget.existing == null)
          DropdownButtonFormField<String>(
            initialValue: _category,
            decoration: const InputDecoration(labelText: 'Category'),
            items: [
              for (final entry in widget.categories)
                DropdownMenuItem(value: entry.$1, child: Text(entry.$2)),
            ],
            onChanged: (value) {
              if (value != null) setState(() => _category = value);
            },
          ),
        TextField(
          controller: _outcomeController,
          decoration: InputDecoration(
            labelText: 'What do you want to achieve?',
            errorText: _validationError,
          ),
          maxLength: 200,
        ),
        DropdownButtonFormField<HomeGoalPriority>(
          initialValue: _priority,
          decoration: const InputDecoration(labelText: 'Priority'),
          items: [
            for (final p in HomeGoalPriority.values)
              DropdownMenuItem(value: p, child: Text(p.label)),
          ],
          onChanged: (value) {
            if (value != null) setState(() => _priority = value);
          },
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
          final outcome = _outcomeController.text.trim();
          if (outcome.isEmpty) {
            setState(
              () => _validationError = 'Please enter what you want to achieve.',
            );
            return;
          }
          Navigator.of(
            context,
          ).pop((category: _category, outcome: outcome, priority: _priority));
        },
        child: const Text('Save'),
      ),
    ],
  );
}

class _AddTaskDialog extends StatefulWidget {
  const _AddTaskDialog();

  @override
  State<_AddTaskDialog> createState() => _AddTaskDialogState();
}

class _AddTaskDialogState extends State<_AddTaskDialog> {
  final _titleController = TextEditingController();
  String? _validationError;

  @override
  void dispose() {
    _titleController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('Add preparation task'),
    content: TextField(
      controller: _titleController,
      decoration: InputDecoration(
        labelText: 'Task',
        errorText: _validationError,
      ),
      maxLength: 200,
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.of(context).pop(),
        child: const Text('Cancel'),
      ),
      FilledButton(
        onPressed: () {
          final title = _titleController.text.trim();
          if (title.isEmpty) {
            setState(() => _validationError = 'Please enter a task.');
            return;
          }
          Navigator.of(context).pop(title);
        },
        child: const Text('Add'),
      ),
    ],
  );
}

class _GoalCard extends StatelessWidget {
  const _GoalCard({
    required this.goal,
    required this.mutating,
    required this.onEdit,
    required this.onStatusChange,
    required this.onAddTask,
    required this.onToggleTask,
  });

  final HomeStyleGoal goal;
  final bool mutating;
  final VoidCallback onEdit;
  final ValueChanged<HomeGoalStatus> onStatusChange;
  final VoidCallback onAddTask;
  final ValueChanged<HomePreparationTask> onToggleTask;

  @override
  Widget build(BuildContext context) {
    final progress = goal.preparationProgress;
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    goal.desiredOutcome,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
                Chip(label: Text(goal.status.label)),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              '${goal.category.replaceAll('_', ' ')} · '
              '${goal.priority?.label ?? 'Normal'} priority · '
              '${progress.completedTasks} of ${progress.totalActiveTasks} preparation tasks',
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 4,
              children: [
                TextButton(
                  onPressed: mutating ? null : onEdit,
                  child: const Text('Edit'),
                ),
                if (goal.status == HomeGoalStatus.planned ||
                    goal.status == HomeGoalStatus.paused)
                  TextButton(
                    onPressed: mutating
                        ? null
                        : () => onStatusChange(HomeGoalStatus.inProgress),
                    child: Text(
                      goal.status == HomeGoalStatus.paused ? 'Resume' : 'Start',
                    ),
                  ),
                if (goal.status == HomeGoalStatus.inProgress ||
                    goal.status == HomeGoalStatus.planned)
                  TextButton(
                    onPressed: mutating
                        ? null
                        : () => onStatusChange(HomeGoalStatus.paused),
                    child: const Text('Pause'),
                  ),
                if (goal.status != HomeGoalStatus.completed &&
                    goal.status != HomeGoalStatus.cancelled)
                  TextButton(
                    onPressed: mutating
                        ? null
                        : () => onStatusChange(HomeGoalStatus.completed),
                    child: const Text('Complete'),
                  ),
                if (goal.status != HomeGoalStatus.cancelled &&
                    goal.status != HomeGoalStatus.completed)
                  TextButton(
                    onPressed: mutating
                        ? null
                        : () => onStatusChange(HomeGoalStatus.cancelled),
                    child: const Text('Cancel goal'),
                  ),
              ],
            ),
            if (goal.tasks.isNotEmpty) ...[
              const Divider(),
              for (final task in goal.tasks)
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  dense: true,
                  title: Text(task.title),
                  value: task.isCompleted,
                  onChanged: mutating ? null : (_) => onToggleTask(task),
                ),
            ],
            if (goal.status != HomeGoalStatus.cancelled)
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  onPressed: mutating ? null : onAddTask,
                  icon: const Icon(Icons.add, size: 18),
                  label: const Text('Add preparation task'),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _ContextualQuestionCard extends StatelessWidget {
  const _ContextualQuestionCard({
    required this.question,
    required this.saving,
    required this.onSelect,
    required this.onDismiss,
    this.errorText,
    this.onClearTaskLocal,
  });

  final HomeContextualQuestion question;
  final bool saving;
  final String? errorText;
  final ValueChanged<String> onSelect;
  final VoidCallback onDismiss;
  final VoidCallback? onClearTaskLocal;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      key: ValueKey('home-question-${question.id}'),
      margin: EdgeInsets.zero,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    question.isTaskLocal ? 'SESSION FOCUS' : 'QUICK PROFILE',
                    style: theme.textTheme.labelMedium,
                  ),
                ),
                TextButton(
                  onPressed: saving ? null : onDismiss,
                  child: const Text('Skip'),
                ),
              ],
            ),
            Text(question.prompt, style: theme.textTheme.titleMedium),
            const SizedBox(height: 4),
            Text(question.reason, style: theme.textTheme.bodySmall),
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final option in question.options)
                  ChoiceChip(
                    label: Text(option.label),
                    selected: question.answeredValue == option.value,
                    onSelected: saving ? null : (_) => onSelect(option.value),
                  ),
              ],
            ),
            if (onClearTaskLocal != null) ...[
              const SizedBox(height: 8),
              TextButton(
                onPressed: saving ? null : onClearTaskLocal,
                child: const Text('Clear session focus'),
              ),
            ],
            if (errorText != null) ...[
              const SizedBox(height: 8),
              Text(
                errorText!,
                style: theme.textTheme.bodySmall?.copyWith(
                  color: theme.colorScheme.error,
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

String _homeProgressSummaryText(
  HomeSummary base,
  HomeStyleProgressSnapshot? progress,
  HomeRoutinesSnapshot? routines,
  HomeChallengesSnapshot? challenges,
  HomeActionsSnapshot? actions,
) {
  final parts = <String>[];
  final activeChallenges =
      challenges?.challenges.where((c) => c.isActive).toList(growable: false) ??
      const <HomeStyleChallenge>[];
  if (activeChallenges.isNotEmpty) {
    final c = activeChallenges.first;
    parts.add('${c.title} (${c.progressCompleted}/${c.progressTotal})');
  }
  final activeGoals =
      progress?.goals.where((g) => g.isActive).toList(growable: false) ??
      const <HomeStyleGoal>[];
  if (activeGoals.isNotEmpty) {
    final top = activeGoals.first;
    final prep = top.preparationProgress;
    parts.add(
      prep.totalActiveTasks > 0
          ? '${top.desiredOutcome} (${prep.completedTasks}/${prep.totalActiveTasks} tasks)'
          : top.desiredOutcome,
    );
  }
  final pendingOutcome = actions?.actions
      .where(
        (a) => !a.isWithdrawn && (a.outcome == null || a.outcome!.isWithdrawn),
      )
      .firstOrNull;
  if (pendingOutcome != null && parts.length < 2) {
    parts.add('Outcome optional: ${pendingOutcome.title}');
  }
  final activeRoutines =
      routines?.routines.where((r) => r.isActive).toList(growable: false) ??
      const <HomeStyleRoutine>[];
  if (activeRoutines.isNotEmpty && parts.length < 2) {
    final r = activeRoutines.first;
    parts.add('${r.title} · streak ${r.streak.currentStreak}');
  }
  if (parts.isEmpty) {
    return switch (base.availability) {
      HomeAvailability.ready =>
        base.count == null ? 'Open Style Progress' : '${base.count} active',
      HomeAvailability.empty => 'No active goals yet',
      HomeAvailability.loading => 'Loading...',
      HomeAvailability.unavailable => 'Unavailable',
    };
  }
  return parts.join(' · ');
}

class _RoutineEditDialog extends StatefulWidget {
  const _RoutineEditDialog({
    this.existing,
    this.goals = const [],
    this.wardrobeItems = const [],
    this.reportedActions = const [],
  });

  final HomeStyleRoutine? existing;
  final List<HomeStyleGoal> goals;
  final List<({String id, String label})> wardrobeItems;
  final List<HomeRealWorldAction> reportedActions;

  @override
  State<_RoutineEditDialog> createState() => _RoutineEditDialogState();
}

class _RoutineEditDialogState extends State<_RoutineEditDialog> {
  late final TextEditingController _titleController;
  late final TextEditingController _timezoneController;
  late String _domain;
  late HomeScheduleKind _kind;
  late Set<int> _weekdays;
  String _linkType = 'none';
  String? _linkId;
  String? _validationError;

  @override
  void initState() {
    super.initState();
    final e = widget.existing;
    _titleController = TextEditingController(text: e?.title ?? '');
    _timezoneController = TextEditingController(text: e?.timezone ?? 'UTC');
    _domain = e?.domain ?? 'general';
    _kind = e?.activeSchedule?.kind ?? HomeScheduleKind.daily;
    _weekdays = {
      ...(e?.activeSchedule?.weekdays ?? const [1, 3, 5]),
    };
  }

  @override
  void dispose() {
    _titleController.dispose();
    _timezoneController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: Text(widget.existing == null ? 'New routine' : 'Edit routine'),
    content: SingleChildScrollView(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          TextField(
            key: const ValueKey('routine-title-input'),
            controller: _titleController,
            decoration: InputDecoration(
              labelText: 'Routine title',
              errorText: _validationError,
            ),
          ),
          const SizedBox(height: 8),
          DropdownButtonFormField<String>(
            initialValue: _domain,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Domain'),
            items: const [
              DropdownMenuItem(value: 'general', child: Text('General')),
              DropdownMenuItem(value: 'hair', child: Text('Hair')),
              DropdownMenuItem(value: 'beard', child: Text('Beard')),
              DropdownMenuItem(value: 'wardrobe', child: Text('Wardrobe')),
              DropdownMenuItem(value: 'occasion', child: Text('Occasion')),
            ],
            onChanged: (v) {
              if (v != null) setState(() => _domain = v);
            },
          ),
          const SizedBox(height: 8),
          DropdownButtonFormField<HomeScheduleKind>(
            initialValue: _kind,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Schedule'),
            items: [
              for (final k in HomeScheduleKind.values)
                DropdownMenuItem(value: k, child: Text(k.label)),
            ],
            onChanged: (v) {
              if (v != null) setState(() => _kind = v);
            },
          ),
          if (_kind != HomeScheduleKind.daily) ...[
            const SizedBox(height: 8),
            Wrap(
              spacing: 6,
              children: [
                for (final entry in const [
                  (1, 'M'),
                  (2, 'T'),
                  (3, 'W'),
                  (4, 'T'),
                  (5, 'F'),
                  (6, 'S'),
                  (7, 'S'),
                ])
                  FilterChip(
                    label: Text(entry.$2),
                    selected: _weekdays.contains(entry.$1),
                    onSelected: (selected) {
                      setState(() {
                        if (_kind == HomeScheduleKind.weekly) {
                          _weekdays = {entry.$1};
                        } else if (selected) {
                          _weekdays.add(entry.$1);
                        } else if (_weekdays.length > 1) {
                          _weekdays.remove(entry.$1);
                        }
                      });
                    },
                  ),
              ],
            ),
          ],
          const SizedBox(height: 8),
          TextField(
            controller: _timezoneController,
            decoration: const InputDecoration(labelText: 'IANA Timezone'),
          ),
          if (widget.existing == null &&
              (widget.goals.isNotEmpty ||
                  widget.wardrobeItems.isNotEmpty ||
                  widget.reportedActions.isNotEmpty)) ...[
            const SizedBox(height: 8),
            DropdownButtonFormField<String>(
              initialValue: _linkType,
              isExpanded: true,
              decoration: const InputDecoration(
                labelText: 'Maintenance link (optional)',
              ),
              items: [
                const DropdownMenuItem(value: 'none', child: Text('None')),
                if (widget.goals.isNotEmpty)
                  const DropdownMenuItem(value: 'goal', child: Text('Goal')),
                if (widget.wardrobeItems.isNotEmpty)
                  const DropdownMenuItem(
                    value: 'wardrobe_item',
                    child: Text('Wardrobe item'),
                  ),
                if (widget.reportedActions.isNotEmpty)
                  const DropdownMenuItem(
                    value: 'reported_action',
                    child: Text('Reported action'),
                  ),
              ],
              onChanged: (v) {
                if (v == null) return;
                setState(() {
                  _linkType = v;
                  _linkId = switch (v) {
                    'goal' => widget.goals.firstOrNull?.goalId,
                    'wardrobe_item' => widget.wardrobeItems.firstOrNull?.id,
                    'reported_action' =>
                      widget.reportedActions.firstOrNull?.actionId,
                    _ => null,
                  };
                });
              },
            ),
            if (_linkType == 'goal' && widget.goals.isNotEmpty)
              DropdownButtonFormField<String>(
                initialValue: widget.goals.any((g) => g.goalId == _linkId)
                    ? _linkId
                    : widget.goals.first.goalId,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Select goal'),
                items: [
                  for (final g in widget.goals)
                    DropdownMenuItem(
                      value: g.goalId,
                      child: Text(
                        g.desiredOutcome,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                ],
                onChanged: (v) => setState(() => _linkId = v),
              )
            else if (_linkType == 'wardrobe_item' &&
                widget.wardrobeItems.isNotEmpty)
              DropdownButtonFormField<String>(
                initialValue: widget.wardrobeItems.any((w) => w.id == _linkId)
                    ? _linkId
                    : widget.wardrobeItems.first.id,
                isExpanded: true,
                decoration: const InputDecoration(
                  labelText: 'Select wardrobe item',
                ),
                items: [
                  for (final w in widget.wardrobeItems)
                    DropdownMenuItem(
                      value: w.id,
                      child: Text(w.label, overflow: TextOverflow.ellipsis),
                    ),
                ],
                onChanged: (v) => setState(() => _linkId = v),
              )
            else if (_linkType == 'reported_action' &&
                widget.reportedActions.isNotEmpty)
              DropdownButtonFormField<String>(
                initialValue:
                    widget.reportedActions.any((a) => a.actionId == _linkId)
                    ? _linkId
                    : widget.reportedActions.first.actionId,
                isExpanded: true,
                decoration: const InputDecoration(
                  labelText: 'Select reported action',
                ),
                items: [
                  for (final a in widget.reportedActions)
                    DropdownMenuItem(
                      value: a.actionId,
                      child: Text(a.title, overflow: TextOverflow.ellipsis),
                    ),
                ],
                onChanged: (v) => setState(() => _linkId = v),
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
        key: const ValueKey('routine-save-button'),
        onPressed: () {
          final title = _titleController.text.trim();
          if (title.isEmpty) {
            setState(() => _validationError = 'Please enter a routine title.');
            return;
          }
          final days = _weekdays.toList()..sort();
          Navigator.of(context).pop((
            title: title,
            domain: _domain,
            kind: _kind,
            weekdays: _kind == HomeScheduleKind.weekly ? [days.first] : days,
            timezone: _timezoneController.text.trim().isEmpty
                ? 'UTC'
                : _timezoneController.text.trim(),
            goalId: _linkType == 'goal' ? _linkId : null,
            linkedResourceType:
                (_linkType == 'wardrobe_item' || _linkType == 'reported_action')
                ? _linkType
                : null,
            linkedResourceId:
                (_linkType == 'wardrobe_item' || _linkType == 'reported_action')
                ? _linkId
                : null,
          ));
        },
        child: const Text('Save'),
      ),
    ],
  );
}

class _ReportActionDialog extends StatefulWidget {
  const _ReportActionDialog({
    required this.goals,
    required this.formatIsoDate,
    this.existing,
  });

  final List<HomeStyleGoal> goals;
  final String Function(DateTime) formatIsoDate;
  final HomeRealWorldAction? existing;

  @override
  State<_ReportActionDialog> createState() => _ReportActionDialogState();
}

class _ReportActionDialogState extends State<_ReportActionDialog> {
  late HomeActionType _actionType;
  late HomeActionDatePrecision _precision;
  String? _goalId;
  late DateTime _selectedDate;
  String? _validationError;
  late final TextEditingController _titleController;
  late final TextEditingController _approxController;
  late final TextEditingController _reasonController;

  @override
  void initState() {
    super.initState();
    final e = widget.existing;
    _actionType = e?.actionType ?? HomeActionType.woreSelectedOutfit;
    _precision = e?.datePrecision ?? HomeActionDatePrecision.unknown;
    _goalId = e != null
        ? e.goalId
        : widget.goals.where((g) => g.isActive).firstOrNull?.goalId;
    _selectedDate = (e?.occurredOn != null)
        ? (DateTime.tryParse(e!.occurredOn!) ?? DateTime.now())
        : DateTime.now();
    _titleController = TextEditingController(text: e?.title ?? '');
    _approxController = TextEditingController(
      text: e?.approximatePeriod ?? 'recently',
    );
    _reasonController = TextEditingController();
  }

  @override
  void dispose() {
    _titleController.dispose();
    _approxController.dispose();
    _reasonController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isNew = widget.existing == null;
    return AlertDialog(
      title: Text(isNew ? 'Report real-world action' : 'Edit reported action'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (isNew)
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
            TextField(
              controller: _titleController,
              decoration: InputDecoration(
                labelText: 'What did you do?',
                errorText: _validationError,
              ),
              maxLength: 200,
            ),
            if (isNew && widget.goals.isNotEmpty)
              DropdownButtonFormField<String?>(
                initialValue: widget.goals.any((g) => g.goalId == _goalId)
                    ? _goalId
                    : null,
                isExpanded: true,
                decoration: const InputDecoration(
                  labelText: 'Related goal (optional)',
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
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                ],
                onChanged: (v) => setState(() => _goalId = v),
              ),
            DropdownButtonFormField<HomeActionDatePrecision>(
              initialValue: _precision,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'When'),
              items: const [
                DropdownMenuItem(
                  value: HomeActionDatePrecision.unknown,
                  child: Text('Date unknown'),
                ),
                DropdownMenuItem(
                  value: HomeActionDatePrecision.approximate,
                  child: Text('Recently (approximate)'),
                ),
                DropdownMenuItem(
                  value: HomeActionDatePrecision.exact,
                  child: Text('Specific date (exact)'),
                ),
              ],
              onChanged: (v) {
                if (v != null) setState(() => _precision = v);
              },
            ),
            if (_precision == HomeActionDatePrecision.exact) ...[
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: Text('Date: ${widget.formatIsoDate(_selectedDate)}'),
                  ),
                  TextButton(
                    onPressed: () async {
                      final picked = await showDatePicker(
                        context: context,
                        initialDate: _selectedDate,
                        firstDate: DateTime(2020),
                        lastDate: DateTime.now(),
                      );
                      if (picked != null) {
                        setState(() => _selectedDate = picked);
                      }
                    },
                    child: const Text('Change date'),
                  ),
                ],
              ),
            ] else if (_precision == HomeActionDatePrecision.approximate) ...[
              const SizedBox(height: 8),
              TextField(
                controller: _approxController,
                decoration: const InputDecoration(
                  labelText: 'Approximate timeframe',
                ),
                maxLength: 100,
              ),
            ],
            if (!isNew)
              TextField(
                controller: _reasonController,
                decoration: const InputDecoration(
                  labelText: 'Correction reason (optional)',
                ),
                maxLength: 300,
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
            final t = _titleController.text.trim();
            if (t.isEmpty) {
              setState(() => _validationError = 'Please enter what you did.');
              return;
            }
            final approx = _approxController.text.trim();
            final reason = _reasonController.text.trim();
            Navigator.of(context).pop((
              actionType: _actionType,
              title: t,
              precision: _precision,
              occurredOn: _precision == HomeActionDatePrecision.exact
                  ? widget.formatIsoDate(_selectedDate)
                  : null,
              approximatePeriod:
                  _precision == HomeActionDatePrecision.approximate
                  ? (approx.isEmpty ? 'recently' : approx)
                  : null,
              goalId: _goalId,
              reason: reason.isEmpty ? null : reason,
            ));
          },
          child: Text(isNew ? 'Confirm & report' : 'Save changes'),
        ),
      ],
    );
  }
}

class _CorrectCheckInDialog extends StatefulWidget {
  const _CorrectCheckInDialog({
    required this.routine,
    required this.formatIsoDate,
  });

  final HomeStyleRoutine routine;
  final String Function(DateTime) formatIsoDate;

  @override
  State<_CorrectCheckInDialog> createState() => _CorrectCheckInDialogState();
}

class _CorrectCheckInDialogState extends State<_CorrectCheckInDialog> {
  late DateTime _targetDate;
  String _action = 'correct_complete';
  final _reasonController = TextEditingController();

  @override
  void initState() {
    super.initState();
    final now = DateTime.now();
    _targetDate = DateTime(now.year, now.month, now.day);
  }

  @override
  void dispose() {
    _reasonController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    final start = DateTime.tryParse(widget.routine.startedOn) ?? today;
    return AlertDialog(
      title: const Text('Correct routine check-in'),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Scheduled date: ${widget.formatIsoDate(_targetDate)}',
                  ),
                ),
                TextButton(
                  onPressed: () async {
                    final picked = await showDatePicker(
                      context: context,
                      initialDate: _targetDate.isBefore(start)
                          ? start
                          : _targetDate,
                      firstDate: start.isAfter(today) ? today : start,
                      lastDate: today,
                    );
                    if (picked != null) {
                      setState(() => _targetDate = picked);
                    }
                  },
                  child: const Text('Pick date'),
                ),
              ],
            ),
            DropdownButtonFormField<String>(
              initialValue: _action,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Status'),
              items: const [
                DropdownMenuItem(
                  value: 'correct_complete',
                  child: Text('Mark completed'),
                ),
                DropdownMenuItem(
                  value: 'correct_undo',
                  child: Text('Mark undone'),
                ),
              ],
              onChanged: (v) {
                if (v != null) setState(() => _action = v);
              },
            ),
            TextField(
              controller: _reasonController,
              decoration: const InputDecoration(
                labelText: 'Correction reason (optional)',
              ),
              maxLength: 200,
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
            final r = _reasonController.text.trim();
            Navigator.of(context).pop((
              date: _targetDate,
              action: _action,
              reason: r.isEmpty ? null : r,
            ));
          },
          child: const Text('Save correction'),
        ),
      ],
    );
  }
}
