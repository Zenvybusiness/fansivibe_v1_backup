import 'package:flutter/material.dart';

import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_chip.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';
import 'package:fansivibe/shared/components/section_title.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_models.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_service.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';

/// Reusable, user-triggered garment-guidance surface.
///
/// Nothing is requested until the user taps "Check garment guidance", and no
/// result is written back to the wardrobe, profile, or learning stores.
class GarmentGuidancePanel extends StatefulWidget {
  const GarmentGuidancePanel({
    required this.service,
    required this.request,
    this.title = 'Garment Guidance',
    this.subtitle = 'FIT / SILHOUETTE / PRACTICALITY',
    super.key,
  });

  final GarmentGuidanceService service;
  final GarmentGuidanceRequest request;
  final String title;
  final String subtitle;

  @override
  State<GarmentGuidancePanel> createState() => _GarmentGuidancePanelState();
}

class _GarmentGuidancePanelState extends State<GarmentGuidancePanel> {
  @override
  void didUpdateWidget(GarmentGuidancePanel oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.request.fingerprint != widget.request.fingerprint) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) widget.service.reset();
      });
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
                  ? _StartPrompt(onStart: () => _start(service))
                  : _conversation(context, service),
            ),
          ],
        );
      },
    );
  }

  void _start(GarmentGuidanceService service) =>
      service.evaluate(widget.request);

  Widget _conversation(BuildContext context, GarmentGuidanceService service) {
    final result = service.result;
    final failure = service.failure;
    final questions = service.answerableQuestions;
    final next = questions.isEmpty ? null : questions.first;
    final last = service.lastAnswer;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (service.busy)
          Semantics(
            liveRegion: true,
            label: 'Checking garment guidance',
            child: const LinearProgressIndicator(),
          ),
        if (failure != null) ...[
          Semantics(
            liveRegion: true,
            child: Text(
              failure.message,
              style: TextStyle(color: FansivibeColors.error),
            ),
          ),
          if (failure.canRestart) ...[
            const SizedBox(height: FansivibeSpacing.md),
            FansiButton.secondary(
              label: 'Start a fresh check',
              onPressed: service.busy ? null : () => _start(service),
            ),
          ],
          const SizedBox(height: FansivibeSpacing.md),
        ],
        if (result != null) ...[
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.sm,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              FansiChip(label: result.status.label),
              const FansiChip(
                label: 'Internal check',
                icon: Icons.science_outlined,
              ),
              if (!result.isCustomerEligible)
                const FansiChip(label: 'Not customer guidance'),
            ],
          ),
          if (result.summary.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.sm),
            Text(result.summary),
          ],
          if (result.resolvedItems.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.md),
            _ResolvedItems(items: result.resolvedItems),
          ],
          const SizedBox(height: FansivibeSpacing.md),
          _DimensionBlock(
            title: 'Physical fit',
            dimension: result.physicalFit,
            emptyLabel: 'Physical fit not assessed.',
          ),
          _DimensionBlock(title: 'Visual direction', dimension: result.visual),
          _DimensionBlock(
            title: 'Practical suitability',
            dimension: result.practical,
          ),
          if (result.preferences.safeFindings.isNotEmpty)
            _DimensionBlock(
              title: 'Preference alignment',
              dimension: result.preferences,
            ),
          if (result.context.safeFindings.isNotEmpty)
            _DimensionBlock(title: 'Context', dimension: result.context),
          if (result.color.safeFindings.isNotEmpty)
            _DimensionBlock(
              title: 'Color coordination',
              dimension: result.color,
            ),
          if (result.alternatives.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.lg),
            _Alternatives(alternatives: result.alternatives),
          ],
          if (result.safeFindings.isNotEmpty)
            ExpansionTile(
              tilePadding: EdgeInsets.zero,
              childrenPadding: const EdgeInsets.only(
                bottom: FansivibeSpacing.sm,
              ),
              title: const Text('Why this guidance'),
              children: [
                for (final finding in _uniqueFindings(result.safeFindings))
                  Padding(
                    padding: const EdgeInsets.only(bottom: FansivibeSpacing.sm),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(finding.statement),
                        for (final condition in finding.conditions)
                          _NoteLine(text: condition, icon: Icons.tune_rounded),
                      ],
                    ),
                  ),
              ],
            ),
          if (result.allLimitations.isNotEmpty)
            ExpansionTile(
              tilePadding: EdgeInsets.zero,
              childrenPadding: const EdgeInsets.only(
                bottom: FansivibeSpacing.sm,
              ),
              title: const Text('Limits and assumptions'),
              children: [
                for (final limitation in result.allLimitations.toSet())
                  Padding(
                    padding: const EdgeInsets.only(bottom: FansivibeSpacing.xs),
                    child: _NoteLine(
                      text: limitation,
                      icon: Icons.horizontal_rule_rounded,
                    ),
                  ),
              ],
            ),
          if (service.canAnswerMore && next != null) ...[
            const SizedBox(height: FansivibeSpacing.md),
            _QuestionCard(
              key: ValueKey(next.id),
              question: next,
              busy: service.busy,
              onSubmit: (value) => service.answer(next, value),
            ),
          ] else if (!service.canAnswerMore && result.questions.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.md),
            const Text('Start a fresh check to answer more questions.'),
            const SizedBox(height: FansivibeSpacing.sm),
            FansiButton.tertiary(
              label: 'Run a fresh check',
              onPressed: service.busy ? null : () => _start(service),
            ),
          ],
          if (service.canAnswerMore &&
              last != null &&
              (next == null || last.question.id != next.id)) ...[
            ExpansionTile(
              tilePadding: EdgeInsets.zero,
              title: const Text('Change last temporary answer'),
              children: [
                _QuestionCard(
                  key: ValueKey('correction:${last.question.id}'),
                  question: last.question,
                  initialValue: last.value,
                  busy: service.busy,
                  onSubmit: (value) => service.answer(last.question, value),
                ),
              ],
            ),
          ],
          if (result.isUnavailable) ...[
            const SizedBox(height: FansivibeSpacing.md),
            FansiButton.secondary(
              label: 'Check again',
              onPressed: service.busy ? null : () => _start(service),
            ),
          ],
        ],
      ],
    );
  }
}

