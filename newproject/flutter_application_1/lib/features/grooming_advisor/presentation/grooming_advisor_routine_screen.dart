import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_visual_library.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/widgets/grooming_advisor_widgets.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_feature_adapter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Step 3 of Grooming Advisor: Personalized Daily, Weekly, and (when appropriate) Monthly routine.
class GroomingAdvisorRoutineScreen extends StatelessWidget {
  const GroomingAdvisorRoutineScreen({super.key, required this.controller});

  final GroomingAdvisorController controller;

  String _formatRoutineText(GroomingRoutineResult routine) {
    final buf = StringBuffer(routine.summary);
    void writeSteps(String header, List<GroomingRoutineStep> steps) {
      if (steps.isEmpty) return;
      buf
        ..writeln()
        ..writeln('$header:');
      for (final step in steps) {
        buf.writeln(
          '- ${step.title} (${step.frequency}): ${step.instructions}',
        );
      }
    }

    writeSteps('Daily routine', routine.dailySteps);
    writeSteps('Weekly routine', routine.weeklySteps);
    if (routine.hasMonthlySteps) {
      writeSteps('Monthly upkeep', routine.monthlySteps);
    }
    if (routine.budgetAdjustments.isNotEmpty) {
      buf
        ..writeln()
        ..writeln('Routine adjustments & omissions:');
      for (final adj in routine.budgetAdjustments) {
        buf.writeln('- ${adj.kind.label}: ${adj.title} — ${adj.reason}');
      }
    }
    if (routine.limitationNote != null) {
      buf
        ..writeln()
        ..writeln(routine.limitationNote);
    }
    buf
      ..writeln()
      ..writeln(routine.safetyDisclaimer);
    return buf.toString();
  }

