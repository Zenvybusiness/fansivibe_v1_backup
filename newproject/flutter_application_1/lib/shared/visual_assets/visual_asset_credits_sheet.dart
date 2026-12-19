import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/visual_assets/visual_asset_credits.dart';

/// Displays asset provenance, CC BY / CC BY-SA attribution, and separate
/// publicity-rights / trademark / commercial-release status for AS08 assets.
Future<void> showVisualAssetCreditsSheet(
  BuildContext context, {
  String? filterAssetPath,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    backgroundColor: Theme.of(context).scaffoldBackgroundColor,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
    ),
    builder: (ctx) =>
        _VisualAssetCreditsSheet(filterAssetPath: filterAssetPath),
  );
}

class _VisualAssetCreditsSheet extends StatefulWidget {
  const _VisualAssetCreditsSheet({this.filterAssetPath});
  final String? filterAssetPath;

  @override
  State<_VisualAssetCreditsSheet> createState() =>
      _VisualAssetCreditsSheetState();
}

class _VisualAssetCreditsSheetState extends State<_VisualAssetCreditsSheet> {
  bool _onlyAttributionRequired = true;

  @override
  void initState() {
    super.initState();
    if (widget.filterAssetPath != null) {
      _onlyAttributionRequired = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final cardBg = isLight
        ? FansivibeColors.surfaceContainerLowest
        : theme.colorScheme.surfaceContainer;

    final items = widget.filterAssetPath != null
        ? VisualAssetCreditsRegistry.entries
              .where((e) => e.assetPath == widget.filterAssetPath)
              .toList(growable: false)
        : (_onlyAttributionRequired
              ? VisualAssetCreditsRegistry.attributionRequired
              : VisualAssetCreditsRegistry.entries);

    return DraggableScrollableSheet(
      expand: false,
      initialChildSize: 0.84,
      minChildSize: 0.5,
      maxChildSize: 0.95,
      builder: (context, scrollController) => Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 12, 12, 8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Center(
                  child: Container(
                    width: 36,
                    height: 4,
                    decoration: BoxDecoration(
                      color: theme.colorScheme.outlineVariant,
                      borderRadius: BorderRadius.circular(99),
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        'Visual Asset Credits & Rights',
                        style: FansivibeTypography.headlineMediumWithFamily
                            .copyWith(color: onSurface, fontSize: 20),
                      ),
                    ),
                    IconButton(
                      icon: const Icon(Icons.close_rounded),
                      tooltip: 'Close',
                      onPressed: () => Navigator.of(context).pop(),
                    ),
                  ],
                ),
                Text(
                  'Attribution satisfies CC BY / CC BY-SA copyright terms, which is tracked separately from model/publicity rights, trademarks, and commercial-release clearance.',
                  style: FansivibeTypography.labelSmall.copyWith(
                    color: secondary,
                    height: 1.4,
                  ),
                ),
                if (widget.filterAssetPath == null) ...[
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      ChoiceChip(
                        key: const Key('credits_filter_attribution'),
                        label: const Text('Attribution required'),
                        selected: _onlyAttributionRequired,
                        onSelected: (_) =>
                            setState(() => _onlyAttributionRequired = true),
                      ),
                      ChoiceChip(
                        key: const Key('credits_filter_all'),
                        label: Text(
                          'All (${VisualAssetCreditsRegistry.entries.length})',
                        ),
                        selected: !_onlyAttributionRequired,
                        onSelected: (_) =>
                            setState(() => _onlyAttributionRequired = false),
                      ),
                    ],
                  ),
                ],
              ],
            ),
          ),
          const Divider(height: 1),
          Expanded(
            child: ListView.separated(
              controller: scrollController,
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
              itemCount: items.length,
              separatorBuilder: (_, _) => const SizedBox(height: 10),
              itemBuilder: (context, index) {
                final credit = items[index];
                return Container(
                  key: Key('asset_credit_${credit.id}'),
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: cardBg,
                    borderRadius: BorderRadius.circular(FansivibeRadius.md),
                    border: Border.all(
                      color: theme.colorScheme.outlineVariant.withValues(
                        alpha: 0.55,
                      ),
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              credit.id,
                              style: FansivibeTypography.titleLargeWithFamily
                                  .copyWith(fontSize: 15, color: onSurface),
                            ),
                          ),
                          const SizedBox(width: 8),
                          _StatusBadge(
                            cleared: credit.isProductionCleared,
                            label: credit.isProductionCleared
                                ? 'Cleared'
                                : 'Not production-cleared',
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      _CreditLine(label: 'Creator', value: credit.creator),
                      _CreditLine(
                        label: 'Original source',
                        value: credit.originalSource,
                      ),
                      _CreditLine(
                        label: 'Exact licence',
                        value: credit.exactLicense,
                      ),
                      _CreditLine(
                        label: 'Required attribution',
                        value: credit.requiredAttribution,
                      ),
                      if (credit.sourceLink.isNotEmpty) ...[
                        const SizedBox(height: 4),
                        Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Expanded(
                              child: SelectableText(
                                'Source link: ${credit.sourceLink}',
                                style: FansivibeTypography.labelSmall.copyWith(
                                  color: theme.colorScheme.primary,
                                  height: 1.35,
                                ),
                              ),
                            ),
                            IconButton(
                              tooltip: 'Copy source link',
                              visualDensity: VisualDensity.compact,
                              icon: const Icon(Icons.copy_rounded, size: 16),
                              onPressed: () {
                                Clipboard.setData(
                                  ClipboardData(text: credit.sourceLink),
                                );
                                ScaffoldMessenger.of(context).showSnackBar(
                                  const SnackBar(
                                    content: Text('Source link copied'),
                                    duration: Duration(seconds: 2),
                                  ),
                                );
                              },
                            ),
                          ],
                        ),
                      ],
                      const SizedBox(height: 6),
                      _CreditLine(
                        label: 'Copyright licence',
                        value: credit.copyrightLicenceStatus,
                      ),
                      _CreditLine(
                        label: 'Attribution compliance',
                        value: credit.attributionCompliance,
                      ),
                      _CreditLine(
                        label: 'Model/publicity rights',
                        value: credit.modelPublicityRightsStatus,
                      ),
                      _CreditLine(
                        label: 'Trademark concerns',
                        value: credit.trademarkConcerns,
                      ),
                      _CreditLine(
                        label: 'Commercial suitability',
                        value: credit.commercialReleaseSuitability,
                      ),
                    ],
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class _StatusBadge extends StatelessWidget {
  const _StatusBadge({required this.cleared, required this.label});
  final bool cleared;
  final String label;

  @override
  Widget build(BuildContext context) {
    final color = cleared ? FansivibeColors.success : FansivibeColors.warning;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.14),
        borderRadius: BorderRadius.circular(FansivibeRadius.xs),
      ),
      child: Text(
        label,
        style: FansivibeTypography.labelSmall.copyWith(
          color: color,
          fontWeight: FontWeight.w600,
          fontSize: 10.5,
        ),
      ),
    );
  }
}

class _CreditLine extends StatelessWidget {
  const _CreditLine({required this.label, required this.value});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 3),
      child: RichText(
        text: TextSpan(
          style: FansivibeTypography.labelSmall.copyWith(
            color: theme.colorScheme.onSurfaceVariant,
            height: 1.35,
          ),
          children: [
            TextSpan(
              text: '$label: ',
              style: TextStyle(
                fontWeight: FontWeight.w600,
                color: theme.colorScheme.onSurface,
              ),
            ),
            TextSpan(text: value),
          ],
        ),
      ),
    );
  }
}
