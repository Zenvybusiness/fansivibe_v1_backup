import 'package:fansivibe/shared/outfit_score/outfit_score.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/ensemble_wear_confirmation_sheet.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_widgets.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_models.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_panel.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_service.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/outfit_explanation/outfit_occasion_explanation.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_models.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_panel.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_service.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_models.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_panel.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_service.dart';
import 'package:fansivibe/shared/components/fansi_badge.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_error_view.dart';
import 'package:fansivibe/shared/components/fansi_loading_view.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/user_session.dart';

/// Dedicated Saved Look Detail Screen (Stage 2 P1-2).
///
/// Displays the complete ensemble, hydrated garments with actual thumbnails,
/// snapshot attributes, clear archived garment indicators, active wardrobe
/// navigation, and direct Log Wear Today action reusing the P0-1 workflow.
class SavedLookDetailsScreen extends StatefulWidget {
  const SavedLookDetailsScreen({
    this.look,
    this.savedLooksRepository,
    this.wardrobeRepository,
    this.outfitGuidanceServiceFactory,
    this.aestheticGuidanceServiceFactory,
    this.occasionGuidanceServiceFactory,
    super.key,
  });

  /// The saved look to display.
  final SavedLookItem? look;

  /// Optional repository override for tests.
  final SavedLooksRepository? savedLooksRepository;

  /// Optional wardrobe repository override for wear logging.
  final WardrobeRepository? wardrobeRepository;

  /// Optional K11 outfit-guidance service factory. Production supplies none.
  final OutfitGuidanceService Function()? outfitGuidanceServiceFactory;

  /// Optional K12 aesthetic-guidance service factory. Production supplies none.
  final AestheticGuidanceService Function()? aestheticGuidanceServiceFactory;

  /// Optional K13 occasion-guidance service factory. Production supplies none.
  final OccasionGuidanceService Function()? occasionGuidanceServiceFactory;

  @override
  State<SavedLookDetailsScreen> createState() => _SavedLookDetailsScreenState();
}

class _SavedLookDetailsScreenState extends State<SavedLookDetailsScreen> {
  late final SavedLooksRepository _savedLooksRepository;
  late final WardrobeRepository _wardrobeRepository;
  OutfitGuidanceService? _outfitGuidanceService;
  AestheticGuidanceService? _aestheticGuidanceService;
  OccasionGuidanceService? _occasionGuidanceService;

  static final RegExp _uuidRegex = RegExp(
    r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$',
  );

  bool _isDeleting = false;
  bool _isWornToday = false;

  @override
  void initState() {
    super.initState();
    _savedLooksRepository =
        widget.savedLooksRepository ?? SavedLooksRepositoryImpl();
    _wardrobeRepository = widget.wardrobeRepository ?? WardrobeRepositoryImpl();
    _outfitGuidanceService = widget.outfitGuidanceServiceFactory?.call();
    _aestheticGuidanceService = widget.aestheticGuidanceServiceFactory?.call();
    _occasionGuidanceService = widget.occasionGuidanceServiceFactory?.call();
  }

  @override
  void dispose() {
    _outfitGuidanceService?.dispose();
    _aestheticGuidanceService?.dispose();
    _occasionGuidanceService?.dispose();
    super.dispose();
  }

  String get _eyebrow {
    return switch (widget.look?.sourceContext) {
      'grooming' => 'GROOMING LOOK',
      'hairstyle' => 'HAIRSTYLE LOOK',
      'outfit' => 'OUTFIT LOOK',
      _ => 'SAVED LOOK',
    };
  }

