import 'package:flutter/material.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_presentation.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_widgets.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';

enum WardrobeSection { overview, clothes, outfits }

class WardrobeNavigationHeader extends StatelessWidget {
  const WardrobeNavigationHeader({
    super.key,
    required this.section,
    required this.onSection,
    required this.onAdd,
  });
  final WardrobeSection section;
  final ValueChanged<WardrobeSection> onSection;
  final VoidCallback onAdd;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'FANSIVIBE / MY LOOKS',
          style: text.labelSmall?.copyWith(
            color: FansivibeColors.primary,
            letterSpacing: 1.2,
          ),
        ),
        const SizedBox(height: 6),
        Row(
          children: [
            Expanded(child: Text('My Wardrobe', style: text.headlineMedium)),
            IconButton.filled(
              tooltip: 'Add clothes',
              onPressed: onAdd,
              style: IconButton.styleFrom(
                backgroundColor: FansivibeColors.primary,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(
                  borderRadius: FansivibeRadius.smdBorder,
                ),
              ),
              icon: const Icon(Icons.add),
            ),
          ],
        ),
        Text('Your clothes. Endless possibilities.', style: text.bodyMedium),
        const SizedBox(height: 12),
        Row(
          children: [
            for (final tab in WardrobeSection.values)
              Expanded(
                child: Semantics(
                  selected: section == tab,
                  child: TextButton(
                    style: TextButton.styleFrom(
                      minimumSize: const Size(0, 48),
                      padding: const EdgeInsets.symmetric(horizontal: 2),
                      shape: const RoundedRectangleBorder(),
                      foregroundColor: section == tab
                          ? FansivibeColors.primary
                          : FansivibeColors.secondary,
                    ),
                    onPressed: () => onSection(tab),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(switch (tab) {
                          WardrobeSection.overview => 'Overview',
                          WardrobeSection.clothes => 'My clothes',
                          WardrobeSection.outfits => 'Outfits',
                        }, textAlign: TextAlign.center),
                        const SizedBox(height: 4),
                        Container(
                          height: 2,
                          width: 28,
                          color: section == tab
                              ? FansivibeColors.primary
                              : Colors.transparent,
                        ),
                      ],
                    ),
                  ),
                ),
              ),
          ],
        ),
        const Divider(height: 1),
      ],
    );
  }
}

class WardrobeCategoryStrip extends StatelessWidget {
  const WardrobeCategoryStrip({
    super.key,
    required this.items,
    required this.onCategory,
    this.selected,
    this.categories,
  });
  final List<WardrobeItemData> items;
  final ValueChanged<String> onCategory;
  final String? selected;
  final List<WardrobeCategory>? categories;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final cardWidth = ((constraints.maxWidth - 32) / 5).clamp(80.0, 92.0);
      return SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: Row(
          children: [
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: WardrobeCategoryCard(
                category: 'all',
                label: 'All',
                width: cardWidth,
                count: items.length,
                selected: selected == 'all',
                onTap: () => onCategory('all'),
              ),
            ),
            for (final category
                in categories ??
                    [
                      for (final c in AddItemConfig.categories)
                        WardrobeCategory(
                          id: c.wardrobeCategoryId,
                          name: c.name,
                          iconName: 'checkroom_outlined',
                        ),
                    ])
              Padding(
                padding: const EdgeInsets.only(right: 8),
                child: WardrobeCategoryCard(
                  category: category.id,
                  label: category.name,
                  width: cardWidth,
                  count: items.where((i) => i.category == category.id).length,
                  selected: selected == category.id,
                  onTap: () => onCategory(category.id),
                ),
              ),
          ],
        ),
      );
    },
  );
}

