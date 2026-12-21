import 'dart:typed_data';

import 'package:flutter/material.dart';

import 'package:fansivibe/features/try_on/data/try_on_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart'
    show WardrobeItemData;
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_widgets.dart'
    show WardrobeItemImage;
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_image_well.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Standard clothing category filters for Screen 2.
enum TryOnGarmentCategory {
  all('All'),
  tops('Tops'),
  bottoms('Bottoms'),
  outerwear('Jackets'),
  shoes('Shoes'),
  accessories('Accessories');

  const TryOnGarmentCategory(this.label);
  final String label;

  bool matches(String rawCategory) {
    if (this == TryOnGarmentCategory.all) return true;
    final norm = rawCategory.trim().toLowerCase();
    return switch (this) {
      TryOnGarmentCategory.all => true,
      TryOnGarmentCategory.tops =>
        norm == 'top' ||
            norm == 'tops' ||
            norm == 'shirt' ||
            norm == 'shirts' ||
            norm == 'blouse' ||
            norm == 'tee' ||
            norm == 'sweater' ||
            norm == 'knitwear',
      TryOnGarmentCategory.bottoms =>
        norm == 'bottom' ||
            norm == 'bottoms' ||
            norm == 'pants' ||
            norm == 'trousers' ||
            norm == 'jeans' ||
            norm == 'chinos' ||
            norm == 'skirt' ||
            norm == 'shorts',
      TryOnGarmentCategory.outerwear =>
        norm == 'outerwear' ||
            norm == 'jacket' ||
            norm == 'jackets' ||
            norm == 'coat' ||
            norm == 'coats' ||
            norm == 'blazer' ||
            norm == 'blazers',
      TryOnGarmentCategory.shoes =>
        norm == 'shoes' ||
            norm == 'shoe' ||
            norm == 'footwear' ||
            norm == 'sneakers' ||
            norm == 'boots',
      TryOnGarmentCategory.accessories =>
        norm == 'accessories' ||
            norm == 'accessory' ||
            norm == 'bag' ||
            norm == 'bags' ||
            norm == 'hat' ||
            norm == 'belt' ||
            norm == 'jewelry',
    };
  }
}

enum TryOnGarmentSource { wardrobe, explore }

/// Screen 2 — Choose a look (Photo card + Source selector + Category chips + 3-col Grid).
class TryOnStepChooseLook extends StatelessWidget {
  const TryOnStepChooseLook({
    required this.personBytes,
    required this.personDimensions,
    required this.wardrobeItems,
    required this.selectedGarmentIds,
    required this.selectedGarmentMap,
    required this.capabilities,
    required this.isLoadingWardrobe,
    required this.wardrobeLoaded,
    required this.wardrobeLoadError,
    this.isGuest = false,
    required this.garmentSelectionWarning,
    required this.activeCategory,
    required this.activeSource,
    required this.onChangePhoto,
    required this.onCategoryChanged,
    required this.onSourceChanged,
    required this.onToggleGarment,
    required this.onRemoveGarment,
    required this.onRetryLoadWardrobe,
    required this.onNavigateToAddGarment,
    this.onSignIn,
    this.onCreateAccount,
    required this.onContinueToPreview,
    super.key,
  });

  final Uint8List? personBytes;
  final (int, int)? personDimensions;
  final List<WardrobeItemData> wardrobeItems;
  final List<String> selectedGarmentIds;
  final Map<String, WardrobeItemData> selectedGarmentMap;
  final TryOnCapabilities capabilities;
  final bool isLoadingWardrobe;
  final bool wardrobeLoaded;
  final String? wardrobeLoadError;
  final bool isGuest;
  final String? garmentSelectionWarning;
  final TryOnGarmentCategory activeCategory;
  final TryOnGarmentSource activeSource;
  final VoidCallback onChangePhoto;
  final ValueChanged<TryOnGarmentCategory> onCategoryChanged;
  final ValueChanged<TryOnGarmentSource> onSourceChanged;
  final ValueChanged<WardrobeItemData> onToggleGarment;
  final ValueChanged<String> onRemoveGarment;
  final VoidCallback onRetryLoadWardrobe;
  final VoidCallback onNavigateToAddGarment;
  final VoidCallback? onSignIn;
  final VoidCallback? onCreateAccount;
  final VoidCallback onContinueToPreview;

