import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_controller.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_engine.dart';
import 'package:fansivibe/features/beard_advisor/domain/beard_advisor_models.dart';
import 'package:fansivibe/features/beard_advisor/presentation/widgets/beard_advisor_widgets.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_chip.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Step 2 of Beard Advisor: Current beard details & styling preferences.
class BeardDetailsScreen extends StatefulWidget {
  const BeardDetailsScreen({super.key, required this.controller});

  final BeardAdvisorController controller;

  @override
  State<BeardDetailsScreen> createState() => _BeardDetailsScreenState();
}

class _BeardDetailsScreenState extends State<BeardDetailsScreen> {
  late final TextEditingController _habitsController;
  late final TextEditingController _notesController;

  @override
  void initState() {
    super.initState();
    _habitsController = TextEditingController(
      text: widget.controller.currentHabits,
    );
    _notesController = TextEditingController(
      text: widget.controller.customNotes,
    );
    widget.controller.addListener(_syncTextControllers);
    widget.controller.loadExistingProfileIfNeeded();
  }

  void _syncTextControllers() {
    if (!mounted) return;
    if (_habitsController.text != widget.controller.currentHabits) {
      _habitsController.text = widget.controller.currentHabits;
    }
    if (_notesController.text != widget.controller.customNotes) {
      _notesController.text = widget.controller.customNotes;
    }
  }

  @override
  void dispose() {
    widget.controller.removeListener(_syncTextControllers);
    _habitsController.dispose();
    _notesController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    await widget.controller.generateRecommendation();
    if (!mounted) return;
    context.pushNamed(RouteNames.beardDirection, extra: widget.controller);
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
        return BeardAdvisorScaffold(
          title: 'BEARD DETAILS',
          stepIndex: 2,
          totalSteps: 4,
          body: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Tell us about your beard',
                style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                  color: onSurface,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                'Only share what you know. Unknown items are handled honestly without guessing.',
                style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  color: secondary,
                ),
              ),
              const SizedBox(height: 18),

