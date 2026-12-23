import 'package:flutter/foundation.dart' show ChangeNotifier;

import '../data/discover_2_catalogue.dart';
import '../data/discover_models.dart';
import 'discover_category_taxonomy.dart';

enum DiscoveryMode { trending, forYou }

enum Requirement { owned, similar, missing, optional }

enum DiscoverCategoryLoadState { ready, loading, unavailable }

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
  'sneaker': 'sneakers',
  'watch': 'watches',
  'jewellery': 'jewelry',
  'bag': 'bags',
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
    'This reference includes Avery\u2019s sample straight-to-wavy texture.',
  if (entry.attributes['Palette'] == sampleProfile.palette)
    'Warm neutrals match Avery\u2019s stated palette preference.',
  if (entry.attributes['Occasion'] == sampleProfile.goal)
    'Avery is planning for an interview.',
  if (entry.pieces.any((piece) => sampleProfile.owned.contains(piece.id)))
    'Includes a piece in Avery\u2019s sample wardrobe.',
];

/// Real personalization reasons matched strictly against verified
/// [UserPersonalizationContextSummary] signals — never fabricated traits.
/// Returns empty for guests or when no real attribute matches.
List<String> realRelevanceReasons(
  Entry entry,
  UserPersonalizationContextSummary? ctx,
) {
  if (ctx == null || ctx.isGuest) return const [];
  final reasons = <String>[];
  String norm(String s) => s.trim().toLowerCase();

  final palette = norm(entry.attributes['Palette'] ?? entry.attributes['Color'] ?? '');
  final colors = {...ctx.preferredColors.map(norm), ...ctx.frequentColors.map(norm)};
  if (palette.isNotEmpty && colors.any((c) => c.isNotEmpty && palette.contains(c))) {
    reasons.add('Matches your preferred color palette.');
  }

  final fit = norm(entry.attributes['Fit'] ?? '');
  final fits = ctx.preferredFits.map(norm).toSet();
  if (fit.isNotEmpty && fits.any((f) => f.isNotEmpty && fit.contains(f))) {
    reasons.add('Matches your preferred fit.');
  }

  final aesthetic = norm(entry.attributes['Aesthetic'] ?? '');
  final aesthetics = {
    if (ctx.styleType != null && ctx.styleType!.trim().isNotEmpty)
      norm(ctx.styleType!),
    ...ctx.preferredAesthetics.map(norm),
  };
  if (aesthetic.isNotEmpty &&
      aesthetics.any((a) => a.isNotEmpty && aesthetic.contains(a))) {
    reasons.add('Aligns with your style direction.');
  }

  final occasion = norm(entry.attributes['Occasion'] ?? '');
  final occasions = ctx.preferredOccasions.map(norm).toSet();
  if (occasion.isNotEmpty &&
      occasions.any((o) => o.isNotEmpty && occasion.contains(o))) {
    reasons.add('Fits your occasion preference.');
  }

  final ownedCats = ctx.ownedCategories.map(norm).toSet();
  if (ctx.hasWardrobe &&
      ownedCats.contains(norm(entry.category.label))) {
    reasons.add('Complements items in your wardrobe.');
  }

  return reasons;
}

typedef Filters = Map<String, Set<String>>;

