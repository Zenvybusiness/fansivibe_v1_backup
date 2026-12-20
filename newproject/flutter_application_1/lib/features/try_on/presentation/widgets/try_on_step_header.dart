import 'package:flutter/material.dart';

import 'package:fansivibe/features/try_on/data/try_on_models.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Three-step journey indicator and transparent AI/Mock provenance banner
/// shared across all Virtual Try-On screens.
class TryOnStepHeader extends StatelessWidget {
  const TryOnStepHeader({
    required this.currentStep,
    required this.isMock,
    required this.capabilities,
    this.recoveredJobBanner = false,
    super.key,
  });

  /// 1 = Start Try-On, 2 = Choose a Look, 3 = Try-On Preview.
  final int currentStep;
  final bool isMock;
  final TryOnCapabilities capabilities;
  final bool recoveredJobBanner;

  static const _labels = ['Upload Photo', 'Choose Look', 'Preview'];

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _ProviderBanner(isMock: isMock, capabilities: capabilities),
        if (recoveredJobBanner) ...[
          const SizedBox(height: 10),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            decoration: BoxDecoration(
              color: FansivibeColors.primaryContainer,
              borderRadius: FansivibeRadius.smBorder,
            ),
            child: Row(
              children: [
                const Icon(
                  Icons.restore_rounded,
                  size: 16,
                  color: FansivibeColors.primary,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Resumed your previous try-on job.',
                    style: FansivibeTypography.labelMediumWithFamily.copyWith(
                      color: FansivibeColors.primary,
                      letterSpacing: 0.2,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
        const SizedBox(height: 14),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: [
              for (var i = 0; i < _labels.length; i++) ...[
                if (i > 0)
                  Container(
                    width: 16,
                    height: 2,
                    margin: const EdgeInsets.symmetric(horizontal: 6),
                    color: (i + 1) <= currentStep
                        ? FansivibeColors.primary
                        : FansivibeColors.outlineVariant,
                  ),
                _StepPill(
                  stepNumber: i + 1,
                  label: _labels[i],
                  isActive: (i + 1) == currentStep,
                  isCompleted: (i + 1) < currentStep,
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }
}

class _StepPill extends StatelessWidget {
  const _StepPill({
    required this.stepNumber,
    required this.label,
    required this.isActive,
    required this.isCompleted,
  });

  final int stepNumber;
  final String label;
  final bool isActive;
  final bool isCompleted;

  @override
  Widget build(BuildContext context) {
    final bgColor = isActive
        ? FansivibeColors.primary
        : isCompleted
        ? FansivibeColors.primaryContainer
        : FansivibeColors.surfaceContainer;
    final fgColor = isActive
        ? FansivibeColors.onPrimary
        : isCompleted
        ? FansivibeColors.primary
        : FansivibeColors.secondary;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: bgColor,
        borderRadius: FansivibeRadius.fullBorder,
        border: Border.all(
          color: isActive || isCompleted
              ? FansivibeColors.primary.withValues(alpha: 0.35)
              : FansivibeColors.outlineVariant,
        ),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (isCompleted)
            Icon(Icons.check_rounded, size: 14, color: fgColor)
          else
            Text(
              '$stepNumber',
              style: FansivibeTypography.labelSmallWithFamily.copyWith(
                color: fgColor,
                fontWeight: FontWeight.w700,
              ),
            ),
          const SizedBox(width: 5),
          Text(
            label,
            style: FansivibeTypography.labelSmallWithFamily.copyWith(
              color: fgColor,
              fontWeight: isActive ? FontWeight.w700 : FontWeight.w500,
            ),
          ),
        ],
      ),
    );
  }
}

class _ProviderBanner extends StatelessWidget {
  const _ProviderBanner({required this.isMock, required this.capabilities});

  final bool isMock;
  final TryOnCapabilities capabilities;

  @override
  Widget build(BuildContext context) {
    if (isMock) {
      return Container(
        width: double.infinity,
        padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 14),
        decoration: BoxDecoration(
          color: FansivibeColors.warning,
          borderRadius: FansivibeRadius.smdBorder,
        ),
        child: Text(
          'TEST DATA — NOT AI TRY-ON',
          textAlign: TextAlign.center,
          style: FansivibeTypography.labelMediumWithFamily.copyWith(
            color: FansivibeColors.surfaceContainerLowest,
            fontWeight: FontWeight.w700,
            letterSpacing: 1.0,
          ),
        ),
      );
    }

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 14),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainer,
        borderRadius: FansivibeRadius.smdBorder,
        border: Border.all(
          color: FansivibeColors.primary.withValues(alpha: 0.45),
        ),
      ),
      child: Column(
        children: [
          Wrap(
            alignment: WrapAlignment.center,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 6,
            runSpacing: 4,
            children: [
              const Icon(
                Icons.auto_awesome_rounded,
                size: 16,
                color: FansivibeColors.primary,
              ),
              Text(
                'AI Try-On Result',
                style: FansivibeTypography.labelMediumWithFamily.copyWith(
                  color: FansivibeColors.primary,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 0.4,
                ),
              ),
              if (capabilities.aiDisclosureRequired || !isMock)
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 6,
                    vertical: 2,
                  ),
                  decoration: BoxDecoration(
                    color: FansivibeColors.primaryContainer,
                    borderRadius: FansivibeRadius.fullBorder,
                  ),
                  child: Text(
                    'AI MODIFIED',
                    style: FansivibeTypography.labelSmallWithFamily.copyWith(
                      color: FansivibeColors.primary,
                      fontSize: 9.5,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 2),
          Text(
            'Visual representation only; does not represent physical garment sizing or fit.',
            textAlign: TextAlign.center,
            style: FansivibeTypography.labelSmallWithFamily.copyWith(
              color: FansivibeColors.secondary,
              fontSize: 11,
            ),
          ),
        ],
      ),
    );
  }
}