  Future<void> _handleLogWearToday() async {
    final look = widget.look;
    if (look == null) return;

    if (isGuestUser || !AuthSession.isAuthenticated) {
      promptGuestSignIn(
        context,
        action: 'Sign in to log wears. Browsing stays free.',
      );
      return;
    }

    final activeGarments =
        look.items?.where((item) => !item.isArchived).toList() ?? [];

    if (activeGarments.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Cannot log wear: all ensemble pieces have been archived.',
          ),
        ),
      );
      return;
    }

    final ensembleGarments = activeGarments
        .map(
          (g) => EnsembleWearGarment(
            id: g.id,
            name: g.name,
            category: g.category,
            color: g.color,
            material: g.material,
          ),
        )
        .toList();

    final result = await showEnsembleWearConfirmationSheet(
      context: context,
      outfitTitle: look.title.isNotEmpty ? look.title : 'Saved Ensemble',
      garments: ensembleGarments,
      wardrobeRepository: _wardrobeRepository,
    );

    if (result != null && mounted) {
      setState(() {
        _isWornToday = true;
      });
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Look successfully logged as worn today!'),
          backgroundColor: FansivibeColors.accentGold,
        ),
      );
    }
  }

  Future<void> _handleDelete() async {
    final look = widget.look;
    if (look == null || _isDeleting) return;

    if (isGuestUser || !AuthSession.isAuthenticated) {
      promptGuestSignIn(
        context,
        action: 'Sign in to manage saved looks. Browsing stays free.',
      );
      return;
    }

    final shouldDelete = await showDialog<bool?>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Delete Saved Look'),
        content: Text('Are you sure you want to remove "${look.title}"?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );
    if (shouldDelete != true || !mounted) return;

    setState(() => _isDeleting = true);
    SavedLookDeleteOutcome? outcome;
    try {
      outcome = await _savedLooksRepository.deleteSavedLook(id: look.id);
    } catch (_) {
      outcome = null;
    }
    if (!mounted) return;

    if (outcome == SavedLookDeleteOutcome.deleted ||
        outcome == SavedLookDeleteOutcome.alreadyGone) {
      UserSession.notifySavedLooksChanged();
      if (outcome == SavedLookDeleteOutcome.alreadyGone) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Look was already removed')),
        );
      }
      if (Navigator.of(context).canPop()) {
        Navigator.of(context).pop(true);
      }
      return;
    }

    setState(() => _isDeleting = false);
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Could not remove saved look. Please retry.'),
      ),
    );
  }

  void _onGarmentTap(HydratedGarmentItem garment) {
    if (garment.isArchived) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('This piece was removed from your wardrobe.'),
          duration: Duration(seconds: 2),
        ),
      );
      return;
    }

    context.pushNamed(RouteNames.wardrobeItemDetails, extra: garment.id);
  }

  Widget _buildGarmentCard(HydratedGarmentItem garment) {
    return Container(
      margin: const EdgeInsets.only(bottom: FansivibeSpacing.md),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.mdBorder,
        border: Border.all(
          color: garment.isArchived
              ? FansivibeColors.outlineVariant.withValues(alpha: 0.3)
              : Colors.transparent,
        ),
      ),
      child: Material(
        color: Colors.transparent,
        borderRadius: FansivibeRadius.mdBorder,
        child: InkWell(
          borderRadius: FansivibeRadius.mdBorder,
          onTap: () => _onGarmentTap(garment),
          child: Padding(
            padding: const EdgeInsets.all(FansivibeSpacing.md),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                ClipRRect(
                  borderRadius: FansivibeRadius.smBorder,
                  child: SizedBox(
                    width: 72,
                    height: 72,
                    child: Stack(
                      fit: StackFit.expand,
                      children: [
                        WardrobeItemImage(
                          item: garment.toWardrobeItemData(),
                          iconSize: 28,
                        ),
                        if (garment.isArchived)
                          Container(
                            color: FansivibeColors.surface.withValues(
                              alpha: 0.45,
                            ),
                          ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(width: FansivibeSpacing.md),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              garment.name,
                              style: FansivibeTypography.bodyLargeWithFamily
                                  .copyWith(
                                    color: garment.isArchived
                                        ? FansivibeColors.textSecondary
                                        : FansivibeColors.textPrimary,
                                    fontWeight: FontWeight.w600,
                                  ),
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                          if (garment.isFavorite) ...[
                            const SizedBox(width: 6),
                            const Icon(
                              Icons.favorite_rounded,
                              size: 16,
                              color: FansivibeColors.accentGold,
                            ),
                          ],
                        ],
                      ),
                      const SizedBox(height: 4),
                      Row(
                        children: [
                          Text(
                            garment.category.toUpperCase(),
                            style: FansivibeTypography.labelSmallWithFamily
                                .copyWith(
                                  color: FansivibeColors.textSecondary,
                                  letterSpacing: 0.8,
                                ),
                          ),
                          if (garment.color.isNotEmpty) ...[
                            Text(
                              ' • ',
                              style: FansivibeTypography.labelSmallWithFamily
                                  .copyWith(
                                    color: FansivibeColors.textSecondary
                                        .withValues(alpha: 0.6),
                                  ),
                            ),
                            Text(
                              garment.color,
                              style: FansivibeTypography.labelSmallWithFamily
                                  .copyWith(
                                    color: FansivibeColors.textSecondary,
                                  ),
                            ),
                          ],
                          if (garment.material != null &&
                              garment.material!.isNotEmpty) ...[
                            Text(
                              ' • ',
                              style: FansivibeTypography.labelSmallWithFamily
                                  .copyWith(
                                    color: FansivibeColors.textSecondary
                                        .withValues(alpha: 0.6),
                                  ),
                            ),
                            Text(
                              garment.material!,
                              style: FansivibeTypography.labelSmallWithFamily
                                  .copyWith(
                                    color: FansivibeColors.textSecondary,
                                  ),
                            ),
                          ],
                        ],
                      ),
                      if (garment.reason != null &&
                          garment.reason!.isNotEmpty) ...[
                        const SizedBox(height: 6),
                        Text(
                          garment.reason!,
                          style: FansivibeTypography.bodyMediumWithFamily
                              .copyWith(
                                fontSize: 12,
                                color: FansivibeColors.textSecondary,
                                fontStyle: FontStyle.italic,
                              ),
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ],
                      if (garment.isArchived) ...[
                        const SizedBox(height: 8),
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: FansivibeSpacing.sm,
                            vertical: 3,
                          ),
                          decoration: BoxDecoration(
                            color: FansivibeColors.accentGold.withValues(
                              alpha: 0.15,
                            ),
                            borderRadius: FansivibeRadius.xsBorder,
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Icon(
                                Icons.archive_outlined,
                                size: 12,
                                color: FansivibeColors.accentGold,
                              ),
                              const SizedBox(width: 4),
                              Text(
                                'Archived piece (no longer in wardrobe)',
                                style: FansivibeTypography.labelSmallWithFamily
                                    .copyWith(
                                      color: FansivibeColors.accentGold,
                                      fontWeight: FontWeight.w600,
                                    ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                if (!garment.isArchived) ...[
                  const SizedBox(width: FansivibeSpacing.sm),
                  Icon(
                    Icons.chevron_right_rounded,
                    color: FansivibeColors.textSecondary.withValues(alpha: 0.6),
                    size: 20,
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final look = widget.look;
    if (look == null) {
      return Scaffold(
        backgroundColor: FansivibeColors.surface,
        appBar: AppBar(
          backgroundColor: FansivibeColors.surface,
          elevation: 0,
          leading: IconButton(
            icon: const Icon(Icons.arrow_back_rounded),
            onPressed: () => Navigator.of(context).pop(),
          ),
        ),
        body: const Center(child: Text('Saved look details not available.')),
      );
    }

    final score = savedCompatibilityPoints(look.snapshot, look.sourceContext);
    final items = look.items ?? const [];
    final rawReasons =
        (look.snapshot['reasons'] as List<dynamic>?)
            ?.map((e) => e.toString())
            .toList() ??
        const <String>[];
    final explanation = OutfitOccasionExplanation.tryParse(
      look.snapshot['occasionExplanation'],
    );
    final reasons = OutfitOccasionExplanation.legacyReasons(rawReasons)
        .where((reason) => reason != explanation?.summary)
        .toList();
    final occasion = OutfitOccasionExplanation.savedSummary(look.snapshot);
    final colorHarmony = look.snapshot['colorHarmony'] as String?;

    final activeGarments = items.where((g) => !g.isArchived).toList();
    final canLogWear = activeGarments.isNotEmpty && !_isWornToday;

    return Scaffold(
      backgroundColor: FansivibeColors.surface,
      appBar: AppBar(
        backgroundColor: FansivibeColors.surface,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_rounded),
          onPressed: () => Navigator.of(context).pop(),
        ),
        title: Text(
          _eyebrow,
          style: FansivibeTypography.labelMediumWithFamily.copyWith(
            color: FansivibeColors.textSecondary,
            letterSpacing: 1.2,
          ),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.delete_outline_rounded),
            tooltip: 'Remove Look',
            onPressed: _isDeleting ? null : _handleDelete,
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(
          horizontal: FansivibeSpacing.lg,
          vertical: FansivibeSpacing.md,
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Title & Score Header
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        look.title.isNotEmpty ? look.title : 'Untitled Look',
                        style: FansivibeTypography.headlineMediumWithFamily,
                      ),
                      Text(
                        'Saved ${look.createdAt.toIso8601String()} · Source ${look.sourceContext ?? 'unknown'} · ${look.selectedItemIds.isEmpty ? 'No recorded selection' : 'Selected items recorded'}',
                        style: FansivibeTypography.bodyMediumWithFamily,
                      ),
                      const Text('Confirmation and confidence are not recorded for this saved look. Use Delete to remove the saved record.'),
                      if (look.sourceRunId != null) ...[
                        const SizedBox(height: 4),
                        Text(
                          'From run ${look.sourceRunId}',
                          style: FansivibeTypography.bodyMediumWithFamily
                              .copyWith(
                                fontSize: 12,
                                color: FansivibeColors.textSecondary,
                              ),
                        ),
                      ],
                    ],
                  ),
                ),
                if (score != null) ...[
                  const SizedBox(width: FansivibeSpacing.md),
                  FansiBadge(score: score, label: 'Saved compatibility $score/100'),
                ],
              ],
            ),
            const SizedBox(height: FansivibeSpacing.lg),

            // Style notes / Occasion chips
            if (occasion.isNotEmpty || colorHarmony != null) ...[
              Wrap(
                spacing: FansivibeSpacing.sm,
                runSpacing: FansivibeSpacing.sm,
                children: [
                  if (occasion.isNotEmpty)
                    Chip(
                      backgroundColor: FansivibeColors.surfaceContainerLow,
                      label: Text(
                        occasion,
                        style: FansivibeTypography.labelMediumWithFamily
                            .copyWith(color: FansivibeColors.textPrimary),
                      ),
                      side: BorderSide.none,
                    ),
                  if (colorHarmony != null)
                    Chip(
                      backgroundColor: FansivibeColors.surfaceContainerLow,
                      label: Text(
                        colorHarmony,
                        style: FansivibeTypography.labelMediumWithFamily
                            .copyWith(color: FansivibeColors.textPrimary),
                      ),
                      side: BorderSide.none,
                    ),
                ],
              ),
              const SizedBox(height: FansivibeSpacing.lg),
            ],

            if (_aestheticGuidanceService != null) ...[
              Builder(
                builder: (context) {
                  final isOwnedSavedOutfit =
                      AuthSession.isAuthenticated &&
                      (look.sourceContext == 'outfit' ||
                          look.sourceContext == 'daily');
                  final useSavedLookRef =
                      isOwnedSavedOutfit && _uuidRegex.hasMatch(look.id);
                  return AestheticGuidancePanel(
                    service: _aestheticGuidanceService!,
                    title: 'Saved Look Aesthetic Guidance',
                    subtitle: 'COHERENCE / TEMPORARY REFINEMENT',
                    extraLimitations: const [
                      'Saving a look does not automatically mean you own, prefer, or wore all pieces.',
                    ],
                    request: AestheticGuidanceRequest(
                      purpose: AestheticPurpose.outfitEvaluation,
                      sourceContext: 'saved_look',
                      items: [
                        if (!useSavedLookRef)
                          for (final item
                              in look.items ?? const <HydratedGarmentItem>[])
                            AestheticItemInput(
                              itemId: item.id,
                              name: item.name,
                              category: item.category,
                              color: item.color,
                              material: item.material,
                              fit: item.fit,
                              owned: isOwnedSavedOutfit ? true : null,
                              source: 'request',
                            ),
                      ],
                      recordReferences: [
                        if (useSavedLookRef)
                          AestheticRecordReference(
                            kind: 'saved_look',
                            recordId: look.id,
                          ),
                      ],
                    ),
                  );
                },
              ),
              const SizedBox(height: FansivibeSpacing.lg),
            ],

            // Reasons section
            if (reasons.isNotEmpty) ...[
              Container(
                padding: const EdgeInsets.all(FansivibeSpacing.md),
                decoration: BoxDecoration(
                  color: FansivibeColors.surfaceContainerLowest,
                  borderRadius: FansivibeRadius.mdBorder,
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'WHY THIS WORKS',
                      style: FansivibeTypography.labelSmallWithFamily.copyWith(
                        color: FansivibeColors.accentGold,
                        letterSpacing: 1.0,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: FansivibeSpacing.sm),
                    for (final reason in reasons)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 4),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              '• ',
                              style: FansivibeTypography.bodyMediumWithFamily
                                  .copyWith(color: FansivibeColors.accentGold),
                            ),
                            Expanded(
                              child: Text(
                                reason,
                                style: FansivibeTypography.bodyMediumWithFamily
                                    .copyWith(
                                      color: FansivibeColors.textSecondary,
                                      height: 1.4,
                                    ),
                              ),
                            ),
                          ],
                        ),
                      ),
                  ],
                ),
              ),
              const SizedBox(height: FansivibeSpacing.xl),
            ],

            // Garments Header
            Row(
              children: [
                Text(
                  'Ensemble Pieces',
                  style: FansivibeTypography.titleLargeWithFamily,
                ),
                const SizedBox(width: FansivibeSpacing.sm),
                Text(
                  '(${items.length})',
                  style: FansivibeTypography.titleLargeWithFamily.copyWith(
                    color: FansivibeColors.textSecondary,
                  ),
                ),
              ],
            ),
            const SizedBox(height: FansivibeSpacing.md),

            // Garments List
            if (items.isEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(
                  vertical: FansivibeSpacing.lg,
                ),
                child: Text(
                  'No garment items recorded in this saved look.',
                  style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                    color: FansivibeColors.textSecondary,
                  ),
                ),
              )
            else
              for (final garment in items) _buildGarmentCard(garment),

            const SizedBox(height: FansivibeSpacing.xl),

            // Actions
            if (look.sourceContext == 'outfit' ||
                look.sourceContext == 'daily') ...[
              FansiButton.primary(
                label: _isWornToday ? 'Worn Today ✓' : 'Log Wear Today',
                icon: Icons.checkroom_rounded,
                onPressed: canLogWear ? _handleLogWearToday : null,
              ),
              const SizedBox(height: FansivibeSpacing.md),
            ],

            if (_outfitGuidanceService != null) ...[
              Builder(
                builder: (context) {
                  final isOwnedSavedOutfit =
                      AuthSession.isAuthenticated &&
                      (look.sourceContext == 'outfit' ||
                          look.sourceContext == 'daily');
                  final useSavedLookRef =
                      isOwnedSavedOutfit && _uuidRegex.hasMatch(look.id);
                  return OutfitGuidancePanel(
                    service: _outfitGuidanceService!,
                    request: OutfitGuidanceRequest(
                      sourceContext: 'saved_look',
                      featureContext: 'saved_look_details',
                      currentItems: [
                        if (!useSavedLookRef)
                          for (final item
                              in look.items ?? const <HydratedGarmentItem>[])
                            OutfitItemInput(
                              itemId: item.id,
                              name: item.name,
                              category: item.category,
                              color: item.color,
                              material: item.material,
                              fit: item.fit,
                              fitConfidence: item.fitConfidence,
                              owned: isOwnedSavedOutfit ? true : null,
                              source: 'request',
                            ),
                      ],
                      references: [
                        if (useSavedLookRef)
                          OutfitRecordReference(
                            kind: 'saved_look',
                            id: look.id,
                          ),
                      ],
                    ),
                  );
                },
              ),
              const SizedBox(height: FansivibeSpacing.lg),
            ],

            if (_aestheticGuidanceService != null) ...[
              Builder(
                builder: (context) {
                  final isOwnedSavedOutfit =
                      AuthSession.isAuthenticated &&
                      (look.sourceContext == 'outfit' ||
                          look.sourceContext == 'daily');
                  final useSavedLookRef =
                      isOwnedSavedOutfit && _uuidRegex.hasMatch(look.id);
                  return AestheticGuidancePanel(
                    service: _aestheticGuidanceService!,
                    title: 'Saved Look Aesthetic Guidance',
                    subtitle: 'COHERENCE / TEMPORARY REFINEMENT',
                    extraLimitations: const [
                      'Saving a look does not automatically mean you own, prefer, or wore all pieces.',
                    ],
                    request: AestheticGuidanceRequest(
                      purpose: AestheticPurpose.outfitEvaluation,
                      sourceContext: 'saved_look',
                      items: [
                        if (!useSavedLookRef)
                          for (final item
                              in look.items ?? const <HydratedGarmentItem>[])
                            AestheticItemInput(
                              itemId: item.id,
                              name: item.name,
                              category: item.category,
                              color: item.color,
                              material: item.material,
                              fit: item.fit,
                              owned: isOwnedSavedOutfit ? true : null,
                              source: 'request',
                            ),
                      ],
                      recordReferences: [
                        if (useSavedLookRef)
                          AestheticRecordReference(
                            kind: 'saved_look',
                            recordId: look.id,
                          ),
                      ],
                    ),
                  );
                },
              ),
              const SizedBox(height: FansivibeSpacing.lg),
            ],

            if (_occasionGuidanceService != null) ...[
              Builder(
                builder: (context) {
                  final isOwnedSavedOutfit =
                      AuthSession.isAuthenticated &&
                      (look.sourceContext == 'outfit' ||
                          look.sourceContext == 'daily');
                  final useSavedLookRef =
                      isOwnedSavedOutfit && _uuidRegex.hasMatch(look.id);
                  final occasion =
                      look.snapshot['selectedOccasion'] as String? ??
                      look.snapshot['occasion'] as String? ??
                      look.snapshot['occasionMatch'] as String?;
                  return OccasionGuidancePanel(
                    service: _occasionGuidanceService!,
                    request: OccasionGuidanceRequest(
                      purpose: OccasionPurpose.completeOutfitEvaluation,
                      sourceContext: 'saved_look',
                      occasion: occasion,
                      items: [
                        if (!useSavedLookRef)
                          for (final item
                              in look.items ?? const <HydratedGarmentItem>[])
                            OccasionTemporaryItem(
                              itemId: item.id,
                              name: item.name,
                              category: item.category,
                              material: item.material,
                              fit: item.fit,
                              colors: [if (item.color.isNotEmpty) item.color],
                              owned: isOwnedSavedOutfit ? true : null,
                              source: 'request',
                            ),
                      ],
                      recordReferences: [
                        if (useSavedLookRef)
                          OccasionRecordReference(
                            kind: 'saved_look',
                            recordId: look.id,
                          ),
                      ],
                    ),
                  );
                },
              ),
              const SizedBox(height: FansivibeSpacing.lg),
            ],

            FansiButton.secondary(
              label: 'Plan this look',
              icon: Icons.event_note_outlined,
              onPressed: () => context.pushNamed(
                RouteNames.profileMyPlans,
                extra: {'lookId': look.id, 'title': look.title},
              ),
            ),
            const SizedBox(height: FansivibeSpacing.md),
            FansiButton.tertiary(
              label: _isDeleting ? 'Removing…' : 'Remove from Saved Looks',
              onPressed: _isDeleting ? null : _handleDelete,
            ),
            const SizedBox(height: FansivibeSpacing.xxl),
          ],
        ),
      ),
    );
  }
}

