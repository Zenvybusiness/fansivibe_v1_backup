import 'package:flutter/material.dart';

import '../../data/discover_2_catalogue.dart';

IconData categoryIcon(Category c) => switch (c) {
  Category.hair => Icons.content_cut_rounded,
  Category.outfits => Icons.style_outlined,
  Category.beard => Icons.face_6_outlined,
  Category.grooming => Icons.spa_outlined,
  Category.fullLooks => Icons.auto_awesome_outlined,
  Category.clothing => Icons.checkroom_outlined,
  Category.footwear => Icons.directions_walk_outlined,
  Category.accessories => Icons.watch_outlined,
};

class ReferenceImage extends StatelessWidget {
  const ReferenceImage(
    this.entry, {
    super.key,
    this.visual,
    this.showMissingLabel = true,
  });
  final Entry entry;
  final Visual? visual;
  final bool showMissingLabel;

  Widget _fallback(BuildContext context) => ColoredBox(
    color: Theme.of(context).colorScheme.surfaceContainerHigh,
    child: Center(
      child: Padding(
        padding: const EdgeInsets.all(6),
        child: FittedBox(
          fit: BoxFit.scaleDown,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                categoryIcon(entry.category),
                size: 29,
                color: Theme.of(context).colorScheme.primary,
              ),
              if (showMissingLabel)
                const Padding(
                  padding: EdgeInsets.only(top: 6),
                  child: Text('Image unavailable', textAlign: TextAlign.center),
                ),
            ],
          ),
        ),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) {
    final reference = visual ?? entry.visuals.firstOrNull;
    if (reference == null) return _fallback(context);
    final tile = reference.tile;
    Widget image(BoxFit fit) => Image.asset(
      'assets/images/${reference.asset}',
      fit: fit,
      alignment: Alignment.topCenter,
      semanticLabel: reference.caption,
      errorBuilder: (context, _, _) => _fallback(context),
    );
    if (tile == null) return SizedBox.expand(child: image(BoxFit.cover));
    return LayoutBuilder(
      builder: (context, bounds) {
        final tileSize = bounds.biggest.longestSide;
        final columns = reference.columns;
        final x =
            (bounds.maxWidth - tileSize) / 2 - (tile % columns) * tileSize;
        final topCrop =
            entry.category == Category.hair ||
            entry.category == Category.beard ||
            (entry.category == Category.outfits && tile == 0);
        final inset = topCrop ? 0.0 : (bounds.maxHeight - tileSize) / 2;
        final y = inset - (tile ~/ columns) * tileSize;
        return ClipRect(
          child: Stack(
            clipBehavior: Clip.hardEdge,
            children: [
              Positioned(
                left: x,
                top: y,
                width: tileSize * columns,
                height: tileSize * columns,
                child: image(BoxFit.fill),
              ),
            ],
          ),
        );
      },
    );
  }
}

class DiscoveryWidth extends StatelessWidget {
  const DiscoveryWidth({super.key, required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) => Center(
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 760),
      child: child,
    ),
  );
}
