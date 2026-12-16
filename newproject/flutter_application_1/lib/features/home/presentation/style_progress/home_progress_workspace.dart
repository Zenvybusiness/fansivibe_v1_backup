import 'dart:async';

import 'package:fansivibe/features/home/domain/home_experience.dart';
import 'package:fansivibe/features/home/presentation/home_experience_controller.dart';
import 'package:fansivibe/shared/theme/fansivibe_layout.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:flutter/material.dart';

import 'style_progress_goals_section.dart';
import 'style_progress_habits_section.dart';
import 'style_progress_journey_section.dart';
import 'style_progress_overview_section.dart';
import 'style_progress_theme.dart';

/// Integrated Style Progress workspace (Overview, Goals, Habits, Journey)
/// implementing the approved H06-R3 Digital Atelier design over live backend
/// data and mutations via [HomeExperienceController].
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

  final ScrollController _scrollController = ScrollController();
  late int _selection = widget.initialSection.clamp(0, 3);
  String? _dismissedBanner;

  @override
  void dispose() {
    _scrollController.dispose();
    super.dispose();
  }

  void _selectSection(int idx) {
    setState(() => _selection = idx.clamp(0, 3));
    if (_scrollController.hasClients) {
      _scrollController.jumpTo(0);
    }
  }

  Future<void> _openDestination(
    String destination, {
    String? editableDraft,
  }) async {
    switch (destination) {
      case 'style_progress_goals':
      case 'goals':
        _selectSection(1);
      case 'style_progress_habits':
      case 'habits':
        _selectSection(2);
      case 'style_progress_journey':
      case 'journey':
        _selectSection(3);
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
        _selectSection(1);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Style Progress'),
        actions: [
          if (widget.controller.progressPort != null)
            IconButton(
              tooltip: 'Refresh progress',
              onPressed: () => widget.controller.retry(HomeSource.progress),
              icon: const Icon(Icons.refresh_rounded),
            ),
        ],
      ),
      body: SafeArea(
        child: ListenableBuilder(
          listenable: widget.controller,
          builder: (context, _) {
            final c = widget.controller;
            final errorBanner =
                c.progressMutationError ??
                c.routineMutationError ??
                c.challengeMutationError ??
                c.actionMutationError;
            final successBanner =
                c.progressMutationSuccess ??
                c.routineMutationSuccess ??
                c.challengeMutationSuccess ??
                c.actionMutationSuccess;
            final activeBanner = errorBanner ?? successBanner;
            final isErrorBanner = errorBanner != null;
            final showBanner =
                activeBanner != null && activeBanner != _dismissedBanner;

            return LayoutBuilder(
              builder: (context, constraints) {
                final horizontalPadding = constraints.maxWidth < 360
                    ? 14.0
                    : 20.0;
                return Align(
                  alignment: Alignment.topCenter,
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(
                      maxWidth: FansivibeLayout.readingWidth,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Padding(
                          padding: EdgeInsets.fromLTRB(
                            horizontalPadding,
                            FansivibeSpacing.sm + 4,
                            horizontalPadding,
                            FansivibeSpacing.xs,
                          ),
                          child: Wrap(
                            spacing: FansivibeSpacing.xs + 2,
                            runSpacing: FansivibeSpacing.xs,
                            children: [
                              for (final (idx, label) in _sections.indexed)
                                ChoiceChip(
                                  label: Text(label),
                                  selected: _selection == idx,
                                  onSelected: (_) => _selectSection(idx),
                                ),
                            ],
                          ),
                        ),
                        if (showBanner)
                          _StatusBanner(
                            message: activeBanner,
                            isError: isErrorBanner,
                            onRefresh: isErrorBanner
                                ? () => c.retry(HomeSource.progress)
                                : null,
                            onDismiss: () =>
                                setState(() => _dismissedBanner = activeBanner),
                            horizontalPadding: horizontalPadding,
                          ),
                        Expanded(
                          child: ListView(
                            controller: _scrollController,
                            padding: EdgeInsets.fromLTRB(
                              horizontalPadding,
                              FansivibeSpacing.sm + 4,
                              horizontalPadding,
                              FansivibeSpacing.lg,
                            ),
                            children: [
                              AnimatedSwitcher(
                                duration: FansivibeLayout.feedbackDuration,
                                child: KeyedSubtree(
                                  key: ValueKey(_selection),
                                  child: switch (_selection) {
                                    0 => StyleProgressOverviewSection(
                                      controller: c,
                                      onNavigateSection: _selectSection,
                                      onOpenDestination: _openDestination,
                                    ),
                                    1 => StyleProgressGoalsSection(
                                      controller: c,
                                      onNavigateSection: _selectSection,
                                      onOpenDestination: _openDestination,
                                    ),
                                    2 => StyleProgressHabitsSection(
                                      controller: c,
                                    ),
                                    _ => StyleProgressJourneySection(
                                      controller: c,
                                      onNavigateSection: _selectSection,
                                      onOpenDestination: _openDestination,
                                    ),
                                  },
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              },
            );
          },
        ),
      ),
    );
  }
}

class _StatusBanner extends StatelessWidget {
  const _StatusBanner({
    required this.message,
    required this.isError,
    required this.onDismiss,
    required this.horizontalPadding,
    this.onRefresh,
  });

  final String message;
  final bool isError;
  final VoidCallback onDismiss;
  final VoidCallback? onRefresh;
  final double horizontalPadding;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final bg = isError
        ? scheme.errorContainer
        : StyleProgressTheme.successSurface(context);
    final fg = isError
        ? scheme.onErrorContainer
        : StyleProgressTheme.onSuccessSurface(context);

    return Padding(
      padding: EdgeInsets.fromLTRB(
        horizontalPadding,
        FansivibeSpacing.xs,
        horizontalPadding,
        0,
      ),
      child: Container(
        padding: const EdgeInsets.symmetric(
          horizontal: FansivibeSpacing.sm + 4,
          vertical: FansivibeSpacing.xs + 2,
        ),
        decoration: BoxDecoration(
          color: bg,
          borderRadius: FansivibeRadius.smBorder,
        ),
        child: Row(
          children: [
            Expanded(
              child: Text(
                message,
                style: Theme.of(
                  context,
                ).textTheme.labelSmall?.copyWith(color: fg),
              ),
            ),
            if (onRefresh != null)
              TextButton(onPressed: onRefresh, child: const Text('Refresh')),
            IconButton(
              visualDensity: VisualDensity.compact,
              tooltip: 'Dismiss message',
              onPressed: onDismiss,
              icon: Icon(Icons.close_rounded, size: 16, color: fg),
            ),
          ],
        ),
      ),
    );
  }
}
