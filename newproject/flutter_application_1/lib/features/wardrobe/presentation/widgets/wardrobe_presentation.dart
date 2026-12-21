import 'package:flutter/material.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';

/// A representative drawing of a category, never a customer photograph.
class WardrobeIllustration extends StatelessWidget {
  const WardrobeIllustration({
    super.key,
    required this.category,
    required this.color,
    this.type,
    this.padding = 12,
  });

  final String category;
  final Color color;
  final String? type;
  final double padding;

  @override
  Widget build(BuildContext context) => Semantics(
    label: 'Representative $category illustration',
    child: Padding(
      padding: EdgeInsets.all(padding),
      child: CustomPaint(painter: _GarmentPainter(category, color, type)),
    ),
  );
}

class _GarmentPainter extends CustomPainter {
  const _GarmentPainter(this.category, this.color, this.type);
  final String category;
  final Color color;
  final String? type;

  @override
  void paint(Canvas canvas, Size size) {
    final side = size.shortestSide;
    if (side <= 0) return;
    canvas.save();
    canvas.translate((size.width - side) / 2, (size.height - side) / 2);
    canvas.scale(side / 100);
    final shape = Path();
    final seams = Path();
    void polygon(List<Offset> points) {
      shape.moveTo(points.first.dx, points.first.dy);
      for (final p in points.skip(1)) {
        shape.lineTo(p.dx, p.dy);
      }
      shape.close();
    }

    void line(double x, double y, double x2, double y2) {
      seams.moveTo(x, y);
      seams.lineTo(x2, y2);
    }

    if (category == 'bottoms') {
      polygon(const [
        Offset(27, 8),
        Offset(73, 8),
        Offset(79, 91),
        Offset(55, 91),
        Offset(50, 43),
        Offset(45, 91),
        Offset(21, 91),
      ]);
      line(27, 16, 73, 16);
      line(50, 16, 50, 39);
      line(28, 19, 36, 29);
      line(72, 19, 64, 29);
      line(22, 85, 45, 85);
      line(55, 85, 78, 85);
    } else if (category == 'footwear') {
      shape.moveTo(9, 43);
      shape.lineTo(29, 36);
      shape.quadraticBezierTo(38, 53, 53, 53);
      shape.lineTo(68, 60);
      shape.quadraticBezierTo(91, 62, 92, 75);
      shape.lineTo(9, 75);
      shape.close();
      line(10, 68, 90, 68);
      for (var i = 0; i < 4; i++) {
        line(36 + i * 5, 47 + i * 2, 32 + i * 5, 54 + i * 2);
      }
    } else if (category == 'accessories' &&
        (type?.toLowerCase().contains('watch') ?? false)) {
      shape.addRRect(
        RRect.fromRectAndRadius(
          const Rect.fromLTWH(39, 5, 22, 90),
          const Radius.circular(7),
        ),
      );
      shape.addOval(const Rect.fromLTWH(29, 29, 42, 42));
      line(50, 39, 50, 51);
      line(50, 51, 59, 55);
    } else if (category == 'accessories') {
      shape.addRRect(
        RRect.fromRectAndRadius(
          const Rect.fromLTWH(15, 32, 70, 51),
          const Radius.circular(9),
        ),
      );
      seams.moveTo(33, 32);
      seams.quadraticBezierTo(33, 8, 50, 8);
      seams.quadraticBezierTo(67, 8, 67, 32);
      line(16, 48, 84, 48);
    } else {
      final coat = category == 'outerwear';
      polygon([
        const Offset(34, 12),
        const Offset(15, 19),
        const Offset(5, 53),
        const Offset(20, 60),
        const Offset(28, 39),
        Offset(27, coat ? 92 : 83),
        Offset(73, coat ? 92 : 83),
        const Offset(72, 39),
        const Offset(80, 60),
        const Offset(95, 53),
        const Offset(85, 19),
        const Offset(66, 12),
        const Offset(50, 20),
      ]);
      line(28, 24, 28, 39);
      line(72, 24, 72, 39);
      if (coat) {
        line(50, 20, 50, 90);
        line(34, 13, 44, 36);
        line(66, 13, 56, 36);
        line(32, 63, 43, 63);
        line(57, 63, 68, 63);
      } else if (type?.toLowerCase().contains('shirt') ?? false) {
        line(50, 22, 50, 81);
        line(34, 13, 42, 30);
        line(66, 13, 58, 30);
    } else if (category == 'one_piece') {
      // Men's-first one-piece silhouette (jumpsuit/overalls); the category
      // stays generic for any accurately identified one-piece garment.
      polygon([
        const Offset(36, 12),
        const Offset(27, 20),
        const Offset(40, 42),
        const Offset(33, 90),
        const Offset(46, 90),
        const Offset(50, 52),
        const Offset(54, 90),
        const Offset(67, 90),
        const Offset(60, 42),
        const Offset(73, 20),
        const Offset(64, 12),
        const Offset(50, 22),
      ]);
      line(40, 42, 60, 42);
      line(50, 22, 50, 52);
      line(35, 14, 44, 30);
      line(65, 14, 56, 30);
    } else {
        seams.moveTo(35, 14);
        seams.quadraticBezierTo(50, 35, 65, 14);
      }
    }
    final bounds = shape.getBounds();
    final paint = Paint()
      ..shader = LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [
          Color.lerp(color, Colors.white, .23)!,
          color,
          Color.lerp(color, Colors.black, .2)!,
        ],
      ).createShader(bounds);
    canvas.drawPath(shape, paint);
    final stroke = Paint()
      ..color = Color.lerp(color, FansivibeColors.onSurface, .38)!
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5
      ..strokeJoin = StrokeJoin.round
      ..strokeCap = StrokeCap.round;
    canvas.drawPath(shape, stroke);
    canvas.drawPath(seams, stroke);
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant _GarmentPainter oldDelegate) =>
      category != oldDelegate.category ||
      color != oldDelegate.color ||
      type != oldDelegate.type;
}