  Future<void> _copyRoutine(
    BuildContext context,
    GroomingRoutineResult routine,
  ) async {
    try {
      await Clipboard.setData(ClipboardData(text: _formatRoutineText(routine)));
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Grooming routine copied to clipboard so you can share it.',
          ),
        ),
      );
    } catch (_) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Could not copy grooming routine. Please try again.'),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final primary = theme.colorScheme.primary;

    return AnimatedBuilder(
      animation: controller,
      builder: (context, _) {
        final routine = controller.result;
        if (routine != null) {
          WidgetsBinding.instance.addPostFrameCallback((_) {
            if (context.mounted) {
              OnboardingFirstValueReporter.reportFromCurrentRoute(
                context,
                FirstValueEvidence.advisorResult,
                journeyId: controller.onboardingJourneyId,
              );
            }
          });
        }
        return GroomingAdvisorScaffold(
          title: 'YOUR ROUTINE',
          stepIndex: 3,
          totalSteps: 3,
          body: routine == null
              ? const Text('No routine generated yet.')
              : Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (controller.profileSyncMessage != null) ...[
                      GroomingSurfaceCard(
                        padding: const EdgeInsets.all(12),
                        child: Text(
                          controller.profileSyncMessage!,
                          key: const Key('grooming_profile_sync_message'),
                          style: FansivibeTypography.labelSmall.copyWith(
                            color: secondary,
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                    ],
                    GroomingSurfaceCard(
                      isSelected: true,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const GroomingSectionLabel('Personalized routine'),
                          const SizedBox(height: 6),
                          Text(
                            routine.summary,
                            style: FansivibeTypography.titleLargeWithFamily
                                .copyWith(color: onSurface),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            routine.safetyDisclaimer,
                            style: FansivibeTypography.labelSmall.copyWith(
                              color: secondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                    if (routine.unknownInfo.isNotEmpty) ...[
                      const SizedBox(height: 12),
                      GroomingSurfaceCard(
                        padding: const EdgeInsets.all(14),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const GroomingSectionLabel(
                              'Missing details & safe defaults',
                            ),
                            const SizedBox(height: 6),
                            for (final item in routine.unknownInfo)
                              Padding(
                                padding: const EdgeInsets.only(bottom: 4),
                                child: Text(
                                  '• $item',
                                  style: FansivibeTypography
                                      .bodyMediumWithFamily
                                      .copyWith(color: onSurface),
                                ),
                              ),
                          ],
                        ),
                      ),
                    ],
                    if (routine.budgetAdjustments.isNotEmpty ||
                        routine.limitationNote != null) ...[
                      const SizedBox(height: 12),
                      GroomingSurfaceCard(
                        key: const Key('grooming_routine_disclosure_card'),
                        padding: const EdgeInsets.all(14),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            GroomingSectionLabel(
                              routine.budgetAdjustments.isNotEmpty
                                  ? 'Routine scope & budget disclosures'
                                  : 'Routine scope notes',
                            ),
                            const SizedBox(height: 6),
                            if (routine.limitationNote != null &&
                                routine.budgetAdjustments.isEmpty)
                              Text(
                                routine.limitationNote!,
                                style: FansivibeTypography.bodyMediumWithFamily
                                    .copyWith(color: onSurface),
                              ),
                            for (final adj in routine.budgetAdjustments)
                              Padding(
                                padding: const EdgeInsets.only(bottom: 6),
                                child: Text.rich(
                                  TextSpan(
                                    style: FansivibeTypography
                                        .bodyMediumWithFamily
                                        .copyWith(color: onSurface),
                                    children: [
                                      TextSpan(
                                        text: '• ${adj.kind.label}: ',
                                        style: TextStyle(
                                          fontWeight: FontWeight.w600,
                                          color: primary,
                                        ),
                                      ),
                                      TextSpan(
                                        text: '${adj.title} — ',
                                        style: const TextStyle(
                                          fontWeight: FontWeight.w600,
                                        ),
                                      ),
                                      TextSpan(text: adj.reason),
                                    ],
                                  ),
                                ),
                              ),
                          ],
                        ),
                      ),
                    ],
                    const SizedBox(height: 18),
                    _RoutineSection(
                      title: 'Daily routine',
                      steps: routine.dailySteps,
                    ),
                    if (routine.weeklySteps.isNotEmpty)
                      _RoutineSection(
                        title: 'Weekly routine',
                        steps: routine.weeklySteps,
                      ),
                    if (routine.hasMonthlySteps)
                      _RoutineSection(
                        title: 'Monthly upkeep',
                        steps: routine.monthlySteps,
                      ),
                    if (controller.saveStatusMessage != null) ...[
                      const SizedBox(height: 6),
                      Text(
                        controller.saveStatusMessage!,
                        key: const Key('grooming_save_status'),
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
                key: const Key('grooming_save_routine_button'),
                label: controller.routineSaved
                    ? 'Routine Saved'
                    : 'Save Routine',
                onPressed: controller.isSaving
                    ? null
                    : controller.saveCurrentRoutine,
              ),
              const SizedBox(height: 8),
              if (routine != null) ...[
                FansiButton.secondary(
                  key: const Key('grooming_share_routine_button'),
                  label: 'Copy to Share',
                  icon: Icons.share_outlined,
                  onPressed: () => _copyRoutine(context, routine),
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

class _RoutineSection extends StatelessWidget {
  const _RoutineSection({required this.title, required this.steps});

  final String title;
  final List<GroomingRoutineStep> steps;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final primary = theme.colorScheme.primary;

    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          GroomingSectionLabel(title),
          const SizedBox(height: 8),
          for (final step in steps) ...[
            Builder(
              builder: (context) {
                final visualEntry = GroomingVisualLibrary.byId(
                  step.visualReferenceId,
                );
                return GroomingSurfaceCard(
                  padding: const EdgeInsets.all(14),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          if (step.visualAssetPath != null) ...[
                            GroomingVisualThumbnail(
                              key: Key('grooming_step_img_${step.id}'),
                              assetPath: step.visualAssetPath!,
                              label: step.title,
                              width: 64,
                              height: 64,
                              onTap: visualEntry == null
                                  ? null
                                  : () => showGroomingVisualDetailSheet(
                                      context,
                                      entry: visualEntry,
                                    ),
                            ),
                            const SizedBox(width: 12),
                          ],
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  '${step.focusArea.label.toUpperCase()} · ~${step.timeEstimateMinutes} MIN',
                                  style: FansivibeTypography.labelSmall
                                      .copyWith(
                                        color: primary,
                                        fontWeight: FontWeight.w600,
                                        letterSpacing: 0.9,
                                        fontSize: 10.5,
                                      ),
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  step.title,
                                  style: FansivibeTypography.bodyLarge.copyWith(
                                    fontWeight: FontWeight.w600,
                                    color: onSurface,
                                  ),
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  step.purpose,
                                  style: FansivibeTypography.labelSmall
                                      .copyWith(color: secondary),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text(
                        step.instructions,
                        style: FansivibeTypography.bodyMediumWithFamily
                            .copyWith(color: onSurface),
                      ),
                      const SizedBox(height: 8),
                      _MetaRow(label: 'Frequency', value: step.frequency),
                      _MetaRow(label: 'Category', value: step.productCategory),
                      _MetaRow(label: 'Usage', value: step.usageGuidance),
                      _MetaRow(
                        label: 'Alternative',
                        value: step.practicalAlternative,
                      ),
                      if (step.cautionNote != null)
                        Padding(
                          padding: const EdgeInsets.only(top: 4),
                          child: Text(
                            step.cautionNote!,
                            style: FansivibeTypography.labelSmall.copyWith(
                              color: secondary,
                              fontStyle: FontStyle.italic,
                            ),
                          ),
                        ),
                    ],
                  ),
                );
              },
            ),
            const SizedBox(height: 10),
          ],
        ],
      ),
    );
  }
}

class _MetaRow extends StatelessWidget {
  const _MetaRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 3),
      child: RichText(
        text: TextSpan(
          style: FansivibeTypography.labelSmall.copyWith(
            color: theme.colorScheme.onSurfaceVariant,
          ),
          children: [
            TextSpan(
              text: '$label: ',
              style: const TextStyle(fontWeight: FontWeight.w600),
            ),
            TextSpan(text: value),
          ],
        ),
      ),
    );
  }
}
