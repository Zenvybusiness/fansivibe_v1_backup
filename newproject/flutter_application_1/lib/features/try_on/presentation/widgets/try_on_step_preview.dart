import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';

import 'package:fansivibe/features/try_on/data/try_on_models.dart';
import 'package:fansivibe/features/try_on/presentation/widgets/try_on_step_choose_look.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart'
    show WardrobeItemData;
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_models.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_panel.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_service.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_image_well.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Lifecycle phase of the active try-on preview job.
enum TryOnPreviewPhase {
  idle,
  submitting,
  polling,
  timedOut,
  networkInterrupted,
  done,
  failed,
}

/// Screen 3 — Your Try-On Preview (Portrait preview + Refinement cards + Disclosure + Actions).
class TryOnStepPreview extends StatefulWidget {
  const TryOnStepPreview({
    required this.phase,
    required this.isMock,
    required this.personBytes,
    required this.resultBytes,
    required this.imageFetchError,
    required this.selectedGarmentIds,
    required this.selectedGarmentMap,
    required this.wardrobeItems,
    required this.lastJobState,
    required this.backendProgress,
    required this.pollCount,
    required this.consecutivePollFailures,
    required this.elapsedSeconds,
    required this.totalSeconds,
    required this.failureMessage,
    required this.isSavingToDevice,
    required this.isSavingLook,
    required this.lookSaved,
    required this.aestheticGuidanceService,
    required this.onCancel,
    required this.onResumePolling,
    required this.onRetrySubmit,
    required this.onRetryFetchImage,
    required this.onStartOver,
    required this.onRefineOutfit,
    required this.onSelectGarmentFromRefinement,
    required this.onOpenFullScreen,
    required this.onSaveLook,
    required this.onSaveToDevice,
    required this.onDeleteResult,
    required this.onNavigateToWardrobe,
    required this.onNavigateToStylist,
    super.key,
  });

  final TryOnPreviewPhase phase;
  final bool isMock;
  final Uint8List? personBytes;
  final Uint8List? resultBytes;
  final String? imageFetchError;
  final List<String> selectedGarmentIds;
  final Map<String, WardrobeItemData> selectedGarmentMap;
  final List<WardrobeItemData> wardrobeItems;
  final TryOnJobState? lastJobState;
  final int? backendProgress;
  final int pollCount;
  final int consecutivePollFailures;
  final int elapsedSeconds;
  final int totalSeconds;
  final String failureMessage;
  final bool isSavingToDevice;
  final bool isSavingLook;
  final bool lookSaved;
  final AestheticGuidanceService? aestheticGuidanceService;
  final VoidCallback onCancel;
  final VoidCallback onResumePolling;
  final VoidCallback onRetrySubmit;
  final VoidCallback onRetryFetchImage;
  final VoidCallback onStartOver;
  final ValueChanged<TryOnGarmentCategory?> onRefineOutfit;
  final ValueChanged<WardrobeItemData> onSelectGarmentFromRefinement;
  final VoidCallback onOpenFullScreen;
  final VoidCallback onSaveLook;
  final VoidCallback onSaveToDevice;
  final VoidCallback onDeleteResult;
  final VoidCallback onNavigateToWardrobe;
  final VoidCallback onNavigateToStylist;

  @override
  State<TryOnStepPreview> createState() => _TryOnStepPreviewState();
}

class _TryOnStepPreviewState extends State<TryOnStepPreview> {
  static final RegExp _uuidRegex = RegExp(
    r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$',
  );

  bool _showBefore = false;