  @override
  Widget build(BuildContext context) {
    final filteredItems = wardrobeItems
        .where((item) => activeCategory.matches(item.category))
        .toList(growable: false);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Choose a look',
          style: FansivibeTypography.headlineMediumWithFamily.copyWith(
            fontSize: 28,
            fontWeight: FontWeight.w500,
            color: FansivibeColors.onSurface,
            height: 1.15,
          ),
        ),
        const SizedBox(height: 6),
        Text(
          'Pick clothes from your wardrobe or explore new styles to try on.',
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            fontSize: 14,
            color: FansivibeColors.onSurface.withValues(alpha: 0.88),
            height: 1.35,
          ),
        ),
        const SizedBox(height: 14),

        // Selected photo card
        _SelectedPhotoCard(
          personBytes: personBytes,
          personDimensions: personDimensions,
          onChangePhoto: onChangePhoto,
        ),
        const SizedBox(height: 12),

        // Two-part segmented source selector: My Wardrobe (count) / Explore
        _SourceSegmentedSelector(
          wardrobeCount: wardrobeItems.length,
          showWardrobeCount:
              !isGuest && wardrobeLoadError == null && wardrobeLoaded,
          activeSource: activeSource,
          onSourceChanged: onSourceChanged,
        ),
        const SizedBox(height: 12),

        if (activeSource == TryOnGarmentSource.explore)
          _ExploreUnavailableCard(
            onSwitchToWardrobe: () =>
                onSourceChanged(TryOnGarmentSource.wardrobe),
          )
        else ...[
          // Rounded horizontal category filter chips
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                for (final cat in TryOnGarmentCategory.values) ...[
                  Padding(
                    padding: const EdgeInsets.only(right: 6),
                    child: _CategoryPill(
                      label: cat.label,
                      selected: activeCategory == cat,
                      onTap: () => onCategoryChanged(cat),
                    ),
                  ),
                ],
              ],
            ),
          ),

          if (garmentSelectionWarning != null) ...[
            const SizedBox(height: 10),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: FansivibeColors.warning.withValues(alpha: 0.12),
                borderRadius: FansivibeRadius.smBorder,
              ),
              child: Text(
                garmentSelectionWarning!,
                style: FansivibeTypography.labelMediumWithFamily.copyWith(
                  letterSpacing: 0.2,
                  color: FansivibeColors.warning,
                ),
              ),
            ),
          ],

          const SizedBox(height: 12),
          _buildWardrobeContent(context, filteredItems),
        ],

        if (selectedGarmentIds.isNotEmpty) ...[
          const SizedBox(height: 12),
          _SelectedOutfitBar(
            selectedGarmentIds: selectedGarmentIds,
            selectedGarmentMap: selectedGarmentMap,
            maxGarments: capabilities.maxGarments,
            onRemoveGarment: onRemoveGarment,
          ),
        ],
      ],
    );
  }

  Widget _buildWardrobeContent(
    BuildContext context,
    List<WardrobeItemData> filteredItems,
  ) {
    if (isGuest) {
      return Container(
        width: double.infinity,
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 24),
        decoration: BoxDecoration(
          color: FansivibeColors.surfaceContainer,
          borderRadius: FansivibeRadius.smdBorder,
          border: Border.all(color: FansivibeColors.outlineVariant),
        ),
        child: Column(
          children: [
            Container(
              width: 52,
              height: 52,
              decoration: const BoxDecoration(
                color: FansivibeColors.primaryContainer,
                shape: BoxShape.circle,
              ),
              child: const Icon(
                Icons.checkroom_outlined,
                size: 26,
                color: FansivibeColors.primary,
              ),
            ),
            const SizedBox(height: 14),
            Text(
              'Your wardrobe, your style',
              textAlign: TextAlign.center,
              style: FansivibeTypography.titleLargeWithFamily.copyWith(
                fontSize: 20,
                fontWeight: FontWeight.w500,
                color: FansivibeColors.onSurface,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              'Sign in to access your saved clothes and create outfits from your wardrobe.',
              textAlign: TextAlign.center,
              style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                fontSize: 13.5,
                color: FansivibeColors.secondary,
                height: 1.4,
              ),
            ),
            const SizedBox(height: 18),
            SizedBox(
              width: double.infinity,
              child: FansiButton.primary(
                label: 'Sign in',
                icon: Icons.login_rounded,
                onPressed: onSignIn,
              ),
            ),
            const SizedBox(height: 10),
            SizedBox(
              width: double.infinity,
              child: FansiButton.secondary(
                label: 'Create account',
                icon: Icons.person_add_outlined,
                onPressed: onCreateAccount,
              ),
            ),
          ],
        ),
      );
    }

    if (isLoadingWardrobe && wardrobeItems.isEmpty) {
      return const Padding(
        padding: EdgeInsets.symmetric(vertical: 32),
        child: Center(child: CircularProgressIndicator()),
      );
    }

    if (wardrobeLoadError != null && wardrobeItems.isEmpty) {
      return Container(
        width: double.infinity,
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          color: FansivibeColors.surfaceContainer,
          borderRadius: FansivibeRadius.smdBorder,
          border: Border.all(color: FansivibeColors.outlineVariant),
        ),
        child: Column(
          children: [
            Container(
              width: 48,
              height: 48,
              decoration: BoxDecoration(
                color: FansivibeColors.error.withValues(alpha: 0.1),
                shape: BoxShape.circle,
              ),
              child: const Icon(
                Icons.cloud_off_outlined,
                size: 24,
                color: FansivibeColors.error,
              ),
            ),
            const SizedBox(height: 12),
            Text(
              wardrobeLoadError!,
              textAlign: TextAlign.center,
              style: FansivibeTypography.titleLargeWithFamily.copyWith(
                fontSize: 16,
                fontWeight: FontWeight.w500,
                color: FansivibeColors.onSurface,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              'Check your connection and try again to view your saved garments.',
              textAlign: TextAlign.center,
              style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                fontSize: 13,
                color: FansivibeColors.secondary,
                height: 1.35,
              ),
            ),
            const SizedBox(height: 14),
            SizedBox(
              width: double.infinity,
              child: FansiButton.secondary(
                label: 'Retry Loading Wardrobe',
                icon: Icons.refresh_rounded,
                onPressed: onRetryLoadWardrobe,
              ),
            ),
          ],
        ),
      );
    }

    if (wardrobeLoaded && wardrobeItems.isEmpty) {
      return Container(
        width: double.infinity,
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 24),
        decoration: BoxDecoration(
          color: FansivibeColors.surfaceContainer,
          borderRadius: FansivibeRadius.smdBorder,
          border: Border.all(color: FansivibeColors.outlineVariant),
        ),
        child: Column(
          children: [
            Container(
              width: 52,
              height: 52,
              decoration: const BoxDecoration(
                color: FansivibeColors.primaryContainer,
                shape: BoxShape.circle,
              ),
              child: const Icon(
                Icons.checkroom_outlined,
                size: 26,
                color: FansivibeColors.primary,
              ),
            ),
            const SizedBox(height: 14),
            Text(
              'Your wardrobe is waiting',
              textAlign: TextAlign.center,
              style: FansivibeTypography.titleLargeWithFamily.copyWith(
                fontSize: 20,
                fontWeight: FontWeight.w500,
                color: FansivibeColors.onSurface,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              'Add clothes to your Digital Wardrobe to start building outfits.',
              textAlign: TextAlign.center,
              style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                fontSize: 13.5,
                color: FansivibeColors.secondary,
                height: 1.4,
              ),
            ),
            const SizedBox(height: 18),
            SizedBox(
              width: double.infinity,
              child: FansiButton.primary(
                label: 'Add Clothes to Wardrobe',
                icon: Icons.add_rounded,
                onPressed: onNavigateToAddGarment,
              ),
            ),
          ],
        ),
      );
    }

    if (filteredItems.isEmpty) {
      return Container(
        width: double.infinity,
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          color: FansivibeColors.surfaceContainer,
          borderRadius: FansivibeRadius.smdBorder,
          border: Border.all(color: FansivibeColors.outlineVariant),
        ),
        child: Column(
          children: [
            Text(
              'No ${activeCategory.label.toLowerCase()} found in your Digital Wardrobe.',
              textAlign: TextAlign.center,
              style: FansivibeTypography.bodyMediumWithFamily,
            ),
            const SizedBox(height: 12),
            FansiButton.secondary(
              label: 'Show All Garments',
              onPressed: () => onCategoryChanged(TryOnGarmentCategory.all),
            ),
          ],
        ),
      );
    }

    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: filteredItems.length,
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 3,
        crossAxisSpacing: 8,
        mainAxisSpacing: 10,
        childAspectRatio: 0.58,
      ),
      itemBuilder: (context, index) {
        final item = filteredItems[index];
        final isSelected = selectedGarmentIds.contains(item.id);
        return _GarmentCard(
          item: item,
          isSelected: isSelected,
          onTap: () => onToggleGarment(item),
        );
      },
    );
  }
}

