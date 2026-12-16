import 'package:fansivibe/shared/theme/fansivibe_layout.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:flutter/material.dart';

import 'style_progress_theme.dart';

/// Shared Digital Atelier surface card for Style Progress.
class AtelierCard extends StatelessWidget {
  const AtelierCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(FansivibeSpacing.md),
    this.color,
    this.borderColor,
    this.radius,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final Color? color;
  final Color? borderColor;
  final BorderRadius? radius;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      decoration: BoxDecoration(
        color: color ?? StyleProgressTheme.cardSurface(context),
        borderRadius: radius ?? FansivibeRadius.baseBorder,
        border: Border.all(color: borderColor ?? scheme.outlineVariant),
      ),
      child: Padding(padding: padding, child: child),
    );
  }
}

/// Quiet uppercase atelier eyebrow label.
class AtelierEyebrow extends StatelessWidget {
  const AtelierEyebrow(this.text, {super.key, this.color});

  final String text;
  final Color? color;

  @override
  Widget build(BuildContext context) {
    return Text(
      text.toUpperCase(),
      style: Theme.of(context).textTheme.labelMedium?.copyWith(
        color: color ?? Theme.of(context).colorScheme.onSurfaceVariant,
        fontWeight: FontWeight.w600,
        letterSpacing: 1.2,
      ),
    );
  }
}

enum AtelierTone { neutral, primary, success, warning, error }

/// Semantic status or category pill.
class AtelierPill extends StatelessWidget {
  const AtelierPill({
    super.key,
    required this.label,
    this.icon,
    this.tone = AtelierTone.neutral,
  });

