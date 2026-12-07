import 'package:flutter/material.dart';

import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_chip.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';
import 'package:fansivibe/shared/components/section_title.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_models.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_service.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';

/// Reusable, user-triggered K11 complete-outfit guidance surface.
///
/// Remains dormant until the user taps "Check outfit guidance". Uses
/// progressive disclosure to translate backend findings into concise
/// customer-facing guidance without dumping all 16 technical dimensions,
/// raw claim IDs, or arbitrary numeric scores.
class OutfitGuidancePanel extends StatefulWidget {
  const OutfitGuidancePanel({
    required this.service,
    required this.request,
    this.title = 'Outfit Guidance',
    this.subtitle = 'COMPOSITION / COORDINATION / FIT',
    this.showRefinementControls = true,
    this.allowPinning = true,
    this.extraLimitations = const [],
    super.key,
  });

  final OutfitGuidanceService service;
  final OutfitGuidanceRequest request;
  final String title;
  final String subtitle;
  final bool showRefinementControls;
  final bool allowPinning;
  final List<String> extraLimitations;

  @override
  State<OutfitGuidancePanel> createState() => _OutfitGuidancePanelState();
}

class _OutfitGuidancePanelState extends State<OutfitGuidancePanel> {
  final TextEditingController _answerController = TextEditingController();
  final TextEditingController _correctionController = TextEditingController();
  bool _showCorrectionEditor = false;
  String? _correctionItemId;
  String _correctionField = 'color';

