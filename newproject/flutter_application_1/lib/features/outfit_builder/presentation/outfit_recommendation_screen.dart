import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_feature_adapter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_client.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_repository.dart';
import 'package:fansivibe/features/outfit_builder/presentation/widgets/outfit_builder_widgets.dart';
import 'package:fansivibe/features/outfit_builder/presentation/widgets/outfit_slot_swap_sheet.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/ensemble_wear_confirmation_sheet.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_models.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_panel.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_service.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_models.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_panel.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_service.dart';
import 'package:fansivibe/shared/components/fansi_insight_card.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_models.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_panel.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_service.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_models.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_panel.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_service.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_models.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_panel.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_service.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_models.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_panel.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_service.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/user_session.dart';

/// Step 3 of the builder flow: renders backend-derived outfits verbatim
/// with look switching, garment-level pin & replace, grounded "Why this works"
/// reasons, idempotent saving, wear logging, and Virtual Try-On handoff.
class OutfitRecommendationScreen extends StatefulWidget {
  const OutfitRecommendationScreen({
    required this.recommendation,
    required this.request,
    this.candidates,
    this.outfitRepository,
    this.wardrobeRepository,
    this.colorGuidanceServiceFactory,
    this.garmentGuidanceServiceFactory,
    this.outfitGuidanceServiceFactory,
    this.aestheticGuidanceServiceFactory,
    this.occasionGuidanceServiceFactory,
    this.trendIntelligenceServiceFactory,
    this.onboardingJourneyId,
    super.key,
  });

  /// Backend-derived outfit to render (verbatim server data).
  final OutfitRecommendation recommendation;

  /// Optional list of multiple candidate outfits.
  final List<OutfitCandidate>? candidates;

  /// Step-1 prefs backing Regenerate (ids verbatim).
  final OutfitGenerateRequest request;

  /// Backend outfit source. Defaults to the live repository; tests
  /// inject a fake.
  final OutfitBuilderRepository? outfitRepository;

  /// Backend wardrobe source for wear logging. Defaults to the live repository;
  /// tests inject a fake.
  final WardrobeRepository? wardrobeRepository;

  final ColorGuidanceService Function()? colorGuidanceServiceFactory;
  final GarmentGuidanceService Function()? garmentGuidanceServiceFactory;
  final OutfitGuidanceService Function()? outfitGuidanceServiceFactory;
  final AestheticGuidanceService Function()? aestheticGuidanceServiceFactory;
  final OccasionGuidanceService Function()? occasionGuidanceServiceFactory;
  final TrendIntelligenceService Function()? trendIntelligenceServiceFactory;
  final String? onboardingJourneyId;

  @override
  State<OutfitRecommendationScreen> createState() =>
      _OutfitRecommendationScreenState();
}

