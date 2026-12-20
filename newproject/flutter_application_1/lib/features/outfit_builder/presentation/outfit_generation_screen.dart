import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_builder_mock_data.dart'
    hide OutfitComponent, OutfitRecommendation;
import 'package:fansivibe/features/outfit_builder/outfit_builder.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// Step 2 of the builder flow: derives one outfit from the step-1
/// preferences via the M13 backend (#41 `POST /v1/outfits/generate`).
///
/// The stage list below is static process copy (what the derivation
/// does), never timed fake progress: a single request runs on entry and
/// the screen forwards on its response. 200 auto-forwards the verbatim
/// recommendation (plus the request prefs for regenerate) to the
/// recommendation surface; 204 renders an honest empty state; any
/// failure renders an error with retry. Nothing here fabricates an
/// outfit, and no wardrobe/event fetch happens in this layer — the
/// backend owns all data.
class OutfitGenerationScreen extends StatefulWidget {
  const OutfitGenerationScreen({
    required this.occasion,
    required this.mood,
    required this.fit,
    required this.colorPalette,
    this.query,
    this.weatherContext,
    this.eventId,
    this.eventTitle,
    this.preferredItemId,
    this.outfitRepository,
    super.key,
  });

  final String occasion;
  final String mood;
  final String fit;
  final String colorPalette;
  final String? query;
  final String? weatherContext;

  /// Optional event context from the event flow (display only — the
  /// backend derive call stays prefs-only until it accepts an event).
  final String? eventId;
  final String? eventTitle;

  /// C-04 handoff: saved wardrobe UUID sent as the single C-03
  /// preferred item. Null/empty ≡ baseline (omitted from the wire).
  final String? preferredItemId;

  /// Backend outfit source. Defaults to the live repository; tests
  /// inject a fake.
  final OutfitBuilderRepository? outfitRepository;

  @override
  State<OutfitGenerationScreen> createState() => _OutfitGenerationScreenState();
}

class _OutfitGenerationScreenState extends State<OutfitGenerationScreen> {
  late final OutfitBuilderRepository _repository;
  final int _account = AuthSession.authVersion.value;
  Future<OutfitResult>? _generationFuture;
  bool _forwarded = false;

  @override
  void initState() {
    super.initState();
    AuthSession.authVersion.addListener(_onAccountChanged);
    _repository = widget.outfitRepository ?? OutfitBuilderRepositoryImpl();
    // Phase 2 guests never derive: POST /v1/outfits/generate 401s
    // without a session. The build below renders the sign-in prompt
    // instead, so no request fires and nothing forwards.
    if (isGuestUser) return;
    _generate();
  }

