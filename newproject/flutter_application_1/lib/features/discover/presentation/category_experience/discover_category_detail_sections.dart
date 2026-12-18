part of 'discover_category_detail_screen.dart';

String _viewLabel(Entry entry, Visual visual, int index) {
  if (entry.category == Category.outfits) {
    return visual.caption.contains('flat lay') ? 'Flat lay' : 'Worn reference';
  }
  return 'Reference ${index + 1}';
}

String _identity(Entry entry) => switch (entry.category) {
  Category.hair =>
    '${entry.attributes['Texture']} · ${entry.attributes['Volume']} volume',
  _ => entry.kind.label,
};

Map<String, String?> _attributes(Entry entry) {
  final keys = switch (entry.category) {
    Category.hair => {
      'Top length': 'Top length',
      'Sides': 'Sides and back',
      'Finish': 'Styling finish',
      'Direction': 'Direction',
    },
    Category.outfits => {
      for (final key in ['Aesthetic', 'Formality', 'Season', 'Silhouette'])
        key: key,
    },
    Category.beard => {
      for (final key in ['Length', 'Coverage', 'Shape', 'Finish']) key: key,
    },
    Category.grooming when entry.kind == ReferenceKind.routine => {
      'Routine': 'Routine type',
      'Purpose': 'Purpose',
      'Approach': 'Preferences',
    },
    Category.grooming => {'Product type': 'Product type', 'Purpose': 'Purpose'},
    Category.fullLooks => {
      for (final key in ['Occasion', 'Aesthetic', 'Formality', 'Climate'])
        key: key,
    },
    Category.clothing => {
      'Garment type': 'Garment type',
      'Fit': 'Fit',
      'Material': 'Fabric',
      'Colour': 'Colour',
    },
    Category.footwear => {
      'Type': 'Footwear type',
      'Material': 'Material',
      'Formality': 'Formality',
      'Closure': 'Closure',
    },
    Category.accessories => switch (entry.attributes['Type']) {
      'Watch' => {
        'Type': 'Type',
        'Dial': 'Shape',
        'Strap': 'Material',
        'Aesthetic': 'Aesthetic',
      },
      'Eyewear' => {
        'Type': 'Type',
        'Frame material': 'Material',
        'Frame shape': 'Shape',
        'Frame colour': 'Colour',
      },
      'Tote' => {
        'Type': 'Type',
        'Body material': 'Material',
        'Silhouette': 'Shape',
        'Colour': 'Colour',
      },
      _ => {
        'Type': 'Type',
        'Material': 'Material',
        'Shape': 'Shape',
        'Colour': 'Colour',
      },
    },
  };
  return {
    for (final field in keys.entries) field.key: entry.attributes[field.value],
    if (entry.kind == ReferenceKind.routine) 'Steps': '${entry.steps.length}',
  };
}

