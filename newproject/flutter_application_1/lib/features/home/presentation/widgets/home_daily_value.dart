import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/router/route_names.dart';
import '../../../../features/wardrobe/domain/wardrobe_styling_context.dart';
import '../../../../shared/components/fansi_editorial.dart';
import '../../../../shared/theme/fansivibe_radius.dart';
import '../../domain/home_experience.dart';
import '../../today_look.dart';
import '../home_daily_controller.dart';
import 'look_details.dart';

Widget _photo(String? url) {
  const placeholder = Center(child: Icon(Icons.checkroom_outlined, size: 42));
  if (url == null || url.isEmpty) return placeholder;
  if (url.startsWith('assets/')) {
    return Image.asset(
      url,
      fit: BoxFit.cover,
      errorBuilder: (_, _, _) => placeholder,
    );
  }
  if (Uri.tryParse(url)?.scheme != 'https') return placeholder;
  return Image.network(
    url,
    fit: BoxFit.cover,
    errorBuilder: (_, _, _) => placeholder,
  );
}

class DailyValue extends StatelessWidget {
  const DailyValue({
    super.key,
    required this.daily,
    required this.model,
    required this.onChanged,
    required this.retry,
  });
  final HomeDailyController daily;
  final HomeExperience model;
  final VoidCallback onChanged, retry;

  void _details(BuildContext context, TodayLook look) {
    final epoch = model.customer.epoch;
    daily.check(look);
    showModalBottomSheet<void>(
      context: context,
      useSafeArea: true,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (sheet) => ListenableBuilder(
        listenable: daily,
        builder: (_, _) {
          if (daily.customer().epoch != epoch ||
              !identical(daily.result?.look, look)) {
            return const SafeArea(
              child: ListTile(
                title: Text('Return to Home for your current look.'),
              ),
            );
          }
          final colors = Theme.of(sheet).colorScheme;
          final compactViewport =
              MediaQuery.textScalerOf(sheet).scale(16) > 22 ||
              MediaQuery.sizeOf(sheet).height < 600;
          final detailsWidget = LookDetails(
            look: look,
            title: look.title,
            source: 'From your wardrobe',
          );
          final actionsWidget = Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (daily.error != null) ...[
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Text(
                    daily.error!,
                    style: Theme.of(
                      sheet,
                    ).textTheme.bodyMedium?.copyWith(color: colors.error),
                  ),
                ),
              ],
              if (daily.checking || daily.saving)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 8),
                  child: LinearProgressIndicator(),
                )
              else if (!daily.checked)
                SizedBox(
                  width: double.infinity,
                  child: TextButton(
                    onPressed: () => daily.check(look),
                    child: const Text('Retry saved status'),
                  ),
                )
              else if (compactViewport) ...[
                OutlinedButton(
                  onPressed: () {
                    if (daily.customer().epoch != epoch ||
                        !identical(daily.result?.look, look)) {
                      return;
                    }
                    Navigator.pop(sheet);
                    context.pushNamed(
                      RouteNames.dailyOutfit,
                      extra: (look: look, epoch: epoch, savedId: daily.savedId),
                    );
                  },
                  child: const Text('Try This Look'),
                ),
                const SizedBox(height: 10),
                FilledButton(
                  onPressed: () async {
                    await daily.toggle(look);
                    if (context.mounted &&
                        daily.customer().epoch == epoch &&
                        daily.error == null) {
                      onChanged();
                    }
                  },
                  child: Text(
                    daily.savedId == null
                        ? 'Save Look'
                        : 'Remove from Saved Looks',
                  ),
                ),
              ] else
                Row(
                  children: [
                    Expanded(
                      child: OutlinedButton(
                        onPressed: () {
                          if (daily.customer().epoch != epoch ||
                              !identical(daily.result?.look, look)) {
                            return;
                          }
                          Navigator.pop(sheet);
                          context.pushNamed(
                            RouteNames.dailyOutfit,
                            extra: (
                              look: look,
                              epoch: epoch,
                              savedId: daily.savedId,
                            ),
                          );
                        },
                        child: const Text('Try This Look'),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: FilledButton(
                        onPressed: () async {
                          await daily.toggle(look);
                          if (context.mounted &&
                              daily.customer().epoch == epoch &&
                              daily.error == null) {
                            onChanged();
                          }
                        },
                        child: Text(
                          daily.savedId == null
                              ? 'Save Look'
                              : 'Remove from Saved Looks',
                        ),
                      ),
                    ),
                  ],
                ),
              const SizedBox(height: 6),
              Wrap(
                alignment: WrapAlignment.spaceEvenly,
                spacing: 8,
                runSpacing: 4,
                children: [
                  TextButton(
                    onPressed: look.selectedItemIds.isEmpty
                        ? null
                        : () {
                            Navigator.pop(sheet);
                            context.pushNamed(
                              RouteNames.buildOutfit,
                              extra: <String, String>{
                                'preferredItemId': look.selectedItemIds.first,
                                if (look.occasion != null)
                                  'occasion': look.occasion!,
                              },
                            );
                          },
                    child: const Text('Build around one piece'),
                  ),
                  TextButton(
                    onPressed: () {
                      Navigator.pop(sheet);
                      final weatherCode = look.weather?.conditionCode?.trim();
                      context.pushNamed(
                        RouteNames.wardrobe,
                        extra: WardrobeStylingContext(
                          requiredItemIds: look.selectedItemIds,
                          occasion: look.occasion,
                          weatherContext:
                              (weatherCode == null || weatherCode.isEmpty)
                              ? null
                              : weatherCode,
                          returnDestination: RouteNames.home,
                        ).toRouteExtra(),
                      );
                    },
                    child: const Text('Open wardrobe'),
                  ),
                ],
              ),
            ],
          );

