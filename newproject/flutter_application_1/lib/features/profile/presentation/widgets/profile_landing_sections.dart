import 'package:flutter/material.dart';

import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Scoped Profile landing components following the approved prototype
/// structure with the existing cream-and-green design system.

class ProfileTopBar extends StatelessWidget {
  const ProfileTopBar({super.key, required this.onSettings, this.onBack});

  final VoidCallback onSettings;
  final VoidCallback? onBack;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        if (onBack != null)
          IconButton(
            key: const Key('profile_back_button'),
            tooltip: 'Back',
            onPressed: onBack,
            icon: const Icon(Icons.arrow_back_rounded),
          ),
        Expanded(
          child: Text(
            'FANSIVIBE',
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: FansivibeTypography.labelMedium.copyWith(
              color: FansivibeColors.primary,
              fontWeight: FontWeight.w700,
              letterSpacing: 3.4,
            ),
          ),
        ),
        IconButton(
          tooltip: 'Settings',
          onPressed: onSettings,
          icon: const Icon(Icons.settings_outlined),
        ),
      ],
    );
  }
}

class ProfileStyleIdCard extends StatelessWidget {
  const ProfileStyleIdCard({
    super.key,
    required this.initials,
    required this.name,
    required this.onEdit,
    this.handle,
  });

  final String initials;
  final String name;
  final String? handle;
  final VoidCallback onEdit;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(FansivibeSpacing.md),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.mdBorder,
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          final stackAction =
              constraints.maxWidth < 300 ||
              MediaQuery.textScalerOf(context).scale(1) > 1.3;
          final avatar = CircleAvatar(
            radius: 27,
            backgroundColor: FansivibeColors.primaryContainer,
            foregroundColor: FansivibeColors.primary,
            child: Text(
              initials,
              style: FansivibeTypography.titleLarge.copyWith(
                color: FansivibeColors.primary,
              ),
            ),
          );
          final details = Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'MY STYLE ID',
                style: FansivibeTypography.labelSmall.copyWith(
                  color: FansivibeColors.secondary,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 1.4,
                ),
              ),
              const SizedBox(height: 2),
              Text(
                name,
                style: FansivibeTypography.titleLarge,
              ),
              if (handle != null && handle!.isNotEmpty)
                Text(
                  '@${handle!.toLowerCase()}',
                  style: FansivibeTypography.bodyMedium,
                ),
            ],
          );
          final edit = TextButton(
            onPressed: onEdit,
            child: const Text('Edit profile'),
          );
          if (stackAction) {
            return Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    avatar,
                    const SizedBox(width: FansivibeSpacing.sm + 4),
                    Expanded(child: details),
                  ],
                ),
                Align(alignment: Alignment.centerRight, child: edit),
              ],
            );
          }
          return Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              avatar,
              const SizedBox(width: FansivibeSpacing.sm + 4),
              Expanded(child: details),
              edit,
            ],
          );
        },
      ),
    );
  }
}

class StyleDnaSummaryCard extends StatelessWidget {
  const StyleDnaSummaryCard({
    super.key,
    required this.faceShape,
    required this.hairAndBeard,
    required this.skinTone,
    required this.bodyAndFit,
    required this.onView,
  });

  final String? faceShape;
  final String? hairAndBeard;
  final String? skinTone;
  final String? bodyAndFit;
  final VoidCallback onView;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(FansivibeSpacing.md),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.mdBorder,
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              const Icon(
                Icons.auto_awesome_outlined,
                size: 14,
                color: FansivibeColors.primary,
              ),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  'YOUR PERSONAL INTELLIGENCE',
                  style: FansivibeTypography.labelSmall.copyWith(
                    color: FansivibeColors.secondary,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 1.2,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.sm + 4),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'My Style DNA',
                      style: FansivibeTypography.headlineMedium.copyWith(
                        fontSize: 22,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Understand your appearance and receive more relevant styling guidance.',
                      style: FansivibeTypography.bodyMedium,
                    ),
                  ],
                ),
              ),
              const SizedBox(width: FansivibeSpacing.sm),
              const _DnaIllustration(),
            ],
          ),
          const SizedBox(height: FansivibeSpacing.md),
          _summaryRow(
            _DnaSummaryTile(
              key: const Key('style-dna-summary-face'),
              icon: Icons.face_outlined,
              label: 'Face shape',
              value: faceShape,
            ),
            _DnaSummaryTile(
              key: const Key('style-dna-summary-hair-beard'),
              icon: Icons.content_cut_rounded,
              label: 'Hair & beard',
              value: hairAndBeard,
            ),
          ),
          const SizedBox(height: FansivibeSpacing.sm + 2),
          _summaryRow(
            _DnaSummaryTile(
              key: const Key('style-dna-summary-skin'),
              icon: Icons.palette_outlined,
              label: 'Skin tone',
              value: skinTone,
            ),
            _DnaSummaryTile(
              key: const Key('style-dna-summary-body'),
              icon: Icons.accessibility_new_rounded,
              label: 'Body & fit',
              value: bodyAndFit,
            ),
          ),
          const SizedBox(height: FansivibeSpacing.md),
          FansiButton.primary(
            label: 'View my Style DNA',
            expanded: true,
            onPressed: onView,
          ),
          const SizedBox(height: FansivibeSpacing.sm),
          Text(
            'Complete only the information you want to share.',
            textAlign: TextAlign.center,
            style: FansivibeTypography.bodyMedium,
          ),
        ],
      ),
    );
  }
}