  @override
  void didUpdateWidget(OutfitGuidancePanel oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.request.fingerprint != widget.request.fingerprint) {
      _answerController.clear();
      _correctionController.clear();
      _showCorrectionEditor = false;
      _correctionItemId = null;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) widget.service.reset();
      });
    }
  }

  @override
  void dispose() {
    _answerController.dispose();
    _correctionController.dispose();
    super.dispose();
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
                  : _body(context, service),
            ),
          ],
        );
      },
    );
  }

  void _start(OutfitGuidanceService service) =>
      service.evaluate(widget.request);

  Widget _body(BuildContext context, OutfitGuidanceService service) {
    final result = service.result;
    final failure = service.failure;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (service.busy)
          Semantics(
            liveRegion: true,
            label: 'Checking outfit guidance',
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
          if (failure.canRetry) ...[
            const SizedBox(height: FansivibeSpacing.md),
            Wrap(
              spacing: FansivibeSpacing.sm,
              runSpacing: FansivibeSpacing.sm,
              children: [
                FansiButton.secondary(
                  label: 'Try again',
                  onPressed: service.busy ? null : () => _start(service),
                ),
                if (service.baselineResult != null)
                  FansiButton.secondary(
                    label: 'Keep original outfit',
                    onPressed: service.busy ? null : service.restoreBaseline,
                  ),
              ],
            ),
          ],
          const SizedBox(height: FansivibeSpacing.md),
        ],
        if (result != null) ...[
          _buildHeaderChips(result),
          if (result.summary.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.sm),
            Text(result.summary),
          ],
          if (result.overallStatus ==
              OutfitGuidanceStatus.knowledgeUnavailable) ...[
            const SizedBox(height: FansivibeSpacing.md),
            FansiButton.secondary(
              label: 'Check again',
              onPressed: service.busy ? null : () => _start(service),
            ),
          ] else ...[
            if (widget.showRefinementControls) ...[
              const SizedBox(height: FansivibeSpacing.md),
              _buildRefinementControls(context, service),
            ],
            ..._buildGuidanceSections(context, service, result),
          ],
        ],
      ],
    );
  }

  Widget _buildHeaderChips(OutfitGuidanceResult result) {
    return Wrap(
      spacing: FansivibeSpacing.sm,
      runSpacing: FansivibeSpacing.sm,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        FansiChip(label: result.overallStatus.label),
        const FansiChip(label: 'Internal check', icon: Icons.science_outlined),
        if (!result.customerEligible)
          const FansiChip(label: 'Not customer guidance'),
      ],
    );
  }

  Widget _buildRefinementControls(
    BuildContext context,
    OutfitGuidanceService service,
  ) {
    final pinnableItems = [
      for (final item in widget.request.currentItems)
        if (item.itemId != null && item.itemId!.isNotEmpty) item,
    ];
    final correctableItems = [
      for (final item in widget.request.currentItems)
        if ((item.itemId != null && item.itemId!.isNotEmpty) ||
            (item.name != null && item.name!.isNotEmpty))
          item,
    ];
    final isFormal = service.activeDirection == 'more-formal';
    final isRelaxed = service.activeDirection == 'more-relaxed';
    final isOwnedOnly = service.ownedOnlyOverride;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Explore temporary adjustments',
          style: Theme.of(context).textTheme.labelLarge,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        Wrap(
          spacing: FansivibeSpacing.sm,
          runSpacing: FansivibeSpacing.sm,
          children: [
            ChoiceChip(
              label: const Text('More formal'),
              selected: isFormal,
              onSelected: service.busy
                  ? null
                  : (selected) => service.refine(
                      desiredDirection: selected ? 'more-formal' : null,
                      clearDirection: !selected,
                    ),
            ),
            ChoiceChip(
              label: const Text('More relaxed'),
              selected: isRelaxed,
              onSelected: service.busy
                  ? null
                  : (selected) => service.refine(
                      desiredDirection: selected ? 'more-relaxed' : null,
                      clearDirection: !selected,
                    ),
            ),
            FilterChip(
              label: const Text('Owned only'),
              selected: isOwnedOnly,
              onSelected: service.busy
                  ? null
                  : (selected) => service.refine(ownedOnly: selected),
            ),
            if (correctableItems.isNotEmpty)
              ActionChip(
                label: const Text('Correct item detail'),
                onPressed: service.busy
                    ? null
                    : () => setState(() {
                        _showCorrectionEditor = !_showCorrectionEditor;
                        _correctionItemId ??=
                            correctableItems.first.itemId ??
                            correctableItems.first.name;
                      }),
              ),
          ],
        ),
        if (_showCorrectionEditor && correctableItems.isNotEmpty) ...[
          const SizedBox(height: FansivibeSpacing.sm),
          _buildCorrectionEditor(context, service, correctableItems),
        ],
        if (widget.allowPinning && pinnableItems.isNotEmpty) ...[
          const SizedBox(height: FansivibeSpacing.sm),
          Text(
            'Preserve selected garment',
            style: Theme.of(context).textTheme.labelMedium,
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.sm,
            children: [
              for (final item in pinnableItems)
                FilterChip(
                  label: Text(item.name ?? item.category ?? item.itemId!),
                  selected: service.pinnedIds.contains(item.itemId),
                  onSelected: service.busy
                      ? null
                      : (_) => service.togglePinnedItem(item.itemId!),
                ),
            ],
          ),
        ],
      ],
    );
  }

  Widget _buildCorrectionEditor(
    BuildContext context,
    OutfitGuidanceService service,
    List<OutfitItemInput> items,
  ) {
    final selectedId =
        _correctionItemId ?? items.first.itemId ?? items.first.name ?? '';
    const fields = <String, String>{
      'color': 'Color',
      'fit': 'Fit',
      'material': 'Material',
      'pattern': 'Pattern',
    };

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Temporary item correction (session only)',
          style: Theme.of(context).textTheme.labelMedium,
        ),
        if (items.length > 1) ...[
          const SizedBox(height: FansivibeSpacing.xs),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.xs,
            children: [
              for (final item in items)
                ChoiceChip(
                  label: Text(item.name ?? item.category ?? item.itemId ?? ''),
                  selected: (item.itemId ?? item.name) == selectedId,
                  onSelected: service.busy
                      ? null
                      : (_) => setState(() {
                          _correctionItemId = item.itemId ?? item.name;
                        }),
                ),
            ],
          ),
        ],
        const SizedBox(height: FansivibeSpacing.xs),
        Wrap(
          spacing: FansivibeSpacing.sm,
          runSpacing: FansivibeSpacing.xs,
          children: [
            for (final entry in fields.entries)
              ChoiceChip(
                label: Text(entry.value),
                selected: _correctionField == entry.key,
                onSelected: service.busy
                    ? null
                    : (_) => setState(() => _correctionField = entry.key),
              ),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: _correctionController,
                enabled: !service.busy,
                decoration: InputDecoration(
                  hintText: 'Temporary ${fields[_correctionField]}',
                  isDense: true,
                ),
              ),
            ),
            const SizedBox(width: FansivibeSpacing.sm),
            ActionChip(
              label: const Text('Apply correction'),
              onPressed: service.busy
                  ? null
                  : () async {
                      final value = _correctionController.text.trim();
                      if (value.isEmpty || selectedId.isEmpty) return;
                      final changes = switch (_correctionField) {
                        'fit' => OutfitCorrectionChanges(fit: value),
                        'material' => OutfitCorrectionChanges(material: value),
                        'pattern' => OutfitCorrectionChanges(pattern: value),
                        _ => OutfitCorrectionChanges(color: value),
                      };
                      await service.correctTemporaryItem(
                        itemId: selectedId,
                        changes: changes,
                      );
                      if (mounted) {
                        _correctionController.clear();
                        setState(() => _showCorrectionEditor = false);
                      }
                    },
            ),
          ],
        ),
      ],
    );
  }

  List<Widget> _buildGuidanceSections(
    BuildContext context,
    OutfitGuidanceService service,
    OutfitGuidanceResult result,
  ) {
    final worksFindings = _collectFindings([
      ...result.visualCoordinationFindings,
      ...result.practicalSuitabilityFindings,
      ...result.contextFindings,
      ...result.physicalFeasibilityFindings,
    ], supportedOnly: true);

    final improvementFindings = _collectFindings([
      ...result.visualCoordinationFindings,
      ...result.practicalSuitabilityFindings,
      ...result.contextFindings,
      ...result.physicalFeasibilityFindings,
    ], supportedOnly: false);

    final personalization = [
      for (final f in result.personalizationFindings)
        if (f.isVisibleCustomerFinding) f,
    ];

    final transformation = result.parsedTransformation;
    final questions = service.answerableQuestions;
    final nextQuestion = questions.isEmpty ? null : questions.first;
    final lastAnswer = service.lastAnswer;

    final allLimitations = <String>{
      ...result.limitations,
      if (result.isRetrievalIncomplete)
        result.retrievalLimitation ??
            'Wardrobe retrieval was incomplete; no definitive no-alternative conclusion is made.',
      ...widget.extraLimitations,
    }.toList();

    return [
      if (result.sourceAndOwnership.isNotEmpty) ...[
        const SizedBox(height: FansivibeSpacing.md),
        _OwnershipSummary(items: result.sourceAndOwnership),
      ],
      if (worksFindings.isNotEmpty) ...[
        const SizedBox(height: FansivibeSpacing.md),
        _FindingSection(
          title: 'Why this outfit works',
          findings: worksFindings,
        ),
      ],
      if (improvementFindings.isNotEmpty ||
          result.conflicts.isNotEmpty ||
          result.blocked.isNotEmpty) ...[
        const SizedBox(height: FansivibeSpacing.md),
        _ImprovementSection(
          findings: improvementFindings,
          conflicts: result.conflicts,
          blocked: result.blocked,
        ),
      ],
      if (result.missingRequiredRoles.isNotEmpty ||
          result.optionalAdditions.isNotEmpty) ...[
        const SizedBox(height: FansivibeSpacing.md),
        _MissingRolesSection(
          missingRequired: result.missingRequiredRoles,
          optionalAdditions: result.optionalAdditions,
        ),
      ],
      if (personalization.isNotEmpty) ...[
        const SizedBox(height: FansivibeSpacing.md),
        _FindingSection(title: 'Your requirements', findings: personalization),
      ],
      if (transformation != null && !transformation.isEmpty) ...[
        const SizedBox(height: FansivibeSpacing.md),
        _TransformationSection(
          report: transformation,
          overallStatus: result.overallStatus,
          canRestoreBaseline:
              service.baselineResult != null &&
              service.baselineResult != result,
          onRestoreBaseline: service.restoreBaseline,
        ),
      ],
      if (result.alternatives.isNotEmpty) ...[
        const SizedBox(height: FansivibeSpacing.md),
        _AlternativesSection(alternatives: result.alternatives),
      ],
      if (lastAnswer != null) ...[
        const SizedBox(height: FansivibeSpacing.sm),
        Text(
          'Last answer: ${lastAnswer.question.prompt} → ${lastAnswer.value}',
          style: Theme.of(context).textTheme.bodySmall,
        ),
      ],
      if (nextQuestion != null) ...[
        const SizedBox(height: FansivibeSpacing.md),
        _QuestionSection(
          question: nextQuestion,
          busy: service.busy,
          controller: _answerController,
          onSubmit: (value) async {
            await service.answer(nextQuestion, value);
            if (mounted) _answerController.clear();
          },
        ),
      ],
      if (allLimitations.isNotEmpty) ...[
        const SizedBox(height: FansivibeSpacing.md),
        _LimitationsSection(limitations: allLimitations),
      ],
    ];
  }

  List<OutfitFinding> _collectFindings(
    List<OutfitFinding> source, {
    required bool supportedOnly,
  }) {
    final seen = <String>{};
    final out = <OutfitFinding>[];
    for (final f in source) {
      if (!f.isVisibleCustomerFinding) continue;
      final isSupported = f.status == 'supported';
      if (supportedOnly != isSupported) continue;
      final key = '${f.subject}:${f.statement}';
      if (seen.add(key)) out.add(f);
    }
    return out;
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
          'Check complete-outfit coordination, missing roles, and temporary refinements for this look.',
        ),
        const SizedBox(height: FansivibeSpacing.md),
        FansiButton.secondary(
          label: 'Check outfit guidance',
          onPressed: onStart,
        ),
      ],
    );
  }
}