  @override
  void didUpdateWidget(covariant TryOnStepPreview oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.phase != TryOnPreviewPhase.done &&
        widget.phase == TryOnPreviewPhase.done) {
      _showBefore = false;
    }
  }

  bool _isSvgBytes(Uint8List bytes) {
    if (bytes.length < 4) return false;
    final prefix = utf8
        .decode(bytes.take(64).toList(), allowMalformed: true)
        .trimLeft();
    return prefix.startsWith('<svg') ||
        (prefix.startsWith('<?xml') && prefix.contains('<svg'));
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Your Try-On Preview',
          style: FansivibeTypography.headlineMediumWithFamily.copyWith(
            fontSize: 28,
            fontWeight: FontWeight.w500,
            color: FansivibeColors.onSurface,
            height: 1.15,
          ),
        ),
        const SizedBox(height: 6),
        Text(
          "Here's how the selected look may look on you.",
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            fontSize: 14,
            color: FansivibeColors.onSurface.withValues(alpha: 0.88),
            height: 1.35,
          ),
        ),
        const SizedBox(height: 14),
        _buildPhaseBody(context),
      ],
    );
  }

  Widget _buildPhaseBody(BuildContext context) {
    switch (widget.phase) {
      case TryOnPreviewPhase.submitting:
        return Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(vertical: 48, horizontal: 20),
          decoration: BoxDecoration(
            color: FansivibeColors.surfaceContainer,
            borderRadius: FansivibeRadius.mdBorder,
            border: Border.all(color: FansivibeColors.outlineVariant),
          ),
          child: const Column(
            children: [
              CircularProgressIndicator(),
              SizedBox(height: 16),
              Text('Creating try-on job…'),
            ],
          ),
        );

      case TryOnPreviewPhase.polling:
        final progressValue =
            (widget.backendProgress != null && widget.backendProgress! > 0)
            ? (widget.backendProgress! / 100.0).clamp(0.0, 1.0)
            : (widget.totalSeconds > 0 && widget.elapsedSeconds > 0
                  ? (widget.elapsedSeconds / widget.totalSeconds).clamp(0.0, 1.0)
                  : null);
        final statusLabel = widget.lastJobState == TryOnJobState.queued
            ? 'Queued for virtual try-on…'
            : (widget.isMock
                  ? 'Rendering test preview… (poll ${widget.pollCount + 1})'
                  : 'Generating virtual try-on… (${widget.elapsedSeconds}s / ${widget.totalSeconds}s)');
        return Container(
          width: double.infinity,
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
            color: FansivibeColors.surfaceContainer,
            borderRadius: FansivibeRadius.mdBorder,
            border: Border.all(color: FansivibeColors.outlineVariant),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              LinearProgressIndicator(
                value: progressValue,
                backgroundColor: FansivibeColors.surfaceContainerHigh,
                color: FansivibeColors.primary,
              ),
              SizedBox(height: FansivibeSpacing.md),
              Text(
                statusLabel,
                textAlign: TextAlign.center,
                style: FansivibeTypography.bodyMediumWithFamily,
              ),
              if (widget.consecutivePollFailures > 0) ...[
                const SizedBox(height: 8),
                Text(
                  'Connection interrupted — retrying status check…',
                  textAlign: TextAlign.center,
                  style: FansivibeTypography.labelMediumWithFamily.copyWith(
                    color: FansivibeColors.warning,
                    letterSpacing: 0.2,
                  ),
                ),
              ],
              const SizedBox(height: 16),
              FansiButton.secondary(
                label: 'Cancel Request',
                icon: Icons.cancel_outlined,
                onPressed: widget.onCancel,
              ),
            ],
          ),
        );

      case TryOnPreviewPhase.timedOut:
      case TryOnPreviewPhase.networkInterrupted:
        final isNetwork = widget.phase == TryOnPreviewPhase.networkInterrupted;
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: FansivibeColors.warning.withValues(alpha: 0.12),
                borderRadius: FansivibeRadius.smdBorder,
                border: Border.all(
                  color: FansivibeColors.warning.withValues(alpha: 0.45),
                ),
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(
                    isNetwork
                        ? Icons.wifi_off_rounded
                        : Icons.hourglass_top_rounded,
                    color: FansivibeColors.warning,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          isNetwork
                              ? 'Connection interrupted'
                              : 'Still processing',
                          style: FansivibeTypography.titleLargeWithFamily
                              .copyWith(
                                fontSize: 16,
                                fontWeight: FontWeight.w600,
                              ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          isNetwork
                              ? 'We lost connection while checking your try-on job. '
                                    'Check status once your connection returns without creating a duplicate request.'
                              : 'Your try-on is taking longer than expected, but it has not failed. '
                                    'Check status to continue waiting without starting a duplicate request.',
                          style: FansivibeTypography.bodyMediumWithFamily,
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),
            FansiButton.primary(
              label: 'Check Status',
              icon: Icons.sync_rounded,
              onPressed: widget.onResumePolling,
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: FansiButton.secondary(
                    label: 'Cancel Request',
                    icon: Icons.cancel_outlined,
                    onPressed: widget.onCancel,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: FansiButton.secondary(
                    label: 'Start Over',
                    icon: Icons.restart_alt_rounded,
                    onPressed: widget.onStartOver,
                  ),
                ),
              ],
            ),
          ],
        );

      case TryOnPreviewPhase.failed:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: FansivibeColors.error.withValues(alpha: 0.1),
                borderRadius: FansivibeRadius.smdBorder,
                border: Border.all(
                  color: FansivibeColors.error.withValues(alpha: 0.3),
                ),
              ),
              child: Row(
                children: [
                  const Icon(
                    Icons.error_outline_rounded,
                    color: FansivibeColors.error,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      widget.failureMessage,
                      style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                        color: FansivibeColors.error,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),
            _ResponsiveActionPair(
              first: FansiButton.primary(
                label: 'Try Again',
                icon: Icons.refresh_rounded,
                onPressed: widget.onRetrySubmit,
              ),
              second: FansiButton.secondary(
                label: 'Refine outfit',
                icon: Icons.tune_rounded,
                onPressed: () => widget.onRefineOutfit(null),
              ),
            ),
          ],
        );

      case TryOnPreviewPhase.idle:
      case TryOnPreviewPhase.done:
        return _buildDoneBody(context);
    }
  }

  Widget _buildDoneBody(BuildContext context) {
    final resultBytes = widget.resultBytes;
    final personBytes = widget.personBytes;
    final hasResult = resultBytes != null && resultBytes.isNotEmpty;
    final hasBefore = personBytes != null && personBytes.isNotEmpty;
    final canCompare = hasResult && hasBefore;
    final isSvgMock = widget.isMock && hasResult && _isSvgBytes(resultBytes);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Main preview composition: Portrait preview on left + 3 refinement cards on right
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: _PortraitPreviewContainer(
                height: 350,
                canCompare: canCompare,
                showBefore: _showBefore,
                onToggleBefore: (val) => setState(() => _showBefore = val),
                onTapFullScreen: (!_showBefore && hasResult)
                    ? widget.onOpenFullScreen
                    : null,
                child: (_showBefore && hasBefore)
                    ? Image.memory(
                        personBytes,
                        fit: BoxFit.cover,
                        errorBuilder: (_, __, ___) => const FansiImageWell(
                          icon: Icons.person_outline_rounded,
                          color: FansivibeColors.primary,
                        ),
                      )
                    : hasResult
                    ? (isSvgMock
                          ? _MockSvgPreviewCard(
                              garmentLabels: widget.selectedGarmentIds
                                  .map(
                                    (id) =>
                                        widget.selectedGarmentMap[id]?.name ??
                                        id,
                                  )
                                  .toList(),
                            )
                          : Image.memory(
                              resultBytes,
                              fit: BoxFit.cover,
                              errorBuilder: (_, __, ___) =>
                                  const FansiImageWell(
                                    icon: Icons.checkroom_rounded,
                                    color: FansivibeColors.primary,
                                  ),
                            ))
                    : widget.imageFetchError != null
                    ? _ImageFetchErrorView(
                        error: widget.imageFetchError!,
                        onRetry: widget.onRetryFetchImage,
                      )
                    : const FansiImageWell(
                        icon: Icons.checkroom_rounded,
                        color: FansivibeColors.primary,
                      ),
              ),
            ),
            const SizedBox(width: 10),
            SizedBox(
              width: 114,
              child: Column(
                children: [
                  _RefinementCard(
                    icon: Icons.checkroom_outlined,
                    label: 'Change top',
                    onTap: () =>
                        widget.onRefineOutfit(TryOnGarmentCategory.tops),
                  ),
                  const SizedBox(height: 13),
                  _RefinementCard(
                    icon: Icons.tune_rounded,
                    label: 'Change fit',
                    onTap: () => _openAttributePicker(context, byFit: true),
                  ),
                  const SizedBox(height: 13),
                  _RefinementCard(
                    icon: Icons.water_drop_outlined,
                    label: 'Change\ncolour',
                    onTap: () => _openAttributePicker(context, byFit: false),
                  ),
                ],
              ),
            ),
          ],
        ),

        const SizedBox(height: 14),

        // Preview disclosure card (sand-coloured)
        _PreviewDisclosureCard(isMock: widget.isMock),

        const SizedBox(height: 12),

        // Two side-by-side action buttons: Save look (outlined) + Refine outfit (solid forest green)
        Row(
          children: [
            Expanded(
              child: SizedBox(
                height: 46,
                child: OutlinedButton.icon(
                  onPressed:
                      (!widget.isMock &&
                          hasResult &&
                          !widget.isSavingLook &&
                          !widget.lookSaved)
                      ? widget.onSaveLook
                      : null,
                  icon: Icon(
                    widget.lookSaved
                        ? Icons.bookmark_added_rounded
                        : Icons.bookmark_border_rounded,
                    size: 18,
                  ),
                  label: Text(
                    widget.lookSaved
                        ? 'Look saved'
                        : (widget.isSavingLook ? 'Saving…' : 'Save look'),
                  ),
                  style: OutlinedButton.styleFrom(
                    backgroundColor: FansivibeColors.surfaceContainerLowest,
                    foregroundColor: FansivibeColors.onSurface,
                    side: const BorderSide(
                      color: FansivibeColors.outlineVariant,
                    ),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(10),
                    ),
                    textStyle: FansivibeTypography.bodyLargeWithFamily
                        .copyWith(fontSize: 14, fontWeight: FontWeight.w500),
                  ),
                ),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: SizedBox(
                height: 46,
                child: FilledButton.icon(
                  onPressed: () => widget.onRefineOutfit(null),
                  icon: const Icon(Icons.tune_rounded, size: 18),
                  label: const Text('Refine outfit'),
                  style: FilledButton.styleFrom(
                    backgroundColor: FansivibeColors.primary,
                    foregroundColor: FansivibeColors.onPrimary,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(10),
                    ),
                    textStyle: FansivibeTypography.bodyLargeWithFamily
                        .copyWith(fontSize: 14, fontWeight: FontWeight.w500),
                  ),
                ),
              ),
            ),
          ],
        ),

        const SizedBox(height: 12),

        // Fit disclaimer card
        Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 11),
          decoration: BoxDecoration(
            color: FansivibeColors.surfaceContainerLowest,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: FansivibeColors.outlineVariant),
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Padding(
                padding: EdgeInsets.only(top: 1),
                child: Icon(
                  Icons.info_outline_rounded,
                  size: 18,
                  color: FansivibeColors.secondary,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  'Fit, drape and exact sizing may differ in reality depending on the brand, material and your measurements.',
                  style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                    fontSize: 12,
                    height: 1.35,
                    color: FansivibeColors.onSurface.withValues(alpha: 0.85),
                  ),
                ),
              ),
            ],
          ),
        ),

        if (widget.aestheticGuidanceService != null) ...[
          const SizedBox(height: 14),
          AestheticGuidancePanel(
            service: widget.aestheticGuidanceService!,
            title: 'Try-On Aesthetic Context',
            subtitle: 'VISUAL SIMULATION BOUNDARY',
            showRefinementControls: false,
            allowPinning: false,
            allowOwnedOnlyToggle: false,
            extraLimitations: const [
              'Virtual try-on is a visual simulation only. It does not prove physical fit, comfort, or practical suitability.',
            ],
            request: AestheticGuidanceRequest(
              purpose: AestheticPurpose.outfitEvaluation,
              sourceContext: 'vto',
              items: [
                for (final id in widget.selectedGarmentIds)
                  if (!_uuidRegex.hasMatch(id))
                    AestheticItemInput(
                      itemId: id,
                      name: widget.selectedGarmentMap[id]?.name ?? id,
                      category: widget.selectedGarmentMap[id]?.category,
                      color: widget.selectedGarmentMap[id]?.color,
                      material: widget.selectedGarmentMap[id]?.material,
                      source: 'request',
                    ),
              ],
              recordReferences: [
                for (final id in widget.selectedGarmentIds)
                  if (_uuidRegex.hasMatch(id))
                    AestheticRecordReference(kind: 'wardrobe', recordId: id),
              ],
              appearanceContext: const {
                'visual_simulation_only': true,
                'k7_on_hold': true,
              },
            ),
          ),
        ],

        // Secondary utility actions (Save to Device, Delete Result, Wardrobe, AI Stylist)
        const SizedBox(height: 10),
        Wrap(
          alignment: WrapAlignment.spaceEvenly,
          spacing: 8,
          runSpacing: 4,
          children: [
            if (!widget.isMock && hasResult)
              TextButton.icon(
                onPressed: widget.isSavingToDevice
                    ? null
                    : widget.onSaveToDevice,
                icon: const Icon(Icons.download_rounded, size: 16),
                label: Text(
                  widget.isSavingToDevice ? 'Saving…' : 'Save to Device',
                ),
              ),
            TextButton.icon(
              onPressed: widget.onDeleteResult,
              icon: const Icon(Icons.delete_outline_rounded, size: 16),
              label: const Text('Delete Result'),
            ),
            TextButton.icon(
              onPressed: widget.onNavigateToWardrobe,
              icon: const Icon(Icons.checkroom_outlined, size: 16),
              label: const Text('Wardrobe'),
            ),
            TextButton.icon(
              onPressed: widget.onNavigateToStylist,
              icon: const Icon(Icons.auto_awesome_outlined, size: 16),
              label: const Text('AI Stylist'),
            ),
          ],
        ),
      ],
    );
  }

  void _openAttributePicker(BuildContext context, {required bool byFit}) {
    final candidates = widget.wardrobeItems.where((item) {
      if (byFit) {
        return item.fit != null && item.fit!.trim().isNotEmpty;
      }
      return item.color.trim().isNotEmpty;
    }).toList();

    showModalBottomSheet<void>(
      context: context,
      backgroundColor: FansivibeColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) {
        return SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  byFit
                      ? 'Select Wardrobe Garment by Fit'
                      : 'Select Wardrobe Garment by Colour',
                  style: FansivibeTypography.titleLargeWithFamily,
                ),
                const SizedBox(height: 6),
                Text(
                  'Try-On previews use the exact garment from your Digital Wardrobe.',
                  style: FansivibeTypography.bodyMediumWithFamily,
                ),
                const SizedBox(height: 12),
                if (candidates.isEmpty)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    child: Text(
                      byFit
                          ? 'No garments with saved fit metadata found in your wardrobe.'
                          : 'No garments with colour metadata found in your wardrobe.',
                      style: FansivibeTypography.bodyMediumWithFamily,
                    ),
                  )
                else
                  ConstrainedBox(
                    constraints: BoxConstraints(
                      maxHeight: MediaQuery.sizeOf(ctx).height * 0.45,
                    ),
                    child: ListView.separated(
                      shrinkWrap: true,
                      itemCount: candidates.length,
                      separatorBuilder: (_, __) => const Divider(height: 1),
                      itemBuilder: (_, index) {
                        final item = candidates[index];
                        final attr = byFit ? (item.fit ?? '') : item.color;
                        return ListTile(
                          title: Text(item.name),
                          subtitle: Text('${item.category} • $attr'),
                          trailing: widget.selectedGarmentIds.contains(item.id)
                              ? const Icon(
                                  Icons.check_circle_rounded,
                                  color: FansivibeColors.primary,
                                )
                              : const Icon(Icons.chevron_right_rounded),
                          onTap: () {
                            Navigator.of(ctx).pop();
                            widget.onSelectGarmentFromRefinement(item);
                          },
                        );
                      },
                    ),
                  ),
              ],
            ),
          ),
        );
      },
    );
  }
}

