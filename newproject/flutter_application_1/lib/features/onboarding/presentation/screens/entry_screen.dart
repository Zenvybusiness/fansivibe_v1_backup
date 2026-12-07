import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/shared/components/curated_outfit_card.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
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
                  Wrap(
                    alignment: WrapAlignment.spaceBetween,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      Text(
                        'FANSIVIBE',
                        style: FansivibeTypography.titleLargeWithFamily,
                      ),
                      TextButton(
                        onPressed: () => context.pushNamed(RouteNames.signIn),
                        child: const Text('Sign In'),
                      ),
                    ],
                  ),
                  const SizedBox(height: FansivibeSpacing.sm),
                  Text(
                    'An outfit to start with',
                    style: FansivibeTypography.headlineMediumWithFamily,
                  ),
                  const SizedBox(height: FansivibeSpacing.md),
                  FansiButton.primary(
                    label: 'Explore looks',
                    onPressed: () => _explore(context),
                  ),
                  const SizedBox(height: FansivibeSpacing.md),
                  const CuratedOutfitCard(),
                  const SizedBox(height: FansivibeSpacing.md),
                  FansiButton.secondary(
                    label: 'Analyze My Style',
                    onPressed: () =>
                        context.pushNamed(RouteNames.cameraPermission),
                  ),
                  const SizedBox(height: FansivibeSpacing.sm),
                  const Text(
                    'Optional photo preview. Sign in if you want to save the analysis.',
                    textAlign: TextAlign.center,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
