import 'package:flutter/material.dart';

import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_chip.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';
import 'package:fansivibe/shared/components/section_title.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_models.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_service.dart';

/// Reusable, user-triggered K14.3 Trending Intelligence presentation panel.
///
/// Nothing is requested automatically on widget build/rebuild; the user
/// triggers evaluation explicitly. Enforces the fail-closed customer
/// presentation gate by default (`allowInternalPreview == false`): results
/// with `customerEligible == false`, `releaseAuthorized == false`,
/// `provisional_internal` policy, or `synthetic`/`fixture` provenance are
/// never presented as customer trend advice.
class TrendIntelligencePanel extends StatefulWidget {
  const TrendIntelligencePanel({
    required this.service,
    required this.request,
    this.title = 'Trend Intelligence',
    this.subtitle = 'EVIDENCE · APPLICABILITY · PERSONAL RELEVANCE',
    this.allowInternalPreview = false,
    super.key,
  });

  final TrendIntelligenceService service;
  final TrendEvaluationRequest request;
  final String title;
  final String subtitle;

  /// Reserved strictly for isolated internal fixture tests. Must remain `false`
  /// on all customer-facing surfaces.
  final bool allowInternalPreview;

  @override
  State<TrendIntelligencePanel> createState() => _TrendIntelligencePanelState();
}

