import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/grooming/data/grooming_guidance_models.dart';
import 'package:fansivibe/features/grooming/data/grooming_service.dart';
import 'package:fansivibe/shared/appearance/conditional_guidance.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';

String guidanceLabel(String id) {
  const labels = {
    'clean_shaven': 'Clean-shaven appearance',
    'retained_stubble': 'Stubble maintenance',
    'selective_removal': 'Selective facial hair management',
    'eyebrow_refinement': 'Eyebrow refinement',
    'sideburn_refinement': 'Sideburn refinement',
    'neckline_refinement': 'Neckline refinement',
    'skin_comfort': 'Skin comfort',
    'combined_minimal': 'Minimal grooming',
    'reversible_brow_arrangement': 'Arrange brows without removing hair',
    'device_or_implement_care_after_use': 'Care for the tool after use',
    'consider_existing_tolerated_post_grooming_product':
        'Optional use of an existing tolerated product',
    'neck_edge_only': 'Refine only the neck edge',
    'sideburn_perimeter_only': 'Refine only the sideburn perimeter',
    'guarded_shortening': 'Shorten hair with a guard',
    'brow_brush': 'Brow brush',
    'shave_prep': 'Shaving preparation',
    'post_grooming_product': 'Post-grooming product',
    'as_needed': 'As needed',
    'one_time': 'One time',
  };
  final text = (id.startsWith('grooming-') ? id.substring(9) : id).replaceAll(
    RegExp('[-_]'),
    ' ',
  );
  return labels[id] ??
      (text.isEmpty ? '' : text[0].toUpperCase() + text.substring(1));
}

/// Uses the result and details screens' existing constrained scroll pattern.
class GuidanceLayout extends StatelessWidget {
  const GuidanceLayout({required this.title, required this.child, super.key});

  final String title;
  final Widget child;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(title)),
    body: SafeArea(
      child: LayoutBuilder(
        builder: (context, constraints) => SingleChildScrollView(
          padding: EdgeInsets.symmetric(
            horizontal: constraints.maxWidth > 600 ? 48 : 20,
            vertical: 16,
          ),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 560),
              child: SizedBox(width: double.infinity, child: child),
            ),
          ),
        ),
      ),
    ),
  );
}

class GroomingGuidanceResultBody extends StatelessWidget {
  const GroomingGuidanceResultBody({required this.service, super.key});
  final GroomingService service;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: service,
    builder: (context, _) {
      final result = service.guidance;
      final failure = service.guidanceFailure;
      final availableQuestions =
          result?.questions.where(_supports).toList() ?? [];
      final next = availableQuestions.firstOrNull;
      final last = service.lastGuidanceAnswer;
      final canRefine = service.canRefineGuidance;
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (result != null) ...[
            Text(
              'Isolated fixture preview',
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 12),
            if (result.assessments.isEmpty)
              _GuidanceCard(child: Text(result.status.label)),
            for (final assessment in result.assessments) ...[
              GuidanceAssessmentContent(
                assessment: assessment,
                onDetails: GoRouter.maybeOf(context) == null
                    ? null
                    : (item) => context.pushNamed(
                        RouteNames.groomingDetails,
                        extra: (service: service, assessment: item),
                      ),
              ),
              const SizedBox(height: 12),
            ],
            if (result.conditionalGuidance != null) ...[
              ConditionalGuidanceSection(guidance: result.conditionalGuidance),
              const SizedBox(height: 12),
            ],
          ],
          if (service.guidanceBusy)
            Semantics(
              liveRegion: true,
              label: 'Updating grooming assessment',
              child: const LinearProgressIndicator(),
            ),
          if (failure != null)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 12),
              child: Semantics(
                liveRegion: true,
                child: Text(switch (failure) {
                  GuidanceFailure.expired =>
                    'This assessment expired. Restart to continue.',
                  GuidanceFailure.sessionChanged =>
                    'Your sign-in changed. Restart to continue.',
                  GuidanceFailure.invalidAnswer =>
                    'That answer could not be applied. Check it and try again.',
                  GuidanceFailure.invalidResponse =>
                    'This guidance response could not be read.',
                  GuidanceFailure.network =>
                    'Could not connect. Please try again.',
                }),
              ),
            ),
          if (canRefine && next != null)
            _AnswerCard(
              key: ValueKey('next:${next.key}'),
              question: next,
              busy: service.guidanceBusy,
              submit: (value) => service.answerGuidance(next, value),
            )
          else if ((result?.questions.isNotEmpty ?? false) && canRefine)
            const Text('This question cannot be answered here.'),
          if (canRefine &&
              last != null &&
              (next == null || last.question.key != next.key))
            ExpansionTile(
              title: const Text('Change last temporary answer'),
              children: [
                _AnswerCard(
                  key: ValueKey('correction:${last.question.key}'),
                  question: last.question,
                  initial: last.value,
                  busy: service.guidanceBusy,
                  submit: (value) =>
                      service.answerGuidance(last.question, value),
                ),
              ],
            ),
          if (!canRefine &&
              (failure != null ||
                  (result?.questions.isNotEmpty ?? false) ||
                  result?.status == GuidanceStatus.failure)) ...[
            if (failure == null && (result?.questions.isNotEmpty ?? false))
              const Text('Restart the assessment to answer more questions.'),
            const SizedBox(height: 12),
            FansiButton.secondary(
              label: 'Restart assessment',
              onPressed: service.guidanceBusy ? null : service.restartGuidance,
            ),
          ],
        ],
      );
    },
  );
}