class _OwnershipSummary extends StatelessWidget {
  const _OwnershipSummary({required this.items});

  final List<OutfitSourceOwnership> items;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Piece status & pricing',
          style: Theme.of(context).textTheme.titleSmall,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        Wrap(
          spacing: FansivibeSpacing.sm,
          runSpacing: FansivibeSpacing.xs,
          children: [
            for (final item in items)
              FansiChip(label: _formatOwnershipLabel(item)),
          ],
        ),
      ],
    );
  }

  String _formatOwnershipLabel(OutfitSourceOwnership item) {
    final name = item.name ?? item.itemId ?? 'Piece';
    final ownership = item.ownershipState.label;
    final pricePart = item.price != null
        ? ' · ${item.currency ?? ''}${item.price == 0 ? '0' : item.price!.toStringAsFixed(0)}'
        : '';
    return '$name: $ownership$pricePart';
  }
}

class _FindingSection extends StatelessWidget {
  const _FindingSection({required this.title, required this.findings});

  final String title;
  final List<OutfitFinding> findings;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title, style: Theme.of(context).textTheme.titleSmall),
        const SizedBox(height: FansivibeSpacing.xs),
        for (final finding in findings) ...[
          Text('• ${finding.statement}'),
          for (final condition in finding.conditions)
            Padding(
              padding: const EdgeInsets.only(left: FansivibeSpacing.md),
              child: Text(
                'Condition: $condition',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ),
        ],
      ],
    );
  }
}

