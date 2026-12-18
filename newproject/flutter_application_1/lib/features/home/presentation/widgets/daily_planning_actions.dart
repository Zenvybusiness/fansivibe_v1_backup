import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/curated_outfit_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';

const dailyOccasions = <String, String>{
  'casual': 'Casual',
  'business': 'Office',
  'date': 'Date',
  'formal': 'Wedding or formal event',
  'party': 'Party',
  'travel': 'Travel',
};

class DailyPlanningActions extends StatelessWidget {
  const DailyPlanningActions({
    super.key,
    this.showScan = true,
    this.occasionLabel = 'Where are you heading?',
  });

  final bool showScan;
  final String occasionLabel;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: FansivibeSpacing.md),
    child: Wrap(
      spacing: FansivibeSpacing.sm,
      runSpacing: FansivibeSpacing.xs,
      children: [
        OutlinedButton(
          onPressed: () => _open(context),
          child: Text(occasionLabel),
        ),
        OutlinedButton(
          onPressed: () => _open(context, tomorrow: true),
          child: const Text('Plan tomorrow'),
        ),
        if (showScan)
          TextButton(
            onPressed: () => context.pushNamed(RouteNames.scanOutfit),
            child: const Text('What would you improve?'),
          ),
      ],
    ),
  );

  void _open(BuildContext context, {bool tomorrow = false}) {
    final now = DateTime.now();
    // Calendar arithmetic remains correct on a local clock-change day.
    final day = tomorrow ? DateTime(now.year, now.month, now.day + 1) : null;
    final router = GoRouter.maybeOf(context);
    final account = AuthSession.authVersion.value;
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useRootNavigator: true,
      showDragHandle: true,
      useSafeArea: true,
      builder: (sheetContext) => _PlanningSheet(
        day: day,
        onUseWardrobe:
            router != null &&
                day == null &&
                AuthSession.isAuthenticated &&
                occasionLabel == 'Where are you heading?'
            ? (occasion) {
                Navigator.of(sheetContext).pop();
                if (account == AuthSession.authVersion.value) {
                  router.pushNamed(RouteNames.dailyOutfit, extra: occasion);
                }
              }
            : null,
        onAddEvent: router != null && AuthSession.isAuthenticated && day != null
            ? () {
                Navigator.of(sheetContext).pop();
                if (account == AuthSession.authVersion.value) {
                  router.pushNamed(RouteNames.eventAdd, extra: day);
                }
              }
            : null,
      ),
    );
  }
}

class _PlanningSheet extends StatefulWidget {
  const _PlanningSheet({this.day, this.onAddEvent, this.onUseWardrobe});

  final DateTime? day;
  final VoidCallback? onAddEvent;
  final ValueChanged<String>? onUseWardrobe;

  @override
  State<_PlanningSheet> createState() => _PlanningSheetState();
}

class _PlanningSheetState extends State<_PlanningSheet> {
  String? _occasion;
  bool? _polished;

  CuratedExample get _example {
    if (_occasion == 'formal' || _occasion == 'party') {
      return CuratedExample.celebration;
    }
    final polished =
        _polished ?? (_occasion == 'business' || _occasion == 'date');
    return polished ? CuratedExample.softContrast : CuratedExample.cityLayers;
  }

  @override
  Widget build(BuildContext context) {
    final day = widget.day;
    return FractionallySizedBox(
      heightFactor: 0.9,
      child: ListView(
        padding: const EdgeInsets.all(FansivibeSpacing.lg),
        children: [
          Text(
            day == null
                ? 'Where are you heading?'
                : 'Tomorrow · ${MaterialLocalizations.of(context).formatMediumDate(day)}',
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: FansivibeSpacing.sm),
          Text(
            day == null
                ? 'Use this outfit as a starting point. Choose an occasion if you like.'
                : 'Explore an outfit for tomorrow. Only a dated event is saved.',
          ),
          const SizedBox(height: FansivibeSpacing.md),
          Wrap(
            spacing: FansivibeSpacing.sm,
            children: [
              for (final entry in dailyOccasions.entries)
                FilterChip(
                  label: Text(entry.value),
                  selected: _occasion == entry.key,
                  onSelected: (selected) => setState(() {
                    _occasion = selected ? entry.key : null;
                    _polished = null;
                  }),
                ),
            ],
          ),
          if (_occasion != 'formal' && _occasion != 'party')
            Wrap(
              spacing: FansivibeSpacing.sm,
              children: [
                for (final polished in [false, true])
                  ChoiceChip(
                    label: Text(polished ? 'More polished' : 'Quick & casual'),
                    selected: _polished == polished,
                    onSelected: (selected) =>
                        setState(() => _polished = selected ? polished : null),
                  ),
              ],
            ),
          const SizedBox(height: FansivibeSpacing.md),
          CuratedOutfitCard(example: _example),
          if (widget.onUseWardrobe case final useWardrobe?)
            if (_occasion case final occasion?)
              TextButton(
                onPressed: () => useWardrobe(occasion),
                child: const Text('Find a look in my wardrobe'),
              ),
          if (widget.onAddEvent != null)
            TextButton(
              onPressed: widget.onAddEvent,
              child: const Text('Add a dated event'),
            ),
          ExpansionTile(
            title: const Text('Style tip of the day'),
            children: [
              ListTile(
                title: Text(switch (_example) {
                  CuratedExample.cityLayers => 'Repeat one color',
                  CuratedExample.softContrast => 'Give the shoes some space',
                  CuratedExample.celebration => 'Let the kurta carry the color',
                }),
                subtitle: Text(switch (_example) {
                  CuratedExample.cityLayers =>
                    'Echo a light tee with light shoes to tie a dark outfit together.',
                  CuratedExample.softContrast =>
                    'Try a clean hem above the loafers so the shoe shape stays visible.',
                  CuratedExample.celebration =>
                    'Ivory trousers and brown shoes keep the rest of the palette quiet.',
                }),
              ),
            ],
          ),
          const ExpansionTile(
            title: Text('One item, three looks'),
            subtitle: Text('Start with a navy overshirt'),
            children: [
              ListTile(
                title: Text('Casual'),
                subtitle: Text(
                  'Cream tee, charcoal trousers and light trainers.',
                ),
              ),
              ListTile(
                title: Text('Relaxed office'),
                subtitle: Text(
                  'Fine gray knit, stone chinos and brown loafers.',
                ),
              ),
              ListTile(
                title: Text('Dinner'),
                subtitle: Text(
                  'Black tee, dark straight jeans and black boots.',
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