class GuidanceAssessmentContent extends StatelessWidget {
  const GuidanceAssessmentContent({
    required this.assessment,
    this.detailed = false,
    this.embedded = false,
    this.onDetails,
    super.key,
  });
  final GuidanceAssessment assessment;
  final bool detailed;
  final bool embedded;
  final ValueChanged<GuidanceAssessment>? onDetails;

  @override
  Widget build(BuildContext context) {
    final item = assessment;
    final findings = item.findings
        .where((note) => note.statement.trim().isNotEmpty)
        .toList();
    final detailAvailable = findings.isNotEmpty || item.construction.isNotEmpty;
    final displayActions =
        item.type == GuidanceResultType.grooming &&
            (item.status == GuidanceStatus.guidance ||
                item.status == GuidanceStatus.conditional)
        ? item.actions
        : const <GuidanceAction>[];
    final content = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          guidanceLabel(item.selection),
          style: Theme.of(context).textTheme.titleMedium,
        ),
        const SizedBox(height: 4),
        Text(item.status.label),
        if (item.summary.isNotEmpty) Text(item.summary),
        for (final action in displayActions) ...[
          const SizedBox(height: 12),
          Text(
            guidanceLabel(action.activity),
            style: Theme.of(context).textTheme.titleSmall,
          ),
          if (!action.required) const Text('Optional'),
          if (action.regions.isNotEmpty)
            Text(action.regions.map(guidanceLabel).join(', ')),
          if (action.resources.isNotEmpty)
            Text('Requires ${action.resources.map(guidanceLabel).join(', ')}'),
          if (action.cadence != null) Text(guidanceLabel(action.cadence!)),
        ],
        if (item.reusesSavedInformation) ...[
          const SizedBox(height: 8),
          const Text('Uses relevant information from your profile.'),
        ],
        if (!detailed && findings.isNotEmpty) ...[
          const SizedBox(height: 8),
          Text(findings.first.statement),
        ],
        if (detailed) ...[
          if (item.construction.isNotEmpty)
            ExpansionTile(
              title: const Text('Feature Profile'),
              children: [
                for (final region in item.construction)
                  ListTile(
                    title: Text(guidanceLabel(region.region)),
                    subtitle: Text(
                      [
                        region.coverage,
                        region.length,
                        region.connection,
                        region.edge,
                      ].nonNulls.map(guidanceLabel).join(' · '),
                    ),
                  ),
              ],
            ),
          for (final group in _findingGroups.entries)
            if (findings.any((note) => group.value.contains(note.dimension)))
              ExpansionTile(
                title: Text(group.key),
                children: [
                  for (final note in findings.where(
                    (note) => group.value.contains(note.dimension),
                  ))
                    Padding(
                      padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
                      child: Align(
                        alignment: Alignment.centerLeft,
                        child: Text(note.statement),
                      ),
                    ),
                ],
              ),
        ] else if (detailAvailable && onDetails != null)
          FansiButton.tertiary(
            label: 'View details',
            onPressed: () => onDetails!(item),
          ),
        for (final child in item.children) ...[
          const Divider(),
          GuidanceAssessmentContent(
            assessment: child,
            detailed: detailed,
            embedded: true,
            onDetails: onDetails,
          ),
        ],
      ],
    );
    return embedded ? content : _GuidanceCard(child: content);
  }
}

