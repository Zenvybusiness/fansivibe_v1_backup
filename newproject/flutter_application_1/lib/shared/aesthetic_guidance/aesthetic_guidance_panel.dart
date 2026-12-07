import 'package:flutter/material.dart';

import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_models.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_service.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_chip.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';
import 'package:fansivibe/shared/components/section_title.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';

/// Reusable, user-triggered K12 aesthetic-guidance surface.
///
/// Remains dormant until the user taps "Check aesthetic guidance". Uses
/// progressive disclosure to present customer-friendly aesthetic direction,
/// supporting characteristics, personal alignment, alternative interpretations,
/// supported refinement actions, clarifications, and limitations without
/// dumping all 16 technical dimensions, raw claim IDs, or arbitrary scores.
class AestheticGuidancePanel extends StatefulWidget {
  const AestheticGuidancePanel({
    required this.service,
    required this.request,
    this.title = 'Aesthetic Guidance',
    this.subtitle = 'STYLE DIRECTION / EXPRESSION / COHERENCE',
    this.showRefinementControls = true,
    this.allowPinning = true,
    this.allowOwnedOnlyToggle = true,
    this.extraLimitations = const [],
    super.key,
  });

  final AestheticGuidanceService service;
  final AestheticGuidanceRequest request;
  final String title;
  final String subtitle;
  final bool showRefinementControls;
  final bool allowPinning;
  final bool allowOwnedOnlyToggle;
  final List<String> extraLimitations;

  @override
  State<AestheticGuidancePanel> createState() => _AestheticGuidancePanelState();
}

class _AestheticGuidancePanelState extends State<AestheticGuidancePanel> {
  final TextEditingController _answerController = TextEditingController();
  final TextEditingController _correctionController = TextEditingController();
  bool _showCorrectionEditor = false;
  bool _showDetails = false;
  String? _correctionItemId;
  String _correctionField = 'color';

  static const List<({String direction, String label})> _refinementActions = [
    (direction: 'more-polished', label: 'More polished'),
    (direction: 'more-relaxed', label: 'More relaxed'),
    (direction: 'more-understated', label: 'More understated'),
    (direction: 'more-expressive', label: 'More expressive'),
    (direction: 'more-visually-simple', label: 'More visually simple'),
  ];

