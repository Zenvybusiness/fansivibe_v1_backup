import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_builder_mock_data.dart'
    hide OutfitComponent, OutfitRecommendation;
import 'package:fansivibe/features/outfit_builder/outfit_builder.dart';
import 'package:fansivibe/features/outfit_builder/presentation/widgets/outfit_builder_widgets.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

/// Step 2 of the builder flow: derives outfits from the step-1
/// preferences via the M13 backend (`POST /v1/outfits/compose` /
/// `POST /v1/outfits/generate`).
///
/// The three-stage stepper reflects the actual single-request lifecycle
/// honestly: while the request is in flight, no stage is marked complete;
/// once the backend responds with outfits, all stages resolve and the screen
/// forwards to [RouteNames.outfitRecommendation].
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

  /// M11 P4: maps the verbatim backend empty reason to truthful copy.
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

  @override
  Widget build(BuildContext context) {
    if (_account != AuthSession.authVersion.value) {
      return const Scaffold(
        body: Center(child: Text('Session changed. Return to Wardrobe.')),
      );
    }

    return Scaffold(
      backgroundColor: FansivibeColors.surface,
      appBar: buildOutfitAtelierAppBar(context),
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final horizontalPadding = maxWidth > 600 ? 48.0 : 20.0;
            final contentMaxWidth = maxWidth > 600 ? 460.0 : double.infinity;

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
                          return _buildLoading(context, isComplete: false);
                        }
                        final result = snapshot.data;
                        if (result != null && result.available) {
                          _forward(result.outfit!);
                          return _buildLoading(context, isComplete: true);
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

  Widget _buildLoading(BuildContext context, {required bool isComplete}) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: 16),
        Text(
          'Finding your best combinations',
          style: FansivibeTypography.headlineMediumWithFamily.copyWith(
            fontSize: 28,
            fontWeight: FontWeight.w600,
            color: FansivibeColors.onSurface,
            height: 1.18,
          ),
        ),
        const SizedBox(height: 8),
        Text(
          'Checking colour, occasion and wardrobe compatibility.',
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            fontSize: 14,
            color: FansivibeColors.secondary,
          ),
        ),
        const SizedBox(height: 30),
        Center(
          child: Container(
            width: 248,
            height: 248,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: FansivibeColors.surfaceContainerLow,
              border: Border.all(
                color: FansivibeColors.outlineVariant.withValues(alpha: 0.65),
              ),
            ),
            child: Stack(
              alignment: Alignment.center,
              children: [
                if (!isComplete)
                  SizedBox(
                    width: 224,
                    height: 224,
                    child: CircularProgressIndicator(
                      strokeWidth: 2.5,
                      valueColor: AlwaysStoppedAnimation<Color>(
                        FansivibeColors.primary.withValues(alpha: 0.45),
                      ),
                    ),
                  ),
                Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        _garmentBadge(Icons.checkroom_outlined, size: 54),
                        const SizedBox(width: 12),
                        _garmentBadge(Icons.dry_cleaning_outlined, size: 46),
                      ],
                    ),
                    const SizedBox(height: 12),
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        _garmentBadge(Icons.style_outlined, size: 42),
                        const SizedBox(width: 12),
                        _garmentBadge(Icons.hiking_outlined, size: 42),
                      ],
                    ),
                    const SizedBox(height: 12),
                    Text(
                      isComplete
                          ? 'Looks ready'
                          : '${_labelForId(BuilderOption.occasionOptions, widget.occasion)} · ${_labelForId(BuilderOption.moodOptions, widget.mood)}',
                      style: FansivibeTypography.labelSmallWithFamily.copyWith(
                        color: FansivibeColors.primary,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 32),
        _buildThreeStageStepper(isComplete: isComplete),
        const SizedBox(height: 28),
        _buildWardrobeInfoCard(),
        const SizedBox(height: 28),
      ],
    );
  }

  Widget _garmentBadge(IconData icon, {required double size}) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLowest,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: FansivibeColors.outlineVariant.withValues(alpha: 0.8),
        ),
      ),
      child: Icon(icon, color: FansivibeColors.primary, size: size * 0.5),
    );
  }

  Widget _buildThreeStageStepper({required bool isComplete}) {
    const stages = [
      'Analyzing\nwardrobe',
      'Matching &\ncombining',
      'Preparing\nlooks',
    ];
    return SizedBox(
      width: double.infinity,
      child: Stack(
        alignment: Alignment.topCenter,
        children: [
          Positioned(
            top: 12,
            left: 52,
            right: 52,
            child: Container(
              height: 2,
              color: isComplete
                  ? FansivibeColors.primary
                  : FansivibeColors.outlineVariant.withValues(alpha: 0.7),
            ),
          ),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              for (var i = 0; i < stages.length; i++)
                Expanded(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      _StageNode(
                        completed: isComplete,
                        active: !isComplete && i == 0,
                      ),
                      const SizedBox(height: 8),
                      Text(
                        stages[i],
                        textAlign: TextAlign.center,
                        style: FansivibeTypography.labelSmallWithFamily.copyWith(
                          fontSize: 12,
                          fontWeight: (isComplete || i == 0)
                              ? FontWeight.w600
                              : FontWeight.w400,
                          color: (isComplete || i == 0)
                              ? FansivibeColors.onSurface
                              : FansivibeColors.secondary,
                          height: 1.25,
                        ),
                      ),
                    ],
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildWardrobeInfoCard() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      decoration: BoxDecoration(
        color: FansivibeColors.sand.withValues(alpha: 0.72),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: FansivibeColors.outlineVariant.withValues(alpha: 0.75),
        ),
      ),
      child: Row(
        children: [
          Container(
            width: 38,
            height: 38,
            decoration: BoxDecoration(
              color: FansivibeColors.primaryContainer,
              borderRadius: BorderRadius.circular(10),
            ),
            child: const Icon(
              Icons.checkroom_outlined,
              color: FansivibeColors.primary,
              size: 20,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Using your wardrobe',
                  style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: FansivibeColors.onSurface,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  'Only your saved clothes are considered.',
                  style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                    fontSize: 12.5,
                    color: FansivibeColors.secondary,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildEmpty(BuildContext context, String? emptyReason) {
    return Column(
      children: [
        const SizedBox(height: 40),
        const Icon(
          Icons.checkroom_outlined,
          size: 64,
          color: FansivibeColors.secondary,
        ),
        const SizedBox(height: 24),
        Text(
          'No matching outfit',
          style: FansivibeTypography.headlineMediumWithFamily.copyWith(
            fontWeight: FontWeight.w600,
            color: FansivibeColors.onSurface,
          ),
        ),
        const SizedBox(height: 8),
        Text(
          emptyMessageFor(emptyReason),
          textAlign: TextAlign.center,
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            color: FansivibeColors.secondary,
            height: 1.5,
          ),
        ),
        const SizedBox(height: 24),
        _buildSelectionSummary(context),
        const SizedBox(height: 24),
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
    return Column(
      children: [
        const SizedBox(height: 40),
        const Icon(
          Icons.error_outline_rounded,
          size: 64,
          color: FansivibeColors.secondary,
        ),
        const SizedBox(height: 24),
        Text(
          'Couldn\'t build your outfit',
          style: FansivibeTypography.headlineMediumWithFamily.copyWith(
            fontWeight: FontWeight.w600,
            color: FansivibeColors.onSurface,
          ),
        ),
        const SizedBox(height: 8),
        Text(
          _failureMessage(failure),
          textAlign: TextAlign.center,
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            color: FansivibeColors.secondary,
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
                  color: FansivibeColors.primary,
                ),
                const SizedBox(width: 6),
                Flexible(
                  child: Text(
                    'Styling for: $eventTitle',
                    style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                      color: FansivibeColors.onSurface,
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
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: FansivibeColors.surfaceContainerLow,
            borderRadius: FansivibeRadius.baseBorder,
          ),
          child: Wrap(
            spacing: 16,
            runSpacing: 10,
            alignment: WrapAlignment.center,
            children: [
              _summaryItem(
                _labelForId(BuilderOption.occasionOptions, widget.occasion),
                Icons.calendar_today_outlined,
              ),
              _summaryItem(
                _labelForId(BuilderOption.moodOptions, widget.mood),
                Icons.auto_awesome_outlined,
              ),
              _summaryItem(
                _labelForId(BuilderOption.fitOptions, widget.fit),
                Icons.tune_rounded,
              ),
              _summaryItem(
                _labelForId(
                  BuilderOption.colorPaletteOptions,
                  widget.colorPalette,
                ),
                Icons.palette_outlined,
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _summaryItem(String label, IconData icon) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 15, color: FansivibeColors.primary),
        const SizedBox(width: 5),
        Text(
          label,
          style: FansivibeTypography.labelSmallWithFamily.copyWith(
            color: FansivibeColors.onSurface,
            fontWeight: FontWeight.w500,
          ),
        ),
      ],
    );
  }

  String _labelForId(List<BuilderOption> options, String id) {
    for (final option in options) {
      if (option.id == id) return option.label;
    }
    return id;
  }
}

class _StageNode extends StatelessWidget {
  const _StageNode({required this.completed, required this.active});

  final bool completed;
  final bool active;

  @override
  Widget build(BuildContext context) {
    if (completed) {
      return Container(
        width: 26,
        height: 26,
        decoration: const BoxDecoration(
          color: FansivibeColors.primary,
          shape: BoxShape.circle,
        ),
        child: const Icon(
          Icons.check_rounded,
          size: 16,
          color: FansivibeColors.onPrimary,
        ),
      );
    }
    if (active) {
      return Container(
        width: 26,
        height: 26,
        decoration: BoxDecoration(
          color: FansivibeColors.surfaceContainerLowest,
          shape: BoxShape.circle,
          border: Border.all(color: FansivibeColors.primary, width: 3),
        ),
      );
    }
    return Container(
      width: 26,
      height: 26,
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLowest,
        shape: BoxShape.circle,
        border: Border.all(color: FansivibeColors.outlineVariant, width: 2),
      ),
    );
  }
}
