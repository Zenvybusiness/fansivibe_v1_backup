import 'package:fansivibe/features/wardrobe/domain/wardrobe_styling_context.dart';
import 'package:flutter/material.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_widgets.dart';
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
    this.onboardingJourneyId,
    this.preferredItemId,
    this.stylingContext = const WardrobeStylingContext(),
    this.outfitRepository,
    this.wardrobeRepository,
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
  final String? onboardingJourneyId;

  /// C-04 handoff: saved wardrobe UUID sent as the single C-03
  /// preferred item. Null/empty ≡ baseline (omitted from the wire).
  final String? preferredItemId;
  final WardrobeStylingContext stylingContext;

  List<String> get requiredIds => WardrobeStylingContext.fromRouteExtra({
    ...stylingContext.toRouteExtra(),
    if (preferredItemId != null) 'preferredItemId': preferredItemId!,
  }).requiredItemIds;

  /// Backend outfit source. Defaults to the live repository; tests
  /// inject a fake.
  final OutfitBuilderRepository? outfitRepository;

  final WardrobeRepository? wardrobeRepository;

  /// Public forwarder for backend empty-reason copy (M11 P4 / CT03).
  static String emptyMessageFor(String? reason) =>
      _OutfitGenerationScreenState.emptyMessageFor(reason);

  @override
  State<OutfitGenerationScreen> createState() => _OutfitGenerationScreenState();
}

