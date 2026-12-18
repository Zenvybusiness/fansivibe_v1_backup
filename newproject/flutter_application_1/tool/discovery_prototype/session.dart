import 'package:flutter/foundation.dart' show ChangeNotifier;

import 'catalogue.dart';

enum DiscoveryMode { trending, forYou }

enum Requirement { owned, similar, missing, optional }

const sampleProfile = (
  name: 'Avery',
  palette: 'Warm neutrals',
  hair: 'Straight or wavy',
  goal: 'Interview',
  upkeep: 'Low',
  owned: {'oxford-shirt', 'canvas-trainers', 'leather-watch'},
);

const _synonyms = {
  'low-maintenance': 'low maintenance',
  'haircuts': 'hair',
  'haircut': 'hair',
  'without gel': 'low',
  'long top': 'long',
  'shoes': 'footwear',
  'neutral colour': 'neutral',
  'colors': 'colour',
  'relaxed-fit': 'relaxed fit',
  'short beard': 'beard short',
};

String _searchText(String input) {
  var result = input.toLowerCase();
  for (final MapEntry(:key, :value) in _synonyms.entries) {
    result = result.replaceAll(key, value);
  }
  return result.replaceAll(RegExp('[^a-z0-9 ]'), ' ').trim();
}

List<String> relevance(Entry entry) => [
  if (entry.attributes['Maintenance'] == sampleProfile.upkeep)
    'Avery prefers low-maintenance styling.',
  if (entry.attributes['Texture'] == sampleProfile.hair)
    'This reference includes Avery’s sample straight-to-wavy texture.',
  if (entry.attributes['Palette'] == sampleProfile.palette)
    'Warm neutrals match Avery’s stated palette preference.',
  if (entry.attributes['Occasion'] == sampleProfile.goal)
    'Avery is planning for an interview.',
  if (entry.pieces.any((piece) => sampleProfile.owned.contains(piece.id)))
    'Includes a piece in Avery’s sample wardrobe.',
];

typedef Filters = Map<String, Set<String>>;

List<Entry> discover({
  Category? category,
  String? collection,
  String query = '',
  Filters filters = const {},
  DiscoveryMode mode = DiscoveryMode.trending,
  bool sample = true,
}) {
  final words = _searchText(query)
      .split(RegExp(r'\s+'))
      .where(
        (word) =>
            word.isNotEmpty &&
            !{'for', 'a', 'and', 'the', 'with'}.contains(word),
      );
  final result = catalogue.where((entry) {
    if (category != null && entry.category != category) return false;
    if (collection != null && !entry.collections.contains(collection)) {
      return false;
    }
    if (filters.entries.any(
      (filter) =>
          filter.value.isNotEmpty &&
          !filter.value.contains(entry.attributes[filter.key]),
    )) {
      return false;
    }
    final haystack = _searchText(
      [
        entry.name,
        entry.category.label,
        entry.description,
        ...entry.collections,
        ...entry.attributes.keys,
        ...entry.attributes.values,
      ].join(' '),
    );
    return words.every(haystack.contains);
  }).toList();
  if (mode == DiscoveryMode.forYou && sample) {
    final editorialOrder = {
      for (final (index, entry) in catalogue.indexed) entry.id: index,
    };
    result.sort((a, b) {
      final order = relevance(b).length.compareTo(relevance(a).length);
      return order == 0
          ? editorialOrder[a.id]!.compareTo(editorialOrder[b.id]!)
          : order;
    });
  }
  return result;
}

Map<String, List<String>> filterOptions(Category? category) => {
  for (final dimension
      in category?.filters ??
          ['Occasion', 'Aesthetic', 'Formality', 'Maintenance', 'Fit'])
    dimension: ({
      for (final entry in catalogue)
        if (category == null || entry.category == category)
          if (entry.attributes[dimension] case final String value) value,
    }.toList()..sort()),
};

class DiscoverySession extends ChangeNotifier {
  Category? category;
  String? collection;
  String query = '';
  Filters filters = {};
  DiscoveryMode mode = DiscoveryMode.trending;
  bool sample = true;
  final Set<String> _saved = {};
  final Set<String> _references = {};

  List<Entry> get results => discover(
    category: category,
    collection: collection,
    query: query,
    filters: filters,
    mode: mode,
    sample: sample,
  );
  List<Entry> get saved => [for (final id in _saved) entriesById[id]!];
  List<Entry> get references => [
    for (final id in _references) entriesById[id]!,
  ];
  bool isSaved(String id) => _saved.contains(id);
  bool hasReference(String id) => _references.contains(id);

  void toggleSave(String id) {
    if (!entriesById.containsKey(id)) return;
    if (!_saved.remove(id)) _saved.add(id);
    notifyListeners();
  }

  void toggleReference(String id) {
    if (!_references.remove(id)) _references.add(id);
    notifyListeners();
  }

  void selectCategory(Category? value) {
    if (category == value) return;
    category = value;
    collection = null;
    filters = {};
    notifyListeners();
  }

  void selectCollection(String? value) {
    collection = value;
    notifyListeners();
  }

  void search(String value) {
    query = value;
    notifyListeners();
  }

  void selectMode(DiscoveryMode value) {
    mode = value;
    notifyListeners();
  }

  void setSample(bool value) {
    sample = value;
    notifyListeners();
  }

  void apply(Filters value) {
    filters = {
      for (final entry in value.entries) entry.key: Set.of(entry.value),
    };
    notifyListeners();
  }

  void clear() {
    query = '';
    collection = null;
    filters = {};
    notifyListeners();
  }
}

Requirement wardrobeStatus(Piece piece) => switch (piece) {
  Piece(:final id) when sampleProfile.owned.contains(id) => Requirement.owned,
  Piece(:final alternative) when sampleProfile.owned.contains(alternative) =>
    Requirement.similar,
  Piece(optional: true) => Requirement.optional,
  _ => Requirement.missing,
};

class StylistHandoff {
  const StylistHandoff(
    this.entityId,
    this.intention,
    this.origin, {
    this.variation,
    this.occasion,
  });
  final String entityId;
  final String intention;
  final String origin;
  final String? variation;
  final String? occasion;
}