  final String label;
  final IconData? icon;
  final AtelierTone tone;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final (bg, fg) = switch (tone) {
      AtelierTone.primary => (
        scheme.primaryContainer,
        scheme.onPrimaryContainer,
      ),
      AtelierTone.success => (
        StyleProgressTheme.successSurface(context),
        StyleProgressTheme.onSuccessSurface(context),
      ),
      AtelierTone.warning => (
        StyleProgressTheme.warningSurface(context),
        StyleProgressTheme.warningColor(context),
      ),
      AtelierTone.error => (scheme.errorContainer, scheme.onErrorContainer),
      AtelierTone.neutral => (
        scheme.surfaceContainerHigh,
        scheme.onSurfaceVariant,
      ),
    };

    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: FansivibeSpacing.sm + 2,
        vertical: FansivibeSpacing.xs + 1,
      ),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: FansivibeRadius.fullBorder,
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (icon != null) ...[
            Icon(icon, size: 14, color: fg),
            const SizedBox(width: 4),
          ],
          Flexible(
            child: Text(
              label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: Theme.of(context).textTheme.labelSmall?.copyWith(
                color: fg,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// Smooth proportional progress bar driven strictly by verified customer data.
class AtelierProgressBar extends StatelessWidget {
  const AtelierProgressBar({
    super.key,
    required this.ratio,
    this.height = 7,
    this.color,
  });

  final double ratio;
  final double height;
  final Color? color;

  @override
  Widget build(BuildContext context) {
    final clamped = ratio.clamp(0.0, 1.0);
    final scheme = Theme.of(context).colorScheme;
    return ClipRRect(
      borderRadius: FansivibeRadius.fullBorder,
      child: Container(
        height: height,
        width: double.infinity,
        color: scheme.surfaceContainerHighest,
        child: Align(
          alignment: Alignment.centerLeft,
          child: AnimatedFractionallySizedBox(
            duration: FansivibeLayout.feedbackDuration,
            curve: Curves.easeOutCubic,
            widthFactor: clamped,
            child: Container(
              height: height,
              decoration: BoxDecoration(
                color: color ?? scheme.primary,
                borderRadius: FansivibeRadius.fullBorder,
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Category metadata for category-aware goal containers.
({IconData icon, String label}) atelierCategoryMeta(String category) =>
    switch (category) {
      'hair' => (icon: Icons.content_cut_rounded, label: 'Hair'),
      'beard' => (icon: Icons.face_retouching_natural_rounded, label: 'Beard'),
      'personal_style' => (
        icon: Icons.auto_awesome_outlined,
        label: 'Personal Style',
      ),
      'wardrobe' => (icon: Icons.checkroom_rounded, label: 'Wardrobe'),
      'occasion' => (icon: Icons.event_available_rounded, label: 'Occasion'),
      'clothing_fit' => (icon: Icons.straighten_rounded, label: 'Clothing Fit'),
      'skin_appearance' => (icon: Icons.spa_outlined, label: 'Skin Appearance'),
      _ => (icon: Icons.style_outlined, label: 'Other'),
    };

/// Clean loading state card.
class AtelierLoadingView extends StatelessWidget {
  const AtelierLoadingView({super.key, required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    return AtelierCard(
      padding: const EdgeInsets.all(FansivibeSpacing.lg),
      child: Row(
        children: [
          const SizedBox(
            width: 22,
            height: 22,
            child: CircularProgressIndicator(strokeWidth: 2.2),
          ),
          const SizedBox(width: FansivibeSpacing.md),
          Expanded(
            child: Text(message, style: Theme.of(context).textTheme.bodyMedium),
          ),
        ],
      ),
    );
  }
}

/// Honest unavailable state with accessible retry button.
class AtelierUnavailableView extends StatelessWidget {
  const AtelierUnavailableView({
    super.key,
    required this.title,
    required this.message,
    this.onRetry,
  });

  final String title;
  final String message;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return AtelierCard(
      color: scheme.errorContainer.withValues(alpha: 0.45),
      borderColor: scheme.error.withValues(alpha: 0.35),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.cloud_off_rounded, size: 20, color: scheme.error),
              const SizedBox(width: FansivibeSpacing.sm),
              Expanded(
                child: Text(
                  title,
                  style: Theme.of(
                    context,
                  ).textTheme.titleLarge?.copyWith(fontSize: 17),
                ),
              ),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          Text(message, style: Theme.of(context).textTheme.bodyMedium),
          if (onRetry != null) ...[
            const SizedBox(height: FansivibeSpacing.sm),
            OutlinedButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh_rounded, size: 18),
              label: const Text('Retry'),
            ),
          ],
        ],
      ),
    );
  }
}

/// Editorial empty state with optional primary CTA.
class AtelierEmptyView extends StatelessWidget {
  const AtelierEmptyView({
    super.key,
    required this.icon,
    required this.title,
    required this.message,
    this.actionLabel,
    this.onAction,
  });

  final IconData icon;
  final String title;
  final String message;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return AtelierCard(
      color: StyleProgressTheme.subtleSurface(context),
      padding: const EdgeInsets.all(FansivibeSpacing.lg),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 42,
            height: 42,
            decoration: BoxDecoration(
              color: scheme.primaryContainer,
              borderRadius: FansivibeRadius.smdBorder,
            ),
            child: Icon(icon, color: scheme.onPrimaryContainer, size: 22),
          ),
          const SizedBox(height: FansivibeSpacing.md),
          Text(
            title,
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(fontSize: 18),
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          Text(message, style: Theme.of(context).textTheme.bodyMedium),
          if (actionLabel != null && onAction != null) ...[
            const SizedBox(height: FansivibeSpacing.md),
            FilledButton(onPressed: onAction, child: Text(actionLabel!)),
          ],
        ],
      ),
    );
  }
}

/// Formats a [DateTime] as `YYYY-MM-DD`.
String formatStyleProgressIsoDate(DateTime dt) {
  final y = dt.year.toString().padLeft(4, '0');
  final m = dt.month.toString().padLeft(2, '0');
  final d = dt.day.toString().padLeft(2, '0');
  return '$y-$m-$d';
}
