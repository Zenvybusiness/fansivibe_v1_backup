import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';

class HomeQuickActions extends StatelessWidget {
  const HomeQuickActions({super.key});

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final columns = constraints.maxWidth >= 630 ? 4 : 2;
      final width = (constraints.maxWidth - 8 * (columns - 1)) / columns;
      return Wrap(
        spacing: 8,
        runSpacing: 8,
        children: [
          for (final (label, icon, route) in [
            (
              'Build an Outfit',
              Icons.checkroom_outlined,
              RouteNames.buildOutfit,
            ),
            (
              'Scan My Outfit',
              Icons.photo_camera_outlined,
              RouteNames.scanOutfit,
            ),
            (
              'Style an Event',
              Icons.calendar_today_outlined,
              RouteNames.events,
            ),
            ('Ask Stylist', Icons.auto_awesome_outlined, RouteNames.assistant),
          ])
            SizedBox(
              width: width,
              child: FilledButton.tonal(
                style: FilledButton.styleFrom(
                  backgroundColor: FansivibeColors.surfaceContainerLow,
                  foregroundColor: FansivibeColors.primary,
                  shape: RoundedRectangleBorder(
                    borderRadius: FansivibeRadius.smdBorder,
                  ),
                  padding: const EdgeInsets.symmetric(
                    horizontal: 7,
                    vertical: 9,
                  ),
                  minimumSize: const Size(48, 62),
                ),
                onPressed: () => context.pushNamed(route),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(icon, size: 22),
                    const SizedBox(height: 4),
                    Text(label, textAlign: TextAlign.center),
                  ],
                ),
              ),
            ),
        ],
      );
    },
  );
}
