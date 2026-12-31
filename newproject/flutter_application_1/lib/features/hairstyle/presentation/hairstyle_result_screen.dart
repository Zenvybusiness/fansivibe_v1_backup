import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/hairstyle/data/hairstyle_mock_data.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_service.dart';
import 'package:fansivibe/features/hairstyle/presentation/widgets/hairstyle_widgets.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/presentation/hair_beard_review.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_error_view.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/analytics/analytics_service.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/appearance/appearance_reference_gallery.dart';
import 'package:fansivibe/shared/appearance/conditional_guidance.dart';

class HairstyleResultScreen extends StatefulWidget {
  const HairstyleResultScreen({super.key, this.result, this.service});

  /// The analysis result to render; null renders an explicit error state
  /// (never mock content — a missing result is not a result).
  final HairstyleAnalysisResult? result;

  /// Injectable for tests; when null a temporary service is created on save.
  final HairstyleService? service;

  @override
  State<HairstyleResultScreen> createState() => _HairstyleResultScreenState();
}

class _HairstyleResultScreenState extends State<HairstyleResultScreen> {
  static final AnalyticsService _analytics = AnalyticsService.instance;

  /// Once-guards so the experiment events emit exactly once per real result
  /// (duplicate protection is structural, not tied to rebuilds).
  bool _viewedEmitted = false;
  bool _explanationEmitted = false;
  bool _saving = false;
  bool _saved = false;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final hasMock = widget.result == null;
    // Missing result is an explicit error, never mock content: without a
    // backend result there is nothing truthful to render.
    if (hasMock) {
      return Scaffold(
        backgroundColor: theme.scaffoldBackgroundColor,
        appBar: AppBar(
          title: const Text('Hairstyle Results'),
          leading: IconButton(
            icon: Icon(
              Icons.arrow_back_rounded,
              color: FansivibeColors.textPrimary,
            ),
            onPressed: () {
              if (context.canPop()) {
                context.pop();
              } else {
                context.goNamed(RouteNames.stylist);
              }
            },
          ),
        ),
        body: SafeArea(
          child: FansiErrorView(
            message:
                'No hairstyle analysis available. Please run a scan first.',
            onRetry: () {
              if (context.canPop()) {
                context.pop();
              } else {
                context.goNamed(RouteNames.stylist);
              }
            },
          ),
        ),
      );
    }
    final resolved = widget.result!;

    // Emit recommendations_viewed only for real backend recommendations,
    // not mock/fallback data, and only once per real result.
    if (!hasMock && !_viewedEmitted) {
      _viewedEmitted = true;
      _analytics.emitRecommendationsViewed(
        recommendationId: resolved.topRecommendation.id,
        confidenceScore: resolved.topRecommendation.matchScore,
        hasExplanation: true,
        topStyleName: resolved.topRecommendation.name,
        isMock: false,
      );
    }

    // Emit explanation_viewed exactly once per real result using the
    // engine's grounded reasons (never a locally derived approximation).
    // time_in_view is null because precise scroll-position tracking would
    // require fragile hacks that could produce duplicate events on rebuilds.
    if (!hasMock && !_explanationEmitted) {
      _explanationEmitted = true;
      _analytics.emitExplanationViewed(
        explanationText: _groundedExplanation(resolved),
        timeInView: null,
      );
    }

    return Scaffold(
      backgroundColor: theme.scaffoldBackgroundColor,
      appBar: AppBar(
        title: const Text('Hairstyle Results'),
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

                        _buildHeader(context, resolved),
                        const SizedBox(height: 16),

                        _buildUncertaintySection(context, resolved),

                        _buildStyleProfile(context, resolved),
                        HairBeardReviewButton(
                          runId: resolved.reviewRunId,
                          observations: resolved.hairBeardObservations,
                        ),
                        const SizedBox(height: 24),

                        _buildTopRecommendation(context, resolved),
                        const SizedBox(height: 24),

                        if (resolved.conditionalGuidance != null) ...[
                          ConditionalGuidanceSection(
                            guidance: resolved.conditionalGuidance,
                          ),
                          const SizedBox(height: 24),
                        ],

                        _buildAlternativesSection(context, resolved),
                        const SizedBox(height: 24),

                        _buildActions(context, resolved),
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

  Widget _buildHeader(BuildContext context, HairstyleAnalysisResult result) {
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Your Style Profile',
          style: theme.textTheme.displayLarge?.copyWith(
            fontWeight: FontWeight.bold,
            color: FansivibeColors.textPrimary,
            fontSize: 28,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          'AI-powered hairstyle analysis',
          style: theme.textTheme.bodyLarge?.copyWith(
            color: FansivibeColors.textSecondary,
          ),
        ),
      ],
    );
  }

  /// The engine's grounded reason sentences for the top recommendation. This
  /// is the authoritative explanation per the analytics contract — never a
  /// locally computed approximation of the match score.
  String _groundedExplanation(HairstyleAnalysisResult result) {
    final reasons = result.topRecommendation.reasons;
    if (reasons.isEmpty) return 'No grounded explanation available.';
    return reasons.join('. ');
  }

