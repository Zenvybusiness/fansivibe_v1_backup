import 'package:flutter/material.dart';

import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_chip.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';
import 'package:fansivibe/shared/components/section_title.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_models.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_service.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';

/// Reusable, user-triggered occasion & practical guidance surface.
///
/// Nothing is requested until the user taps "Check occasion guidance".
/// Findings appear before optional questions (at most three). Guests get
/// fresh evaluations and stateless corrections only — no answer controls.
/// Temporary requirements are never persisted.
class OccasionGuidancePanel extends StatefulWidget {
  const OccasionGuidancePanel({
    required this.service,
    required this.request,
    this.title = 'Occasion Guidance',
    this.subtitle = 'OCCASION · PRACTICALITY · BUDGET',
    this.showRefinementControls = true,
    super.key,
  });

  final OccasionGuidanceService service;
  final OccasionGuidanceRequest request;
  final String title;
  final String subtitle;
  final bool showRefinementControls;

  @override
  State<OccasionGuidancePanel> createState() => _OccasionGuidancePanelState();
}

class _OccasionGuidancePanelState extends State<OccasionGuidancePanel> {
  @override
  void didUpdateWidget(OccasionGuidancePanel oldWidget) {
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
                  ? _StartPrompt(onStart: () => _start(service))
                  : _conversation(context, service),
            ),
          ],
        );
      },
    );
  }

  void _start(OccasionGuidanceService service) =>
      service.evaluate(widget.request);

  Widget _conversation(BuildContext context, OccasionGuidanceService service) {
    final result = service.result;
    final failure = service.failure;
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (service.busy)
          Semantics(
            liveRegion: true,
            label: 'Checking occasion guidance',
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
            Wrap(
              spacing: FansivibeSpacing.sm,
              children: [
                FansiButton.secondary(
                  label: 'Start a fresh check',
                  onPressed: service.busy ? null : () => _start(service),
                ),
                if (result != null || service.baselineResult != null)
                  FansiButton.tertiary(
                    label: 'Show previous guidance',
                    onPressed: service.busy ? null : service.restoreBaseline,
                  ),
              ],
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
              if (result.currency != null)
                FansiChip(label: 'Budget in ${result.currency}'),
            ],
          ),
          if (result.summary.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.sm),
            Text(result.summary),
          ],
          if (result.isUnavailable) ...[
            const SizedBox(height: FansivibeSpacing.md),
            FansiButton.secondary(
              label: 'Check again',
              onPressed: service.busy ? null : () => _start(service),
            ),
          ] else ...[
            if (result.supportedStatements.isNotEmpty) ...[
              const SizedBox(height: FansivibeSpacing.md),
              _SectionHeading(
                text: 'Works for your occasion',
                style: theme.textTheme.titleSmall,
              ),
              for (final s in _unique(result.supportedStatements).take(4))
                Padding(
                  padding: const EdgeInsets.only(bottom: FansivibeSpacing.sm),
                  child: Text(s),
                ),
            ],
            if (result.practicalStatements.isNotEmpty) ...[
              const SizedBox(height: FansivibeSpacing.md),
              _SectionHeading(
                text: 'Practical considerations',
                style: theme.textTheme.titleSmall,
              ),
              for (final s in _unique(result.practicalStatements).take(4))
                Padding(
                  padding: const EdgeInsets.only(bottom: FansivibeSpacing.sm),
                  child: Text(s),
                ),
            ],
            if (result.conflicts.isNotEmpty) ...[
              const SizedBox(height: FansivibeSpacing.md),
              _SectionHeading(
                text: 'What to adjust',
                style: theme.textTheme.titleSmall,
              ),
              for (final conflict in result.conflicts) ...[
                _NoteLine(
                  text: conflict.statement,
                  icon: Icons.warning_amber_rounded,
                ),
                if (conflict.resolutionNote.isNotEmpty)
                  _NoteLine(
                    text: conflict.resolutionNote,
                    icon: Icons.tune_rounded,
                  ),
              ],
            ],
            if (widget.showRefinementControls &&
                service.activeRequest != null &&
                !service.busy)
              _CorrectionControls(service: service),
            if (result.ownershipEvidence.isNotEmpty) ...[
              const SizedBox(height: FansivibeSpacing.md),
              _SectionHeading(
                text: 'Use what you own',
                style: theme.textTheme.titleSmall,
              ),
              for (final e in _unique([
                for (final ev in result.ownershipEvidence) ev.statement,
              ]).take(4))
                _NoteLine(text: e, icon: Icons.checkroom_outlined),
            ],
            if (result.budgetStatements.isNotEmpty) ...[
              const SizedBox(height: FansivibeSpacing.md),
              _SectionHeading(
                text: 'Budget considerations',
                style: theme.textTheme.titleSmall,
              ),
              for (final s in _unique(result.budgetStatements).take(3))
                Padding(
                  padding: const EdgeInsets.only(bottom: FansivibeSpacing.sm),
                  child: Text(s),
                ),
            ],
            if (result.alternativeEvaluations.isNotEmpty ||
                widget.request.alternatives.isNotEmpty) ...[
              const SizedBox(height: FansivibeSpacing.md),
              _SectionHeading(
                text: 'Other suitable options',
                style: theme.textTheme.titleSmall,
              ),
              for (final alt in result.alternativeEvaluations) ...[
                Text(
                  alt.isConceptual
                      ? 'Conceptual idea — not an executable replacement'
                      : 'Checked alternative',
                  style: theme.textTheme.labelMedium,
                ),
                for (final imp in alt.improvements)
                  _NoteLine(text: imp, icon: Icons.check_rounded),
                for (final lim in alt.remainingLimitations)
                  _NoteLine(text: lim, icon: Icons.horizontal_rule_rounded),
                const SizedBox(height: FansivibeSpacing.sm),
              ],
              if (widget.request.alternatives.isNotEmpty)
                FansiButton.secondary(
                  label: 'Check these alternatives',
                  onPressed: service.busy
                      ? null
                      : () => service.evaluateAlternatives(
                          widget.request.alternatives,
                        ),
                ),
            ],
            if (result.missingEssential.isNotEmpty ||
                result.questions.isNotEmpty) ...[
              const SizedBox(height: FansivibeSpacing.md),
              _SectionHeading(
                text: 'A little more information',
                style: theme.textTheme.titleSmall,
              ),
              for (final m in result.missingEssential)
                _NoteLine(
                  text: _missingLabel(m),
                  icon: Icons.help_outline_rounded,
                ),
              ..._questionsBlock(context, service, result),
            ],
            if (result.allLimitations.isNotEmpty) ...[
              const SizedBox(height: FansivibeSpacing.sm),
              ExpansionTile(
                tilePadding: EdgeInsets.zero,
                childrenPadding: const EdgeInsets.only(
                  bottom: FansivibeSpacing.sm,
                ),
                title: const Text('Limits and assumptions'),
                children: [
                  for (final lim in _unique(result.allLimitations).take(8))
                    Padding(
                      padding: const EdgeInsets.only(
                        bottom: FansivibeSpacing.xs,
                      ),
                      child: _NoteLine(
                        text: lim,
                        icon: Icons.horizontal_rule_rounded,
                      ),
                    ),
                ],
              ),
            ],
          ],
        ],
      ],
    );
  }

  List<Widget> _questionsBlock(
    BuildContext context,
    OccasionGuidanceService service,
    OccasionGuidanceResult result,
  ) {
    final questions = service.answerableQuestions;
    if (questions.isEmpty) return const [];

    if (service.canAnswerMore) {
      final answeredIds = {
        for (final a in service.answers) a.question.questionId,
      };
      final next = questions
          .where((q) => !answeredIds.contains(q.questionId))
          .firstOrNull;
      if (next == null) return const [];
      return [
        const SizedBox(height: FansivibeSpacing.sm),
        _QuestionCard(
          key: ValueKey(next.questionId),
          question: next,
          busy: service.busy,
          onSubmit: (value) => service.answer(next, value),
        ),
      ];
    }

    // Guests (and finished authenticated flows) cannot answer in place.
    return [
      const SizedBox(height: FansivibeSpacing.sm),
      for (final q in questions)
        Padding(
          padding: const EdgeInsets.only(bottom: FansivibeSpacing.xs),
          child: Text(q.prompt),
        ),
      const SizedBox(height: FansivibeSpacing.sm),
      FansiButton.tertiary(
        label: 'Run a fresh check',
        onPressed: service.busy ? null : () => _start(service),
      ),
    ];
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
          'Check how this selection fits the occasion, practical needs, and '
          'budget. Guidance is temporary and applies to this check only.',
        ),
        const SizedBox(height: FansivibeSpacing.md),
        FansiButton.secondary(
          label: 'Check occasion guidance',
          icon: Icons.event_note_outlined,
          expanded: false,
          onPressed: onStart,
        ),
      ],
    );
  }
}

