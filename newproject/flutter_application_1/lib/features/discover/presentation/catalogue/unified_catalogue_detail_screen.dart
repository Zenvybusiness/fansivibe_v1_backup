import 'package:flutter/material.dart';

import 'package:fansivibe/features/discover/data/unified_catalogue_client.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// Shared data-driven detail screen rendering all 14 VC-02G templates without
/// per-product or per-reference source code.
class UnifiedCatalogueDetailScreen extends StatefulWidget {
  const UnifiedCatalogueDetailScreen({
    super.key,
    required this.entry,
    required this.client,
    this.onSave,
    this.onAskStylist,
    this.onRecreateLook,
    this.onOpenOffer,
  });

  final UnifiedCatalogueEntry entry;
  final UnifiedCatalogueClient client;
  final VoidCallback? onSave;
  final ValueChanged<String>? onAskStylist;
  final VoidCallback? onRecreateLook;
  final ValueChanged<UnifiedOffer>? onOpenOffer;

  @override
  State<UnifiedCatalogueDetailScreen> createState() =>
      _UnifiedCatalogueDetailScreenState();
}

class _UnifiedCatalogueDetailScreenState
    extends State<UnifiedCatalogueDetailScreen> {
  String? _selectedVariantId;
  Map<String, dynamic>? _wardrobeMatch;
  bool _loadingWardrobeMatch = false;

  @override
  void initState() {
    super.initState();
    AuthSession.authVersion.addListener(_onAuthChanged);
    _loadWardrobeMatch();
  }

  @override
  void didUpdateWidget(covariant UnifiedCatalogueDetailScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.entry.collectionCode != widget.entry.collectionCode ||
        oldWidget.entry.contentFamily != widget.entry.contentFamily) {
      _loadWardrobeMatch();
    }
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAuthChanged);
    super.dispose();
  }

  void _onAuthChanged() {
    if (!mounted) return;
    setState(() {
      _wardrobeMatch = null;
      _loadingWardrobeMatch = false;
    });
    _loadWardrobeMatch();
  }

  Future<void> _loadWardrobeMatch() async {
    if (widget.entry.contentFamily != 'C' || !AuthSession.isAuthenticated) {
      if (mounted && (_wardrobeMatch != null || _loadingWardrobeMatch)) {
        setState(() {
          _wardrobeMatch = null;
          _loadingWardrobeMatch = false;
        });
      }
      return;
    }
    final epoch = AuthSession.authVersion.value;
    final code = widget.entry.collectionCode;
    setState(() => _loadingWardrobeMatch = true);
    final match = await widget.client.getWardrobeMatch(code);
    if (!mounted ||
        epoch != AuthSession.authVersion.value ||
        code != widget.entry.collectionCode) {
      return;
    }
    setState(() {
      _wardrobeMatch = match;
      _loadingWardrobeMatch = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    final entry = widget.entry;
    final client = widget.client;
    final onSave = widget.onSave;
    final onAskStylist = widget.onAskStylist;
    final onRecreateLook = widget.onRecreateLook;
    final onOpenOffer = widget.onOpenOffer;
    final activeMedia = entry.mediaForVariant(_selectedVariantId);
    final activeOffers = _selectedVariantId == null
        ? entry.offers
        : entry.offers
              .where(
                (o) => o.variantId == null || o.variantId == _selectedVariantId,
              )
              .toList(growable: false);
    final theme = Theme.of(context);
    final ext = entry.extensionPayload;
    final template = entry.templateKind;
    final swatches = (ext['app_palette_hex_swatches'] is List)
        ? (ext['app_palette_hex_swatches'] as List)
              .map((e) => e.toString())
              .toList()
        : const <String>[];
    final instructions = (ext['app_barber_instructions'] is List)
        ? (ext['app_barber_instructions'] as List)
              .map((e) => e.toString())
              .toList()
        : const <String>[];
    final steps = (ext['edu_steps'] is List)
        ? (ext['edu_steps'] as List).map((e) => e.toString()).toList()
        : const <String>[];
    final doList = (ext['edu_do_list'] is List)
        ? (ext['edu_do_list'] as List).map((e) => e.toString()).toList()
        : const <String>[];
    final dontList = (ext['edu_dont_list'] is List)
        ? (ext['edu_dont_list'] as List).map((e) => e.toString()).toList()
        : const <String>[];

    return Scaffold(
      appBar: AppBar(
        title: Text(entry.primarySubcategory),
        actions: [
          if (onSave != null)
            IconButton(
              icon: const Icon(Icons.bookmark_border),
              onPressed: onSave,
              tooltip: 'Save',
            ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (activeMedia.isNotEmpty)
            _Gallery(media: activeMedia, client: client),
          const SizedBox(height: 16),
          Text(entry.title, style: theme.textTheme.headlineSmall),
          if (entry.subtitle != null && entry.subtitle!.isNotEmpty) ...[
            const SizedBox(height: 4),
            Text(entry.subtitle!, style: theme.textTheme.labelLarge),
          ],
          const SizedBox(height: 8),
          Text(entry.shortDescription, style: theme.textTheme.bodyMedium),

          // Color swatches (Template 10)
          if (swatches.isNotEmpty) ...[
            const SizedBox(height: 16),
            Text('Color Palette Swatches', style: theme.textTheme.titleMedium),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: swatches.map((hex) => _ColorChip(hex: hex)).toList(),
            ),
          ],

          // Variants (Templates 01-03, 06) — interactive selection filters gallery & offers
          if (entry.variants.isNotEmpty) ...[
            const SizedBox(height: 16),
            Text('Available Variants', style: theme.textTheme.titleMedium),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: entry.variants.map((v) {
                final selected = _selectedVariantId == v.id;
                return ChoiceChip(
                  label: Text('${v.size ?? ''} ${v.color ?? ''}'.trim()),
                  selected: selected,
                  onSelected: (_) {
                    setState(() {
                      _selectedVariantId = selected ? null : v.id;
                    });
                  },
                );
              }).toList(),
            ),
          ],

          // Retailer offers (D4 freshness preserved)
          if (activeOffers.isNotEmpty) ...[
            const SizedBox(height: 16),
            Text(
              'Verified Retailer Offers',
              style: theme.textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            ...activeOffers.map(
              (o) => Card(
                child: ListTile(
                  title: Text(o.retailerName ?? 'Retailer'),
                  subtitle: Text(
                    o.freshnessWarning ??
                        'Last verified price (not live stock)',
                  ),
                  trailing: o.price != null
                      ? Text('${o.currency} ${o.price!.toStringAsFixed(0)}')
                      : const Text('Unverified'),
                  onTap: onOpenOffer != null ? () => onOpenOffer(o) : null,
                ),
              ),
            ),
          ],

          // Complete-look components (Templates 08-09)
          if (entry.lookComponents.isNotEmpty) ...[
            const SizedBox(height: 16),
            Text('Look Components', style: theme.textTheme.titleMedium),
            const SizedBox(height: 8),
            ...entry.lookComponents.map(
              (c) => ListTile(
                dense: true,
                leading: Icon(
                  c.isRequired
                      ? Icons.check_circle_outline
                      : Icons.circle_outlined,
                ),
                title: Text(c.componentTitle ?? c.slotName),
                subtitle: Text(c.slotName),
              ),
            ),
          ],

          // Owner-scoped wardrobe match for Family C complete looks
          if (entry.contentFamily == 'C' && _loadingWardrobeMatch) ...[
            const SizedBox(height: 12),
            const LinearProgressIndicator(),
          ] else if (entry.contentFamily == 'C' && _wardrobeMatch != null) ...[
            const SizedBox(height: 12),
            _WardrobeMatchSection(match: _wardrobeMatch!),
          ],

          // Barber / trimming instructions (Templates 04, 05, 09)
          if (instructions.isNotEmpty) ...[
            const SizedBox(height: 16),
            Text('Reviewed Instructions', style: theme.textTheme.titleMedium),
            const SizedBox(height: 8),
            ...instructions.map(
              (line) => Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Text('• $line'),
              ),
            ),
          ],

          // Educational steps & Do/Avoid (Templates 07, 12, 13)
          if (steps.isNotEmpty) ...[
            const SizedBox(height: 16),
            Text('Steps', style: theme.textTheme.titleMedium),
            const SizedBox(height: 8),
            ...steps.asMap().entries.map(
              (e) => Text('${e.key + 1}. ${e.value}'),
            ),
          ],
          if (doList.isNotEmpty || dontList.isNotEmpty) ...[
            const SizedBox(height: 12),
            if (doList.isNotEmpty) Text('Do: ${doList.join(" · ")}'),
            if (dontList.isNotEmpty) Text('Avoid: ${dontList.join(" · ")}'),
          ],

          // Trend honesty guard (Template 14)
          if (template == 'trend_observation') ...[
            const SizedBox(height: 16),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: theme.colorScheme.surfaceContainerHighest,
                borderRadius: BorderRadius.circular(10),
              ),
              child: const Text(
                'Editorial observation only — not verified market demand.',
              ),
            ),
          ],

          // POL-14 & limitations footer
          const SizedBox(height: 20),
          Text(
            'General reference only. Physical fit and individual results are never guaranteed.',
            style: theme.textTheme.bodySmall,
          ),

          const SizedBox(height: 20),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              if (onAskStylist != null)
                FilledButton.icon(
                  onPressed: () =>
                      onAskStylist('Tell me how to style ${entry.title}.'),
                  icon: const Icon(Icons.auto_awesome),
                  label: const Text('Ask AI Stylist'),
                ),
              if (template == 'complete_outfit' && onRecreateLook != null)
                OutlinedButton.icon(
                  onPressed: onRecreateLook,
                  icon: const Icon(Icons.checkroom),
                  label: const Text('Recreate Look'),
                ),
              if (onSave != null)
                OutlinedButton.icon(
                  onPressed: onSave,
                  icon: const Icon(Icons.bookmark_add_outlined),
                  label: const Text('Save'),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _Gallery extends StatefulWidget {
  const _Gallery({required this.media, required this.client});
  final List<UnifiedMediaAsset> media;
  final UnifiedCatalogueClient client;

  @override
  State<_Gallery> createState() => _GalleryState();
}

class _GalleryState extends State<_Gallery> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final activeIndex = widget.media.isEmpty
        ? 0
        : _index.clamp(0, widget.media.length - 1).toInt();
    return Column(
      children: [
        SizedBox(
          height: 260,
          child: PageView.builder(
            itemCount: widget.media.length,
            onPageChanged: (index) => setState(() => _index = index),
            itemBuilder: (context, index) {
              final item = widget.media[index];
              final rawUrl = item.url ?? item.thumbnailUrl;
              if (rawUrl == null || rawUrl.isEmpty) {
                return const Center(
                  child: Icon(Icons.image_not_supported_outlined),
                );
              }
              return ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: Image.network(
                  widget.client.resolveMediaUrl(rawUrl),
                  fit: BoxFit.cover,
                  errorBuilder: (_, __, ___) =>
                      const Center(child: Icon(Icons.broken_image_outlined)),
                ),
              );
            },
          ),
        ),
        if (widget.media.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(top: 8),
            child: Text(
              '${widget.media[activeIndex].viewRole ?? 'Image'} · ${activeIndex + 1}/${widget.media.length}',
              semanticsLabel:
                  'Gallery image ${activeIndex + 1} of ${widget.media.length}, ${widget.media[activeIndex].viewRole ?? 'view'}',
            ),
          ),
      ],
    );
  }
}

class _WardrobeMatchSection extends StatelessWidget {
  const _WardrobeMatchSection({required this.match});
  final Map<String, dynamic> match;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final ownedCount = match['owned_count'] as int? ?? 0;
    final missingCount = match['missing_count'] as int? ?? 0;
    final rawSlots = match['slots'];
    final slots = rawSlots is List
        ? rawSlots.whereType<Map<String, dynamic>>().toList(growable: false)
        : const <Map<String, dynamic>>[];

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Wardrobe Match ($ownedCount owned · $missingCount missing)',
              style: theme.textTheme.titleSmall,
            ),
            if (slots.isNotEmpty) ...[
              const SizedBox(height: 8),
              ...slots.map((slot) {
                final owned = slot['status'] == 'owned';
                final matched = slot['matched_wardrobe_item'];
                final matchedName = matched is Map<String, dynamic>
                    ? matched['name'] as String?
                    : null;
                return Padding(
                  padding: const EdgeInsets.only(bottom: 4),
                  child: Text(
                    owned
                        ? '• ${slot['slot_name']}: ${matchedName ?? 'In your wardrobe'}'
                        : '• ${slot['slot_name']}: Not in wardrobe',
                    style: theme.textTheme.bodySmall,
                  ),
                );
              }),
            ],
          ],
        ),
      ),
    );
  }
}

class _ColorChip extends StatelessWidget {
  const _ColorChip({required this.hex});
  final String hex;

  Color _parseColor(String raw) {
    final clean = raw.replaceAll('#', '');
    if (clean.length == 6) {
      return Color(int.parse('FF$clean', radix: 16));
    }
    return Colors.grey;
  }

  @override
  Widget build(BuildContext context) {
    return Chip(
      avatar: CircleAvatar(backgroundColor: _parseColor(hex)),
      label: Text(hex),
    );
  }
}