class _PortraitPreviewContainer extends StatelessWidget {
  const _PortraitPreviewContainer({
    required this.height,
    required this.canCompare,
    required this.showBefore,
    required this.onToggleBefore,
    required this.onTapFullScreen,
    required this.child,
  });

  final double height;
  final bool canCompare;
  final bool showBefore;
  final ValueChanged<bool> onToggleBefore;
  final VoidCallback? onTapFullScreen;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTapFullScreen,
      child: Container(
        height: height,
        decoration: BoxDecoration(
          color: FansivibeColors.surfaceContainer,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: FansivibeColors.outlineVariant),
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(13),
          child: Stack(
            fit: StackFit.expand,
            children: [
              child,
              if (onTapFullScreen != null)
                Positioned(
                  bottom: 10,
                  right: 10,
                  child: Material(
                    color: Colors.black.withValues(alpha: 0.58),
                    borderRadius: FansivibeRadius.fullBorder,
                    child: InkWell(
                      onTap: onTapFullScreen,
                      borderRadius: FansivibeRadius.fullBorder,
                      child: const Padding(
                        padding: EdgeInsets.symmetric(
                          horizontal: 9,
                          vertical: 5,
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(
                              Icons.fullscreen_rounded,
                              size: 16,
                              color: Colors.white,
                            ),
                            SizedBox(width: 4),
                            Text(
                              'Full Screen',
                              style: TextStyle(
                                color: Colors.white,
                                fontSize: 11,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
              if (canCompare)
                Positioned(
                  top: 10,
                  left: 10,
                  child: Container(
                    padding: const EdgeInsets.all(3),
                    decoration: BoxDecoration(
                      color: FansivibeColors.surface.withValues(alpha: 0.94),
                      borderRadius: BorderRadius.circular(20),
                      border: Border.all(
                        color: FansivibeColors.outlineVariant.withValues(
                          alpha: 0.7,
                        ),
                      ),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        _BeforeAfterPill(
                          label: 'Before',
                          selected: showBefore,
                          onTap: () => onToggleBefore(true),
                        ),
                        _BeforeAfterPill(
                          label: 'After',
                          selected: !showBefore,
                          onTap: () => onToggleBefore(false),
                        ),
                      ],
                    ),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _BeforeAfterPill extends StatelessWidget {
  const _BeforeAfterPill({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 5),
        decoration: BoxDecoration(
          color: selected ? FansivibeColors.primary : Colors.transparent,
          borderRadius: BorderRadius.circular(16),
        ),
        child: Text(
          label,
          style: FansivibeTypography.labelSmallWithFamily.copyWith(
            fontSize: 11.5,
            fontWeight: FontWeight.w600,
            color: selected
                ? FansivibeColors.onPrimary
                : FansivibeColors.onSurface,
          ),
        ),
      ),
    );
  }
}

class _RefinementCard extends StatelessWidget {
  const _RefinementCard({
    required this.icon,
    required this.label,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: FansivibeColors.primaryContainer.withValues(alpha: 0.75),
      borderRadius: BorderRadius.circular(12),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Container(
          height: 108,
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 10),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: FansivibeColors.outlineVariant.withValues(alpha: 0.55),
            ),
          ),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(icon, size: 22, color: FansivibeColors.onSurface),
              const SizedBox(height: 8),
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Flexible(
                    child: Text(
                      label,
                      textAlign: TextAlign.center,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: FansivibeTypography.labelMediumWithFamily.copyWith(
                        fontSize: 11.5,
                        height: 1.2,
                        fontWeight: FontWeight.w500,
                        color: FansivibeColors.onSurface,
                      ),
                    ),
                  ),
                  const SizedBox(width: 2),
                  const Icon(
                    Icons.chevron_right_rounded,
                    size: 16,
                    color: FansivibeColors.onSurface,
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _PreviewDisclosureCard extends StatelessWidget {
  const _PreviewDisclosureCard({required this.isMock});

  final bool isMock;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 11),
      decoration: BoxDecoration(
        color: FansivibeColors.sand.withValues(alpha: 0.75),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          Container(
            width: 34,
            height: 34,
            decoration: BoxDecoration(
              color: FansivibeColors.primaryContainer,
              borderRadius: BorderRadius.circular(17),
            ),
            child: const Icon(
              Icons.auto_awesome_outlined,
              size: 18,
              color: FansivibeColors.primary,
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Text(
                      isMock ? 'Preview concept' : 'AI-generated preview',
                      style: FansivibeTypography.titleLargeWithFamily.copyWith(
                        fontSize: 13.5,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    if (!isMock) ...[
                      const SizedBox(width: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 6,
                          vertical: 2,
                        ),
                        decoration: BoxDecoration(
                          color: FansivibeColors.primaryContainer,
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(
                          'AI MODIFIED',
                          style: FansivibeTypography.labelSmallWithFamily
                              .copyWith(
                                fontSize: 9.5,
                                fontWeight: FontWeight.w700,
                                color: FansivibeColors.primary,
                              ),
                        ),
                      ),
                    ],
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  isMock
                      ? 'Simulated preview — not guaranteed photorealistic fit.'
                      : 'Visual simulation — not guaranteed photorealistic fit.',
                  style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                    fontSize: 12,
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
}

class _ImageFetchErrorView extends StatelessWidget {
  const _ImageFetchErrorView({required this.error, required this.onRetry});

  final String error;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      color: FansivibeColors.surfaceContainer,
      child: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(
              Icons.broken_image_outlined,
              size: 40,
              color: FansivibeColors.warning,
            ),
            const SizedBox(height: 8),
            Text(
              error,
              textAlign: TextAlign.center,
              style: FansivibeTypography.bodyMediumWithFamily,
            ),
            const SizedBox(height: 12),
            FansiButton.secondary(
              label: 'Retry Loading Image',
              icon: Icons.refresh_rounded,
              onPressed: onRetry,
            ),
          ],
        ),
      ),
    );
  }
}

class _MockSvgPreviewCard extends StatelessWidget {
  const _MockSvgPreviewCard({required this.garmentLabels});

  final List<String> garmentLabels;

  @override
  Widget build(BuildContext context) {
    return Container(
      color: FansivibeColors.surfaceContainer,
      padding: const EdgeInsets.all(16),
      child: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(
              Icons.checkroom_rounded,
              size: 52,
              color: FansivibeColors.primary,
            ),
            const SizedBox(height: 10),
            Text(
              'Simulated Preview',
              style: FansivibeTypography.labelMediumWithFamily.copyWith(
                color: FansivibeColors.primary,
                fontWeight: FontWeight.w700,
              ),
            ),
            if (garmentLabels.isNotEmpty) ...[
              const SizedBox(height: 6),
              Text(
                garmentLabels.join(', '),
                textAlign: TextAlign.center,
                style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  fontSize: 12.5,
                  color: FansivibeColors.secondary,
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _ResponsiveActionPair extends StatelessWidget {
  const _ResponsiveActionPair({required this.first, required this.second});

  final Widget first;
  final Widget second;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final scale = MediaQuery.textScalerOf(context).scale(14) / 14.0;
        final stackVertically =
            constraints.maxWidth < 340 ||
            (scale > 1.1 && constraints.maxWidth < 420);
        if (stackVertically) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [first, const SizedBox(height: 10), second],
          );
        }
        return Row(
          children: [
            Expanded(child: first),
            const SizedBox(width: 12),
            Expanded(child: second),
          ],
        );
      },
    );
  }
}
