import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_controller.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/beard_advisor/presentation/widgets/beard_advisor_widgets.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Step 4 of Beard Advisor: Actionable Barber Guide & Save.
class BeardBarberGuideScreen extends StatelessWidget {
  const BeardBarberGuideScreen({super.key, required this.controller});

  final BeardAdvisorController controller;

  String _formatGuideText(BeardBarberGuideData guide) {
    final buf = StringBuffer(guide.styleName);
    void writeSection(String header, List<String> items) {
      if (items.isEmpty) return;
      buf
        ..writeln()
        ..writeln('$header:');
      for (final item in items) {
        buf.writeln('- $item');
      }
    }

    writeSection('Practical instructions', guide.practicalInstructions);
    writeSection('What to preserve', guide.whatToPreserve);
    writeSection('What to change', guide.whatToChange);
    writeSection('Maintenance schedule', guide.maintenanceSchedule);
    writeSection('Confirm with your barber', guide.confirmWithBarber);
    return buf.toString();
  }

  Future<void> _copyGuide(
    BuildContext context,
    BeardBarberGuideData guide,
  ) async {
    try {
      await Clipboard.setData(ClipboardData(text: _formatGuideText(guide)));
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Barber guide copied to clipboard so you can share it.',
          ),
        ),
      );
    } catch (_) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Could not copy barber guide. Please try again.'),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final primary = theme.colorScheme.primary;
    final onSurface = theme.colorScheme.onSurface;

    return AnimatedBuilder(
      animation: controller,
      builder: (context, _) {
        final guide = controller.buildBarberGuide();
        return BeardAdvisorScaffold(
          title: 'BARBER GUIDE',
          stepIndex: 4,
          totalSteps: 4,
          body: guide == null
              ? const Text('No beard direction selected yet.')
              : Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      guide.styleName,
                      style: FansivibeTypography.headlineMediumWithFamily
                          .copyWith(color: onSurface),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Share these instructions with your barber or use them as your home trimming reference.',
                      style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                    const SizedBox(height: 12),
                    BeardVisualThumbnail(
                      key: const Key('beard_barber_guide_image'),
                      assetPath: guide.assetPath,
                      label: guide.styleName,
                      height: 180,
                    ),
                    const SizedBox(height: 16),
                    _GuideSection(
                      title: 'Practical instructions',
                      items: guide.practicalInstructions,
                    ),
                    _GuideSection(
                      title: 'What to preserve',
                      items: guide.whatToPreserve,
                    ),
                    _GuideSection(
                      title: 'What to change',
                      items: guide.whatToChange,
                    ),
                    _GuideSection(
                      title: 'Maintenance schedule',
                      items: guide.maintenanceSchedule,
                    ),
                    _GuideSection(
                      title: 'Confirm with your barber',
                      items: guide.confirmWithBarber,
                    ),
                    if (controller.saveStatusMessage != null) ...[
                      const SizedBox(height: 6),
                      Text(
                        controller.saveStatusMessage!,
                        key: const Key('beard_barber_save_status'),
                        style: FansivibeTypography.labelSmall.copyWith(
                          color: primary,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ],
                  ],
                ),
          bottomBar: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              FansiButton.primary(
                key: const Key('beard_save_barber_guide'),
                label: controller.barberGuideSaved
                    ? 'Saved to Saved Looks'
                    : 'Save Beard Look & Guide',
                onPressed: controller.isSaving
                    ? null
                    : () => controller.saveCurrentDirection(
                        fromBarberGuide: true,
                      ),
              ),
              const SizedBox(height: 8),
              if (guide != null) ...[
                FansiButton.secondary(
                  key: const Key('beard_barber_share_button'),
                  label: 'Copy to Share',
                  icon: Icons.share_outlined,
                  onPressed: () => _copyGuide(context, guide),
                ),
                const SizedBox(height: 8),
              ],
              FansiButton.secondary(
                label: 'Done',
                onPressed: () => context.pop(),
              ),
            ],
          ),
        );
      },
    );
  }
}

class _GuideSection extends StatelessWidget {
  const _GuideSection({required this.title, required this.items});

  final String title;
  final List<String> items;

  @override
  Widget build(BuildContext context) {
    final onSurface = Theme.of(context).colorScheme.onSurface;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: BeardSurfaceCard(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            BeardSectionLabel(title),
            const SizedBox(height: 8),
            for (final item in items)
              Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Text(
                  '• $item',
                  style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                    color: onSurface,
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
