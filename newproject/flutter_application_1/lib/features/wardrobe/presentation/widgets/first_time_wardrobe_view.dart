import 'package:fansivibe/shared/components/fansi_editorial.dart';
import 'package:flutter/material.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Custom painter for the gold coat hanger icon matching the PDF reference.
class GoldHangerPainter extends CustomPainter {
  final Color color;

  const GoldHangerPainter({this.color = FansivibeColors.primary});

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.4
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;

    final w = size.width;
    final h = size.height;

    // Top hook: starts at upper right curve, loops down into the hanger apex
    final hookPath = Path();
    hookPath.moveTo(w * 0.58, h * 0.16);
    hookPath.cubicTo(
      w * 0.64,
      h * 0.04,
      w * 0.44,
      h * 0.04,
      w * 0.46,
      h * 0.18,
    );
    hookPath.cubicTo(
      w * 0.48,
      h * 0.25,
      w * 0.50,
      h * 0.28,
      w * 0.50,
      h * 0.35,
    );
    canvas.drawPath(hookPath, paint);

    // Hanger triangular body
    final bodyPath = Path();
    bodyPath.moveTo(w * 0.50, h * 0.35);
    bodyPath.lineTo(w * 0.88, h * 0.62);
    bodyPath.arcToPoint(
      Offset(w * 0.84, h * 0.68),
      radius: const Radius.circular(3),
    );
    bodyPath.lineTo(w * 0.16, h * 0.68);
    bodyPath.arcToPoint(
      Offset(w * 0.12, h * 0.62),
      radius: const Radius.circular(3),
    );
    bodyPath.lineTo(w * 0.50, h * 0.35);
    canvas.drawPath(bodyPath, paint);

    // Bottom horizontal crossbar loop
    final bottomPath = Path();
    bottomPath.moveTo(w * 0.42, h * 0.68);
    bottomPath.lineTo(w * 0.42, h * 0.82);
    bottomPath.lineTo(w * 0.58, h * 0.82);
    bottomPath.lineTo(w * 0.58, h * 0.68);
    canvas.drawPath(bottomPath, paint);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// The First-Time / Empty Wardrobe Experience screen for new users in the initial
/// exploration stage with 0 wardrobe items, adhering exactly to the PDF specification.
class FirstTimeWardrobeView extends StatelessWidget {
  final VoidCallback onAddFirstItem;
  final VoidCallback onImportFromPhotos;

  const FirstTimeWardrobeView({
    super.key,
    required this.onAddFirstItem,
    required this.onImportFromPhotos,
  });

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: Alignment.topCenter,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 680),
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            const FansiBrandHeader(),
            const SizedBox(height: 10),
            Text(
              'Your Wardrobe',
              style: FansivibeTypography.headlineMedium.copyWith(
                fontWeight: FontWeight.w700,
              ),
            ),
            const Text(
              'Organize your clothes and build outfits from what you own.',
            ),
            const SizedBox(height: 20),
            DecoratedBox(
              decoration: BoxDecoration(
                color: FansivibeColors.surfaceContainerLow,
                borderRadius: FansivibeRadius.baseBorder,
              ),
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  children: [
                    const CustomPaint(
                      size: Size(54, 54),
                      painter: GoldHangerPainter(
                        color: FansivibeColors.primary,
                      ),
                    ),
                    const SizedBox(height: 12),
                    Text(
                      'Build your smart wardrobe',
                      textAlign: TextAlign.center,
                      style: FansivibeTypography.titleLarge,
                    ),
                    const SizedBox(height: 4),
                    const Text(
                      'Start with one piece. A photo is optional.',
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 14),
                    FilledButton.icon(
                      onPressed: onAddFirstItem,
                      icon: const Icon(Icons.add),
                      label: const Text('Add First Item'),
                    ),
                    TextButton.icon(
                      onPressed: onImportFromPhotos,
                      icon: const Icon(Icons.photo_camera_outlined),
                      label: const Text('Import from Photos'),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
