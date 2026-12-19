import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/shared/components/curated_outfit_card.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_editorial.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class EntryScreen extends StatelessWidget {
  const EntryScreen({super.key});

  void _explore(BuildContext context) {
    LocalStorage.savedLocally = true;
    context.goNamed(RouteNames.discover);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(FansivibeSpacing.lg),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 840),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  FansiBrandHeader(
                    actions: [
                      FansiButton.tertiary(
                        label: 'Sign In',
                        onPressed: () => context.pushNamed(RouteNames.signIn),
                      ),
                    ],
                  ),
                  const SizedBox(height: FansivibeSpacing.md),
                  Semantics(
                    header: true,
                    child: Text(
                      'Find your style.',
                      style: FansivibeTypography.headlineMediumWithFamily,
                    ),
                  ),
                  const SizedBox(height: FansivibeSpacing.sm),
                  const Text(
                    'Discover looks you love, build outfits and make more of your wardrobe.',
                  ),
                  const SizedBox(height: FansivibeSpacing.md),
                  FansiButton.primary(
                    label: 'Explore looks',
                    icon: Icons.explore_outlined,
                    onPressed: () => _explore(context),
                  ),
                  const SizedBox(height: FansivibeSpacing.xs),
                  const Text('Browse as a guest. No account needed.'),
                  const SizedBox(height: FansivibeSpacing.md),
                  FansiButton.tertiary(
                    label: 'Create Account',
                    onPressed: () =>
                        context.pushNamed(RouteNames.createAccount),
                  ),
                  Wrap(
                    spacing: FansivibeSpacing.sm,
                    runSpacing: FansivibeSpacing.xs,
                    children: [
                      TextButton.icon(
                        icon: const Icon(Icons.checkroom_outlined),
                        label: const Text('Choose a style'),
                        onPressed: () => context.pushNamed(
                          RouteNames.vibeSelect,
                          extra: {'photoPath': false, 'vibeRequired': false},
                        ),
                      ),
                      TextButton.icon(
                        icon: const Icon(Icons.camera_alt_outlined),
                        label: const Text('Analyze My Style'),
                        onPressed: () =>
                            context.pushNamed(RouteNames.cameraPermission),
                      ),
                    ],
                  ),
                  const SizedBox(height: FansivibeSpacing.sm),
                  const CuratedOutfitCard(compact: true),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
