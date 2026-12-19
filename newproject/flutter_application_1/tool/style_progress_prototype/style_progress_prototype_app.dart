import 'package:fansivibe/shared/theme/fansivibe_layout.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:flutter/material.dart';
import 'prototype_models.dart';
import 'prototype_theme.dart';
import 'sections/goals_section.dart';
import 'sections/habits_section.dart';
import 'sections/journey_section.dart';
import 'sections/overview_section.dart';

class StyleProgressPrototypeApp extends StatefulWidget {
  const StyleProgressPrototypeApp({
    super.key,
    this.initialSection = 0,
    this.initialPreset = PrototypeUserPreset.returningUser,
    this.initialDarkMode = false,
    this.showPrototypeControls = true,
  });

  final int initialSection;
  final PrototypeUserPreset initialPreset;
  final bool initialDarkMode;
  final bool showPrototypeControls;

  @override
  State<StyleProgressPrototypeApp> createState() =>
      _StyleProgressPrototypeAppState();
}

class _StyleProgressPrototypeAppState extends State<StyleProgressPrototypeApp> {
  late final StyleProgressPrototypeController _controller =
      StyleProgressPrototypeController(initialPreset: widget.initialPreset);
  final ScrollController _scrollController = ScrollController();
  late int _section = widget.initialSection.clamp(0, 3);
  late bool _darkMode = widget.initialDarkMode;

  static const _sections = ['Overview', 'Goals', 'Habits', 'Journey'];

  void _selectSection(int idx) {
    setState(() => _section = idx);
    if (_scrollController.hasClients) {
      _scrollController.jumpTo(0);
    }
  }

  @override
  void dispose() {
    _scrollController.dispose();
    _controller.dispose();
    super.dispose();
  }

  void _openStylistPreview(BuildContext context, String? draft) {
    final ctrl = TextEditingController(text: draft ?? '');
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => Padding(
        padding: EdgeInsets.fromLTRB(
          FansivibeSpacing.lg,
          FansivibeSpacing.lg,
          FansivibeSpacing.lg,
          MediaQuery.viewInsetsOf(ctx).bottom + FansivibeSpacing.lg,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'AI Stylist Draft Handoff',
              style: Theme.of(ctx).textTheme.titleLarge,
            ),
            const SizedBox(height: FansivibeSpacing.xs),
            Text(
              'This editable draft opens in the AI Stylist without sending automatically.',
              style: Theme.of(ctx).textTheme.bodyMedium,
            ),
            const SizedBox(height: FansivibeSpacing.md),
            TextField(
              controller: ctrl,
              maxLines: 3,
              decoration: const InputDecoration(labelText: 'Editable draft'),
            ),
            const SizedBox(height: FansivibeSpacing.md),
            FilledButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: const Text('Close preview'),
            ),
          ],
        ),
      ),
    ).whenComplete(ctrl.dispose);
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Style Progress Prototype (H06-R3)',
      debugShowCheckedModeBanner: false,
      theme: PrototypeTheme.light,
      darkTheme: PrototypeTheme.dark,
      themeMode: _darkMode ? ThemeMode.dark : ThemeMode.light,
      home: Builder(
        builder: (context) => Scaffold(
          appBar: AppBar(
            title: const Text('Style Progress'),
            actions: [
              if (widget.showPrototypeControls)
                IconButton(
                  tooltip: _darkMode
                      ? 'Switch to light theme'
                      : 'Switch to dark theme',
                  onPressed: () => setState(() => _darkMode = !_darkMode),
                  icon: Icon(
                    _darkMode
                        ? Icons.light_mode_outlined
                        : Icons.dark_mode_outlined,
                  ),
                ),
              IconButton(
                tooltip: 'Refresh progress',
                onPressed: _controller.retry,
                icon: const Icon(Icons.refresh_rounded),
              ),
            ],
          ),
          body: SafeArea(
            child: ListenableBuilder(
              listenable: _controller,
              builder: (context, _) {
                final scheme = Theme.of(context).colorScheme;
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
                            if (widget.showPrototypeControls)
                              Container(
                                color: scheme.surfaceContainerLow,
                                padding: EdgeInsets.symmetric(
                                  horizontal: horizontalPadding,
                                  vertical: FansivibeSpacing.xs + 2,
                                ),
                                child: SingleChildScrollView(
                                  scrollDirection: Axis.horizontal,
                                  child: Row(
                                    children: [
                                      Text(
                                        'State:',
                                        style: Theme.of(
                                          context,
                                        ).textTheme.labelSmall,
                                      ),
                                      const SizedBox(
                                        width: FansivibeSpacing.xs,
                                      ),
                                      for (final p
                                          in PrototypeUserPreset.values) ...[
                                        ChoiceChip(
                                          label: Text(p.label),
                                          selected: _controller.preset == p,
                                          onSelected: (_) =>
                                              _controller.selectPreset(p),
                                        ),
                                        const SizedBox(width: 6),
                                      ],
                                    ],
                                  ),
                                ),
                              ),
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
                                      selected: _section == idx,
                                      onSelected: (_) => _selectSection(idx),
                                    ),
                                ],
                              ),
                            ),
                            if (_controller.statusBanner != null)
                              Padding(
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
                                    color: PrototypeTheme.successSurface(
                                      context,
                                    ),
                                    borderRadius: FansivibeRadius.smBorder,
                                  ),
                                  child: Row(
                                    children: [
                                      Expanded(
                                        child: Text(
                                          _controller.statusBanner!,
                                          style: Theme.of(context)
                                              .textTheme
                                              .labelSmall
                                              ?.copyWith(
                                                color:
                                                    PrototypeTheme.onSuccessSurface(
                                                      context,
                                                    ),
                                              ),
                                        ),
                                      ),
                                      IconButton(
                                        visualDensity: VisualDensity.compact,
                                        tooltip: 'Dismiss message',
                                        onPressed: _controller.clearBanner,
                                        icon: const Icon(
                                          Icons.close_rounded,
                                          size: 16,
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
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
                                      key: ValueKey(_section),
                                      child: switch (_section) {
                                        0 => OverviewSection(
                                          controller: _controller,
                                          onNavigateSection: _selectSection,
                                          onOpenStylist: (draft) =>
                                              _openStylistPreview(
                                                context,
                                                draft,
                                              ),
                                        ),
                                        1 => GoalsSection(
                                          controller: _controller,
                                          onNavigateSection: _selectSection,
                                          onOpenStylist: (draft) =>
                                              _openStylistPreview(
                                                context,
                                                draft,
                                              ),
                                        ),
                                        2 => HabitsSection(
                                          controller: _controller,
                                        ),
                                        _ => JourneySection(
                                          controller: _controller,
                                          onNavigateSection: _selectSection,
                                          onOpenStylist: (draft) =>
                                              _openStylistPreview(
                                                context,
                                                draft,
                                              ),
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
        ),
      ),
    );
  }
}