/// Bottom Preview CTA bar for Screen 2.
class TryOnChooseLookBottomBar extends StatelessWidget {
  const TryOnChooseLookBottomBar({
    required this.onContinueToPreview,
    super.key,
  });

  final VoidCallback onContinueToPreview;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: double.infinity,
      height: 50,
      child: FilledButton(
        key: const ValueKey('tryon_continue_to_preview_button'),
        onPressed: onContinueToPreview,
        style: FilledButton.styleFrom(
          backgroundColor: FansivibeColors.primary,
          foregroundColor: FansivibeColors.onPrimary,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
          textStyle: FansivibeTypography.bodyLargeWithFamily.copyWith(
            fontSize: 15,
            fontWeight: FontWeight.w600,
          ),
        ),
        child: const Row(
          mainAxisAlignment: MainAxisAlignment.center,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text('Preview this look'),
            SizedBox(width: 8),
            Icon(Icons.arrow_forward_rounded, size: 18),
          ],
        ),
      ),
    );
  }
}

class _SelectedPhotoCard extends StatelessWidget {
  const _SelectedPhotoCard({
    required this.personBytes,
    required this.personDimensions,
    required this.onChangePhoto,
  });

  final Uint8List? personBytes;
  final (int, int)? personDimensions;
  final VoidCallback onChangePhoto;