              // ── Visual style reference strip ──
              const BeardSectionLabel('Visual style references'),
              const SizedBox(height: 6),
              Text(
                'Tap any style to inspect length, cheek/neck lines, and upkeep.',
                style: FansivibeTypography.labelSmall.copyWith(
                  color: secondary,
                ),
              ),
              const SizedBox(height: 8),
              SizedBox(
                height:
                    152 +
                    (MediaQuery.textScalerOf(context).scale(14) - 14).clamp(
                          0,
                          24,
                        ) *
                        2,
                child: ListView.separated(
                  scrollDirection: Axis.horizontal,
                  itemCount: BeardAdvisorEngine.catalog.length,
                  separatorBuilder: (_, _) => const SizedBox(width: 10),
                  itemBuilder: (context, index) {
                    final entry = BeardAdvisorEngine.catalog[index];
                    return SizedBox(
                      width: 118,
                      child: BeardSurfaceCard(
                        key: Key('beard_ref_card_${entry.id}'),
                        padding: const EdgeInsets.all(8),
                        onTap: () => showBeardVisualReferenceSheet(
                          context,
                          entry: entry,
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            BeardVisualThumbnail(
                              assetPath: entry.assetPath,
                              label: entry.name,
                              height: 84,
                              borderRadius: FansivibeRadius.sm,
                            ),
                            const SizedBox(height: 6),
                            Text(
                              entry.name,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: FansivibeTypography.labelSmall.copyWith(
                                fontWeight: FontWeight.w600,
                                color: onSurface,
                              ),
                            ),
                            Text(
                              '${entry.maintenanceEffort} upkeep',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: FansivibeTypography.labelSmall.copyWith(
                                fontSize: 10,
                                color: secondary,
                              ),
                            ),
                          ],
                        ),
                      ),
                    );
                  },
                ),
              ),
              const SizedBox(height: 18),

              // ── Current length ──
              _SectionHeader(
                label: 'Current beard length',
                known: c.knownFromProfile.contains('length'),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final option in BeardCurrentLength.values)
                    FansiChip(
                      key: Key('beard_length_${option.code}'),
                      label: option.label,
                      selected: c.currentLength == option,
                      onTap: () => c.selectCurrentLength(option),
                    ),
                ],
              ),
              const SizedBox(height: 18),

              // ── Growth & coverage ──
              _SectionHeader(
                label: 'Growth & coverage',
                known: c.knownFromProfile.contains('coverage'),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final option in BeardCoverageOption.values)
                    FansiChip(
                      key: Key('beard_coverage_${option.code}'),
                      label: option.label,
                      selected: c.coverage == option,
                      onTap: () => c.selectCoverage(option),
                    ),
                ],
              ),
              const SizedBox(height: 18),

              // ── Growth pattern (where known) ──
              _SectionHeader(
                label: 'Growth direction (if known)',
                known: c.knownFromProfile.contains('growthDirection'),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final option in BeardGrowthDirectionOption.values)
                    FansiChip(
                      key: Key('beard_growth_${option.code}'),
                      label: option.label,
                      selected: c.growthDirection == option,
                      onTap: () => c.selectGrowthDirection(option),
                    ),
                ],
              ),
              const SizedBox(height: 18),

              // ── Current maintenance habits ──
              const BeardSectionLabel('Current maintenance habits'),
              const SizedBox(height: 8),
              TextField(
                key: const Key('beard_habits_field'),
                controller: _habitsController,
                onChanged: c.setCurrentHabits,
                maxLines: 2,
                decoration: InputDecoration(
                  hintText:
                      'e.g. Trim with 4 mm guard weekly, wash 3x/week (optional)',
                  filled: true,
                  fillColor: theme.colorScheme.surfaceContainerLowest,
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(FansivibeRadius.md),
                  ),
                ),
              ),
              const SizedBox(height: 20),

              // ── Desired appearance ──
              _SectionHeader(
                label: 'Desired appearance',
                known: c.knownFromProfile.contains('appearanceStyle'),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final option in BeardAppearanceStyle.values)
                    FansiChip(
                      key: Key('beard_appearance_${option.code}'),
                      label: option.label,
                      selected: c.appearanceStyle == option,
                      onTap: () => c.selectAppearanceStyle(option),
                    ),
                ],
              ),
              const SizedBox(height: 18),

              // ── Available maintenance time ──
              _SectionHeader(
                label: 'Available maintenance time',
                known: c.knownFromProfile.contains('maintenanceTime'),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final option in BeardMaintenanceTime.values)
                    FansiChip(
                      key: Key('beard_time_${option.code}'),
                      label: option.label,
                      selected: c.maintenanceTime == option,
                      onTap: () => c.selectMaintenanceTime(option),
                    ),
                ],
              ),
              const SizedBox(height: 18),

              // ── Preserve & avoid constraints ──
              _SectionHeader(
                label: 'Preserve & avoid',
                known: c.knownFromProfile.contains('constraints'),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final item in BeardConstraintOptions.all)
                    FansiChip(
                      label: item,
                      selected: c.constraints.contains(item),
                      onTap: () => c.toggleConstraint(item),
                    ),
                ],
              ),
              const SizedBox(height: 18),

              // ── Additional notes ──
              const BeardSectionLabel('Additional notes (optional)'),
              const SizedBox(height: 8),
              TextField(
                key: const Key('beard_notes_field'),
                controller: _notesController,
                onChanged: c.setCustomNotes,
                maxLines: 2,
                decoration: InputDecoration(
                  hintText: 'e.g. No goatee, avoid razor on neck',
                  filled: true,
                  fillColor: theme.colorScheme.surfaceContainerLowest,
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(FansivibeRadius.md),
                  ),
                ),
              ),
              const SizedBox(height: 14),

              // ── Remember details toggle ──
              BeardSurfaceCard(
                padding: const EdgeInsets.symmetric(
                  horizontal: 14,
                  vertical: 8,
                ),
                child: SwitchListTile.adaptive(
                  key: const Key('beard_remember_toggle'),
                  contentPadding: EdgeInsets.zero,
                  activeTrackColor: primary,
                  title: Text(
                    'Remember my beard details',
                    style: FansivibeTypography.bodyMedium.copyWith(
                      fontWeight: FontWeight.w600,
                      color: onSurface,
                    ),
                  ),
                  subtitle: Text(
                    'Save confirmed beard details to your profile without affecting grooming routine data.',
                    style: FansivibeTypography.labelSmall.copyWith(
                      color: secondary,
                    ),
                  ),
                  value: c.rememberDetails,
                  onChanged: c.setRememberDetails,
                ),
              ),
              const SizedBox(height: 12),
            ],
          ),
          bottomBar: FansiButton.primary(
            key: const Key('beard_generate_button'),
            label: 'See Recommendations',
            onPressed: _submit,
          ),
        );
      },
    );
  }
}

class _SectionHeader extends StatelessWidget {
  const _SectionHeader({required this.label, required this.known});

  final String label;
  final bool known;

  @override
  Widget build(BuildContext context) {
    return Wrap(
      spacing: 8,
      runSpacing: 4,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [BeardSectionLabel(label), if (known) const BeardKnownBadge()],
    );
  }
}