class _OutfitGenerationScreenState extends State<OutfitGenerationScreen> {
  late final OutfitBuilderRepository _repository;
  final int _account = AuthSession.authVersion.value;
  Future<OutfitResult>? _generationFuture;
  bool _forwarded = false;
  bool _wardrobeFailed = false;
  List<WardrobeItemData> _garments = [];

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
    _wardrobeFailed = false;
    _garments = [];
    setState(() {
      _forwarded = false;
      _generationFuture = _fetchOutfits();
    });
  }

  Future<OutfitResult> _fetchOutfits() async {
    final requiredIds = widget.requiredIds;
    final account = AuthSession.authVersion.value;
    // Injected outfit repositories may be used in isolated widget tests.
    // The live flow always loads the signed-in account's wardrobe.
    if (widget.wardrobeRepository != null || widget.outfitRepository == null) {
      final wardrobe = widget.wardrobeRepository ?? WardrobeRepositoryImpl();
      try {
        final items = await wardrobe.listItems(pageSize: 100);
        final anchors = <WardrobeItemData>[];
        for (final id in requiredIds) {
          if (!mounted || account != AuthSession.authVersion.value) {
            return const OutfitResult.failure(OutfitFailure.unauthorized);
          }
          WardrobeItemData? item;
          try {
            item =
                items.where((entry) => entry.id == id).firstOrNull ??
                await wardrobe.getItem(itemId: id);
          } catch (_) {
            item = null;
          }
          if (item == null || item.id != id) {
            return const OutfitResult.failure(OutfitFailure.invalidInput);
          }
          anchors.add(item);
        }
        if (anchors.map((item) => item.category).toSet().length !=
                anchors.length ||
            anchors.length > 5) {
          return const OutfitResult.failure(OutfitFailure.invalidInput);
        }
        if (!mounted || account != AuthSession.authVersion.value) {
          return const OutfitResult.failure(OutfitFailure.unauthorized);
        }
        setState(() {
          _garments = [
            ...anchors,
            ...items.where((item) => !requiredIds.contains(item.id)),
          ];
        });
      } catch (error) {
        debugPrint('Outfit wardrobe load failed (${error.runtimeType}).');
        if (mounted && account == AuthSession.authVersion.value) {
          setState(() => _wardrobeFailed = true);
        }
        return const OutfitResult.failure(OutfitFailure.networkError);
      }
    }
    final compResult = requiredIds.isNotEmpty
        ? _repository is OutfitBuilderRepositoryImpl
              ? await _repository.composeAnchored(
                  requiredItemIds: requiredIds,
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
            preferredItemIds: null,
            weatherContext: widget.weatherContext,
          );

    if (!mounted || account != AuthSession.authVersion.value) {
      return const OutfitResult.failure(OutfitFailure.unauthorized);
    }
    if (compResult.available &&
        compResult.composition != null &&
        compResult.composition!.candidates.isNotEmpty) {
      if (compResult.composition!.candidates.any(
        (candidate) =>
            requiredIds.any(
              (id) => !candidate.components.any((piece) => piece.id == id),
            ) ||
            candidate.components.map((piece) => piece.id).toSet().length !=
                candidate.components.length,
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
    // A successful response without candidates is malformed. Do not send a
    // second request to the single-look endpoint with different preferences.
    return const OutfitResult.failure(OutfitFailure.unknown);
  }

  void _forwardComposition(OutfitCompositionResponse composition) {
    if (_forwarded || !mounted || _account != AuthSession.authVersion.value) {
      return;
    }
    _forwarded = true;
    final requiredIds = widget.requiredIds;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || _account != AuthSession.authVersion.value) return;
      context.replaceNamed(
        RouteNames.outfitRecommendation,
        extra: <String, dynamic>{
          if (widget.onboardingJourneyId != null)
            'onboardingJourneyId': widget.onboardingJourneyId,
          'recommendation': composition.candidates.first.snapshot,
          'candidates': composition.candidates.map((c) => c.toJson()).toList(),
          'request': <String, dynamic>{
            'occasion': widget.occasion,
            'mood': widget.mood,
            'fit': widget.fit,
            'colorPalette': widget.colorPalette,
            if (widget.weatherContext != null)
              'weatherContext': widget.weatherContext,
            if (widget.query != null && widget.query!.isNotEmpty)
              'query': widget.query,
            'stylingContext': widget.stylingContext
                .copyWith(requiredItemIds: requiredIds)
                .toRouteExtra(),
            if (requiredIds.isNotEmpty) 'requiredItemIds': requiredIds,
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
    final requiredIds = widget.requiredIds;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || _account != AuthSession.authVersion.value) return;
      context.replaceNamed(
        RouteNames.outfitRecommendation,
        extra: <String, dynamic>{
          if (widget.onboardingJourneyId != null)
            'onboardingJourneyId': widget.onboardingJourneyId,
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
            'stylingContext': widget.stylingContext
                .copyWith(requiredItemIds: requiredIds)
                .toRouteExtra(),
            if (requiredIds.isNotEmpty) 'requiredItemIds': requiredIds,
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
        return 'These garments cannot be combined or are unavailable. Go back and review your selections.';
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
      case OutfitEmptyReason.mandatoryOccasionUnsatisfied:
        return 'No outfit from your wardrobe meets this required occasion constraint. '
            'Add suitable pieces or adjust the occasion.';
      case OutfitEmptyReason.profileContextUnavailable:
        return 'We couldn\'t verify your saved preferences and exclusions right now. '
            'Please try again shortly.';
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
      appBar: buildOutfitAtelierAppBar(
        context,
        onBack: () => returnFromOutfitBuilder(
          context,
          widget.stylingContext.returnDestination,
        ),
      ),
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
                        return _buildError(
                          context,
                          result?.failure,
                          wardrobeFailed: _wardrobeFailed,
                        );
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
                if (_garments.isNotEmpty)
                  _wardrobeComposition()
                else
                  Icon(
                    Icons.checkroom_outlined,
                    size: 56,
                    color: FansivibeColors.primary,
                  ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 32),
        Row(
          children: [
            if (!isComplete) ...[
              const SizedBox(
                width: 18,
                height: 18,
                child: CircularProgressIndicator(strokeWidth: 2),
              ),
              const SizedBox(width: 12),
            ],
            Expanded(
              child: Text(
                isComplete ? 'Looks ready' : 'Generating outfit combinations',
                style: FansivibeTypography.bodyMediumWithFamily,
              ),
            ),
          ],
        ),
        const SizedBox(height: 28),
        _buildWardrobeInfoCard(),
        const SizedBox(height: 28),
      ],
    );
  }

  Widget _wardrobeComposition() {
    final selected = <WardrobeItemData>[];
    for (final id in widget.requiredIds) {
      for (final item in _garments) {
        if (item.id == id) {
          selected.add(item);
          break;
        }
      }
    }
    final hasOnePiece = selected.any((item) => item.category == 'one_piece');
    for (final category in [
      if (!hasOnePiece) 'tops',
      if (!hasOnePiece) 'bottoms',
      'outerwear',
      'footwear',
    ]) {
      if (selected.any((item) => item.category == category)) continue;
      for (final item in _garments) {
        if (item.category == category &&
            !selected.any((entry) => entry.id == item.id)) {
          selected.add(item);
          break;
        }
      }
    }
    final pieces = selected.take(4).toList();
    return Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        children: [
          for (var row = 0; row < 2; row++)
            Expanded(
              child: Row(
                children: [
                  for (var col = 0; col < 2; col++)
                    Expanded(
                      child: Padding(
                        padding: const EdgeInsets.all(4),
                        child: row * 2 + col < pieces.length
                            ? WardrobeItemImage(
                                item: pieces[row * 2 + col],
                                fit: BoxFit.contain,
                              )
                            : const SizedBox.shrink(),
                      ),
                    ),
                ],
              ),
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
          emptyReason == OutfitEmptyReason.noLegalCandidate &&
                  widget.requiredIds.isNotEmpty
              ? 'Your selected garments cannot be combined. Go back and review your selections.'
              : emptyMessageFor(emptyReason),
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

  Widget _buildError(
    BuildContext context,
    OutfitFailure? failure, {
    bool wardrobeFailed = false,
  }) {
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
          wardrobeFailed
              ? 'Could not load your wardrobe. Check your connection and retry.'
              : _failureMessage(failure),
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
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Back to preferences'),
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
