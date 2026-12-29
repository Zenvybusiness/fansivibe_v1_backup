import 'dart:math';
import 'dart:async';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/features/outfit_scan/data/scan_stylist_client.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';

import 'package:fansivibe/shared/theme/fansivibe_radius.dart';

class OutfitProcessingScreen extends StatefulWidget {
  const OutfitProcessingScreen({
    super.key,
    this.runId,
    this.client,
    this.imageBytes,
    this.filename,
    this.requestKey,
    this.guest = false,
    this.guestToken,
    this.answers,
    this.guidance,
    this.stylistClient,
    this.autoOpenResult = false,
    this.onboardingJourneyId,
  });

  final Uint8List? imageBytes;
  final String? filename;
  final String? requestKey;
  final bool guest;
  final String? guestToken;
  final Map<String, String>? answers;
  final Map<String, dynamic>? guidance;
  final ScanStylistClient? stylistClient;
  final bool autoOpenResult;
  final String? onboardingJourneyId;

  final String? runId;
  final OutfitScanClient? client;

  @override
  State<OutfitProcessingScreen> createState() => _OutfitProcessingScreenState();
}

class _OutfitProcessingScreenState extends State<OutfitProcessingScreen> {
  Object? _resultExtra(Map<String, dynamic>? envelope) {
    final snapshot = envelope?['result'] as Map<String, dynamic>?;
    if (snapshot == null) return envelope;
    return (snapshot: snapshot, runId: _runId, image: widget.imageBytes);
  }

  static const _pollInterval = Duration(seconds: 3);
  static const _maxPollAttempts = 30;

  late final OutfitScanClient _client;
  String? _runId;
  String? _requestKey;
  Map<String, dynamic>? _runStatus;
  bool _isLoading = true;
  bool _isPolling = false;
  bool _navigated = false;
  String? _errorMessage;
  Timer? _pollTimer;

  /// Poll clock for safe timing diagnostics (metadata only: run_id,
  /// HTTP status, state transitions, elapsed time — never image data).
  late final DateTime _pollStart;

  @override
  void initState() {
    super.initState();
    _client = widget.client ?? OutfitScanClient();
    _runId = widget.runId;
    _requestKey = widget.requestKey;
    _pollStart = DateTime.now();
    if (_runId == null &&
        widget.imageBytes != null &&
        widget.requestKey != null) {
      _submit();
      return;
    }
    // Phase 2: never poll a missing run id (guest-gated submits and
    // failed uploads both land here with null). The honest error + Back
    // to Scan below owns recovery — no request, no timer, no 401 storm.
    if (_runId == null || _runId!.isEmpty) {
      debugPrint('Outfit analysis polling aborted: missing run_id');
      _isLoading = false;
      _errorMessage = 'No run ID available';
      return;
    }
    debugPrint('Outfit analysis polling started: run_id=$_runId');
    _pollRunStatus();
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    super.dispose();
  }

  final int _accountEpoch = AuthSession.authVersion.value;

