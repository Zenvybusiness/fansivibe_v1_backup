import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/outfit_scan/data/scan_stylist_client.dart';
import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Optional conversation about this outfit. Answers never become profile traits.
class ScanStylistScreen extends StatefulWidget {
  const ScanStylistScreen({
    super.key,
    required this.snapshot,
    this.runId,
    this.image,
    this.client,
    this.analysisClient,
    this.requestKey,
    this.filename,
    this.guestToken,
    this.onboardingJourneyId,
  });
  final Map<String, dynamic> snapshot;
  final String? runId;
  final Uint8List? image;
  final ScanStylistClient? client;
  final OutfitScanClient? analysisClient;
  final String? requestKey;
  final String? filename;
  final String? guestToken;
  final String? onboardingJourneyId;

  @override
  State<ScanStylistScreen> createState() => _ScanStylistScreenState();
}

class _ScanStylistScreenState extends State<ScanStylistScreen> {
  static const options = {
    'comfort': ['Too tight', 'Just right', 'Too loose', 'Not sure'],
    'occasion': ['Daily', 'Work', 'Date', 'Outing', 'Event', 'Travel', 'Other'],
    'style': ['Casual', 'Smart', 'Street', 'Minimal', 'Classic', 'Trendy'],
  };
  static const prompts = {
    'comfort': 'How does this outfit feel on you?',
    'occasion': 'Where are you planning to wear it?',
    'style': 'Which style would you like to emphasize?',
  };
  late final ScanStylistClient _client =
      widget.client ?? ScanStylistClient(guestToken: widget.guestToken);
  late final int _epoch = AuthSession.authVersion.value;
  Map<String, String> answers = {};
  Map<String, dynamic> _view = {};
  int _version = 0;
  int _answerGeneration = 0;
  bool _busy = false;
  bool _failed = false;
  String? _editing;
  Timer? _pollTimer;
  bool _waitingForAnalysis = false;
  bool _analysisFailed = false;
  bool _analysisReady = false;
  bool _retrying = false;
  bool _openingResult = false;
  bool _continuing = false;
  Map<String, dynamic>? _completedSnapshot;
  late final OutfitScanClient _analysisClient =
      widget.analysisClient ?? OutfitScanClient();
  String? _activeRunId;

  @override
  void initState() {
    super.initState();
    _activeRunId = widget.runId;
    if (widget.runId != null) {
      _load();
      _pollAnalysis();
    }
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    super.dispose();
  }

  Future<void> _pollAnalysis() async {
    final runId = _activeRunId;
    if (runId == null || !mounted) return;
    final result = widget.guestToken == null
        ? await _analysisClient.getAnalysisRun(runId)
        : await _analysisClient.getGuestAnalysisRun(runId, widget.guestToken!);
    if (!mounted ||
        runId != _activeRunId ||
        (widget.guestToken == null &&
            AuthSession.authVersion.value != _epoch)) {
      return;
    }
    if (result.isCompleted && result.data?['result'] is Map<String, dynamic>) {
      setState(() {
        _analysisReady = true;
        _analysisFailed = false;
        _completedSnapshot = result.data!['result'] as Map<String, dynamic>;
      });
      if (_waitingForAnalysis) _openResult();
      return;
    }
    if (result.isFailed || result.statusCode == 404) {
      setState(() {
        _analysisFailed = true;
        _waitingForAnalysis = false;
      });
      return;
    }
    _pollTimer = Timer(const Duration(seconds: 3), _pollAnalysis);
  }