class WardrobeActionCard extends StatelessWidget {
  const WardrobeActionCard({
    super.key,
    required this.title,
    required this.subtitle,
    required this.icon,
    required this.onTap,
    this.selected = false,
  });
  final String title;
  final String subtitle;
  final IconData icon;
  final VoidCallback onTap;
  final bool selected;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return Material(
      color: selected
          ? FansivibeColors.primaryContainer
          : FansivibeColors.surfaceContainerLowest,
      shape: RoundedRectangleBorder(
        borderRadius: FansivibeRadius.baseBorder,
        side: BorderSide(
          color: selected
              ? FansivibeColors.primary
              : FansivibeColors.outlineVariant,
        ),
      ),
      child: InkWell(
        borderRadius: FansivibeRadius.baseBorder,
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(10),
          child: Row(
            children: [
              Container(
                width: 38,
                height: 38,
                decoration: BoxDecoration(
                  color: FansivibeColors.surfaceContainerLow,
                  borderRadius: FansivibeRadius.smdBorder,
                ),
                child: Icon(icon, color: FansivibeColors.primary),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Text(
                      title,
                      style: text.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                        color: FansivibeColors.onSurface,
                        height: 1.15,
                      ),
                      maxLines: 2,
                    ),
                    if (subtitle.isNotEmpty)
                      Text(
                        subtitle,
                        style: text.bodySmall,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                      ),
                  ],
                ),
              ),
              const Icon(
                Icons.chevron_right,
                size: 18,
                color: FansivibeColors.primary,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class WardrobeCategoryCard extends StatelessWidget {
  const WardrobeCategoryCard({
    super.key,
    required this.category,
    required this.label,
    this.width = 80,
    this.count,
    required this.onTap,
    this.selected = false,
  });
  final String category;
  final String label;
  final double width;
  final int? count;
  final VoidCallback onTap;
  final bool selected;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return Semantics(
      selected: selected,
      button: true,
      child: Material(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.mdBorder,
        child: InkWell(
          borderRadius: FansivibeRadius.mdBorder,
          onTap: onTap,
          child: Container(
            width: width,
            padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 4),
            decoration: BoxDecoration(
              borderRadius: FansivibeRadius.mdBorder,
              border: Border.all(
                color: selected
                    ? FansivibeColors.primary
                    : FansivibeColors.surfaceContainerHighest,
              ),
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                SizedBox(
                  width: 36,
                  height: 36,
                  child: category == 'all'
                      ? const Icon(
                          Icons.grid_view_rounded,
                          color: FansivibeColors.primary,
                        )
                      : WardrobeIllustration(
                          category: category,
                          color: FansivibeColors.primary,
                          padding: 1,
                        ),
                ),
                Text(
                  label,
                  textAlign: TextAlign.center,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: text.labelSmall,
                ),
                if (count != null)
                  Text(
                    '$count',
                    style: text.labelSmall?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