class _ImprovementSection extends StatelessWidget {
  const _ImprovementSection({
    required this.findings,
    required this.conflicts,
    required this.blocked,
  });

  final List<OutfitFinding> findings;
  final List<String> conflicts;
  final List<String> blocked;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'What could be improved',
          style: Theme.of(context).textTheme.titleSmall,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        for (final finding in findings) Text('• ${finding.statement}'),
        for (final conflict in conflicts)
          Text(
            '• Conflict: $conflict',
            style: TextStyle(color: FansivibeColors.warning),
          ),
        for (final item in blocked)
          Text(
            '• Blocked: $item',
            style: TextStyle(color: FansivibeColors.error),
          ),
      ],
    );
  }
}

class _MissingRolesSection extends StatelessWidget {
  const _MissingRolesSection({
    required this.missingRequired,
    required this.optionalAdditions,
  });

  final List<String> missingRequired;
  final List<String> optionalAdditions;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('What is missing', style: Theme.of(context).textTheme.titleSmall),
        const SizedBox(height: FansivibeSpacing.xs),
        if (missingRequired.isNotEmpty)
          Text('Required roles: ${missingRequired.join(', ')}'),
        if (optionalAdditions.isNotEmpty)
          Text('Optional additions: ${optionalAdditions.join(', ')}'),
      ],
    );
  }
}

