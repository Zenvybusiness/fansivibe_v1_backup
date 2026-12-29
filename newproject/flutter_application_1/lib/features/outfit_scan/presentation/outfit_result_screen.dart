import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/outfit_scan/data/outfit_scan_save_client.dart';
import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_feature_adapter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:fansivibe/features/outfit_scan/presentation/outfit_analysis_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

/// The scan summary. The original analysis screen remains available for details.
class OutfitResultScreen extends StatefulWidget {
  const OutfitResultScreen({
    super.key,
    required this.analysisResult,
    this.runId,
    this.imageBytes,
    this.saveClient,
    this.answers = const {},
    this.guidance = const {},
    this.onboardingJourneyId,
  });

  final Map<String, dynamic>? analysisResult;
  final String? runId;
  final Uint8List? imageBytes;
  final OutfitScanSaveClient? saveClient;
  final Map<String, String> answers;
  final Map<String, dynamic> guidance;
  final String? onboardingJourneyId;

  @override
  State<OutfitResultScreen> createState() => _OutfitResultScreenState();
}

class _OutfitResultScreenState extends State<OutfitResultScreen> {
  late final OutfitScanSaveClient _client =
      widget.saveClient ?? OutfitScanSaveClient();
  late final int _epoch;

  @override
  void initState() {
    super.initState();
    _epoch = AuthSession.authVersion.value;
    AuthSession.authVersion.addListener(_onAccountChanged);
    if (_garment.isNotEmpty ||
        widget.analysisResult?['outfitSummary'] is Map &&
            (widget.analysisResult!['outfitSummary'] as Map).isNotEmpty) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) {
          OnboardingFirstValueReporter.reportFromCurrentRoute(
            context,
            FirstValueEvidence.scanFeedbackResult,
            journeyId: widget.onboardingJourneyId,
          );
        }
      });
    }
  }

  void _onAccountChanged() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAccountChanged);
    super.dispose();
  }

  bool _saving = false;
  bool _saved = false;
  String? _message;

  Map<String, dynamic> get _garment {
    final raw = widget.analysisResult?['garment'];
    return raw is Map ? Map<String, dynamic>.from(raw) : {};
  }

  String? _text(Object? value) =>
      value is String && value.trim().isNotEmpty ? value.trim() : null;

  Future<void> _save() async {
    if (_saving || _saved) return;
    if (!AuthSession.isAuthenticated ||
        widget.runId == null ||
        AuthSession.authVersion.value != _epoch) {
      promptGuestSignIn(
        context,
        action: 'Sign in and scan again to save a look.',
      );
      return;
    }
    if (widget.imageBytes == null || widget.imageBytes!.isEmpty) {
      setState(
        () =>
            _message = 'The original photo is unavailable. Please scan again.',
      );
      return;
    }
    setState(() {
      _saving = true;
      _message = null;
    });
    final saved = await _client.save(
      runId: widget.runId!,
      image: widget.imageBytes!,
    );
    if (!mounted) return;
    setState(() {
      _saving = false;
      _saved = saved && AuthSession.authVersion.value == _epoch;
      _message = _saved
          ? 'Look saved to your account.'
          : 'Could not save this look. Please try again.';
    });
  }

  Future<void> _deleteScan() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
        title: const Text('Delete this scan?'),
        content: const Text(
          'This removes the scan and its original photo. Separately saved looks remain until you remove them.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialog, false),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(dialog, true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );
    if (confirmed != true ||
        !mounted ||
        AuthSession.authVersion.value != _epoch) {
      return;
    }
    final deleted = await OutfitScanClient().deleteScan(widget.runId!);
    if (!mounted) return;
    if (deleted) {
      Navigator.of(context).pop();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Could not delete this scan. Please retry.'),
        ),
      );
    }
  }

  void _improve() {
    final g = _garment;
    String describeItem(Map<dynamic, dynamic> item) => [
      for (final field in [
        'subcategory',
        'category',
        'color',
        'pattern',
        'fit',
        'style',
        'material',
      ])
        if (_text(item[field]) case final String value) '$field: $value',
    ].join(', ');
    final rawCandidates = g['candidates'];
    final candidateDetails = rawCandidates is List
        ? rawCandidates
              .whereType<Map<dynamic, dynamic>>()
              .map(describeItem)
              .where((d) => d.isNotEmpty)
              .toList()
        : const <String>[];
    final details = candidateDetails.isNotEmpty
        ? candidateDetails.join('; ')
        : describeItem(g);
    final rawSummary = widget.analysisResult?['outfitSummary'];
    final rawImprovements = rawSummary is Map
        ? rawSummary['improvements']
        : null;
    final improvements = rawImprovements is List
        ? rawImprovements
              .whereType<String>()
              .where((v) => v.trim().isNotEmpty)
              .join('; ')
        : '';
    final answers = widget.answers.entries
        .where((e) => e.value != 'Skipped')
        .map((e) => '${e.key}: ${e.value}')
        .join(', ');
    context.pushNamed(
      RouteNames.assistant,
      extra: (
        draft:
            'Help me improve this outfit. ${details.isEmpty ? '' : 'Scan observations: $details. '}${answers.isEmpty ? '' : 'My answers: $answers. '}${improvements.isEmpty ? '' : 'Suggested improvements: $improvements.'}',
        image: widget.imageBytes,
        epoch: _epoch,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (AuthSession.authVersion.value != _epoch) {
      return Scaffold(
        appBar: AppBar(
          leading: BackButton(onPressed: () => Navigator.of(context).pop()),
        ),
        body: const Center(
          child: Text('Account changed. Please start a new scan.'),
        ),
      );
    }
    final result = widget.analysisResult;
    final garment = _garment;
    final rawSummary = result?['outfitSummary'];
    final Map<dynamic, dynamic> summary = rawSummary is Map
        ? rawSummary
        : const <dynamic, dynamic>{};
    final points =
        summary['status'] == 'rule_based' &&
            summary['source'] == 'complete_look_rules'
        ? summary['points']
        : null;
    final double? match =
        points is num && points.isFinite && points >= 0 && points <= 100
        ? points.toDouble() / 100
        : null;
    List<String> findings(String key) {
      final values = summary[key];
      return values is List
          ? values
                .whereType<String>()
                .where((v) => v.trim().isNotEmpty)
                .toList()
          : const [];
    }

    final description = _text(garment['description']);
    final contextual = <String>[
      if (widget.answers['comfort'] case final String v when v != 'Skipped')
        'Your comfort: $v',
      if (widget.answers['occasion'] case final String v when v != 'Skipped')
        'Your occasion: $v',
      if (widget.answers['style'] case final String v when v != 'Skipped')
        'Your style: $v'
      else if (widget.guidance['effectiveAnswers'] is Map &&
          (widget.guidance['effectiveAnswers'] as Map)['style'] is String &&
          (widget.guidance['answerSources'] as Map?)?['style'] == 'profile')
        'Profile style: ${(widget.guidance['effectiveAnswers'] as Map)['style']}',
    ];
    final suggestions = widget.guidance['suggestions'] is List
        ? (widget.guidance['suggestions'] as List).whereType<String>().toList()
        : <String>[
            if (widget.answers['comfort'] == 'Too tight')
              'Try a roomier cut or a stretchier alternative to the uncomfortable piece.',
            if (widget.answers['comfort'] == 'Too loose')
              'Try a more structured layer or a closer-fitting alternative.',
            if (widget.answers['occasion'] == 'Work')
              'For work, consider a structured layer if it suits your workplace dress code.',
            if (widget.answers['occasion'] == 'Travel')
              'For travel, consider comfortable footwear and a removable layer.',
            if (widget.answers['occasion'] == 'Date' ||
                widget.answers['occasion'] == 'Event')
              'For this occasion, consider one finishing accessory that fits the dress code.',
            if (widget.answers['style'] case final String v when v != 'Skipped')
              'Use your ${v.toLowerCase()} preference when choosing alternatives.',
          ];
    final dimensions = <(String, String?)>[
      (
        'Fit & Proportion',
        widget.answers['comfort'] != null &&
                widget.answers['comfort'] != 'Skipped'
            ? 'Your feedback · ${widget.answers['comfort']}'
            : _text(garment['fit']),
      ),
      (
        'Colour Harmony',
        match == null
            ? null
            : 'Rule-based: ${summary['dimensions'] is Map ? (summary['dimensions'] as Map)['colour'] ?? 'Unavailable' : 'Unavailable'}',
      ),
      (
        'Style Match',
        widget.answers['style'] != null && widget.answers['style'] != 'Skipped'
            ? 'Your preference · ${widget.answers['style']}'
            : _text(garment['style']),
      ),
      (
        'Occasion Suitability',
        widget.answers['occasion'] == null ||
                widget.answers['occasion'] == 'Skipped'
            ? null
            : 'Your occasion · ${widget.answers['occasion']}',
      ),
    ];
    return Scaffold(
      backgroundColor: FansivibeColors.surface,
      appBar: AppBar(
        backgroundColor: FansivibeColors.surface,
        title: const Text('AI Stylist'),
        leading: BackButton(onPressed: () => Navigator.of(context).pop()),
      ),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 640),
            child: ListView(
              padding: const EdgeInsets.all(FansivibeSpacing.md),
              children: [
                Text(
                  'Your Outfit Analysis',
                  style: FansivibeTypography.headlineMedium,
                ),
                const SizedBox(height: FansivibeSpacing.xs),
                const Text(
                  'Here’s how your look works for you.',
                  style: FansivibeTypography.bodyMedium,
                ),
                const SizedBox(height: FansivibeSpacing.lg),
                ClipRRect(
                  borderRadius: FansivibeRadius.baseBorder,
                  child: AspectRatio(
                    aspectRatio: 4 / 3,
                    child:
                        widget.imageBytes != null &&
                            widget.imageBytes!.isNotEmpty
                        ? Image.memory(
                            widget.imageBytes!,
                            fit: BoxFit.contain,
                            errorBuilder: (_, _, _) => _imageUnavailable(),
                          )
                        : _imageUnavailable(),
                  ),
                ),
                const SizedBox(height: FansivibeSpacing.md),
                Container(
                  padding: const EdgeInsets.all(FansivibeSpacing.md),
                  decoration: BoxDecoration(
                    color: FansivibeColors.primaryContainer,
                    borderRadius: FansivibeRadius.baseBorder,
                  ),
                  child: Row(
                    children: [
                      SizedBox(
                        width: 64,
                        height: 64,
                        child: Stack(
                          alignment: Alignment.center,
                          children: [
                            if (match != null)
                              CircularProgressIndicator(
                                value: match,
                                color: FansivibeColors.primary,
                              )
                            else
                              const Icon(
                                Icons.checkroom_rounded,
                                size: 36,
                                color: FansivibeColors.primary,
                              ),
                            if (match != null) Text('${(match * 100).round()}'),
                          ],
                        ),
                      ),
                      const SizedBox(width: FansivibeSpacing.md),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              match == null
                                  ? 'Suitability unavailable'
                                  : match >= .8
                                  ? 'Great Match'
                                  : match >= .6
                                  ? 'Good Match'
                                  : 'Needs Improvement',
                              style: FansivibeTypography.titleLarge,
                            ),
                            Text(
                              match == null
                                  ? 'This scan does not provide a validated outfit score.'
                                  : 'Rule-based compatibility',
                              style: FansivibeTypography.bodyMedium,
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: FansivibeSpacing.lg),
                _section('Why it works', [
                  ...findings('reasons'),
                  if (description != null) 'Visual estimate: $description',
                  if (description == null && findings('reasons').isEmpty)
                    'A coordination explanation is unavailable for this scan.',
                  if (_text(garment['color']) case final String color)
                    'Detected colour: $color',
                ]),
                _section('What could be better', [
                  ...findings('improvements'),
                  ...suggestions,
                  if (findings('improvements').isEmpty && suggestions.isEmpty)
                    'No specific improvement is supported by the available observations.',
                  if (garment['needs_review'] == true)
                    'Some garment details need review before drawing conclusions.',
                ]),
                if (contextual.isNotEmpty) _section('Your context', contextual),
                _section('Outfit Breakdown', [
                  for (final dimension in dimensions)
                    '${dimension.$1} · ${dimension.$2 ?? 'Unavailable'}',
                ]),
                OutlinedButton(
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => OutfitAnalysisScreen(
                        analysisResult: result,
                        reviewRunId: widget.runId,
                      ),
                    ),
                  ),
                  child: const Text('View Details'),
                ),
                const SizedBox(height: FansivibeSpacing.md),
                FilledButton.icon(
                  onPressed: _saving || _saved || result == null ? null : _save,
                  icon: _saving
                      ? const SizedBox.square(
                          dimension: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : Icon(_saved ? Icons.check : Icons.bookmark_border),
                  label: Text(_saved ? 'Look Saved' : 'Save Look'),
                ),
                if (_message != null)
                  Semantics(
                    liveRegion: true,
                    child: Padding(
                      padding: const EdgeInsets.all(FansivibeSpacing.sm),
                      child: Text(_message!),
                    ),
                  ),
                OutlinedButton.icon(
                  onPressed: result == null ? null : _improve,
                  icon: const Icon(Icons.auto_awesome_rounded),
                  label: const Text('Try Improvements'),
                ),
                if (widget.runId != null && AuthSession.isAuthenticated)
                  TextButton(
                    onPressed: _deleteScan,
                    child: const Text('Delete Scan'),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _imageUnavailable() => const ColoredBox(
    color: FansivibeColors.surfaceContainerLow,
    child: Center(child: Text('Outfit image unavailable')),
  );

  Widget _section(String title, List<String> lines) => Padding(
    padding: const EdgeInsets.only(bottom: FansivibeSpacing.md),
    child: Container(
      width: double.infinity,
      padding: const EdgeInsets.all(FansivibeSpacing.md),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLowest,
        borderRadius: FansivibeRadius.baseBorder,
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: FansivibeTypography.titleLarge),
          for (final line in lines) ...[
            const SizedBox(height: FansivibeSpacing.sm),
            Text(line, style: FansivibeTypography.bodyLarge),
          ],
        ],
      ),
    ),
  );
}