  @override
  void didUpdateWidget(AestheticGuidancePanel oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.request.fingerprint != widget.request.fingerprint) {
      _answerController.clear();
      _correctionController.clear();
      _showCorrectionEditor = false;
      _showDetails = false;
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

  void _start(AestheticGuidanceService service) =>
      service.evaluate(widget.request);

  Widget _body(BuildContext context, AestheticGuidanceService service) {
    final result = service.result;
    final failure = service.failure;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (service.busy)
          Semantics(
            liveRegion: true,
            label: 'Checking aesthetic guidance',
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
          if (failure.canRetry || service.baselineResult != null) ...[
            const SizedBox(height: FansivibeSpacing.md),
            Wrap(
              spacing: FansivibeSpacing.sm,
              runSpacing: FansivibeSpacing.sm,
              children: [
                if (failure.canRetry)
                  OutlinedButton(
                    onPressed: service.busy ? null : () => _start(service),
                    child: const Text('Try again'),
                  ),
                if (service.baselineResult != null)
                  OutlinedButton(
                    onPressed: service.busy ? null : service.restoreBaseline,
                    child: const Text('Keep original'),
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
              AestheticGuidanceStatus.knowledgeUnavailable) ...[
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

  Widget _buildHeaderChips(AestheticGuidanceResult result) {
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
    AestheticGuidanceService service,
  ) {
    final pinnableItems = [
      for (final item in widget.request.items)
        if (item.itemId != null && item.itemId!.isNotEmpty) item,
    ];
    final correctableItems = [
      for (final item in widget.request.items)
        if ((item.itemId != null && item.itemId!.isNotEmpty) ||
            (item.name != null && item.name!.isNotEmpty))
          item,
    ];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Explore temporary directions',
          style: Theme.of(context).textTheme.labelLarge,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        Wrap(
          spacing: FansivibeSpacing.sm,
          runSpacing: FansivibeSpacing.sm,
          children: [
            for (final action in _refinementActions)
              ChoiceChip(
                label: Text(action.label),
                selected: service.activeDirection == action.direction,
                onSelected: service.busy
                    ? null
                    : (selected) => service.refine(
                        transformationDirection: selected
                            ? action.direction
                            : null,
                        clearTransformationDirection: !selected,
                      ),
              ),
            if (widget.allowOwnedOnlyToggle)
              FilterChip(
                label: const Text('Use what I own'),
                selected: service.ownedOnlyOverride,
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
            'Preserve selected garments',
            style: Theme.of(context).textTheme.bodySmall,
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.sm,
            children: [
              for (final item in pinnableItems)
                FilterChip(
                  label: Text(item.name ?? item.itemId!),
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
    AestheticGuidanceService service,
    List<AestheticItemInput> items,
  ) {
    final effectiveId =
        _correctionItemId ?? items.first.itemId ?? items.first.name ?? '';
    return Container(
      padding: const EdgeInsets.all(FansivibeSpacing.sm),
      decoration: BoxDecoration(
        border: Border.all(color: FansivibeColors.outlineVariant),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Temporary item correction (session only)',
            style: Theme.of(context).textTheme.labelMedium,
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.sm,
            children: [
              DropdownButton<String>(
                value: items.any((i) => (i.itemId ?? i.name) == effectiveId)
                    ? effectiveId
                    : (items.first.itemId ?? items.first.name ?? ''),
                items: [
                  for (final item in items)
                    DropdownMenuItem<String>(
                      value: item.itemId ?? item.name ?? '',
                      child: Text(item.name ?? item.itemId ?? 'Item'),
                    ),
                ],
                onChanged: service.busy
                    ? null
                    : (val) => setState(() => _correctionItemId = val),
              ),
              DropdownButton<String>(
                value: _correctionField,
                items: const [
                  DropdownMenuItem(value: 'color', child: Text('Color')),
                  DropdownMenuItem(value: 'material', child: Text('Material')),
                  DropdownMenuItem(value: 'fit', child: Text('Fit')),
                  DropdownMenuItem(
                    value: 'silhouette',
                    child: Text('Silhouette'),
                  ),
                  DropdownMenuItem(value: 'pattern', child: Text('Pattern')),
                ],
                onChanged: service.busy
                    ? null
                    : (val) {
                        if (val != null) setState(() => _correctionField = val);
                      },
              ),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _correctionController,
                  decoration: InputDecoration(
                    hintText: 'Enter corrected $_correctionField',
                    isDense: true,
                  ),
                ),
              ),
              const SizedBox(width: FansivibeSpacing.sm),
              OutlinedButton(
                onPressed: service.busy
                    ? null
                    : () {
                        final value = _correctionController.text.trim();
                        if (value.isEmpty || effectiveId.isEmpty) return;
                        final changes = switch (_correctionField) {
                          'material' => AestheticCorrectionChanges(
                            material: value,
                          ),
                          'fit' => AestheticCorrectionChanges(fit: value),
                          'silhouette' => AestheticCorrectionChanges(
                            silhouette: value,
                          ),
                          'pattern' => AestheticCorrectionChanges(
                            pattern: value,
                          ),
                          _ => AestheticCorrectionChanges(color: value),
                        };
                        service.correctTemporaryItem(
                          itemId: effectiveId,
                          changes: changes,
                        );
                        setState(() => _showCorrectionEditor = false);
                      },
                child: const Text('Apply'),
              ),
            ],
          ),
        ],
      ),
    );
  }

  List<Widget> _buildGuidanceSections(
    BuildContext context,
    AestheticGuidanceService service,
    AestheticGuidanceResult result,
  ) {
    final sections = <Widget>[];

    // 1. Current aesthetic direction & why it works
    final directionLabels = _extractDirectionLabels(result);
    if (directionLabels.isNotEmpty) {
      sections.addAll([
        const SizedBox(height: FansivibeSpacing.md),
        Text(
          'Aesthetic direction',
          style: Theme.of(context).textTheme.labelLarge,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        Wrap(
          spacing: FansivibeSpacing.xs,
          runSpacing: FansivibeSpacing.xs,
          children: [
            for (final label in directionLabels) FansiChip(label: label),
          ],
        ),
      ]);
    }

    final whyWorks = _extractWhyItWorks(result);
    if (whyWorks.isNotEmpty) {
      sections.addAll([
        const SizedBox(height: FansivibeSpacing.md),
        Text(
          'Why this direction works',
          style: Theme.of(context).textTheme.labelLarge,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        for (final line in whyWorks.take(4))
          Padding(
            padding: const EdgeInsets.only(bottom: 4),
            child: Text('• $line'),
          ),
      ]);
    }

    // 2. Personal preference alignment & soft tensions
    final alignmentLines = [
      for (final f in result.personalAlignmentFindings)
        if (f.statement.isNotEmpty) f.statement,
    ];
    final tensionLines = _extractSoftTensions(result);
    if (alignmentLines.isNotEmpty || tensionLines.isNotEmpty) {
      sections.addAll([
        const SizedBox(height: FansivibeSpacing.md),
        Text(
          'Personal alignment',
          style: Theme.of(context).textTheme.labelLarge,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        for (final line in alignmentLines.take(3))
          Padding(
            padding: const EdgeInsets.only(bottom: 4),
            child: Text('• $line'),
          ),
        for (final tension in tensionLines.take(3))
          Padding(
            padding: const EdgeInsets.only(bottom: 4),
            child: Text('• Note: $tension'),
          ),
      ]);
    }

    // 3. Conflicts / Blocked / No alternative
    if (result.blockedReasons.isNotEmpty ||
        result.explicitConflicts.isNotEmpty ||
        result.overallStatus == AestheticGuidanceStatus.noAlternative) {
      sections.addAll([
        const SizedBox(height: FansivibeSpacing.md),
        for (final reason in result.blockedReasons)
          Padding(
            padding: const EdgeInsets.only(bottom: 4),
            child: Text(
              '• $reason',
              style: TextStyle(color: FansivibeColors.error),
            ),
          ),
        for (final conflict in result.explicitConflicts)
          Padding(
            padding: const EdgeInsets.only(bottom: 4),
            child: Text(
              '• $conflict',
              style: TextStyle(color: FansivibeColors.error),
            ),
          ),
        if (result.overallStatus == AestheticGuidanceStatus.noAlternative &&
            service.baselineResult != null) ...[
          const SizedBox(height: FansivibeSpacing.xs),
          FansiButton.secondary(
            label: 'Keep original',
            onPressed: service.busy ? null : service.restoreBaseline,
          ),
        ],
      ]);
    }

    // 4. Actual evaluated alternatives
    if (result.actualAlternativeEvaluations.isNotEmpty) {
      sections.addAll([
        const SizedBox(height: FansivibeSpacing.md),
        Text(
          'Evaluated alternatives',
          style: Theme.of(context).textTheme.labelLarge,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        for (final alt in result.actualAlternativeEvaluations)
          Padding(
            padding: const EdgeInsets.only(bottom: 6),
            child: Text(_formatAlternative(alt)),
          ),
      ]);
    }

    // 5. Focused clarification questions (max 3)
    final questions = service.answerableQuestions;
    if (questions.isNotEmpty) {
      sections.addAll([
        const SizedBox(height: FansivibeSpacing.md),
        Text(
          'Quick clarification',
          style: Theme.of(context).textTheme.labelLarge,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        for (final q in questions) _buildQuestionCard(context, service, q),
      ]);
    }

    // 6. Progressive disclosure toggle for alternative interpretations & limitations
    final hasExtra =
        result.multiplePlausibleInterpretations.isNotEmpty ||
        result.physicalAndPracticalLimitations.isNotEmpty ||
        result.limitations.isNotEmpty ||
        result.missingEssentialInformation.isNotEmpty ||
        result.missingOptionalInformation.isNotEmpty ||
        result.wardrobeRetrievalIncomplete ||
        widget.extraLimitations.isNotEmpty;

    if (hasExtra) {
      sections.addAll([
        const SizedBox(height: FansivibeSpacing.sm),
        TextButton(
          onPressed: () => setState(() => _showDetails = !_showDetails),
          child: Text(
            _showDetails
                ? 'Hide interpretations & limitations'
                : 'View interpretations & limitations',
          ),
        ),
      ]);
      if (_showDetails) {
        if (result.multiplePlausibleInterpretations.isNotEmpty) {
          sections.add(
            Text(
              'Alternative aesthetic interpretations',
              style: Theme.of(context).textTheme.labelMedium,
            ),
          );
          for (final interp in result.multiplePlausibleInterpretations.take(
            4,
          )) {
            final note = interp.limitation != null
                ? ' (${interp.limitation})'
                : '';
            sections.add(
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text('• ${_humanize(interp.aestheticId)}$note'),
              ),
            );
          }
          sections.add(const SizedBox(height: FansivibeSpacing.sm));
        }

        final allLimitations = <String>{
          ...result.physicalAndPracticalLimitations,
          ...result.limitations,
          ...widget.extraLimitations,
          if (result.wardrobeRetrievalIncomplete)
            'Only a subset of wardrobe items was retrieved for this check.',
        };
        if (allLimitations.isNotEmpty) {
          sections.add(
            Text(
              'Important limitations',
              style: Theme.of(context).textTheme.labelMedium,
            ),
          );
          for (final lim in allLimitations) {
            sections.add(
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text('• $lim'),
              ),
            );
          }
        }
      }
    }

    return sections;
  }

  Widget _buildQuestionCard(
    BuildContext context,
    AestheticGuidanceService service,
    AestheticQuestion q,
  ) {
    return Padding(
      padding: const EdgeInsets.only(bottom: FansivibeSpacing.sm),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(q.prompt),
          if (q.reason.isNotEmpty)
            Text(q.reason, style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: FansivibeSpacing.xs),
          if (q.kind == 'choice' && q.options.isNotEmpty)
            Wrap(
              spacing: FansivibeSpacing.xs,
              runSpacing: FansivibeSpacing.xs,
              children: [
                for (final opt in q.options)
                  ActionChip(
                    label: Text(_humanize(opt)),
                    onPressed: service.busy
                        ? null
                        : () => service.answer(q, opt),
                  ),
              ],
            )
          else
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _answerController,
                    decoration: const InputDecoration(
                      hintText: 'Enter answer',
                      isDense: true,
                    ),
                  ),
                ),
                const SizedBox(width: FansivibeSpacing.xs),
                OutlinedButton(
                  onPressed: service.busy
                      ? null
                      : () {
                          final text = _answerController.text.trim();
                          if (text.isEmpty) return;
                          _answerController.clear();
                          service.answer(q, text);
                        },
                  child: const Text('Send'),
                ),
              ],
            ),
        ],
      ),
    );
  }

  List<String> _extractDirectionLabels(AestheticGuidanceResult result) {
    final labels = <String>{};
    for (final concept in result.resolvedAestheticConcepts) {
      final id = concept['canonical_id'] ?? concept['aesthetic_id'];
      if (id is String && id.isNotEmpty) {
        labels.add(_humanize(id));
      }
    }
    for (final expr in result.resolvedDesiredExpressions) {
      final id = expr['expression_id'] ?? expr['id'] ?? expr['name'];
      if (id is String && id.isNotEmpty) {
        labels.add(_humanize(id));
      }
    }
    final transDir = result.transformationDetails['direction'];
    if (transDir is String && transDir.isNotEmpty) {
      labels.add(_humanize(transDir));
    }
    return labels.toList(growable: false);
  }

  List<String> _extractWhyItWorks(AestheticGuidanceResult result) {
    final lines = <String>[];
    for (final f in result.desiredExpressionFindings) {
      if (f.statement.isNotEmpty) lines.add(f.statement);
    }
    for (final f in result.blendingAndCoherenceFindings) {
      if (f.statement.isNotEmpty) lines.add(f.statement);
    }
    for (final entry in result.supportingCharacteristics) {
      final aes = entry['aesthetic_id']?.toString() ?? '';
      final chars = entry['characteristics'];
      if (chars is List && chars.isNotEmpty) {
        final formatted = chars.take(3).map((e) => _humanize(e.toString()));
        lines.add(
          '${aes.isNotEmpty ? '${_humanize(aes)}: ' : ''}${formatted.join(', ')}',
        );
      }
    }
    return lines;
  }

  List<String> _extractSoftTensions(AestheticGuidanceResult result) {
    final lines = <String>[];
    for (final entry in result.potentialAestheticTensions) {
      final tensions = entry['tensions'];
      if (tensions is List) {
        for (final t in tensions) {
          lines.add(_humanize(t.toString()));
        }
      } else if (entry['statement'] != null) {
        lines.add(entry['statement'].toString());
      }
    }
    return lines;
  }

  String _formatAlternative(AestheticAlternativeEvaluation alt) {
    final statusText = alt.isAccepted ? 'Compatible' : 'Not suitable';
    final changes = alt.changedElements.isNotEmpty
        ? alt.changedElements.join(', ')
        : alt.alternativeId;
    final conflicts = alt.conflicts.isNotEmpty
        ? ' — ${alt.conflicts.join('; ')}'
        : '';
    return '• $statusText (${alt.ownershipStatus.label}): $changes$conflicts';
  }

  String _humanize(String raw) =>
      raw.replaceAll('_', ' ').replaceAll('-', ' ').trim();
}

class _StartPrompt extends StatelessWidget {
  const _StartPrompt({required this.onStart});

  final VoidCallback onStart;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Optional aesthetic direction, expression, and coherence check.',
          style: Theme.of(context).textTheme.bodyMedium,
        ),
        const SizedBox(height: FansivibeSpacing.md),
        FansiButton.secondary(
          label: 'Check aesthetic guidance',
          onPressed: onStart,
        ),
      ],
    );
  }
}
