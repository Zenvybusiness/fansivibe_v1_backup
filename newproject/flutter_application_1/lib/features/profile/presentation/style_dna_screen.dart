import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/profile/presentation/widgets/profile_landing_sections.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Approved My Style DNA subpage: six vertically stacked domain cards.
class StyleDnaScreen extends StatelessWidget {
  const StyleDnaScreen({super.key});

  static const _domains = [
    (key: 'face', title: 'Face intelligence', icon: Icons.face_outlined),
    (key: 'hair', title: 'Hair intelligence', icon: Icons.content_cut_rounded),
    (key: 'beard', title: 'Beard intelligence', icon: Icons.person_outline_rounded),
    (key: 'colour', title: 'Colour intelligence', icon: Icons.palette_outlined),
    (key: 'body', title: 'Body & fit intelligence', icon: Icons.straighten_rounded),
    (key: 'grooming', title: 'Grooming intelligence', icon: Icons.spa_outlined),
  ];

  void _openDomain(BuildContext context, String key) {
    switch (key) {
      case 'face':
        context.pushNamed(RouteNames.faceIntelligence);
      case 'hair':
        context.pushNamed(RouteNames.hairIntelligence);
      case 'beard':
        context.pushNamed(RouteNames.beardIntelligence);
      case 'colour':
        context.pushNamed(RouteNames.colourIntelligence);
      case 'body':
        context.pushNamed(RouteNames.bodyFitIntelligence);
      case 'grooming':
        context.pushNamed(RouteNames.groomingIntelligence);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: FansivibeColors.surface,
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final horizontalPadding = maxWidth > 600 ? 48.0 : 20.0;
            final contentMaxWidth = maxWidth > 600 ? 520.0 : double.infinity;
            return SingleChildScrollView(
              physics: const BouncingScrollPhysics(),
              child: Center(
                child: ConstrainedBox(
                  constraints: BoxConstraints(maxWidth: contentMaxWidth),
                  child: Padding(
                    padding: EdgeInsets.symmetric(
                      horizontal: horizontalPadding,
                      vertical: FansivibeSpacing.sm,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Row(
                          children: [
                            IconButton(
                              tooltip: 'Back',
                              onPressed: () => context.canPop()
                                  ? context.pop()
                                  : context.goNamed(RouteNames.profile),
                              icon: const Icon(Icons.arrow_back),
                            ),
                            Expanded(
                              child: Text(
                                'My Style DNA',
                                textAlign: TextAlign.center,
                                style: FansivibeTypography.titleLarge,
                              ),
                            ),
                            IconButton(
                              tooltip: 'Settings',
                              onPressed: () =>
                                  context.pushNamed(RouteNames.profileSettings),
                              icon: const Icon(Icons.settings_outlined),
                            ),
                          ],
                        ),
                        const SizedBox(height: FansivibeSpacing.md),
                        Text(
                          'APPEARANCE UNDERSTANDING',
                          style: FansivibeTypography.labelSmall.copyWith(
                            color: FansivibeColors.primary,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 1.4,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'Understand your appearance',
                          style: FansivibeTypography.headlineMedium,
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Explore, confirm and manage your personal characteristics.',
                          style: FansivibeTypography.bodyMedium,
                        ),
                        const SizedBox(height: FansivibeSpacing.lg),
                        for (final domain in _domains) ...[
                          StyleDomainCard(
                            key: Key('style-dna-domain-${domain.key}'),
                            icon: domain.icon,
                            title: domain.title,
                            onTap: () => _openDomain(context, domain.key),
                          ),
                          const SizedBox(height: FansivibeSpacing.sm + 4),
                        ],
                        const SizedBox(height: FansivibeSpacing.sm),
                        Text(
                          'Your characteristics help guide recommendations. They do not restrict what you can wear.',
                          style: FansivibeTypography.bodyMedium,
                        ),
                        const SizedBox(height: FansivibeSpacing.lg),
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
}