const _findingGroups = {
  'Physical feasibility': ['physical'],
  'Visual suitability': ['visual'],
  'Why It Works': ['assessment', 'goal', 'preference'],
  'Preservation': ['preservation'],
  'Practical considerations': ['practical'],
  'Transformation': ['transformation', 'transformation_detail'],
  'Alternatives': ['alternative'],
  'Limitations': ['information'],
};

class _GuidanceCard extends StatelessWidget {
  const _GuidanceCard({required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(20),
    decoration: BoxDecoration(
      color: FansivibeColors.surfaceContainerLow,
      borderRadius: FansivibeRadius.baseBorder,
    ),
    child: child,
  );
}

const _activities = [
  'clean_shaven',
  'retained_stubble',
  'selective_removal',
  'eyebrow_refinement',
  'sideburn_refinement',
  'neckline_refinement',
];
const _multiValues = {
  'tools': [
    'manual_razor',
    'electric_shaver',
    'guarded_trimmer',
    'detail_trimmer',
    'brow_brush',
    'comb',
  ],
  'existing_products': ['shave_prep', 'post_grooming_product'],
  'clear_regions': [
    'cheeks',
    'jawline',
    'chin',
    'moustache',
    'under_lip',
    'neckline',
    'sideburns',
  ],
  'activities': _activities,
};
const _singleValues = {
  'electric_mode': ['dry', 'wet', 'both'],
  'product_tolerance': ['tolerated', 'reaction'],
  'reported_discomfort': ['none', 'occasional', 'recurring'],
  'cadence': ['daily', 'periodic', 'as_needed', 'one_time'],
  'requested_activity': _activities,
  'coverage': ['full', 'partial', 'none'],
  'length': ['stubble', 'short', 'medium', 'long'],
  'connection': ['connected', 'disconnected'],
  'edge': ['defined', 'natural'],
};

String _format(GuidanceQuestion question) {
  if (question.target.startsWith('boundary_confirmations.')) {
    return 'clear_view';
  }
  if (question.target.startsWith('regions.')) {
    return question.target.split('.').last;
  }
  return question.target;
}

bool _isMinutes(String format) =>
    format == 'daily_styling_minutes' || format == 'weekly_maintenance_minutes';

bool _supports(GuidanceQuestion question) {
  final format = _format(question);
  return _multiValues.containsKey(format) ||
      _singleValues.containsKey(format) ||
      _isMinutes(format) ||
      format == 'clear_view' ||
      format == 'coverage_and_length';
}

class _AnswerCard extends StatefulWidget {
  const _AnswerCard({
    required this.question,
    required this.busy,
    required this.submit,
    this.initial,
    super.key,
  });

  final GuidanceQuestion question;
  final bool busy;
  final ValueChanged<Object> submit;
  final Object? initial;

  @override
  State<_AnswerCard> createState() => _AnswerCardState();
}

class _AnswerCardState extends State<_AnswerCard> {
  late Object? _value = widget.initial is List
      ? List<String>.from(widget.initial as List)
      : widget.initial;
  late String? _coverage = widget.initial is Map
      ? (widget.initial as Map)['coverage'] as String?
      : null;
  late String? _length = widget.initial is Map
      ? (widget.initial as Map)['length'] as String?
      : null;

