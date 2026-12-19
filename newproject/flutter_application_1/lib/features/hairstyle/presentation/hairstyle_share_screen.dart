import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/presentation/widgets/hairstyle_advisor_widgets.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Screen 2 — "How would you like to share your current hair?"
class HairstyleShareScreen extends StatefulWidget {
  const HairstyleShareScreen({super.key, this.controller});

  final HairstyleAdvisorController? controller;

  @override
  State<HairstyleShareScreen> createState() => _HairstyleShareScreenState();
}

class _HairstyleShareScreenState extends State<HairstyleShareScreen> {
  late final HairstyleAdvisorController _controller;
  late final bool _ownsController;

  @override
  void initState() {
    super.initState();
    _ownsController = widget.controller == null;
    _controller = widget.controller ?? HairstyleAdvisorController();
  }

  @override
  void dispose() {
    if (_ownsController) {
      _controller.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final primary = theme.colorScheme.primary;

    return AnimatedBuilder(
      animation: _controller,
      builder: (context, _) => HairstyleAdvisorScaffold(
        title: 'HAIRSTYLE ADVISOR',
        body: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const SizedBox(height: 8),
            Text(
              'What brings you here today?',
              style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                color: onSurface,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              'Choose your goal, then share your current hair by photo or manual details.',
              style: FansivibeTypography.bodyLargeWithFamily.copyWith(
                color: secondary,
              ),
            ),
            const SizedBox(height: 16),
            for (final intention in HairstyleIntention.values) ...[
              AdvisorSurfaceCard(
                key: Key('intention_${intention.code}'),
                isHighlighted: _controller.intention == intention,
                padding: const EdgeInsets.all(12),
                onTap: () => _controller.selectIntention(intention),
                child: Row(
                  children: [
                    HairstyleThumbnailPreview(
                      assetPath: intention.imageAsset,
                      label: intention.label,
                      fallbackIcon: Icons.content_cut_rounded,
                      size: 48,
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            intention.label,
                            style: FansivibeTypography.bodyLarge.copyWith(
                              fontWeight: FontWeight.w600,
                              color: onSurface,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            intention.subtitle,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: FansivibeTypography.labelSmall.copyWith(
                              color: secondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                    if (_controller.intention == intention)
                      Icon(
                        Icons.check_circle_rounded,
                        color: primary,
                        size: 20,
                      ),
                  ],
                ),
              ),
              const SizedBox(height: 10),
            ],
            const SizedBox(height: 18),
            Text(
              'How would you like to share your current hair?',
              style: FansivibeTypography.titleLargeWithFamily.copyWith(
                fontSize: 18,
                color: onSurface,
              ),
            ),
            const SizedBox(height: 12),

            // Option A: Add Current Photos (Primary / Recommended)
            AdvisorSurfaceCard(
              key: const Key('share_add_photos_card'),
              isHighlighted: true,
              onTap: () => context.pushNamed(
                RouteNames.hairstylePhotos,
                extra: _controller,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Container(
                        width: 44,
                        height: 44,
                        decoration: BoxDecoration(
                          color: primary,
                          borderRadius: BorderRadius.circular(
                            FansivibeRadius.smd,
                          ),
                        ),
                        child: Icon(
                          Icons.photo_camera_outlined,
                          color: theme.colorScheme.onPrimary,
                          size: 22,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Wrap(
                          spacing: 8,
                          runSpacing: 6,
                          crossAxisAlignment: WrapCrossAlignment.center,
                          children: [
                            Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 10,
                                vertical: 4,
                              ),
                              decoration: BoxDecoration(
                                color: primary.withValues(alpha: 0.14),
                                borderRadius: BorderRadius.circular(
                                  FansivibeRadius.full,
                                ),
                              ),
                              child: Text(
                                'RECOMMENDED',
                                style: FansivibeTypography.labelSmall.copyWith(
                                  color: isLight ? primary : onSurface,
                                  fontWeight: FontWeight.w700,
                                  letterSpacing: 1.0,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                      Icon(Icons.arrow_forward_rounded, color: primary),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'Add current photos',
                    style: FansivibeTypography.titleLargeWithFamily.copyWith(
                      color: onSurface,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    'Upload photos of your current hairstyle for a more personalized recommendation.',
                    style: FansivibeTypography.bodyMedium.copyWith(
                      color: isLight ? FansivibeColors.onSurface : secondary,
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 16),

            // Option B: Describe My Hair Instead
            AdvisorSurfaceCard(
              key: const Key('share_describe_hair_card'),
              onTap: () => context.pushNamed(
                RouteNames.hairstyleDetailsForm,
                extra: _controller,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Container(
                        width: 44,
                        height: 44,
                        decoration: BoxDecoration(
                          color: primary.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(
                            FansivibeRadius.smd,
                          ),
                        ),
                        child: Icon(
                          Icons.edit_outlined,
                          color: primary,
                          size: 22,
                        ),
                      ),
                      const Spacer(),
                      Icon(Icons.arrow_forward_rounded, color: secondary),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'Describe my hair instead',
                    style: FansivibeTypography.titleLargeWithFamily.copyWith(
                      color: onSurface,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    'Tell us about your current hair manually.',
                    style: FansivibeTypography.bodyMedium.copyWith(
                      color: secondary,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }
}
