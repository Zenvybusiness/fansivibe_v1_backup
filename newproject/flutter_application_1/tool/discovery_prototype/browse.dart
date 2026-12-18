import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discovery_edit.dart';
import 'package:fansivibe/shared/components/fansi_editorial.dart';
import 'package:flutter/material.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';

import 'catalogue.dart';
import 'detail.dart';
import 'session.dart';
import 'visuals.dart';

enum DemoState { ready, loading, error }

class DiscoveryBrowse extends StatefulWidget {
  const DiscoveryBrowse({
    super.key,
    required this.session,
    this.initial = DemoState.ready,
  });
  final DiscoverySession session;
  final DemoState initial;

  @override
  State<DiscoveryBrowse> createState() => _DiscoveryBrowseState();
}

class _DiscoveryBrowseState extends State<DiscoveryBrowse> {
  late final _search = TextEditingController(text: session.query);
  late DemoState _state = widget.initial;
  final _scroll = ScrollController();
  DiscoverySession get session => widget.session;

  @override
  void dispose() {
    _search.dispose();
    _scroll.dispose();
    super.dispose();
  }

  void _category(Category? category, {bool gotoTop = false}) {
    session.selectCategory(category);
    if (gotoTop && _scroll.hasClients) _scroll.jumpTo(0);
  }

  Future<void> _reload() async {
    setState(() => _state = DemoState.loading);
    await Future<void>.delayed(const Duration(milliseconds: 450));
    if (mounted) setState(() => _state = DemoState.ready);
  }

  void _clear() {
    _search.clear();
    session.clear();
  }

  void _saved() => Navigator.of(context).push<void>(
    MaterialPageRoute(builder: (_) => SavedInspiration(session: session)),
  );

  void _tools() => openSheet(
    context,
    ListView(
      padding: const EdgeInsets.fromLTRB(18, 0, 18, 24),
      children: [
        Text(
          'Discovery tools',
          style: Theme.of(context).textTheme.headlineMedium,
        ),
        const SizedBox(height: 10),
        DiscoveryEdit(
          repository: DiscoverRepositoryImpl(),
          onShopLooks: () {
            Navigator.pop(context);
            _category(Category.clothing, gotoTop: true);
          },
        ),
      ],
    ),
  );

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: DiscoveryWidth(
        child: ListenableBuilder(
          listenable: session,
          builder: (context, _) => RefreshIndicator(
            onRefresh: _reload,
            child: ListView(
              controller: _scroll,
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.fromLTRB(18, 6, 18, 28),
              children: [
                FansiBrandHeader(
                  actions: [
                    IconButton(
                      tooltip: 'Discovery tools',
                      onPressed: _tools,
                      icon: const Icon(Icons.grid_view_rounded),
                    ),
                    IconButton(
                      tooltip: 'Saved inspiration',
                      onPressed: _saved,
                      icon: const Icon(Icons.bookmarks_outlined),
                    ),
                  ],
                ),
                Text(
                  'Discover',
                  style: Theme.of(context).textTheme.headlineMedium,
                ),
                const SizedBox(height: 2),
                const Text('Explore styles, trends and new looks.'),
                const SizedBox(height: 12),
                _searchRow(),
                const SizedBox(height: 10),
                _Strip(
                  children: [
                    for (final (mode, label) in [
                      (DiscoveryMode.trending, 'Trending'),
                      (DiscoveryMode.forYou, 'For You'),
                    ])
                      ChoiceChip(
                        showCheckmark: false,
                        label: Text(label),
                        selectedColor: Theme.of(context).colorScheme.primary,
                        labelStyle: session.mode == mode
                            ? TextStyle(
                                color: Theme.of(context).colorScheme.onPrimary,
                              )
                            : null,
                        selected: session.mode == mode,
                        onSelected: (_) => session.selectMode(mode),
                      ),
                  ],
                ),
                _Strip(
                  children: [
                    ChoiceChip(
                      showCheckmark: false,
                      label: const Text('All'),
                      selected: session.category == null,
                      onSelected: (_) => _category(null),
                    ),
                    for (final category in Category.values)
                      ChoiceChip(
                        showCheckmark: false,
                        label: Text(category.label),
                        selected: session.category == category,
                        onSelected: (_) => _category(category),
                      ),
                  ],
                ),
                if (session.category case final category?)
                  _Strip(
                    children: [
                      for (final (index, label) in category.collections.indexed)
                        ChoiceChip(
                          showCheckmark: false,
                          label: Text(label),
                          selected:
                              (index == 0 ? null : label) == session.collection,
                          onSelected: (_) => session.selectCollection(
                            index == 0 ? null : label,
                          ),
                        ),
                    ],
                  ),
                if (session.mode == DiscoveryMode.forYou) _sampleProfile(),
                const SizedBox(height: 9),
                ..._content(),
              ],
            ),
          ),
        ),
      ),
    ),
  );

  Widget _searchRow() => Row(
    children: [
      Expanded(
        child: TextField(
          controller: _search,
          textInputAction: TextInputAction.search,
          onChanged: session.search,
          decoration: InputDecoration(
            prefixIcon: const Icon(Icons.search),
            hintText: 'Search styles',
            labelText: 'Search styles',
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
        onPressed: () => openSheet(context, FilterSheet(session)),
        icon: const Icon(Icons.tune_rounded),
      ),
    ],
  );

  Widget _sampleProfile() => Padding(
    padding: const EdgeInsets.only(top: 4),
    child: Material(
      color: Theme.of(context).colorScheme.primaryContainer,
      borderRadius: FansivibeRadius.smdBorder,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(12, 5, 6, 5),
        child: Row(
          children: [
            Expanded(
              child: Text(
                session.sample
                    ? 'Sample profile · Avery\nWarm neutrals, low upkeep, interview goal'
                    : 'Limited information\nShowing the editorial order.',
              ),
            ),
            IconButton(
              tooltip: 'Change sample profile',
              icon: const Icon(Icons.tune),
              onPressed: () => openSheet(context, _ProfileChoices(session)),
            ),
          ],
        ),
      ),
    ),
  );

  List<Widget> _content() {
    if (_state == DemoState.loading) {
      return [
        const LinearProgressIndicator(semanticsLabel: 'Loading references'),
        const SizedBox(height: 10),
        for (var i = 0; i < 2; i++)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: AspectRatio(
              aspectRatio: 2.3,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: Theme.of(context).colorScheme.surfaceContainerHigh,
                  borderRadius: FansivibeRadius.smdBorder,
                ),
              ),
            ),
          ),
        TextButton(onPressed: _reload, child: const Text('Load references')),
      ];
    }
    if (_state == DemoState.error) {
      return [
        Text(
          'Couldn’t load references',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const Text('Try again to reload the sample catalogue.'),
        Align(
          alignment: Alignment.centerLeft,
          child: FilledButton(
            onPressed: _reload,
            child: const Text('Try again'),
          ),
        ),
      ];
    }
    final results = session.results;
    if (results.isEmpty) {
      return [
        const SizedBox(height: 12),
        Text(
          session.query.isEmpty
              ? 'No references in this collection'
              : 'No matching references',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const Text('Try a shorter search or clear your selections.'),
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
    final mixed = session.category == null && !edited;
    final personalized = session.mode == DiscoveryMode.forYou && session.sample;
    final spotlight =
        entriesById[personalized ? 'interview-ready' : 'effortless']!;
    return [
      if (mixed) ...[
        FansiEditorialHero(
          image: ReferenceImage(spotlight, showMissingLabel: false),
          title: spotlight.name,
          subtitle: session.mode == DiscoveryMode.trending
              ? 'Editorial spotlight · Smart casual'
              : (personalized ? relevance(spotlight).firstOrNull : null) ??
                    'Editorial inspiration',
          onTap: () => openEntry(context, session, spotlight),
        ),
        for (final group in [
          Category.hair,
          Category.outfits,
          ...Category.values.skip(2),
        ])
          _section(
            group.label,
            results.where((entry) => entry.category == group).take(2).toList(),
            onSeeAll: () => _category(group, gotoTop: true),
          ),
      ] else ...[
        _section(
          edited
              ? '${results.length} results'
              : session.collection ?? session.category?.label ?? 'References',
          results,
        ),
      ],
    ];
  }

  Widget _section(
    String title,
    List<Entry> results, {
    VoidCallback? onSeeAll,
  }) => Padding(
    padding: const EdgeInsets.only(top: 12),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(title, style: Theme.of(context).textTheme.titleLarge),
            ),
            if (onSeeAll != null)
              TextButton(
                onPressed: onSeeAll,
                child: Semantics(
                  label: 'See all $title',
                  excludeSemantics: true,
                  child: const Text('See all'),
                ),
              ),
          ],
        ),
        const SizedBox(height: 6),
        _CardGrid(entries: results, session: session),
      ],
    ),
  );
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