class _AttributeGrid extends StatelessWidget {
  const _AttributeGrid(this.fields);
  final Map<String, String?> fields;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return LayoutBuilder(
      builder: (context, constraints) => Wrap(
        spacing: FansivibeSpacing.sm,
        runSpacing: FansivibeSpacing.sm,
        children: [
          for (final MapEntry(:key, :value) in fields.entries)
            SizedBox(
              width: (constraints.maxWidth - FansivibeSpacing.sm) / 2,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: theme.colorScheme.surfaceContainer,
                  borderRadius: FansivibeRadius.baseBorder,
                ),
                child: Padding(
                  padding: const EdgeInsets.all(FansivibeSpacing.sm),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(key, style: theme.textTheme.labelMedium),
                      Text(
                        value ?? 'Unavailable',
                        style: theme.textTheme.titleSmall,
                      ),
                    ],
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _DetailSections extends StatelessWidget {
  const _DetailSections({
    required this.entry,
    required this.session,
    required this.open,
    required this.guidance,
  });

  final Entry entry;
  final DiscoverySession session;
  final void Function(String id, {String? variation}) open;
  final ValueChanged<String> guidance;

  String? note(String key) => entry.knowledge[key];
  String? attr(String key) => entry.attributes[key];
  String get requirements => entry.requirements.join('\n');
  List<Entry> get linked =>
      entry.related.map((id) => entriesById[id]!).toList();
  List<Entry> get examples => {
    for (final item in catalogue)
      if (item.kind == ReferenceKind.outfit &&
          item.pieces.any(
            (piece) => piece.id == entry.id || piece.alternative == entry.id,
          ))
        item,
  }.toList();
  List<Entry> get companions => {
    for (final example in examples)
      for (final piece in example.pieces)
        if (piece.id != entry.id && piece.alternative != entry.id)
          entriesById[piece.id]!,
  }.take(4).toList();

  List<Entry> similar({bool sameKind = false}) {
    final variants = entry.variations.toSet();
    final candidates = catalogue.where(
      (item) =>
          item.id != entry.id &&
          !variants.contains(item.id) &&
          item.category == entry.category &&
          (!sameKind || item.kind == entry.kind),
    );
    return {
      ...linked.where(candidates.contains),
      ...candidates.where(
        (item) => item.collections.any(entry.collections.contains),
      ),
      ...candidates.where((item) => item.visuals.isNotEmpty),
      ...candidates,
    }.take(2).toList();
  }

  Widget about(String title) =>
      _DetailSection(title, [Text(entry.description)]);

  Widget notes(String title, Map<String, String?> groups) =>
      _DetailSection(title, [
        for (final MapEntry(:key, :value) in groups.entries)
          ExpansionTile(
            tilePadding: EdgeInsets.zero,
            childrenPadding: const EdgeInsets.only(bottom: FansivibeSpacing.sm),
            expandedCrossAxisAlignment: CrossAxisAlignment.stretch,
            title: Text(key),
            children: [
              Text(
                value == null || value.isEmpty
                    ? 'Specific guidance is unavailable for this reference.'
                    : value,
              ),
            ],
          ),
      ]);

  Widget cards(
    String title,
    Iterable<Entry> items, {
    bool variations = false,
  }) => _DetailSection(title, [
    if (items.isEmpty)
      const Text('No linked references are available.')
    else
      _RelationshipGrid([
        for (final item in items)
          _RelationshipCard(
            item: item,
            subtitle: variations && item.category == Category.outfits
                ? 'Layering · ${item.attributes['Layering']}'
                : item.description,
            onTap: () => open(item.id, variation: variations ? item.id : null),
          ),
      ]),
  ]);

  Widget components(String title) => _DetailSection(title, [
    if (entry.pieces.isEmpty)
      const Text('No component references are available.'),
    for (final piece in entry.pieces)
      _ComponentRow(
        label: piece.optional ? '${piece.role} · Optional' : piece.role,
        item: entriesById[piece.id]!,
        onTap: () => open(piece.id),
      ),
  ]);

  Widget button(String label, VoidCallback action, {bool primary = false}) =>
      primary
      ? FilledButton(onPressed: action, child: Text(label))
      : OutlinedButton(onPressed: action, child: Text(label));

  Widget save(String label) => ListenableBuilder(
    listenable: session,
    builder: (context, _) => button(
      session.isSaved(entry.id)
          ? 'Remove saved ${label.toLowerCase()}'
          : 'Save ${label.toLowerCase()}',
      () => session.toggleSave(entry.id),
      primary: true,
    ),
  );

  Widget actions(List<Widget> items) => Padding(
    padding: const EdgeInsets.only(top: FansivibeSpacing.lg),
    child: Wrap(
      spacing: FansivibeSpacing.sm,
      runSpacing: FansivibeSpacing.sm,
      children: items,
    ),
  );

  Widget personal(
    String title,
    String description,
    String action, {
    String? intention,
  }) => _DetailSection(title, [
    Text(description),
    Align(
      alignment: AlignmentDirectional.centerStart,
      child: button(action, () => guidance(intention ?? action)),
    ),
  ]);

  void barber(BuildContext context) =>
      openSheet(context, BarberPreview(entry: entry, session: session));

  Future<void> copyOutfit(BuildContext context) async {
    final checklist = [
      entry.name,
      for (final piece in entry.pieces)
        '${piece.role}: ${entriesById[piece.id]!.name}${piece.optional ? ' (optional)' : ''}',
      ...entry.requirements,
    ].join('\n');
    await Clipboard.setData(ClipboardData(text: checklist));
    if (context.mounted) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Outfit checklist copied')));
    }
  }

  List<Widget> hair(BuildContext context) => [
    about('About this style'),
    personal(
      'Could this style suit you?',
      'Consider your current length, texture and styling routine.',
      'Check suitability',
    ),
    notes('Know your hairstyle', {
      'Hair requirements': requirements,
      'Styling and maintenance': note('Styling and maintenance'),
      'Things to consider': note('Practical limitations'),
    }),
    cards(
      'Style variations',
      entry.variations.map((id) => entriesById[id]!),
      variations: true,
    ),
    _DetailSection('Get this haircut', [
      Text(requirements),
      Align(
        alignment: AlignmentDirectional.centerStart,
        child: button('Show to barber', () => barber(context), primary: true),
      ),
    ]),
    cards('Similar hairstyles', similar()),
    actions([save('style'), button('Barber reference', () => barber(context))]),
  ];

  List<Widget> outfit(BuildContext context) {
    final alternatives = [
      for (final piece in entry.pieces)
        if (piece.alternative case final String id)
          _ComponentRow(
            label: '${piece.role} substitution',
            item: entriesById[id]!,
            onTap: () => open(id),
          ),
    ];
    return [
      about('About this outfit'),
      _DetailSection('Colour palette', [
        Text(attr('Palette') ?? 'Palette unavailable'),
        _Palette(entry.pieces.map((piece) => entriesById[piece.id]!)),
      ]),
      components('Outfit breakdown'),
      _DetailSection('Why this combination works', [
        for (final key in [
          'Colour harmony',
          'Fit and proportion',
          'Layering and occasions',
        ])
          if (note(key) case final String value) Text(value),
      ]),
      _DetailSection('Match your wardrobe', [
        const Text(
          'Review owned pieces, substitutions and missing essentials using the sample wardrobe.',
        ),
        Align(
          alignment: AlignmentDirectional.centerStart,
          child: button(
            'Recreate this outfit',
            () => openSheet(context, RecreationPreview(entry: entry)),
            primary: true,
          ),
        ),
      ]),
      notes('Outfit knowledge', {
        'Occasion and formality':
            '${attr('Occasion')} · ${attr('Formality')}. $requirements',
        'Fit and proportions': note('Fit and proportion'),
        'Fabric and season': [
          if (attr('Season') case final String season) season,
          for (final piece in entry.pieces)
            if (entriesById[piece.id]!.attributes['Fabric']
                case final String fabric)
              '${piece.role}: $fabric',
        ].join(' · '),
        'Styling and layering': note('Layering and occasions'),
      }),
      cards(
        'Outfit variations',
        entry.variations.map((id) => entriesById[id]!),
        variations: true,
      ),
      if (alternatives.isNotEmpty)
        _DetailSection('Component variations', alternatives),
      cards('Similar outfits', similar()),
      actions([
        save('outfit'),
        button('Copy outfit checklist', () => copyOutfit(context)),
        button(
          'Personalize this outfit',
          () => guidance('Personalize this outfit'),
        ),
      ]),
    ];
  }

  List<Widget> beard(BuildContext context) => [
    about('About this style'),
    if (attr('Length') != 'None')
      const _DetailSection('Understanding the shape', [_BeardContour()]),
    personal(
      'Growth compatibility',
      'Consider where your beard grows and how evenly it fills in.',
      'Check suitability',
    ),
    notes('Know your beard style', {
      'Beard growth requirements':
          '${attr('Density requirements')}. $requirements',
      'Trimming and maintenance': note('Trimming'),
      'Cheek line and neckline': [
        note('Cheek line'),
        note('Neckline'),
      ].nonNulls.join('\n'),
      'Things to consider': requirements,
    }),
    cards(
      'Style variations',
      entry.variations.map((id) => entriesById[id]!),
      variations: true,
    ),
    cards('Related beard styles', similar()),
    actions([
      save('beard style'),
      button('Trimming reference', () => barber(context)),
    ]),
  ];

  List<Widget> routine() {
    final stepTypes = switch (entry.id) {
      'morning-care' => ['Cleanser', 'Moisturizer', 'Sunscreen'],
      'wash-day' => ['Shampoo', 'Conditioner', 'Drying'],
      'beard-brush' => ['Check growth', 'Beard brush', 'Check the outline'],
      _ => const <String>[],
    };
    return [
      about('About this routine'),
      _DetailSection('Routine breakdown', [
        for (final (index, step) in entry.steps.indexed)
          _ComponentRow(
            label: index < stepTypes.length
                ? 'Step ${index + 1} · ${stepTypes[index]}'
                : 'Step ${index + 1}',
            item: index < entry.pieces.length
                ? entriesById[entry.pieces[index].id]
                : null,
            description: step,
            onTap: index < entry.pieces.length
                ? () => open(entry.pieces[index].id)
                : null,
          ),
      ]),
      notes('Routine knowledge', {
        'Who this routine is for': entry.description,
        'How to use': entry.steps.join('\n'),
        'Product selection': note('Use and precautions'),
        'Precautions': requirements,
      }),
      if (linked.isNotEmpty) cards('Related references', linked),
      personal(
        'Personalize your routine',
        'Explore how this routine fits your preferences.',
        'Optional guidance',
        intention: 'Explore routine guidance',
      ),
      actions([save('routine')]),
    ];
  }

  List<Widget> product() => [
    about('About this product type'),
    notes('Product knowledge', {
      'Supported ingredients':
          attr('Verified ingredients') ??
          'No verified ingredient list is available. Check the actual product label.',
      'Appropriate usage': note('Use and precautions'),
      'Precautions': requirements,
    }),
    cards(
      'Related routines',
      linked.where((item) => item.kind == ReferenceKind.routine),
    ),
    actions([
      save('product reference'),
      button('Optional guidance', () => guidance('Explore routine guidance')),
    ]),
  ];

  List<Widget> fullLook() => [
    about('About this complete look'),
    components('Appearance components'),
    _DetailSection('Why this complete appearance works', [
      Text(
        '${attr('Aesthetic')} styling and ${attr('Formality')?.toLowerCase()} formality guide this ${attr('Occasion')?.toLowerCase()} appearance. Review the linked outfit, grooming and other components together.',
      ),
      Text(requirements),
    ]),
    _DetailSection('Preparation checklist', [
      for (final step in entry.steps)
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Icon(Icons.check_circle_outline, size: 18),
            const SizedBox(width: FansivibeSpacing.sm),
            Expanded(child: Text(step)),
          ],
        ),
    ]),
    cards('Alternative complete looks', similar()),
    personal(
      'Personalize your complete look',
      'Review this appearance against your goal and available pieces.',
      'Personalize this look',
    ),
    actions([save('complete look')]),
  ];

  List<Widget> item(BuildContext context) {
    final (
      aboutTitle,
      styles,
      similarTitle,
      action,
      knowledge,
    ) = switch (entry.category) {
      Category.clothing => (
        'About this garment',
        'How to style it',
        'Similar garments',
        'Find similar products',
        {
          'Fit and silhouette':
              note('Proportion') ??
              [attr('Fit'), attr('Silhouette')].nonNulls.join(' · '),
          'Fabric and construction': [
            attr('Fabric'),
            attr('Subtype'),
            attr('Pattern'),
          ].nonNulls.join(' · '),
          'Occasions and season': [
            note('Coordination'),
            note('Layering'),
          ].nonNulls.join('\n'),
          'Care information': note('Care'),
        },
      ),
      Category.footwear => (
        'About this footwear',
        'Style it with',
        'Similar footwear',
        'Find similar footwear',
        {
          'Occasion and formality': attr('Formality'),
          'Fit and sizing': note('Fit and coordination'),
          'Materials and construction':
              '${attr('Material')} · ${attr('Closure')}',
          'Care and maintenance': note('Construction and care'),
        },
      ),
      _ => (
        'About this accessory',
        'How it complements your look',
        'Related accessories',
        'Find similar accessories',
        {
          'Styling and coordination': entry.description,
          'Size and proportions':
              note('Proportion') ?? note('Fit') ?? attr('Size'),
          'Material and construction': [
            attr('Material'),
            attr('Shape'),
          ].nonNulls.join(' · '),
          'Care information': note('Care'),
        },
      ),
    };
    final similarItems = similar();
    return [
      about(aboutTitle),
      cards(styles, examples),
      if (entry.category == Category.clothing ||
          entry.category == Category.footwear)
        cards('What pairs well', companions),
      notes('Practical knowledge', knowledge),
      _DetailSection(similarTitle, [
        TextButton(
          onPressed: similarItems.isEmpty
              ? null
              : () => openSheet(
                  context,
                  _SimilarItems(
                    title: similarTitle,
                    items: similarItems,
                    open: open,
                  ),
                ),
          child: Text(action),
        ),
        _RelationshipGrid([
          for (final item in similarItems)
            _RelationshipCard(
              item: item,
              subtitle: item.description,
              onTap: () => open(item.id),
            ),
        ]),
        const Text('Inspiration references with no verified offers.'),
      ]),
      actions([
        save('reference'),
        button('Explore combinations', () => guidance('Explore combinations')),
      ]),
    ];
  }

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: switch (entry.category) {
      Category.hair => hair(context),
      Category.outfits => outfit(context),
      Category.beard => beard(context),
      Category.grooming when entry.kind == ReferenceKind.routine => routine(),
      Category.grooming => product(),
      Category.fullLooks => fullLook(),
      _ => item(context),
    },
  );
}