/// Temporary requirement correction (exposure, preparation time, owned-only).
/// Sent as backend `correct`; guest-safe without continuation.
class _CorrectionControls extends StatefulWidget {
  const _CorrectionControls({required this.service});

  final OccasionGuidanceService service;

  @override
  State<_CorrectionControls> createState() => _CorrectionControlsState();
}

class _CorrectionControlsState extends State<_CorrectionControls> {
  OccasionExposure? _exposure;
  bool? _ownedOnly;
  final TextEditingController _prepController = TextEditingController();

  @override
  void dispose() {
    _prepController.dispose();
    super.dispose();
  }

  void _apply() {
    final corrections = <String, dynamic>{};
    if (_exposure != null) corrections['exposure'] = _exposure!.wireName;
    final prep = int.tryParse(_prepController.text.trim());
    if (prep != null && prep >= 0 && prep <= 1440) {
      corrections['preparation_time_minutes'] = prep;
    }
    if (_ownedOnly != null) corrections['owned_only'] = _ownedOnly;
    if (corrections.isEmpty) return;
    widget.service.correct(corrections: corrections);
  }

  @override
  Widget build(BuildContext context) {
    final busy = widget.service.busy;
    return ExpansionTile(
      tilePadding: EdgeInsets.zero,
      title: const Text('Adjust a temporary requirement'),
      children: [
        Align(
          alignment: Alignment.centerLeft,
          child: Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.sm,
            children: [
              for (final exposure in OccasionExposure.values)
                FansiChip(
                  label: switch (exposure) {
                    OccasionExposure.indoor => 'Indoors',
                    OccasionExposure.outdoor => 'Outdoors',
                    OccasionExposure.mixed => 'Mixed',
                    OccasionExposure.unknown => 'Not sure',
                  },
                  selected: _exposure == exposure,
                  onTap: busy
                      ? null
                      : () => setState(() => _exposure = exposure),
                ),
            ],
          ),
        ),
        const SizedBox(height: FansivibeSpacing.sm),
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: _prepController,
                keyboardType: TextInputType.number,
                enabled: !busy,
                decoration: const InputDecoration(
                  labelText: 'Minutes to get ready (optional)',
                ),
              ),
            ),
            const SizedBox(width: FansivibeSpacing.md),
            FansiButton.tertiary(
              label: 'Apply',
              onPressed: busy ? null : _apply,
            ),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.sm),
        Row(
          children: [
            const Expanded(child: Text('Use only clothes I own')),
            Switch(
              value: _ownedOnly ?? false,
              onChanged: busy ? null : (v) => setState(() => _ownedOnly = v),
            ),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        const Text(
          'Applies to this check only — nothing is saved to your profile.',
          style: TextStyle(fontSize: 12),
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
    super.key,
  });

  final OccasionClarificationQuestion question;
  final bool busy;
  final ValueChanged<String> onSubmit;

  @override
  State<_QuestionCard> createState() => _QuestionCardState();
}

