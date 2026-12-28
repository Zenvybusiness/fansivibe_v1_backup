import 'package:flutter/material.dart';

import 'package:fansivibe/features/discover/data/visual_catalogue_client.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_visuals.dart';
import 'package:fansivibe/features/profile/data/saved_looks_client.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';

/// Maps a Discover [Category] to the backend visual-catalogue slug when enabled.
///
/// Only `hair`, `accessories`, and `footwear` are enabled for staging/dev.
/// `beard`, `grooming`, `clothing`, `outfits`, and `fullLooks` return `null`.
String? visualCatalogueSlugFor(Category? category) {
  switch (category) {
    case Category.hair:
      return 'hair';
    case Category.accessories:
      return 'accessories';
    case Category.footwear:
      return 'footwear';
    case Category.beard:
    case Category.grooming:
    case Category.clothing:
    case Category.outfits:
    case Category.fullLooks:
    case null:
      return null;
  }
}

/// Feature-flagged section that displays approved, published visuals from
/// `GET /v1/visual-catalogue?category=...` using backend signed R2 URLs.
///
/// Matches the approved Discover 2.0 `_CategoryReferenceCard` design tokens:
/// `FansivibeRadius.smdBorder` (12px), `AspectRatio(1.05)`, `gap = 10.0`,
/// `EdgeInsets.fromLTRB(10, 8, 10, 10)`, `titleSmall` / `labelSmall` /
/// `bodySmall` hierarchy, and top-right filled-tonal bookmark toggle.
class VisualCatalogueSection extends StatefulWidget {
  const VisualCatalogueSection({
    super.key,
    required this.category,
    this.client,
    this.savedLooksClient,
  });

  final Category category;
  final VisualCatalogueClient? client;
  final SavedLooksClient? savedLooksClient;

  @override
  State<VisualCatalogueSection> createState() => _VisualCatalogueSectionState();
}

class _VisualCatalogueSectionState extends State<VisualCatalogueSection> {
  static const double _gridGap = 10.0;
  static const String _visualLookPrefix = 'visual:';

  VisualCatalogueClient? _ownedClient;
  SavedLooksClient? _ownedSavedClient;
  VisualCatalogueResult? _result;
  bool _loading = true;
  final Map<String, String> _savedIdsByAssetId = <String, String>{};
  final Set<String> _savingAssetIds = <String>{};

  VisualCatalogueClient get _client => widget.client ?? _ownedClient!;
  SavedLooksClient get _savedClient =>
      widget.savedLooksClient ?? _ownedSavedClient!;

  @override
  void initState() {
    super.initState();
    if (widget.client == null) {
      _ownedClient = VisualCatalogueClient();
    }
    if (widget.savedLooksClient == null) {
      _ownedSavedClient = SavedLooksClient();
    }
    AuthSession.authVersion.addListener(_onAuthChanged);
    _fetch();
    _loadSavedVisuals();
  }