class _TransformationSection extends StatelessWidget {
  const _TransformationSection({
    required this.report,
    required this.overallStatus,
    required this.canRestoreBaseline,
    required this.onRestoreBaseline,
  });

  final OutfitTransformationReport report;
  final OutfitGuidanceStatus overallStatus;
  final bool canRestoreBaseline;
  final VoidCallback onRestoreBaseline;

  @override
  Widget build(BuildContext context) {
    final failed =
        !report.applied ||
        overallStatus == OutfitGuidanceStatus.noAlternative ||
        overallStatus == OutfitGuidanceStatus.blocked ||
        overallStatus == OutfitGuidanceStatus.conflict;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          failed ? 'Alternative not applied' : 'Outfit transformation',
          style: Theme.of(context).textTheme.titleSmall,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        if (failed)
          const Text(
            'No change was applied. Your original outfit remains unchanged.',
          ),
        if (report.added.isNotEmpty)
          Text('Added: ${report.added.map((e) => e.displayLabel).join(', ')}'),
        if (report.removed.isNotEmpty)
          Text(
            'Removed: ${report.removed.map((e) => e.displayLabel).join(', ')}',
          ),
        if (report.replaced.isNotEmpty)
          Text('Replaced: ${report.replacedLabels.join(', ')}'),
        if (report.preserved.isNotEmpty)
          Text(
            'Preserved: ${report.preserved.map((e) => e.displayLabel).join(', ')}',
          ),
        if (report.unresolvedRequirements.isNotEmpty)
          Text(
            'Unresolved requirements: ${report.unresolvedRequirements.join(', ')}',
          ),
        if (failed && canRestoreBaseline) ...[
          const SizedBox(height: FansivibeSpacing.sm),
          FansiButton.secondary(
            label: 'Restore original outfit',
            onPressed: onRestoreBaseline,
          ),
        ],
      ],
    );
  }
}

class _AlternativesSection extends StatelessWidget {
  const _AlternativesSection({required this.alternatives});

  final List<OutfitAlternativeResult> alternatives;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Possible alternatives',
          style: Theme.of(context).textTheme.titleSmall,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        for (final alt in alternatives) ...[
          Text('• ${alt.alternativeId} (${alt.status})'),
          if (alt.changes.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(left: FansivibeSpacing.md),
              child: Text('Changes: ${alt.changes.join(', ')}'),
            ),
          if (alt.conflicts.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(left: FansivibeSpacing.md),
              child: Text('Conflicts: ${alt.conflicts.join(', ')}'),
            ),
        ],
      ],
    );
  }
}

class _QuestionSection extends StatelessWidget {
  const _QuestionSection({
    required this.question,
    required this.busy,
    required this.controller,
    required this.onSubmit,
  });

  final OutfitQuestion question;
  final bool busy;
  final TextEditingController controller;
  final ValueChanged<String> onSubmit;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(question.prompt, style: Theme.of(context).textTheme.titleSmall),
        if (question.reason.isNotEmpty) ...[
          const SizedBox(height: FansivibeSpacing.xs),
          Text(question.reason, style: Theme.of(context).textTheme.bodySmall),
        ],
        const SizedBox(height: FansivibeSpacing.sm),
        if (question.options.isNotEmpty)
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.sm,
            children: [
              for (final option in question.options)
                ActionChip(
                  label: Text(option),
                  onPressed: busy ? null : () => onSubmit(option),
                ),
            ],
          )
        else
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: controller,
                  enabled: !busy,
                  decoration: const InputDecoration(
                    hintText: 'Enter temporary answer',
                    isDense: true,
                  ),
                ),
              ),
              const SizedBox(width: FansivibeSpacing.sm),
              FansiButton.secondary(
                label: 'Apply',
                onPressed: busy ? null : () => onSubmit(controller.text),
              ),
            ],
          ),
      ],
    );
  }
}

class _LimitationsSection extends StatelessWidget {
  const _LimitationsSection({required this.limitations});

  final List<String> limitations;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Important limitations',
          style: Theme.of(context).textTheme.titleSmall,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        for (final note in limitations)
          Text('• $note', style: Theme.of(context).textTheme.bodySmall),
      ],
    );
  }
}