/// Two summary tiles with equal heights within the row.
Widget _summaryRow(Widget left, Widget right) => IntrinsicHeight(
  child: Row(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Expanded(child: left),
      const SizedBox(width: FansivibeSpacing.sm + 2),
      Expanded(child: right),
    ],
  ),
);

class _DnaSummaryTile extends StatelessWidget {
  const _DnaSummaryTile({
    super.key,
    required this.icon,
    required this.label,
    required this.value,
  });

  final IconData icon;
  final String label;
  final String? value;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(FansivibeSpacing.sm + 4),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainer,
        borderRadius: FansivibeRadius.smdBorder,
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 18, color: FansivibeColors.primary),
          const SizedBox(height: 6),
          Text(
            label,
            style: FansivibeTypography.labelSmall.copyWith(
              color: FansivibeColors.onSurface,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            value ?? 'Not assessed',
            style: FansivibeTypography.bodyMedium,
          ),
        ],
      ),
    );
  }
}

class _DnaIllustration extends StatelessWidget {
  const _DnaIllustration();

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 52,
      height: 52,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: FansivibeColors.primaryContainer,
        border: Border.all(
          color: FansivibeColors.primary.withValues(alpha: 0.35),
        ),
      ),
      child: const Icon(
        Icons.explore_outlined,
        color: FansivibeColors.primary,
      ),
    );
  }
}

class ProfileSectionHeader extends StatelessWidget {
  const ProfileSectionHeader({
    super.key,
    required this.title,
    this.actionLabel,
    this.onAction,
  });

  final String title;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: Text(title, style: FansivibeTypography.titleLarge),
        ),
        if (actionLabel != null)
          TextButton(
            onPressed: onAction,
            child: Text(actionLabel!),
          ),
      ],
    );
  }
}

class ProfileTileData {
  const ProfileTileData({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;
}

class ProfileTiledMenu extends StatelessWidget {
  const ProfileTiledMenu({super.key, required this.items});

  final List<ProfileTileData> items;

  @override
  Widget build(BuildContext context) {
    const gap = FansivibeSpacing.sm + 2;
    final rows = <Widget>[];
    for (var i = 0; i < items.length; i += 2) {
      rows.add(
        IntrinsicHeight(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Expanded(child: _ProfileMenuTile(item: items[i])),
              const SizedBox(width: gap),
              Expanded(
                child: i + 1 < items.length
                    ? _ProfileMenuTile(item: items[i + 1])
                    : const SizedBox.shrink(),
              ),
            ],
          ),
        ),
      );
      if (i + 2 < items.length) rows.add(const SizedBox(height: gap));
    }
    return Column(children: rows);
  }
}

/// One 2×2 tile. Row heights are equalized by the parent, and the content
/// grows freely so large text never clips.
class _ProfileMenuTile extends StatelessWidget {
  const _ProfileMenuTile({required this.item});