  @override
  void didUpdateWidget(covariant VisualCatalogueSection oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.category != widget.category ||
        oldWidget.client != widget.client) {
      _fetch();
    }
    if (oldWidget.savedLooksClient != widget.savedLooksClient) {
      _loadSavedVisuals();
    }
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAuthChanged);
    _ownedClient?.dispose();
    _ownedSavedClient?.dispose();
    super.dispose();
  }

  void _onAuthChanged() {
    if (!mounted) return;
    setState(() {
      _savedIdsByAssetId.clear();
      _savingAssetIds.clear();
    });
    _loadSavedVisuals();
  }

  Future<void> _loadSavedVisuals() async {
    if (!AuthSession.isAuthenticated) return;
    final epoch = AuthSession.authVersion.value;
    final page = await _savedClient.listSavedLooks(
      page: 1,
      pageSize: 100,
      includeItems: false,
    );
    if (!mounted || epoch != AuthSession.authVersion.value || page == null) {
      return;
    }
    final next = <String, String>{};
    for (final item in page.items) {
      final lookId = item.lookId;
      if (lookId != null && lookId.startsWith(_visualLookPrefix)) {
        next[lookId.substring(_visualLookPrefix.length)] = item.id;
      } else if (item.snapshot['kind'] == 'visual_catalogue' &&
          item.snapshot['visualAssetId'] is String) {
        next[item.snapshot['visualAssetId'] as String] = item.id;
      }
    }
    setState(() {
      _savedIdsByAssetId
        ..clear()
        ..addAll(next);
    });
  }

  Future<void> _fetch() async {
    final slug = visualCatalogueSlugFor(widget.category);
    if (slug == null) {
      if (mounted) {
        setState(() {
          _loading = false;
          _result = null;
        });
      }
      return;
    }

    setState(() => _loading = true);
    final result = await _client.getVisualCatalogue(category: slug);
    if (!mounted) return;
    setState(() {
      _loading = false;
      _result = result;
    });
  }

  void _showMessage(String message) {
    final messenger = ScaffoldMessenger.maybeOf(context);
    messenger?.showSnackBar(SnackBar(content: Text(message)));
  }

  Future<bool> _toggleSaved(VisualCatalogueRecord record) async {
    if (_savingAssetIds.contains(record.assetId)) return false;
    if (!AuthSession.isAuthenticated) {
      _showMessage('Sign in to save visuals.');
      return false;
    }

    final epoch = AuthSession.authVersion.value;
    final existingSavedId = _savedIdsByAssetId[record.assetId];
    setState(() => _savingAssetIds.add(record.assetId));

    try {
      if (existingSavedId != null) {
        final outcome = await _savedClient.deleteSavedLook(id: existingSavedId);
        if (!mounted || epoch != AuthSession.authVersion.value) return false;
        if (outcome == SavedLookDeleteOutcome.deleted ||
            outcome == SavedLookDeleteOutcome.alreadyGone) {
          setState(() => _savedIdsByAssetId.remove(record.assetId));
          return true;
        }
        _showMessage('Could not remove saved visual. Please try again.');
        return false;
      }

      final slug = visualCatalogueSlugFor(widget.category) ?? 'hair';
      final saved = await _savedClient.saveVisualCatalogueItem(
        assetId: record.assetId,
        title: record.title,
        sourceContext: widget.category == Category.hair
            ? 'hairstyle'
            : 'grooming',
        idempotencyKey: 'visual-save:${record.assetId}',
        snapshot: {
          'kind': 'visual_catalogue',
          'visualAssetId': record.assetId,
          'provider': record.provenance.provider,
          'category': slug,
          'categories': record.categories,
          'creator': record.creator,
          'sourcePageUrl': record.provenance.sourcePageUrl,
          'licenseLabel': record.provenance.licenseLabel,
          'licenseSourceUrl': record.provenance.licenseSourceUrl,
          'attributionText': record.provenance.attributionText,
          'rightsStatus': record.provenance.rightsStatus,
          'contentType': record.contentType,
        },
      );
      if (!mounted || epoch != AuthSession.authVersion.value) return false;
      if (saved != null && saved.id.isNotEmpty) {
        setState(() => _savedIdsByAssetId[record.assetId] = saved.id);
        return true;
      }
      _showMessage('Could not save visual. Please try again.');
      return false;
    } finally {
      if (mounted && epoch == AuthSession.authVersion.value) {
        setState(() => _savingAssetIds.remove(record.assetId));
      }
    }
  }

  void _openDetail(BuildContext context, VisualCatalogueRecord record) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (_) => _VisualCatalogueDetailSheet(
        record: record,
        category: widget.category,
        saved: _savedIdsByAssetId.containsKey(record.assetId),
        onToggleSave: () => _toggleSaved(record),
      ),
    );
  }

  double _cardWidth(double maxWidth) {
    final columns = maxWidth > 650 ? 3 : 2;
    final computed = (maxWidth - (columns - 1) * _gridGap) / columns;
    return computed.clamp(136.0, 240.0);
  }

  @override
  Widget build(BuildContext context) {
    final slug = visualCatalogueSlugFor(widget.category);
    if (slug == null) return const SizedBox.shrink();

    final theme = Theme.of(context);
    final label = widget.category.label;

    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: LayoutBuilder(
        builder: (context, constraints) {
          final cardWidth = _cardWidth(constraints.maxWidth);
          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      'Published $label visuals',
                      style: theme.textTheme.titleLarge,
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 3,
                    ),
                    decoration: BoxDecoration(
                      color: theme.colorScheme.surfaceContainerHigh,
                      borderRadius: FansivibeRadius.fullBorder,
                    ),
                    child: Text(
                      'Live API',
                      style: theme.textTheme.labelSmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              if (_loading)
                _LoadingSkeletonRow(cardWidth: cardWidth, gap: _gridGap)
              else if (_result == null || !_result!.isSuccess)
                _StatusBox(
                  message:
                      'Could not load published ${label.toLowerCase()} visuals.',
                  actionLabel: 'Retry',
                  onAction: _fetch,
                )
              else if (_result!.page!.records.isEmpty)
                _StatusBox(
                  message:
                      'No published ${label.toLowerCase()} visuals yet.',
                )
              else
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: IntrinsicHeight(
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        for (final (index, record)
                            in _result!.page!.records.indexed) ...[
                          if (index > 0) const SizedBox(width: _gridGap),
                          SizedBox(
                            width: cardWidth,
                            child: _VisualCatalogueCard(
                              record: record,
                              category: widget.category,
                              saved: _savedIdsByAssetId.containsKey(
                                record.assetId,
                              ),
                              saving: _savingAssetIds.contains(record.assetId),
                              onToggleSave: () => _toggleSaved(record),
                              onTap: () => _openDetail(context, record),
                            ),
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
            ],
          );
        },
      ),
    );
  }
}