          return FractionallySizedBox(
            heightFactor: .88,
            child: SafeArea(
              top: false,
              child: compactViewport
                  ? SingleChildScrollView(
                      padding: const EdgeInsets.fromLTRB(20, 4, 20, 24),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          detailsWidget,
                          const SizedBox(height: 20),
                          Divider(height: 1, color: colors.outlineVariant),
                          const SizedBox(height: 16),
                          actionsWidget,
                        ],
                      ),
                    )
                  : Column(
                      children: [
                        Expanded(
                          child: SingleChildScrollView(
                            padding: const EdgeInsets.fromLTRB(20, 4, 20, 16),
                            child: detailsWidget,
                          ),
                        ),
                        Divider(height: 1, color: colors.outlineVariant),
                        Padding(
                          padding: const EdgeInsets.fromLTRB(20, 12, 20, 12),
                          child: actionsWidget,
                        ),
                      ],
                    ),
            ),
          );
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final look = daily.eligible(model.context);
    if (daily.loading ||
        (daily.result?.look != null &&
            (model.context?.profileAvailability ==
                    HomeDependencyAvailability.notRequested ||
                model.context?.profileAvailability ==
                    HomeDependencyAvailability.loading))) {
      return const LinearProgressIndicator(
        semanticsLabel: "Loading today's look",
      );
    }
    if (look == null) {
      final empty = daily.result?.noneAvailable == true;
      final partial =
          daily.result?.look != null &&
          model.context?.profileAvailability ==
              HomeDependencyAvailability.ready;
      return FansiActionRow(
        icon: Icons.checkroom_outlined,
        title: empty
            ? 'No daily combination available'
            : partial
            ? 'Daily look needs more information'
            : "Today's Look unavailable",
        subtitle: empty
            ? 'Build an outfit'
            : partial
            ? 'Review your style preferences'
            : 'Retry daily look',
        onTap: () {
          if (empty) {
            context.pushNamed(RouteNames.buildOutfit);
          } else if (partial) {
            context.pushNamed(RouteNames.profilePreferences);
          } else {
            retry();
          }
        },
      );
    }
    void open() => _details(context, look);
    if (!model.dailyPrimary) {
      return FansiActionRow(
        icon: Icons.checkroom_outlined,
        title: "Today's Look",
        subtitle: 'View Look · ${look.title}',
        onTap: open,
      );
    }
    final images = look.components
        .map((c) => c.imageUrl)
        .whereType<String>()
        .where((s) => s.isNotEmpty)
        .take(3);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Wrap(
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text("Today's Look", style: Theme.of(context).textTheme.titleLarge),
            TextButton(onPressed: open, child: const Text('View Look')),
          ],
        ),
        FansiEditorialHero(
          image: images.isEmpty
              ? _photo(look.imageUrl)
              : Row(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    for (final url in images) Expanded(child: _photo(url)),
                  ],
                ),
          title: look.title,
          subtitle: 'From your wardrobe',
          onTap: open,
        ),
        if (images.isEmpty && look.imageUrl == null)
          Text(look.components.map((p) => p.name).join(' · ')),
      ],
    );
  }
}

