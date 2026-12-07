import 'package:flutter/material.dart';

import 'package:fansivibe/shared/color_guidance/color_guidance_models.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_service.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_chip.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';
import 'package:fansivibe/shared/components/section_title.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';

/// Reusable, user-triggered color-guidance surface.
///
/// Nothing is requested until the user taps "Check color guidance", and no
/// result is ever written back to the wardrobe, profile, or learning stores.
/// [request] must be immutable per outfit/intent; a fingerprint change resets
/// the live conversation.
class ColorGuidancePanel extends StatefulWidget {
  const ColorGuidancePanel({
    required this.service,
    required this.request,
    this.title = 'Color Guidance',
    this.subtitle = 'NAMED COLORS · PALETTE FIT',
    super.key,
  });

  final ColorGuidanceService service;
  final ColorGuidanceRequest request;
  final String title;
  final String subtitle;

  @override
  State<ColorGuidancePanel> createState() => _ColorGuidancePanelState();
}

class _ColorGuidancePanelState extends State<ColorGuidancePanel> {
  @override
  void didUpdateWidget(ColorGuidancePanel oldWidget) {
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

  void _start(ColorGuidanceService service) => service.evaluate(widget.request);

  Widget _conversation(BuildContext context, ColorGuidanceService service) {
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
            label: 'Checking color guidance',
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
              if (result.preferences.conflicts.isNotEmpty)
                FansiChip(
                  label: 'Preference decision needed',
                  icon: Icons.compare_arrows_rounded,
                ),
            ],
          ),
          if (result.summary.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.sm),
            Text(result.summary),
          ],
          if (result.resolvedItems.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.md),
            _ColorRow(items: result.resolvedItems),
          ],
          if (result.palette.wasRequested) ...[
            const SizedBox(height: FansivibeSpacing.md),
            _PaletteLine(palette: result.palette),
          ],
          if (result.preferences.conflicts.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.md),
            for (final conflict in result.preferences.conflicts)
              _NoteLine(text: conflict, icon: Icons.info_outline_rounded),
          ],
          if (result.alternatives.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.lg),
            _Alternatives(alternatives: result.alternatives),
          ],
          if (result.safeFindings.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.sm),
            ExpansionTile(
              tilePadding: EdgeInsets.zero,
              childrenPadding: const EdgeInsets.only(
                bottom: FansivibeSpacing.sm,
              ),
              title: const Text('Why these colors work'),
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
          ],
          if (result.allLimitations.isNotEmpty) ...[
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
          ],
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
          'See named colors, palette fit, and honest alternatives for this '
          'selection. Guidance is temporary and applies to this check only.',
        ),
        const SizedBox(height: FansivibeSpacing.md),
        FansiButton.secondary(
          label: 'Check color guidance',
          icon: Icons.palette_outlined,
          expanded: false,
          onPressed: onStart,
        ),
      ],
    );
  }
}

class _ColorRow extends StatelessWidget {
  const _ColorRow({required this.items});

  final List<ColorResolvedItem> items;

  @override
  Widget build(BuildContext context) {
    return Wrap(
      spacing: FansivibeSpacing.md,
      runSpacing: FansivibeSpacing.md,
      children: [
        for (final item in items.take(12))
          Semantics(
            label: [
              _titleCase(item.color),
              if (item.role != null) _titleCase(item.role!),
              if (item.name != null) item.name!,
            ].join(', '),
            child: SizedBox(
              width: 78,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Container(
                    width: 40,
                    height: 40,
                    decoration: BoxDecoration(
                      color: _colorFromName(item.canonicalId ?? item.color),
                      shape: BoxShape.circle,
                      border: Border.all(
                        color: FansivibeColors.primary.withValues(alpha: 0.35),
                      ),
                    ),
                  ),
                  const SizedBox(height: FansivibeSpacing.xs),
                  Text(
                    _titleCase(item.color),
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.labelMedium,
                  ),
                  if (item.role != null)
                    Text(
                      _titleCase(item.role!),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.labelSmall?.copyWith(
                        color: FansivibeColors.secondary,
                      ),
                    ),
                ],
              ),
            ),
          ),
      ],
    );
  }
}

class _PaletteLine extends StatelessWidget {
  const _PaletteLine({required this.palette});

  final ColorPaletteResult palette;

  @override
  Widget build(BuildContext context) {
    final status = switch (palette.status) {
      'supported' => 'Palette fit supported',
      'supported_with_conditions' => 'Palette fit supported with conditions',
      'not_aligned' => 'Not aligned with this palette',
      'unsupported' => 'Palette not in the supported vocabulary',
      'needs_information' => 'Palette needs more information',
      'knowledge_unavailable' => 'Palette knowledge unavailable',
      _ => 'Palette not assessed',
    };
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          '${_titleCase(palette.requested ?? '')} · $status',
          style: Theme.of(context).textTheme.labelMedium,
        ),
        if (palette.interpretation != null) ...[
          const SizedBox(height: FansivibeSpacing.xs),
          Text(palette.interpretation!),
        ],
        for (final condition in palette.conditions)
          _NoteLine(text: condition, icon: Icons.tune_rounded),
      ],
    );
  }
}

