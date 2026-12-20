import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_controller.dart';
import 'package:fansivibe/features/grooming_advisor/domain/grooming_advisor_models.dart';
import 'package:fansivibe/features/grooming_advisor/presentation/widgets/grooming_advisor_widgets.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_chip.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Step 2 of Grooming Advisor: Collect skin, product, routine, time, and budget details.
class GroomingAdvisorDetailsScreen extends StatefulWidget {
  const GroomingAdvisorDetailsScreen({super.key, required this.controller});

  final GroomingAdvisorController controller;

  @override
  State<GroomingAdvisorDetailsScreen> createState() =>
      _GroomingAdvisorDetailsScreenState();
}

class _GroomingAdvisorDetailsScreenState
    extends State<GroomingAdvisorDetailsScreen> {
  late final TextEditingController _productsController;
  late final TextEditingController _preferencesController;

  @override
  void initState() {
    super.initState();
    _productsController = TextEditingController(
      text: widget.controller.existingProducts,
    );
    _preferencesController = TextEditingController(
      text: widget.controller.preferencesNote,
    );
    widget.controller.addListener(_syncTextControllers);
    widget.controller.loadExistingProfileIfNeeded();
  }

  void _syncTextControllers() {
    if (!mounted) return;
    if (_productsController.text != widget.controller.existingProducts) {
      _productsController.text = widget.controller.existingProducts;
    }
    if (_preferencesController.text != widget.controller.preferencesNote) {
      _preferencesController.text = widget.controller.preferencesNote;
    }
  }

  @override
  void dispose() {
    widget.controller.removeListener(_syncTextControllers);
    _productsController.dispose();
    _preferencesController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    await widget.controller.generateRoutine();
    if (!mounted) return;
    context.pushNamed(
      RouteNames.groomingAdvisorRoutine,
      extra: widget.controller,
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final primary = theme.colorScheme.primary;

    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final c = widget.controller;
        return GroomingAdvisorScaffold(
          title: 'GROOMING DETAILS',
          stepIndex: 2,
          totalSteps: 3,
          body: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Your skin & routine',
                style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                  color: onSurface,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                'Share what you know. If anything is uncertain, we default to gentle basics rather than guessing.',
                style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  color: secondary,
                ),
              ),
              const SizedBox(height: 18),

              _Header(
                label: 'Self-reported skin type',
                known: c.knownFromProfile.contains('skinType'),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final option in SkinTypeOption.values)
                    FansiChip(
                      key: Key('skin_type_${option.code}'),
                      label: option.label,
                      selected: c.skinType == option,
                      onTap: () => c.selectSkinType(option),
                    ),
                ],
              ),
              const SizedBox(height: 18),

              _Header(
                label: 'Skin concerns',
                known: c.knownFromProfile.contains('skinConcerns'),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final option in SkinConcernOption.values)
                    FansiChip(
                      key: Key('skin_concern_${option.code}'),
                      label: option.label,
                      selected: c.skinConcerns.contains(option),
                      onTap: () => c.toggleSkinConcern(option),
                    ),
                ],
              ),
              const SizedBox(height: 18),

              const GroomingSectionLabel('Existing products (optional)'),
              const SizedBox(height: 8),
              TextField(
                key: const Key('grooming_existing_products_field'),
                controller: _productsController,
                onChanged: c.setExistingProducts,
                maxLines: 2,
                decoration: InputDecoration(
                  hintText: 'e.g. Gentle face wash, SPF 30 moisturizer',
                  filled: true,
                  fillColor: theme.colorScheme.surfaceContainerLowest,
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(FansivibeRadius.md),
                  ),
                ),
              ),
              const SizedBox(height: 18),

              _Header(
                label: 'Product sensitivities',
                known: c.knownFromProfile.contains('sensitivities'),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final option in ProductSensitivityOption.values)
                    FansiChip(
                      key: Key('sensitivity_${option.code}'),
                      label: option.label,
                      selected: c.sensitivities.contains(option),
                      onTap: () => c.toggleSensitivity(option),
                    ),
                ],
              ),
              const SizedBox(height: 18),

              _Header(
                label: 'Current routine',
                known: c.knownFromProfile.contains('currentRoutine'),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final option in CurrentRoutineLevel.values)
                    FansiChip(
                      label: option.label,
                      selected: c.currentRoutine == option,
                      onTap: () => c.selectCurrentRoutine(option),
                    ),
                ],
              ),
              const SizedBox(height: 18),

              _Header(
                label: 'Available time',
                known: c.knownFromProfile.contains('availableTime'),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final option in GroomingTimeBudget.values)
                    FansiChip(
                      key: Key('grooming_time_${option.code}'),
                      label: option.label,
                      selected: c.availableTime == option,
                      onTap: () => c.selectAvailableTime(option),
                    ),
                ],
              ),
              const SizedBox(height: 18),

              _Header(
                label: 'Budget preference',
                known: c.knownFromProfile.contains('budgetTier'),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final option in GroomingBudgetTier.values)
                    FansiChip(
                      label: option.label,
                      selected: c.budgetTier == option,
                      onTap: () => c.selectBudgetTier(option),
                    ),
                ],
              ),
              const SizedBox(height: 18),

              const GroomingSectionLabel('Preferences (optional)'),
              const SizedBox(height: 8),
              TextField(
                key: const Key('grooming_preferences_field'),
                controller: _preferencesController,
                onChanged: c.setPreferencesNote,
                maxLines: 2,
                decoration: InputDecoration(
                  hintText: 'e.g. Prefer lightweight gel textures',
                  filled: true,
                  fillColor: theme.colorScheme.surfaceContainerLowest,
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(FansivibeRadius.md),
                  ),
                ),
              ),
              const SizedBox(height: 14),

              GroomingSurfaceCard(
                padding: const EdgeInsets.symmetric(
                  horizontal: 14,
                  vertical: 8,
                ),
                child: SwitchListTile.adaptive(
                  key: const Key('grooming_remember_toggle'),
                  contentPadding: EdgeInsets.zero,
                  activeTrackColor: primary,
                  title: Text(
                    'Remember my grooming details',
                    style: FansivibeTypography.bodyMedium.copyWith(
                      fontWeight: FontWeight.w600,
                      color: onSurface,
                    ),
                  ),
                  subtitle: Text(
                    'Save confirmed grooming preferences to your profile without overwriting beard details.',
                    style: FansivibeTypography.labelSmall.copyWith(
                      color: secondary,
                    ),
                  ),
                  value: c.rememberDetails,
                  onChanged: c.setRememberDetails,
                ),
              ),
            ],
          ),
          bottomBar: FansiButton.primary(
            key: const Key('grooming_generate_button'),
            label: 'Build My Routine',
            onPressed: _submit,
          ),
        );
      },
    );
  }
}

class _Header extends StatelessWidget {
  const _Header({required this.label, required this.known});

  final String label;
  final bool known;

  @override
  Widget build(BuildContext context) {
    return Wrap(
      spacing: 8,
      runSpacing: 4,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        GroomingSectionLabel(label),
        if (known) const GroomingKnownBadge(),
      ],
    );
  }
}
