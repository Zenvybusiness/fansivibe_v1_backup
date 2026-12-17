import 'package:flutter/material.dart';
import 'package:fansivibe/features/discover/data/discover_mock_data.dart';
import 'package:fansivibe/features/discover/discover.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discover_editorial_widgets.dart';
export 'discover_editorial_widgets.dart';
export 'existing_user_for_you_widgets.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart'
    show WardrobeItemData;
import 'package:fansivibe/shared/components/fansi_chip.dart';
import 'package:fansivibe/shared/components/fansi_image_well.dart';
import 'package:fansivibe/shared/components/fansi_mini_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// A tab button for Discover tabs (For You / Trending).
class DiscoverTabButton extends StatelessWidget {
  const DiscoverTabButton({
    required this.data,
    required this.isSelected,
    required this.onTap,
    this.badge,
    super.key,
  });

  final DiscoverTabData data;
  final bool isSelected;
  final VoidCallback onTap;
  final Widget? badge;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Semantics(
      button: true,
      label: data.label,
      child: InkWell(
        onTap: onTap,
        borderRadius: FansivibeRadius.smdBorder,
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 200),
          padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 16),
          decoration: BoxDecoration(
            color: isSelected
                ? FansivibeColors.accentGold.withValues(alpha: 0.15)
                : Colors.transparent,
            borderRadius: FansivibeRadius.smdBorder,
            border: Border.all(
              color: isSelected
                  ? FansivibeColors.accentGold.withValues(alpha: 0.4)
                  : FansivibeColors.accentGold.withValues(alpha: 0.08),
              width: 1,
            ),
          ),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.center,
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                data.icon,
                size: 18,
                color: isSelected
                    ? FansivibeColors.accentGold
                    : FansivibeColors.textSecondary,
              ),
              const SizedBox(width: 8),
              Flexible(
                child: Text(
                  data.label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: theme.textTheme.bodyMedium?.copyWith(
                    fontWeight: FontWeight.w600,
                    color: isSelected
                        ? FansivibeColors.accentGold
                        : FansivibeColors.textSecondary,
                  ),
                ),
              ),
              if (badge != null) ...[const SizedBox(width: 6), badge!],
            ],
          ),
        ),
      ),
    );
  }
}

/// A horizontal filter chips row for Discover.
class DiscoverFilterChipsRow extends StatelessWidget {
  const DiscoverFilterChipsRow({
    required this.options,
    required this.onOptionChanged,
    this.title,
    super.key,
  });

  final List<FilterOption> options;
  final void Function(FilterOption) onOptionChanged;
  final String? title;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (title != null) ...[
          Text(
            title!,
            style: theme.textTheme.bodySmall?.copyWith(
              fontWeight: FontWeight.w600,
              color: FansivibeColors.textSecondary,
              letterSpacing: 0.5,
            ),
          ),
          const SizedBox(height: 8),
        ],
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: options.map((option) {
              return Padding(
                padding: const EdgeInsets.only(right: 8),
                child: FansiChip(
                  label: option.label,
                  icon: option.icon,
                  selected: option.isSelected,
                  onTap: () => onOptionChanged(option),
                ),
              );
            }).toList(),
          ),
        ),
      ],
    );
  }
}

/// Look card widget for Discover grid.
/// A backend-fed look card (M14).
///
/// Renders the title and description from one ranked [LookSummary].
/// Catalog look card for Discover feeds (`GET /v1/looks`, #43).
///
/// Renders the verified [LookSummary.imageUrl] when present, or a
/// proportionate Digital Atelier fallback when no image is available
/// (AI-0 honesty — never fabricated). Follows the 65% image / 35% content
/// proportion and adapts to light/dark themes.
class LookCard extends StatelessWidget {
  const LookCard({
    required this.data,
    this.onTap,
    this.isSaved = false,
    this.onFavoriteToggle,
    this.categoryLabel,
    super.key,
  });

  /// Ranked backend row (catalog code id, verbatim fields).
  final LookSummary data;
  final VoidCallback? onTap;
  final bool isSaved;
  final VoidCallback? onFavoriteToggle;
  final String? categoryLabel;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final hasImage = data.imageUrl != null && data.imageUrl!.trim().isNotEmpty;

