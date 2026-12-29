import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_feature_adapter.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_first_value_reporter.dart';
import 'package:flutter/material.dart';

import '../../data/discover_2_catalogue.dart';
import '../../data/discover_models.dart';
import '../../data/visual_catalogue_client.dart';
import '../../domain/discover_2_session.dart';
import '../../domain/discover_category_taxonomy.dart';
import 'discover_category_detail_screen.dart';
import 'discover_category_visuals.dart';
import '../catalogue/unified_catalogue_card_section.dart';
import 'visual_catalogue_section.dart';

/// Category-scoped Discover 2.0 experience launched from Explore by Category
/// (D03-R1). Preserves strict category isolation across search, filters,
/// collections, trending, personal relevance, and pagination.
///
/// The content mode (`sourceMode`) is explicitly determined by the originating
/// Discover section (`Trending` or `For You`) — there is no inner mode toggle.
class DiscoverCategoryScreen extends StatefulWidget {
  const DiscoverCategoryScreen({
    super.key,
    required DiscoverCategoryEntryPoint this.entryPoint,
    required this.session,
    this.initialCategory,
    this.onboardingJourneyId,
    this.sourceMode = DiscoveryMode.trending,
    this.personalizationContext,
    this.isGuest,
    this.initialLoadState = DiscoverCategoryLoadState.ready,
    this.visualCatalogueEnabled,
    this.visualCatalogueClient,
  });

  /// All-category Trending Now results feed backed by the F02 prototype catalogue.
  const DiscoverCategoryScreen.trending({
    super.key,
    required this.session,
    this.initialLoadState = DiscoverCategoryLoadState.ready,
    this.visualCatalogueEnabled,
    this.visualCatalogueClient,
  }) : entryPoint = null,
       initialCategory = null,
       onboardingJourneyId = null,
       sourceMode = DiscoveryMode.trending,
       personalizationContext = null,
       isGuest = null;

  final DiscoverCategoryEntryPoint? entryPoint;
  final DiscoverySession session;
  final Category? initialCategory;
  final String? onboardingJourneyId;

  /// Explicit origin mode from Discover (`trending` or `forYou`).
  final DiscoveryMode sourceMode;

  /// Optional real backend personalization context when entering from For You.
  final UserPersonalizationContextSummary? personalizationContext;

  /// Optional guest override for testing; defaults to live auth state.
  final bool? isGuest;

  final DiscoverCategoryLoadState initialLoadState;

  /// Optional feature-flag override for the live visual-catalogue section.
  /// Defaults to [AppConfig.visualCatalogueEnabledForBuild].
  final bool? visualCatalogueEnabled;

  /// Optional client override for testing [VisualCatalogueSection].
  final VisualCatalogueClient? visualCatalogueClient;

  @override
  State<DiscoverCategoryScreen> createState() => _DiscoverCategoryScreenState();
}

class _DiscoverCategoryScreenState extends State<DiscoverCategoryScreen> {
  late final TextEditingController _search;
  final ScrollController _scroll = ScrollController();

  DiscoverySession get session => widget.session;

  bool get _effectiveIsGuest =>
      widget.isGuest ?? (isGuestUser || !AuthSession.isAuthenticated);

  void _syncSession() {
    if (widget.entryPoint case final point?) {
      session.openEntryPoint(
        point,
        sourceMode: widget.sourceMode,
        personalizationContext:
            widget.sourceMode == DiscoveryMode.forYou && !_effectiveIsGuest
            ? widget.personalizationContext
            : null,
        isGuest: _effectiveIsGuest,
      );
      final initialCategory = widget.initialCategory;
      if (initialCategory != null &&
          (initialCategory == widget.entryPoint!.canonicalCategory ||
              widget.entryPoint!.subExperiences.contains(initialCategory))) {
        session.switchSubExperience(initialCategory);
      }
    } else {
      session.openTrending();
    }
  }

  @override
  void initState() {
    super.initState();
    _syncSession();
    if (widget.initialLoadState != DiscoverCategoryLoadState.ready) {
      session.setLoadState(widget.initialLoadState);
    }
    _search = TextEditingController(text: session.query);
  }