class _LoadingSkeletonRow extends StatelessWidget {
  const _LoadingSkeletonRow({required this.cardWidth, required this.gap});

  final double cardWidth;
  final double gap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const LinearProgressIndicator(
          semanticsLabel: 'Loading published visuals',
        ),
        const SizedBox(height: 10),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: [
              for (var i = 0; i < 2; i++) ...[
                if (i > 0) SizedBox(width: gap),
                SizedBox(
                  width: cardWidth,
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      color: theme.colorScheme.surfaceContainerHigh,
                      borderRadius: FansivibeRadius.smdBorder,
                    ),
                    child: const AspectRatio(aspectRatio: 0.76),
                  ),
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }
}

class _StatusBox extends StatelessWidget {
  const _StatusBox({
    required this.message,
    this.actionLabel,
    this.onAction,
  });

  final String message;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(12, 10, 12, 10),
      decoration: BoxDecoration(
        color: theme.colorScheme.surfaceContainerLow,
        borderRadius: FansivibeRadius.smdBorder,
      ),
      child: Row(
        children: [
          Expanded(
            child: Text(
              message,
              style: theme.textTheme.bodySmall?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
            ),
          ),
          if (actionLabel != null && onAction != null)
            TextButton(onPressed: onAction, child: Text(actionLabel!)),
        ],
      ),
    );
  }
}

class _VisualCatalogueCard extends StatelessWidget {
  const _VisualCatalogueCard({
    required this.record,
    required this.category,
    required this.saved,
    required this.saving,
    required this.onToggleSave,
    required this.onTap,
  });

  final VisualCatalogueRecord record;
  final Category category;
  final bool saved;
  final bool saving;
  final VoidCallback onToggleSave;
  final VoidCallback onTap;

  String get _metadataLine {
    final catText = record.categories
        .map(
          (c) => c.isEmpty ? c : '${c[0].toUpperCase()}${c.substring(1)}',
        )
        .join(' · ');
    final creator = record.creator.trim();
    if (catText.isNotEmpty && creator.isNotEmpty) return '$catText · $creator';
    return catText.isNotEmpty ? catText : creator;
  }

  String get _attributionLine {
    if (record.provenance.attributionText.isNotEmpty) {
      return record.provenance.attributionText;
    }
    return record.provenance.licenseLabel;
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Material(
      color: theme.colorScheme.surfaceContainerLow,
      clipBehavior: Clip.antiAlias,
      borderRadius: FansivibeRadius.smdBorder,
      child: Stack(
        children: [
          InkWell(
            onTap: onTap,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                AspectRatio(
                  aspectRatio: 1.05,
                  child: _SignedCatalogueImage(
                    imageUrl: record.imageUrl,
                    semanticLabel: record.title,
                    category: category,
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(10, 8, 10, 10),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        record.title,
                        style: theme.textTheme.titleSmall,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                      ),
                      if (_metadataLine.isNotEmpty) ...[
                        const SizedBox(height: 3),
                        Text(
                          _metadataLine,
                          style: theme.textTheme.labelSmall,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ],
                      if (_attributionLine.isNotEmpty) ...[
                        const SizedBox(height: 4),
                        Text(
                          _attributionLine,
                          style: theme.textTheme.bodySmall?.copyWith(
                            color: theme.colorScheme.onSurfaceVariant,
                          ),
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ],
                    ],
                  ),
                ),
              ],
            ),
          ),
          Positioned(
            top: 4,
            right: 4,
            child: IconButton.filledTonal(
              tooltip: saved
                  ? 'Unsave ${record.title}'
                  : 'Save ${record.title}',
              isSelected: saved,
              icon: const Icon(Icons.bookmark_outline),
              selectedIcon: const Icon(Icons.bookmark),
              onPressed: saving ? null : onToggleSave,
            ),
          ),
        ],
      ),
    );
  }
}

