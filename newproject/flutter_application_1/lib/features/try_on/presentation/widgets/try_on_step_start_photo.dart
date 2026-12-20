import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import 'package:fansivibe/features/try_on/data/try_on_models.dart';
import 'package:fansivibe/shared/components/fansi_image_well.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Screen 1 — Virtual Try-On (Upload / Capture Photo + Benefit Indicators + Privacy).
class TryOnStepStartPhoto extends StatelessWidget {
  const TryOnStepStartPhoto({
    required this.personBytes,
    required this.personDimensions,
    required this.imageError,
    required this.isProcessingPhoto,
    required this.consentAccepted,
    required this.capabilities,
    required this.onPickImage,
    required this.onRemovePhoto,
    required this.onConsentChanged,
    required this.onContinue,
    super.key,
  });

  final Uint8List? personBytes;
  final (int, int)? personDimensions;
  final String? imageError;
  final bool isProcessingPhoto;
  final bool consentAccepted;
  final TryOnCapabilities capabilities;
  final ValueChanged<ImageSource> onPickImage;
  final VoidCallback onRemovePhoto;
  final ValueChanged<bool> onConsentChanged;
  final VoidCallback onContinue;

  @override
  Widget build(BuildContext context) {
    final bytes = personBytes;
    final hasPhoto = bytes != null && bytes.isNotEmpty;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Virtual Try-On',
          style: FansivibeTypography.headlineMediumWithFamily.copyWith(
            fontSize: 28,
            fontWeight: FontWeight.w500,
            color: FansivibeColors.onSurface,
            height: 1.15,
          ),
        ),
        const SizedBox(height: 6),
        Text(
          'See how clothes look on you before you buy or save them to your wardrobe.',
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            fontSize: 14,
            color: FansivibeColors.onSurface.withValues(alpha: 0.88),
            height: 1.35,
          ),
        ),
        const SizedBox(height: 18),

        // Three equally distributed benefit indicators with vertical dividers
        const _BenefitIndicatorsRow(),
        const SizedBox(height: 18),

        // Large soft-sage photo upload panel
        _PhotoUploadPanel(
          personBytes: bytes,
          personDimensions: personDimensions,
          isProcessingPhoto: isProcessingPhoto,
          hasPhoto: hasPhoto,
          onPickGallery: () => onPickImage(ImageSource.gallery),
          onPickCamera: () => onPickImage(ImageSource.camera),
          onRemovePhoto: onRemovePhoto,
        ),

        if (imageError != null) ...[
          const SizedBox(height: 10),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: FansivibeColors.error.withValues(alpha: 0.1),
              borderRadius: FansivibeRadius.smBorder,
              border: Border.all(
                color: FansivibeColors.error.withValues(alpha: 0.35),
              ),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(
                  Icons.warning_amber_rounded,
                  size: 18,
                  color: FansivibeColors.error,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    imageError!,
                    style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                      color: FansivibeColors.error,
                      fontSize: 13,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],

        const SizedBox(height: 14),

        // Sand-coloured privacy & consent card
        _PrivacyConsentCard(
          consentAccepted: consentAccepted,
          onConsentChanged: onConsentChanged,
        ),
      ],
    );
  }
}

/// Bottom Continue CTA bar for Screen 1.
class TryOnStartPhotoBottomBar extends StatelessWidget {
  const TryOnStartPhotoBottomBar({
    required this.isProcessingPhoto,
    required this.onContinue,
    super.key,
  });

  final bool isProcessingPhoto;
  final VoidCallback onContinue;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: double.infinity,
      height: 50,
      child: FilledButton(
        key: const ValueKey('tryon_step1_continue_button'),
        onPressed: isProcessingPhoto ? null : onContinue,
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
            Text('Continue'),
            SizedBox(width: 8),
            Icon(Icons.arrow_forward_rounded, size: 18),
          ],
        ),
      ),
    );
  }
}

class _BenefitIndicatorsRow extends StatelessWidget {
  const _BenefitIndicatorsRow();

