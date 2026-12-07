import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/grooming/data/grooming_guidance_models.dart';
import 'package:fansivibe/features/grooming/data/grooming_mock_data.dart';
import 'package:fansivibe/features/grooming/data/grooming_service.dart';
import 'package:fansivibe/features/grooming/presentation/widgets/grooming_widgets.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

class GroomingProcessingScreen extends StatefulWidget {
  const GroomingProcessingScreen({
    required this.faceShape,
    required this.beardStyle,
    required this.beardDensity,
    required this.beardColor,
    this.journey = 'beard',
    this.service,
    this.guidanceRequest,
    this.isolatedGuidanceService,
    super.key,
  });

  final String journey;
  final String faceShape;
  final String beardStyle;
  final String beardDensity;
  final String beardColor;

  /// Injectable for tests; when null the service automatically attaches
  /// [LearningService.instance] so the analysis uses the user's stored face
  /// profile instead of falling back to the offline mock result.
  final GroomingService? service;
  final GroomingGuidanceRequest? guidanceRequest;
  final GroomingService Function()? isolatedGuidanceService;

  @override
  State<GroomingProcessingScreen> createState() =>
      _GroomingProcessingScreenState();
}

class _GroomingProcessingScreenState extends State<GroomingProcessingScreen> {
  late final GroomingService _service;
  bool _transferredGuidance = false;
  bool get _isGuidance =>
      widget.guidanceRequest != null && widget.isolatedGuidanceService != null;

