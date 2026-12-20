import 'package:flutter/material.dart';

import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Shared Digital Atelier scaffold for Hairstyle Advisor journey screens.
class HairstyleAdvisorScaffold extends StatelessWidget {
  const HairstyleAdvisorScaffold({
    super.key,
    required this.title,
    required this.body,
    this.bottomBar,
    this.onBack,
  });

  final String title;
  final Widget body;
  final Widget? bottomBar;
  final VoidCallback? onBack;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;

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
        title: Text(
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
        centerTitle: true,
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
                          child: bottomBar,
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

/// Safe asset image renderer with Digital Atelier neutral fallback and
/// optional AI-generated example disclosure badge.
class HairstyleAssetPreview extends StatelessWidget {
  const HairstyleAssetPreview({
    super.key,
    required this.assetPath,
    required this.label,
    this.height = 180,
    this.borderRadius = FansivibeRadius.base,
    this.showAiDisclosure = true,
  });

  final String assetPath;
  final String label;
  final double height;
  final double borderRadius;
  final bool showAiDisclosure;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final fallbackBg = isLight
        ? FansivibeColors.surfaceContainer
        : theme.colorScheme.surfaceContainerHighest;

    return ClipRRect(
      borderRadius: BorderRadius.circular(borderRadius),
      child: SizedBox(
        width: double.infinity,
        height: height,
        child: Stack(
          fit: StackFit.expand,
          children: [
            Image.asset(
              assetPath,
              fit: BoxFit.cover,
              semanticLabel: label,
              errorBuilder: (context, _, __) => Container(
                color: fallbackBg,
                padding: const EdgeInsets.all(14),
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(
                        Icons.content_cut_rounded,
                        size: 30,
                        color: theme.colorScheme.primary,
                      ),
                      const SizedBox(height: 6),
                      Text(
                        label,
                        textAlign: TextAlign.center,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: FansivibeTypography.bodyMedium.copyWith(
                          color: theme.colorScheme.onSurface,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        'Reference image unavailable',
                        textAlign: TextAlign.center,
                        style: FansivibeTypography.labelSmall.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
            if (showAiDisclosure)
              Positioned(
                right: 8,
                bottom: 8,
                child: Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 3,
                  ),
                  decoration: BoxDecoration(
                    color: Colors.black.withValues(alpha: 0.62),
                    borderRadius: BorderRadius.circular(FansivibeRadius.full),
                  ),
                  child: Text(
                    'AI-generated example',
                    style: FansivibeTypography.labelSmall.copyWith(
                      color: Colors.white,
                      fontSize: 10,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

/// Compact square thumbnail preview for option cards and adjustment previews.
class HairstyleThumbnailPreview extends StatelessWidget {
  const HairstyleThumbnailPreview({
    super.key,
    required this.assetPath,
    required this.label,
    required this.fallbackIcon,
    this.size = 52,
    this.borderRadius = FansivibeRadius.smd,
  });

  final String assetPath;
  final String label;
  final IconData fallbackIcon;
  final double size;
  final double borderRadius;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final bg = isLight
        ? FansivibeColors.surfaceContainer
        : theme.colorScheme.surfaceContainerHighest;

    return ClipRRect(
      borderRadius: BorderRadius.circular(borderRadius),
      child: SizedBox(
        width: size,
        height: size,
        child: Image.asset(
          assetPath,
          fit: BoxFit.cover,
          alignment: Alignment.topCenter,
          semanticLabel: label,
          errorBuilder: (context, _, __) => Container(
            color: bg,
            alignment: Alignment.center,
            child: Icon(
              fallbackIcon,
              size: size * 0.42,
              color: theme.colorScheme.primary,
            ),
          ),
        ),
      ),
    );
  }
}

/// Subtle surface card matching Digital Atelier border & elevation conventions.
class AdvisorSurfaceCard extends StatelessWidget {
  const AdvisorSurfaceCard({
    super.key,
    required this.child,
    this.isHighlighted = false,
    this.padding = const EdgeInsets.all(18),
    this.onTap,
  });

  final Widget child;
  final bool isHighlighted;
  final EdgeInsetsGeometry padding;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final bg = isHighlighted
        ? (isLight
              ? FansivibeColors.primaryContainer
              : theme.colorScheme.primary.withValues(alpha: 0.16))
        : (isLight
              ? FansivibeColors.surfaceContainerLowest
              : theme.colorScheme.surfaceContainerLow);
    final borderColor = isHighlighted
        ? theme.colorScheme.primary
        : theme.colorScheme.outlineVariant.withValues(alpha: 0.65);

    final content = Container(
      width: double.infinity,
      padding: padding,
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(FansivibeRadius.base),
        border: Border.all(color: borderColor, width: isHighlighted ? 1.5 : 1),
      ),
      child: child,
    );

    if (onTap == null) return content;
    return Material(
      color: Colors.transparent,
      borderRadius: BorderRadius.circular(FansivibeRadius.base),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(FansivibeRadius.base),
        child: content,
      ),
    );
  }
}