class _CardGrid extends StatelessWidget {
  const _CardGrid({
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
              child: _Card(entry: entry, session: session, origin: origin),
            ),
        ],
      );
    },
  );
}

class _Card extends StatelessWidget {
  const _Card({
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

class _ProfileChoices extends StatelessWidget {
  const _ProfileChoices(this.session);
  final DiscoverySession session;

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(20),
    children: [
      Text(
        'Choose a sample profile',
        style: Theme.of(context).textTheme.headlineMedium,
      ),
      const SizedBox(height: 12),
      const Text(
        'Avery is a hypothetical customer who prefers warm neutrals and low upkeep, has straight-to-wavy hair, and is preparing for an interview.',
      ),
      const SizedBox(height: 8),
      for (final (value, label) in [
        (true, 'Use Avery’s sample profile'),
        (false, 'Explore with limited information'),
      ])
        ListTile(
          title: Text(label),
          trailing: session.sample == value ? const Icon(Icons.check) : null,
          onTap: () {
            session.setSample(value);
            Navigator.pop(context);
          },
        ),
    ],
  );
}

class SavedInspiration extends StatelessWidget {
  const SavedInspiration({super.key, required this.session});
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
              const Text(
                'Use the bookmark on any style reference to keep it here for this session.',
              ),
            ],
            _CardGrid(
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

class FilterSheet extends StatefulWidget {
  const FilterSheet(this.session, {super.key});
  final DiscoverySession session;

  @override
  State<FilterSheet> createState() => _FilterSheetState();
}

class _FilterSheetState extends State<FilterSheet> {
  late final Filters _draft = {
    for (final entry in widget.session.filters.entries)
      entry.key: Set.of(entry.value),
  };

  @override
  Widget build(BuildContext context) {
    final session = widget.session;
    final count = discover(
      category: session.category,
      collection: session.collection,
      query: session.query,
      filters: _draft,
    ).length;
    final dimensions = filterOptions(session.category);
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
                  if (values.isEmpty)
                    const Text('No verified values in this sample.'),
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