  void _onAccountChanged() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAccountChanged);
    super.dispose();
  }

  void _generate() {
    if (isGuestUser) return;
    final preferredItemId = widget.preferredItemId;
    setState(() {
      _forwarded = false;
      _generationFuture = _fetchOutfits(preferredItemId);
    });
  }

  Future<OutfitResult> _fetchOutfits(String? preferredItemId) async {
    final account = AuthSession.authVersion.value;
    final compResult = preferredItemId != null && preferredItemId.isNotEmpty
        ? _repository is OutfitBuilderRepositoryImpl
              ? await _repository.composeAnchored(
                  requiredItemIds: [preferredItemId],
                  occasion: widget.occasion,
                  mood: widget.mood,
                  fit: widget.fit,
                  colorPalette: widget.colorPalette,
                  query: widget.query,
                  weatherContext: widget.weatherContext,
                )
              : const OutfitCompositionResult.failure(OutfitFailure.unknown)
        : await _repository.composeOutfits(
            occasion: widget.occasion,
            mood: widget.mood,
            fit: widget.fit,
            colorPalette: widget.colorPalette,
            query: widget.query,
            preferredItemIds: preferredItemId == null || preferredItemId.isEmpty
                ? null
                : [preferredItemId],
            weatherContext: widget.weatherContext,
          );

    if (!mounted || account != AuthSession.authVersion.value) {
      return const OutfitResult.failure(OutfitFailure.unauthorized);
    }
    if (compResult.available &&
        compResult.composition != null &&
        compResult.composition!.candidates.isNotEmpty) {
      if (preferredItemId != null &&
          preferredItemId.isNotEmpty &&
          compResult.composition!.candidates.any(
            (candidate) => !candidate.components.any(
              (piece) => piece.id == preferredItemId,
            ),
          )) {
        return const OutfitResult.failure(OutfitFailure.invalidInput);
      }
      _forwardComposition(compResult.composition!);
      return OutfitResult.available(
        compResult.composition!.candidates.first.toRecommendation(),
      );
    }
    if (compResult.noneAvailable) {
      return OutfitResult.noneAvailable(emptyReason: compResult.emptyReason);
    }
    if (compResult.failure != null) {
      return OutfitResult.failure(compResult.failure!);
    }
    // The legacy single endpoint cannot guarantee a mandatory anchor.
    if (preferredItemId != null && preferredItemId.isNotEmpty) {
      return const OutfitResult.failure(OutfitFailure.unknown);
    }
    // Fallback to single generateOutfit for test doubles that only stub generateOutfit
    final singleResult = await _repository.generateOutfit(
      occasion: widget.occasion,
      mood: widget.mood,
      fit: widget.fit,
      colorPalette: widget.colorPalette,
      preferredItemIds: preferredItemId == null || preferredItemId.isEmpty
          ? null
          : [preferredItemId],
    );
    if (singleResult.available && singleResult.outfit != null) {
      _forward(singleResult.outfit!);
    }
    return singleResult;
  }

  void _forwardComposition(OutfitCompositionResponse composition) {
    if (_forwarded || !mounted || _account != AuthSession.authVersion.value) {
      return;
    }
    _forwarded = true;
    final preferredItemId = widget.preferredItemId;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || _account != AuthSession.authVersion.value) return;
      context.replaceNamed(
        RouteNames.outfitRecommendation,
        extra: <String, dynamic>{
          'recommendation': composition.candidates.first.snapshot,
          'candidates': composition.candidates.map((c) => c.snapshot).toList(),
          'request': <String, dynamic>{
            'occasion': widget.occasion,
            'mood': widget.mood,
            'fit': widget.fit,
            'colorPalette': widget.colorPalette,
            if (widget.weatherContext != null)
              'weatherContext': widget.weatherContext,
            if (widget.query != null && widget.query!.isNotEmpty)
              'query': widget.query,
            if (preferredItemId != null && preferredItemId.isNotEmpty)
              'requiredItemIds': [preferredItemId],
          },
        },
      );
    });
  }

  void _forward(OutfitRecommendation outfit) {
    if (_forwarded || !mounted || _account != AuthSession.authVersion.value) {
      return;
    }
    _forwarded = true;
    final preferredItemId = widget.preferredItemId;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || _account != AuthSession.authVersion.value) return;
      context.replaceNamed(
        RouteNames.outfitRecommendation,
        extra: <String, dynamic>{
          'recommendation': outfit.snapshot,
          'request': <String, dynamic>{
            'occasion': widget.occasion,
            'mood': widget.mood,
            'fit': widget.fit,
            'colorPalette': widget.colorPalette,
            if (widget.weatherContext != null)
              'weatherContext': widget.weatherContext,
            if (widget.query != null && widget.query!.isNotEmpty)
              'query': widget.query,
            if (preferredItemId != null && preferredItemId.isNotEmpty)
              'requiredItemIds': [preferredItemId],
          },
        },
      );
    });
  }

  String _failureMessage(OutfitFailure? failure) {
    switch (failure) {
      case OutfitFailure.unauthorized:
        return 'Please sign in again to build an outfit.';
      case OutfitFailure.invalidInput:
        return 'Those preferences look invalid. Please go back and reselect.';
      case OutfitFailure.rateLimited:
        return 'Too many requests. Please wait and try again.';
      case OutfitFailure.serviceUnavailable:
        return 'Style service unavailable. Please try again.';
      case OutfitFailure.networkError:
        return 'Please check your connection and try again.';
      default:
        return 'Something went wrong. Please try again.';
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_account != AuthSession.authVersion.value) {
      return const Scaffold(
        body: Center(child: Text('Session changed. Return to Wardrobe.')),
      );
    }
    final theme = Theme.of(context);

    return Scaffold(
      backgroundColor: theme.scaffoldBackgroundColor,
      appBar: AppBar(
        title: const Text('Building Outfit'),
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
                    child: FutureBuilder<OutfitResult>(
                      future: _generationFuture,
                      builder: (context, snapshot) {
                        // Phase 2 guests: honest sign-in prompt — the
                        // derive call above never fired, so there is
                        // nothing to forward and no 401 to explain.
                        if (isGuestUser) {
                          return const Padding(
                            padding: EdgeInsets.only(top: 40),
                            child: GuestSignInCard(
                              title: 'Build Outfit',
                              message:
                                  'Outfit generation lives in your account. Sign in to build looks from your preferences — browsing stays free.',
                            ),
                          );
                        }
                        if (snapshot.connectionState ==
                            ConnectionState.waiting) {
                          return _buildLoading(context);
                        }
                        final result = snapshot.data;
                        if (result != null && result.available) {
                          _forward(result.outfit!);
                          return _buildForwarding(context);
                        }
                        if (result != null && result.noneAvailable) {
                          return _buildEmpty(context, result.emptyReason);
                        }
                        return _buildError(context, result?.failure);
                      },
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

  Widget _buildLoading(BuildContext context) {
    return Column(
      children: [
        const SizedBox(height: 40),

        // Visual indicator
        Container(
          width: 160,
          height: 160,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: FansivibeColors.surface,
            border: Border.all(
              color: FansivibeColors.accentGold.withValues(alpha: 0.3),
            ),
          ),
          child: const Center(
            child: SizedBox(
              width: 48,
              height: 48,
              child: CircularProgressIndicator(
                strokeWidth: 4,
                valueColor: AlwaysStoppedAnimation<Color>(
                  FansivibeColors.accentGold,
                ),
              ),
            ),
          ),
        ),

        const SizedBox(height: 40),

        // Selection summary
        _buildSelectionSummary(context),

        const SizedBox(height: 28),

        // Processing stages (static process copy — no timed fake progress)
        ...GenerationStage.mockStages.map(
          (stage) => _buildStageIndicator(stage: stage),
        ),

        const SizedBox(height: 32),
      ],
    );
  }

  Widget _buildForwarding(BuildContext context) {
    return Column(
      children: [
        const SizedBox(height: 40),
        Container(
          width: 160,
          height: 160,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: FansivibeColors.surface,
            border: Border.all(
              color: FansivibeColors.success.withValues(alpha: 0.3),
            ),
          ),
          child: const Center(
            child: Icon(
              Icons.check_circle_rounded,
              size: 64,
              color: FansivibeColors.success,
            ),
          ),
        ),
        const SizedBox(height: 24),
        Text(
          'Generation Complete',
          style: Theme.of(context).textTheme.headlineMedium?.copyWith(
            fontWeight: FontWeight.w600,
            color: FansivibeColors.textPrimary,
          ),
        ),
        const SizedBox(height: 32),
      ],
    );
  }

  /// M11 P4: maps the verbatim backend empty reason to truthful copy.
  /// Unknown/null codes fall back to the existing generic state — never
  /// a more specific message than the backend reason supports.
  static String emptyMessageFor(String? reason) {
    switch (reason) {
      case OutfitEmptyReason.emptyWardrobe:
        return 'Add some wardrobe items to build an outfit.';
      case OutfitEmptyReason.missingRequiredCategory:
        return 'Add the missing clothing category to build an outfit.';
      case OutfitEmptyReason.noLegalCandidate:
        return 'No compatible outfit is available from your wardrobe right now.';
      default:
        return 'Your wardrobe doesn\'t have the pieces for this combination yet. '
            'Add wardrobe items to unlock outfit generation.';
    }
  }

  Widget _buildEmpty(BuildContext context, String? emptyReason) {
    final theme = Theme.of(context);
    return Column(
      children: [
        const SizedBox(height: 40),
        const Icon(
          Icons.checkroom_outlined,
          size: 64,
          color: FansivibeColors.textSecondary,
        ),
        const SizedBox(height: 24),
        Text(
          'No matching outfit',
          style: theme.textTheme.headlineMedium?.copyWith(
            fontWeight: FontWeight.w600,
            color: FansivibeColors.textPrimary,
          ),
        ),
        const SizedBox(height: 8),
        Text(
          emptyMessageFor(emptyReason),
          textAlign: TextAlign.center,
          style: theme.textTheme.bodyMedium?.copyWith(
            color: FansivibeColors.textSecondary,
            height: 1.5,
          ),
        ),
        const SizedBox(height: 24),
        _buildSelectionSummary(context),
        const SizedBox(height: 24),
        // Honest empty state: 204 means the wardrobe has no legal
        // candidate for these prefs. Retrying the identical request is
        // offered alongside actions that actually change the outcome.
        FansiButton.primary(
          label: 'Add wardrobe items',
          icon: Icons.checkroom_rounded,
          onPressed: () => context.goNamed(RouteNames.wardrobe),
        ),
        const SizedBox(height: 12),
        FansiButton.secondary(
          label: 'Change preferences',
          icon: Icons.tune_rounded,
          onPressed: () => context.pop(),
        ),
        const SizedBox(height: 12),
        FansiButton.tertiary(label: 'Try Again', onPressed: _generate),
        const SizedBox(height: 32),
      ],
    );
  }

  Widget _buildError(BuildContext context, OutfitFailure? failure) {
    final theme = Theme.of(context);
    return Column(
      children: [
        const SizedBox(height: 40),
        const Icon(
          Icons.error_outline_rounded,
          size: 64,
          color: FansivibeColors.textSecondary,
        ),
        const SizedBox(height: 24),
        Text(
          'Couldn\'t build your outfit',
          style: theme.textTheme.headlineMedium?.copyWith(
            fontWeight: FontWeight.w600,
            color: FansivibeColors.textPrimary,
          ),
        ),
        const SizedBox(height: 8),
        Text(
          _failureMessage(failure),
          textAlign: TextAlign.center,
          style: theme.textTheme.bodyMedium?.copyWith(
            color: FansivibeColors.textSecondary,
            height: 1.5,
          ),
        ),
        const SizedBox(height: 24),
        FansiButton.secondary(
          label: 'Try Again',
          icon: Icons.refresh_rounded,
          onPressed: _generate,
        ),
        const SizedBox(height: 32),
      ],
    );
  }

  Widget _buildSelectionSummary(BuildContext context) {
    final theme = Theme.of(context);
    final eventTitle = widget.eventTitle;

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        if (eventTitle != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(
                  Icons.event_outlined,
                  size: 16,
                  color: FansivibeColors.accentGold,
                ),
                const SizedBox(width: 6),
                Flexible(
                  child: Text(
                    'Styling for: $eventTitle',
                    style: theme.textTheme.bodyMedium?.copyWith(
                      color: FansivibeColors.textPrimary,
                      fontWeight: FontWeight.w600,
                    ),
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ],
            ),
          ),
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: FansivibeColors.surfaceContainerLow,
            borderRadius: FansivibeRadius.baseBorder,
          ),
          child: Column(
            children: [
              Text(
                'Your Preferences',
                style: theme.textTheme.bodyMedium?.copyWith(
                  color: FansivibeColors.textSecondary,
                  fontWeight: FontWeight.w500,
                ),
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 16,
                runSpacing: 12,
                alignment: WrapAlignment.center,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  _buildPreferenceChip(
                    context,
                    _labelForId(BuilderOption.occasionOptions, widget.occasion),
                    Icons.event_outlined,
                  ),
                  _buildPreferenceChip(
                    context,
                    _labelForId(BuilderOption.moodOptions, widget.mood),
                    Icons.explore_outlined,
                  ),
                  _buildPreferenceChip(
                    context,
                    _labelForId(BuilderOption.fitOptions, widget.fit),
                    Icons.tune_rounded,
                  ),
                  _buildPreferenceChip(
                    context,
                    _labelForId(
                      BuilderOption.colorPaletteOptions,
                      widget.colorPalette,
                    ),
                    Icons.palette_outlined,
                  ),
                ],
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildPreferenceChip(
    BuildContext context,
    String label,
    IconData icon,
  ) {
    final theme = Theme.of(context);

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 18, color: FansivibeColors.accentGold),
        const SizedBox(height: 4),
        Text(
          label,
          style: theme.textTheme.bodySmall?.copyWith(
            color: FansivibeColors.textPrimary,
            fontSize: 11,
            fontWeight: FontWeight.w500,
          ),
        ),
      ],
    );
  }

  Widget _buildStageIndicator({required GenerationStage stage}) {
    final theme = Theme.of(context);

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        children: [
          Icon(
            Icons.radio_button_unchecked_rounded,
            size: 22,
            color: FansivibeColors.textSecondary.withValues(alpha: 0.3),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Text(
              stage.label,
              style: theme.textTheme.bodyLarge?.copyWith(
                color: FansivibeColors.textSecondary.withValues(alpha: 0.4),
              ),
              overflow: TextOverflow.ellipsis,
            ),
          ),
        ],
      ),
    );
  }

  String _labelForId(List<BuilderOption> options, String id) {
    // Prefs always come from the step-1 picker ids; unknown ids fall back
    // to the raw id instead of crashing the flow.
    for (final option in options) {
      if (option.id == id) return option.label;
    }
    return id;
  }
}