class _StartPrompt extends StatelessWidget {
  const _StartPrompt({required this.onStart});

  final VoidCallback onStart;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'See fit direction, silhouette notes, practical limits, and honest '
          'alternatives for this garment. Guidance is temporary and applies '
          'to this check only.',
        ),
        const SizedBox(height: FansivibeSpacing.md),
        FansiButton.secondary(
          label: 'Check garment guidance',
          icon: Icons.checkroom_outlined,
          expanded: false,
          onPressed: onStart,
        ),
      ],
    );
  }
}

class _ResolvedItems extends StatelessWidget {
  const _ResolvedItems({required this.items});

  final List<Map<String, dynamic>> items;

  @override
  Widget build(BuildContext context) {
    return Wrap(
      spacing: FansivibeSpacing.sm,
      runSpacing: FansivibeSpacing.sm,
      children: [
        for (final entry in items.take(12))
          FansiChip(
            label: _resolvedLabel(entry),
            icon: Icons.checkroom_rounded,
          ),
      ],
    );
  }
}

String _resolvedLabel(Map<String, dynamic> entry) {
  final item = entry['item'];
  final raw = item is Map ? item['name'] ?? item['category'] : null;
  return raw is String && raw.isNotEmpty ? raw : 'Garment';
}

class _DimensionBlock extends StatelessWidget {
  const _DimensionBlock({
    required this.title,
    required this.dimension,
    this.emptyLabel,
  });

  final String title;
  final GarmentGuidanceDimension dimension;
  final String? emptyLabel;

  @override
  Widget build(BuildContext context) {
    final status = dimension.status;
    final shown = dimension.safeFindings.take(4).toList();
    if (status == 'not_assessed' && emptyLabel == null) {
      return const SizedBox.shrink();
    }
    if ((status == 'withheld' || status == 'knowledge_unavailable') &&
        shown.isEmpty &&
        emptyLabel == null) {
      return const SizedBox.shrink();
    }
    return Padding(
      padding: const EdgeInsets.only(bottom: FansivibeSpacing.md),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: Theme.of(context).textTheme.titleSmall),
          const SizedBox(height: FansivibeSpacing.xs),
          Text(
            status == 'not_assessed'
                ? (emptyLabel ?? 'Not assessed.')
                : status.replaceAll('_', ' '),
            style: Theme.of(
              context,
            ).textTheme.labelMedium?.copyWith(color: FansivibeColors.secondary),
          ),
          for (final finding in shown)
            Padding(
              padding: const EdgeInsets.only(top: FansivibeSpacing.xs),
              child: Text(finding.statement),
            ),
          for (final limitation in dimension.limitations.take(3))
            _NoteLine(text: limitation, icon: Icons.horizontal_rule_rounded),
        ],
      ),
    );
  }
}

