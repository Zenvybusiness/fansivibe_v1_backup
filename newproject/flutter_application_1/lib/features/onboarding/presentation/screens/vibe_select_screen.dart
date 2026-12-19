import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/onboarding/data/onboarding_data.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class VibeSelectScreen extends StatefulWidget {
  const VibeSelectScreen({super.key});

  @override
  State<VibeSelectScreen> createState() => _VibeSelectScreenState();
}

class _VibeSelectScreenState extends State<VibeSelectScreen> {
  StyleVibe? _selected;

  static const _images = {
    StyleVibe.minimalist: 'wp1_soft_contrast_v3_480.webp',
    StyleVibe.bold: 'wp2_courtyard_celebration_v1_480.webp',
    StyleVibe.classic: 'discover_look_modern_classics.jpg',
    StyleVibe.trendy: 'discover_look_urban_minimal.jpg',
    StyleVibe.natural: 'wp3_wardrobe_layers_v1_480.webp',
    StyleVibe.edgy: 'discover_foryou_silhouette.jpg',
  };

  void _continue({required bool photoPath, required bool requiredChoice}) {
    if (photoPath && requiredChoice && _selected == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Select a style to continue')),
      );
      return;
    }
    final vibe = _selected?.name;
    if (vibe != null) LocalStorage.vibe = vibe;
    if (photoPath) {
      context.pushNamed(RouteNames.cameraPermission, extra: {'vibe': vibe});
    } else {
      if (!AuthSession.isAuthenticated) LocalStorage.savedLocally = true;
      context.goNamed(RouteNames.discover, extra: {'vibe': vibe});
    }
  }

  @override
  Widget build(BuildContext context) {
    final extra = GoRouterState.of(context).extra as Map<String, dynamic>?;
    final photoPath = extra?['photoPath'] as bool? ?? true;
    final requiredChoice =
        photoPath && (extra?['vibeRequired'] as bool? ?? true);

    return Scaffold(
      appBar: AppBar(title: const Text('Style choices')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 30),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Semantics(
                    header: true,
                    child: Text(
                      'What would you wear?',
                      style: FansivibeTypography.headlineMediumWithFamily,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    requiredChoice
                        ? 'Pick a style before continuing to this assessment.'
                        : 'Pick a style for your starting experience. This choice is optional and stays on this device.',
                  ),
                  const SizedBox(height: 16),
                  LayoutBuilder(
                    builder: (context, constraints) {
                      return Wrap(
                        spacing: 10,
                        runSpacing: 10,
                        children: [
                          for (final vibe in StyleVibe.values)
                            SizedBox(
                              width: (constraints.maxWidth - 10) / 2,
                              child: _buildChoice(vibe),
                            ),
                        ],
                      );
                    },
                  ),
                  const SizedBox(height: 20),
                  FansiButton.primary(
                    label: 'Continue',
                    onPressed: () => _continue(
                      photoPath: photoPath,
                      requiredChoice: requiredChoice,
                    ),
                  ),
                  if (!requiredChoice)
                    FansiButton.tertiary(
                      label: 'Skip style choice',
                      onPressed: () {
                        _selected = null;
                        _continue(photoPath: photoPath, requiredChoice: false);
                      },
                    ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildChoice(StyleVibe vibe) {
    final selected = _selected == vibe;
    return Semantics(
      selected: selected,
      button: true,
      child: Material(
        color: selected
            ? FansivibeColors.primaryContainer
            : FansivibeColors.surfaceContainerLow,
        shape: RoundedRectangleBorder(
          borderRadius: FansivibeRadius.mdBorder,
          side: BorderSide(
            color: selected
                ? FansivibeColors.primary
                : FansivibeColors.outlineVariant,
          ),
        ),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: () => setState(() => _selected = selected ? null : vibe),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              AspectRatio(
                aspectRatio: 1.5,
                child: Image.asset(
                  'assets/images/${_images[vibe]}',
                  fit: BoxFit.cover,
                  alignment: const Alignment(0, -.4),
                  excludeFromSemantics: true,
                ),
              ),
              ConstrainedBox(
                constraints: const BoxConstraints(minHeight: 48),
                child: Padding(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 8,
                  ),
                  child: Row(
                    children: [
                      Expanded(
                        child: Text(
                          vibe.label,
                          style: FansivibeTypography.labelMediumWithFamily,
                        ),
                      ),
                      if (selected) const Icon(Icons.check_rounded, size: 18),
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