class WardrobeOverview extends StatelessWidget {
  const WardrobeOverview({
    super.key,
    required this.items,
    required this.onAdd,
    required this.onScan,
    required this.onClothes,
    required this.onCategory,
    required this.onItem,
    required this.onAction,
    this.categories,
    this.styleType,
  });
  final List<WardrobeItemData> items;
  final VoidCallback onAdd;
  final VoidCallback onScan;
  final VoidCallback onClothes;
  final ValueChanged<String> onCategory;
  final ValueChanged<String> onItem;
  final ValueChanged<int> onAction;
  final List<WardrobeCategory>? categories;
  final String? styleType;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    const slots = ['tops', 'bottoms', 'footwear'];
    final pieces = [
      for (final slot in slots)
        items.where((i) => i.category == slot).firstOrNull,
    ];
    final isNew = items.isEmpty;
    final ready = pieces[0] != null && pieces[1] != null;
    const actions = [
      (
        'Match my clothes',
        'Find what works together.',
        Icons.compare_arrows_rounded,
      ),
      (
        'Outfit Studio',
        'Create and customize.',
        Icons.dashboard_customize_outlined,
      ),
      (
        'Recreate a look',
        'Make inspiration yours.',
        Icons.auto_awesome_outlined,
      ),
      ('Plan an occasion', 'Prepare what to wear.', Icons.event_outlined),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: FansivibeColors.surfaceContainerLow,
            borderRadius: FansivibeRadius.baseBorder,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                isNew
                    ? 'YOUR SMART WARDROBE'
                    : ready
                    ? 'FROM YOUR COLLECTION'
                    : 'BUILD YOUR COLLECTION',
                style: text.labelSmall?.copyWith(
                  color: FansivibeColors.primary,
                  letterSpacing: 1,
                ),
              ),
              const SizedBox(height: 8),
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  for (var n = 0; n < slots.length; n++) ...[
                    if (n > 0) const SizedBox(width: 8),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Container(
                            foregroundDecoration: BoxDecoration(
                              borderRadius: FansivibeRadius.mdBorder,
                              border: pieces[n] == null && !isNew
                                  ? Border.all(color: FansivibeColors.primary)
                                  : null,
                            ),
                            child: ClipRRect(
                              borderRadius: FansivibeRadius.mdBorder,
                              child: AspectRatio(
                                aspectRatio: 1.12,
                                child: DecoratedBox(
                                  decoration: BoxDecoration(
                                    color: Colors.white,
                                  ),
                                  child: pieces[n] != null
                                      ? WardrobeItemImage(
                                          item: pieces[n]!,
                                          fit: BoxFit.contain,
                                        )
                                      : !isNew
                                      ? Column(
                                          mainAxisAlignment:
                                              MainAxisAlignment.center,
                                          children: [
                                            const Icon(
                                              Icons.add_circle_outline,
                                              color: FansivibeColors.primary,
                                            ),
                                            const SizedBox(height: 4),
                                            Text(
                                              'Add ${slots[n] == 'tops'
                                                  ? 'top'
                                                  : slots[n] == 'bottoms'
                                                  ? 'bottom'
                                                  : 'footwear'}',
                                              style: text.labelSmall,
                                              textAlign: TextAlign.center,
                                            ),
                                          ],
                                        )
                                      : WardrobeIllustration(
                                          category: slots[n],
                                          color: FansivibeColors.secondary,
                                          padding: 8,
                                        ),
                                ),
                              ),
                            ),
                          ),
                          const SizedBox(height: 5),
                          Text(
                            pieces[n]?.name ??
                                (isNew
                                    ? 'Example ${slots[n] == 'tops'
                                          ? 'top'
                                          : slots[n] == 'bottoms'
                                          ? 'bottom'
                                          : 'footwear'}'
                                    : ''),
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: text.bodySmall?.copyWith(
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          Text(
                            slots[n] == 'tops'
                                ? 'Top'
                                : slots[n] == 'bottoms'
                                ? 'Bottom'
                                : 'Footwear',
                            style: text.bodySmall,
                          ),
                        ],
                      ),
                    ),
                  ],
                ],
              ),
              const SizedBox(height: 10),
              Text(
                isNew
                    ? 'More style. Less guesswork.'
                    : ready
                    ? 'Your next look.'
                    : 'Build your next look.',
                style: text.headlineMedium,
              ),
              const SizedBox(height: 6),
              Text(
                isNew
                    ? 'Illustrative examples. Add your clothes to start building looks.'
                    : ready
                    ? 'A starting combination from your recorded clothes.'
                    : 'Add the missing pieces to build your collection.',
                style: text.bodyMedium,
              ),
              const SizedBox(height: 10),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: ready ? () => onAction(5) : onAdd,
                  child: Text(ready ? 'Style this outfit' : 'Add my clothes'),
                ),
              ),
              if (!ready) ...[
                const SizedBox(height: 6),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton.icon(
                    onPressed: onScan,
                    icon: const Icon(Icons.center_focus_strong_outlined),
                    label: const Text('Scan an outfit with AI'),
                  ),
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 14),
        Row(
          children: [
            Expanded(child: Text('My collection', style: text.titleLarge)),
            TextButton.icon(
              onPressed: onClothes,
              label: const Text('View all'),
              icon: const Icon(Icons.chevron_right),
              iconAlignment: IconAlignment.end,
            ),
          ],
        ),
        const SizedBox(height: 8),
        WardrobeCategoryStrip(
          items: items,
          onCategory: onCategory,
          categories: categories,
        ),
        const SizedBox(height: 16),
        Text(
          'What would you like to do?',
          style: text.headlineMedium?.copyWith(fontSize: 23),
        ),
        const SizedBox(height: 12),
        LayoutBuilder(
          builder: (context, constraints) {
            if (constraints.maxWidth < 410) {
              return Column(
                children: [
                  for (var index = 0; index < actions.length; index++) ...[
                    if (index > 0) const SizedBox(height: 8),
                    SizedBox(
                      width: double.infinity,
                      child: WardrobeActionCard(
                        title: actions[index].$1,
                        subtitle: actions[index].$2,
                        icon: actions[index].$3,
                        onTap: () => onAction(index),
                      ),
                    ),
                  ],
                ],
              );
            }
            return Column(
              children: [
                for (var row = 0; row < 2; row++) ...[
                  if (row > 0) const SizedBox(height: 10),
                  IntrinsicHeight(
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        for (var col = 0; col < 2; col++) ...[
                          if (col > 0) const SizedBox(width: 10),
                          Expanded(
                            child: WardrobeActionCard(
                              title: actions[row * 2 + col].$1,
                              subtitle: actions[row * 2 + col].$2,
                              icon: actions[row * 2 + col].$3,
                              onTap: () => onAction(row * 2 + col),
                            ),
                          ),
                        ],
                      ],
                    ),
                  ),
                ],
              ],
            );
          },
        ),
        const SizedBox(height: 16),
        Material(
          color: FansivibeColors.surfaceContainerLow,
          borderRadius: FansivibeRadius.baseBorder,
          child: InkWell(
            borderRadius: FansivibeRadius.baseBorder,
            onTap: isNew ? onAdd : () => onAction(4),
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  Icon(
                    isNew ? Icons.spa_outlined : Icons.insights_outlined,
                    color: FansivibeColors.primary,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          isNew
                              ? 'Start with what you own'
                              : 'Wardrobe insights',
                          style: text.titleMedium?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        Text(
                          isNew
                              ? 'Add clothes naturally while solving your styling problems.'
                              : 'Explore your recorded collection and wear activity.',
                          style: text.bodySmall,
                        ),
                      ],
                    ),
                  ),
                  if (!isNew)
                    const Icon(
                      Icons.chevron_right,
                      color: FansivibeColors.primary,
                    ),
                ],
              ),
            ),
          ),
        ),
      ],
    );
  }
}
