import 'package:fansivibe/shared/outfit_score/outfit_score.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/domain/wardrobe_styling_context.dart';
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
  final int _account = AuthSession.authVersion.value;

  @override
  void initState() {
    super.initState();
    _savedLooksRepository =
        widget.savedLooksRepository ?? SavedLooksRepositoryImpl();
    _wardrobeRepository = widget.wardrobeRepository ?? WardrobeRepositoryImpl();
    _outfitGuidanceService = widget.outfitGuidanceServiceFactory?.call();
    _aestheticGuidanceService = widget.aestheticGuidanceServiceFactory?.call();
    _occasionGuidanceService = widget.occasionGuidanceServiceFactory?.call();
    AuthSession.authVersion.addListener(_onAuthChanged);
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAuthChanged);
    _outfitGuidanceService?.dispose();
    _aestheticGuidanceService?.dispose();
    _occasionGuidanceService?.dispose();
    super.dispose();
  }

  void _onAuthChanged() {
    if (mounted) setState(() => _isDeleting = false);
  }

  String get _eyebrow {
    if (widget.look?.sourceContext == 'grooming') {
      final kind = widget.look?.snapshot['advisorKind'];
      if (kind == 'beard') return 'BEARD LOOK';
      if (kind == 'grooming') return 'GROOMING ROUTINE';
      return 'GROOMING LOOK';
    }
    return switch (widget.look?.sourceContext) {
      'hairstyle' => 'HAIRSTYLE LOOK',
      'outfit' => 'OUTFIT LOOK',
      _ => 'SAVED LOOK',
    };
  }

  String? _fullOutfitId(SavedLookItem look) {
    if (look.sourceContext != 'outfit' &&
        look.sourceContext != 'daily') {
      return null;
    }
    if (!_uuidRegex.hasMatch(look.id)) return null;
    final snapshotIds = look.selectedItemIds;
    if (snapshotIds.isEmpty ||
        snapshotIds.any((id) => !_uuidRegex.hasMatch(id))) {
      return null;
    }
    final items = look.items;
    if (items == null) return null;
    final expected = snapshotIds.toSet();
    if (expected.length != snapshotIds.length) return null;
    final seen = <String>{};
    for (final item in items) {
      if (item.isArchived || !expected.remove(item.id)) return null;
      seen.add(item.id);
    }
    return expected.isEmpty && seen.length == snapshotIds.length
        ? look.id
        : null;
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

    final authVersion = AuthSession.authVersion.value;
    final result = await showEnsembleWearConfirmationSheet(
      context: context,
      outfitTitle: look.title.isNotEmpty ? look.title : 'Saved Ensemble',
      garments: ensembleGarments,
      wardrobeRepository: _wardrobeRepository,
      savedLookId: _fullOutfitId(look),
    );

    if (result != null &&
        mounted &&
        authVersion == AuthSession.authVersion.value) {
      UserSession.notifySavedLooksChanged();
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

    final authVersion = AuthSession.authVersion.value;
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
    if (shouldDelete != true ||
        !mounted ||
        authVersion != AuthSession.authVersion.value) {
      return;
    }

    setState(() => _isDeleting = true);
    SavedLookDeleteOutcome? outcome;
    try {
      outcome = await _savedLooksRepository.deleteSavedLook(id: look.id);
    } catch (_) {
      outcome = null;
    }
    if (!mounted || authVersion != AuthSession.authVersion.value) return;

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

  List<Widget> _buildBeardAdvisorDetails(Map<String, dynamic> snapshot) {
    final rawBeard = snapshot['beardAdvisorSnapshot'];
    final beard = rawBeard is Map<String, dynamic>
        ? rawBeard
        : rawBeard is Map
        ? Map<String, dynamic>.from(rawBeard)
        : null;
    if (beard == null) return _buildLegacyGroomingDetails(snapshot);
    final description = snapshot['description'] as String?;
    final assetPath = beard['assetPath'] as String?;
    final overallAppearance = beard['overallAppearance'] as String?;
    final rawRefinement = beard['refinement'];
    final refinement = rawRefinement is Map<String, dynamic>
        ? rawRefinement
        : rawRefinement is Map
        ? Map<String, dynamic>.from(rawRefinement)
        : null;
    final rawBarberGuide = beard['barberGuide'];
    final barberGuide = rawBarberGuide is Map<String, dynamic>
        ? rawBarberGuide
        : rawBarberGuide is Map
        ? Map<String, dynamic>.from(rawBarberGuide)
        : null;

    List<String> stringList(dynamic raw) {
      if (raw is List) {
        return raw.map((e) => e.toString()).where((s) => s.isNotEmpty).toList();
      }
      return const [];
    }

    Widget listCard(String title, List<String> entries) {
      if (entries.isEmpty) return const SizedBox.shrink();
      return Container(
        margin: const EdgeInsets.only(bottom: FansivibeSpacing.md),
        padding: const EdgeInsets.all(FansivibeSpacing.md),
        decoration: BoxDecoration(
          color: Theme.of(context).brightness == Brightness.light
              ? FansivibeColors.surfaceContainerLow
              : Theme.of(context).colorScheme.surfaceContainer,
          borderRadius: BorderRadius.circular(FansivibeRadius.md),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: FansivibeTypography.titleLargeWithFamily.copyWith(
                fontSize: 16,
              ),
            ),
            const SizedBox(height: FansivibeSpacing.sm),
            for (final item in entries)
              Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Text(
                  '• $item',
                  style: FansivibeTypography.bodyMediumWithFamily,
                ),
              ),
          ],
        ),
      );
    }

    return [
      if (assetPath != null && assetPath.isNotEmpty) ...[
        ClipRRect(
          borderRadius: BorderRadius.circular(FansivibeRadius.md),
          child: Image.asset(
            assetPath,
            key: const Key('saved_beard_visual_image'),
            height: 196,
            width: double.infinity,
            fit: BoxFit.cover,
            alignment: Alignment.center,
            errorBuilder: (_, _, _) => const SizedBox.shrink(),
          ),
        ),
        const SizedBox(height: FansivibeSpacing.md),
      ],
      if (description != null && description.isNotEmpty) ...[
        Text(description, style: FansivibeTypography.bodyMediumWithFamily),
        const SizedBox(height: FansivibeSpacing.sm),
      ],
      if (overallAppearance != null && overallAppearance.isNotEmpty) ...[
        Text(
          overallAppearance,
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            color: FansivibeColors.textSecondary,
          ),
        ),
        const SizedBox(height: FansivibeSpacing.md),
      ],
      if (refinement != null)
        listCard('Refined Beard Details', [
          if (refinement['length'] != null) 'Length: ${refinement['length']}',
          if (refinement['cheekLine'] != null)
            'Cheek line: ${refinement['cheekLine']}',
          if (refinement['neckline'] != null)
            'Neckline: ${refinement['neckline']}',
          if (refinement['sideburnTransition'] != null)
            'Sideburns: ${refinement['sideburnTransition']}',
          if (refinement['finish'] != null) 'Finish: ${refinement['finish']}',
        ]),
      listCard('Why This Suits You', stringList(snapshot['reasons'])),
      listCard('Trade-Offs', stringList(beard['tradeOffs'])),
      if (barberGuide != null) ...[
        listCard(
          'Barber Instructions',
          stringList(barberGuide['practicalInstructions']),
        ),
        listCard('What to Preserve', stringList(barberGuide['whatToPreserve'])),
        listCard('What to Change', stringList(barberGuide['whatToChange'])),
        listCard(
          'Maintenance Schedule',
          stringList(barberGuide['maintenanceSchedule']),
        ),
        listCard(
          'Confirm With Barber',
          stringList(barberGuide['confirmWithBarber']),
        ),
      ],
    ];
  }

  String _groomingAdjustmentKindLabel(dynamic rawKind) {
    switch (rawKind is String ? rawKind.trim() : '') {
      case 'consolidated':
        return 'Consolidated';
      case 'deferredToWeekly':
        return 'Deferred to weekly';
      case 'omittedForTimeBudget':
        return 'Omitted (Quick budget)';
      case 'omittedForSafety':
        return 'Omitted (safety)';
      default:
        return 'Routine adjustment';
    }
  }

  List<_ParsedGroomingAdjustment> _parseGroomingAdjustments(
    dynamic rawAdjustments,
  ) {
    if (rawAdjustments is! List) return const [];
    final parsed = <_ParsedGroomingAdjustment>[];
    for (final item in rawAdjustments) {
      if (item is! Map) continue;
      final title = item['title'] is String
          ? (item['title'] as String).trim()
          : '';
      final reason = item['reason'] is String
          ? (item['reason'] as String).trim()
          : '';
      if (title.isEmpty && reason.isEmpty) continue;
      parsed.add(
        _ParsedGroomingAdjustment(
          kindLabel: _groomingAdjustmentKindLabel(item['kind']),
          title: title,
          reason: reason,
        ),
      );
    }
    return parsed;
  }

  List<Widget> _buildGroomingRoutineDetails(Map<String, dynamic> snapshot) {
    final rawGrooming = snapshot['groomingAdvisorSnapshot'];
    final grooming = rawGrooming is Map<String, dynamic>
        ? rawGrooming
        : rawGrooming is Map
        ? Map<String, dynamic>.from(rawGrooming)
        : null;
    if (grooming == null) return _buildLegacyGroomingDetails(snapshot);
    final description = snapshot['description'] is String
        ? (snapshot['description'] as String).trim()
        : null;
    final safety = grooming['safetyDisclaimer'] is String
        ? (grooming['safetyDisclaimer'] as String).trim()
        : null;
    final limitationNote = grooming['limitationNote'] is String
        ? (grooming['limitationNote'] as String).trim()
        : null;
    final adjustments = _parseGroomingAdjustments(
      grooming['budgetAdjustments'],
    );
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final secondaryColor = isLight
        ? FansivibeColors.textSecondary
        : theme.colorScheme.onSurfaceVariant;

    List<Widget> buildStepSection(String title, dynamic rawSteps) {
      if (rawSteps is! List || rawSteps.isEmpty) return const [];
      return [
        Container(
          margin: const EdgeInsets.only(bottom: FansivibeSpacing.md),
          padding: const EdgeInsets.all(FansivibeSpacing.md),
          decoration: BoxDecoration(
            color: Theme.of(context).brightness == Brightness.light
                ? FansivibeColors.surfaceContainerLow
                : Theme.of(context).colorScheme.surfaceContainer,
            borderRadius: BorderRadius.circular(FansivibeRadius.md),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: FansivibeTypography.titleLargeWithFamily.copyWith(
                  fontSize: 16,
                ),
              ),
              const SizedBox(height: FansivibeSpacing.sm),
              for (final step
                  in rawSteps.whereType<Map<dynamic, dynamic>>()) ...[
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (step['visualAssetPath'] is String &&
                        (step['visualAssetPath'] as String).isNotEmpty) ...[
                      ClipRRect(
                        borderRadius: BorderRadius.circular(FansivibeRadius.sm),
                        child: Image.asset(
                          step['visualAssetPath'] as String,
                          width: 48,
                          height: 48,
                          fit: BoxFit.cover,
                          errorBuilder: (_, _, _) => const SizedBox.shrink(),
                        ),
                      ),
                      const SizedBox(width: FansivibeSpacing.sm),
                    ],
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            step['title']?.toString() ?? '',
                            style: FansivibeTypography.bodyMediumWithFamily
                                .copyWith(fontWeight: FontWeight.w600),
                          ),
                          if (step['instructions'] != null)
                            Text(
                              step['instructions'].toString(),
                              style: FansivibeTypography.bodyMediumWithFamily,
                            ),
                        ],
                      ),
                    ),
                  ],
                ),
                if (step['frequency'] != null)
                  Text(
                    'Frequency: ${step['frequency']}',
                    style: FansivibeTypography.labelSmallWithFamily.copyWith(
                      color: secondaryColor,
                    ),
                  ),
                if (step['productCategory'] != null)
                  Text(
                    'Category: ${step['productCategory']}',
                    style: FansivibeTypography.labelSmallWithFamily.copyWith(
                      color: secondaryColor,
                    ),
                  ),
                const SizedBox(height: FansivibeSpacing.sm),
              ],
            ],
          ),
        ),
      ];
    }

    return [
      if (description != null && description.isNotEmpty) ...[
        Text(description, style: FansivibeTypography.bodyMediumWithFamily),
        const SizedBox(height: FansivibeSpacing.md),
      ],
      ...buildStepSection('Daily Routine', grooming['dailySteps']),
      ...buildStepSection('Weekly Routine', grooming['weeklySteps']),
      ...buildStepSection('Monthly Upkeep', grooming['monthlySteps']),
      if (adjustments.isNotEmpty ||
          (limitationNote != null && limitationNote.isNotEmpty))
        Container(
          key: const Key('saved_grooming_disclosure_card'),
          margin: const EdgeInsets.only(bottom: FansivibeSpacing.md),
          padding: const EdgeInsets.all(FansivibeSpacing.md),
          decoration: BoxDecoration(
            color: isLight
                ? FansivibeColors.surfaceContainerLow
                : theme.colorScheme.surfaceContainer,
            borderRadius: BorderRadius.circular(FansivibeRadius.md),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                adjustments.isNotEmpty
                    ? 'Routine Scope & Budget Disclosures'
                    : 'Routine Scope Notes',
                style: FansivibeTypography.titleLargeWithFamily.copyWith(
                  fontSize: 16,
                ),
              ),
              const SizedBox(height: FansivibeSpacing.sm),
              if (limitationNote != null && limitationNote.isNotEmpty) ...[
                Text(
                  limitationNote,
                  style: FansivibeTypography.bodyMediumWithFamily,
                ),
                if (adjustments.isNotEmpty)
                  const SizedBox(height: FansivibeSpacing.sm),
              ],
              for (final adj in adjustments)
                Padding(
                  padding: const EdgeInsets.only(bottom: FansivibeSpacing.xs),
                  child: Text.rich(
                    TextSpan(
                      style: FansivibeTypography.bodyMediumWithFamily,
                      children: [
                        TextSpan(
                          text: '• ${adj.kindLabel}: ',
                          style: TextStyle(
                            fontWeight: FontWeight.w600,
                            color: theme.colorScheme.primary,
                          ),
                        ),
                        if (adj.title.isNotEmpty)
                          TextSpan(
                            text: adj.reason.isNotEmpty
                                ? '${adj.title} — '
                                : adj.title,
                            style: const TextStyle(fontWeight: FontWeight.w600),
                          ),
                        if (adj.reason.isNotEmpty) TextSpan(text: adj.reason),
                      ],
                    ),
                  ),
                ),
            ],
          ),
        ),
      if (safety != null && safety.isNotEmpty)
        Text(
          safety,
          style: FansivibeTypography.labelSmallWithFamily.copyWith(
            color: secondaryColor,
          ),
        ),
    ];
  }

  List<Widget> _buildLegacyGroomingDetails(Map<String, dynamic> snapshot) {
    final description = snapshot['description'] is String
        ? (snapshot['description'] as String).trim()
        : '';
    final stylingTips = snapshot['stylingTips'] is String
        ? (snapshot['stylingTips'] as String).trim()
        : '';
    final maintenance = snapshot['maintenance'] is String
        ? (snapshot['maintenance'] as String).trim()
        : '';
    final rawBestFor = snapshot['bestFor'];
    final bestFor = rawBestFor is List
        ? rawBestFor
              .map((e) => e.toString().trim())
              .where((s) => s.isNotEmpty)
              .toList()
        : rawBestFor is String && rawBestFor.trim().isNotEmpty
        ? [rawBestFor.trim()]
        : const <String>[];
    final hasReasons =
        snapshot['reasons'] is List && (snapshot['reasons'] as List).isNotEmpty;

    Widget infoCard(String title, Widget child) {
      return Container(
        margin: const EdgeInsets.only(bottom: FansivibeSpacing.md),
        padding: const EdgeInsets.all(FansivibeSpacing.md),
        decoration: BoxDecoration(
          color: Theme.of(context).brightness == Brightness.light
              ? FansivibeColors.surfaceContainerLow
              : Theme.of(context).colorScheme.surfaceContainer,
          borderRadius: BorderRadius.circular(FansivibeRadius.md),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: FansivibeTypography.titleLargeWithFamily.copyWith(
                fontSize: 16,
              ),
            ),
            const SizedBox(height: FansivibeSpacing.sm),
            child,
          ],
        ),
      );
    }

    final widgets = <Widget>[
      if (description.isNotEmpty) ...[
        Text(description, style: FansivibeTypography.bodyMediumWithFamily),
        const SizedBox(height: FansivibeSpacing.md),
      ],
      if (stylingTips.isNotEmpty)
        infoCard(
          'Styling Tips',
          Text(stylingTips, style: FansivibeTypography.bodyMediumWithFamily),
        ),
      if (maintenance.isNotEmpty)
        infoCard(
          'Maintenance',
          Text(maintenance, style: FansivibeTypography.bodyMediumWithFamily),
        ),
      if (bestFor.isNotEmpty)
        infoCard(
          'Best For',
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              for (final item in bestFor)
                Padding(
                  padding: const EdgeInsets.only(bottom: 4),
                  child: Text(
                    '• $item',
                    style: FansivibeTypography.bodyMediumWithFamily,
                  ),
                ),
            ],
          ),
        ),
    ];

    if (widgets.isEmpty && !hasReasons) {
      widgets.add(
        Container(
          margin: const EdgeInsets.only(bottom: FansivibeSpacing.md),
          padding: const EdgeInsets.all(FansivibeSpacing.md),
          decoration: BoxDecoration(
            color: Theme.of(context).brightness == Brightness.light
                ? FansivibeColors.surfaceContainerLow
                : Theme.of(context).colorScheme.surfaceContainer,
            borderRadius: BorderRadius.circular(FansivibeRadius.md),
          ),
          child: Text(
            'Saved grooming details are not available for this record.',
            style: FansivibeTypography.bodyMediumWithFamily.copyWith(
              color: FansivibeColors.textSecondary,
            ),
          ),
        ),
      );
    }
    return widgets;
  }

  String _formatAdvisorShareText(SavedLookItem look) {
    final buf = StringBuffer(look.title.isNotEmpty ? look.title : 'Saved Look');
    final kind = look.snapshot['advisorKind'];
    if (kind == 'beard') {
      final rawBeard = look.snapshot['beardAdvisorSnapshot'];
      final beard = rawBeard is Map
          ? Map<String, dynamic>.from(rawBeard)
          : null;
      final description = look.snapshot['description'] as String?;
      if (description != null && description.isNotEmpty) {
        buf
          ..writeln()
          ..writeln(description);
      }
      final overall = beard?['overallAppearance'] as String?;
      if (overall != null && overall.isNotEmpty) {
        buf
          ..writeln()
          ..writeln(overall);
      }
      final rawGuide = beard?['barberGuide'];
      final guide = rawGuide is Map
          ? Map<String, dynamic>.from(rawGuide)
          : null;
      void writeSection(String header, dynamic raw) {
        if (raw is! List || raw.isEmpty) return;
        buf
          ..writeln()
          ..writeln('$header:');
        for (final item in raw) {
          final text = item.toString().trim();
          if (text.isNotEmpty) buf.writeln('- $text');
        }
      }

      if (guide != null) {
        writeSection('Barber Instructions', guide['practicalInstructions']);
        writeSection('What to Preserve', guide['whatToPreserve']);
        writeSection('What to Change', guide['whatToChange']);
        writeSection('Maintenance Schedule', guide['maintenanceSchedule']);
        writeSection('Confirm With Barber', guide['confirmWithBarber']);
      }
    } else if (kind == 'grooming') {
      final rawGrooming = look.snapshot['groomingAdvisorSnapshot'];
      final grooming = rawGrooming is Map
          ? Map<String, dynamic>.from(rawGrooming)
          : null;
      final description = look.snapshot['description'] is String
          ? (look.snapshot['description'] as String).trim()
          : '';
      if (description.isNotEmpty) {
        buf
          ..writeln()
          ..writeln(description);
      }
      void writeSteps(String header, dynamic raw) {
        if (raw is! List || raw.isEmpty) return;
        buf
          ..writeln()
          ..writeln('$header:');
        for (final step in raw.whereType<Map<dynamic, dynamic>>()) {
          final title = step['title']?.toString().trim() ?? '';
          final instructions = step['instructions']?.toString().trim() ?? '';
          if (title.isNotEmpty || instructions.isNotEmpty) {
            buf.writeln(
              '- $title${instructions.isNotEmpty ? ': $instructions' : ''}',
            );
          }
        }
      }

      if (grooming != null) {
        writeSteps('Daily Routine', grooming['dailySteps']);
        writeSteps('Weekly Routine', grooming['weeklySteps']);
        writeSteps('Monthly Upkeep', grooming['monthlySteps']);

        final adjustments = _parseGroomingAdjustments(
          grooming['budgetAdjustments'],
        );
        if (adjustments.isNotEmpty) {
          buf
            ..writeln()
            ..writeln('Routine Adjustments & Omissions:');
          for (final adj in adjustments) {
            final detail = adj.title.isNotEmpty && adj.reason.isNotEmpty
                ? '${adj.title} — ${adj.reason}'
                : adj.title.isNotEmpty
                ? adj.title
                : adj.reason;
            buf.writeln('- ${adj.kindLabel}: $detail');
          }
        }

        final limitationNote = grooming['limitationNote'] is String
            ? (grooming['limitationNote'] as String).trim()
            : '';
        if (limitationNote.isNotEmpty) {
          buf
            ..writeln()
            ..writeln('Routine Scope & Limitations:')
            ..writeln(limitationNote);
        }

        final safetyDisclaimer = grooming['safetyDisclaimer'] is String
            ? (grooming['safetyDisclaimer'] as String).trim()
            : '';
        if (safetyDisclaimer.isNotEmpty) {
          buf
            ..writeln()
            ..writeln('Safety Disclaimer:')
            ..writeln(safetyDisclaimer);
        }
      }
    }
    return buf.toString();
  }

  Future<void> _handleShareAdvisorLook(SavedLookItem look) async {
    final text = _formatAdvisorShareText(look);
    try {
      await Clipboard.setData(ClipboardData(text: text));
      if (!mounted) return;
      final kind = look.snapshot['advisorKind'];
      final message = kind == 'beard'
          ? 'Beard look copied to clipboard so you can share it.'
          : 'Grooming routine copied to clipboard so you can share it.';
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(message)));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Could not copy to clipboard. Please try again.'),
        ),
      );
    }
  }

  List<Widget> _buildHairstyleDetails(Map<String, dynamic> snapshot) {
    final description = snapshot['description'] as String?;
    final overallAppearance = snapshot['overallAppearance'] as String?;
    final refinement = snapshot['refinement'] as Map<String, dynamic>?;
    final barberGuide = snapshot['barberGuide'] as Map<String, dynamic>?;
    final maintenance =
        (barberGuide?['maintenanceGuidance'] as String?) ??
        (snapshot['maintenance'] as String?);
    final stylingTips =
        (barberGuide?['stylingRoutine'] as String?) ??
        (snapshot['stylingTips'] as String?);

    List<String> stringList(dynamic raw) {
      if (raw is List) {
        return raw.map((e) => e.toString()).where((s) => s.isNotEmpty).toList();
      }
      return const [];
    }

    final instructions = stringList(barberGuide?['instructions']);
    final characteristics = stringList(barberGuide?['hairCharacteristics']);
    final preserved = stringList(barberGuide?['preservedPreferences']);
    final confirmWithBarber = stringList(barberGuide?['confirmWithBarber']);
    final tradeOffs = stringList(snapshot['tradeOffs']);

    Widget buildListCard(String title, List<String> entries) {
      return Container(
        margin: const EdgeInsets.only(bottom: FansivibeSpacing.md),
        padding: const EdgeInsets.all(FansivibeSpacing.md),
        decoration: BoxDecoration(
          color: Theme.of(context).brightness == Brightness.light
              ? FansivibeColors.surfaceContainerLow
              : Theme.of(context).colorScheme.surfaceContainer,
          borderRadius: BorderRadius.circular(FansivibeRadius.md),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: FansivibeTypography.titleLargeWithFamily.copyWith(
                fontSize: 16,
              ),
            ),
            const SizedBox(height: FansivibeSpacing.sm),
            for (final item in entries)
              Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Text(
                  '• $item',
                  style: FansivibeTypography.bodyMediumWithFamily,
                ),
              ),
          ],
        ),
      );
    }

    return [
      if (description != null && description.isNotEmpty) ...[
        Text(
          description,
          style: FansivibeTypography.bodyLargeWithFamily.copyWith(
            color: FansivibeColors.textSecondary,
          ),
        ),
        const SizedBox(height: FansivibeSpacing.md),
      ],
      if (overallAppearance != null && overallAppearance.isNotEmpty) ...[
        Text(
          overallAppearance,
          style: FansivibeTypography.bodyMediumWithFamily,
        ),
        const SizedBox(height: FansivibeSpacing.md),
      ],
      if (refinement != null && refinement.isNotEmpty) ...[
        Wrap(
          spacing: FansivibeSpacing.sm,
          runSpacing: FansivibeSpacing.sm,
          children: [
            if (refinement['topLengthLabel'] != null)
              Chip(label: Text('Top: ${refinement['topLengthLabel']}')),
            if (refinement['sideTransitionLabel'] != null)
              Chip(label: Text('Sides: ${refinement['sideTransitionLabel']}')),
            if (refinement['necklineLabel'] != null)
              Chip(label: Text('Neckline: ${refinement['necklineLabel']}')),
            if (refinement['finishLabel'] != null)
              Chip(label: Text('Finish: ${refinement['finishLabel']}')),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.md),
      ],
      if (instructions.isNotEmpty)
        buildListCard('Instructions for Your Barber', instructions),
      if (characteristics.isNotEmpty)
        buildListCard('Hair Characteristics', characteristics),
      if (preserved.isNotEmpty)
        buildListCard('Preserved Preferences', preserved),
      if (tradeOffs.isNotEmpty)
        buildListCard('Practical Trade-offs', tradeOffs),
      if (confirmWithBarber.isNotEmpty)
        buildListCard('Confirm With Your Barber', confirmWithBarber),
      if ((maintenance != null && maintenance.isNotEmpty) ||
          (stylingTips != null && stylingTips.isNotEmpty))
        Container(
          margin: const EdgeInsets.only(bottom: FansivibeSpacing.md),
          padding: const EdgeInsets.all(FansivibeSpacing.md),
          decoration: BoxDecoration(
            color: Theme.of(context).brightness == Brightness.light
                ? FansivibeColors.surfaceContainerLow
                : Theme.of(context).colorScheme.surfaceContainer,
            borderRadius: BorderRadius.circular(FansivibeRadius.md),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Maintenance & Styling Routine',
                style: FansivibeTypography.titleLargeWithFamily.copyWith(
                  fontSize: 16,
                ),
              ),
              if (maintenance != null && maintenance.isNotEmpty) ...[
                const SizedBox(height: FansivibeSpacing.sm),
                Text(
                  'Maintenance: $maintenance',
                  style: FansivibeTypography.bodyMediumWithFamily,
                ),
              ],
              if (stylingTips != null && stylingTips.isNotEmpty) ...[
                const SizedBox(height: 6),
                Text(
                  'Styling: $stylingTips',
                  style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                    color: FansivibeColors.textSecondary,
                  ),
                ),
              ],
            ],
          ),
        ),
    ];
  }

  Widget _buildGarmentCard(HydratedGarmentItem garment) {
    return Container(
      margin: const EdgeInsets.only(bottom: FansivibeSpacing.md),
      decoration: BoxDecoration(
        color: Theme.of(context).brightness == Brightness.light
            ? FansivibeColors.surfaceContainerLow
            : Theme.of(context).colorScheme.surfaceContainer,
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
    if (_account != AuthSession.authVersion.value) {
      return Scaffold(
        appBar: AppBar(title: const Text('Saved Look')),
        body: FansiErrorView(
          message: 'This saved look belongs to a previous session.',
          onRetry: () => Navigator.of(context).maybePop(),
        ),
      );
    }
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final scaffoldBg = isLight
        ? FansivibeColors.surface
        : theme.scaffoldBackgroundColor;
    final chipBg = isLight
        ? FansivibeColors.surfaceContainerLow
        : theme.colorScheme.surfaceContainerLow;
    final cardBg = isLight
        ? FansivibeColors.surfaceContainerLowest
        : theme.colorScheme.surfaceContainer;
    final primaryText = isLight
        ? FansivibeColors.textPrimary
        : theme.colorScheme.onSurface;
    final secondaryText = isLight
        ? FansivibeColors.textSecondary
        : theme.colorScheme.onSurfaceVariant;

    final look = widget.look;
    if (look == null) {
      return Scaffold(
        backgroundColor: scaffoldBg,
        appBar: AppBar(
          backgroundColor: scaffoldBg,
          elevation: 0,
          leading: IconButton(
            icon: const Icon(Icons.arrow_back_rounded),
            onPressed: () => Navigator.of(context).pop(),
          ),
        ),
        body: const Center(child: Text('Saved look details not available.')),
      );
    }

    if (look.isContentSuppressed || look.isUnavailable) {
      final safeTitle = look.isContentSuppressed
          ? 'Removed due to rights review'
          : (look.title.isEmpty ? 'Unavailable item' : look.title);
      return Scaffold(
        backgroundColor: scaffoldBg,
        appBar: AppBar(
          backgroundColor: scaffoldBg,
          elevation: 0,
          leading: IconButton(
            icon: const Icon(Icons.arrow_back_rounded),
            onPressed: () => Navigator.of(context).pop(),
          ),
          title: Text(
            'UNAVAILABLE',
            style: FansivibeTypography.labelMediumWithFamily.copyWith(
              color: secondaryText,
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
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(FansivibeSpacing.xl),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(
                  look.isContentSuppressed
                      ? Icons.gpp_maybe_outlined
                      : Icons.inventory_2_outlined,
                  size: 48,
                  color: secondaryText,
                ),
                const SizedBox(height: FansivibeSpacing.md),
                Text(
                  safeTitle,
                  style: theme.textTheme.titleLarge?.copyWith(color: primaryText),
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: FansivibeSpacing.sm),
                Text(
                  look.unavailableMessage,
                  style: theme.textTheme.bodyMedium?.copyWith(color: secondaryText),
                  textAlign: TextAlign.center,
                ),
                if (look.collectionCode != null) ...[
                  const SizedBox(height: FansivibeSpacing.sm),
                  Text(
                    'Ref: ${look.collectionCode}',
                    style: theme.textTheme.labelSmall?.copyWith(color: secondaryText),
                  ),
                ],
                const SizedBox(height: FansivibeSpacing.lg),
                FansiButton.tertiary(
                  label: _isDeleting ? 'Removing…' : 'Remove from Saved',
                  onPressed: _isDeleting ? null : _handleDelete,
                ),
              ],
            ),
          ),
        ),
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
    final reasons = OutfitOccasionExplanation.legacyReasons(
      rawReasons,
    ).where((reason) => reason != explanation?.summary).toList();
    final occasion = OutfitOccasionExplanation.savedSummary(look.snapshot);
    final colorHarmony = look.snapshot['colorHarmony'] as String?;

    final activeGarments = items.where((g) => !g.isArchived).toList();
    final canLogWear = activeGarments.isNotEmpty;
    final wearLabel = look.wear == null
        ? null
        : (look.wear!.summaryLabel ?? 'No wear recorded');

    return Scaffold(
      backgroundColor: scaffoldBg,
      appBar: AppBar(
        backgroundColor: scaffoldBg,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_rounded),
          onPressed: () => Navigator.of(context).pop(),
        ),
        title: Text(
          _eyebrow,
          style: FansivibeTypography.labelMediumWithFamily.copyWith(
            color: secondaryText,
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
            if (look.snapshot['scanImageUrl'] case final String imageUrl) ...[
              ClipRRect(
                borderRadius: BorderRadius.circular(FansivibeRadius.base),
                child: AspectRatio(
                  aspectRatio: 4 / 3,
                  child: Image.network(
                    imageUrl,
                    fit: BoxFit.contain,
                    errorBuilder: (_, _, _) =>
                        const Center(child: Text('Saved image unavailable')),
                  ),
                ),
              ),
              const SizedBox(height: FansivibeSpacing.md),
            ],
            if (look.snapshot['stylistAnswers'] is Map &&
                (look.snapshot['stylistAnswers'] as Map).isNotEmpty)
              for (final entry
                  in (look.snapshot['stylistAnswers'] as Map).entries)
                if (entry.value != 'Skipped')
                  Text('Your ${entry.key}: ${entry.value}'),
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
                      const Text(
                        'Confirmation and confidence are not recorded for this saved look. Use Delete to remove the saved record.',
                      ),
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
                  FansiBadge(
                    score: score,
                    label: 'Saved compatibility $score/100',
                  ),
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
                      backgroundColor: chipBg,
                      label: Text(
                        occasion,
                        style: FansivibeTypography.labelMediumWithFamily
                            .copyWith(color: primaryText),
                      ),
                      side: BorderSide.none,
                    ),
                  if (colorHarmony != null)
                    Chip(
                      backgroundColor: chipBg,
                      label: Text(
                        colorHarmony,
                        style: FansivibeTypography.labelMediumWithFamily
                            .copyWith(color: primaryText),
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
                  color: cardBg,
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
                                      color: secondaryText,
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

            if (look.sourceContext == 'hairstyle')
              ..._buildHairstyleDetails(look.snapshot)
            else if (look.sourceContext == 'grooming' &&
                look.snapshot['advisorKind'] == 'beard')
              ..._buildBeardAdvisorDetails(look.snapshot)
            else if (look.sourceContext == 'grooming' &&
                look.snapshot['advisorKind'] == 'grooming')
              ..._buildGroomingRoutineDetails(look.snapshot)
            else if (look.sourceContext == 'grooming')
              ..._buildLegacyGroomingDetails(look.snapshot)
            else ...[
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
            ],

            const SizedBox(height: FansivibeSpacing.xl),

            // Actions
            if (look.sourceContext == 'outfit' ||
                look.sourceContext == 'daily') ...[
              FansiButton.primary(
                label: 'Wear this outfit',
                icon: Icons.checkroom_rounded,
                onPressed: canLogWear ? _handleLogWearToday : null,
              ),
              if (wearLabel != null) ...[
                const SizedBox(height: FansivibeSpacing.xs),
                Text(
                  wearLabel,
                  style: FansivibeTypography.labelMediumWithFamily.copyWith(
                    color: secondaryText,
                  ),
                  textAlign: TextAlign.center,
                ),
              ],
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

            if ((look.sourceContext == 'outfit' ||
                    look.sourceContext == 'daily') &&
                AuthSession.isAuthenticated) ...[
              FansiButton.primary(
                label: 'Customize this look',
                icon: Icons.tune_rounded,
                onPressed: () {
                  final categories = <String>{};
                  final anchors = <String>[];
                  for (final garment
                      in look.items ?? const <HydratedGarmentItem>[]) {
                    if (garment.isArchived || garment.id.isEmpty) continue;
                    if (!categories.add(garment.category)) continue;
                    anchors.add(garment.id);
                    if (anchors.length == 5) break;
                  }
                  final occasion = look.snapshot['selectedOccasion'] as String? ??
                      look.snapshot['occasion'] as String?;
                  context.pushNamed(
                    RouteNames.buildOutfit,
                    extra: WardrobeStylingContext(
                      requiredItemIds: anchors,
                      occasion: occasion,
                      referenceId: look.id,
                      referenceSource: 'saved',
                      returnDestination: RouteNames.wardrobe,
                    ).toRouteExtra(),
                  );
                },
              ),
              const SizedBox(height: FansivibeSpacing.md),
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
            if (look.sourceContext == 'grooming' &&
                (look.snapshot['advisorKind'] == 'beard' ||
                    look.snapshot['advisorKind'] == 'grooming')) ...[
              FansiButton.secondary(
                key: const Key('saved_look_share_button'),
                label: 'Copy to Share',
                icon: Icons.share_outlined,
                onPressed: () => _handleShareAdvisorLook(look),
              ),
              const SizedBox(height: FansivibeSpacing.md),
            ],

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
    AuthSession.authVersion.addListener(_onAuthChanged);
    _load();
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAuthChanged);
    super.dispose();
  }

  void _onAuthChanged() {
    if (!mounted) return;
    setState(() {
      _look = null;
      _isLoading = true;
    });
    _load();
  }

  Future<void> _load() async {
    final authVersion = AuthSession.authVersion.value;
    SavedLookItem? look;
    try {
      look = await _repository.getSavedLook(id: widget.savedLookId);
    } catch (_) {
      look = null;
    }
    if (!mounted || authVersion != AuthSession.authVersion.value) return;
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

class _ParsedGroomingAdjustment {
  const _ParsedGroomingAdjustment({
    required this.kindLabel,
    required this.title,
    required this.reason,
  });

  final String kindLabel;
  final String title;
  final String reason;
}