class _Alternatives extends StatelessWidget {
  const _Alternatives({required this.alternatives});

  final List<ColorGuidanceAlternative> alternatives;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Directional alternatives',
          style: Theme.of(context).textTheme.titleSmall,
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        Text(
          'Ideas from available colors, not exact replacements.',
          style: Theme.of(context).textTheme.labelSmall,
        ),
        const SizedBox(height: FansivibeSpacing.sm),
        for (final alternative in alternatives) ...[
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 14,
                height: 14,
                margin: const EdgeInsets.only(top: 3),
                decoration: BoxDecoration(
                  color: _colorFromName(alternative.alternativeColor),
                  shape: BoxShape.circle,
                  border: Border.all(
                    color: FansivibeColors.primary.withValues(alpha: 0.4),
                  ),
                ),
              ),
              const SizedBox(width: FansivibeSpacing.sm),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${_titleCase(alternative.replacesColor)} → '
                      '${_titleCase(alternative.alternativeColor)}'
                      ' · ${_alternativeKind(alternative.kind)}',
                      style: Theme.of(context).textTheme.labelMedium,
                    ),
                    Text(alternative.reason),
                    Padding(
                      padding: const EdgeInsets.only(top: 2),
                      child: Text(
                        _availability(alternative),
                        style: Theme.of(context).textTheme.labelSmall?.copyWith(
                          color: FansivibeColors.primary,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.sm),
        ],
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

  final ColorGuidanceQuestion question;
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
                    selected: widget.initialValue == option,
                  ),
              ],
            )
          else
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _controller,
                    textCapitalization: TextCapitalization.words,
                    enabled: !widget.busy,
                    decoration: const InputDecoration(
                      hintText: 'Type a color name',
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

  void _submit(String value) {
    final trimmed = value.trim();
    if (trimmed.isEmpty) return;
    widget.onSubmit(trimmed);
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

List<ColorGuidanceFinding> _uniqueFindings(
  List<ColorGuidanceFinding> findings,
) {
  final seen = <String>{};
  return [
    for (final finding in findings)
      if (seen.add(finding.statement)) finding,
  ];
}

String _titleCase(String value) {
  if (value.isEmpty) return value;
  return value
      .replaceAll(RegExp('[-_]'), ' ')
      .split(' ')
      .where((word) => word.isNotEmpty)
      .map((word) => word[0].toUpperCase() + word.substring(1))
      .join(' ');
}

String _alternativeKind(String kind) => switch (kind) {
  'neutral_anchor' => 'neutral anchor',
  'relationship_alternative' => 'related color',
  _ => 'alternative',
};

String _availability(ColorGuidanceAlternative alternative) {
  if (alternative.owned == true) return 'Owned';
  if (alternative.available == true) return 'Available';
  if (alternative.affordability == 'owned') return 'Owned';
  return 'Availability not verified';
}

String _optionLabel(String option) => switch (option) {
  'keep_saved' => 'Keep saved preferences',
  'use_current' => 'Use this check only',
  _ => _titleCase(option),
};

Color _colorFromName(String name) {
  switch (name.toLowerCase().replaceAll('_', ' ')) {
    case 'black':
    case 'charcoal':
      return Colors.black;
    case 'white':
    case 'off white':
    case 'cream':
    case 'ivory':
      return const Color(0xFFE5E5E5);
    case 'grey':
    case 'gray':
    case 'silver':
      return const Color(0xFFBDBDBD);
    case 'navy':
    case 'indigo':
      return const Color(0xFF1A237E);
    case 'blue':
    case 'light blue':
      return const Color(0xFF5C9BD6);
    case 'beige':
    case 'blush':
    case 'khaki':
    case 'stone':
    case 'tan':
    case 'camel':
    case 'light wash':
      return const Color(0xFFD7CCC8);
    case 'brown':
    case 'chocolate':
      return const Color(0xFF795548);
    case 'burgundy':
    case 'maroon':
      return const Color(0xFF880E4F);
    case 'red':
      return const Color(0xFFC62828);
    case 'pink':
      return const Color(0xFFE91E63);
    case 'orange':
      return const Color(0xFFEF6C00);
    case 'yellow':
    case 'mustard':
      return const Color(0xFFD4A017);
    case 'green':
    case 'emerald':
      return const Color(0xFF2E7D32);
    case 'olive':
      return const Color(0xFF6B7138);
    case 'teal':
      return const Color(0xFF00796B);
    case 'purple':
    case 'violet':
      return const Color(0xFF6A1B9A);
    default:
      return FansivibeColors.secondary;
  }
}
