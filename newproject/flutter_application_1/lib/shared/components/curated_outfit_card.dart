import 'package:flutter/material.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Bundled editorial guidance. These outfits have no catalog or owner IDs.
class CuratedOutfitCard extends StatefulWidget {
  const CuratedOutfitCard({super.key, this.example, this.compact = false});

  final CuratedExample? example;
  final bool compact;

  @override
  State<CuratedOutfitCard> createState() => _CuratedOutfitCardState();
}

typedef _Outfit = ({
  String title,
  String image,
  String pieces,
  String reason,
  String styling,
});

enum CuratedExample { cityLayers, softContrast, celebration }

const _outfits = <_Outfit>[
  (
    title: 'City layers',
    image: 'wp1_city_layers_v2',
    pieces: 'Navy overshirt · Cream tee · Charcoal trousers · Light trainers',
    reason:
        'The light tee breaks up the darker layers, and the trainers echo its color.',
    styling: 'Wear the overshirt open so the tee shows through.',
  ),
  (
    title: 'Soft contrast',
    image: 'wp1_soft_contrast_v3',
    pieces: 'Stone jacket · Charcoal knit · Dark jeans · Brown loafers',
    reason:
        'The light jacket lifts the dark denim, and loafers make the outfit feel more polished.',
    styling: 'Keep the jacket open and let the jeans sit just above the shoes.',
  ),
  (
    title: 'Courtyard celebration',
    image: 'wp2_courtyard_celebration_v1',
    pieces: 'Teal cotton kurta · Ivory trousers · Brown mojaris',
    reason:
        'Ivory gives the teal a light backdrop, and brown shoes keep the palette warm.',
    styling:
        'For a daytime celebration, keep the collar and cuffs tidy and let the kurta carry the color.',
  ),
];

class _CuratedOutfitCardState extends State<CuratedOutfitCard> {
  int _selected = 0;

  @override
  Widget build(BuildContext context) {
    final outfit = _outfits[widget.example?.index ?? _selected];
    final details = Padding(
      padding: const EdgeInsets.all(FansivibeSpacing.lg),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('AI-generated outfit example'),
          const SizedBox(height: FansivibeSpacing.sm),
          Semantics(
            header: true,
            child: Text(
              outfit.title,
              style: FansivibeTypography.headlineMediumWithFamily,
            ),
          ),
          const SizedBox(height: FansivibeSpacing.md),
          Text(outfit.pieces, style: FansivibeTypography.bodyLargeWithFamily),
          const SizedBox(height: FansivibeSpacing.md),
          Text(outfit.reason),
          const SizedBox(height: FansivibeSpacing.sm),
          Text(outfit.styling),
          const SizedBox(height: FansivibeSpacing.sm),
          if (widget.example == null)
            TextButton.icon(
              onPressed: () {
                setState(() => _selected = (_selected + 1) % 2);
              },
              icon: const Icon(Icons.swap_horiz),
              label: const Text('See another outfit'),
            ),
        ],
      ),
    );

    return ClipRRect(
      borderRadius: FansivibeRadius.lgBorder,
      child: ColoredBox(
        color: FansivibeColors.surfaceContainer,
        child: LayoutBuilder(
          builder: (context, constraints) {
            final wide = constraints.maxWidth >= 640;
            final dpr = MediaQuery.maybeDevicePixelRatioOf(context) ?? 2.0;
            final decodeWidth = constraints.maxWidth.isFinite &&
                    constraints.maxWidth > 0
                ? ((wide ? constraints.maxWidth * 0.6 : constraints.maxWidth) *
                        dpr)
                    .round()
                    .clamp(1, 1280)
                : 768;
            final picture = RepaintBoundary(
              child: Image.asset(
                'assets/images/${outfit.image}_${wide ? 768 : 480}.webp',
                key: ValueKey(outfit.image),
                semanticLabel: outfit.pieces,
                fit: widget.compact ? BoxFit.cover : BoxFit.contain,
                alignment:
                    widget.compact ? Alignment.topCenter : Alignment.center,
                cacheWidth: decodeWidth,
                width: widget.compact && !wide ? constraints.maxWidth : null,
                height: wide
                    ? 440
                    : widget.compact
                        ? (constraints.maxWidth * .60)
                            .clamp(148, 245)
                            .toDouble()
                        : (constraints.maxWidth * 0.94)
                            .clamp(200, 330)
                            .toDouble(),
                errorBuilder: (context, error, stackTrace) =>
                    const SizedBox.shrink(),
              ),
            );
            if (wide) {
              return Row(
                children: [
                  Expanded(flex: 3, child: picture),
                  Expanded(flex: 2, child: details),
                ],
              );
            }
            return Column(children: [picture, details]);
          },
        ),
      ),
    );
  }
}
