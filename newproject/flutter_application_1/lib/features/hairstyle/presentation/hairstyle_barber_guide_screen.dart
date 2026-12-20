import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/presentation/widgets/hairstyle_advisor_widgets.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_error_view.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Screen 8 — "Your Barber Guide"
class HairstyleBarberGuideScreen extends StatelessWidget {
  const HairstyleBarberGuideScreen({super.key, required this.controller});

  final HairstyleAdvisorController controller;

  String _formatGuideText(BarberGuideData guide) {
    final buf = StringBuffer()
      ..writeln('${guide.selectedDirection.entry.name} — Barber Guide')
      ..writeln(guide.selectedDirection.entry.tagline)
      ..writeln()
      ..writeln('Instructions for Your Barber:');
    for (final line in guide.instructions) {
      buf.writeln('• $line');
    }
    if (guide.hairCharacteristics.isNotEmpty) {
      buf
        ..writeln()
        ..writeln('Hair Characteristics:');
      for (final item in guide.hairCharacteristics) {
        buf.writeln('• $item');
      }
    }
    if (guide.preservedPreferences.isNotEmpty) {
      buf
        ..writeln()
        ..writeln('Preserved Preferences:');
      for (final item in guide.preservedPreferences) {
        buf.writeln('• $item');
      }
    }
    buf
      ..writeln()
      ..writeln('Maintenance: ${guide.maintenanceGuidance}')
      ..writeln('Styling Routine: ${guide.stylingRoutine}');
    return buf.toString();
  }

  Future<void> _copyAndNotify(
    BuildContext context,
    BarberGuideData guide,
    String message,
  ) async {
    await Clipboard.setData(ClipboardData(text: _formatGuideText(guide)));
    if (!context.mounted) return;
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _showPrintPreview(
    BuildContext context,
    BarberGuideData guide,
  ) async {
    await showDialog<void>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: Text('${guide.selectedDirection.entry.name} — Print Summary'),
        content: SingleChildScrollView(child: Text(_formatGuideText(guide))),
        actions: [
          TextButton(
            onPressed: () {
              Navigator.of(dialogContext).pop();
              _copyAndNotify(
                context,
                guide,
                'Printable barber guide copied to clipboard.',
              );
            },
            child: const Text('Copy Printable Text'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final primary = theme.colorScheme.primary;

    return AnimatedBuilder(
      animation: controller,
      builder: (context, _) {
        final guide = controller.buildBarberGuide();
        if (guide == null) {
          return HairstyleAdvisorScaffold(
            title: 'YOUR BARBER GUIDE',
            body: FansiErrorView(
              message: 'Select a hairstyle direction first.',
              onRetry: () => context.pop(),
            ),
          );
        }

        final entry = guide.selectedDirection.entry;

        return HairstyleAdvisorScaffold(
          title: 'YOUR BARBER GUIDE',
          body: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: 8),
              HairstyleAssetPreview(
                assetPath: entry.imageAsset,
                label: entry.name,
                height: 170,
              ),
              const SizedBox(height: 16),
              Text(
                entry.name,
                style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                  color: onSurface,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                entry.tagline,
                style: FansivibeTypography.bodyLargeWithFamily.copyWith(
                  color: secondary,
                ),
              ),
              const SizedBox(height: 20),

              _sectionCard(
                context,
                title: 'Instructions for Your Barber',
                icon: Icons.content_cut_rounded,
                items: guide.instructions,
                accent: primary,
              ),
              const SizedBox(height: 14),

              if (guide.hairCharacteristics.isNotEmpty) ...[
                _sectionCard(
                  context,
                  title: 'Hair Characteristics',
                  icon: Icons.person_outline_rounded,
                  items: guide.hairCharacteristics,
                  accent: secondary,
                ),
                const SizedBox(height: 14),
              ],

              if (guide.preservedPreferences.isNotEmpty) ...[
                _sectionCard(
                  context,
                  title: 'Preserved Preferences',
                  icon: Icons.shield_outlined,
                  items: guide.preservedPreferences,
                  accent: primary,
                ),
                const SizedBox(height: 14),
              ],

              AdvisorSurfaceCard(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Maintenance & Styling Routine',
                      style: FansivibeTypography.titleLargeWithFamily.copyWith(
                        fontSize: 16,
                        color: onSurface,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Maintenance: ${guide.maintenanceGuidance}',
                      style: FansivibeTypography.bodyMedium.copyWith(
                        color: onSurface,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Styling: ${guide.stylingRoutine}',
                      style: FansivibeTypography.bodyMedium.copyWith(
                        color: secondary,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 14),

              _sectionCard(
                context,
                title: 'Confirm With Your Barber',
                icon: Icons.help_outline_rounded,
                items: guide.confirmWithBarber,
                accent: FansivibeColors.warning,
              ),

              if (controller.saveStatusMessage != null) ...[
                const SizedBox(height: 14),
                AdvisorSurfaceCard(
                  isHighlighted: controller.barberGuideSaved,
                  padding: const EdgeInsets.all(12),
                  child: Text(
                    controller.saveStatusMessage!,
                    style: FansivibeTypography.bodyMedium.copyWith(
                      color: isLight ? primary : onSurface,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ),
              ],
              const SizedBox(height: 20),

              Wrap(
                spacing: 10,
                runSpacing: 10,
                children: [
                  OutlinedButton.icon(
                    key: const Key('barber_guide_save_button'),
                    onPressed: controller.isSaving
                        ? null
                        : () => controller.saveCurrentDirection(
                            fromBarberGuide: true,
                          ),
                    icon: Icon(
                      controller.barberGuideSaved
                          ? Icons.bookmark_added_rounded
                          : Icons.bookmark_border_rounded,
                      size: 18,
                    ),
                    label: Text(controller.barberGuideSaved ? 'Saved' : 'Save'),
                  ),
                  OutlinedButton.icon(
                    key: const Key('barber_guide_share_button'),
                    onPressed: () => _copyAndNotify(
                      context,
                      guide,
                      'Barber guide copied so you can share it.',
                    ),
                    icon: const Icon(Icons.share_outlined, size: 18),
                    label: const Text('Share'),
                  ),
                  OutlinedButton.icon(
                    key: const Key('barber_guide_print_button'),
                    onPressed: () => _showPrintPreview(context, guide),
                    icon: const Icon(Icons.print_outlined, size: 18),
                    label: const Text('Print'),
                  ),
                ],
              ),
              const SizedBox(height: 20),
            ],
          ),
          bottomBar: FansiButton.primary(
            key: const Key('barber_guide_done_button'),
            label: 'Done',
            onPressed: () {
              if (context.canPop()) {
                context.goNamed(RouteNames.stylist);
              } else {
                context.goNamed(RouteNames.stylist);
              }
            },
          ),
        );
      },
    );
  }

  Widget _sectionCard(
    BuildContext context, {
    required String title,
    required IconData icon,
    required List<String> items,
    required Color accent,
  }) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;

    return AdvisorSurfaceCard(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, size: 18, color: accent),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  title,
                  style: FansivibeTypography.titleLargeWithFamily.copyWith(
                    fontSize: 16,
                    color: onSurface,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          for (final item in items) ...[
            Padding(
              padding: const EdgeInsets.only(bottom: 6),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '•  ',
                    style: FansivibeTypography.bodyMedium.copyWith(
                      color: accent,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  Expanded(
                    child: Text(
                      item,
                      style: FansivibeTypography.bodyMedium.copyWith(
                        color: onSurface,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}
