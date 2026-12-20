import 'package:flutter/material.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_client.dart';
import 'package:fansivibe/features/wardrobe/presentation/add_wardrobe_item_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/describe_clothes_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_extraction_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_presentation.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';

class AddWardrobeCategoryScreen extends StatefulWidget {
  const AddWardrobeCategoryScreen({super.key});

  @override
  State<AddWardrobeCategoryScreen> createState() =>
      _AddWardrobeCategoryScreenState();
}

class _AddWardrobeCategoryScreenState extends State<AddWardrobeCategoryScreen> {
  bool _busy = false;
  AddItemCategoryConfig _category = AddItemConfig.categories.first;

  Future<void> _open(Widget screen) async {
    final account = WardrobeAccountScope.capture();
    final result = await Navigator.of(
      context,
    ).push<dynamic>(MaterialPageRoute(builder: (_) => screen));
    if (mounted && account.isCurrent && result != null) {
      Navigator.of(context).pop(result);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return PopScope(
      canPop: !_busy,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('My Wardrobe'),
          leading: IconButton(
            icon: const Icon(Icons.arrow_back_rounded),
            onPressed: () => Navigator.of(context).maybePop(),
          ),
        ),
        body: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 560),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Add clothes', style: theme.textTheme.headlineMedium),
                    const SizedBox(height: 8),
                    Text(
                      'Choose the easiest way to add your clothing.',
                      style: theme.textTheme.bodyMedium,
                    ),
                    const SizedBox(height: 22),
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
                            'Quick add · AI clothing scan',
                            style: theme.textTheme.titleMedium,
                          ),
                          const SizedBox(height: 8),
                          const Text('Review detected garments before saving.'),
                          const SizedBox(height: 12),
                          SizedBox(
                            width: double.infinity,
                            child: FilledButton.icon(
                              onPressed: _busy
                                  ? null
                                  : () =>
                                        _open(const WardrobeExtractionScreen()),
                              icon: const Icon(Icons.camera_alt_outlined),
                              label: const Text('Scan clothes'),
                            ),
                          ),
                        ],
                      ),
                    ),
                    SizedBox(
                      width: double.infinity,
                      child: OutlinedButton.icon(
                        onPressed: _busy
                            ? null
                            : () => _open(const DescribeClothesScreen()),
                        icon: const Icon(Icons.edit_note_outlined),
                        label: const Text('Describe my clothes'),
                      ),
                    ),
                    const SizedBox(height: 22),
                    Text('Add manually', style: theme.textTheme.titleLarge),
                    const SizedBox(height: 12),
                    SingleChildScrollView(
                      scrollDirection: Axis.horizontal,
                      child: Row(
                        children: [
                          for (final category in AddItemConfig.categories)
                            Padding(
                              padding: const EdgeInsets.only(right: 8),
                              child: WardrobeCategoryCard(
                                category: category.wardrobeCategoryId,
                                label: category.name,
                                selected: category == _category,
                                onTap: () {
                                  if (!_busy) {
                                    setState(() => _category = category);
                                  }
                                },
                              ),
                            ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 12),
                    AddWardrobeItemScreen(
                      key: ValueKey(_category.id),
                      category: _category,
                      embedded: true,
                      onBusyChanged: (busy) {
                        if (mounted) setState(() => _busy = busy);
                      },
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
