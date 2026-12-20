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
  Widget build(BuildContext context) => SingleChildScrollView(
    scrollDirection: Axis.horizontal,
    child: Row(
      children: [
        Padding(
          padding: const EdgeInsets.only(right: 8),
          child: WardrobeCategoryCard(
            category: 'all',
            label: 'All',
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
              count: items.where((i) => i.category == category.id).length,
              selected: selected == category.id,
              onTap: () => onCategory(category.id),
            ),
          ),
      ],
    ),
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
          padding: const EdgeInsets.all(16),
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
              const SizedBox(height: 12),
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  for (var n = 0; n < slots.length; n++) ...[
                    if (n > 0) const SizedBox(width: 8),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          ClipRRect(
                            borderRadius: FansivibeRadius.mdBorder,
                            child: AspectRatio(
                              aspectRatio: .86,
                              child: ColoredBox(
                                color: Colors.white,
                                child: pieces[n] != null
                                    ? WardrobeItemImage(
                                        item: pieces[n]!,
                                        fit: BoxFit.contain,
                                      )
                                    : !isNew
                                    ? const Center(
                                        child: Icon(
                                          Icons.add_circle_outline,
                                          color: FansivibeColors.secondary,
                                        ),
                                      )
                                    : WardrobeIllustration(
                                        category: slots[n],
                                        color: FansivibeColors.secondary,
                                        padding: 8,
                                      ),
                              ),
                            ),
                          ),
                          const SizedBox(height: 5),
                          Text(
                            pieces[n]?.name ??
                                (isNew ? 'Example' : 'Add a piece'),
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
              const SizedBox(height: 16),
              Text(
                isNew
                    ? 'More style. Less guesswork.'
                    : ready
                    ? 'Your next look.'
                    : 'Build your next look.',
                style: text.headlineSmall,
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
              const SizedBox(height: 12),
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
                  child: OutlinedButton(
                    onPressed: onScan,
                    child: const Text('Scan an outfit with AI'),
                  ),
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 24),
        Row(
          children: [
            Expanded(child: Text('My collection', style: text.titleLarge)),
            TextButton(onPressed: onClothes, child: const Text('View all')),
          ],
        ),
        const SizedBox(height: 8),
        WardrobeCategoryStrip(
          items: items,
          onCategory: onCategory,
          categories: categories,
        ),
        const SizedBox(height: 24),
        Text('What would you like to do?', style: text.titleLarge),
        const SizedBox(height: 12),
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
        const SizedBox(height: 16),
        Text(
          styleType == null || styleType!.isEmpty
              ? 'Style not set'
              : styleType!,
          style: text.bodySmall,
        ),
        if (isNew)
          const Text(
            'Getting started · Add a top, bottoms and footwear you own.',
          ),
        if (!isNew)
          SizedBox(
            width: double.infinity,
            child: OutlinedButton.icon(
              onPressed: () => onAction(4),
              icon: const Icon(Icons.insights),
              label: const Text('Wardrobe insights'),
            ),
          ),
      ],
    );
  }
}
