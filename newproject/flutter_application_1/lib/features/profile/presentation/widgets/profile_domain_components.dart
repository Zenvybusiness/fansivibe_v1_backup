import 'package:flutter/material.dart';

import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Shared layout for the Style DNA domain detail pages.

class ProfileDomainPage extends StatelessWidget {
  const ProfileDomainPage({
    super.key,
    required this.title,
    required this.eyebrow,
    required this.heading,
    required this.description,
    required this.children,
    this.onBack,
  });

  final String title;
  final String eyebrow;
  final String heading;
  final String description;
  final List<Widget> children;
  final VoidCallback? onBack;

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
                              onPressed: onBack,
                              icon: const Icon(Icons.arrow_back),
                            ),
                            Expanded(
                              child: Text(
                                title,
                                textAlign: TextAlign.center,
                                style: FansivibeTypography.titleLarge,
                              ),
                            ),
                            const SizedBox(width: 48),
                          ],
                        ),
                        const SizedBox(height: FansivibeSpacing.md),
                        Text(
                          eyebrow,
                          style: FansivibeTypography.labelSmall.copyWith(
                            color: FansivibeColors.primary,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 1.4,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(heading, style: FansivibeTypography.headlineMedium),
                        const SizedBox(height: 4),
                        Text(
                          description,
                          style: FansivibeTypography.bodyMedium,
                        ),
                        const SizedBox(height: FansivibeSpacing.lg),
                        ...children,
                        const SizedBox(height: FansivibeSpacing.lg),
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

class ProfileCharacteristicCard extends StatelessWidget {
  const ProfileCharacteristicCard({
    super.key,
    required this.id,
    required this.icon,
    required this.title,
    required this.value,
    this.status,
    this.details = const [],
    this.actions = const [],
  });

  final String id;
  final IconData icon;
  final String title;
  final String? value;
  final String? status;
  final List<(String, String)> details;
  final List<Widget> actions;

  @override
  Widget build(BuildContext context) {
    return Container(
      key: ValueKey('domain-characteristic-$id'),
      margin: const EdgeInsets.only(bottom: FansivibeSpacing.sm + 4),
      padding: const EdgeInsets.all(FansivibeSpacing.md),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.mdBorder,
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: FansivibeColors.primaryContainer,
                  borderRadius: FansivibeRadius.smdBorder,
                ),
                child: Icon(icon, color: FansivibeColors.primary, size: 20),
              ),
              const SizedBox(width: FansivibeSpacing.sm + 4),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(title, style: FansivibeTypography.titleLarge),
                    const SizedBox(height: 2),
                    Text(
                      value ?? 'Not assessed',
                      style: FansivibeTypography.bodyMedium.copyWith(
                        color: FansivibeColors.onSurface,
                      ),
                    ),
                    if (status != null) ...[
                      const SizedBox(height: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 3,
                        ),
                        decoration: BoxDecoration(
                          color: FansivibeColors.surfaceContainer,
                          borderRadius: FansivibeRadius.fullBorder,
                          border: Border.all(
                            color: FansivibeColors.outlineVariant,
                          ),
                        ),
                        child: Text(
                          status!,
                          style: FansivibeTypography.labelSmall.copyWith(
                            fontSize: 10,
                            color: FansivibeColors.secondary,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
          if (details.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.sm + 4),
            for (final detail in details)
              Padding(
                padding: const EdgeInsets.only(bottom: 3),
                child: Text(
                  '${detail.$1}: ${detail.$2}',
                  style: FansivibeTypography.bodyMedium.copyWith(fontSize: 12),
                ),
              ),
          ],
          if (actions.isNotEmpty) ...[
            const SizedBox(height: FansivibeSpacing.xs),
            Wrap(spacing: 4, children: actions),
          ],
        ],
      ),
    );
  }
}

/// Existing wire states interpreted without inventing new status values.
String profileAttributeStatus(UserAttributeProvenance? evidence) {
  if (evidence == null) return 'Not assessed';
  if (evidence.isUserProtected) return 'Confirmed';
  if (evidence.isPotentiallyOutdated) return 'Possibly outdated';
  if (evidence.isInsufficientEvidence) return 'Insufficient evidence';
  if (evidence.isEstimatedOrInferred) return 'Estimated · review';
  if (evidence.isUnknown) return 'Needs review';
  return 'Recorded';
}

String subjectStatus(FacialSubjectEvidence? evidence) {
  if (evidence == null) return 'Not assessed';
  return switch (evidence.status) {
    'confirmed' => 'Confirmed',
    'estimated' => 'Estimated · review',
    'inferred' => 'Inferred · review',
    'insufficient_evidence' => 'Insufficient evidence',
    'outdated' => 'Possibly outdated',
    _ => 'Not assessed',
  };
}

String formatProfileValue(Object? value) {
  if (value == null) return 'Not assessed';
  if (value is Map) {
    final parts = <String>[];
    value.forEach((key, item) {
      if (item == null) return;
      final formatted = formatProfileValue(item);
      if (formatted == 'Not assessed') return;
      parts.add('${humanizeProfileKey(key)}: $formatted');
    });
    return parts.isEmpty ? 'Not assessed' : parts.join(' · ');
  }
  if (value is List) {
    final parts = value
        .map(formatProfileValue)
        .where((e) => e != 'Not assessed');
    return parts.isEmpty ? 'Not assessed' : parts.join(', ');
  }
  if (value is bool) return value ? 'Yes' : 'No';
  final text = value.toString().replaceAll('_', ' ').trim();
  return text.isEmpty ? 'Not assessed' : text;
}

String humanizeProfileKey(Object? key) {
  final text = (key ?? '').toString();
  if (text.isEmpty) return '';
  final spaced = text
      .replaceAll('_', ' ')
      .replaceAllMapped(RegExp(r'([a-z])([A-Z])'), (m) => '${m[1]} ${m[2]}');
  return spaced[0].toUpperCase() + spaced.substring(1);
}