  Future<void> _retryAnalysis() async {
    final image = widget.image;
    if (_retrying) return;
    if (image == null || widget.filename == null) {
      setState(() => _waitingForAnalysis = false);
      return;
    }
    setState(() {
      _retrying = true;
      _analysisFailed = false;
      _waitingForAnalysis = true;
    });
    final key = newOutfitScanIdempotencyKey();
    final id = widget.guestToken == null
        ? await _analysisClient.submitOutfitAnalysisBytes(
            image,
            filename: widget.filename!,
            idempotencyKey: key,
          )
        : await _analysisClient.submitGuestOutfitBytes(
            image,
            filename: widget.filename!,
            guestToken: widget.guestToken!,
            idempotencyKey: key,
          );
    if (!mounted) return;
    setState(() => _retrying = false);
    if (id == null) {
      setState(() {
        _analysisFailed = true;
        _waitingForAnalysis = false;
      });
      return;
    }
    _activeRunId = id;
    if (answers.isNotEmpty) {
      final saved = await _client.save(id, answers, 0);
      if (!mounted) return;
      if (saved == null) {
        setState(() {
          _failed = true;
          _waitingForAnalysis = false;
        });
        _pollAnalysis();
        return;
      }
      _apply(saved);
    }
    _pollAnalysis();
  }

  Future<void> _load() async {
    final generation = _answerGeneration;
    final data = await _client.load(_activeRunId!);
    if (!mounted || generation != _answerGeneration) return;
    setState(() {
      _busy = false;
      _failed =
          data == null ||
          (widget.guestToken == null &&
              AuthSession.authVersion.value != _epoch);
      if (!_failed) _apply(data!);
    });
  }

  void _apply(Map<String, dynamic> data) {
    _view = data;
    _version = data['version'] as int? ?? 0;
    answers = Map<String, String>.from(data['answers'] as Map? ?? {});
  }

  Future<void> _answer(String key, String value) async {
    if (_busy) return;
    _answerGeneration++;
    final updated = {...answers, key: value};
    if (_activeRunId == null) {
      setState(() {
        answers = updated;
        _editing = null;
      });
      return;
    }
    setState(() {
      answers = updated;
      _busy = true;
      _failed = false;
    });
    final data = await _client.save(_activeRunId!, updated, _version);
    if (!mounted) return;
    setState(() {
      _busy = false;
      _failed =
          data == null ||
          (widget.guestToken == null &&
              AuthSession.authVersion.value != _epoch);
      if (!_failed) {
        _apply(data!);
        _editing = null;
      }
    });
  }

  Future<void> _finish() async {
    if (widget.guestToken == null &&
        widget.runId != null &&
        AuthSession.authVersion.value != _epoch) {
      return;
    }
    if (_continuing || _busy || _waitingForAnalysis) return;
    final runId = _activeRunId;
    if (runId == null || runId.isEmpty) {
      setState(() {
        _failed = true;
      });
      return;
    }
    setState(() {
      _continuing = true;
      _failed = false;
    });

    // Ensure current answers are persisted before checking status and moving on.
    if (answers.isNotEmpty) {
      final saved = await _client.save(runId, answers, _version);
      if (!mounted) return;
      if (saved == null) {
        setState(() {
          _continuing = false;
          _failed = true;
        });
        return;
      }
      _apply(saved);
    }

    // Check latest analysis status so we route straight to Result when complete,
    // or to the dedicated Analysing Your Outfit screen when still pending.
    if (_analysisReady && _completedSnapshot != null) {
      _pollTimer?.cancel();
      await _openResult();
      if (mounted) setState(() => _continuing = false);
      return;
    }

    final result = widget.guestToken == null
        ? await _analysisClient.getAnalysisRun(runId)
        : await _analysisClient.getGuestAnalysisRun(runId, widget.guestToken!);
    if (!mounted) return;
    if (widget.guestToken == null && AuthSession.authVersion.value != _epoch) {
      setState(() => _continuing = false);
      return;
    }

    if (result.isCompleted && result.data?['result'] is Map<String, dynamic>) {
      _pollTimer?.cancel();
      setState(() {
        _analysisReady = true;
        _analysisFailed = false;
        _completedSnapshot = result.data!['result'] as Map<String, dynamic>;
      });
      await _openResult();
      if (mounted) setState(() => _continuing = false);
      return;
    }

    if (result.isFailed || result.statusCode == 404) {
      setState(() {
        _continuing = false;
        _analysisFailed = true;
        _waitingForAnalysis = false;
      });
      return;
    }

    // Pending / processing (or transient error): open dedicated processing screen.
    _pollTimer?.cancel();
    setState(() => _continuing = false);
    context.pushNamed(
      RouteNames.scanProcessing,
      queryParameters: {
        if (widget.onboardingJourneyId != null)
          'onboardingJourneyId': widget.onboardingJourneyId!,
      },
      extra: (
        runId: runId,
        image: widget.image,
        filename: widget.filename,
        requestKey: widget.requestKey,
        guestToken: widget.guestToken,
        answers: Map<String, String>.from(answers),
        guidance: Map<String, dynamic>.from(_view),
        autoOpenResult: true,
      ),
    );
  }

