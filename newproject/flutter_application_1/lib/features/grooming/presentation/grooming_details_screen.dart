import 'package:flutter/material.dart';
import 'package:fansivibe/features/grooming/data/grooming_guidance_models.dart';
import 'package:fansivibe/features/grooming/presentation/widgets/grooming_guidance_widgets.dart';
import 'package:fansivibe/features/grooming/data/grooming_models.dart';
import 'package:fansivibe/features/grooming/data/grooming_service.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

class GroomingDetailsScreen extends StatelessWidget {
  const GroomingDetailsScreen({
    GroomingRecommendation? recommendation,
    this.guidance,
    this.guidanceService,
    this.service,
    super.key,
  }) : _recommendation = recommendation,
       assert(recommendation != null || guidance != null);

  final GroomingRecommendation? _recommendation;
  GroomingRecommendation get recommendation => _recommendation!;
  final GuidanceAssessment? guidance;
  final GroomingService? guidanceService;
  final GroomingService? service;

  @override
  Widget build(BuildContext context) {
    final assessment = guidance;
    if (assessment != null) {
      final scoped = guidanceService;
      return GuidanceLayout(
        title: 'Grooming Details',
        child: scoped == null
            ? GuidanceAssessmentContent(assessment: assessment, detailed: true)
            : ListenableBuilder(
                listenable: scoped,
                builder: (context, _) {
                  bool contains(GuidanceAssessment item) =>
                      identical(item, assessment) ||
                      item.children.any(contains);
                  if (!(scoped.guidance?.assessments.any(contains) ?? false)) {
                    return const Text(
                      'Return to the current assessment to see its details.',
                    );
                  }
                  return GuidanceAssessmentContent(
                    assessment: assessment,
                    detailed: true,
                  );
                },
              ),
      );
    }
    final theme = Theme.of(context);
    final percentage = (recommendation.matchScore * 100).round();

    // Automatically attach learning service if not provided
    final effectiveService = service ?? GroomingService()
      ..attachLearning(LearningService.instance);

    return Scaffold(
      backgroundColor: theme.scaffoldBackgroundColor,
      appBar: AppBar(
        title: Text(recommendation.name),
        leading: IconButton(
          icon: Icon(
            Icons.arrow_back_rounded,
            color: FansivibeColors.textPrimary,
          ),
          onPressed: () => Navigator.of(context).pop(),
        ),
      ),
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final horizontalPadding = maxWidth > 600 ? 48.0 : 20.0;
            final contentMaxWidth = maxWidth > 600 ? 560.0 : double.infinity;

            return SingleChildScrollView(
              physics: const BouncingScrollPhysics(),
              child: Center(
                child: ConstrainedBox(
                  constraints: BoxConstraints(maxWidth: contentMaxWidth),
                  child: Padding(
                    padding: EdgeInsets.symmetric(
                      horizontal: horizontalPadding,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const SizedBox(height: 8),

                        _buildHeader(context, percentage, effectiveService),
                        const SizedBox(height: 24),

                        _buildVisualPlaceholder(context),
                        const SizedBox(height: 24),

                        _buildDescriptionCard(context),
                        const SizedBox(height: 20),

                        _buildReasonsSection(context),
                        const SizedBox(height: 20),

                        _buildSpecCard(
                          context,
                          Icons.straighten_rounded,
                          'Beard Length',
                          recommendation.beardLength ?? 'Not specified',
                          FansivibeColors.accentGold,
                        ),
                        const SizedBox(height: 12),

                        _buildSpecCard(
                          context,
                          Icons.timeline_rounded,
                          'Cheek Line',
                          recommendation.cheekLine ?? 'Not specified',
                          FansivibeColors.success,
                        ),
                        const SizedBox(height: 12),

                        _buildSpecCard(
                          context,
                          Icons.visibility_rounded,
                          'Eyewear Frame',
                          recommendation.eyewearFrame ?? 'Not specified',
                          FansivibeColors.accentGold,
                        ),
                        const SizedBox(height: 12),

                        _buildSpecCard(
                          context,
                          Icons.visibility_rounded,
                          'Eyewear Recommendation',
                          recommendation.eyewearRecommendation ??
                              'Not specified',
                          FansivibeColors.accentGold,
                        ),
                        const SizedBox(height: 12),

                        _buildInfoCard(
                          context,
                          Icons.auto_fix_high_rounded,
                          'Styling Tips',
                          recommendation.stylingTips,
                          FansivibeColors.accentGold,
                        ),
                        const SizedBox(height: 12),

                        _buildInfoCard(
                          context,
                          Icons.content_cut_rounded,
                          'Maintenance',
                          recommendation.maintenance,
                          FansivibeColors.success,
                        ),
                        const SizedBox(height: 12),

                        _buildInfoCard(
                          context,
                          Icons.people_outline_rounded,
                          'Best For',
                          recommendation.bestFor,
                          FansivibeColors.accentGold,
                        ),
                        const SizedBox(height: 28),

                        _buildActions(context, effectiveService),
                        const SizedBox(height: 32),
                      ],
                    ),
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }

  Widget _buildHeader(
    BuildContext context,
    int percentage,
    GroomingService service,
  ) {
    final theme = Theme.of(context);

    return Row(
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                recommendation.name,
                style: theme.textTheme.displayLarge?.copyWith(
                  fontWeight: FontWeight.bold,
                  color: FansivibeColors.textPrimary,
                  fontSize: 28,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                recommendation.bestFor,
                style: theme.textTheme.bodyLarge?.copyWith(
                  color: FansivibeColors.textSecondary,
                ),
              ),
            ],
          ),
        ),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
          decoration: BoxDecoration(
            color: FansivibeColors.success.withValues(alpha: 0.15),
            borderRadius: FansivibeRadius.smdBorder,
            border: Border.all(
              color: FansivibeColors.success.withValues(alpha: 0.3),
            ),
          ),
          child: Column(
            children: [
              Text(
                '$percentage%',
                style: theme.textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.bold,
                  color: FansivibeColors.success,
                ),
              ),
              Text(
                'match',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: FansivibeColors.success,
                  fontSize: 10,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildVisualPlaceholder(BuildContext context) {
    final theme = Theme.of(context);

    return Container(
      height: 200,
      width: double.infinity,
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.baseBorder,
      ),
      child: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.spa_outlined,
              size: 64,
              color: FansivibeColors.accentGold.withValues(alpha: 0.4),
            ),
            const SizedBox(height: 12),
            Text(
              recommendation.name,
              style: theme.textTheme.bodyLarge?.copyWith(
                color: FansivibeColors.textSecondary,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              'Style visualization',
              style: theme.textTheme.bodySmall?.copyWith(
                color: FansivibeColors.textSecondary.withValues(alpha: 0.7),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildDescriptionCard(BuildContext context) {
    final theme = Theme.of(context);

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.baseBorder,
      ),
      child: Text(
        recommendation.description,
        style: theme.textTheme.bodyMedium?.copyWith(
          color: FansivibeColors.textPrimary,
          height: 1.6,
        ),
      ),
    );
  }

  Widget _buildReasonsSection(BuildContext context) {
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Why This Works For You',
          style: theme.textTheme.headlineMedium?.copyWith(
            fontWeight: FontWeight.w600,
            color: FansivibeColors.textPrimary,
            fontSize: 20,
          ),
        ),
        const SizedBox(height: 14),
        ...recommendation.reasons.asMap().entries.map(
          (entry) => Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${entry.key + 1}.',
                  style: theme.textTheme.bodyLarge?.copyWith(
                    fontWeight: FontWeight.w600,
                    color: FansivibeColors.accentGold,
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    entry.value,
                    style: theme.textTheme.bodyMedium?.copyWith(
                      color: FansivibeColors.textPrimary,
                      height: 1.5,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildSpecCard(
    BuildContext context,
    IconData icon,
    String title,
    String content,
    Color accentColor,
  ) {
    final theme = Theme.of(context);

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.smdBorder,
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: accentColor.withValues(alpha: 0.1),
              borderRadius: FansivibeRadius.smdBorder,
            ),
            child: Icon(icon, size: 20, color: accentColor),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: theme.textTheme.bodyLarge?.copyWith(
                    fontWeight: FontWeight.w600,
                    color: FansivibeColors.textPrimary,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  content,
                  style: theme.textTheme.bodyMedium?.copyWith(
                    color: FansivibeColors.textSecondary,
                    height: 1.5,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildInfoCard(
    BuildContext context,
    IconData icon,
    String title,
    String content,
    Color accentColor,
  ) {
    final theme = Theme.of(context);

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.smdBorder,
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: accentColor.withValues(alpha: 0.1),
              borderRadius: FansivibeRadius.smdBorder,
            ),
            child: Icon(icon, size: 20, color: accentColor),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: theme.textTheme.bodyLarge?.copyWith(
                    fontWeight: FontWeight.w600,
                    color: FansivibeColors.textPrimary,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  content,
                  style: theme.textTheme.bodyMedium?.copyWith(
                    color: FansivibeColors.textSecondary,
                    height: 1.5,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildActions(BuildContext context, GroomingService service) {
    return Column(
      children: [
        FansiButton.primary(
          label: 'Try This Look',
          icon: Icons.auto_awesome_rounded,
          onPressed: () async {
            // Guests save through the existing sign-in flow (the ephemeral
            // result is stashed at analysis time for replay after auth).
            if (isGuestUser) {
              promptGuestSignIn(
                context,
                action:
                    'Sign in to save your grooming look. Browsing stays free.',
              );
              return;
            }
            final ok = await service.saveGroomingLook(
              recommendation: recommendation,
              title: recommendation.name,
            );
            if (ok) clearPendingEphemeralResult();
            if (!context.mounted) return;
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(
                  ok
                      ? '${recommendation.name} saved to profile'
                      : 'Could not save grooming',
                ),
                backgroundColor: ok
                    ? FansivibeColors.accentGold
                    : FansivibeColors.surfaceContainerHigh,
                behavior: SnackBarBehavior.floating,
                shape: RoundedRectangleBorder(
                  borderRadius: FansivibeRadius.smdBorder,
                ),
              ),
            );
          },
        ),
      ],
    );
  }
}