List<Entry> discover({
  Category? category,
  String? scopedCollection,
  String? collection,
  String query = '',
  Filters filters = const {},
  DiscoveryMode mode = DiscoveryMode.trending,
  bool sample = true,
  UserPersonalizationContextSummary? personalizationContext,
  bool isGuest = false,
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
    if (scopedCollection != null &&
        !entry.collections.contains(scopedCollection)) {
      return false;
    }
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
  // Always starts from the category's trending candidate pool above.
  // Trending mode never applies user personalization.
  if (mode == DiscoveryMode.forYou && !isGuest) {
    final editorialOrder = {
      for (final (index, entry) in catalogue.indexed) entry.id: index,
    };
    if (personalizationContext != null && !personalizationContext.isGuest) {
      result.sort((a, b) {
        final order = realRelevanceReasons(b, personalizationContext)
            .length
            .compareTo(realRelevanceReasons(a, personalizationContext).length);
        return order == 0
            ? editorialOrder[a.id]!.compareTo(editorialOrder[b.id]!)
            : order;
      });
    } else if (sample && personalizationContext == null) {
      result.sort((a, b) {
        final order = relevance(b).length.compareTo(relevance(a).length);
        return order == 0
            ? editorialOrder[a.id]!.compareTo(editorialOrder[b.id]!)
            : order;
      });
    }
  }
  return result;
}

Map<String, List<String>> filterOptions(
  Category? category, {
  String? scopedCollection,
}) {
  final dimensions =
      category?.filters ??
      const ['Occasion', 'Aesthetic', 'Formality', 'Maintenance', 'Fit'];
  final options = <String, List<String>>{};
  for (final dimension in dimensions) {
    final values = {
      for (final entry in catalogue)
        if (category == null || entry.category == category)
          if (scopedCollection == null ||
              entry.collections.contains(scopedCollection))
            if (entry.attributes[dimension] case final String value) value,
    }.toList()..sort();
    if (values.isNotEmpty) {
      options[dimension] = values;
    }
  }
  return options;
}

class DiscoverySession extends ChangeNotifier {
  static const int pageSize = 6;

  DiscoverCategoryEntryPoint? entryPoint;
  Category? category;
  String? scopedCollection;
  String? collection;
  String query = '';
  Filters filters = {};
  DiscoveryMode mode = DiscoveryMode.trending;
  bool sample = true;
  UserPersonalizationContextSummary? personalizationContext;
  bool isGuest = false;
  DiscoverCategoryLoadState loadState = DiscoverCategoryLoadState.ready;
  int _visibleLimit = pageSize;
  final Set<String> _saved = {};
  final Set<String> _references = {};

  List<Entry> get results => discover(
    category: category,
    scopedCollection: scopedCollection,
    collection: collection,
    query: query,
    filters: filters,
    mode: mode,
    sample: sample,
    personalizationContext: personalizationContext,
    isGuest: isGuest,
  );

  List<Entry> get visibleResults => results.take(_visibleLimit).toList();
  bool get hasMore => results.length > _visibleLimit;

  List<Entry> get saved => [for (final id in _saved) entriesById[id]!];
  List<Entry> get references => [
    for (final id in _references) entriesById[id]!,
  ];
  bool isSaved(String id) => _saved.contains(id);
  bool hasReference(String id) => _references.contains(id);

  void openEntryPoint(
    DiscoverCategoryEntryPoint point, {
    DiscoveryMode sourceMode = DiscoveryMode.trending,
    UserPersonalizationContextSummary? personalizationContext,
    bool isGuest = false,
  }) {
    entryPoint = point;
    category = point.canonicalCategory;
    scopedCollection = point.scopedCollection;
    collection = null;
    query = '';
    filters = {};
    mode = sourceMode;
    this.personalizationContext = personalizationContext;
    this.isGuest = isGuest;
    _visibleLimit = pageSize;
    loadState = DiscoverCategoryLoadState.ready;
    notifyListeners();
  }

  /// Opens the all-category Trending Now feed using the F02 trending order.
  void openTrending() {
    entryPoint = null;
    category = null;
    scopedCollection = null;
    collection = null;
    query = '';
    filters = {};
    mode = DiscoveryMode.trending;
    _visibleLimit = pageSize;
    loadState = DiscoverCategoryLoadState.ready;
    notifyListeners();
  }

  void switchSubExperience(Category subCategory) {
    if (category == subCategory && scopedCollection == null) return;
    category = subCategory;
    scopedCollection = null;
    collection = null;
    query = '';
    filters = {};
    _visibleLimit = pageSize;
    notifyListeners();
  }

  void loadMore() {
    _visibleLimit += pageSize;
    notifyListeners();
  }

  void setLoadState(DiscoverCategoryLoadState next) {
    loadState = next;
    notifyListeners();
  }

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
    scopedCollection = null;
    collection = null;
    filters = {};
    _visibleLimit = pageSize;
    notifyListeners();
  }

  void selectCollection(String? value) {
    collection = value;
    _visibleLimit = pageSize;
    notifyListeners();
  }

  void search(String value) {
    query = value;
    _visibleLimit = pageSize;
    notifyListeners();
  }

  void selectMode(DiscoveryMode value) {
    mode = value;
    _visibleLimit = pageSize;
    notifyListeners();
  }

  void setSample(bool value) {
    sample = value;
    _visibleLimit = pageSize;
    notifyListeners();
  }

  void apply(Filters next) {
    filters = {
      for (final entry in next.entries)
        if (entry.value.isNotEmpty) entry.key: Set.of(entry.value),
    };
    _visibleLimit = pageSize;
    notifyListeners();
  }

  void clear() {
    query = '';
    collection = null;
    filters = {};
    _visibleLimit = pageSize;
    notifyListeners();
  }
}

Requirement wardrobeStatus(Piece piece) {
  if (sampleProfile.owned.contains(piece.id)) return Requirement.owned;
  if (piece.alternative != null &&
      sampleProfile.owned.contains(piece.alternative)) {
    return Requirement.similar;
  }
  return piece.optional ? Requirement.optional : Requirement.missing;
}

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