  Future<void> _openResult() async {
    if (!mounted || _openingResult) return;
    _openingResult = true;
    final runId = _activeRunId;
    if (runId != null) {
      final guidance = await _client.load(runId);
      if (!mounted) return;
      if (runId != _activeRunId) {
        _openingResult = false;
        return;
      }
      if (guidance != null) {
        setState(() => _apply(guidance));
      }
    }
    if (!mounted) return;
    context.pushNamed(
      RouteNames.scanAnalysis,
      queryParameters: {
        if (widget.onboardingJourneyId != null)
          'onboardingJourneyId': widget.onboardingJourneyId!,
      },
      extra: (
        snapshot: _completedSnapshot ?? widget.snapshot,
        runId: _activeRunId,
        image: widget.image,
        answers: Map<String, String>.from(answers),
        guidance: _view,
      ),
    );
    _openingResult = false;
  }

  @override
  Widget build(BuildContext context) {
    final garment = (_completedSnapshot ?? widget.snapshot)['garment'];
    final description = garment is Map ? garment['description'] : null;
    final displayed = <String, String>{
      if (_view['effectiveAnswers'] is Map)
        ...Map<String, String>.from(_view['effectiveAnswers'] as Map),
      ...answers,
    };
    final introduction = description is String && description.trim().isNotEmpty
        ? 'The scan suggests: ${description.trim().replaceFirst(RegExp(r'[.!?]+$'), '')}. A little context can help tailor your analysis.'
        : widget.runId == null
        ? 'Your scan is ready. A little context can help tailor your analysis.'
        : "I've received your outfit! I'm analysing the details while we get to know your style. A few quick answers will help me personalize your recommendations.";
    final portrait = _PortraitPanel(image: widget.image);
    final conversation = Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _IntroCard(text: introduction),
        if (widget.runId != null)
          Padding(
            padding: const EdgeInsets.only(top: FansivibeSpacing.sm),
            child: Text(
              _analysisFailed
                  ? 'Outfit analysis failed. Your answers are saved.'
                  : _analysisReady
                  ? 'Outfit analysis ready.'
                  : _waitingForAnalysis
                  ? 'Preparing your style insights...'
                  : 'Analysing your outfit...',
              style: FansivibeTypography.bodyMedium,
            ),
          ),
        if (_analysisFailed)
          TextButton(
            onPressed: _retrying ? null : _retryAnalysis,
            child: const Text('Retry analysis'),
          ),
        if (_busy)
          const Padding(
            padding: EdgeInsets.symmetric(vertical: FansivibeSpacing.md),
            child: LinearProgressIndicator(),
          ),
        if (_failed) ...[
          const _IntroCard(
            text:
                'Could not save or load your answers. Reload them before continuing.',
          ),
          TextButton(
            onPressed: () {
              setState(() {
                _busy = true;
                _failed = false;
                _editing = null;
              });
              _load();
            },
            child: const Text('Reload answers'),
          ),
        ],
        for (final entry in options.entries) ...[
          const SizedBox(height: FansivibeSpacing.md),
          _QuestionCard(
            title: prompts[entry.key]!,
            icon: switch (entry.key) {
              'comfort' => Icons.checkroom_outlined,
              'occasion' => Icons.calendar_month_outlined,
              _ => Icons.auto_awesome_outlined,
            },
            values: entry.value,
            selected: displayed[entry.key],
            inherited:
                !answers.containsKey(entry.key) &&
                displayed.containsKey(entry.key),
            enabled: !_busy,
            editing: _editing == entry.key,
            onEdit: () => setState(() => _editing = entry.key),
            onSelect: (value) => _answer(entry.key, value),
            onSkip: () => _answer(entry.key, 'Skipped'),
          ),
        ],
        const SizedBox(height: FansivibeSpacing.lg),
        FilledButton(
          onPressed: _busy || _continuing || _failed ? null : _finish,
          style: FilledButton.styleFrom(
            minimumSize: const Size.fromHeight(56),
            backgroundColor: FansivibeColors.primary,
            shape: const StadiumBorder(),
          ),
          child: const Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text('Continue'),
              SizedBox(width: 12),
              Icon(Icons.arrow_forward),
            ],
          ),
        ),
      ],
    );
    return Scaffold(
      backgroundColor: FansivibeColors.surface,
      appBar: AppBar(
        backgroundColor: FansivibeColors.surface,
        title: const Row(
          children: [
            CircleAvatar(
              backgroundColor: FansivibeColors.primaryContainer,
              child: Icon(Icons.auto_awesome, color: FansivibeColors.primary),
            ),
            SizedBox(width: FansivibeSpacing.md),
            Flexible(
              child: Text(
                'Your AI Stylist',
                style: FansivibeTypography.headlineMedium,
              ),
            ),
          ],
        ),
      ),
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final wide = constraints.maxWidth >= 850;
            return SingleChildScrollView(
              padding: const EdgeInsets.all(FansivibeSpacing.lg),
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 1200),
                  child: wide
                      ? Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            SizedBox(
                              width: constraints.maxWidth > 1200
                                  ? 350
                                  : constraints.maxWidth * .3,
                              child: portrait,
                            ),
                            const SizedBox(width: FansivibeSpacing.xl),
                            Expanded(child: conversation),
                          ],
                        )
                      : Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Align(
                              alignment: Alignment.centerLeft,
                              child: ConstrainedBox(
                                constraints: const BoxConstraints(
                                  maxWidth: 430,
                                ),
                                child: portrait,
                              ),
                            ),
                            const SizedBox(height: FansivibeSpacing.lg),
                            conversation,
                          ],
                        ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}