class _TrendIntelligencePanelState extends State<TrendIntelligencePanel> {
  @override
  void didUpdateWidget(TrendIntelligencePanel oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.request.fingerprint != widget.request.fingerprint) {
      widget.service.reset();
    }
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.service,
      builder: (context, _) {
        final service = widget.service;
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SectionTitle(title: widget.title, subtitle: widget.subtitle),
            const SizedBox(height: FansivibeSpacing.md),
            FansivibeCard(
              child: !service.hasStarted
                  ? _InitialPrompt(
                      concept: widget.request.conceptQuery,
                      onStart: () => service.evaluate(widget.request),
                    )
                  : _buildBody(context, service),
            ),
          ],
        );
      },
    );
  }

  Widget _buildBody(BuildContext context, TrendIntelligenceService service) {
    final failure = service.failure;
    final result = service.result;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (service.busy)
          Semantics(
            liveRegion: true,
            label: 'Checking trend intelligence',
            child: const Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                LinearProgressIndicator(),
                SizedBox(height: FansivibeSpacing.sm),
                Text(
                  'Evaluating trend evidence and relevance...',
                  style: TextStyle(color: FansivibeColors.secondary),
                ),
              ],
            ),
          ),
        if (failure != null) ...[
          Semantics(
            liveRegion: true,
            child: Text(
              failure.message,
              style: const TextStyle(color: FansivibeColors.error),
            ),
          ),
          if (failure.canRetry) ...[
            const SizedBox(height: FansivibeSpacing.md),
            FansiButton.secondary(
              label: 'Try again',
              icon: Icons.refresh_rounded,
              onPressed: service.busy ? null : service.retry,
            ),
          ],
        ],
        if (failure == null && result != null)
          _buildResult(context, result),
      ],
    );
  }

  Widget _buildResult(BuildContext context, TrendEvaluationResult result) {
    final canPresent =
        result.isCustomerPresentable || widget.allowInternalPreview;
    if (!canPresent) {
      return _RestrictedNotice(result: result);
    }

    final theme = Theme.of(context);
    final resolution = result.conceptResolution;
    final lifecycle = result.lifecycle;
    final freshness = result.freshness;
    final geo = result.geographicApplicability;
    final season = result.seasonalApplicability;
    final agreement = result.evidenceAgreement;
    final availability = result.availabilityAndAdoption;
    final personal = result.personalRelevance;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (widget.allowInternalPreview && !result.isCustomerPresentable) ...[
          _BannerNote(
            icon: Icons.science_outlined,
            color: FansivibeColors.warning,
            text:
                'Internal fixture preview (${result.policyStatus ?? "internal"}) — not authorized for customer release.',
          ),
          const SizedBox(height: FansivibeSpacing.md),
        ],
        if (resolution != null && resolution.isUnresolved)
          _BannerNote(
            icon: Icons.help_outline_rounded,
            color: FansivibeColors.warning,
            text:
                '“${resolution.rawTerm}” could not be matched to a canonical fashion concept.',
          ),
        if (resolution != null && resolution.isAmbiguous)
          _BannerNote(
            icon: Icons.alt_route_rounded,
            color: FansivibeColors.warning,
            text:
                '“${resolution.rawTerm}” matches multiple concepts (${resolution.canonicalIds.join(", ")}).',
          ),
        if (freshness != null && freshness.isStale) ...[
          const SizedBox(height: FansivibeSpacing.sm),
          const _BannerNote(
            icon: Icons.schedule_rounded,
            color: FansivibeColors.warning,
            text:
                'Observed evidence is stale and may not reflect current activity.',
          ),
        ],
        if (agreement != null && agreement.isConflicting) ...[
          const SizedBox(height: FansivibeSpacing.sm),
          _BannerNote(
            icon: Icons.compare_arrows_rounded,
            color: FansivibeColors.warning,
            text: agreement.disagreements.isNotEmpty
                ? 'Conflicting evidence: ${agreement.disagreements.join("; ")}'
                : 'Sources show conflicting directional signals.',
          ),
        ],
        const SizedBox(height: FansivibeSpacing.md),
        // 1. What's trending (clearly separated from personal relevance)
        Text(
          "What's Trending",
          style: theme.textTheme.titleSmall?.copyWith(
            color: FansivibeColors.onSurface,
            fontWeight: FontWeight.w600,
          ),
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        Wrap(
          spacing: FansivibeSpacing.sm,
          runSpacing: FansivibeSpacing.sm,
          children: [
            if (lifecycle != null)
              FansiChip(
                label: 'Stage: ${_humanizeToken(lifecycle.stage)}',
                selected: lifecycle.stage == 'rising' ||
                    lifecycle.stage == 'established',
              ),
            FansiChip(
              label:
                  'Trend strength: ${_formatStrengthBand(result.trendStrength)}',
            ),
            if (lifecycle != null && lifecycle.isTemporarySpike)
              const FansiChip(label: 'Temporary spike'),
          ],
        ),
        if (lifecycle != null && lifecycle.isInsufficientEvidence) ...[
          const SizedBox(height: FansivibeSpacing.xs),
          const Text(
            'Insufficient verified observations to establish a trend lifecycle.',
            style: TextStyle(color: FansivibeColors.secondary, fontSize: 12.5),
          ),
        ],
        if (result.signalAssessments.isNotEmpty) ...[
          const SizedBox(height: FansivibeSpacing.sm),
          for (final signal in result.signalAssessments)
            Padding(
              padding: const EdgeInsets.only(bottom: FansivibeSpacing.xs),
              child: Text(
                '${_humanizeToken(signal.signalKind)} (${signal.geoScope}): '
                '${_humanizeToken(signal.growthStatus)}'
                '${signal.nonImplicationNote.isNotEmpty ? " — ${signal.nonImplicationNote}" : ""}',
                style: const TextStyle(
                  color: FansivibeColors.secondary,
                  fontSize: 12,
                ),
              ),
            ),
        ],
        if (availability != null && !availability.demandSignalAvailable) ...[
          const SizedBox(height: FansivibeSpacing.xs),
          const Text(
            'Direct consumer demand is not measured.',
            style: TextStyle(color: FansivibeColors.secondary, fontSize: 12),
          ),
        ],
        const SizedBox(height: FansivibeSpacing.md),
        // 2. Evidence & reliability
        Text(
          'Evidence & Reliability',
          style: theme.textTheme.titleSmall?.copyWith(
            color: FansivibeColors.onSurface,
            fontWeight: FontWeight.w600,
          ),
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        Wrap(
          spacing: FansivibeSpacing.sm,
          runSpacing: FansivibeSpacing.sm,
          children: [
            if (agreement != null)
              FansiChip(
                label: 'Evidence: ${_humanizeToken(agreement.sufficiency)}',
              ),
            if (agreement != null)
              FansiChip(
                label:
                    'Reliability: ${_formatConfidenceBand(agreement.confidence)}',
              ),
            if (freshness != null)
              FansiChip(
                label: 'Freshness: ${_humanizeToken(freshness.status)}',
              ),
          ],
        ),
        if (geo != null || season != null) ...[
          const SizedBox(height: FansivibeSpacing.md),
          Text(
            'Market & Seasonal Applicability',
            style: theme.textTheme.titleSmall?.copyWith(
              color: FansivibeColors.onSurface,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          if (geo != null)
            Text(
              'Geography: ${_humanizeToken(geo.status)}'
              '${geo.observedGeographies.isNotEmpty ? " (${geo.observedGeographies.join(", ")})" : ""}'
              '${geo.isRegionalOnly ? " • Regional only" : ""}',
              style: const TextStyle(
                color: FansivibeColors.secondary,
                fontSize: 12.5,
              ),
            ),
          if (season != null)
            Text(
              'Seasonality: ${_humanizeToken(season.status)}'
              '${season.observedSeasons.isNotEmpty ? " (${season.observedSeasons.join(", ")})" : ""}',
              style: const TextStyle(
                color: FansivibeColors.secondary,
                fontSize: 12.5,
              ),
            ),
        ],
        if (personal != null) ...[
          const SizedBox(height: FansivibeSpacing.md),
          const Divider(height: 1),
          const SizedBox(height: FansivibeSpacing.md),
          // 3. Personal relevance & practicality (distinct from trend strength)
          Text(
            'Personal Relevance & Practicality',
            style: theme.textTheme.titleSmall?.copyWith(
              color: FansivibeColors.onSurface,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.sm,
            children: [
              FansiChip(
                label:
                    'Personal fit: ${_humanizeToken(personal.relevanceStatus)}',
                selected: personal.relevanceStatus == 'relevant' ||
                    personal.relevanceStatus == 'high',
              ),
              FansiChip(
                label:
                    'Practicality: ${_humanizeToken(personal.practicalFeasibility)}',
              ),
              FansiChip(
                label:
                    'Wardrobe: ${_humanizeToken(personal.wardrobeCompatibility)}',
              ),
              FansiChip(
                label:
                    'Appearance: ${_humanizeToken(personal.appearanceCompatibility)}',
              ),
            ],
          ),
          if (personal.isUnknown) ...[
            const SizedBox(height: FansivibeSpacing.xs),
            const Text(
              'Personal relevance is unknown — not enough preference context to personalize.',
              style: TextStyle(color: FansivibeColors.secondary, fontSize: 12.5),
            ),
          ],
          if (personal.appearanceCompatibility == 'unavailable' ||
              personal.appearanceCompatibility == 'deferred') ...[
            const SizedBox(height: FansivibeSpacing.xs),
            Text(
              'Appearance compatibility is ${personal.appearanceCompatibility} without an approved styling rule.',
              style: const TextStyle(
                color: FansivibeColors.secondary,
                fontSize: 12,
              ),
            ),
          ],
          for (final reason in personal.supportingReasons)
            Padding(
              padding: const EdgeInsets.only(top: FansivibeSpacing.xs),
              child: Text(
                '• $reason',
                style: const TextStyle(
                  color: FansivibeColors.onSurface,
                  fontSize: 12.5,
                ),
              ),
            ),
          for (final exclusion in personal.hardExclusions)
            Padding(
              padding: const EdgeInsets.only(top: FansivibeSpacing.xs),
              child: Text(
                '• Exclusion: $exclusion',
                style: const TextStyle(
                  color: FansivibeColors.error,
                  fontSize: 12.5,
                ),
              ),
            ),
          for (final constraint in personal.practicalConstraints)
            Padding(
              padding: const EdgeInsets.only(top: FansivibeSpacing.xs),
              child: Text(
                '• Constraint: $constraint',
                style: const TextStyle(
                  color: FansivibeColors.warning,
                  fontSize: 12.5,
                ),
              ),
            ),
          if (personal.styleAdaptationNotes.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.md),
            Text(
              'What You Can Do',
              style: theme.textTheme.titleSmall?.copyWith(
                color: FansivibeColors.onSurface,
                fontWeight: FontWeight.w600,
              ),
            ),
            const SizedBox(height: FansivibeSpacing.xs),
            for (final note in personal.styleAdaptationNotes)
              Padding(
                padding: const EdgeInsets.only(bottom: FansivibeSpacing.xs),
                child: Text(
                  '• $note',
                  style: const TextStyle(
                    color: FansivibeColors.onSurface,
                    fontSize: 12.5,
                  ),
                ),
              ),
          ],
        ],
        if (result.unknownInformation.isNotEmpty) ...[
          const SizedBox(height: FansivibeSpacing.sm),
          Text(
            'Unknown: ${result.unknownInformation.join(", ")}',
            style: const TextStyle(
              color: FansivibeColors.secondary,
              fontSize: 12,
            ),
          ),
        ],
        if (result.limitations.isNotEmpty) ...[
          const SizedBox(height: FansivibeSpacing.xs),
          Text(
            result.limitations.first,
            style: const TextStyle(
              color: FansivibeColors.secondary,
              fontSize: 11.5,
            ),
          ),
        ],
      ],
    );
  }

  static String _humanizeToken(String raw) {
    final cleaned = raw.trim().replaceAll('_', ' ');
    if (cleaned.isEmpty) return 'Unknown';
    return cleaned[0].toUpperCase() + cleaned.substring(1);
  }

  static String _formatStrengthBand(double? strength) {
    if (strength == null) return 'Not measured';
    if (strength >= 0.7) return 'Strong signal';
    if (strength >= 0.4) return 'Moderate signal';
    if (strength > 0.0) return 'Early signal';
    return 'No upward signal';
  }

  static String _formatConfidenceBand(double confidence) {
    if (confidence >= 0.75) return 'Higher evidence coverage';
    if (confidence >= 0.45) return 'Moderate evidence coverage';
    return 'Limited evidence coverage';
  }
}

class _InitialPrompt extends StatelessWidget {
  const _InitialPrompt({required this.concept, required this.onStart});

  final String concept;
  final VoidCallback onStart;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Check current trend evidence, regional applicability, and personal fit for “$concept”.',
          style: const TextStyle(
            color: FansivibeColors.secondary,
            fontSize: 13,
            height: 1.4,
          ),
        ),
        const SizedBox(height: FansivibeSpacing.md),
        FansiButton.secondary(
          label: 'Explore trend intelligence',
          icon: Icons.insights_rounded,
          onPressed: onStart,
        ),
      ],
    );
  }
}

