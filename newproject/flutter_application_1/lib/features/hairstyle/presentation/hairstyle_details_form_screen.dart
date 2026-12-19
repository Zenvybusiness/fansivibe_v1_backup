import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_controller.dart';
import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/features/hairstyle/presentation/widgets/hairstyle_advisor_widgets.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Screen 4 — "Tell us about your hair"
class HairstyleDetailsFormScreen extends StatefulWidget {
  const HairstyleDetailsFormScreen({super.key, required this.controller});

  final HairstyleAdvisorController controller;

  @override
  State<HairstyleDetailsFormScreen> createState() =>
      _HairstyleDetailsFormScreenState();
}

class _HairstyleDetailsFormScreenState
    extends State<HairstyleDetailsFormScreen> {
  late final TextEditingController _notesController;
  bool _isGenerating = false;

  @override
  void initState() {
    super.initState();
    _notesController = TextEditingController(
      text: widget.controller.customNotes,
    );
    widget.controller.addListener(_syncNotesFromController);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      widget.controller.loadExistingProfileIfNeeded();
    });
  }

  void _syncNotesFromController() {
    final next = widget.controller.customNotes;
    if (_notesController.text != next) {
      _notesController.value = TextEditingValue(
        text: next,
        selection: TextSelection.collapsed(offset: next.length),
      );
    }
  }

  @override
  void dispose() {
    widget.controller.removeListener(_syncNotesFromController);
    _notesController.dispose();
    super.dispose();
  }

  Future<void> _onShowDirection() async {
    if (!widget.controller.canShowDirection || _isGenerating) return;
    setState(() => _isGenerating = true);
    try {
      await widget.controller.generateDirection();
      if (!mounted) return;
      context.pushNamed(
        RouteNames.hairstyleDirection,
        extra: widget.controller,
      );
    } finally {
      if (mounted) {
        setState(() => _isGenerating = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final primary = theme.colorScheme.primary;

    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final ctrl = widget.controller;
        final photoCount = ctrl.photos.length;

        return HairstyleAdvisorScaffold(
          title: 'YOUR HAIR DETAILS',
          body: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: 8),
              Text(
                'Tell us about your hair',
                style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                  color: onSurface,
                ),
              ),
              const SizedBox(height: 10),
              Text(
                'These details help us recommend hairstyles that suit your hair and lifestyle.',
                style: FansivibeTypography.bodyLargeWithFamily.copyWith(
                  color: secondary,
                ),
              ),
              if (ctrl.isLoadingProfile) ...[
                const SizedBox(height: 12),
                const LinearProgressIndicator(),
              ],
              if (photoCount > 0) ...[
                const SizedBox(height: 14),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 8,
                  ),
                  decoration: BoxDecoration(
                    color: isLight
                        ? FansivibeColors.primaryContainer
                        : primary.withValues(alpha: 0.16),
                    borderRadius: BorderRadius.circular(FansivibeRadius.smd),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        Icons.photo_library_outlined,
                        size: 16,
                        color: primary,
                      ),
                      const SizedBox(width: 8),
                      Flexible(
                        child: Text(
                          '$photoCount current hair ${photoCount == 1 ? 'photo' : 'photos'} attached',
                          style: FansivibeTypography.bodyMedium.copyWith(
                            color: onSurface,
                            fontWeight: FontWeight.w500,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 24),

              // A. Hair Texture
              _buildSectionHeader(
                context,
                title: 'Hair Texture',
                isSavedInProfile: ctrl.knownFromProfile.contains('texture'),
              ),
              const SizedBox(height: 12),
              _buildVisualOptionGrid<HairTextureOption>(
                context,
                options: HairTextureOption.values,
                selected: ctrl.texture,
                labelOf: (o) => o.label,
                subtitleOf: (o) => o.subtitle,
                imageOf: (o) => o.imageAsset,
                iconOf: _textureIcon,
                keyPrefix: 'texture',
                onSelect: ctrl.selectTexture,
              ),
              const SizedBox(height: 24),

              // B. Current Hair Length
              _buildSectionHeader(
                context,
                title: 'Current Hair Length',
                isSavedInProfile: ctrl.knownFromProfile.contains('length'),
              ),
              const SizedBox(height: 12),
              _buildVisualOptionGrid<HairLengthOption>(
                context,
                options: HairLengthOption.values,
                selected: ctrl.currentLength,
                labelOf: (o) => o.label,
                subtitleOf: (o) => o.subtitle,
                imageOf: (o) => o.imageAsset,
                iconOf: _lengthIcon,
                keyPrefix: 'length',
                onSelect: ctrl.selectLength,
              ),
              const SizedBox(height: 24),

              // C. Daily Styling Preference
              _buildSectionHeader(
                context,
                title: 'Daily Styling Preference',
                isSavedInProfile: ctrl.knownFromProfile.contains('styling'),
              ),
              const SizedBox(height: 12),
              Column(
                children: [
                  for (final option in StylingPreferenceOption.values) ...[
                    _buildStylingCard(
                      context,
                      option: option,
                      selected: ctrl.stylingPreference == option,
                      onTap: () => ctrl.selectStylingPreference(option),
                    ),
                    const SizedBox(height: 10),
                  ],
                ],
              ),
              const SizedBox(height: 18),

              // D. What Should Be Preserved or Avoided?
              _buildSectionHeader(
                context,
                title: 'What Should Be Preserved or Avoided?',
                isSavedInProfile: ctrl.knownFromProfile.contains('preferences'),
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final label in HairPreservationOptions.all)
                    FilterChip(
                      key: Key('preserve_chip_$label'),
                      label: Text(label),
                      selected: ctrl.preservedOrAvoided.contains(label),
                      selectedColor: isLight
                          ? FansivibeColors.primaryContainer
                          : primary.withValues(alpha: 0.22),
                      checkmarkColor: primary,
                      onSelected: (_) => ctrl.togglePreservedPreference(label),
                    ),
                ],
              ),
              const SizedBox(height: 14),
              TextField(
                key: const Key('hair_custom_notes_field'),
                controller: _notesController,
                onChanged: ctrl.setCustomNotes,
                maxLines: 2,
                decoration: InputDecoration(
                  labelText: 'Optional note for your recommendation',
                  hintText: 'e.g., Keep ears mostly covered, natural part',
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(FansivibeRadius.smd),
                  ),
                ),
              ),
              const SizedBox(height: 20),

              // E. Remember My Hair Details
              AdvisorSurfaceCard(
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 8,
                ),
                child: CheckboxListTile(
                  key: const Key('remember_hair_details_checkbox'),
                  contentPadding: EdgeInsets.zero,
                  value: ctrl.rememberDetails,
                  activeColor: primary,
                  onChanged: (value) => ctrl.setRememberDetails(value ?? true),
                  title: Text(
                    'Remember my hair details for future recommendations.',
                    style: FansivibeTypography.bodyMedium.copyWith(
                      color: onSurface,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 16),
            ],
          ),
          bottomBar: FansiButton.primary(
            key: const Key('show_my_direction_button'),
            label: _isGenerating
                ? 'Preparing Direction...'
                : 'Show My Direction',
            onPressed: ctrl.canShowDirection && !_isGenerating
                ? _onShowDirection
                : null,
          ),
        );
      },
    );
  }

  Widget _buildSectionHeader(
    BuildContext context, {
    required String title,
    required bool isSavedInProfile,
  }) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final primary = theme.colorScheme.primary;
    final onSurface = theme.colorScheme.onSurface;

    return Wrap(
      spacing: 8,
      runSpacing: 6,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        Text(
          title,
          style: FansivibeTypography.titleLargeWithFamily.copyWith(
            fontSize: 18,
            color: onSurface,
          ),
        ),
        if (isSavedInProfile)
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
            decoration: BoxDecoration(
              color: isLight
                  ? FansivibeColors.primaryContainer
                  : primary.withValues(alpha: 0.18),
              borderRadius: BorderRadius.circular(FansivibeRadius.full),
            ),
            child: Text(
              'Saved in profile',
              style: FansivibeTypography.labelSmall.copyWith(
                color: isLight ? primary : onSurface,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
      ],
    );
  }

  Widget _buildVisualOptionGrid<T>(
    BuildContext context, {
    required List<T> options,
    required T? selected,
    required String Function(T) labelOf,
    required String Function(T) subtitleOf,
    required String Function(T) imageOf,
    required IconData Function(T) iconOf,
    required String keyPrefix,
    required ValueChanged<T> onSelect,
  }) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;

    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 420 ? 2 : 1;
        final cardWidth = columns == 2
            ? (constraints.maxWidth - 10) / 2
            : constraints.maxWidth;

        return Wrap(
          spacing: 10,
          runSpacing: 10,
          children: [
            for (var i = 0; i < options.length; i++)
              SizedBox(
                width: cardWidth,
                child: AdvisorSurfaceCard(
                  key: Key('${keyPrefix}_${labelOf(options[i])}'),
                  isHighlighted: selected == options[i],
                  padding: const EdgeInsets.all(14),
                  onTap: () => onSelect(options[i]),
                  child: Row(
                    children: [
                      HairstyleThumbnailPreview(
                        assetPath: imageOf(options[i]),
                        label: labelOf(options[i]),
                        fallbackIcon: iconOf(options[i]),
                        size: 64,
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              labelOf(options[i]),
                              style: FansivibeTypography.bodyLarge.copyWith(
                                fontWeight: FontWeight.w600,
                                color: onSurface,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              subtitleOf(options[i]),
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: FansivibeTypography.labelSmall.copyWith(
                                color: secondary,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
          ],
        );
      },
    );
  }

  Widget _buildStylingCard(
    BuildContext context, {
    required StylingPreferenceOption option,
    required bool selected,
    required VoidCallback onTap,
  }) {
    final theme = Theme.of(context);
    final primary = theme.colorScheme.primary;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;

    return AdvisorSurfaceCard(
      key: Key('styling_${option.code}'),
      isHighlighted: selected,
      padding: const EdgeInsets.all(14),
      onTap: onTap,
      child: Row(
        children: [
          HairstyleThumbnailPreview(
            assetPath: option.imageAsset,
            label: option.label,
            fallbackIcon: _stylingIcon(option),
            size: 64,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  option.label,
                  style: FansivibeTypography.bodyLarge.copyWith(
                    fontWeight: FontWeight.w600,
                    color: onSurface,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  option.subtitle,
                  style: FansivibeTypography.bodyMedium.copyWith(
                    color: secondary,
                  ),
                ),
              ],
            ),
          ),
          if (selected)
            Icon(Icons.check_circle_rounded, color: primary, size: 22),
        ],
      ),
    );
  }

  IconData _textureIcon(HairTextureOption option) => switch (option) {
    HairTextureOption.straight => Icons.horizontal_rule_rounded,
    HairTextureOption.wavy => Icons.waves_rounded,
    HairTextureOption.curly => Icons.gesture_rounded,
    HairTextureOption.coily => Icons.blur_on_rounded,
    HairTextureOption.notSure => Icons.help_outline_rounded,
  };

  IconData _lengthIcon(HairLengthOption option) => switch (option) {
    HairLengthOption.veryShort => Icons.content_cut_rounded,
    HairLengthOption.short => Icons.face_retouching_natural_rounded,
    HairLengthOption.medium => Icons.face_rounded,
    HairLengthOption.long => Icons.air_rounded,
    HairLengthOption.notSure => Icons.help_outline_rounded,
  };

  IconData _stylingIcon(StylingPreferenceOption option) => switch (option) {
    StylingPreferenceOption.minimal => Icons.bolt_rounded,
    StylingPreferenceOption.moderate => Icons.tune_rounded,
    StylingPreferenceOption.high => Icons.auto_fix_high_rounded,
  };
}