  Iterable<Widget> _answerControls(String format) sync* {
    if (_isMinutes(format)) {
      yield TextFormField(
        initialValue: _value?.toString(),
        enabled: !widget.busy,
        decoration: const InputDecoration(labelText: 'Minutes available'),
        keyboardType: TextInputType.number,
        inputFormatters: [
          FilteringTextInputFormatter.digitsOnly,
          LengthLimitingTextInputFormatter(5),
        ],
        onChanged: (text) {
          final minutes = int.tryParse(text);
          final maximum = format == 'daily_styling_minutes' ? 1440 : 10080;
          setState(
            () =>
                _value = minutes != null && minutes <= maximum ? minutes : null,
          );
        },
      );
    } else if (format == 'coverage_and_length') {
      yield _choices(
        'Visible coverage',
        _singleValues['coverage']!,
        _coverage,
        (value) {
          setState(() {
            _coverage = value;
            if (value == 'none') _length = null;
          });
        },
      );
      if (_coverage != null && _coverage != 'none') {
        yield _choices(
          'Usable length',
          _singleValues['length']!,
          _length,
          (value) => setState(() => _length = value),
        );
      }
    } else if (format == 'clear_view') {
      yield Wrap(
        spacing: 8,
        children: [
          for (final value in [true, false])
            ChoiceChip(
              label: Text(value ? 'Yes' : 'No'),
              selected: _value == value,
              onSelected: widget.busy
                  ? null
                  : (_) => setState(() => _value = value),
            ),
        ],
      );
    } else if (_multiValues.containsKey(format)) {
      final selected = _value as List<String>? ?? const [];
      yield Wrap(
        spacing: 8,
        runSpacing: 8,
        children: [
          for (final item in _multiValues[format]!)
            FilterChip(
              label: Text(guidanceLabel(item)),
              selected: selected.contains(item),
              onSelected: widget.busy
                  ? null
                  : (on) => setState(() {
                      final next = [...selected];
                      if (on) {
                        next.add(item);
                      } else {
                        next.remove(item);
                      }
                      _value = next.isEmpty ? null : next;
                    }),
            ),
          if (format != 'activities')
            FilterChip(
              label: const Text('None'),
              selected: _value is List && selected.isEmpty,
              onSelected: widget.busy
                  ? null
                  : (on) => setState(() => _value = on ? <String>[] : null),
            ),
        ],
      );
    } else if (_singleValues.containsKey(format)) {
      yield _choices(
        null,
        _singleValues[format]!,
        _value as String?,
        (value) => setState(() => _value = value),
      );
    }
  }

  Widget _choices(
    String? label,
    List<String> choices,
    String? selected,
    ValueChanged<String> onSelected,
  ) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      if (label != null) Text(label),
      Wrap(
        spacing: 8,
        runSpacing: 8,
        children: [
          for (final value in choices)
            ChoiceChip(
              label: Text(guidanceLabel(value)),
              selected: selected == value,
              onSelected: widget.busy ? null : (_) => onSelected(value),
            ),
        ],
      ),
    ],
  );

  @override
  Widget build(BuildContext context) {
    final format = _format(widget.question);
    final Object? answer = format != 'coverage_and_length'
        ? _value
        : _coverage != null && (_coverage == 'none' || _length != null)
        ? {'coverage': _coverage, 'length': _length}
        : null;
    return _GuidanceCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            widget.question.prompt,
            style: Theme.of(context).textTheme.titleSmall,
          ),
          const SizedBox(height: 12),
          ..._answerControls(format),
          const SizedBox(height: 12),
          FansiButton.primary(
            label: widget.initial == null ? 'Submit answer' : 'Update answer',
            onPressed: widget.busy || answer == null
                ? null
                : () => widget.submit(answer),
          ),
        ],
      ),
    );
  }
}