class _RestrictedNotice extends StatelessWidget {
  const _RestrictedNotice({required this.result});

  final TrendEvaluationResult result;

  @override
  Widget build(BuildContext context) {
    final String copy;
    if (result.isKnowledgeUnavailable) {
      copy = 'Trending intelligence is currently dormant or unavailable.';
    } else if (result.hasSyntheticOrFixtureProvenance ||
        result.isProvisionalPolicy) {
      copy =
          'Verified market trend guidance is not yet authorized for this concept.';
    } else {
      copy =
          'Trend assessment is not currently eligible for customer presentation.';
    }

    return Semantics(
      liveRegion: true,
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(
            Icons.info_outline_rounded,
            size: 18,
            color: FansivibeColors.secondary,
          ),
          const SizedBox(width: FansivibeSpacing.sm),
          Expanded(
            child: Text(
              copy,
              style: const TextStyle(
                color: FansivibeColors.secondary,
                fontSize: 13,
                height: 1.4,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _BannerNote extends StatelessWidget {
  const _BannerNote({
    required this.icon,
    required this.color,
    required this.text,
  });

  final IconData icon;
  final Color color;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(FansivibeSpacing.sm),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(FansivibeRadius.sm),
        border: Border.all(color: color.withValues(alpha: 0.35)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 16, color: color),
          const SizedBox(width: FansivibeSpacing.sm),
          Expanded(
            child: Text(
              text,
              style: TextStyle(color: color, fontSize: 12.5, height: 1.35),
            ),
          ),
        ],
      ),
    );
  }
}