class _QuestionCardState extends State<_QuestionCard> {
  final TextEditingController _controller = TextEditingController();

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _submit(String value) {
    final trimmed = value.trim();
    if (trimmed.isEmpty) return;
    widget.onSubmit(trimmed);
  }

  @override
  Widget build(BuildContext context) {
    final options = widget.question.options;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(FansivibeSpacing.md),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.smdBorder,
      ),
      child: Column(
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
                    label: _optionLabel(option),
                    onTap: widget.busy ? null : () => widget.onSubmit(option),
                  ),
              ],
            )
          else
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _controller,
                    enabled: !widget.busy,
                    decoration: const InputDecoration(
                      hintText: 'Type your answer',
                    ),
                    onSubmitted: _submit,
                  ),
                ),
                const SizedBox(width: FansivibeSpacing.sm),
                FansiButton.tertiary(
                  label: 'Apply',
                  onPressed: widget.busy
                      ? null
                      : () => _submit(_controller.text),
                ),
              ],
            ),
        ],
      ),
    );
  }
}

class _SectionHeading extends StatelessWidget {
  const _SectionHeading({required this.text, required this.style});

  final String text;
  final TextStyle? style;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: FansivibeSpacing.sm),
      child: Text(text, style: style),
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
      padding: const EdgeInsets.only(top: 2),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 13, color: FansivibeColors.secondary),
          const SizedBox(width: FansivibeSpacing.xs),
          Expanded(
            child: Text(
              text,
              style: Theme.of(context).textTheme.labelSmall?.copyWith(
                color: FansivibeColors.secondary,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

List<String> _unique(List<String> values) {
  final seen = <String>{};
  return [
    for (final v in values)
      if (v.trim().isNotEmpty && seen.add(v)) v,
  ];
}

String _optionLabel(String option) => switch (option) {
  'indoor' => 'Indoors',
  'outdoor' => 'Outdoors',
  'mixed' => 'Mixed',
  'unknown' => 'Not sure',
  _ => option.replaceAll('_', ' '),
};

String _missingLabel(String key) => switch (key) {
  'canonical_occasion' => 'Which occasion this is for',
  'current_weather' => 'Expected weather or exposure',
  'garment_items' => 'The pieces you are considering',
  'eligible_k13_knowledge' => 'Detailed guidance for this occasion',
  _ => key.replaceAll('_', ' '),
};
