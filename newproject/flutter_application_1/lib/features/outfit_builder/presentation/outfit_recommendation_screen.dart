import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/outfit_score/outfit_score.dart';
import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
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
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_models.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_panel.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_service.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_models.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_panel.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_service.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_models.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_panel.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_service.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_models.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_panel.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_service.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_models.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_panel.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_service.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_insight_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

/// Step 3 of the builder flow: renders one backend-derived outfit
/// verbatim (M13, UC-28/29/30).
///
/// The [recommendation] arrives from the generation surface (never
/// mocked here); [request] carries the step-1 prefs so Regenerate can
/// re-derive with the next deterministic seed (`outfit-1`, `outfit-2`,
/// … — same seed repeats the backend result, no randomness introduced).
/// Save uses `POST /v1/outfits/saved` with `sourceContext: "outfit"`,
/// the response snapshot verbatim, and one fresh `Idempotency-Key` per
/// attempt. Wear logging uses `POST /v1/wardrobe/wears` via
/// [WardrobeRepository.logEnsembleWear] with explicit review before confirmation.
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
    super.key,
  });

  /// Backend-derived outfit to render (verbatim server data).
  final OutfitRecommendation recommendation;

  /// Optional list of multiple candidate outfits (Phase 3).
  final List<OutfitCandidate>? candidates;

  /// Step-1 prefs backing Regenerate (ids verbatim).
  final OutfitGenerateRequest request;

  /// Backend outfit source. Defaults to the live repository; tests
  /// inject a fake.
  final OutfitBuilderRepository? outfitRepository;

  /// Backend wardrobe source for wear logging. Defaults to the live repository;
  /// tests inject a fake.
  final WardrobeRepository? wardrobeRepository;

  /// Optional color-guidance service factory. Production supplies none; the
  /// K9.3 synthetic contract stays hidden until it is customer-eligible.
  final ColorGuidanceService Function()? colorGuidanceServiceFactory;
  final GarmentGuidanceService Function()? garmentGuidanceServiceFactory;
  final OutfitGuidanceService Function()? outfitGuidanceServiceFactory;
  final AestheticGuidanceService Function()? aestheticGuidanceServiceFactory;

  /// Optional K13 occasion-guidance service factory. Production supplies none.
  final OccasionGuidanceService Function()? occasionGuidanceServiceFactory;

  /// Optional K14.3 trend-intelligence service factory. Production supplies none.
  final TrendIntelligenceService Function()? trendIntelligenceServiceFactory;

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
    )) {
      _showSnackBar('The selected garment must remain in the outfit.');
      return;
    }

    setState(() {
      _rec = updatedOutfit;
      if (_selectedCandidateIndex < _candidates.length) {
        _candidates[_selectedCandidateIndex] = updatedOutfit.toCandidate(
          id: _candidates[_selectedCandidateIndex].id,
        );
      }
      _saved = false;
      _worn = false;
    });
    _showSnackBar('Outfit updated with replacement piece');
  }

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

  /// Regenerates via `POST /v1/outfits/compose` or `POST /v1/outfits/generate` with the same prefs and
  /// the next deterministic seed. Guarded while any request is pending;
  /// the UI only updates when the response arrives (never
  /// optimistically). A failed regeneration keeps the current outfit
  /// visible with truthful feedback.
  Future<void> _handleRegenerate() async {
    if (_account != AuthSession.authVersion.value) return;
    if (_regenerating || _saving) return;
    setState(() => _regenerating = true);
    _regenCount += 1;

    // Try multi-candidate composition first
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
          (candidate) => required.any(
            (id) => !candidate.components.any((piece) => piece.id == id),
          ),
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
    // Fallback to single generateOutfit (for test doubles that only stub generateOutfit)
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

  /// Saves via `POST /v1/outfits/saved` (`sourceContext: "outfit"`,
  /// snapshot verbatim, fresh Idempotency-Key per attempt). Guarded
  /// while any request is pending and disabled once saved, so repeated
  /// taps never duplicate the save. A failed save keeps the outfit
  /// visible with truthful retry feedback. Never logs a wear event.
  Future<void> _handleSave() async {
    if (_account != AuthSession.authVersion.value) return;
    if (_saving || _regenerating || _saved) return;
    final title = _rec.title.trim();
    if (title.isEmpty || title.length > 200) {
      _showSnackBar('This outfit can\'t be saved (invalid title).');
      return;
    }
    setState(() => _saving = true);
    final saved = await _repository.saveOutfit(
      title: _rec.title,
      snapshot: _rec.snapshot,
      idempotencyKey: _saveKeys.putIfAbsent(
        jsonEncode(_rec.snapshot),
        newOutfitBuilderIdempotencyKey,
      ),
    );
    if (!mounted || _account != AuthSession.authVersion.value) return;
    setState(() => _saving = false);
    if (saved != null) {
      setState(() => _saved = true);
      _showSnackBar('Outfit saved');
    } else {
      _showSnackBar('Couldn\'t save this outfit. Please try again.');
    }
  }

  /// Opens the ensemble wear confirmation sheet to review and persist
  /// this recommended outfit as worn (Phase 4 of Stage 2 P0-1).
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

    setState(() {
      _worn = true;
    });

    unawaited(_wardrobeRepository.getWearSummary());

    _showSnackBar(
      response.created
          ? 'Ensemble recorded in wear history'
          : 'Ensemble already recorded for today',
    );
  }

  void _showSnackBar(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: FansivibeColors.accentGold,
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
    final theme = Theme.of(context);
    final rec = _rec;
    final busy = _regenerating || _saving;

    return Scaffold(
      backgroundColor: theme.scaffoldBackgroundColor,
      appBar: AppBar(
        title: const Text('Outfit Recommendation'),
        titleTextStyle: FansivibeTypography.bodyLarge.copyWith(
          fontWeight: FontWeight.w700,
        ),
        leading: IconButton(
          icon: Icon(
            Icons.arrow_back_rounded,
            color: FansivibeColors.textPrimary,
          ),
          onPressed: () => Navigator.of(context).pop(),
        ),
        actions: [
          IconButton(
            key: const Key('btn_view_saved_outfits_nav'),
            icon: const Icon(
              Icons.bookmark_outline_rounded,
              color: FansivibeColors.accentGold,
            ),
            tooltip: 'Saved Outfits',
            onPressed: () => context.pushNamed(RouteNames.profileSavedLooks),
          ),
        ],
      ),
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final horizontalPadding = maxWidth > 600 ? 48.0 : 20.0;
            final contentMaxWidth = maxWidth > 600 ? 740.0 : double.infinity;
            final activeCand = _selectedCandidateIndex < _candidates.length
                ? _candidates[_selectedCandidateIndex]
                : null;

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
                        const SizedBox(height: 8),

                        Text(
                          'Your Outfit',
                          style: theme.textTheme.headlineMedium?.copyWith(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        const SizedBox(height: 3),
                        const Text(
                          'Review the pieces and evidence before saving your look.',
                        ),
                        const SizedBox(height: 12),
                        _buildOutfitComposition(rec),
                        const SizedBox(height: 12),
                        Text(rec.title, style: theme.textTheme.titleLarge),
                        Text(
                          [
                            if (rec.selectedOccasion.isNotEmpty)
                              'Requested: ${rec.selectedOccasion}',
                            if (rec.selectedMood.isNotEmpty) rec.selectedMood,
                            if (rec.selectedColorPalette.isNotEmpty)
                              rec.selectedColorPalette,
                          ].join(' · '),
                        ),
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 6,
                          runSpacing: 4,
                          children: [
                            const Chip(label: Text('Why it works')),
                            if (_candidates.length > 1)
                              OutlinedButton(
                                onPressed: busy
                                    ? null
                                    : () => _showAlternatives(context),
                                child: const Text('Alternatives'),
                              ),
                            if (rec.components.isNotEmpty)
                              OutlinedButton(
                                onPressed: busy
                                    ? null
                                    : () => _chooseSwapSlot(context, rec),
                                child: const Text('Swap'),
                              ),
                          ],
                        ),
                        const SizedBox(height: 10),
                        _buildReasonsSection(context, rec),
                        if (activeCand != null &&
                            activeCand.missingPieces.isNotEmpty)
                          MissingPiecesSection(
                            missingPieces: activeCand.missingPieces,
                          ),
                        const SizedBox(height: 10),
                        FansiButton.primary(
                          label: _saved
                              ? 'Saved'
                              : (_saving ? 'Saving…' : 'Save to Looks'),
                          icon: Icons.bookmark_outline,
                          onPressed: busy || _saved ? null : _handleSave,
                        ),
                        const SizedBox(height: 10),
                        ExpansionTile(
                          tilePadding: EdgeInsets.zero,
                          title: const Text('Compatibility and outfit details'),
                          children: [
                            ScoreCircle(
                              score: rec.matchScore,
                              label: 'Compatibility',
                              showCompatibility: true,
                            ),
                            if (activeCand?.scoreBreakdown != null)
                              ScoreBreakdownCard(
                                breakdown: activeCand!.scoreBreakdown!,
                              ),
                            _buildComponentsSection(context, rec),
                          ],
                        ),
                        const SizedBox(height: 14),
                        if (_colorGuidanceService != null &&
                            rec.components.any(
                              (component) => component.color.isNotEmpty,
                            )) ...[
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
                          const SizedBox(height: 24),
                        ],
                        if (_garmentGuidanceService != null &&
                            rec.components.isNotEmpty) ...[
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
                          const SizedBox(height: 24),
                        ],
                        if (_outfitGuidanceService != null &&
                            rec.components.isNotEmpty) ...[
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
                          const SizedBox(height: 24),
                        ],
                        if (_aestheticGuidanceService != null &&
                            rec.components.isNotEmpty) ...[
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
                          const SizedBox(height: 24),
                        ],

                        if (_occasionGuidanceService != null &&
                            rec.components.isNotEmpty) ...[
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
                          const SizedBox(height: 24),
                        ],

                        if (_trendIntelligenceService != null &&
                            (rec.selectedMood.trim().isNotEmpty ||
                                rec.title.trim().isNotEmpty)) ...[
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
                          const SizedBox(height: 24),
                        ],

                        // Styling Rationale & Tips
                        if (activeCand != null) ...[
                          _buildStylingRationaleSection(context, activeCand),
                          const SizedBox(height: 24),
                          _buildStylingTipsSection(context, activeCand),
                          const SizedBox(height: 24),
                        ],

                        // Metrics
                        _buildMetricsSection(context, rec),
                        const SizedBox(height: 24),

                        // Ensemble Match impact
                        _buildImpactCard(context, rec),
                        const SizedBox(height: 12),

                        // Improvement suggestion
                        _buildImprovementCard(context, rec),
                        const SizedBox(height: 28),

                        // Actions
                        _buildActions(context, busy: busy),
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

  Widget _buildOutfitComposition(OutfitRecommendation rec) {
    if (rec.components.isEmpty) {
      return const Padding(
        padding: EdgeInsets.symmetric(vertical: 20),
        child: Text('No outfit pieces available.'),
      );
    }
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns =
            constraints.maxWidth >= 520 && rec.components.length >= 4
            ? 4
            : (rec.components.length == 1 ? 1 : 2);
        final width = (constraints.maxWidth - (columns - 1) * 6) / columns;
        return DecoratedBox(
          decoration: BoxDecoration(
            color: FansivibeColors.surfaceContainerLow,
            borderRadius: BorderRadius.circular(14),
          ),
          child: Wrap(
            spacing: 6,
            runSpacing: 8,
            children: [
              for (final item in rec.components)
                SizedBox(
                  width: width,
                  child: Column(
                    children: [
                      AspectRatio(
                        aspectRatio: 1.45,
                        child: Padding(
                          padding: const EdgeInsets.all(6),
                          child: item.imageUrl?.isNotEmpty == true
                              ? Image.network(
                                  item.imageUrl!,
                                  fit: BoxFit.contain,
                                  errorBuilder: (_, _, _) =>
                                      _missingGarmentImage(),
                                )
                              : _missingGarmentImage(),
                        ),
                      ),
                      Padding(
                        padding: const EdgeInsets.fromLTRB(4, 0, 4, 8),
                        child: Text(
                          item.name,
                          textAlign: TextAlign.center,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ],
                  ),
                ),
            ],
          ),
        );
      },
    );
  }

  Widget _missingGarmentImage() => Semantics(
    label: 'Garment image unavailable',
    child: const Center(
      child: Icon(Icons.checkroom_outlined, color: FansivibeColors.primary),
    ),
  );

  Future<void> _showAlternatives(BuildContext context) async {
    final selected = await showModalBottomSheet<int>(
      context: context,
      useSafeArea: true,
      builder: (sheet) => SafeArea(
        child: ListView(
          shrinkWrap: true,
          children: [
            for (var index = 0; index < _candidates.length; index++)
              ListTile(
                key: Key('candidate_tab_$index'),
                title: Text('Look ${index + 1} · ${_candidates[index].title}'),
                selected: index == _selectedCandidateIndex,
                onTap: () => Navigator.pop(sheet, index),
              ),
          ],
        ),
      ),
    );
    if (mounted && selected != null) _selectCandidate(selected);
  }

  Future<void> _chooseSwapSlot(
    BuildContext context,
    OutfitRecommendation rec,
  ) async {
    final selected = await showModalBottomSheet<OutfitComponent>(
      context: context,
      useSafeArea: true,
      builder: (sheet) => SafeArea(
        child: ListView(
          shrinkWrap: true,
          children: [
            for (final item in rec.components)
              ListTile(
                title: Text(item.name),
                trailing: const Icon(Icons.swap_horiz),
                onTap: () => Navigator.pop(sheet, item),
              ),
          ],
        ),
      ),
    );
    if (mounted && selected != null) _handleReplaceSlot(selected);
  }

  Widget _buildStylingRationaleSection(
    BuildContext context,
    OutfitCandidate cand,
  ) {
    if (cand.stylingRationale.isEmpty) return const SizedBox.shrink();
    return FansiInsightCard(
      icon: Icons.lightbulb_rounded,
      title: 'Styling Rationale',
      body: cand.stylingRationale,
      accentColor: FansivibeColors.accentGold,
    );
  }

  Widget _buildStylingTipsSection(BuildContext context, OutfitCandidate cand) {
    if (cand.stylingTips.isEmpty) return const SizedBox.shrink();
    final theme = Theme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(
              Icons.style_outlined,
              size: 20,
              color: FansivibeColors.accentGold,
            ),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                'Practical Styling Tips',
                style: theme.textTheme.headlineMedium?.copyWith(
                  fontWeight: FontWeight.w600,
                  color: FansivibeColors.textPrimary,
                  fontSize: 20,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        ...cand.stylingTips.map(
          (tip) => Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(
                  Icons.arrow_right_rounded,
                  size: 20,
                  color: FansivibeColors.accentGold,
                ),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(
                    tip,
                    style: theme.textTheme.bodyMedium?.copyWith(
                      color: FansivibeColors.textSecondary,
                      height: 1.4,
                      fontSize: 13,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildImpactCard(BuildContext context, OutfitRecommendation rec) {
    return FansiInsightCard(
      icon: Icons.check_circle_outline_rounded,
      title: 'Rule-based Compatibility',
      body: rec.matchScore == null
          ? 'Compatibility unavailable'
          : '${compatibilityDisplayPoints(rec.matchScore)}/100 based on the outfit rules.',
      accentColor: FansivibeColors.accentGold,
    );
  }

  Widget _buildImprovementCard(BuildContext context, OutfitRecommendation rec) {
    return FansiInsightCard(
      icon: Icons.lightbulb_outline_rounded,
      title: 'Improvement Suggestion',
      body: rec.improvementSuggestion,
      accentColor: FansivibeColors.warning,
    );
  }

  Widget _buildComponentsSection(
    BuildContext context,
    OutfitRecommendation rec,
  ) {
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Outfit Components',
          style: theme.textTheme.headlineMedium?.copyWith(
            fontWeight: FontWeight.w600,
            color: FansivibeColors.textPrimary,
            fontSize: 22,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          '${rec.components.length} curated pieces',
          style: theme.textTheme.bodyMedium?.copyWith(
            color: FansivibeColors.textSecondary,
          ),
        ),
        const SizedBox(height: 14),
        ...rec.components.map(
          (component) => OutfitComponentCard(
            component: component,
            isPinned: _pinnedGarmentIds.contains(component.id),
            onTogglePin: () => _handleTogglePin(component.id),
            onReplace: () => _handleReplaceSlot(component),
          ),
        ),
      ],
    );
  }

  Widget _buildReasonsSection(BuildContext context, OutfitRecommendation rec) {
    final theme = Theme.of(context);
    final reasons = rec.displayReasons;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Why This Look Works',
          style: theme.textTheme.headlineMedium?.copyWith(
            fontWeight: FontWeight.w600,
            color: FansivibeColors.textPrimary,
            fontSize: 22,
          ),
        ),
        const SizedBox(height: 14),
        if (reasons.isEmpty)
          Text(
            'No grounded explanation available.',
            style: theme.textTheme.bodyMedium?.copyWith(
              color: FansivibeColors.textSecondary,
              height: 1.5,
            ),
          ),
        ...reasons.asMap().entries.map(
          (entry) => Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${entry.key + 1}.',
                  style: theme.textTheme.bodyLarge?.copyWith(
                    fontWeight: FontWeight.w600,
                    color: FansivibeColors.accentGold,
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    entry.value,
                    style: theme.textTheme.bodyMedium?.copyWith(
                      color: FansivibeColors.textPrimary,
                      height: 1.5,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildMetricsSection(BuildContext context, OutfitRecommendation rec) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        MetricCard(
          icon: Icons.palette_outlined,
          title: 'Color Harmony',
          description: rec.colorHarmony,
          accentColor: FansivibeColors.accentGold,
        ),
        MetricCard(
          icon: Icons.accessibility_new_rounded,
          title: 'Body Fit',
          description: rec.bodyFit,
          accentColor: FansivibeColors.accentGold,
        ),
        MetricCard(
          icon: Icons.event_outlined,
          title: 'Occasion',
          description: rec.occasionSummary,
          accentColor: FansivibeColors.success,
        ),
      ],
    );
  }

  Widget _buildActions(BuildContext context, {required bool busy}) {
    return Column(
      children: [
        FansiButton.secondary(
          label: _worn ? 'Worn Today' : 'Log Wear Today',
          icon: _worn ? Icons.check_circle_rounded : Icons.checkroom_rounded,
          onPressed: busy || _worn ? null : _handleLogWear,
        ),
        const SizedBox(height: 12),
        FansiButton.secondary(
          label: _regenerating ? 'Regenerating…' : 'Regenerate',
          icon: Icons.refresh_rounded,
          onPressed: busy ? null : _handleRegenerate,
        ),
        const SizedBox(height: 12),
        FansiButton.secondary(
          label: 'View Saved Outfits',
          icon: Icons.bookmark_outline_rounded,
          onPressed: () => context.pushNamed(RouteNames.profileSavedLooks),
        ),
        const SizedBox(height: 12),
        // Stage F0 mock try-on preview (Path B): component UUIDs travel
        // as labels only — test data, never genuine AI output.
        FansiButton.secondary(
          label: 'Try On (Test Preview)',
          icon: Icons.visibility_outlined,
          onPressed: busy
              ? null
              : () => context.pushNamed(
                  RouteNames.tryOn,
                  extra: {
                    'outfitSource': 'outfit',
                    'garmentIds': [for (final c in _rec.components) c.id],
                    'title': _rec.title,
                  },
                ),
        ),
      ],
    );
  }
}