/// Route-level hydrator: deep links and restarts carry only the backend id,
/// so details must fetch the authoritative row instead of trusting `extra`.
class SavedLookDetailsLoader extends StatefulWidget {
  const SavedLookDetailsLoader({
    required this.savedLookId,
    this.repository,
    this.outfitGuidanceServiceFactory,
    this.aestheticGuidanceServiceFactory,
    this.occasionGuidanceServiceFactory,
    super.key,
  });

  final String savedLookId;
  final SavedLooksRepository? repository;
  final OutfitGuidanceService Function()? outfitGuidanceServiceFactory;
  final AestheticGuidanceService Function()? aestheticGuidanceServiceFactory;
  final OccasionGuidanceService Function()? occasionGuidanceServiceFactory;

  @override
  State<SavedLookDetailsLoader> createState() => _SavedLookDetailsLoaderState();
}

class _SavedLookDetailsLoaderState extends State<SavedLookDetailsLoader> {
  late final SavedLooksRepository _repository;
  SavedLookItem? _look;
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _repository = widget.repository ?? SavedLooksRepositoryImpl();
    _load();
  }

  Future<void> _load() async {
    SavedLookItem? look;
    try {
      look = await _repository.getSavedLook(id: widget.savedLookId);
    } catch (_) {
      look = null;
    }
    if (!mounted) return;
    setState(() {
      _look = look;
      _isLoading = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading) {
      return Scaffold(
        appBar: AppBar(title: const Text('Saved Look')),
        body: const FansiLoadingView(message: 'Loading saved look…'),
      );
    }
    if (_look == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Saved Look')),
        body: FansiErrorView(
          message: 'This saved look is no longer available.',
          onRetry: () {
            setState(() => _isLoading = true);
            _load();
          },
        ),
      );
    }
    return SavedLookDetailsScreen(
      look: _look,
      savedLooksRepository: _repository,
      outfitGuidanceServiceFactory: widget.outfitGuidanceServiceFactory,
      aestheticGuidanceServiceFactory: widget.aestheticGuidanceServiceFactory,
      occasionGuidanceServiceFactory: widget.occasionGuidanceServiceFactory,
    );
  }
}