    Widget buildImageArea() {
      return Stack(
        fit: StackFit.expand,
        children: [
          if (hasImage)
            AtelierImage(
              assetPath: data.imageUrl!,
              fit: BoxFit.cover,
              alignment: Alignment.topCenter,
              fallbackIcon: Icons.style_outlined,
            )
          else
            const _CatalogImageFallback(),
          if (hasImage && (onFavoriteToggle != null || categoryLabel != null))
            Positioned(
              left: 0,
              right: 0,
              bottom: 0,
              height: 48,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    begin: Alignment.topCenter,
                    end: Alignment.bottomCenter,
                    colors: [
                      Colors.transparent,
                      Colors.black.withValues(alpha: 0.55),
                    ],
                  ),
                ),
              ),
            ),
          if (categoryLabel != null && categoryLabel!.isNotEmpty)
            Positioned(
              left: 10,
              bottom: 10,
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: Colors.black.withValues(alpha: 0.6),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(
                    color: Colors.white.withValues(alpha: 0.15),
                    width: 0.8,
                  ),
                ),
                child: Text(
                  categoryLabel!,
                  style: FansivibeTypography.labelSmallWithFamily.copyWith(
                    fontSize: 9.5,
                    fontWeight: FontWeight.w600,
                    letterSpacing: 0.6,
                    color: Colors.white,
                  ),
                ),
              ),
            ),
          if (onFavoriteToggle != null)
            Positioned(
              top: 10,
              right: 10,
              child: Semantics(
                button: true,
                label: isSaved ? 'Remove from saved' : 'Save look',
                child: InkWell(
                  onTap: onFavoriteToggle,
                  borderRadius: BorderRadius.circular(20),
                  child: Container(
                    width: 32,
                    height: 32,
                    decoration: BoxDecoration(
                      color: Colors.black.withValues(alpha: 0.45),
                      shape: BoxShape.circle,
                      border: Border.all(
                        color: Colors.white.withValues(alpha: 0.15),
                        width: 0.8,
                      ),
                    ),
                    child: Icon(
                      isSaved
                          ? Icons.favorite_rounded
                          : Icons.favorite_border_rounded,
                      color: isSaved ? FansivibeColors.primary : Colors.white,
                      size: 16,
                    ),
                  ),
                ),
              ),
            ),
        ],
      );
    }

    Widget buildContentArea({required bool bounded}) {
      return Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        child: Column(
          mainAxisSize: bounded ? MainAxisSize.max : MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Flexible(
              child: Text(
                data.title,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: FansivibeTypography.titleLargeWithFamily.copyWith(
                  fontSize: 14.5,
                  fontWeight: FontWeight.w600,
                  color: colors.onSurface,
                ),
              ),
            ),
            const SizedBox(height: 3),
            Flexible(
              child: Text(
                data.description,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  fontSize: 12,
                  color: colors.onSurfaceVariant,
                  height: 1.3,
                ),
              ),
            ),
          ],
        ),
      );
    }

    return Semantics(
      button: onTap != null,
      child: Material(
        color: colors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(16),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(16),
          child: DecoratedBox(
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(16),
              border: Border.all(
                color: colors.outlineVariant.withValues(alpha: 0.4),
                width: 1,
              ),
            ),
            child: LayoutBuilder(
              builder: (context, constraints) {
                final isBounded = constraints.maxHeight.isFinite;
                if (isBounded) {
                  return Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(flex: 65, child: buildImageArea()),
                      Expanded(
                        flex: 35,
                        child: buildContentArea(bounded: true),
                      ),
                    ],
                  );
                }
                return Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    AspectRatio(aspectRatio: 0.85, child: buildImageArea()),
                    buildContentArea(bounded: false),
                  ],
                );
              },
            ),
          ),
        ),
      ),
    );
  }
}

class _CatalogImageFallback extends StatelessWidget {
  const _CatalogImageFallback();

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return DecoratedBox(
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [colors.surfaceContainerHigh, colors.surfaceContainerLow],
        ),
      ),
      child: Center(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                Icons.style_outlined,
                color: colors.primary.withValues(alpha: 0.65),
                size: 28,
              ),
              const SizedBox(height: 6),
              Text(
                'Image unavailable',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                textAlign: TextAlign.center,
                style: FansivibeTypography.labelSmallWithFamily.copyWith(
                  fontSize: 11,
                  color: colors.onSurfaceVariant,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Wardrobe-item card for the Discover Clothes tab (M12 P3).
///
/// Discover-owned presentation over the backend `WardrobeItemData`
/// (same shared primitives as the wardrobe surface): neutral
/// [FansiImageWell] placeholder — wardrobe rows carry no servable
/// photo (image_ref is provenance, never a URL), so no photo is ever
/// invented here. Taps route to the existing wardrobe detail surface.
class ClothesItemCard extends StatelessWidget {
  const ClothesItemCard({required this.item, this.onTap, super.key});

  /// Persisted backend wardrobe row, verbatim (never a mock product).
  final WardrobeItemData item;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return FansiMiniCard(
      onTap: onTap,
      image: const Stack(
        fit: StackFit.expand,
        children: [
          FansiImageWell(
            icon: Icons.checkroom_rounded,
            color: FansivibeColors.accentGold,
          ),
        ],
      ),
      title: item.name,
      meta: item.color,
    );
  }
}