  @override
  Widget build(BuildContext context) {
    final bytes = personBytes;
    final hasPhoto = bytes != null && bytes.isNotEmpty;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 9),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLowest,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Row(
        children: [
          SizedBox(
            width: 48,
            height: 48,
            child: ClipRRect(
              borderRadius: BorderRadius.circular(8),
              child: hasPhoto
                  ? Image.memory(
                      bytes,
                      fit: BoxFit.cover,
                      errorBuilder: (_, __, ___) => const FansiImageWell(
                        icon: Icons.person_outline_rounded,
                        color: FansivibeColors.primary,
                      ),
                    )
                  : const FansiImageWell(
                      icon: Icons.person_outline_rounded,
                      color: FansivibeColors.primary,
                    ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Text(
                      'Your photo',
                      style: FansivibeTypography.titleLargeWithFamily.copyWith(
                        fontSize: 14,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    if (hasPhoto) ...[
                      const SizedBox(width: 5),
                      const Icon(
                        Icons.check_circle_rounded,
                        size: 16,
                        color: FansivibeColors.primary,
                      ),
                    ],
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  hasPhoto
                      ? (personDimensions != null
                            ? 'Ready (${personDimensions!.$1}×${personDimensions!.$2})'
                            : 'Ready for try-on')
                      : 'No photo selected',
                  style: FansivibeTypography.labelSmallWithFamily.copyWith(
                    fontSize: 12,
                    color: FansivibeColors.secondary,
                  ),
                ),
              ],
            ),
          ),
          SizedBox(
            height: 34,
            child: OutlinedButton(
              onPressed: onChangePhoto,
              style: OutlinedButton.styleFrom(
                foregroundColor: FansivibeColors.onSurface,
                side: const BorderSide(color: FansivibeColors.outlineVariant),
                padding: const EdgeInsets.symmetric(horizontal: 14),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(18),
                ),
                textStyle: FansivibeTypography.labelMediumWithFamily.copyWith(
                  fontSize: 12.5,
                  fontWeight: FontWeight.w500,
                ),
              ),
              child: const Text('Change'),
            ),
          ),
        ],
      ),
    );
  }
}