class _SignedCatalogueImage extends StatelessWidget {
  const _SignedCatalogueImage({
    required this.imageUrl,
    required this.semanticLabel,
    required this.category,
  });

  final String imageUrl;
  final String semanticLabel;
  final Category category;

  Widget _fallback(BuildContext context) => ColoredBox(
    color: Theme.of(context).colorScheme.surfaceContainerHigh,
    child: Center(
      child: Padding(
        padding: const EdgeInsets.all(6),
        child: FittedBox(
          fit: BoxFit.scaleDown,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                categoryIcon(category),
                size: 29,
                color: Theme.of(context).colorScheme.primary,
              ),
              const Padding(
                padding: EdgeInsets.only(top: 6),
                child: Text('Image unavailable', textAlign: TextAlign.center),
              ),
            ],
          ),
        ),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => Image.network(
    imageUrl,
    fit: BoxFit.cover,
    alignment: Alignment.topCenter,
    semanticLabel: semanticLabel,
    errorBuilder: (context, _, _) => _fallback(context),
  );
}

class _VisualCatalogueDetailSheet extends StatefulWidget {
  const _VisualCatalogueDetailSheet({
    required this.record,
    required this.category,
    required this.saved,
    required this.onToggleSave,
  });

  final VisualCatalogueRecord record;
  final Category category;
  final bool saved;
  final Future<bool> Function() onToggleSave;

  @override
  State<_VisualCatalogueDetailSheet> createState() =>
      _VisualCatalogueDetailSheetState();
}

class _VisualCatalogueDetailSheetState
    extends State<_VisualCatalogueDetailSheet> {
  late bool _saved = widget.saved;
  bool _saving = false;

  Future<void> _toggle() async {
    if (_saving) return;
    setState(() => _saving = true);
    final ok = await widget.onToggleSave();
    if (!mounted) return;
    setState(() {
      _saving = false;
      if (ok) _saved = !_saved;
    });
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final rec = widget.record;
    return SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            ClipRRect(
              borderRadius: FansivibeRadius.baseBorder,
              child: AspectRatio(
                aspectRatio: 1.05,
                child: _SignedCatalogueImage(
                  imageUrl: rec.imageUrl,
                  semanticLabel: rec.title,
                  category: widget.category,
                ),
              ),
            ),
            const SizedBox(height: 14),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Text(rec.title, style: theme.textTheme.titleLarge),
                ),
                IconButton.filledTonal(
                  tooltip: _saved ? 'Unsave ${rec.title}' : 'Save ${rec.title}',
                  isSelected: _saved,
                  icon: const Icon(Icons.bookmark_outline),
                  selectedIcon: const Icon(Icons.bookmark),
                  onPressed: _saving ? null : _toggle,
                ),
              ],
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: [
                for (final cat in rec.categories)
                  Chip(
                    label: Text(
                      cat.isEmpty
                          ? cat
                          : '${cat[0].toUpperCase()}${cat.substring(1)}',
                    ),
                    visualDensity: VisualDensity.compact,
                  ),
              ],
            ),
            const SizedBox(height: 10),
            if (rec.provenance.attributionText.isNotEmpty)
              Text(
                rec.provenance.attributionText,
                style: theme.textTheme.bodyMedium,
              ),
            if (rec.provenance.licenseLabel.isNotEmpty) ...[
              const SizedBox(height: 4),
              Text(
                rec.provenance.licenseLabel,
                style: theme.textTheme.bodySmall?.copyWith(
                  color: theme.colorScheme.onSurfaceVariant,
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