  final ProfileTileData item;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: FansivibeColors.surfaceContainerLow,
      borderRadius: FansivibeRadius.baseBorder,
      child: InkWell(
        borderRadius: FansivibeRadius.baseBorder,
        onTap: item.onTap,
        child: Container(
          key: ValueKey('personal-tile-${item.title}'),
          padding: const EdgeInsets.all(FansivibeSpacing.sm + 4),
          decoration: BoxDecoration(
            borderRadius: FansivibeRadius.baseBorder,
            border: Border.all(color: FansivibeColors.outlineVariant),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(item.icon, size: 20, color: FansivibeColors.primary),
                  const Spacer(),
                  const Icon(
                    Icons.chevron_right_rounded,
                    size: 18,
                    color: FansivibeColors.secondary,
                  ),
                ],
              ),
              const SizedBox(height: FansivibeSpacing.sm),
              Text(
                item.title,
                style: FansivibeTypography.bodyMedium.copyWith(
                  color: FansivibeColors.onSurface,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 2),
              Text(
                item.subtitle,
                style: FansivibeTypography.bodyMedium.copyWith(fontSize: 12),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class ProfileMenuList extends StatelessWidget {
  const ProfileMenuList({super.key, required this.items});

  final List<ProfileTileData> items;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.baseBorder,
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        children: [
          for (var i = 0; i < items.length; i++) ...[
            if (i > 0)
              const Divider(height: 1, color: FansivibeColors.outlineVariant),
            Material(
              color: Colors.transparent,
              child: InkWell(
                borderRadius: i == 0
                    ? const BorderRadius.vertical(
                        top: Radius.circular(FansivibeRadius.base),
                      )
                    : i == items.length - 1
                    ? const BorderRadius.vertical(
                        bottom: Radius.circular(FansivibeRadius.base),
                      )
                    : BorderRadius.zero,
                onTap: items[i].onTap,
                child: Padding(
                  padding: const EdgeInsets.symmetric(
                    horizontal: FansivibeSpacing.md,
                    vertical: FansivibeSpacing.sm + 4,
                  ),
                  child: Row(
                    children: [
                      Icon(
                        items[i].icon,
                        size: 20,
                        color: FansivibeColors.primary,
                      ),
                      const SizedBox(width: FansivibeSpacing.sm + 4),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              items[i].title,
                              style: FansivibeTypography.bodyMedium.copyWith(
                                color: FansivibeColors.onSurface,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              items[i].subtitle,
                              style: FansivibeTypography.bodyMedium.copyWith(
                                fontSize: 12,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const Icon(
                        Icons.chevron_right_rounded,
                        color: FansivibeColors.secondary,
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class ProfileLooksStrip extends StatelessWidget {
  const ProfileLooksStrip({
    super.key,
    required this.hairstyleCount,
    required this.outfitCount,
    required this.beardCount,
    required this.onViewAll,
    required this.onOpen,
  });

  final int hairstyleCount;
  final int outfitCount;
  final int beardCount;
  final VoidCallback onViewAll;
  final VoidCallback onOpen;

  @override
  Widget build(BuildContext context) {
    final entries = [
      (label: 'Hairstyles', count: hairstyleCount, icon: Icons.face_rounded),
      (label: 'Outfits', count: outfitCount, icon: Icons.checkroom_rounded),
      (label: 'Beard styles', count: beardCount, icon: Icons.spa_rounded),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        ProfileSectionHeader(
          title: 'My Looks',
          actionLabel: 'View all',
          onAction: onViewAll,
        ),
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            for (var i = 0; i < entries.length; i++) ...[
              if (i > 0) const SizedBox(width: FansivibeSpacing.sm),
              Expanded(
                child: _LookCategoryCard(
                  label: entries[i].label,
                  count: entries[i].count,
                  icon: entries[i].icon,
                  onTap: onOpen,
                ),
              ),
            ],
          ],
        ),
      ],
    );
  }
}

/// One My Looks category: full-width visual with a consistent portrait ratio.
class _LookCategoryCard extends StatelessWidget {
  const _LookCategoryCard({
    required this.label,
    required this.count,
    required this.icon,
    required this.onTap,
  });

  final String label;
  final int count;
  final IconData icon;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: FansivibeRadius.smBorder,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          AspectRatio(
            aspectRatio: 3 / 4,
            child: Container(
              key: ValueKey('looks-visual-$label'),
              decoration: BoxDecoration(
                color: FansivibeColors.surfaceContainerHigh,
                borderRadius: FansivibeRadius.smBorder,
              ),
              child: Icon(icon, color: FansivibeColors.primary, size: 28),
            ),
          ),
          const SizedBox(height: 4),
          Text(
            label,
            style: FansivibeTypography.bodyMedium.copyWith(
              color: FansivibeColors.onSurface,
              fontWeight: FontWeight.w700,
              fontSize: 12,
            ),
          ),
          Text(
            count == 0 ? 'No saved looks yet' : '$count saved',
            style: FansivibeTypography.bodyMedium.copyWith(fontSize: 10.5),
          ),
        ],
      ),
    );
  }
}

class StyleDomainCard extends StatelessWidget {
  const StyleDomainCard({
    super.key,
    required this.icon,
    required this.title,
    required this.onTap,
    this.subtitle = 'Review your characteristics',
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: FansivibeColors.surfaceContainerLow,
      borderRadius: FansivibeRadius.mdBorder,
      child: InkWell(
        borderRadius: FansivibeRadius.mdBorder,
        onTap: onTap,
        child: Container(
          padding: const EdgeInsets.all(FansivibeSpacing.md),
          decoration: BoxDecoration(
            borderRadius: FansivibeRadius.mdBorder,
            border: Border.all(color: FansivibeColors.outlineVariant),
          ),
          child: Row(
            children: [
              Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  color: FansivibeColors.primaryContainer,
                  borderRadius: FansivibeRadius.smdBorder,
                ),
                child: Icon(icon, color: FansivibeColors.primary),
              ),
              const SizedBox(width: FansivibeSpacing.md),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(title, style: FansivibeTypography.titleLarge),
                    const SizedBox(height: 2),
                    Text(subtitle, style: FansivibeTypography.bodyMedium),
                  ],
                ),
              ),
              const Icon(
                Icons.chevron_right_rounded,
                color: FansivibeColors.secondary,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
