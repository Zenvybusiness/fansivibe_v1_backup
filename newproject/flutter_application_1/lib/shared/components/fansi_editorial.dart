import 'package:flutter/material.dart';

import '../theme/fansivibe_colors.dart';
import '../theme/fansivibe_layout.dart';
import '../theme/fansivibe_radius.dart';
import '../theme/fansivibe_typography.dart';

class FansiBrandHeader extends StatelessWidget {
  const FansiBrandHeader({super.key, this.actions = const []});

  final List<Widget> actions;

  @override
  Widget build(BuildContext context) => Row(
    children: [
      const Icon(Icons.bolt_rounded, size: 22, color: FansivibeColors.primary),
      const SizedBox(width: 5),
      Expanded(
        child: Text(
          'Fansivibe',
          style: FansivibeTypography.headlineMedium.copyWith(
            fontSize: 21,
            fontWeight: FontWeight.w700,
            color: FansivibeColors.primary,
          ),
        ),
      ),
      ...actions,
    ],
  );
}

class FansiEditorialHero extends StatelessWidget {
  const FansiEditorialHero({
    super.key,
    required this.image,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  final Widget image;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => ClipRRect(
    borderRadius: FansivibeRadius.smdBorder,
    child: Semantics(
      button: true,
      child: AspectRatio(
        aspectRatio: switch (MediaQuery.textScalerOf(context).scale(16)) {
          > 32 => 1.1,
          > 24 => 1.35,
          _ => FansivibeLayout.editorialAspectRatio,
        },
        child: Stack(
          fit: StackFit.expand,
          children: [
            ColoredBox(
              color: FansivibeColors.surfaceContainerHigh,
              child: image,
            ),
            const DecoratedBox(
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: [Colors.transparent, Color(0xDE182219)],
                  stops: [.35, 1],
                ),
              ),
            ),
            Positioned(
              left: 14,
              right: 12,
              bottom: 12,
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          title,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: FansivibeTypography.headlineMedium.copyWith(
                            fontSize: 23,
                            fontWeight: FontWeight.w600,
                            color: Colors.white,
                          ),
                        ),
                        Text(
                          subtitle,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: FansivibeTypography.bodyMedium.copyWith(
                            color: Colors.white,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  const CircleAvatar(
                    radius: 19,
                    backgroundColor: FansivibeColors.surface,
                    foregroundColor: FansivibeColors.primary,
                    child: Icon(Icons.arrow_forward_rounded, size: 19),
                  ),
                ],
              ),
            ),
            Material(
              color: Colors.transparent,
              child: InkWell(onTap: onTap),
            ),
          ],
        ),
      ),
    ),
  );
}

class FansiActionRow extends StatelessWidget {
  const FansiActionRow({
    super.key,
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
    this.highlight = false,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;
  final bool highlight;

  @override
  Widget build(BuildContext context) => Material(
    color: highlight ? FansivibeColors.primaryContainer : Colors.transparent,
    borderRadius: FansivibeRadius.smBorder,
    child: InkWell(
      borderRadius: FansivibeRadius.smBorder,
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 6),
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: 42),
          child: Row(
            children: [
              Container(
                width: 36,
                height: 36,
                decoration: BoxDecoration(
                  color: FansivibeColors.surfaceContainerLow,
                  borderRadius: FansivibeRadius.smBorder,
                ),
                child: Icon(icon, size: 20, color: FansivibeColors.primary),
              ),
              const SizedBox(width: 9),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Text(
                      title,
                      style: FansivibeTypography.bodyMedium.copyWith(
                        color: FansivibeColors.onSurface,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    if (subtitle.isNotEmpty)
                      Text(subtitle, style: FansivibeTypography.labelSmall),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right_rounded, size: 20),
            ],
          ),
        ),
      ),
    ),
  );
}