class _SourceSegmentedSelector extends StatelessWidget {
  const _SourceSegmentedSelector({
    required this.wardrobeCount,
    required this.showWardrobeCount,
    required this.activeSource,
    required this.onSourceChanged,
  });

  final int wardrobeCount;
  final bool showWardrobeCount;
  final TryOnGarmentSource activeSource;
  final ValueChanged<TryOnGarmentSource> onSourceChanged;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(3),
      decoration: BoxDecoration(
        color: FansivibeColors.primaryContainer,
        borderRadius: BorderRadius.circular(24),
      ),
      child: Row(
        children: [
          _SegmentButton(
            label: showWardrobeCount
                ? 'My Wardrobe ($wardrobeCount)'
                : 'My Wardrobe',
            selected: activeSource == TryOnGarmentSource.wardrobe,
            onTap: () => onSourceChanged(TryOnGarmentSource.wardrobe),
          ),
          _SegmentButton(
            label: 'Explore',
            selected: activeSource == TryOnGarmentSource.explore,
            onTap: () => onSourceChanged(TryOnGarmentSource.explore),
          ),
        ],
      ),
    );
  }
}

class _SegmentButton extends StatelessWidget {
  const _SegmentButton({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: GestureDetector(
        onTap: onTap,
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 160),
          padding: const EdgeInsets.symmetric(vertical: 9, horizontal: 10),
          decoration: BoxDecoration(
            color: selected ? FansivibeColors.primary : Colors.transparent,
            borderRadius: BorderRadius.circular(21),
          ),
          child: Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            textAlign: TextAlign.center,
            style: FansivibeTypography.labelMediumWithFamily.copyWith(
              fontSize: 13,
              fontWeight: FontWeight.w600,
              color: selected
                  ? FansivibeColors.onPrimary
                  : FansivibeColors.onSurface,
            ),
          ),
        ),
      ),
    );
  }
}

class _CategoryPill extends StatelessWidget {
  const _CategoryPill({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(20),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 7),
        decoration: BoxDecoration(
          color: selected
              ? FansivibeColors.primary
              : FansivibeColors.surfaceContainerLowest,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(
            color: selected
                ? FansivibeColors.primary
                : FansivibeColors.outlineVariant,
          ),
        ),
        child: Text(
          label,
          style: FansivibeTypography.labelMediumWithFamily.copyWith(
            fontSize: 12.5,
            fontWeight: selected ? FontWeight.w600 : FontWeight.w500,
            color: selected
                ? FansivibeColors.onPrimary
                : FansivibeColors.onSurface,
          ),
        ),
      ),
    );
  }
}

class _ExploreUnavailableCard extends StatelessWidget {
  const _ExploreUnavailableCard({required this.onSwitchToWardrobe});

  final VoidCallback onSwitchToWardrobe;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        children: [
          const Icon(
            Icons.explore_outlined,
            size: 36,
            color: FansivibeColors.primary,
          ),
          const SizedBox(height: 10),
          Text(
            'Explore Catalog Coming Soon',
            style: FansivibeTypography.titleLargeWithFamily.copyWith(
              fontSize: 16,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            'Explore garments are not yet connected to Virtual Try-On. Choose garments from your Digital Wardrobe instead.',
            textAlign: TextAlign.center,
            style: FansivibeTypography.bodyMediumWithFamily,
          ),
          const SizedBox(height: 14),
          FansiButton.secondary(
            label: 'Browse My Wardrobe',
            icon: Icons.checkroom_outlined,
            onPressed: onSwitchToWardrobe,
          ),
        ],
      ),
    );
  }
}

