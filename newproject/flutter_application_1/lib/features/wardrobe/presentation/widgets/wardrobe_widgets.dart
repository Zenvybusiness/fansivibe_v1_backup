import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_presentation.dart';
import 'package:fansivibe/features/media/presentation/wardrobe_cache_manager.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/shared/components/fansi_image_well.dart';
import 'package:fansivibe/shared/components/fansi_insight_card.dart';
import 'package:fansivibe/shared/components/fansi_mini_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/icon_utils.dart';

class WardrobeDashboardHeader extends StatelessWidget {
  const WardrobeDashboardHeader({
    this.showTitle = true,
    required this.totalItems,
    required this.styleType,
    required this.favoritesCount,
    required this.categoryCount,
    this.searchController,
    this.onSearchChanged,
    this.onFilterTap,
    this.onSortTap,
    super.key,
  });

  final bool showTitle;
  final int totalItems;
  final String styleType;
  final int favoritesCount;
  final int categoryCount;
  final TextEditingController? searchController;
  final ValueChanged<String>? onSearchChanged;
  final VoidCallback? onFilterTap;
  final VoidCallback? onSortTap;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (showTitle)
          Row(
            children: [
              Expanded(
                child: Text(
                  'My Wardrobe',
                  style: FansivibeTypography.headlineMediumWithFamily,
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: FansivibeSpacing.md,
                  vertical: FansivibeSpacing.sm,
                ),
                decoration: BoxDecoration(
                  color: FansivibeColors.primary.withValues(alpha: 0.12),
                  borderRadius: FansivibeRadius.fullBorder,
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(
                      Icons.favorite_rounded,
                      size: 14,
                      color: FansivibeColors.primary,
                    ),
                    const SizedBox(width: 6),
                    Text(
                      '$favoritesCount',
                      style: FansivibeTypography.labelMediumWithFamily.copyWith(
                        color: FansivibeColors.primary,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        const SizedBox(height: FansivibeSpacing.xs + 2),
        Row(
          children: [
            Flexible(
              child: Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 3,
                ),
                decoration: BoxDecoration(
                  color: FansivibeColors.primary.withValues(alpha: 0.12),
                  borderRadius: FansivibeRadius.fullBorder,
                ),
                child: Text(
                  styleType,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: FansivibeTypography.labelSmallWithFamily.copyWith(
                    color: FansivibeColors.primary,
                    fontWeight: FontWeight.w600,
                    fontSize: 10,
                  ),
                ),
              ),
            ),
            const SizedBox(width: FansivibeSpacing.sm),
            Flexible(
              child: Text(
                '$totalItems items',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: FansivibeTypography.labelSmallWithFamily.copyWith(
                  color: FansivibeColors.secondary.withValues(alpha: 0.6),
                ),
              ),
            ),
            const Spacer(),
            SizedBox(
              height: 30,
              child: IconButton(
                icon: const Icon(Icons.tune_rounded),
                tooltip: 'Filter wardrobe',
                onPressed: onFilterTap,
              ),
            ),
            const SizedBox(width: FansivibeSpacing.xs),
            SizedBox(
              height: 30,
              child: IconButton(
                icon: const Icon(Icons.sort_rounded),
                tooltip: 'Sort wardrobe',
                onPressed: onSortTap,
              ),
            ),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.xs + 2),
        _buildSearchBar(),
      ],
    );
  }

  Widget _buildSearchBar() {
    return Container(
      height: 48,
      padding: const EdgeInsets.symmetric(horizontal: FansivibeSpacing.md),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.fullBorder,
      ),
      child: Row(
        children: [
          Icon(
            Icons.search_rounded,
            size: 14,
            color: FansivibeColors.secondary.withValues(alpha: 0.6),
          ),
          const SizedBox(width: FansivibeSpacing.sm),
          Expanded(
            child: TextField(
              controller: searchController,
              onChanged: onSearchChanged,
              textInputAction: TextInputAction.search,
              decoration: InputDecoration(
                hintText: 'Search your clothes',
                hintStyle: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  color: FansivibeColors.secondary.withValues(alpha: 0.5),
                  fontSize: 12,
                ),
                filled: false,
                border: InputBorder.none,
                enabledBorder: InputBorder.none,
                focusedBorder: const UnderlineInputBorder(
                  borderSide: BorderSide(
                    color: FansivibeColors.primary,
                    width: 2,
                  ),
                ),
                isDense: true,
                contentPadding: EdgeInsets.zero,
              ),
              style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                color: FansivibeColors.onSurface,
                fontSize: 12,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildGlassmorphicButton({
    required IconData icon,
    required VoidCallback onTap,
    required String tooltip,
  }) {
    return Material(
      color: Colors.transparent,
      child: Tooltip(
        message: tooltip,
        child: InkWell(
          onTap: onTap,
          borderRadius: FansivibeRadius.fullBorder,
          child: Container(
            width: 30,
            decoration: BoxDecoration(
              color: FansivibeColors.surfaceContainerLow.withValues(alpha: 0.6),
              borderRadius: FansivibeRadius.fullBorder,
            ),
            child: Icon(icon, size: 14, color: FansivibeColors.secondary),
          ),
        ),
      ),
    );
  }
}

class CategoryTile extends StatelessWidget {
  const CategoryTile({
    required this.name,
    required this.iconName,
    required this.count,
    required this.selected,
    required this.onTap,
    this.cardIcon,
    super.key,
  });

  final String name;
  final String iconName;
  final int count;
  final bool selected;
  final VoidCallback onTap;
  final IconData? cardIcon;

  @override
  Widget build(BuildContext context) {
    if (cardIcon != null) {
      return Semantics(
        button: true,
        selected: selected,
        child: InkWell(
          onTap: onTap,
          borderRadius: FansivibeRadius.mdBorder,
          child: Container(
            width: 80,
            padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 6),
            decoration: BoxDecoration(
              color: selected
                  ? FansivibeColors.primary.withValues(alpha: 0.12)
                  : FansivibeColors.surfaceContainerLow,
              borderRadius: FansivibeRadius.mdBorder,
              border: Border.all(
                color: selected
                    ? FansivibeColors.primary
                    : FansivibeColors.surfaceContainerHighest,
              ),
            ),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Icon(
                  cardIcon,
                  size: 22,
                  color: selected
                      ? FansivibeColors.primary
                      : FansivibeColors.secondary,
                ),
                Text(
                  name == 'All Items' ? 'All' : name,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: FansivibeTypography.labelSmallWithFamily,
                ),
                Text(
                  count.toString(),
                  style: FansivibeTypography.labelSmallWithFamily,
                ),
              ],
            ),
          ),
        ),
      );
    }
    return Semantics(
      button: true,
      selected: selected,
      child: InkWell(
        onTap: onTap,
        borderRadius: FansivibeRadius.fullBorder,
        child: AnimatedContainer(
          duration: MediaQuery.disableAnimationsOf(context)
              ? Duration.zero
              : const Duration(milliseconds: 140),
          curve: Curves.easeOutCubic,
          padding: const EdgeInsets.symmetric(
            horizontal: 12,
            vertical: FansivibeSpacing.sm + 2,
          ),
          decoration: BoxDecoration(
            color: selected
                ? FansivibeColors.onPrimary
                : FansivibeColors.surfaceContainerLow,
            borderRadius: FansivibeRadius.fullBorder,
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                name == 'All Items' ? 'All' : name,
                style: FansivibeTypography.labelSmallWithFamily.copyWith(
                  fontWeight: selected ? FontWeight.w600 : FontWeight.w500,
                  color: selected
                      ? FansivibeColors.onPrimary
                      : FansivibeColors.secondary,
                ),
              ),
              if (name == 'All Items') ...[
                const SizedBox(width: 5),
                Text(
                  '($count)',
                  style: FansivibeTypography.labelSmall.copyWith(
                    color: selected
                        ? FansivibeColors.onPrimary
                        : FansivibeColors.secondary,
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class WardrobeInsightCard extends StatelessWidget {
  const WardrobeInsightCard({
    required this.data,
    this.onActionPressed,
    super.key,
  });

  final WardrobeInsightData data;
  final VoidCallback? onActionPressed;

  @override
  Widget build(BuildContext context) {
    if (data.title == 'Wear Summary' && data.actionLabel == null) {
      return Container(
        width: double.infinity,
        margin: const EdgeInsets.only(top: FansivibeSpacing.md),
        padding: const EdgeInsets.all(FansivibeSpacing.md),
        decoration: BoxDecoration(
          color: FansivibeColors.surfaceContainerLow,
          borderRadius: FansivibeRadius.baseBorder,
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(data.title, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: FansivibeSpacing.xs),
            Text(data.insight, style: Theme.of(context).textTheme.bodyMedium),
          ],
        ),
      );
    }
    return FansiInsightCard(
      icon: iconFromName(data.iconName),
      title: data.title,
      eyebrow: 'AI Insight',
      body: data.insight,
      accentColor: Color(data.accentColor),
      actionLabel: data.actionLabel,
      onActionPressed: onActionPressed,
    );
  }
}

class ClothingItemCard extends StatelessWidget {
  const ClothingItemCard({
    required this.item,
    this.onTap,
    this.showCategory = false,
    super.key,
  });

  final WardrobeItemData item;
  final VoidCallback? onTap;
  final bool showCategory;

  @override
  Widget build(BuildContext context) {
    return FansiMiniCard(
      cornerRadius: FansivibeRadius.smd,
      onTap: onTap,
      image: Stack(
        fit: StackFit.expand,
        children: [
          WardrobeItemImage(item: item, iconSize: 36),
          if (item.material != null)
            Positioned(
              bottom: FansivibeSpacing.sm,
              left: FansivibeSpacing.sm,
              child: Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: FansivibeSpacing.sm,
                  vertical: 3,
                ),
                decoration: BoxDecoration(
                  color: FansivibeColors.surfaceContainerLow.withValues(
                    alpha: 0.85,
                  ),
                  borderRadius: FansivibeRadius.fullBorder,
                ),
                child: Text(
                  item.material!,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: FansivibeTypography.labelSmallWithFamily.copyWith(
                    fontSize: 9,
                    color: FansivibeColors.secondary,
                  ),
                ),
              ),
            ),
        ],
      ),
      badge: item.isFavorite ? const _FavoriteHeart() : null,
      title: item.name,
      meta: [
        if (showCategory) item.category,
        item.color,
        if (item.imageBytes == null &&
            item.imageUrl == null &&
            item.imageRef == null &&
            item.localOriginalPath == null)
          'Illustration',
      ].join(' · '),
    );
  }
}

/// Image slot for wardrobe cards and detail views.
///
/// Image slot for wardrobe cards and detail views (Stage 2 P0-4 Gate 6.3).
///
/// Supports:
/// 1. Local user photo bytes ([WardrobeItemData.imageBytes]).
/// 2. Preserved local original photograph ([WardrobeItemData.localOriginalPath]).
/// 3. Cached cloud WebP derivatives and temporary presigned GET URLs ([WardrobeItemData.imageUrl]).
/// 4. Fallback to tonal [FansiImageWell] on missing, undecodable, or failed images.
class WardrobeItemImage extends StatelessWidget {
  const WardrobeItemImage({
    required this.item,
    this.iconSize = 36,
    this.fit = BoxFit.cover,
    super.key,
  });

  final WardrobeItemData item;
  final double iconSize;
  final BoxFit fit;

  Widget _buildWell() => ColoredBox(
    color: Color.lerp(
      FansivibeColors.surfaceContainerLow,
      wardrobeSwatchFor(item.color),
      .12,
    )!,
    child: Stack(
      fit: StackFit.expand,
      children: [
        WardrobeIllustration(
          category: item.category,
          color: wardrobeSwatchFor(item.color),
          type: item.name,
        ),
      ],
    ),
  );

  @override
  Widget build(BuildContext context) {
    // 1. Synchronous exact memory bytes if available (local capture / test)
    final bytes = item.imageBytes;
    if (bytes != null && bytes.isNotEmpty) {
      return Image.memory(
        bytes,
        fit: fit,
        gaplessPlayback: true,
        errorBuilder: (context, _, __) => _buildWell(),
      );
    }

    // 2. Cloud retrieval or local original path via cache manager
    final hasRemote =
        (item.imageUrl != null && item.imageUrl!.isNotEmpty) ||
        (item.imageRef != null);
    final hasLocalOriginal =
        item.localOriginalPath != null && item.localOriginalPath!.isNotEmpty;

    if (hasRemote || hasLocalOriginal) {
      final cacheKey =
          item.imageRef?.contentHash ?? item.imageRef?.objectKey ?? item.id;
      final downloadUrl =
          item.imageUrl ?? item.imageRef?.downloadUrl ?? item.imageRef?.url;
      final uploadId = item.imageRef?.uploadId;

      return FutureBuilder<Uint8List?>(
        future: WardrobeCacheManager.instance.getImage(
          key: cacheKey,
          downloadUrl: downloadUrl,
          uploadId: uploadId,
          localOriginalPath: item.localOriginalPath,
        ),
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.done &&
              snapshot.hasData &&
              snapshot.data != null &&
              snapshot.data!.isNotEmpty) {
            return Image.memory(
              snapshot.data!,
              fit: fit,
              gaplessPlayback: true,
              errorBuilder: (context, _, __) => _buildWell(),
            );
          }
          return _buildWell();
        },
      );
    }

    // 3. Fallback well for manual entries without images
    return _buildWell();
  }
}

/// Category icon for wardrobe image wells (shared by card and detail).
IconData wardrobeIconFor(String category) {
  switch (category) {
    case 'outerwear':
      return Icons.checkroom_rounded;
    case 'tops':
      return Icons.person_rounded;
    case 'bottoms':
      return Icons.accessibility_rounded;
    case 'footwear':
      return Icons.directions_walk_rounded;
    case 'one_piece':
      return Icons.dry_cleaning_rounded;
    case 'accessories':
      return Icons.diamond_rounded;
    default:
      return Icons.category_rounded;
  }
}

/// Tint for wardrobe image wells (shared by card and detail).
Color wardrobeSwatchFor(String colorName) {
  switch (colorName.toLowerCase()) {
    case 'charcoal':
      return const Color(0xFF444444);
    case 'black':
      return Colors.black;
    case 'white':
    case 'off-white':
      return const Color(0xFFE5E5E5);
    case 'cream':
      return const Color(0xFFFDF5E6);
    case 'navy':
      return const Color(0xFF1A237E);
    case 'indigo':
      return const Color(0xFF3F51B5);
    case 'blush':
      return const Color(0xFFDEBCCD);
    case 'beige':
      return const Color(0xFFE8D5B7);
    case 'khaki':
      return const Color(0xFFC3B091);
    case 'stone':
      return const Color(0xFFA0A0A0);
    case 'tan':
      return const Color(0xFFD2B48C);
    case 'light wash':
      return const Color(0xFFB5D2E0);
    case 'light blue':
      return const Color(0xFF81D4FA);
    case 'burgundy':
      return const Color(0xFF880E4F);
    case 'brown':
      return const Color(0xFF795548);
    case 'silver':
      return const Color(0xFFBDBDBD);
    default:
      return FansivibeColors.textSecondary;
  }
}

class _FavoriteHeart extends StatelessWidget {
  const _FavoriteHeart();

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 28,
      height: 28,
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow.withValues(alpha: 0.85),
        shape: BoxShape.circle,
      ),
      child: const Icon(
        Icons.favorite_rounded,
        size: 14,
        color: FansivibeColors.primary,
      ),
    );
  }
}

class WardrobeHeader extends StatelessWidget {
  const WardrobeHeader({
    required this.totalItems,
    required this.styleType,
    super.key,
  });

  final int totalItems;
  final String styleType;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'My Wardrobe',
          style: FansivibeTypography.headlineMediumWithFamily,
        ),
        const SizedBox(height: 4),
        Row(
          children: [
            Icon(
              Icons.checkroom_rounded,
              size: 16,
              color: FansivibeColors.accentGold,
            ),
            const SizedBox(width: 6),
            Text(
              '$totalItems items',
              style: FansivibeTypography.bodyMediumWithFamily,
            ),
            const SizedBox(width: 16),
            Icon(
              Icons.style_rounded,
              size: 16,
              color: FansivibeColors.accentGold,
            ),
            const SizedBox(width: 6),
            Expanded(
              child: Text(
                styleType,
                style: FansivibeTypography.bodyMediumWithFamily,
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ],
        ),
      ],
    );
  }
}