  Future<void> _submit() async {
    if (!mounted) return;
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });
    final bytes = widget.imageBytes!;
    if (widget.guest) {
      final result = await _client.submitOutfitEphemeralBytes(
        bytes,
        filename: widget.filename!,
      );
      if (!mounted) return;
      if (result.snapshot != null) {
        stashPendingEphemeralResult(
          feature: EphemeralFeature.outfit,
          snapshot: result.snapshot!,
        );
        setState(() {
          _isLoading = false;
          _runStatus = {'status': 'completed', 'result': result.snapshot};
        });
        return;
      }
    } else {
      final id = await _client.submitOutfitAnalysisBytes(
        bytes,
        filename: widget.filename!,
        idempotencyKey: _requestKey,
      );
      if (!mounted) return;
      if (_accountEpoch != AuthSession.authVersion.value) {
        setState(() {
          _isLoading = false;
          _errorMessage = 'Account changed. Please scan again.';
        });
        return;
      }
      if (id != null) {
        _runId = id;
        await _pollRunStatus();
        return;
      }
    }
    if (mounted) {
      setState(() {
        _isLoading = false;
        _errorMessage =
            'The scan could not be completed. Check your connection and retry.';
      });
    }
  }

  void _retry() {
    _pollTimer?.cancel();
    if (widget.autoOpenResult &&
        _runStatus?['status'] == 'failed' &&
        widget.imageBytes != null &&
        widget.filename != null) {
      _requestKey = newOutfitScanIdempotencyKey();
      _runStatus = null;
      _runId = null;
      _submitReplacement();
      return;
    }
    if (_runStatus?['status'] == 'failed' && widget.requestKey != null) {
      // A terminal failure cannot be resumed. An explicit retry starts a new run.
      _requestKey = newOutfitScanIdempotencyKey();
      _runStatus = null;
      _runId = null;
      _submit();
    } else if (widget.requestKey != null && _runId == null) {
      _runId = null;
      _submit();
    } else if (_runId != null) {
      setState(() {
        _isLoading = true;
        _errorMessage = null;
      });
      _pollRunStatus();
    }
  }

  Future<void> _submitReplacement() async {
    if (!mounted) return;
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });
    final bytes = widget.imageBytes!;
    final filename = widget.filename!;
    final key = _requestKey ??= newOutfitScanIdempotencyKey();
    final id = widget.guestToken != null
        ? await _client.submitGuestOutfitBytes(
            bytes,
            filename: filename,
            guestToken: widget.guestToken!,
            idempotencyKey: key,
          )
        : await _client.submitOutfitAnalysisBytes(
            bytes,
            filename: filename,
            idempotencyKey: key,
          );
    if (!mounted) return;
    if (widget.guestToken == null &&
        _accountEpoch != AuthSession.authVersion.value) {
      setState(() {
        _isLoading = false;
        _errorMessage = 'Account changed. Please scan again.';
      });
      return;
    }
    if (id == null) {
      setState(() {
        _isLoading = false;
        _errorMessage =
            'The scan could not be completed. Check your connection and retry.';
      });
      return;
    }
    _runId = id;
    final savedAnswers = widget.answers;
    if (savedAnswers != null && savedAnswers.isNotEmpty) {
      final stylist =
          widget.stylistClient ??
          ScanStylistClient(guestToken: widget.guestToken);
      await stylist.save(id, savedAnswers, 0);
      if (!mounted) return;
    }
    _pollRunStatus();
  }

  Future<void> _openCompletedResult(Map<String, dynamic> data) async {
    if (_navigated || !mounted) return;
    _navigated = true;
    _pollTimer?.cancel();
    final snapshot = data['result'] as Map<String, dynamic>?;
    if (snapshot == null) {
      _navigated = false;
      setState(() {
        _isLoading = false;
        _errorMessage = 'Analysis completed without outfit data. Please retry.';
      });
      return;
    }
    var answers = Map<String, String>.from(widget.answers ?? const {});
    var guidance = Map<String, dynamic>.from(widget.guidance ?? const {});
    final runId = _runId;
    if (runId != null && runId.isNotEmpty) {
      final stylist =
          widget.stylistClient ??
          ScanStylistClient(guestToken: widget.guestToken);
      final fresh = await stylist.load(runId);
      if (!mounted) return;
      if (fresh != null) {
        guidance = fresh;
        if (fresh['answers'] is Map) {
          answers = Map<String, String>.from(fresh['answers'] as Map);
        }
      }
    }
    if (!mounted) return;
    context.pushReplacementNamed(
      RouteNames.scanAnalysis,
      queryParameters: {
        if (widget.onboardingJourneyId != null)
          'onboardingJourneyId': widget.onboardingJourneyId!,
      },
      extra: (
        snapshot: snapshot,
        runId: runId,
        image: widget.imageBytes,
        answers: answers,
        guidance: guidance,
      ),
    );
  }

  Future<void> _pollRunStatus({int attempts = 0}) async {
    if (!mounted || _isPolling || _navigated) return;

    if (_runId == null || _runId!.isEmpty) {
      setState(() {
        _isLoading = false;
        _errorMessage = 'No run ID available';
      });
      return;
    }

    if (attempts >= _maxPollAttempts) {
      setState(() {
        _isLoading = false;
        _errorMessage = 'Analysis polling timed out';
      });
      return;
    }

    _isPolling = true;
    try {
      final result = widget.guestToken != null
          ? await _client.getGuestAnalysisRun(_runId!, widget.guestToken!)
          : await _client.getAnalysisRun(_runId!);

      if (!mounted) return;

      if (result.statusCode == 200) {
        final data = result.data;
        setState(() {
          _runStatus = data;
          _isLoading = false;
        });

        if (result.isCompleted) {
          if (!mounted) return;
          debugPrint(
            'Outfit analysis polling completed: run_id=$_runId, '
            'elapsed_ms=${DateTime.now().difference(_pollStart).inMilliseconds}',
          );
          if (widget.autoOpenResult && data != null) {
            await _openCompletedResult(data);
          }
          // The run envelope carries status metadata; the analysis UI
          // reads the `result` snapshot (appearance/confidence/
          // recommendations). Forward the snapshot, never the envelope.
          return;
        }

        if (result.isFailed) {
          if (!mounted) return;
          debugPrint(
            'Outfit analysis polling failed: run_id=$_runId, '
            'error=${result.error}, '
            'elapsed_ms=${DateTime.now().difference(_pollStart).inMilliseconds}',
          );
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(
                'Analysis failed: ${result.error ?? 'Unknown error'}',
              ),
              backgroundColor: FansivibeColors.error,
              behavior: SnackBarBehavior.floating,
              shape: RoundedRectangleBorder(
                borderRadius: FansivibeRadius.smdBorder,
              ),
            ),
          );
          // Stay inside the authenticated flow: the inline failed state
          // below (Back to Scan) owns recovery — never pop to entry.
          if (!mounted) return;
          setState(() {
            _isLoading = false;
          });
          return;
        }
      } else if (result.statusCode == 401 && widget.guestToken == null) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: const Text('Authentication error, please re-scan'),
            backgroundColor: FansivibeColors.error,
            behavior: SnackBarBehavior.floating,
            shape: RoundedRectangleBorder(
              borderRadius: FansivibeRadius.smdBorder,
            ),
          ),
        );
        // True session expiry already routes to entry through
        // AuthSession; use the shell-safe GoRouter destination explicitly
        // instead of popping to the first route.
        if (!mounted) return;
        context.goNamed(RouteNames.entry);
        return;
      } else if (result.statusCode == 404) {
        // The run cannot be found (expired, deleted, or never created):
        // stop polling and surface the existing honest error state
        // instead of retrying a missing run to timeout.
        if (!mounted) return;
        debugPrint('Outfit analysis run not found: run_id=$_runId');
        setState(() {
          _isLoading = false;
          _errorMessage = 'Analysis not found. Please try scanning again.';
        });
        return;
      } else {
        // Truthful connection diagnostics (Phase 22, Step 8): status 0 is
        // offline/unreachable, 429 is rate-limited — never silent retry.
        // Past ~20 s (cold-model inference) say so instead of spinning
        // silently; still indeterminate, never a fake percentage.
        final elapsed = DateTime.now().difference(_pollStart);
        final message = result.statusCode == 0
            ? AppConfig.connectionHint
            : result.statusCode == 429
            ? 'Too many requests — please wait a moment and try again.'
            : elapsed > const Duration(seconds: 20)
            ? 'Still analyzing — this can take a little longer on the first scan.'
            : 'Server returned ${result.statusCode}, retrying...';
        setState(() {
          _errorMessage = message;
        });
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _errorMessage = 'Polling error: $e';
        _isLoading = false;
      });
    } finally {
      _isPolling = false;
    }

    if (!mounted || _navigated) return;
    final backoff = _pollInterval * (1 << min(attempts, 4));
    _pollTimer = Timer(backoff, () => _pollRunStatus(attempts: attempts + 1));
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      backgroundColor: theme.scaffoldBackgroundColor,
      appBar: AppBar(
        title: Text(
          widget.autoOpenResult
              ? 'Analysing Your Outfit'
              : 'Analysing Your Look',
          style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700),
        ),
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
            final contentMaxWidth = maxWidth > 600 ? 440.0 : double.infinity;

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
                      children: [
                        const Padding(
                          padding: EdgeInsets.symmetric(vertical: 12),
                          child: Icon(
                            Icons.auto_awesome_outlined,
                            color: FansivibeColors.primary,
                          ),
                        ),
                        if (widget.imageBytes != null) ...[
                          ClipRRect(
                            borderRadius: FansivibeRadius.baseBorder,
                            child: Image.memory(
                              widget.imageBytes!,
                              height: 340,
                              fit: BoxFit.contain,
                              errorBuilder: (_, _, _) =>
                                  const Text('Image preview unavailable'),
                            ),
                          ),
                          const SizedBox(height: 24),
                        ],

                        if (_isLoading ||
                            (_runStatus != null &&
                                (_runStatus!['status'] == 'pending' ||
                                    _runStatus!['status'] == 'processing')))
                          _buildProcessingIndicator()
                        else if (_runStatus != null)
                          _buildResultSummary(),
                        if (_runStatus?['result'] is Map)
                          for (final item in _detections(
                            _runStatus!['result'] as Map,
                          ))
                            Padding(
                              padding: const EdgeInsets.only(bottom: 6),
                              child: Chip(
                                avatar: const Icon(
                                  Icons.checkroom,
                                  color: FansivibeColors.primary,
                                ),
                                label: Text(item),
                                backgroundColor:
                                    FansivibeColors.primaryContainer,
                                side: BorderSide.none,
                              ),
                            ),

                        const SizedBox(height: 16),

                        if (_runStatus != null &&
                            _runStatus!['status'] != 'completed' &&
                            _runStatus!['status'] != 'failed')
                          Text(
                            _errorMessage ??
                                'Processing your outfit analysis...',
                            style: Theme.of(context).textTheme.bodyMedium
                                ?.copyWith(
                                  color: FansivibeColors.textSecondary,
                                ),
                            textAlign: TextAlign.center,
                          ),

                        const SizedBox(height: 16),

                        if (_runStatus != null &&
                            _runStatus!['status'] == 'completed')
                          FansiButton.primary(
                            label: 'Continue to AI Stylist',
                            icon: Icons.check_circle_outline,
                            onPressed: () {
                              if (!mounted) return;
                              context.pushNamed(
                                RouteNames.scanStylist,
                                queryParameters: {
                                  if (widget.onboardingJourneyId != null)
                                    'onboardingJourneyId':
                                        widget.onboardingJourneyId!,
                                },
                                extra: _resultExtra(_runStatus),
                              );
                            },
                          ),

                        if (_runStatus != null &&
                            _runStatus!['status'] == 'failed' &&
                            (widget.requestKey != null ||
                                (widget.autoOpenResult &&
                                    widget.imageBytes != null &&
                                    widget.filename != null)))
                          FansiButton.primary(
                            label: 'Retry',
                            icon: Icons.refresh_rounded,
                            onPressed: _retry,
                          ),

                        if (_runStatus != null &&
                            _runStatus!['status'] == 'failed')
                          FansiButton.secondary(
                            label: 'Back to Scan',
                            icon: Icons.refresh_rounded,
                            onPressed: () {
                              if (!mounted) return;
                              context.pop();
                            },
                          ),

                        // Terminal error with no run status (missing run id,
                        // or a stopped poll such as 404/timeout): the spinner
                        // above never resolves, so surface the truthful error
                        // with a way back instead of a dead end. Happy-path
                        // polling is untouched.
                        if (!_isLoading && _errorMessage != null) ...[
                          Text(
                            _errorMessage ?? 'No run ID available',
                            style: Theme.of(context).textTheme.bodyMedium
                                ?.copyWith(
                                  color: FansivibeColors.textSecondary,
                                ),
                            textAlign: TextAlign.center,
                          ),
                          const SizedBox(height: 24),
                          if (_runId != null || widget.requestKey != null)
                            FansiButton.primary(
                              label: 'Retry',
                              icon: Icons.refresh_rounded,
                              onPressed: _retry,
                            ),
                          FansiButton.secondary(
                            label: 'Back to Scan',
                            icon: Icons.arrow_back,
                            onPressed: () => context.pop(),
                          ),
                        ],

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

  List<String> _detections(Map<dynamic, dynamic> result) {
    final garment = result['garment'];
    if (garment is! Map) return const [];
    final candidates = garment['candidates'];
    if (candidates is! List) return const [];
    return [
      for (final item in candidates)
        if (item is Map)
          [
            for (final key in [
              'subcategory',
              'category',
              'color',
              'pattern',
              'fit',
            ])
              if (item[key] is String && (item[key] as String).isNotEmpty)
                item[key] as String,
          ].join(' · '),
    ];
  }

  Widget _buildProcessingIndicator() => const Padding(
    padding: EdgeInsets.symmetric(vertical: 16),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('Analysing outfit observations…'),
        SizedBox(height: 12),
        LinearProgressIndicator(),
        SizedBox(height: 8),
        Text('Your photo is being processed. Results appear when ready.'),
      ],
    ),
  );

  Widget _buildResultSummary() {
    final status = _runStatus?['status'];
    return Column(
      children: [
        Icon(
          status == 'completed'
              ? Icons.check_circle_outline
              : Icons.error_outline,
          size: 44,
          color: status == 'completed'
              ? FansivibeColors.success
              : FansivibeColors.error,
        ),
        const SizedBox(height: 12),
        Text(
          status == 'completed' ? 'Scan observations ready' : 'Analysis failed',
          style: Theme.of(context).textTheme.titleLarge,
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 8),
        Text(
          status == 'completed'
              ? 'Review the visible pieces before adding your preferences.'
              : 'We were unable to analyze your outfit. Please try again.',
          style: Theme.of(context).textTheme.bodyMedium?.copyWith(
            color: FansivibeColors.textSecondary,
          ),
          textAlign: TextAlign.center,
        ),
      ],
    );
  }
}