/// Three-column garment card adhering to the 65% visual / 35% content rule.
class _GarmentCard extends StatelessWidget {
  const _GarmentCard({
    required this.item,
    required this.isSelected,
    required this.onTap,
  });

  final WardrobeItemData item;
  final bool isSelected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final attributes = <String>[
      if (item.category.trim().isNotEmpty) item.category.trim(),
      if (item.color.trim().isNotEmpty) item.color.trim(),
      if (item.fit != null && item.fit!.trim().isNotEmpty) item.fit!.trim(),
    ];

    return Material(
      color: FansivibeColors.surfaceContainerLowest,
      borderRadius: BorderRadius.circular(12),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Container(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: isSelected
                  ? FansivibeColors.primary
                  : FansivibeColors.outlineVariant,
              width: isSelected ? 1.8 : 1,
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // 65% visual area
              Expanded(
                flex: 65,
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    ClipRRect(
                      borderRadius: const BorderRadius.vertical(
                        top: Radius.circular(11),
                      ),
                      child: Padding(
                        padding: const EdgeInsets.all(6),
                        child: WardrobeItemImage(item: item, iconSize: 28),
                      ),
                    ),
                    if (isSelected)
                      const Positioned(
                        top: 6,
                        right: 6,
                        child: Icon(
                          Icons.check_circle_rounded,
                          size: 18,
                          color: FansivibeColors.primary,
                        ),
                      ),
                  ],
                ),
              ),
              // 35% content area
              Expanded(
                flex: 35,
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(5, 2, 5, 6),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Text(
                        item.name,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        textAlign: TextAlign.center,
                        style: FansivibeTypography.bodyLargeWithFamily.copyWith(
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                          color: FansivibeColors.onSurface,
                        ),
                      ),
                      if (attributes.isNotEmpty) ...[
                        const SizedBox(height: 4),
                        FittedBox(
                          fit: BoxFit.scaleDown,
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              for (var i = 0; i < attributes.length; i++) ...[
                                if (i > 0) const SizedBox(width: 3),
                                Container(
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 5,
                                    vertical: 2,
                                  ),
                                  decoration: BoxDecoration(
                                    color: FansivibeColors.surfaceContainer,
                                    borderRadius: BorderRadius.circular(5),
                                  ),
                                  child: Text(
                                    attributes[i],
                                    style: FansivibeTypography
                                        .labelSmallWithFamily
                                        .copyWith(
                                          fontSize: 9.5,
                                          color: FansivibeColors.onSurface,
                                        ),
                                  ),
                                ),
                              ],
                            ],
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _SelectedOutfitBar extends StatelessWidget {
  const _SelectedOutfitBar({
    required this.selectedGarmentIds,
    required this.selectedGarmentMap,
    required this.maxGarments,
    required this.onRemoveGarment,
  });

  final List<String> selectedGarmentIds;
  final Map<String, WardrobeItemData> selectedGarmentMap;
  final int maxGarments;
  final ValueChanged<String> onRemoveGarment;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Selected Outfit (${selectedGarmentIds.length}/$maxGarments)',
            style: FansivibeTypography.labelMediumWithFamily.copyWith(
              fontWeight: FontWeight.w600,
              color: FansivibeColors.onSurface,
            ),
          ),
          const SizedBox(height: 6),
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: [
              for (final id in selectedGarmentIds)
                InputChip(
                  label: Text(
                    selectedGarmentMap[id]?.name ?? id,
                    style: const TextStyle(fontSize: 12),
                  ),
                  backgroundColor: FansivibeColors.primaryContainer,
                  deleteIcon: const Icon(Icons.close_rounded, size: 15),
                  onDeleted: () => onRemoveGarment(id),
                ),
            ],
          ),
        ],
      ),
    );
  }
}
