import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/discover/data/unified_catalogue_client.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/catalogue/unified_catalogue_detail_screen.dart';
import 'package:fansivibe/features/profile/data/saved_looks_client.dart';
import 'package:fansivibe/features/wardrobe/domain/wardrobe_styling_context.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';

/// Maps every Discover [Category] to its unified catalogue `primary_category`
/// query value so all domains render without per-entry code (VC-05B).
String unifiedCatalogueCategoryFor(Category category) {
  switch (category) {
    case Category.clothing:
      return 'Clothing';
    case Category.footwear:
      return 'Footwear';
    case Category.accessories:
      return 'Accessories';
    case Category.hair:
      return 'Hairstyles';
    case Category.beard:
    case Category.grooming:
      return 'Beard and grooming';
    case Category.outfits:
    case Category.fullLooks:
      return 'Complete outfits';
  }
}

/// Reusable Discover 2.0 card section backed by `GET /v1/catalogue`.
class UnifiedCatalogueCardSection extends StatefulWidget {
  const UnifiedCatalogueCardSection({
    super.key,
    required this.category,
    this.client,
    this.savedLooksClient,
    this.excludeIds = const <String>{},
  });

  final Category category;
  final UnifiedCatalogueClient? client;
  final SavedLooksClient? savedLooksClient;
  final Set<String> excludeIds;

  @override
  State<UnifiedCatalogueCardSection> createState() =>
      _UnifiedCatalogueCardSectionState();
}