class _DetailSection extends StatelessWidget {
  const _DetailSection(this.title, this.children);
  final String title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: FansivibeSpacing.lg),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: FansivibeSpacing.sm,
      children: [
        Semantics(
          header: true,
          child: Text(title, style: Theme.of(context).textTheme.titleLarge),
        ),
        ...children,
      ],
    ),
  );
}

class _RelationshipGrid extends StatelessWidget {
  const _RelationshipGrid(this.cards);
  final List<Widget> cards;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final twoColumns =
          constraints.maxWidth >= 260 &&
          MediaQuery.textScalerOf(context).scale(14) < 21;
      final width = twoColumns
          ? (constraints.maxWidth - FansivibeSpacing.sm) / 2
          : constraints.maxWidth;
      return Wrap(
        spacing: FansivibeSpacing.sm,
        runSpacing: FansivibeSpacing.sm,
        children: [
          for (final card in cards) SizedBox(width: width, child: card),
        ],
      );
    },
  );
}

class _RelationshipCard extends StatelessWidget {
  const _RelationshipCard({
    required this.item,
    required this.subtitle,
    required this.onTap,
  });
  final Entry item;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      margin: EdgeInsets.zero,
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            AspectRatio(aspectRatio: 1.2, child: ReferenceImage(item)),
            Padding(
              padding: const EdgeInsets.all(FansivibeSpacing.sm),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(item.name, style: theme.textTheme.titleSmall),
                  Text(
                    subtitle,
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
  }
}

class _ComponentRow extends StatelessWidget {
  const _ComponentRow({
    required this.label,
    this.item,
    this.description,
    this.onTap,
  });
  final String label;
  final Entry? item;
  final String? description;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final reference = item;
    return Card(
      margin: EdgeInsets.zero,
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(FansivibeSpacing.sm),
          child: Row(
            children: [
              ClipRRect(
                borderRadius: FansivibeRadius.baseBorder,
                child: SizedBox.square(
                  dimension: 76,
                  child: reference == null
                      ? ColoredBox(
                          color: theme.colorScheme.surfaceContainerHighest,
                          child: Icon(
                            Icons.spa_outlined,
                            color: theme.colorScheme.primary,
                          ),
                        )
                      : ReferenceImage(reference, showMissingLabel: false),
                ),
              ),
              const SizedBox(width: FansivibeSpacing.sm),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(label, style: theme.textTheme.labelMedium),
                    if (reference != null)
                      Text(reference.name, style: theme.textTheme.titleSmall),
                    if (description case final String step)
                      Text(step, style: theme.textTheme.bodySmall)
                    else if (reference != null)
                      Text(
                        _attributes(
                          reference,
                        ).values.nonNulls.take(2).join(' · '),
                        style: theme.textTheme.bodySmall,
                      ),
                  ],
                ),
              ),
              if (onTap != null) const Icon(Icons.chevron_right),
            ],
          ),
        ),
      ),
    );
  }
}

