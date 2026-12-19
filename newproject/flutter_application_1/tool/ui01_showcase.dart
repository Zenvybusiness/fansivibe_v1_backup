// Standalone Flutter evidence target. No production routes or services.
import 'package:flutter/material.dart';

import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_chip.dart';
import 'package:fansivibe/shared/components/fansi_error_view.dart';
import 'package:fansivibe/shared/components/fansi_hero_card.dart';
import 'package:fansivibe/shared/components/fansi_image_well.dart';
import 'package:fansivibe/shared/components/fansi_loading_view.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';
import 'package:fansivibe/shared/components/section_title.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_layout.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';

void main() => runApp(
  MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: FansivibeTheme.lightTheme,
    home: const FoundationShowcase(),
  ),
);

class FoundationShowcase extends StatefulWidget {
  const FoundationShowcase({super.key});

  @override
  State<FoundationShowcase> createState() => _FoundationShowcaseState();
}

class _FoundationShowcaseState extends State<FoundationShowcase> {
  var selectedTab = 0;
  var selectedFilter = true;

  void _notify() {
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(const SnackBar(content: Text('Example preference saved')));
  }

  Widget _section(String title, Widget child) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      SectionTitle(title: title),
      const SizedBox(height: FansivibeSpacing.sm),
      child,
    ],
  );

  Widget _image(String path, {BoxFit fit = BoxFit.cover}) => Image.asset(
    'assets/images/$path',
    width: double.infinity,
    height: double.infinity,
    fit: fit,
    alignment: Alignment.topCenter,
    errorBuilder: (_, _, _) => const FansiImageWell(
      icon: Icons.image_outlined,
      color: FansivibeColors.primary,
      label: 'Image unavailable',
    ),
  );

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    const destinations = [
      NavigationDestination(icon: Icon(Icons.home_outlined), label: 'Home'),
      NavigationDestination(
        icon: Icon(Icons.explore_outlined),
        label: 'Discover',
      ),
      NavigationDestination(
        icon: Icon(Icons.auto_awesome_outlined),
        label: 'Stylist',
      ),
      NavigationDestination(
        icon: Icon(Icons.checkroom_outlined),
        label: 'Wardrobe',
      ),
      NavigationDestination(icon: Icon(Icons.person_outline), label: 'Profile'),
    ];
    final sections = [
      _section(
        'Editorial imagery',
        FansiHeroCard(
          image: _image('wp1_city_layers_v1_768.webp'),
          title: 'City layers',
          subtitle: 'Bundled editorial inspiration',
        ),
      ),
      _section(
        'Outfit composition',
        FansiHeroCard(
          image: _image('wp3_wardrobe_layers_v1_768.webp', fit: BoxFit.contain),
          title: 'Everyday layers',
          subtitle: 'Illustrative outfit · editorial photograph',
        ),
      ),
      _section(
        'Garments and products',
        GridView.count(
          crossAxisCount: 2,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          mainAxisSpacing: FansivibeSpacing.sm,
          crossAxisSpacing: FansivibeSpacing.sm,
          children: [
            for (final (asset, label) in [
              ('discover_item_wool_coat.jpg', 'Wool coat · sample listing'),
              (
                'discover_item_samba.jpg',
                'Low-profile trainers · sample listing',
              ),
            ])
              FansivibeCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Expanded(
                      flex: 65,
                      child: _image(asset, fit: BoxFit.contain),
                    ),
                    Expanded(
                      flex: 35,
                      child: Center(
                        child: Padding(
                          padding: const EdgeInsets.all(FansivibeSpacing.xs),
                          child: Text(
                            label,
                            textAlign: TextAlign.center,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
      _section(
        'Actions and forms',
        Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const TextField(
              decoration: InputDecoration(
                labelText: 'Search wardrobe',
                prefixIcon: Icon(Icons.search),
              ),
            ),
            const SizedBox(height: FansivibeSpacing.md),
            Wrap(
              spacing: FansivibeSpacing.sm,
              runSpacing: FansivibeSpacing.sm,
              children: [
                FansiChip(
                  label: 'Tops',
                  selected: selectedFilter,
                  onTap: () => setState(() => selectedFilter = !selectedFilter),
                ),
                FansiChip(
                  label: 'Layers',
                  selected: !selectedFilter,
                  onTap: () => setState(() => selectedFilter = !selectedFilter),
                ),
              ],
            ),
            const SizedBox(height: FansivibeSpacing.sm),
            FansiButton.primary(label: 'Build an outfit', onPressed: _notify),
            const SizedBox(height: FansivibeSpacing.sm),
            FansiButton.secondary(
              label: 'Add a garment',
              onPressed: () => showModalBottomSheet<void>(
                context: context,
                builder: (context) => SafeArea(
                  child: Padding(
                    padding: const EdgeInsets.all(FansivibeSpacing.lg),
                    child: FansiButton.tertiary(
                      label: 'Close preview',
                      onPressed: () => Navigator.pop(context),
                    ),
                  ),
                ),
              ),
            ),
            const SizedBox(height: FansivibeSpacing.sm),
            const FansiButton.primary(label: 'Saving…'),
          ],
        ),
      ),
      _section(
        'Loading, empty and error',
        const FansivibeCard(
          child: Column(
            children: [
              FansiLoadingView(message: 'Loading your wardrobe…'),
              Divider(),
              Padding(
                padding: EdgeInsets.all(FansivibeSpacing.md),
                child: Text('Your wardrobe is empty. Add your first garment.'),
              ),
              Divider(),
              FansiErrorView(message: 'Couldn’t load garments. Try again.'),
            ],
          ),
        ),
      ),
    ];
    final wide = MediaQuery.sizeOf(context).width >= FansivibeLayout.wideWidth;
    return Scaffold(
      appBar: AppBar(title: const Text('Fansivibe')),
      bottomNavigationBar: wide
          ? null
          : NavigationBar(
              height: 64,
              destinations: destinations,
              selectedIndex: selectedTab,
              onDestinationSelected: (index) =>
                  setState(() => selectedTab = index),
            ),
      body: Row(
        children: [
          if (wide)
            NavigationRail(
              extended: true,
              minExtendedWidth: FansivibeLayout.railWidth,
              selectedIndex: selectedTab,
              onDestinationSelected: (index) =>
                  setState(() => selectedTab = index),
              destinations: [
                for (final destination in destinations)
                  NavigationRailDestination(
                    icon: destination.icon,
                    label: Text(destination.label),
                  ),
              ],
            ),
          if (wide) const VerticalDivider(width: 1),
          Expanded(
            child: LayoutBuilder(
              builder: (context, constraints) {
                final twoColumns = constraints.maxWidth >= 720;
                return ListView(
                  padding: const EdgeInsets.all(FansivibeSpacing.md),
                  children: [
                    Center(
                      child: ConstrainedBox(
                        constraints: const BoxConstraints(
                          maxWidth: FansivibeLayout.readingWidth,
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Text(
                              'Visual foundation',
                              style: theme.textTheme.displayLarge,
                            ),
                            const Text(
                              'Flutter component showcase · illustrative fixtures',
                            ),
                            const SizedBox(height: FansivibeSpacing.md),
                            Wrap(
                              spacing: FansivibeSpacing.sm,
                              runSpacing: FansivibeSpacing.sm,
                              children: [
                                for (final (color, label) in [
                                  (FansivibeColors.primary, 'Forest'),
                                  (FansivibeColors.primaryContainer, 'Sage'),
                                  (FansivibeColors.surface, 'Cream'),
                                  (FansivibeColors.sand, 'Sand'),
                                ])
                                  Chip(
                                    avatar: DecoratedBox(
                                      decoration: BoxDecoration(
                                        color: color,
                                        border: Border.all(
                                          color: FansivibeColors.outline,
                                        ),
                                        borderRadius: FansivibeRadius.xsBorder,
                                      ),
                                      child: const SizedBox.square(
                                        dimension: 17,
                                      ),
                                    ),
                                    label: Text(label),
                                  ),
                              ],
                            ),
                            const SizedBox(height: FansivibeSpacing.lg),
                            if (twoColumns)
                              Row(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  for (
                                    var column = 0;
                                    column < 2;
                                    column++
                                  ) ...[
                                    if (column > 0)
                                      const SizedBox(
                                        width: FansivibeSpacing.lg,
                                      ),
                                    Expanded(
                                      child: Column(
                                        crossAxisAlignment:
                                            CrossAxisAlignment.stretch,
                                        children: [
                                          for (
                                            var index = column;
                                            index < sections.length;
                                            index += 2
                                          )
                                            Padding(
                                              padding: const EdgeInsets.only(
                                                bottom: FansivibeSpacing.lg,
                                              ),
                                              child: sections[index],
                                            ),
                                        ],
                                      ),
                                    ),
                                  ],
                                ],
                              )
                            else
                              for (final section in sections)
                                Padding(
                                  padding: const EdgeInsets.only(
                                    bottom: FansivibeSpacing.lg,
                                  ),
                                  child: section,
                                ),
                          ],
                        ),
                      ),
                    ),
                  ],
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}