class _Alternatives extends StatelessWidget {
  const _Alternatives({required this.alternatives});

  final List<GarmentGuidanceAlternative> alternatives;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('Alternatives', style: Theme.of(context).textTheme.titleSmall),
        const SizedBox(height: FansivibeSpacing.sm),
        for (final alternative in alternatives.take(6))
          Padding(
            padding: const EdgeInsets.only(bottom: FansivibeSpacing.sm),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  alternative.alternativeName ??
                      alternative.alternativeCanonicalId ??
                      'Alternative direction',
                  style: Theme.of(context).textTheme.labelLarge,
                ),
                Text(alternative.changes),
                if (alternative.affordability != 'unknown')
                  _NoteLine(
                    text: 'Affordability: ${alternative.affordability}',
                    icon: Icons.payments_outlined,
                  ),
                if (alternative.physicalFitUnknown &&
                    !alternative.limitations.any(
                      (limitation) =>
                          limitation.toLowerCase().contains('physical fit'),
                    ))
                  const _NoteLine(
                    text: 'Physical fit remains unknown.',
                    icon: Icons.straighten_rounded,
                  ),
                for (final limitation in alternative.limitations.take(2))
                  _NoteLine(
                    text: limitation,
                    icon: Icons.horizontal_rule_rounded,
                  ),
              ],
            ),
          ),
      ],
    );
  }
}

class _QuestionCard extends StatefulWidget {
  const _QuestionCard({
    required this.question,
    required this.busy,
    required this.onSubmit,
    this.initialValue,
    super.key,
  });

  final GarmentGuidanceQuestion question;
  final bool busy;
  final ValueChanged<String> onSubmit;
  final String? initialValue;

  @override
  State<_QuestionCard> createState() => _QuestionCardState();
}

class _QuestionCardState extends State<_QuestionCard> {
  late final TextEditingController _controller = TextEditingController(
    text: widget.initialValue ?? '',
  );

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final options = widget.question.options;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          widget.question.prompt,
          style: Theme.of(context).textTheme.titleSmall,
        ),
        if (widget.question.reason.isNotEmpty) ...[
          const SizedBox(height: FansivibeSpacing.xs),
          Text(widget.question.reason),
        ],
        const SizedBox(height: FansivibeSpacing.sm),
        if (options.isNotEmpty)
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.sm,
            children: [
              for (final option in options)
                FansiChip(
                  label: option.replaceAll('_', ' '),
                  onTap: widget.busy ? null : () => widget.onSubmit(option),
                ),
            ],
          )
        else ...[
          TextField(
            controller: _controller,
            enabled: !widget.busy,
            decoration: const InputDecoration(
              hintText: 'Enter a supported value',
              isDense: true,
            ),
            onSubmitted: widget.busy ? null : widget.onSubmit,
          ),
          const SizedBox(height: FansivibeSpacing.sm),
          FansiButton.tertiary(
            label: 'Use this answer',
            onPressed: widget.busy
                ? null
                : () {
                    final value = _controller.text.trim();
                    if (value.isNotEmpty) widget.onSubmit(value);
                  },
          ),
        ],
      ],
    );
  }
}

class _NoteLine extends StatelessWidget {
  const _NoteLine({required this.text, required this.icon});

  final String text;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: FansivibeSpacing.xs),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 15, color: FansivibeColors.secondary),
          const SizedBox(width: FansivibeSpacing.xs),
          Expanded(
            child: Text(
              text,
              style: Theme.of(
                context,
              ).textTheme.bodySmall?.copyWith(color: FansivibeColors.secondary),
            ),
          ),
        ],
      ),
    );
  }
}

List<GarmentGuidanceFinding> _uniqueFindings(
  List<GarmentGuidanceFinding> findings,
) {
  final seen = <String>{};
  return [
    for (final finding in findings)
      if (seen.add('${finding.subject}\u0001${finding.statement}')) finding,
  ];
}