class HomeInspiration extends StatelessWidget {
  const HomeInspiration({super.key, required this.daily, required this.open});
  final HomeDailyController daily;
  final VoidCallback open;
  @override
  Widget build(BuildContext context) {
    final items = <HomePreview>[
      daily.curated ??
          (
            title: 'City layers',
            lookId: null,
            label: 'Curated Looks',
            image: 'assets/images/wp1_city_layers_v1_768.webp',
          ),
      daily.trend ??
          (
            title: 'Fluid Wool',
            lookId: null,
            label: 'Seasonal curation',
            image: 'assets/images/discover_item_wool_coat.jpg',
          ),
    ];
    return LayoutBuilder(
      builder: (context, limits) {
        final wide =
            MediaQuery.textScalerOf(context).scale(16) > 22 ||
            limits.maxWidth < 300;
        return Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            for (final item in items)
              SizedBox(
                width: wide ? limits.maxWidth : (limits.maxWidth - 12) / 2,
                child: Semantics(
                  button: true,
                  hint: item.lookId == null
                      ? 'Browse Discover'
                      : 'Open look details',
                  child: InkWell(
                    onTap: () {
                      if (item.lookId == null) {
                        open();
                        return;
                      }
                      if (daily.customer().authenticated &&
                          identical(item, daily.curated)) {
                        context.pushNamed(
                          RouteNames.lookDetails,
                          extra: item.lookId,
                        );
                      }
                    },
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        if (item.image == null)
                          AspectRatio(
                            aspectRatio: 1.45,
                            child: ColoredBox(
                              color: Theme.of(
                                context,
                              ).colorScheme.surfaceContainerHigh,
                              child: const Icon(
                                Icons.auto_stories_outlined,
                                size: 36,
                              ),
                            ),
                          )
                        else
                          ClipRRect(
                            borderRadius: FansivibeRadius.smdBorder,
                            child: AspectRatio(
                              aspectRatio: 1.45,
                              child: _photo(item.image),
                            ),
                          ),
                        const SizedBox(height: 6),
                        Text(
                          item.label,
                          style: Theme.of(context).textTheme.labelMedium,
                        ),
                        Text(
                          item.title,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: Theme.of(context).textTheme.titleSmall,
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
}

class HomeActivity extends StatelessWidget {
  const HomeActivity({super.key, required this.daily});
  final HomeDailyController daily;
  @override
  Widget build(BuildContext context) => ExpansionTile(
    key: ValueKey(daily.generation),
    title: const Text('Activity history'),
    onExpansionChanged: (open) {
      if (open && !daily.historyRequested) daily.loadHistory();
    },
    children: [
      if (daily.historyLoading)
        const LinearProgressIndicator()
      else if (daily.historyRequested) ...[
        if (daily.streak case final days?)
          ListTile(
            title: Text('Styled-day streak · $days days'),
            subtitle: const Text('Separate from scheduled routine check-ins.'),
          ),
        if (daily.weeks case final weeks?) ...[
          const Text('Recent activity · up to 12 weeks'),
          if (weeks.isEmpty) const Text('No weekly records in this period.'),
          for (final w in weeks)
            ListTile(
              title: Text(w.period),
              subtitle: Text(
                '${w.days} styled days · ${w.signals} activity signals',
              ),
            ),
        ],
        if (daily.weeks == null || daily.streak == null)
          TextButton(
            onPressed: daily.loadHistory,
            child: const Text('Some activity unavailable. Retry'),
          ),
      ],
      TextButton(
        onPressed: () => context.goNamed(RouteNames.wardrobe),
        child: const Text('Weekly wear recap in Wardrobe'),
      ),
    ],
  );
}