  @override
  void didUpdateWidget(covariant DiscoverCategoryScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.entryPoint != widget.entryPoint ||
        oldWidget.sourceMode != widget.sourceMode ||
        oldWidget.personalizationContext != widget.personalizationContext) {
      _syncSession();
      _search.clear();
      if (_scroll.hasClients) _scroll.jumpTo(0);
    }
  }

  @override
  void dispose() {
    _search.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _reload() async {
    session.setLoadState(DiscoverCategoryLoadState.loading);
    await Future<void>.delayed(const Duration(milliseconds: 250));
    if (mounted) {
      session.setLoadState(DiscoverCategoryLoadState.ready);
    }
  }

  void _clear() {
    _search.clear();
    session.clear();
  }

  void _openSaved() {
    Navigator.of(context).push<void>(
      MaterialPageRoute<void>(
        builder: (_) => SavedInspirationScreen(session: session),
      ),
    );
  }

  String get _activeHeading {
    final point = widget.entryPoint;
    if (point == null) {
      return 'Trending Now';
    }
    if (session.scopedCollection != null) {
      return point.label;
    }
    return session.category?.label ?? point.label;
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(_activeHeading),
        actions: [
          IconButton(
            tooltip: 'Saved inspiration',
            onPressed: _openSaved,
            icon: const Icon(Icons.bookmarks_outlined),
          ),
        ],
      ),
      body: SafeArea(
        child: DiscoveryWidth(
          child: ListenableBuilder(
            listenable: session,
            builder: (context, _) => RefreshIndicator(
              onRefresh: _reload,
              child: ListView(
                controller: _scroll,
                physics: const AlwaysScrollableScrollPhysics(),
                padding: const EdgeInsets.fromLTRB(18, 8, 18, 28),
                children: [
                  if (widget.onboardingJourneyId != null &&
                      widget.initialCategory == session.category &&
                      session.loadState == DiscoverCategoryLoadState.ready &&
                      session.visibleResults.any(
                        (entry) =>
                            entry.category == widget.initialCategory &&
                            entry.name.trim().isNotEmpty &&
                            entry.description.trim().isNotEmpty,
                      ))
                    Builder(
                      builder: (context) {
                        WidgetsBinding.instance.addPostFrameCallback((_) {
                          OnboardingFirstValueReporter.reportFromCurrentRoute(
                            context,
                            FirstValueEvidence.exploreUsableContent,
                            journeyId: widget.onboardingJourneyId,
                          );
                        });
                        return const SizedBox.shrink();
                      },
                    ),
                  _headerBlock(theme),
                  if (widget.entryPoint == null) ...[
                    const SizedBox(height: 12),
                    _trendingCategoryStrip(theme),
                  ] else if (widget.entryPoint!.subExperiences.isNotEmpty) ...[
                    const SizedBox(height: 12),
                    _subExperienceSwitcher(theme),
                  ],
                  const SizedBox(height: 12),
                  _searchRow(theme),
                  if (session.scopedCollection == null &&
                      session.category != null) ...[
                    const SizedBox(height: 10),
                    _collectionStrip(),
                  ],
                  if (widget.sourceMode == DiscoveryMode.forYou &&
                      !_effectiveIsGuest &&
                      widget.personalizationContext != null &&
                      widget.personalizationContext!.displayTraits.isNotEmpty)
                    _realContextBanner(theme),
                  const SizedBox(height: 12),
                  if ((widget.visualCatalogueEnabled ??
                          AppConfig.visualCatalogueEnabledForBuild) &&
                      visualCatalogueSlugFor(session.category) != null)
                    VisualCatalogueSection(
                      category: session.category!,
                      client: widget.visualCatalogueClient,
                    ),
                  if (session.category != null)
                    UnifiedCatalogueCardSection(category: session.category!),
                  ..._content(theme),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _headerBlock(ThemeData theme) {
    final point = widget.entryPoint;
    final activeCategory = session.category;
    final ctx = widget.personalizationContext;
    final hasRealContext =
        widget.sourceMode == DiscoveryMode.forYou &&
        !_effectiveIsGuest &&
        ctx != null &&
        ctx.displayTraits.isNotEmpty;
    final isSparse = hasRealContext && ctx.displayTraits.length <= 1;

    final String subtitle;
    if (point == null) {
      subtitle =
          'Editorial baseline \u00b7 Live trending demand signals are not connected yet.';
    } else if (widget.onboardingJourneyId != null) {
      subtitle = 'Curated inspiration · Not a personalized recommendation';
    } else if (activeCategory != null &&
        activeCategory != point.canonicalCategory) {
      subtitle =
          '${activeCategory.label} references \u00b7 Scoped to ${point.label}';
    } else if (widget.sourceMode == DiscoveryMode.forYou && hasRealContext) {
      subtitle = isSparse
          ? 'Trending ${point.label.toLowerCase()} · Starting with what you like'
          : 'Trending ${point.label.toLowerCase()} selected for your style';
    } else {
      subtitle = 'Trending ${point.label.toLowerCase()} · ${point.subtitle}';
    }
    final badgeLabel = point == null ? 'Curated fixture' : 'Prototype fixture';
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 8,
          runSpacing: 6,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text(_activeHeading, style: theme.textTheme.headlineMedium),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
              decoration: BoxDecoration(
                color: theme.colorScheme.surfaceContainerHigh,
                borderRadius: BorderRadius.circular(999),
              ),
              child: Text(
                badgeLabel,
                style: theme.textTheme.labelSmall?.copyWith(
                  color: theme.colorScheme.onSurfaceVariant,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 4),
        Text(
          subtitle,
          style: theme.textTheme.bodyMedium?.copyWith(
            color: theme.colorScheme.onSurfaceVariant,
          ),
        ),
      ],
    );
  }

  Widget _trendingCategoryStrip(ThemeData theme) {
    return _Strip(
      children: [
        for (final (Category? cat, String label) in [
          (null, 'All'),
          for (final c in Category.values) (c, c.label),
        ])
          ChoiceChip(
            showCheckmark: false,
            label: Text(label),
            selected: session.category == cat,
            selectedColor: theme.colorScheme.primary,
            labelStyle: session.category == cat
                ? TextStyle(color: theme.colorScheme.onPrimary)
                : null,
            onSelected: (_) => session.selectCategory(cat),
          ),
      ],
    );
  }

  Widget _subExperienceSwitcher(ThemeData theme) {
    return _Strip(
      children: [
        for (final sub in widget.entryPoint!.subExperiences)
          ChoiceChip(
            showCheckmark: false,
            label: Text(sub.label),
            selected: session.category == sub,
            selectedColor: theme.colorScheme.primary,
            labelStyle: session.category == sub
                ? TextStyle(color: theme.colorScheme.onPrimary)
                : null,
            onSelected: (_) {
              _search.clear();
              session.switchSubExperience(sub);
            },
          ),
      ],
    );
  }

  Widget _searchRow(ThemeData theme) {
    return Row(
      children: [
        Expanded(
          child: TextField(
            controller: _search,
            textInputAction: TextInputAction.search,
            onChanged: session.search,
            decoration: InputDecoration(
              prefixIcon: const Icon(Icons.search),
              hintText: 'Search ${_activeHeading.toLowerCase()}',
              labelText: 'Search ${_activeHeading.toLowerCase()}',
              floatingLabelBehavior: FloatingLabelBehavior.never,
              suffixIcon: session.query.isEmpty
                  ? null
                  : IconButton(
                      tooltip: 'Clear search',
                      onPressed: () {
                        _search.clear();
                        session.search('');
                      },
                      icon: const Icon(Icons.close),
                    ),
            ),
          ),
        ),
        const SizedBox(width: 8),
        IconButton.filledTonal(
          tooltip: session.filters.isEmpty ? 'Filters' : 'Filters applied',
          isSelected: session.filters.isNotEmpty,
          onPressed: () => openSheet(context, CategoryFilterSheet(session)),
          icon: const Icon(Icons.tune_rounded),
        ),
      ],
    );
  }

  Widget _realContextBanner(ThemeData theme) {
    final traits =
        widget.personalizationContext?.displayTraits
            .where((t) => t.trim().isNotEmpty)
            .take(4)
            .toList() ??
        const <String>[];
    if (traits.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: Wrap(
        spacing: 6,
        runSpacing: 6,
        children: [
          for (final trait in traits)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: theme.colorScheme.primaryContainer,
                borderRadius: BorderRadius.circular(999),
              ),
              child: Text(
                trait,
                style: theme.textTheme.labelSmall?.copyWith(
                  color: theme.colorScheme.onPrimaryContainer,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _collectionStrip() {
    final collections = session.category?.collections ?? const [];
    return _Strip(
      children: [
        for (final (index, label) in collections.indexed)
          ChoiceChip(
            showCheckmark: false,
            label: Text(label),
            selected: (index == 0 ? null : label) == session.collection,
            onSelected: (_) =>
                session.selectCollection(index == 0 ? null : label),
          ),
      ],
    );
  }

  List<Widget> _content(ThemeData theme) {
    if (session.loadState == DiscoverCategoryLoadState.loading) {
      return [
        const LinearProgressIndicator(semanticsLabel: 'Loading references'),
        const SizedBox(height: 12),
        for (var i = 0; i < 2; i++)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: AspectRatio(
              aspectRatio: 2.3,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: theme.colorScheme.surfaceContainerHigh,
                  borderRadius: FansivibeRadius.smdBorder,
                ),
              ),
            ),
          ),
      ];
    }

    if (session.loadState == DiscoverCategoryLoadState.unavailable) {
      return [
        const SizedBox(height: 12),
        Text(
          'Couldn\u2019t load $_activeHeading references',
          style: theme.textTheme.titleLarge,
        ),
        const SizedBox(height: 6),
        const Text(
          'This category experience is temporarily unavailable. Try again to reload the sample catalogue.',
        ),
        const SizedBox(height: 12),
        Align(
          alignment: Alignment.centerLeft,
          child: FilledButton(
            onPressed: _reload,
            child: const Text('Try again'),
          ),
        ),
      ];
    }

    final totalResults = session.results;
    final visible = session.visibleResults;
    if (totalResults.isEmpty) {
      return [
        const SizedBox(height: 12),
        Text(
          session.query.isEmpty
              ? 'No references in this collection'
              : 'No matching $_activeHeading references',
          style: theme.textTheme.titleLarge,
        ),
        const SizedBox(height: 6),
        const Text(
          'Try a shorter search or clear your selections. Unrelated categories are not shown here.',
        ),
        const SizedBox(height: 12),
        Align(
          alignment: Alignment.centerLeft,
          child: OutlinedButton(
            onPressed: _clear,
            child: const Text('Clear selections'),
          ),
        ),
      ];
    }

    final edited = session.query.isNotEmpty || session.filters.isNotEmpty;
    final sectionTitle = edited
        ? '${totalResults.length} ${totalResults.length == 1 ? 'result' : 'results'}'
        : (session.collection ?? '$_activeHeading references');

    return [
      Text(sectionTitle, style: theme.textTheme.titleLarge),
      const SizedBox(height: 10),
      CategoryCardGrid(
        entries: visible,
        session: session,
        origin: _activeHeading,
      ),
      if (session.hasMore) ...[
        const SizedBox(height: 16),
        Center(
          child: OutlinedButton(
            onPressed: session.loadMore,
            child: Text(
              'Show more (${totalResults.length - visible.length} remaining)',
            ),
          ),
        ),
      ],
    ];
  }
}

class _Strip extends StatelessWidget {
  const _Strip({required this.children});
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => SingleChildScrollView(
    scrollDirection: Axis.horizontal,
    child: Row(
      children: [
        for (final child in children)
          Padding(padding: const EdgeInsets.only(right: 7), child: child),
      ],
    ),
  );
}

class CategoryCardGrid extends StatelessWidget {
  const CategoryCardGrid({
    super.key,
    required this.entries,
    required this.session,
    this.origin = 'Discovery',
  });
  final List<Entry> entries;
  final DiscoverySession session;
  final String origin;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final columns = constraints.maxWidth > 650 ? 3 : 2;
      const gap = 10.0;
      final width = (constraints.maxWidth - (columns - 1) * gap) / columns;
      return Wrap(
        spacing: gap,
        runSpacing: gap,
        children: [
          for (final entry in entries)
            SizedBox(
              width: width,
              child: _CategoryReferenceCard(
                entry: entry,
                session: session,
                origin: origin,
              ),
            ),
        ],
      );
    },
  );
}

class _CategoryReferenceCard extends StatelessWidget {
  const _CategoryReferenceCard({
    required this.entry,
    required this.session,
    required this.origin,
  });
  final Entry entry;
  final DiscoverySession session;
  final String origin;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final reason =
        (session.mode == DiscoveryMode.forYou && session.sample
            ? relevance(entry).firstOrNull
            : null) ??
        entry.description;
    return Material(
      color: theme.colorScheme.surfaceContainerLow,
      clipBehavior: Clip.antiAlias,
      borderRadius: FansivibeRadius.smdBorder,
      child: Stack(
        children: [
          InkWell(
            onTap: () => openEntry(context, session, entry, origin: origin),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                AspectRatio(aspectRatio: 1.05, child: ReferenceImage(entry)),
                Padding(
                  padding: const EdgeInsets.fromLTRB(10, 8, 10, 10),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        entry.name,
                        style: theme.textTheme.titleSmall,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                      ),
                      const SizedBox(height: 3),
                      Text(
                        entry.attributes.values.take(2).join(' · '),
                        style: theme.textTheme.labelSmall,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                      ),
                      const SizedBox(height: 4),
                      Text(
                        reason,
                        style: theme.textTheme.bodySmall,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          Positioned(top: 4, right: 4, child: SaveEntryButton(session, entry)),
        ],
      ),
    );
  }
}

class SavedInspirationScreen extends StatelessWidget {
  const SavedInspirationScreen({super.key, required this.session});
  final DiscoverySession session;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Saved inspiration')),
    body: DiscoveryWidth(
      child: ListenableBuilder(
        listenable: session,
        builder: (context, _) => ListView(
          padding: const EdgeInsets.all(18),
          children: [
            if (session.saved.isEmpty && session.references.isEmpty) ...[
              Text(
                'Save ideas for later',
                style: Theme.of(context).textTheme.titleLarge,
              ),
              const SizedBox(height: 6),
              const Text(
                'Use the bookmark on any style reference to keep it here for this session.',
              ),
            ],
            CategoryCardGrid(
              entries: session.saved,
              session: session,
              origin: 'Saved inspiration',
            ),
            if (session.references.isNotEmpty) ...[
              const SizedBox(height: 16),
              Text(
                'Barber and trimming references',
                style: Theme.of(context).textTheme.titleLarge,
              ),
              for (final reference in session.references)
                ListTile(
                  title: Text(reference.name),
                  onTap: () => openSheet(
                    context,
                    BarberPreview(entry: reference, session: session),
                  ),
                  trailing: IconButton(
                    tooltip: 'Remove reference',
                    icon: const Icon(Icons.remove_circle_outline),
                    onPressed: () => session.toggleReference(reference.id),
                  ),
                ),
            ],
          ],
        ),
      ),
    ),
  );
}

class CategoryFilterSheet extends StatefulWidget {
  const CategoryFilterSheet(this.session, {super.key});
  final DiscoverySession session;

  @override
  State<CategoryFilterSheet> createState() => _CategoryFilterSheetState();
}

class _CategoryFilterSheetState extends State<CategoryFilterSheet> {
  late final Filters _draft = {
    for (final entry in widget.session.filters.entries)
      entry.key: Set.of(entry.value),
  };

  @override
  Widget build(BuildContext context) {
    final session = widget.session;
    final count = discover(
      category: session.category,
      scopedCollection: session.scopedCollection,
      collection: session.collection,
      query: session.query,
      filters: _draft,
    ).length;
    final dimensions = filterOptions(
      session.category,
      scopedCollection: session.scopedCollection,
    );
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 0, 20, 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  'Filters',
                  style: Theme.of(context).textTheme.headlineMedium,
                ),
              ),
              TextButton(
                onPressed: () => setState(_draft.clear),
                child: const Text('Clear filters'),
              ),
            ],
          ),
          Expanded(
            child: ListView(
              children: [
                for (final MapEntry(key: name, value: values)
                    in dimensions.entries) ...[
                  Padding(
                    padding: const EdgeInsets.only(top: 10, bottom: 4),
                    child: Text(
                      name,
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                  ),
                  Wrap(
                    spacing: 7,
                    runSpacing: 4,
                    children: [
                      for (final value in values)
                        FilterChip(
                          selected: _draft[name]?.contains(value) ?? false,
                          label: Text(value),
                          onSelected: (selected) => setState(() {
                            final set = _draft.putIfAbsent(name, () => {});
                            if (selected) {
                              set.add(value);
                            } else {
                              set.remove(value);
                            }
                            if (set.isEmpty) _draft.remove(name);
                          }),
                        ),
                    ],
                  ),
                ],
              ],
            ),
          ),
          const SizedBox(height: 8),
          FilledButton(
            onPressed: () {
              session.apply(_draft);
              Navigator.pop(context);
            },
            child: Text('Show $count ${count == 1 ? 'result' : 'results'}'),
          ),
        ],
      ),
    );
  }
}