  @override
  void initState() {
    super.initState();
    final provided = _isGuidance
        ? widget.isolatedGuidanceService!()
        : widget.service;
    if (provided != null) {
      _service = provided;
    } else {
      _service = GroomingService()..attachLearning(LearningService.instance);
    }
    if (_isGuidance) {
      _runGuidance();
      return;
    }
    if (widget.faceShape.isEmpty &&
        widget.beardStyle.isEmpty &&
        widget.beardDensity.isEmpty &&
        widget.beardColor.isEmpty) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text(
              'Please select your grooming preferences to continue.',
            ),
            behavior: SnackBarBehavior.floating,
          ),
        );
        _leaveProcessing(context);
      });
      return;
    }
    // Guests run the synchronous ephemeral analysis (D-01) over the
    // request profile from the input screen. Signed-in users run the
    // account analysis against their manual inputs and stored face profile
    // via the live backend run — never a dead end, never a mock result.
    // Without a session there is no account analysis to run, so the screen
    // reports that honestly instead of firing an unauthenticated request.
    if (isGuestUser) {
      _runEphemeral();
    } else if (AuthSession.isAuthenticated) {
      _runAuthenticated();
    } else {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Sign in to run grooming analysis.'),
            behavior: SnackBarBehavior.floating,
          ),
        );
        _leaveProcessing(context);
      });
    }
  }

  /// Authenticated pass: live backend analysis over manual inputs and stored
  /// face profile, then result navigation. Failures surface honestly and
  /// return to the input screen — never a fake result.
  Future<void> _runAuthenticated() async {
    final result = await _service.runAnalysis(
      faceShape: widget.faceShape,
      beardStyle: widget.beardStyle,
      beardDensity: widget.beardDensity,
      beardColor: widget.beardColor,
      journey: widget.journey,
    );
    if (!mounted) return;
    if (_service.analysisError != null || _service.isMockResult) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            _service.analysisError ??
                'Grooming analysis failed. Please try again.',
          ),
          behavior: SnackBarBehavior.floating,
        ),
      );
      _leaveProcessing(context);
      return;
    }
    context.replaceNamed(RouteNames.groomingResult, extra: result);
  }

  /// Retries the analysis preserving the original request context.
  Future<void> retry() async {
    if (_isGuidance) {
      await _runGuidance();
      return;
    }
    if (isGuestUser) {
      await _runEphemeral();
    } else if (AuthSession.isAuthenticated) {
      await _runAuthenticated();
    }
  }

  /// Leaves the processing screen for the grooming input. Pops when this
  /// screen was pushed; a deep link with nothing below goes to the input
  /// instead of popping the last page off the stack. Router-free contexts
  /// (e.g. bare widget tests) simply stay put.
  void _leaveProcessing(BuildContext context) {
    final navigator = Navigator.of(context);
    if (navigator.canPop()) {
      navigator.pop();
      return;
    }
    GoRouter.maybeOf(context)?.goNamed(RouteNames.grooming);
  }

  /// Guest ephemeral pass (D-01): synchronous analysis, stash for later
  /// Save replay, then result navigation. Failures surface honestly and
  /// return to the input screen — never a fake result, never sign-in.
  Future<void> _runEphemeral() async {
    final result = await _service.runEphemeralAnalysis(
      faceShape: widget.faceShape,
      beardStyle: widget.beardStyle,
      beardDensity: widget.beardDensity,
      beardColor: widget.beardColor,
    );
    if (!mounted) return;
    if (_service.analysisError != null || _service.isMockResult) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            _service.analysisError ??
                'Grooming analysis failed. Please try again.',
          ),
          behavior: SnackBarBehavior.floating,
        ),
      );
      _leaveProcessing(context);
      return;
    }
    final snapshot = _service.lastEphemeralSnapshot;
    if (snapshot != null) {
      stashPendingEphemeralResult(
        feature: EphemeralFeature.grooming,
        snapshot: snapshot,
      );
    }
    context.replaceNamed(RouteNames.groomingResult, extra: result);
  }

  Future<void> _runGuidance() async {
    if (_service.guidanceBusy || _transferredGuidance) return;
    await _service.evaluateGuidance(widget.guidanceRequest!);
    if (!mounted || _service.guidance == null) return;
    _transferredGuidance = true;
    context.replaceNamed(RouteNames.groomingResult, extra: _service);
  }

  @override
  void dispose() {
    if (!_transferredGuidance) _service.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_isGuidance) {
      return ListenableBuilder(
        listenable: _service,
        builder: (context, _) => _buildProcessing(context, typed: true),
      );
    }
    return _buildProcessing(context);
  }

  Widget _buildProcessing(BuildContext context, {bool typed = false}) {
    final theme = Theme.of(context);
    final isProcessing = typed ? _service.guidanceBusy : _service.isProcessing;

    return Scaffold(
      backgroundColor: theme.scaffoldBackgroundColor,
      appBar: AppBar(
        title: isProcessing
            ? const Text('Analyzing Features')
            : Text(typed ? 'Grooming Assessment' : 'Analysis Complete'),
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
                        const SizedBox(height: 40),

                        Container(
                          width: 160,
                          height: 160,
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            color: FansivibeColors.surface,
                            border: Border.all(
                              color: isProcessing
                                  ? FansivibeColors.accentGold.withValues(
                                      alpha: 0.3,
                                    )
                                  : FansivibeColors.success.withValues(
                                      alpha: 0.3,
                                    ),
                            ),
                          ),
                          child: isProcessing
                              ? const Center(
                                  child: CircularProgressIndicator(
                                    strokeWidth: 4,
                                    valueColor: AlwaysStoppedAnimation<Color>(
                                      FansivibeColors.accentGold,
                                    ),
                                  ),
                                )
                              : Center(
                                  child: Icon(
                                    typed
                                        ? Icons.error_outline
                                        : Icons.check_circle_rounded,
                                    size: 64,
                                    color: typed
                                        ? FansivibeColors.error
                                        : FansivibeColors.success,
                                  ),
                                ),
                        ),

                        const SizedBox(height: 40),

                        if (typed) ...[
                          if (isProcessing)
                            Semantics(
                              liveRegion: true,
                              child: const Text('Checking grooming guidance'),
                            )
                          else ...[
                            const Text(
                              'Grooming guidance could not be loaded.',
                            ),
                            const SizedBox(height: 16),
                            FansiButton.primary(
                              label: 'Try Again',
                              onPressed: retry,
                            ),
                          ],
                        ] else ...[
                          // Static stage list: no per-stage progress source
                          // exists, so stages render as pending with the first
                          // active — never pre-marked complete.
                          ...GroomingProcessingStage.mockStages
                              .asMap()
                              .entries
                              .map((entry) {
                                final index = entry.key;
                                final stage = entry.value;
                                return GroomingStageIndicator(
                                  stage: stage,
                                  isActive: index == 0,
                                  isComplete: false,
                                );
                              }),

                          const SizedBox(height: 40),

                          if (isProcessing)
                            FansiButton.primary(
                              label: 'View Results',
                              icon: Icons.check_circle_outline,
                              onPressed: () {},
                            )
                          else
                            FansiButton.primary(
                              label: 'View Results',
                              icon: Icons.check_circle_outline,
                              onPressed: () {},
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
}