  @override
  Widget build(BuildContext context) {
    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Expanded(
            child: _BenefitColumn(
              icon: Icons.person_outline_rounded,
              label: 'Your style\non you',
            ),
          ),
          VerticalDivider(
            width: 1,
            thickness: 1,
            color: FansivibeColors.outlineVariant.withValues(alpha: 0.7),
          ),
          const Expanded(
            child: _BenefitColumn(
              icon: Icons.checkroom_outlined,
              label: 'Use your\nwardrobe',
            ),
          ),
          VerticalDivider(
            width: 1,
            thickness: 1,
            color: FansivibeColors.outlineVariant.withValues(alpha: 0.7),
          ),
          const Expanded(
            child: _BenefitColumn(
              icon: Icons.auto_awesome_outlined,
              label: 'Explore\nnew looks',
            ),
          ),
        ],
      ),
    );
  }
}

class _BenefitColumn extends StatelessWidget {
  const _BenefitColumn({required this.icon, required this.label});

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 22, color: FansivibeColors.primary),
          const SizedBox(height: 6),
          Text(
            label,
            textAlign: TextAlign.center,
            style: FansivibeTypography.bodyMediumWithFamily.copyWith(
              fontSize: 12.5,
              height: 1.25,
              color: FansivibeColors.onSurface,
            ),
          ),
        ],
      ),
    );
  }
}

class _PhotoUploadPanel extends StatelessWidget {
  const _PhotoUploadPanel({
    required this.personBytes,
    required this.personDimensions,
    required this.isProcessingPhoto,
    required this.hasPhoto,
    required this.onPickGallery,
    required this.onPickCamera,
    required this.onRemovePhoto,
  });

