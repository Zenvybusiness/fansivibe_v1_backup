import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/presentation/hairstyle_camera_screen.dart';
import 'package:fansivibe/features/hairstyle/presentation/widgets/hairstyle_advisor_widgets.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Screen 3 — "Add your current hair photos"
class HairstylePhotosScreen extends StatefulWidget {
  const HairstylePhotosScreen({
    super.key,
    required this.controller,
    this.pickImage = _defaultPickImage,
    this.cameraBackend = const DefaultHairstyleCameraBackend(),
  });

  final HairstyleAdvisorController controller;
  final Future<XFile?> Function(ImageSource source) pickImage;
  final HairstyleCameraBackend cameraBackend;

  static Future<XFile?> _defaultPickImage(ImageSource source) {
    return ImagePicker().pickImage(
      source: source,
      maxWidth: 1024,
      maxHeight: 1024,
    );
  }

  @override
  State<HairstylePhotosScreen> createState() => _HairstylePhotosScreenState();
}

class _HairstylePhotosScreenState extends State<HairstylePhotosScreen> {
  HairPhotoAngle? _loadingAngle;
  String? _errorMessage;

  Future<void> _openCamera(HairPhotoAngle angle) async {
    setState(() {
      _errorMessage = null;
    });
    final attachment = await Navigator.of(context).push<HairPhotoAttachment>(
      MaterialPageRoute<HairPhotoAttachment>(
        builder: (_) => HairstyleCameraScreen(
          angle: angle,
          cameraBackend: widget.cameraBackend,
        ),
      ),
    );
    if (!mounted || attachment == null) return;
    widget.controller.setPhoto(angle, attachment.bytes, attachment.filename);
  }

