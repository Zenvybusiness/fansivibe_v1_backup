import 'package:flutter/material.dart';

import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_visual_library.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/visual_assets/visual_asset_credits_sheet.dart';

/// Digital Atelier scaffold for Grooming Advisor screens.
class GroomingAdvisorScaffold extends StatelessWidget {
  const GroomingAdvisorScaffold({
    super.key,
    required this.title,
    required this.stepIndex,
    required this.totalSteps,
    required this.body,
    this.bottomBar,
    this.onBack,
  });

  final String title;
  final int stepIndex;
  final int totalSteps;
  final Widget body;
  final Widget? bottomBar;
  final VoidCallback? onBack;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;
    final primary = theme.colorScheme.primary;
    final progress = (stepIndex / totalSteps).clamp(0.0, 1.0);

    return Scaffold(
      backgroundColor: theme.scaffoldBackgroundColor,
      appBar: AppBar(
        backgroundColor: theme.scaffoldBackgroundColor,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        leading: IconButton(
          icon: Icon(Icons.arrow_back_rounded, color: onSurface),
          tooltip: 'Back',
          onPressed: onBack ?? () => Navigator.of(context).maybePop(),
        ),
        title: FittedBox(
          fit: BoxFit.scaleDown,
          child: Text(
            title,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: FansivibeTypography.labelMediumWithFamily.copyWith(
              letterSpacing: 1.5,
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: isLight ? FansivibeColors.primary : onSurface,
            ),
          ),
        ),
        centerTitle: true,
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(36),
          child: Padding(
            padding: const EdgeInsets.fromLTRB(20, 0, 20, 8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Expanded(
                      child: Text(
                        'Step $stepIndex of $totalSteps',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: FansivibeTypography.labelSmall.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Text(
                      '${(progress * 100).round()}%',
                      style: FansivibeTypography.labelSmall.copyWith(
                        color: primary,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 5),
                ClipRRect(
                  borderRadius: BorderRadius.circular(99),
                  child: LinearProgressIndicator(
                    value: progress,
                    minHeight: 4,
                    backgroundColor: theme.colorScheme.outlineVariant
                        .withValues(alpha: 0.35),
                    valueColor: AlwaysStoppedAnimation<Color>(primary),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final horizontalPadding = maxWidth > 600 ? 40.0 : 20.0;
            final contentMaxWidth = maxWidth > 600 ? 580.0 : double.infinity;

            return Column(
              children: [
                Expanded(
                  child: SingleChildScrollView(
                    physics: const BouncingScrollPhysics(),
                    child: Center(
                      child: ConstrainedBox(
                        constraints: BoxConstraints(maxWidth: contentMaxWidth),
                        child: Padding(
                          padding: EdgeInsets.symmetric(
                            horizontal: horizontalPadding,
                            vertical: 12,
                          ),
                          child: body,
                        ),
                      ),
                    ),
                  ),
                ),
                if (bottomBar != null)
                  Container(
                    width: double.infinity,
                    decoration: BoxDecoration(
                      color: theme.scaffoldBackgroundColor,
                      border: Border(
                        top: BorderSide(
                          color: theme.colorScheme.outlineVariant.withValues(
                            alpha: 0.45,
                          ),
                        ),
                      ),
                    ),
                    child: Center(
                      child: ConstrainedBox(
                        constraints: BoxConstraints(maxWidth: contentMaxWidth),
                        child: Padding(
                          padding: EdgeInsets.fromLTRB(
                            horizontalPadding,
                            12,
                            horizontalPadding,
                            16,
                          ),
                          child: bottomBar!,
                        ),
                      ),
                    ),
                  ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class GroomingSurfaceCard extends StatelessWidget {
  const GroomingSurfaceCard({
    super.key,
    required this.child,
    this.isSelected = false,
    this.onTap,
    this.padding = const EdgeInsets.all(16),
  });

  final Widget child;
  final bool isSelected;
  final VoidCallback? onTap;
  final EdgeInsetsGeometry padding;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final primary = theme.colorScheme.primary;
    final bg = isSelected
        ? (isLight
              ? FansivibeColors.primaryContainer.withValues(alpha: 0.55)
              : primary.withValues(alpha: 0.16))
        : (isLight
              ? FansivibeColors.surfaceContainerLowest
              : theme.colorScheme.surfaceContainer);
    final border = isSelected
        ? primary.withValues(alpha: 0.72)
        : theme.colorScheme.outlineVariant.withValues(alpha: 0.55);

    final content = Container(
      width: double.infinity,
      padding: padding,
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(FansivibeRadius.lg),
        border: Border.all(color: border, width: isSelected ? 1.5 : 1),
      ),
      child: child,
    );

    if (onTap == null) return content;
    return Material(
      color: Colors.transparent,
      borderRadius: BorderRadius.circular(FansivibeRadius.lg),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(FansivibeRadius.lg),
        child: content,
      ),
    );
  }
}

class GroomingSectionLabel extends StatelessWidget {
  const GroomingSectionLabel(this.text, {super.key});
  final String text;

  @override
  Widget build(BuildContext context) {
    final primary = Theme.of(context).colorScheme.primary;
    return Text(
      text.toUpperCase(),
      style: FansivibeTypography.labelMediumWithFamily.copyWith(
        letterSpacing: 1.4,
        fontSize: 11,
        fontWeight: FontWeight.w600,
        color: primary,
      ),
    );
  }
}

class GroomingKnownBadge extends StatelessWidget {
  const GroomingKnownBadge({super.key, this.label = 'Known from profile'});
  final String label;

  @override
  Widget build(BuildContext context) {
    final primary = Theme.of(context).colorScheme.primary;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: primary.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(FansivibeRadius.xs),
      ),
      child: Text(
        label,
        style: FansivibeTypography.labelSmall.copyWith(
          color: primary,
          fontWeight: FontWeight.w600,
          fontSize: 10.5,
        ),
      ),
    );
  }
}

/// Safe local asset image preview for Grooming Advisor with loading, error
/// fallback, and optional tap-to-enlarge trigger.
class GroomingVisualThumbnail extends StatelessWidget {
  const GroomingVisualThumbnail({
    super.key,
    required this.assetPath,
    required this.label,
    this.width = 72,
    this.height = 72,
    this.borderRadius = FansivibeRadius.md,
    this.onTap,
  });

  final String assetPath;
  final String label;
  final double width;
  final double height;
  final double borderRadius;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final primary = theme.colorScheme.primary;
    final fallbackBg = isLight
        ? FansivibeColors.surfaceContainer
        : theme.colorScheme.surfaceContainerHighest;

    final image = ClipRRect(
      borderRadius: BorderRadius.circular(borderRadius),
      child: SizedBox(
        width: width,
        height: height,
        child: Image.asset(
          assetPath,
          fit: BoxFit.cover,
          semanticLabel: label,
          frameBuilder: (context, child, frame, wasSynchronouslyLoaded) {
            if (wasSynchronouslyLoaded || frame != null) return child;
            return Container(
              color: fallbackBg,
              alignment: Alignment.center,
              child: Icon(
                Icons.spa_outlined,
                color: primary.withValues(alpha: 0.45),
                size: 20,
              ),
            );
          },
          errorBuilder: (context, _, _) => Container(
            color: fallbackBg,
            alignment: Alignment.center,
            child: Icon(Icons.spa_outlined, color: primary, size: 22),
          ),
        ),
      ),
    );

    if (onTap == null) return image;
    return Semantics(
      button: true,
      label: 'Inspect visual reference for $label',
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(borderRadius),
        child: image,
      ),
    );
  }
}

/// Opens a modal sheet displaying the larger visual reference, purpose,
/// appropriate usage, cautions, and non-endorsement notice.
Future<void> showGroomingVisualDetailSheet(
  BuildContext context, {
  required GroomingVisualEntry entry,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    backgroundColor: Theme.of(context).scaffoldBackgroundColor,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
    ),
    builder: (ctx) {
      final theme = Theme.of(ctx);
      final onSurface = theme.colorScheme.onSurface;
      final secondary = theme.colorScheme.onSurfaceVariant;

      return DraggableScrollableSheet(
        expand: false,
        initialChildSize: 0.78,
        minChildSize: 0.5,
        maxChildSize: 0.92,
        builder: (context, scrollController) => SingleChildScrollView(
          controller: scrollController,
          padding: const EdgeInsets.fromLTRB(20, 14, 20, 24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 36,
                  height: 4,
                  decoration: BoxDecoration(
                    color: theme.colorScheme.outlineVariant,
                    borderRadius: BorderRadius.circular(99),
                  ),
                ),
              ),
              const SizedBox(height: 14),
              Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        GroomingSectionLabel(entry.category.label),
                        const SizedBox(height: 2),
                        Text(
                          entry.title,
                          style: FansivibeTypography.headlineMediumWithFamily
                              .copyWith(color: onSurface),
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.close_rounded),
                    tooltip: 'Close',
                    onPressed: () => Navigator.of(ctx).pop(),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              GroomingVisualThumbnail(
                assetPath: entry.assetPath,
                label: entry.title,
                width: double.infinity,
                height: 220,
              ),
              const SizedBox(height: 14),
              _InfoRow(label: 'What it is', value: entry.whatItIs),
              _InfoRow(label: 'Used for', value: entry.usedFor),
              _InfoRow(label: 'When appropriate', value: entry.whenAppropriate),
              _InfoRow(label: 'Usage guidance', value: entry.usageGuidance),
              _InfoRow(label: 'Cautions', value: entry.cautions),
              const SizedBox(height: 10),
              Text(
                GroomingVisualLibrary.nonEndorsementNotice,
                style: FansivibeTypography.labelSmall.copyWith(
                  color: secondary,
                  fontStyle: FontStyle.italic,
                ),
              ),
              const SizedBox(height: 6),
              TextButton.icon(
                key: const Key('grooming_asset_credits_button'),
                onPressed: () => showVisualAssetCreditsSheet(context),
                icon: const Icon(Icons.info_outline_rounded, size: 18),
                label: const Text('Asset credits & rights'),
              ),
            ],
          ),
        ),
      );
    },
  );
}

class _InfoRow extends StatelessWidget {
  const _InfoRow({required this.label, required this.value});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: RichText(
        text: TextSpan(
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            color: theme.colorScheme.onSurface,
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