class _SimilarItems extends StatelessWidget {
  const _SimilarItems({
    required this.title,
    required this.items,
    required this.open,
  });
  final String title;
  final List<Entry> items;
  final void Function(String) open;

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.symmetric(horizontal: FansivibeSpacing.md),
    children: [
      _DetailSection(title, [
        _RelationshipGrid([
          for (final item in items)
            _RelationshipCard(
              item: item,
              subtitle: item.description,
              onTap: () {
                Navigator.of(context).pop();
                open(item.id);
              },
            ),
        ]),
      ]),
    ],
  );
}

class _Palette extends StatelessWidget {
  const _Palette(this.pieces);
  final Iterable<Entry> pieces;

  // Approximate colour samples named by the catalogue attributes.
  static const swatches = {
    'White': Color(0xfff8f6ef),
    'Charcoal': Color(0xff3c4143),
    'Brown': Color(0xff795740),
    'Cream': Color(0xffeee1c5),
    'Sage': Color(0xff9ba589),
    'Oat': Color(0xffcdbb9f),
    'Indigo': Color(0xff384966),
    'Ivory': Color(0xfff2e9d4),
    'Navy': Color(0xff263447),
    'Black': Color(0xff252526),
  };

  @override
  Widget build(BuildContext context) {
    final colors = pieces
        .map((piece) => piece.attributes['Colour'])
        .nonNulls
        .toSet();
    return Wrap(
      spacing: FansivibeSpacing.md,
      runSpacing: FansivibeSpacing.sm,
      children: [
        for (final color in colors)
          Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (swatches[color] case final Color swatch)
                Container(
                  width: FansivibeSpacing.xl,
                  height: FansivibeSpacing.xl,
                  decoration: BoxDecoration(
                    color: swatch,
                    shape: BoxShape.circle,
                    border: Border.all(
                      color: Theme.of(context).colorScheme.outlineVariant,
                    ),
                  ),
                ),
              Text(color),
            ],
          ),
      ],
    );
  }
}