class _UnifiedCatalogueCardSectionState
    extends State<UnifiedCatalogueCardSection> {
  UnifiedCatalogueClient? _ownedClient;
  SavedLooksClient? _ownedSavedClient;
  UnifiedCatalogueResult<List<UnifiedCatalogueEntry>>? _result;
  bool _loading = true;

  UnifiedCatalogueClient get _client => widget.client ?? _ownedClient!;
  SavedLooksClient get _savedClient =>
      widget.savedLooksClient ?? _ownedSavedClient!;

  @override
  void initState() {
    super.initState();
    if (widget.client == null) _ownedClient = UnifiedCatalogueClient();
    if (widget.savedLooksClient == null) _ownedSavedClient = SavedLooksClient();
    _load();
  }

  String _sourceContextFor(UnifiedCatalogueEntry entry) {
    if (entry.primaryCategory == 'Hairstyles') return 'hairstyle';
    if (entry.primaryCategory == 'Beard and grooming') return 'grooming';
    return 'outfit';
  }

  Future<void> _askStylist(
    BuildContext context,
    UnifiedCatalogueEntry entry,
    String question,
  ) async {
    context.pushNamed(
      RouteNames.assistant,
      extra: {
        'initialQuery': question,
        'catalogueReferenceCode': entry.collectionCode,
      },
    );
  }

  Future<void> _saveEntry(UnifiedCatalogueEntry entry) async {
    final saved = await _savedClient.saveVisualCatalogueItem(
      assetId: 'catalogue:${entry.collectionCode}',
      title: entry.title,
      sourceContext: _sourceContextFor(entry),
      snapshot: <String, dynamic>{
        'catalogue_id': entry.id,
        'collection_code': entry.collectionCode,
        'content_family': entry.contentFamily,
        'primary_category': entry.primaryCategory,
        'primary_subcategory': entry.primarySubcategory,
        'title': entry.title,
        'short_description': entry.shortDescription,
      },
      idempotencyKey: 'catalogue-save-${entry.collectionCode}',
    );
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          saved != null ? 'Saved ${entry.title}' : 'Sign in to save items',
        ),
      ),
    );
  }

  @override
  void didUpdateWidget(covariant UnifiedCatalogueCardSection oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.category != widget.category) _load();
  }

  @override
  void dispose() {
    _ownedClient?.dispose();
    _ownedSavedClient?.dispose();
    super.dispose();
  }

  Future<void> _load({bool forceRefresh = false}) async {
    setState(() => _loading = true);
    final res = await _client.listEntries(
      category: unifiedCatalogueCategoryFor(widget.category),
      forceRefresh: forceRefresh,
    );
    if (!mounted) return;
    setState(() {
      _result = res;
      _loading = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Padding(
        padding: EdgeInsets.all(16),
        child: Center(child: CircularProgressIndicator()),
      );
    }
    final res = _result;
    if (res == null || !res.isSuccess) {
      return Padding(
        padding: const EdgeInsets.all(16),
        child: SizedBox(
          width: double.infinity,
          child: Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            runSpacing: 4,
            children: [
              const Text('Could not load catalogue.'),
              TextButton(
                onPressed: () => _load(forceRefresh: true),
                child: const Text('Retry'),
              ),
            ],
          ),
        ),
      );
    }
    final items = res.data!
        .where((e) => !widget.excludeIds.contains(e.collectionCode))
        .toList(growable: false);
    if (items.isEmpty) return const SizedBox.shrink();

    final theme = Theme.of(context);
    final textScale = MediaQuery.textScalerOf(context).scale(1.0).clamp(1.0, 2.5);
    final cardAspectRatio = textScale <= 1.0
        ? 0.72
        : (0.72 / (0.65 + 0.35 * textScale));
    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: items.length,
      gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 2,
        crossAxisSpacing: 10,
        mainAxisSpacing: 10,
        childAspectRatio: cardAspectRatio,
      ),
      itemBuilder: (context, idx) {
        final entry = items[idx];
        final thumb = entry.primaryMedia?.thumbnailUrl ?? entry.primaryMedia?.url;
        return InkWell(
          borderRadius: FansivibeRadius.smdBorder,
          onTap: () => Navigator.of(context).push(
            MaterialPageRoute<void>(
              builder: (detailContext) => UnifiedCatalogueDetailScreen(
                entry: entry,
                client: _client,
                onSave: () => _saveEntry(entry),
                onAskStylist: (prompt) =>
                    _askStylist(detailContext, entry, prompt),
                onRecreateLook: () => detailContext.pushNamed(
                  RouteNames.wardrobe,
                  extra: WardrobeStylingContext(
                    referenceId: 'catalogue:${entry.collectionCode}',
                    referenceSource: 'discovery',
                    returnDestination: RouteNames.discover,
                  ).toRouteExtra(),
                ),
                onOpenOffer: (offer) async {
                  final rawUrl = offer.productUrl?.trim();
                  final uri = rawUrl == null ? null : Uri.tryParse(rawUrl);
                  if (uri == null || uri.scheme != 'https') {
                    if (!detailContext.mounted) return;
                    ScaffoldMessenger.of(detailContext).showSnackBar(
                      const SnackBar(
                        content: Text('No verified HTTPS link is available.'),
                      ),
                    );
                    return;
                  }
                  await Clipboard.setData(ClipboardData(text: rawUrl!));
                  if (!detailContext.mounted) return;
                  ScaffoldMessenger.of(detailContext).showSnackBar(
                    SnackBar(
                      content: Text(
                        'Copied verified link for ${offer.retailerName ?? 'retailer'}',
                      ),
                    ),
                  );
                },
              ),
            ),
          ),
          child: Card(
            margin: EdgeInsets.zero,
            shape: RoundedRectangleBorder(borderRadius: FansivibeRadius.smdBorder),
            clipBehavior: Clip.antiAlias,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                AspectRatio(
                  aspectRatio: 1.05,
                  child: thumb != null && thumb.isNotEmpty
                      ? Image.network(
                          _client.resolveMediaUrl(thumb),
                          fit: BoxFit.cover,
                          errorBuilder: (_, __, ___) =>
                              const Center(child: Icon(Icons.broken_image_outlined)),
                        )
                      : const Center(child: Icon(Icons.style_outlined)),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(10, 8, 10, 10),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        entry.title,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: theme.textTheme.titleSmall,
                      ),
                      const SizedBox(height: 2),
                      Text(
                        entry.primarySubcategory,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: theme.textTheme.labelSmall,
                      ),
                      const SizedBox(height: 2),
                      Text(
                        entry.shortDescription,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: theme.textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}