class _OutfitRecommendationScreenState
    extends State<OutfitRecommendationScreen> {
  late final OutfitBuilderRepository _repository;
  late final WardrobeRepository _wardrobeRepository;
  late OutfitRecommendation _rec;
  late List<OutfitCandidate> _candidates;
  int _selectedCandidateIndex = 0;

  bool _regenerating = false;
  int _regenCount = 0;

  bool _saving = false;
  bool _saved = false;
  final Map<String, String> _saveKeys = {};
  final int _account = AuthSession.authVersion.value;
  bool _worn = false;
  final Set<String> _pinnedGarmentIds = <String>{};

  ColorGuidanceService? _colorGuidanceService;
  GarmentGuidanceService? _garmentGuidanceService;
  OutfitGuidanceService? _outfitGuidanceService;
  AestheticGuidanceService? _aestheticGuidanceService;
  OccasionGuidanceService? _occasionGuidanceService;
  TrendIntelligenceService? _trendIntelligenceService;

  static final RegExp _uuidRegex = RegExp(
    r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$',
  );

  @override
  void initState() {
    super.initState();
    AuthSession.authVersion.addListener(_onAccountChanged);
    _repository = widget.outfitRepository ?? OutfitBuilderRepositoryImpl();
    _pinnedGarmentIds.addAll(widget.request.requiredItemIds ?? const []);
    _wardrobeRepository = widget.wardrobeRepository ?? WardrobeRepositoryImpl();
    _colorGuidanceService = widget.colorGuidanceServiceFactory?.call();
    _garmentGuidanceService = widget.garmentGuidanceServiceFactory?.call();
    _outfitGuidanceService = widget.outfitGuidanceServiceFactory?.call();
    _aestheticGuidanceService = widget.aestheticGuidanceServiceFactory?.call();
    _occasionGuidanceService = widget.occasionGuidanceServiceFactory?.call();
    _trendIntelligenceService = widget.trendIntelligenceServiceFactory?.call();
    _rec = widget.recommendation;
    if (widget.candidates != null && widget.candidates!.isNotEmpty) {
      _candidates = List.from(widget.candidates!);
    } else {
      _candidates = [_rec.toCandidate()];
    }
    _selectedCandidateIndex = 0;
    if (widget.recommendation.components.isNotEmpty &&
        widget.recommendation.title.trim().isNotEmpty) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) {
          OnboardingFirstValueReporter.reportFromCurrentRoute(
            context,
            FirstValueEvidence.outfitRecommendation,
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
    _colorGuidanceService?.dispose();
    _garmentGuidanceService?.dispose();
    _outfitGuidanceService?.dispose();
    _aestheticGuidanceService?.dispose();
    _occasionGuidanceService?.dispose();
    _trendIntelligenceService?.dispose();
    super.dispose();
  }

  void _handleTogglePin(String garmentId) {
    if (widget.request.requiredItemIds?.contains(garmentId) ?? false) {
      _showSnackBar('The selected garment is required for this outfit.');
      return;
    }
    setState(() {
      if (_pinnedGarmentIds.contains(garmentId)) {
        _pinnedGarmentIds.remove(garmentId);
        _showSnackBar('Piece unpinned');
      } else {
        _pinnedGarmentIds.add(garmentId);
        _showSnackBar('Piece pinned (preserved during swaps)');
      }
    });
  }

  void _selectCandidate(int index) {
    if (index < 0 || index >= _candidates.length) return;
    setState(() {
      _selectedCandidateIndex = index;
      _rec = _candidates[index].toRecommendation();
      _saved = false;
      _worn = false;
    });
  }

  Future<void> _handleReplaceSlot(OutfitComponent component) async {
    if (_pinnedGarmentIds.contains(component.id)) {
      _showSnackBar('This piece is pinned. Unpin it first to replace.');
      return;
    }
    if (_saving || _regenerating) return;

    final updatedOutfit = await showOutfitSlotSwapSheet(
      context: context,
      currentOutfit: _rec,
      targetComponent: component,
      request: widget.request,
      outfitRepository: _repository,
      wardrobeRepository: _wardrobeRepository,
      pinnedGarmentIds: _pinnedGarmentIds,
    );

    if (!mounted ||
        _account != AuthSession.authVersion.value ||
        updatedOutfit == null) {
      return;
    }
    if ((widget.request.requiredItemIds ?? const <String>[]).any(
          (id) => !updatedOutfit.components.any((piece) => piece.id == id),
        ) ||
        updatedOutfit.components.map((piece) => piece.id).toSet().length !=
            updatedOutfit.components.length) {
      _showSnackBar('The selected garment must remain in the outfit.');
      return;
    }

    // Swap responses can omit image URLs. Resolve missing thumbnails from
    // the same account's wardrobe without changing the save snapshot.
    final components = await Future.wait(
      updatedOutfit.components.map((piece) async {
        if (piece.imageUrl?.isNotEmpty == true) return piece;
        try {
          final item = await _wardrobeRepository.getItem(itemId: piece.id);
          final url =
              item?.imageUrl ??
              item?.imageRef?.downloadUrl ??
              item?.imageRef?.url;
          if (url == null || url.isEmpty) return piece;
          return OutfitComponent(
            id: piece.id,
            name: piece.name,
            category: piece.category,
            color: piece.color,
            reason: piece.reason,
            material: piece.material,
            role: piece.role,
            imageRef: piece.imageRef,
            imageUrl: url,
          );
        } catch (_) {
          return piece;
        }
      }),
    );
    if (!mounted || _account != AuthSession.authVersion.value) return;
    final hydrated = updatedOutfit.withComponents(components);
    setState(() {
      _rec = hydrated;
      if (_selectedCandidateIndex < _candidates.length) {
        _candidates[_selectedCandidateIndex] = hydrated.toCandidate(
          id: _candidates[_selectedCandidateIndex].id,
        );
      }
      _saved = false;
      _worn = false;
    });
    _showSnackBar('Outfit updated with replacement piece');
  }

  Future<void> _handleRegenerate() async {
    if (_account != AuthSession.authVersion.value) return;
    if (_regenerating || _saving) return;
    setState(() => _regenerating = true);
    _regenCount += 1;

    final account = AuthSession.authVersion.value;
    final required = widget.request.requiredItemIds;
    final compResult = required != null && required.isNotEmpty
        ? _repository is OutfitBuilderRepositoryImpl
              ? await _repository.composeAnchored(
                  requiredItemIds: required,
                  occasion: widget.request.occasion,
                  mood: widget.request.mood,
                  fit: widget.request.fit,
                  colorPalette: widget.request.colorPalette,
                  query: widget.request.query,
                  weatherContext: widget.request.weatherContext,
                  preferredItemIds: widget.request.preferredItemIds,
                  seed: 'outfit-$_regenCount',
                )
              : const OutfitCompositionResult.failure(OutfitFailure.unknown)
        : await _repository.composeOutfits(
            occasion: widget.request.occasion,
            mood: widget.request.mood,
            fit: widget.request.fit,
            colorPalette: widget.request.colorPalette,
            seed: 'outfit-$_regenCount',
            preferredItemIds: widget.request.preferredItemIds,
            query: widget.request.query,
            weatherContext: widget.request.weatherContext,
          );

    if (!mounted || account != AuthSession.authVersion.value) return;
    if (compResult.available &&
        required != null &&
        compResult.composition!.candidates.any(
          (candidate) =>
              required.any(
                (id) => !candidate.components.any((piece) => piece.id == id),
              ) ||
              candidate.components.map((piece) => piece.id).toSet().length !=
                  candidate.components.length,
        )) {
      setState(() => _regenerating = false);
      _showSnackBar(
        'The selected garment was missing from the result. Please retry.',
      );
      return;
    }
    if (compResult.available &&
        compResult.composition != null &&
        compResult.composition!.candidates.isNotEmpty) {
      setState(() {
        _candidates = compResult.composition!.candidates;
        _selectedCandidateIndex = 0;
        _rec = _candidates[0].toRecommendation();
        _regenerating = false;
        _saved = false;
        _worn = false;
      });
      return;
    }

    if (required != null && required.isNotEmpty) {
      setState(() => _regenerating = false);
      _showSnackBar(
        'No matching outfit available. Check your wardrobe and try again.',
      );
      return;
    }
    final context = widget.request.stylingContext;
    if (widget.request.query?.isNotEmpty == true ||
        widget.request.weatherContext?.isNotEmpty == true ||
        context.eventId != null ||
        context.eventTitle != null ||
        context.stylingGoal != null ||
        context.referenceId != null ||
        context.returnDestination != null) {
      // The legacy single-look endpoint cannot carry these inputs.
      setState(() => _regenerating = false);
      _showSnackBar(
        'Could not regenerate with your styling context. Please retry.',
      );
      return;
    }
    final result = await _repository.generateOutfit(
      occasion: widget.request.occasion,
      mood: widget.request.mood,
      fit: widget.request.fit,
      colorPalette: widget.request.colorPalette,
      seed: 'outfit-$_regenCount',
      preferredItemIds: widget.request.preferredItemIds,
    );
    if (!mounted || account != AuthSession.authVersion.value) return;
    if (result.available && result.outfit != null) {
      setState(() {
        _rec = result.outfit!;
        _candidates = [_rec.toCandidate()];
        _selectedCandidateIndex = 0;
        _regenerating = false;
        _saved = false;
        _worn = false;
      });
    } else {
      setState(() => _regenerating = false);
      _showSnackBar(_regenerateErrorMessage(result));
    }
  }

  String _regenerateErrorMessage(OutfitResult result) {
    if (result.noneAvailable) {
      return 'No alternative outfit available right now.';
    }
    switch (result.failure) {
      case OutfitFailure.serviceUnavailable:
        return 'Style service unavailable. Please try again.';
      case OutfitFailure.rateLimited:
        return 'Too many requests. Please wait and try again.';
      case OutfitFailure.networkError:
        return 'Couldn\'t regenerate. Please check your connection.';
      default:
        return 'Couldn\'t regenerate this outfit. Please try again.';
    }
  }

  Future<void> _handleSave() async {
    if (_account != AuthSession.authVersion.value) return;
    if (isGuestUser || !AuthSession.isAuthenticated) {
      promptGuestSignIn(context, action: 'Sign in to save outfits.');
      return;
    }
    if (_saving || _regenerating || _saved) return;
    final title = _rec.title.trim();
    if (title.isEmpty || title.length > 200) {
      _showSnackBar('This outfit can\'t be saved (invalid title).');
      return;
    }
    setState(() => _saving = true);
    // Keep handoff provenance with new saves without mutating the server
    // snapshot or rewriting historical records.
    final stylingContext = widget.request.stylingContext;
    final snapshot = <String, dynamic>{
      ..._rec.snapshot,
      if (!stylingContext.isEmpty)
        'stylingContext': stylingContext.toRouteExtra(),
    };
    final saved = await _repository.saveOutfit(
      title: _rec.title,
      snapshot: snapshot,
      idempotencyKey: _saveKeys.putIfAbsent(
        jsonEncode(snapshot),
        newOutfitBuilderIdempotencyKey,
      ),
    );
    if (!mounted || _account != AuthSession.authVersion.value) return;
    setState(() => _saving = false);
    if (saved != null) {
      setState(() => _saved = true);
      UserSession.notifySavedLooksChanged();
      _showSnackBar('Outfit saved');
    } else {
      _showSnackBar('Couldn\'t save this outfit. Please try again.');
    }
  }

  Future<void> _handleLogWear() async {
    if (_account != AuthSession.authVersion.value) return;
    if (isGuestUser || !AuthSession.isAuthenticated) {
      promptGuestSignIn(
        context,
        action: 'Sign in to log wears. Browsing stays free.',
      );
      return;
    }
    if (_saving || _regenerating || _worn) return;

    final garments = _rec.components
        .map(
          (c) => EnsembleWearGarment(
            id: c.id,
            name: c.name,
            category: c.category,
            color: c.color,
            material: c.material,
          ),
        )
        .toList();

    if (garments.isEmpty) {
      _showSnackBar('Cannot log wear: outfit contains no garments.');
      return;
    }

    final response = await showEnsembleWearConfirmationSheet(
      context: context,
      outfitTitle: _rec.title,
      garments: garments,
      wardrobeRepository: _wardrobeRepository,
    );

    if (!mounted ||
        _account != AuthSession.authVersion.value ||
        response == null) {
      return;
    }

    setState(() => _worn = true);
    unawaited(_wardrobeRepository.getWearSummary());

    _showSnackBar(
      response.created
          ? 'Ensemble recorded in wear history'
          : 'Ensemble already recorded for today',
    );
  }

  void _handleTryOn() {
    if (_saving || _regenerating) return;
    context.pushNamed(
      RouteNames.tryOn,
      extra: {
        'outfitSource': 'outfit',
        'garmentIds': [for (final c in _rec.components) c.id],
        'title': _rec.title,
      },
    );
  }

  void _showGarmentDetailSheet(OutfitComponent component) {
    showModalBottomSheet<void>(
      context: context,
      useSafeArea: true,
      backgroundColor: FansivibeColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (sheetContext) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 14, 20, 24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 36,
                  height: 4,
                  decoration: BoxDecoration(
                    color: FansivibeColors.outlineVariant,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
              const SizedBox(height: 16),
              Text(
                component.name,
                style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                  fontSize: 22,
                  fontWeight: FontWeight.w600,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                [
                  component.category,
                  if (component.color.isNotEmpty) component.color,
                  if (component.material != null &&
                      component.material!.isNotEmpty)
                    component.material!,
                ].join(' · '),
                style: FansivibeTypography.bodyMediumWithFamily,
              ),
              if (component.reason.isNotEmpty) ...[
                const SizedBox(height: 14),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: FansivibeColors.sand.withValues(alpha: 0.7),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Text(
                    component.reason,
                    style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                      color: FansivibeColors.onSurface,
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  void _showMoreOptionsSheet(
    BuildContext context,
    OutfitRecommendation rec,
    OutfitCandidate? activeCand,
    bool busy,
  ) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: FansivibeColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (sheetContext) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 14, 20, 20),
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Center(
                  child: Container(
                    width: 36,
                    height: 4,
                    decoration: BoxDecoration(
                      color: FansivibeColors.outlineVariant,
                      borderRadius: BorderRadius.circular(2),
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                Text(
                  'More options',
                  style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                    fontSize: 22,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 12),
                ListTile(
                  key: const Key('btn_regenerate_outfit'),
                  leading: const Icon(
                    Icons.refresh_rounded,
                    color: FansivibeColors.primary,
                  ),
                  title: Text(
                    _regenerating ? 'Regenerating…' : 'Regenerate outfit',
                  ),
                  onTap: busy
                      ? null
                      : () {
                          Navigator.of(sheetContext).pop();
                          _handleRegenerate();
                        },
                ),
                ListTile(
                  key: const Key('btn_view_saved_outfits_nav'),
                  leading: const Icon(
                    Icons.bookmark_outline_rounded,
                    color: FansivibeColors.primary,
                  ),
                  title: const Text('View saved outfits'),
                  onTap: () {
                    Navigator.of(sheetContext).pop();
                    context.pushNamed(RouteNames.profileSavedLooks);
                  },
                ),
                const Divider(height: 24),
                Text(
                  'Compatibility and outfit details',
                  style: FansivibeTypography.bodyLargeWithFamily.copyWith(
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 12),
                Center(
                  child: ScoreCircle(
                    score: rec.matchScore,
                    label: 'Compatibility',
                    showCompatibility: true,
                  ),
                ),
                if (activeCand?.scoreBreakdown != null) ...[
                  const SizedBox(height: 12),
                  ScoreBreakdownCard(breakdown: activeCand!.scoreBreakdown!),
                ],
                const SizedBox(height: 12),
                MetricCard(
                  icon: Icons.palette_outlined,
                  title: 'Color Harmony',
                  description: rec.colorHarmony,
                  accentColor: FansivibeColors.primary,
                ),
                MetricCard(
                  icon: Icons.accessibility_new_rounded,
                  title: 'Body Fit',
                  description: rec.bodyFit,
                  accentColor: FansivibeColors.primary,
                ),
                MetricCard(
                  icon: Icons.event_outlined,
                  title: 'Occasion',
                  description: rec.occasionSummary,
                  accentColor: FansivibeColors.success,
                ),
                if (rec.improvementSuggestion.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  FansiInsightCard(
                    icon: Icons.lightbulb_outline_rounded,
                    title: 'Improvement Suggestion',
                    body: rec.improvementSuggestion,
                    accentColor: FansivibeColors.warning,
                  ),
                ],
                if (activeCand != null &&
                    activeCand.missingPieces.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  MissingPiecesSection(missingPieces: activeCand.missingPieces),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  void _showSnackBar(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: FansivibeColors.primary,
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: FansivibeRadius.smdBorder),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (_account != AuthSession.authVersion.value) {
      return const Scaffold(
        body: Center(child: Text('Session changed. Return to Wardrobe.')),
      );
    }
    final rec = _rec;
    final busy = _regenerating || _saving;
    final activeCand = _selectedCandidateIndex < _candidates.length
        ? _candidates[_selectedCandidateIndex]
        : null;

    return Scaffold(
      backgroundColor: FansivibeColors.surface,
      appBar: buildOutfitAtelierAppBar(
        context,
        onBack: () => returnFromOutfitBuilder(
          context,
          widget.request.stylingContext.returnDestination,
        ),
      ),
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final horizontalPadding = maxWidth > 600 ? 48.0 : 18.0;
            final contentMaxWidth = maxWidth > 600 ? 740.0 : double.infinity;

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
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const SizedBox(height: 14),
                        Text(
                          'Your outfit',
                          style: FansivibeTypography.headlineMediumWithFamily
                              .copyWith(
                                fontSize: 28,
                                fontWeight: FontWeight.w600,
                                color: FansivibeColors.onSurface,
                              ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'A balanced look from your wardrobe.',
                          style: FansivibeTypography.bodyMediumWithFamily
                              .copyWith(
                                fontSize: 14,
                                color: FansivibeColors.secondary,
                              ),
                        ),
                        const SizedBox(height: 14),
                        OutfitLookSelector(
                          count: _candidates.length,
                          selectedIndex: _selectedCandidateIndex,
                          onSelect: _selectCandidate,
                          disabled: busy,
                        ),
                        const SizedBox(height: 14),
                        _buildTwoColumnOutfitSection(rec, busy: busy),
                        const SizedBox(height: 14),
                        OutfitWhyWorksCard(recommendation: rec),
                        const SizedBox(height: 14),
                        _buildPrimaryActionRow(busy: busy),
                        const SizedBox(height: 10),
                        _buildSecondaryActionRow(
                          rec: rec,
                          activeCand: activeCand,
                          busy: busy,
                        ),
                        if (_colorGuidanceService != null &&
                            rec.components.any(
                              (component) => component.color.isNotEmpty,
                            )) ...[
                          const SizedBox(height: 20),
                          ColorGuidancePanel(
                            service: _colorGuidanceService!,
                            request: ColorGuidanceRequest(
                              items: [
                                for (final component in rec.components)
                                  if (component.color.isNotEmpty)
                                    ColorGuidanceItem(
                                      color: component.color,
                                      itemId: component.id,
                                      name: component.name,
                                      role: component.role,
                                      category: component.category,
                                      material: component.material,
                                      owned: true,
                                    ),
                              ],
                              palette: rec.selectedColorPalette.isEmpty
                                  ? null
                                  : rec.selectedColorPalette,
                              occasion: rec.selectedOccasion.isEmpty
                                  ? null
                                  : rec.selectedOccasion,
                              wantsAlternatives: true,
                            ),
                          ),
                        ],
                        if (_garmentGuidanceService != null &&
                            rec.components.isNotEmpty) ...[
                          const SizedBox(height: 20),
                          GarmentGuidancePanel(
                            service: _garmentGuidanceService!,
                            request: GarmentGuidanceRequest(
                              items: [
                                for (final component in rec.components)
                                  GarmentGuidanceItem(
                                    itemId: component.id,
                                    name: component.name,
                                    category: component.category,
                                    material: component.material,
                                    color: component.color,
                                    owned: true,
                                  ),
                              ],
                              occasion: rec.selectedOccasion.isEmpty
                                  ? null
                                  : rec.selectedOccasion,
                              purpose: 'fit_direction',
                              wantsAlternatives: true,
                            ),
                          ),
                        ],
                        if (_outfitGuidanceService != null &&
                            rec.components.isNotEmpty) ...[
                          const SizedBox(height: 20),
                          OutfitGuidancePanel(
                            service: _outfitGuidanceService!,
                            request: OutfitGuidanceRequest(
                              sourceContext: 'outfit_builder',
                              featureContext: 'outfit_recommendation',
                              currentItems: [
                                for (final component in rec.components)
                                  if (!(AuthSession.isAuthenticated &&
                                      _uuidRegex.hasMatch(component.id)))
                                    OutfitItemInput(
                                      itemId: component.id,
                                      name: component.name,
                                      role: component.role,
                                      category: component.category,
                                      material: component.material,
                                      color: component.color,
                                      owned: AuthSession.isAuthenticated
                                          ? true
                                          : null,
                                      source: 'request',
                                    ),
                              ],
                              references: [
                                if (AuthSession.isAuthenticated)
                                  for (final component in rec.components)
                                    if (_uuidRegex.hasMatch(component.id))
                                      OutfitRecordReference(
                                        kind: 'wardrobe',
                                        id: component.id,
                                      ),
                              ],
                              pinnedItemIds: _pinnedGarmentIds.toList(),
                              palette: rec.selectedColorPalette.isEmpty
                                  ? null
                                  : rec.selectedColorPalette,
                              occasion: rec.selectedOccasion.isEmpty
                                  ? null
                                  : rec.selectedOccasion,
                            ),
                          ),
                        ],
                        if (_aestheticGuidanceService != null &&
                            rec.components.isNotEmpty) ...[
                          const SizedBox(height: 20),
                          AestheticGuidancePanel(
                            service: _aestheticGuidanceService!,
                            request: AestheticGuidanceRequest(
                              purpose: AestheticPurpose.transformation,
                              sourceContext: 'outfit_builder',
                              items: [
                                for (final component in rec.components)
                                  if (!(AuthSession.isAuthenticated &&
                                      _uuidRegex.hasMatch(component.id)))
                                    AestheticItemInput(
                                      itemId: component.id,
                                      name: component.name,
                                      role: component.role,
                                      category: component.category,
                                      material: component.material,
                                      color: component.color,
                                      owned: AuthSession.isAuthenticated
                                          ? true
                                          : null,
                                      source: 'request',
                                    ),
                              ],
                              recordReferences: [
                                if (AuthSession.isAuthenticated)
                                  for (final component in rec.components)
                                    if (_uuidRegex.hasMatch(component.id))
                                      AestheticRecordReference(
                                        kind: 'wardrobe',
                                        recordId: component.id,
                                      ),
                              ],
                              pinnedItemIds: _pinnedGarmentIds.toList(),
                              preservedItemIds: _pinnedGarmentIds.toList(),
                              occasion: rec.selectedOccasion.isEmpty
                                  ? null
                                  : rec.selectedOccasion,
                            ),
                          ),
                        ],
                        if (_occasionGuidanceService != null &&
                            rec.components.isNotEmpty) ...[
                          const SizedBox(height: 20),
                          OccasionGuidancePanel(
                            service: _occasionGuidanceService!,
                            request: OccasionGuidanceRequest(
                              purpose: OccasionPurpose.completeOutfitEvaluation,
                              sourceContext: 'outfit_builder',
                              occasion: rec.selectedOccasion.isEmpty
                                  ? null
                                  : rec.selectedOccasion,
                              items: [
                                for (final component in rec.components)
                                  if (!(AuthSession.isAuthenticated &&
                                      _uuidRegex.hasMatch(component.id)))
                                    OccasionTemporaryItem(
                                      itemId: component.id,
                                      name: component.name,
                                      role: component.role,
                                      category: component.category,
                                      material: component.material,
                                      colors: [
                                        if (component.color.isNotEmpty)
                                          component.color,
                                      ],
                                      owned: AuthSession.isAuthenticated
                                          ? true
                                          : null,
                                      source: 'request',
                                    ),
                              ],
                              recordReferences: [
                                if (AuthSession.isAuthenticated)
                                  for (final component in rec.components)
                                    if (_uuidRegex.hasMatch(component.id))
                                      OccasionRecordReference(
                                        kind: 'wardrobe',
                                        recordId: component.id,
                                      ),
                              ],
                              selectedItemIds: _pinnedGarmentIds.toList(),
                              preservedItemIds: _pinnedGarmentIds.toList(),
                            ),
                          ),
                        ],
                        if (_trendIntelligenceService != null &&
                            (rec.selectedMood.trim().isNotEmpty ||
                                rec.title.trim().isNotEmpty)) ...[
                          const SizedBox(height: 20),
                          TrendIntelligencePanel(
                            service: _trendIntelligenceService!,
                            request: TrendEvaluationRequest(
                              conceptQuery: rec.selectedMood.trim().isNotEmpty
                                  ? rec.selectedMood.trim()
                                  : rec.title.trim(),
                              occasion: rec.selectedOccasion.isEmpty
                                  ? null
                                  : rec.selectedOccasion,
                            ),
                          ),
                        ],
                        const SizedBox(height: 24),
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

  Widget _buildTwoColumnOutfitSection(
    OutfitRecommendation rec, {
    required bool busy,
  }) {
    final previewHeight = (rec.components.length.clamp(2, 4) * 96.0).clamp(
      240.0,
      400.0,
    );
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          flex: 42,
          child: SizedBox(
            height: previewHeight,
            child: OutfitGarmentPreviewCollage(components: rec.components),
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          flex: 58,
          child: rec.components.isEmpty
              ? const Padding(
                  padding: EdgeInsets.symmetric(vertical: 20),
                  child: Text('No outfit pieces available.'),
                )
              : Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    for (final component in rec.components)
                      OutfitGarmentSlotCard(
                        component: component,
                        isPinned: _pinnedGarmentIds.contains(component.id),
                        onTogglePin: () => _handleTogglePin(component.id),
                        onReplace: () => _handleReplaceSlot(component),
                        onTapDetail: () => _showGarmentDetailSheet(component),
                        busy: busy,
                      ),
                  ],
                ),
        ),
      ],
    );
  }

  Widget _buildPrimaryActionRow({required bool busy}) {
    return Row(
      children: [
        Expanded(
          child: SizedBox(
            height: 48,
            child: OutlinedButton.icon(
              key: const Key('btn_save_outfit'),
              onPressed: (busy || _saved) ? null : _handleSave,
              icon: Icon(
                _saved
                    ? Icons.bookmark_added_rounded
                    : Icons.bookmark_outline_rounded,
                size: 18,
              ),
              label: Text(
                _saved ? 'Saved' : (_saving ? 'Saving…' : 'Save outfit'),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
              style: OutlinedButton.styleFrom(
                backgroundColor: FansivibeColors.surfaceContainerLowest,
                foregroundColor: FansivibeColors.onSurface,
                side: const BorderSide(color: FansivibeColors.outlineVariant),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
                textStyle: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: SizedBox(
            height: 48,
            child: FilledButton.icon(
              key: const Key('btn_try_on_outfit'),
              onPressed: busy ? null : _handleTryOn,
              icon: const Icon(Icons.photo_camera_outlined, size: 18),
              label: const Text(
                'Try on',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
              style: FilledButton.styleFrom(
                backgroundColor: FansivibeColors.primary,
                foregroundColor: FansivibeColors.onPrimary,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
                textStyle: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildSecondaryActionRow({
    required OutfitRecommendation rec,
    required OutfitCandidate? activeCand,
    required bool busy,
  }) {
    return Row(
      children: [
        Expanded(
          child: SizedBox(
            height: 44,
            child: OutlinedButton.icon(
              key: const Key('btn_log_wear'),
              onPressed: (busy || _worn) ? null : _handleLogWear,
              icon: Icon(
                _worn
                    ? Icons.check_circle_rounded
                    : Icons.calendar_today_outlined,
                size: 16,
              ),
              label: Text(
                _worn ? 'Worn today' : 'Log wear',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
              style: OutlinedButton.styleFrom(
                backgroundColor: FansivibeColors.surfaceContainerLowest,
                foregroundColor: FansivibeColors.onSurface,
                side: BorderSide(
                  color: FansivibeColors.outlineVariant.withValues(alpha: 0.75),
                ),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
                textStyle: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  fontSize: 13,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ),
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: SizedBox(
            height: 44,
            child: OutlinedButton.icon(
              key: const Key('btn_more_options'),
              onPressed: busy
                  ? null
                  : () => _showMoreOptionsSheet(context, rec, activeCand, busy),
              icon: const Icon(Icons.more_horiz_rounded, size: 18),
              label: const Text(
                'More options',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
              ),
              style: OutlinedButton.styleFrom(
                backgroundColor: FansivibeColors.surfaceContainerLowest,
                foregroundColor: FansivibeColors.onSurface,
                side: BorderSide(
                  color: FansivibeColors.outlineVariant.withValues(alpha: 0.75),
                ),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
                textStyle: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  fontSize: 13,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}