class _BeardContour extends StatelessWidget {
  const _BeardContour();

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return DecoratedBox(
      decoration: BoxDecoration(
        color: colors.surfaceContainer,
        borderRadius: FansivibeRadius.baseBorder,
      ),
      child: Padding(
        padding: const EdgeInsets.all(FansivibeSpacing.md),
        child: Column(
          children: [
            Semantics(
              image: true,
              label: 'Diagram of the cheek line, beard shape, and neckline',
              child: SizedBox(
                width: 170,
                height: 135,
                child: CustomPaint(painter: _ContourPainter(colors)),
              ),
            ),
            const Text(
              '1  Cheek line     2  Beard shape     3  Neckline',
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: FansivibeSpacing.xs),
            const Text(
              'Illustrative contour diagram. Confirm your own outline before trimming.',
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }
}

class _ContourPainter extends CustomPainter {
  const _ContourPainter(this.colors);
  final ColorScheme colors;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.scale(size.width / 170, size.height / 135);
    final face = Path()
      ..moveTo(40, 20)
      ..quadraticBezierTo(34, 66, 52, 91)
      ..quadraticBezierTo(65, 108, 85, 113)
      ..quadraticBezierTo(105, 108, 118, 91)
      ..quadraticBezierTo(136, 66, 130, 20);
    final beard = Path()
      ..moveTo(38, 54)
      ..quadraticBezierTo(62, 78, 74, 68)
      ..quadraticBezierTo(85, 61, 96, 68)
      ..quadraticBezierTo(108, 78, 132, 54)
      ..quadraticBezierTo(129, 98, 85, 113)
      ..quadraticBezierTo(41, 98, 38, 54)
      ..close();
    final neckline = Path()
      ..moveTo(52, 103)
      ..quadraticBezierTo(85, 140, 118, 103);
    canvas.drawPath(beard, Paint()..color = colors.primaryContainer);
    final outline = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2
      ..color = colors.outline;
    canvas.drawPath(face, outline);
    canvas.drawPath(beard, outline..color = colors.primary);
    canvas.drawPath(neckline, outline..color = colors.tertiary);

    for (final (number, position) in [
      (1, const Offset(51, 59)),
      (2, const Offset(85, 91)),
      (3, const Offset(122, 111)),
    ]) {
      canvas.drawCircle(position, 9, Paint()..color = colors.primary);
      final label = TextPainter(
        text: TextSpan(
          text: '$number',
          style: TextStyle(color: colors.onPrimary, fontSize: 11),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      label.paint(canvas, position - Offset(label.width / 2, label.height / 2));
    }
  }

  @override
  bool shouldRepaint(_ContourPainter oldDelegate) =>
      colors != oldDelegate.colors;
}
