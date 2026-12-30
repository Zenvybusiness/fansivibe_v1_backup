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
import '../../../app/router/app_router.dart' show AddWardrobeItemArgs;
import '../../../app/router/route_names.dart';
import '../../wardrobe/data/wardrobe_mock_data.dart' show AddItemConfig;
import 'style_progress/home_progress_workspace.dart';
export 'style_progress/home_progress_workspace.dart';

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
          await context.pushNamed(
            RouteNames.wardrobeAddItem,
            extra: AddWardrobeItemArgs(
              category: AddItemConfig.categories.first,
            ),
          );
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
                              HomeDestination.wardrobe,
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
                          onPressed: () => context.pushNamed(
                            RouteNames.wardrobeAddItem,
                            extra: AddWardrobeItemArgs(
                              category: AddItemConfig.categories.first,
                            ),
                          ),
                          child: const Text('Add your first garment'),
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
            child: RepaintBoundary(
              child: Image.asset(
                hero.imageAsset,
                fit: BoxFit.cover,
                excludeFromSemantics: true,
                cacheWidth:
                    (MediaQuery.sizeOf(context).width *
                            (MediaQuery.maybeDevicePixelRatioOf(context) ?? 2.0))
                        .round()
                        .clamp(1, 1280),
                errorBuilder: (_, _, _) =>
                    ColoredBox(color: theme.colorScheme.surfaceContainerHigh),
              ),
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