  Future<void> _selectFromGallery(HairPhotoAngle angle) async {
    setState(() {
      _loadingAngle = angle;
      _errorMessage = null;
    });
    try {
      final file = await widget.pickImage(ImageSource.gallery);
      if (!mounted) return;
      if (file == null) {
        setState(() => _loadingAngle = null);
        return;
      }
      final bytes = await file.readAsBytes();
      if (!mounted) return;
      if (bytes.isEmpty) {
        setState(() {
          _loadingAngle = null;
          _errorMessage =
              'Selected photo was empty. Please choose another image.';
        });
        return;
      }
      widget.controller.setPhoto(angle, bytes, file.name);
      setState(() => _loadingAngle = null);
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _loadingAngle = null;
        _errorMessage = 'Could not load the selected photo. Please try again.';
      });
    }
  }

  Future<void> _showSourceSheet(HairPhotoAngle angle) async {
    final source = await showModalBottomSheet<ImageSource>(
      context: context,
      builder: (sheetContext) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              key: Key('source_camera_${angle.name}'),
              leading: const Icon(Icons.photo_camera_outlined),
              title: const Text('Take photo with camera'),
              onTap: () => Navigator.of(sheetContext).pop(ImageSource.camera),
            ),
            ListTile(
              key: Key('source_gallery_${angle.name}'),
              leading: const Icon(Icons.photo_library_outlined),
              title: const Text('Choose from gallery'),
              onTap: () => Navigator.of(sheetContext).pop(ImageSource.gallery),
            ),
          ],
        ),
      ),
    );
    if (source == null || !mounted) return;
    if (source == ImageSource.camera) {
      await _openCamera(angle);
    } else {
      await _selectFromGallery(angle);
    }
  }

  Future<void> _showPhotoPreview(
    HairPhotoAngle angle,
    HairPhotoAttachment attachment,
  ) async {
    await showDialog<void>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: Text(angle.label),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(FansivibeRadius.smd),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxHeight: 320),
                child: Image.memory(
                  attachment.bytes,
                  fit: BoxFit.contain,
                  errorBuilder: (context, _, __) => Padding(
                    padding: const EdgeInsets.all(24),
                    child: Text('Preview ready (${attachment.filename})'),
                  ),
                ),
              ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () {
              Navigator.of(dialogContext).pop();
              _openCamera(angle);
            },
            child: const Text('Retake'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: const Text('Done'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;

    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final canContinue = widget.controller.hasRequiredFrontPhoto;

        return HairstyleAdvisorScaffold(
          title: 'CURRENT HAIR PHOTOS',
          body: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: 8),
              Text(
                'Add your current hair photos',
                style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                  color: onSurface,
                ),
              ),
              const SizedBox(height: 10),
              Text(
                'Clear photos help us understand your current hairstyle.',
                style: FansivibeTypography.bodyLargeWithFamily.copyWith(
                  color: secondary,
                ),
              ),
              if (_errorMessage != null) ...[
                const SizedBox(height: 14),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: FansivibeColors.error.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(FansivibeRadius.smd),
                  ),
                  child: Text(
                    _errorMessage!,
                    style: FansivibeTypography.bodyMedium.copyWith(
                      color: FansivibeColors.error,
                    ),
                  ),
                ),
              ],
              const SizedBox(height: 20),
              for (final angle in HairPhotoAngle.values) ...[
                _buildAngleSlot(context, angle),
                const SizedBox(height: 14),
              ],
              const SizedBox(height: 6),
              AdvisorSurfaceCard(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Icon(
                          Icons.lock_outline_rounded,
                          size: 18,
                          color: theme.colorScheme.primary,
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            'Your photos are used to support your hairstyle recommendation.',
                            style: FansivibeTypography.bodyMedium.copyWith(
                              color: onSurface,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Photos stay attached to this session for your reference. Automated vision measurement is not run here.',
                      style: FansivibeTypography.labelSmall.copyWith(
                        color: secondary,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 16),
            ],
          ),
          bottomBar: FansiButton.primary(
            key: const Key('photos_continue_button'),
            label: 'Continue',
            onPressed: canContinue
                ? () => context.pushNamed(
                    RouteNames.hairstyleDetailsForm,
                    extra: widget.controller,
                  )
                : null,
          ),
        );
      },
    );
  }

  Widget _buildAngleSlot(BuildContext context, HairPhotoAngle angle) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final primary = theme.colorScheme.primary;
    final attachment = widget.controller.photos[angle];
    final isLoading = _loadingAngle == angle;

    return AdvisorSurfaceCard(
      key: Key('photo_slot_${angle.name}'),
      isHighlighted: attachment != null,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  angle.label,
                  style: FansivibeTypography.titleLargeWithFamily.copyWith(
                    fontSize: 17,
                    color: onSurface,
                  ),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: angle.isRequired
                      ? primary.withValues(alpha: 0.14)
                      : theme.colorScheme.surfaceContainerHighest,
                  borderRadius: BorderRadius.circular(FansivibeRadius.full),
                ),
                child: Text(
                  angle.isRequired ? 'Required' : 'Optional',
                  style: FansivibeTypography.labelSmall.copyWith(
                    color: angle.isRequired
                        ? (isLight ? primary : onSurface)
                        : secondary,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          if (isLoading)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 20),
              child: Center(child: CircularProgressIndicator()),
            )
          else if (attachment != null) ...[
            InkWell(
              key: Key('preview_photo_${angle.name}'),
              borderRadius: BorderRadius.circular(FansivibeRadius.smd),
              onTap: () => _showPhotoPreview(angle, attachment),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(FansivibeRadius.smd),
                child: SizedBox(
                  width: double.infinity,
                  height: 150,
                  child: Image.memory(
                    attachment.bytes,
                    fit: BoxFit.cover,
                    errorBuilder: (context, _, __) => Container(
                      color: theme.colorScheme.surfaceContainerHighest,
                      alignment: Alignment.center,
                      child: Text(
                        'Preview ready (${attachment.filename})',
                        style: FansivibeTypography.bodyMedium.copyWith(
                          color: secondary,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
            const SizedBox(height: 12),
            Wrap(
              spacing: 10,
              runSpacing: 8,
              children: [
                OutlinedButton.icon(
                  key: Key('retake_photo_${angle.name}'),
                  onPressed: () => _openCamera(angle),
                  icon: const Icon(Icons.photo_camera_outlined, size: 18),
                  label: const Text('Retake'),
                ),
                OutlinedButton.icon(
                  key: Key('replace_photo_${angle.name}'),
                  onPressed: () => _showSourceSheet(angle),
                  icon: const Icon(Icons.refresh_rounded, size: 18),
                  label: const Text('Replace'),
                ),
                TextButton.icon(
                  key: Key('remove_photo_${angle.name}'),
                  onPressed: () => widget.controller.removePhoto(angle),
                  icon: const Icon(Icons.delete_outline_rounded, size: 18),
                  label: const Text('Remove'),
                ),
              ],
            ),
          ] else ...[
            Wrap(
              spacing: 10,
              runSpacing: 8,
              children: [
                OutlinedButton.icon(
                  key: Key('camera_photo_${angle.name}'),
                  onPressed: () => _openCamera(angle),
                  icon: const Icon(Icons.photo_camera_outlined, size: 18),
                  label: const Text('Camera'),
                ),
                OutlinedButton.icon(
                  key: Key('gallery_photo_${angle.name}'),
                  onPressed: () => _selectFromGallery(angle),
                  icon: const Icon(Icons.photo_library_outlined, size: 18),
                  label: const Text('Gallery'),
                ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}