  /// Explains uncertainty, incomplete evidence, or missing required profile
  /// information truthfully rather than fabricating confidence or attributes.
  Widget _buildUncertaintySection(
    BuildContext context,
    HairstyleAnalysisResult result,
  ) {
    final isMissingFaceShape =
        result.faceShape.isEmpty ||
        result.faceShape.toLowerCase() == 'unknown' ||
        result.faceShape.toLowerCase() == 'pending assessment';
    final hasLowConfidence =
        result.confidence != null && result.confidence! < 0.60;
    final needsMoreData = result.needsMoreData;

    if (!isMissingFaceShape &&
        !needsMoreData &&
        !hasLowConfidence &&
        !result.hasPhotoLimitations) {
      return const SizedBox.shrink();
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (result.hasPhotoLimitations) ...[
          _buildAdvisoryCard(
            context: context,
            icon: Icons.info_outline_rounded,
            iconColor: FansivibeColors.warning,
            title: 'Some photo details were unavailable',
            message:
                'The photo was processed with limited facial evidence. You can check or update your face shape in your profile.',
          ),
          const SizedBox(height: 12),
        ],
        if (isMissingFaceShape) ...[
          _buildAdvisoryCard(
            context: context,
            icon: Icons.help_outline_rounded,
            iconColor: FansivibeColors.warning,
            title: 'Missing Required Information',
            message:
                'Face shape is unavailable. You can enter it in your profile or try another photo.',
          ),
          const SizedBox(height: 12),
        ],
        if (needsMoreData && !isMissingFaceShape) ...[
          _buildAdvisoryCard(
            context: context,
            icon: Icons.info_outline_rounded,
            iconColor: FansivibeColors.warning,
            title: 'Provisional Recommendation',
            message:
                'Recommendation is provisional based on limited profile details. You can review your appearance details in your profile.',
          ),
          const SizedBox(height: 12),
        ],
        if (hasLowConfidence) ...[
          _buildAdvisoryCard(
            context: context,
            icon: Icons.shield_outlined,
            iconColor: FansivibeColors.textSecondary,
            title: 'Limited Confidence',
            message:
                'Multiple styles scored similarly or evidence was sparse. Results may vary until your profile is refined.',
          ),
          const SizedBox(height: 12),
        ],
      ],
    );
  }

  Widget _buildAdvisoryCard({
    required BuildContext context,
    required IconData icon,
    required Color iconColor,
    required String title,
    required String message,
  }) {
    final theme = Theme.of(context);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.baseBorder,
        border: Border.all(color: iconColor.withValues(alpha: 0.35), width: 1),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: iconColor, size: 22),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: theme.textTheme.titleSmall?.copyWith(
                    fontWeight: FontWeight.w600,
                    color: FansivibeColors.textPrimary,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  message,
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: FansivibeColors.textSecondary,
                    height: 1.4,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStyleProfile(
    BuildContext context,
    HairstyleAnalysisResult result,
  ) {
    final theme = Theme.of(context);

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.baseBorder,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Style Profile',
            style: theme.textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.w600,
              color: FansivibeColors.textPrimary,
            ),
          ),
          const SizedBox(height: 16),
          _buildProfileRow(
            context,
            Icons.person_outline_rounded,
            'Face Shape',
            result.faceShape,
          ),
          if (result.skinTone.trim().isNotEmpty) ...[
            const SizedBox(height: 10),
            _buildProfileRow(
              context,
              Icons.palette_outlined,
              'Skin Tone',
              result.skinTone,
            ),
          ],
          if (result.styleDna.trim().isNotEmpty) ...[
            const SizedBox(height: 10),
            _buildProfileRow(
              context,
              Icons.auto_awesome_rounded,
              'Style DNA',
              result.styleDna,
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildProfileRow(
    BuildContext context,
    IconData icon,
    String label,
    String value,
  ) {
    final theme = Theme.of(context);

    return Row(
      children: [
        Icon(icon, size: 16, color: FansivibeColors.accentGold),
        const SizedBox(width: 10),
        Flexible(
          child: Text(
            '$label: ',
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: theme.textTheme.bodyMedium?.copyWith(
              color: FansivibeColors.textSecondary,
              fontWeight: FontWeight.w500,
            ),
          ),
        ),
        Expanded(
          child: Text(
            value,
            style: theme.textTheme.bodyMedium?.copyWith(
              color: FansivibeColors.textPrimary,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildTopRecommendation(
    BuildContext context,
    HairstyleAnalysisResult result,
  ) {
    final theme = Theme.of(context);
    final top = result.topRecommendation;
    final percentage = (top.matchScore * 100).round();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Top Recommendation',
          style: theme.textTheme.headlineMedium?.copyWith(
            fontWeight: FontWeight.w600,
            color: FansivibeColors.textPrimary,
            fontSize: 22,
          ),
        ),
        const SizedBox(height: 4),
        Row(
          children: [
            Text(
              '$percentage% match',
              style: theme.textTheme.bodyMedium?.copyWith(
                color: FansivibeColors.success,
                fontWeight: FontWeight.w500,
              ),
            ),
            if (result.confidence != null && !result.hasPhotoLimitations) ...[
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: FansivibeColors.surfaceContainerHigh,
                  borderRadius: FansivibeRadius.smdBorder,
                ),
                child: Text(
                  _confidenceSemanticLabel(result.confidence!),
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: FansivibeColors.textSecondary,
                    fontSize: 11,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ),
            ],
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                '\u2022 Why it works',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: FansivibeColors.textSecondary,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 4),
        Text(
          'Score reflects how well this fits your current profile \u2014 advice based on the data we have, not a guarantee.',
          style: theme.textTheme.bodySmall?.copyWith(
            color: FansivibeColors.textSecondary,
          ),
        ),
        const SizedBox(height: 14),
        HairstyleCard(
          recommendation: top,
          onTap: () => _openDetails(context, top),
        ),
        const SizedBox(height: 12),
        AppearanceReferenceGallery(reference: top.appearanceReference),
      ],
    );
  }

  String _confidenceSemanticLabel(double confidence) {
    if (confidence >= 0.85) return 'High Confidence';
    if (confidence >= 0.65) return 'Moderate Confidence';
    return 'Limited Confidence';
  }

  Widget _buildAlternativesSection(
    BuildContext context,
    HairstyleAnalysisResult result,
  ) {
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Alternative Hairstyles',
          style: theme.textTheme.headlineMedium?.copyWith(
            fontWeight: FontWeight.w600,
            color: FansivibeColors.textPrimary,
            fontSize: 22,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          '${result.alternatives.length} curated alternatives for you',
          style: theme.textTheme.bodyMedium?.copyWith(
            color: FansivibeColors.textSecondary,
          ),
        ),
        const SizedBox(height: 14),
        ...result.alternatives.map(
          (alt) => HairstyleCard(
            recommendation: alt,
            onTap: () => _openDetails(context, alt),
            isCompact: true,
          ),
        ),
      ],
    );
  }

  Widget _buildActions(BuildContext context, HairstyleAnalysisResult result) {
    final top = result.topRecommendation;

    return Column(
      children: [
        FansiButton.secondary(
          label: 'Try Another',
          icon: Icons.refresh_rounded,
          onPressed: () {
            _analytics.emitRecommendationSelected(
              action: 'dismiss',
              recommendationId: top.id,
              confidenceAtSelection: top.matchScore,
            );
            context.replaceNamed(RouteNames.hairstyle);
          },
        ),
        const SizedBox(height: 12),
        const Text(
          'Save Style → saved to profile for later reference',
          style: TextStyle(fontSize: 10, color: FansivibeColors.textSecondary),
        ),
        FansiButton.primary(
          label: 'Save Style',
          icon: Icons.favorite_rounded,
          onPressed: _saving || _saved
              ? null
              : () {
                  _analytics.emitRecommendationSelected(
                    action: 'save',
                    recommendationId: top.id,
                    confidenceAtSelection: top.matchScore,
                  );
                  _saveStyle(context, top);
                },
        ),
      ],
    );
  }

  Future<void> _saveStyle(
    BuildContext context,
    HairstyleRecommendation recommendation,
  ) async {
    if (_saving || _saved) return;
    setState(() => _saving = true);
    // Guests: the ephemeral result is already stashed device-locally at
    // analysis time — record the save intent and route to the existing
    // sign-in flow. After authentication the origin banner restores this
    // exact result for an explicit replay (class-D: nothing auto-POSTs).
    if (isGuestUser) {
      promptGuestSignIn(
        context,
        action: 'Sign in to save your hairstyle. Browsing stays free.',
      );
      if (mounted) setState(() => _saving = false);
      return;
    }
    final owned = widget.service == null;
    final svc = widget.service ?? HairstyleService();
    if (owned) {
      // Keep the on-device memory in sync so a save here also records the
      // look_saved signal and grows the saved-looks list (G-19).
      svc.attachLearning(LearningService.instance);
    }
    try {
      final ok = await svc.saveLook(
        recommendation: recommendation,
        title: recommendation.name,
      );
      if (ok) {
        clearPendingEphemeralResult();
        _saved = true;
      }
      if (!context.mounted) return;
      final snackbarShown = true;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            ok ? 'Hairstyle saved to profile' : 'Could not save hairstyle',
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
      // Authoritative save result: the key actually sent and whether the
      // on-device look_saved signal committed (G-7).
      _analytics.emitRecommendationSaved(
        saveSuccess: ok,
        idempotencyKey: svc.lastIdempotencyKey ?? 'unknown',
        lookSavedSignalCommitted: svc.lastSavedSignalCommitted,
        snackbarShown: snackbarShown,
      );
    } finally {
      if (owned) {
        svc.dispose();
      }
      if (mounted) {
        setState(() => _saving = false);
      }
    }
  }

  void _openDetails(BuildContext context, HairstyleRecommendation rec) {
    context.pushNamed(RouteNames.hairstyleDetails, extra: rec);
  }
}