class _PortraitPanel extends StatelessWidget {
  const _PortraitPanel({required this.image});
  final Uint8List? image;
  @override
  Widget build(BuildContext context) => Stack(
    clipBehavior: Clip.none,
    children: [
      Container(
        height: MediaQuery.sizeOf(context).width < 850 ? 330 : 510,
        decoration: BoxDecoration(
          color: FansivibeColors.surfaceContainer,
          borderRadius: FansivibeRadius.mdBorder,
          border: Border.all(color: FansivibeColors.primary),
        ),
        clipBehavior: Clip.antiAlias,
        child: image == null
            ? const Center(
                child: Icon(
                  Icons.checkroom_outlined,
                  size: 72,
                  color: FansivibeColors.secondary,
                ),
              )
            : Image.memory(
                image!,
                fit: BoxFit.contain,
                width: double.infinity,
                errorBuilder: (context, error, stackTrace) => const Center(
                  child: Icon(Icons.broken_image_outlined, size: 72),
                ),
              ),
      ),
      Positioned(
        left: FansivibeSpacing.md,
        right: FansivibeSpacing.md,
        bottom: FansivibeSpacing.md,
        child: Container(
          padding: const EdgeInsets.all(FansivibeSpacing.md),
          decoration: BoxDecoration(
            color: FansivibeColors.surfaceContainerLowest,
            borderRadius: FansivibeRadius.baseBorder,
            border: Border.all(color: FansivibeColors.primaryContainer),
            boxShadow: const [
              BoxShadow(
                color: Color(0x26000000),
                blurRadius: 12,
                offset: Offset(0, 4),
              ),
            ],
          ),
          child: const Row(
            children: [
              Icon(Icons.auto_awesome, color: FansivibeColors.primary),
              SizedBox(width: FansivibeSpacing.sm),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('AI Stylist', style: FansivibeTypography.titleLarge),
                    Text(
                      'Your personal fashion guide',
                      style: FansivibeTypography.bodyMedium,
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    ],
  );
}

class _IntroCard extends StatelessWidget {
  const _IntroCard({required this.text});
  final String text;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(FansivibeSpacing.md),
    decoration: BoxDecoration(
      color: FansivibeColors.surfaceContainerLowest,
      borderRadius: FansivibeRadius.mdBorder,
      border: Border.all(color: FansivibeColors.outlineVariant),
    ),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const CircleAvatar(
          backgroundColor: FansivibeColors.primaryContainer,
          child: Icon(Icons.auto_awesome, color: FansivibeColors.primary),
        ),
        const SizedBox(width: FansivibeSpacing.md),
        Expanded(child: Text(text, style: FansivibeTypography.bodyLarge)),
      ],
    ),
  );
}

class _QuestionCard extends StatelessWidget {
  const _QuestionCard({
    required this.title,
    required this.icon,
    required this.values,
    required this.selected,
    required this.inherited,
    required this.enabled,
    required this.editing,
    required this.onEdit,
    required this.onSelect,
    required this.onSkip,
  });
  final String title;
  final IconData icon;
  final List<String> values;
  final String? selected;
  final bool inherited;
  final bool enabled;
  final bool editing;
  final VoidCallback onEdit;
  final ValueChanged<String> onSelect;
  final VoidCallback onSkip;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(FansivibeSpacing.md),
    decoration: BoxDecoration(
      color: FansivibeColors.surfaceContainerLowest,
      borderRadius: FansivibeRadius.mdBorder,
      border: Border.all(color: FansivibeColors.outlineVariant),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            CircleAvatar(
              backgroundColor: FansivibeColors.primaryContainer,
              child: Icon(icon, color: FansivibeColors.primary),
            ),
            const SizedBox(width: FansivibeSpacing.md),
            Expanded(child: Text(title, style: FansivibeTypography.titleLarge)),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.md),
        if (editing)
          const Padding(
            padding: EdgeInsets.only(bottom: FansivibeSpacing.sm),
            child: Text(
              'Choose another answer',
              style: FansivibeTypography.bodyMedium,
            ),
          ),
        Wrap(
          spacing: FansivibeSpacing.sm,
          runSpacing: FansivibeSpacing.sm,
          children: [
            for (final value in values)
              ChoiceChip(
                selected: selected == value,
                color: WidgetStateProperty.resolveWith(
                  (states) => states.contains(WidgetState.selected)
                      ? FansivibeColors.primary
                      : FansivibeColors.surface,
                ),
                showCheckmark: true,
                checkmarkColor: FansivibeColors.onPrimary,
                labelStyle: TextStyle(
                  color: selected == value
                      ? FansivibeColors.onPrimary
                      : FansivibeColors.onSurface,
                ),
                label: Text(value),
                onSelected: enabled ? (_) => onSelect(value) : null,
              ),
            if (selected != null && selected != 'Skipped')
              TextButton(
                onPressed: enabled ? onEdit : null,
                child: Text(inherited ? 'Use profile answer' : 'Edit'),
              ),
            TextButton(
              onPressed: enabled ? onSkip : null,
              child: const Text('Skip'),
            ),
          ],
        ),
      ],
    ),
  );
}