  final Uint8List? personBytes;
  final (int, int)? personDimensions;
  final bool isProcessingPhoto;
  final bool hasPhoto;
  final VoidCallback onPickGallery;
  final VoidCallback onPickCamera;
  final VoidCallback onRemovePhoto;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(18, 20, 18, 18),
      decoration: BoxDecoration(
        color: FansivibeColors.primaryContainer.withValues(alpha: 0.72),
        borderRadius: BorderRadius.circular(16),
      ),
      child: isProcessingPhoto
          ? const SizedBox(
              height: 290,
              child: Center(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    CircularProgressIndicator(),
                    SizedBox(height: 12),
                    Text('Validating photo…'),
                  ],
                ),
              ),
            )
          : hasPhoto
          ? _buildSelectedPhotoView(personBytes!)
          : _buildEmptyUploadView(),
    );
  }

  Widget _buildEmptyUploadView() {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        // Silhouette inside 4 framing corner indicators
        SizedBox(
          width: 170,
          height: 185,
          child: CustomPaint(painter: _SilhouetteFramePainter()),
        ),
        const SizedBox(height: 12),
        Text(
          'Add a clear, front-facing\nfull-body photo',
          textAlign: TextAlign.center,
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            fontSize: 14,
            height: 1.3,
            color: FansivibeColors.onSurface,
          ),
        ),
        const SizedBox(height: 16),
        SizedBox(
          width: double.infinity,
          height: 46,
          child: FilledButton.icon(
            onPressed: onPickGallery,
            icon: const Icon(Icons.photo_outlined, size: 19),
            label: const Text('Choose a photo'),
            style: FilledButton.styleFrom(
              backgroundColor: FansivibeColors.primary,
              foregroundColor: FansivibeColors.onPrimary,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(10),
              ),
              textStyle: FansivibeTypography.bodyLargeWithFamily.copyWith(
                fontSize: 14,
                fontWeight: FontWeight.w500,
              ),
            ),
          ),
        ),
        const SizedBox(height: 10),
        SizedBox(
          width: double.infinity,
          height: 46,
          child: OutlinedButton.icon(
            onPressed: onPickCamera,
            icon: const Icon(Icons.camera_alt_outlined, size: 19),
            label: const Text('Take photo'),
            style: OutlinedButton.styleFrom(
              backgroundColor: FansivibeColors.surfaceContainerLowest,
              foregroundColor: FansivibeColors.onSurface,
              side: const BorderSide(color: FansivibeColors.outline),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(10),
              ),
              textStyle: FansivibeTypography.bodyLargeWithFamily.copyWith(
                fontSize: 14,
                fontWeight: FontWeight.w500,
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildSelectedPhotoView(Uint8List bytes) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Stack(
          children: [
            Container(
              height: 220,
              width: double.infinity,
              decoration: BoxDecoration(
                color: FansivibeColors.surfaceContainerLowest,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(
                  color: FansivibeColors.primary.withValues(alpha: 0.45),
                  width: 1.5,
                ),
              ),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(11),
                child: Image.memory(
                  bytes,
                  fit: BoxFit.cover,
                  errorBuilder: (_, __, ___) => const FansiImageWell(
                    icon: Icons.person_outline_rounded,
                    color: FansivibeColors.primary,
                  ),
                ),
              ),
            ),
            Positioned(
              bottom: 8,
              left: 8,
              child: Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 4,
                ),
                decoration: BoxDecoration(
                  color: FansivibeColors.primary.withValues(alpha: 0.92),
                  borderRadius: FansivibeRadius.fullBorder,
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(
                      Icons.check_circle_rounded,
                      size: 14,
                      color: FansivibeColors.onPrimary,
                    ),
                    const SizedBox(width: 5),
                    Text(
                      personDimensions != null
                          ? 'Photo ready (${personDimensions!.$1}×${personDimensions!.$2})'
                          : 'Photo ready',
                      style: FansivibeTypography.labelSmallWithFamily.copyWith(
                        color: FansivibeColors.onPrimary,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            Expanded(
              child: SizedBox(
                height: 44,
                child: FilledButton.icon(
                  onPressed: onPickGallery,
                  icon: const Icon(Icons.photo_library_outlined, size: 18),
                  label: const Text('Replace Photo'),
                  style: FilledButton.styleFrom(
                    backgroundColor: FansivibeColors.primary,
                    foregroundColor: FansivibeColors.onPrimary,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(10),
                    ),
                  ),
                ),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: SizedBox(
                height: 44,
                child: OutlinedButton.icon(
                  onPressed: onRemovePhoto,
                  icon: const Icon(Icons.delete_outline_rounded, size: 18),
                  label: const Text('Remove'),
                  style: OutlinedButton.styleFrom(
                    backgroundColor: FansivibeColors.surfaceContainerLowest,
                    foregroundColor: FansivibeColors.onSurface,
                    side: const BorderSide(color: FansivibeColors.outline),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(10),
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ],
    );
  }
}

class _PrivacyConsentCard extends StatelessWidget {
  const _PrivacyConsentCard({
    required this.consentAccepted,
    required this.onConsentChanged,
  });

  final bool consentAccepted;
  final ValueChanged<bool> onConsentChanged;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
      decoration: BoxDecoration(
        color: FansivibeColors.sand.withValues(alpha: 0.72),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Padding(
            padding: EdgeInsets.only(top: 2),
            child: Icon(
              Icons.verified_user_outlined,
              size: 20,
              color: FansivibeColors.primary,
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: GestureDetector(
              onTap: () => onConsentChanged(!consentAccepted),
              child: Text(
                'Your photo is used only to create a virtual preview for you. '
                'Photos are stored privately and automatically deleted after 24 hours '
                '(results after 72 hours).',
                style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  fontSize: 12.5,
                  height: 1.35,
                  color: FansivibeColors.onSurface,
                ),
              ),
            ),
          ),
          SizedBox(
            width: 32,
            height: 32,
            child: Checkbox(
              key: const ValueKey('tryon_consent_checkbox'),
              value: consentAccepted,
              activeColor: FansivibeColors.primary,
              onChanged: (val) => onConsentChanged(val ?? false),
            ),
          ),
        ],
      ),
    );
  }
}

/// Paints the four framing corner indicators and a dashed full-body human
/// silhouette matching the reference illustration.
class _SilhouetteFramePainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final cornerPaint = Paint()
      ..color = FansivibeColors.onSurface.withValues(alpha: 0.75)
      ..strokeWidth = 1.6
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round;

    const cLen = 14.0;
    const pad = 4.0;
    final left = pad;
    final top = pad;
    final right = size.width - pad;
    final bottom = size.height - pad;

    // Top-left corner
    canvas.drawPath(
      Path()
        ..moveTo(left, top + cLen)
        ..lineTo(left, top)
        ..lineTo(left + cLen, top),
      cornerPaint,
    );
    // Top-right corner
    canvas.drawPath(
      Path()
        ..moveTo(right - cLen, top)
        ..lineTo(right, top)
        ..lineTo(right, top + cLen),
      cornerPaint,
    );
    // Bottom-left corner
    canvas.drawPath(
      Path()
        ..moveTo(left, bottom - cLen)
        ..lineTo(left, bottom)
        ..lineTo(left + cLen, bottom),
      cornerPaint,
    );
    // Bottom-right corner
    canvas.drawPath(
      Path()
        ..moveTo(right - cLen, bottom)
        ..lineTo(right, bottom)
        ..lineTo(right, bottom - cLen),
      cornerPaint,
    );

    // Full-body human silhouette path centered horizontally
    final cx = size.width / 2;
    final h = size.height;

    final bodyPath = Path();
    // Head
    bodyPath.addOval(
      Rect.fromCenter(center: Offset(cx, h * 0.14), width: 22, height: 26),
    );

    // Torso, arms & legs
    final outline = Path()
      ..moveTo(cx - 7, h * 0.22)
      ..lineTo(cx - 10, h * 0.26)
      ..quadraticBezierTo(cx - 26, h * 0.28, cx - 28, h * 0.36)
      ..lineTo(cx - 33, h * 0.57)
      ..quadraticBezierTo(cx - 34, h * 0.61, cx - 28, h * 0.61)
      ..lineTo(cx - 23, h * 0.42)
      ..lineTo(cx - 19, h * 0.56)
      ..lineTo(cx - 20, h * 0.88)
      ..quadraticBezierTo(cx - 20, h * 0.92, cx - 14, h * 0.92)
      ..lineTo(cx - 8, h * 0.92)
      ..lineTo(cx - 6, h * 0.63)
      ..lineTo(cx, h * 0.61)
      ..lineTo(cx + 6, h * 0.63)
      ..lineTo(cx + 8, h * 0.92)
      ..lineTo(cx + 14, h * 0.92)
      ..quadraticBezierTo(cx + 20, h * 0.92, cx + 20, h * 0.88)
      ..lineTo(cx + 19, h * 0.56)
      ..lineTo(cx + 23, h * 0.42)
      ..lineTo(cx + 28, h * 0.61)
      ..quadraticBezierTo(cx + 34, h * 0.61, cx + 33, h * 0.57)
      ..lineTo(cx + 28, h * 0.36)
      ..quadraticBezierTo(cx + 26, h * 0.28, cx + 10, h * 0.26)
      ..lineTo(cx + 7, h * 0.22)
      ..close();

    final silhouetteFill = Paint()
      ..color = FansivibeColors.surfaceContainerLowest.withValues(alpha: 0.45)
      ..style = PaintingStyle.fill;
    canvas.drawPath(bodyPath, silhouetteFill);
    canvas.drawPath(outline, silhouetteFill);

    final dashPaint = Paint()
      ..color = FansivibeColors.onSurface.withValues(alpha: 0.72)
      ..strokeWidth = 1.4
      ..style = PaintingStyle.stroke;

    _drawDashedPath(canvas, bodyPath, dashPaint);
    _drawDashedPath(canvas, outline, dashPaint);
  }

  void _drawDashedPath(Canvas canvas, Path path, Paint paint) {
    const dashWidth = 4.0;
    const dashSpace = 3.0;
    for (final metric in path.computeMetrics()) {
      var distance = 0.0;
      while (distance < metric.length) {
        final next = (distance + dashWidth).clamp(0.0, metric.length);
        canvas.drawPath(metric.extractPath(distance, next), paint);
        distance += dashWidth + dashSpace;
      }
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
