/// Canonical Discover 2.0 category taxonomy and customer-facing
/// Explore by Category entry-point mapping (D03-R1).
enum Category {
  hair(
    'Hair',
    [
      'All Styles',
      'Fades & Tapers',
      'Crops & Fringes',
      'Quiffs & Volume',
      'Parted Styles',
      'Buzz & Crew Cuts',
      'Flow & Layers',
      'Undercuts',
      'Mullets & Shags',
    ],
    [
      'Top length',
      'Texture',
      'Sides and back',
      'Fade height',
      'Styling finish',
      'Direction',
      'Volume',
      'Maintenance',
      'Occasion',
      'Change level',
    ],
  ),
  outfits(
    'Outfits',
    [
      'All',
      'Minimal',
      'Streetwear',
      'Smart Casual',
      'Classic',
      'Sporty',
      'Heritage',
      'Traditional',
    ],
    [
      'Aesthetic',
      'Occasion',
      'Formality',
      'Season',
      'Palette',
      'Silhouette',
      'Fit',
      'Layering',
      'Budget',
    ],
  ),
  beard(
    'Beard',
    [
      'All',
      'Stubble',
      'Boxed',
      'Full Beard',
      'Goatee',
      'Mustache',
      'Clean Shaven',
    ],
    [
      'Length',
      'Coverage',
      'Shape',
      'Density requirements',
      'Growth requirements',
      'Maintenance',
      'Finish',
    ],
  ),
  grooming(
    'Grooming',
    ['All', 'Skin Care', 'Hair Care', 'Beard Care', 'Body Care', 'Fragrance'],
    [
      'Product type',
      'Routine type',
      'Purpose',
      'Concern',
      'Verified ingredients',
      'Preferences',
      'Budget',
    ],
  ),
  fullLooks(
    'Full Looks',
    ['All', 'Everyday', 'Work', 'Interview', 'Date', 'Wedding', 'Evening'],
    [
      'Occasion',
      'Aesthetic',
      'Formality',
      'Climate',
      'Change level',
      'Budget',
      'Preparation requirements',
    ],
  ),
  clothing(
    'Clothing',
    [
      'All',
      'Shirts',
      'T-shirts',
      'Trousers',
      'Jeans',
      'Knitwear',
      'Outerwear',
      'Traditional',
    ],
    [
      'Garment type',
      'Subtype',
      'Fit',
      'Silhouette',
      'Fabric',
      'Colour',
      'Pattern',
      'Size',
      'Brand',
      'Verified price',
    ],
  ),
  footwear(
    'Footwear',
    ['All', 'Sneakers', 'Loafers', 'Derbies', 'Oxfords', 'Boots', 'Sandals'],
    [
      'Footwear type',
      'Occasion',
      'Formality',
      'Material',
      'Colour',
      'Size',
      'Closure',
      'Verified price',
    ],
  ),
  accessories(
    'Accessories',
    ['All', 'Watches', 'Eyewear', 'Jewellery', 'Bags', 'Belts', 'Headwear'],
    [
      'Type',
      'Material',
      'Shape',
      'Colour',
      'Aesthetic',
      'Size',
      'Verified price',
    ],
  );

  const Category(this.label, this.collections, this.filters);
  final String label;
  final List<String> collections;
  final List<String> filters;
}

/// The ten visible customer-facing entry points in Explore by Category,
/// mapped to the canonical Discover 2.0 [Category] taxonomy without creating
/// duplicate knowledge entities.
enum DiscoverCategoryEntryPoint {
  clothing(
    label: 'Clothing',
    subtitle: 'Garments, fits, fabrics & layering pieces',
    canonicalCategory: Category.clothing,
    assetPath: 'assets/images/discover_cat_clothing.jpg',
  ),
  sneakers(
    label: 'Sneakers',
    subtitle: 'Court, runner & everyday trainer references',
    canonicalCategory: Category.footwear,
    scopedCollection: 'Sneakers',
    assetPath: 'assets/images/discover_cat_sneakers.jpg',
  ),
  hairstyles(
    label: 'Hairstyles',
    subtitle: 'Haircuts, fades, barber instructions & suitability',
    canonicalCategory: Category.hair,
    assetPath: 'assets/images/discover_cat_hairstyles.jpg',
  ),
  beards(
    label: 'Beards',
    subtitle: 'Beard shapes, contours, density & maintenance',
    canonicalCategory: Category.beard,
    assetPath: 'assets/images/discover_cat_beards.jpg',
  ),
  accessories(
    label: 'Accessories',
    subtitle: 'Watches, eyewear, bags, belts & finishing pieces',
    canonicalCategory: Category.accessories,
    assetPath: 'assets/images/discover_cat_accessories.jpg',
  ),
  outfits(
    label: 'Outfits',
    subtitle: 'Coordinated ensembles & complete-look pairings',
    canonicalCategory: Category.outfits,
    assetPath: 'assets/images/editorial_look_streetwear.jpg',
    subExperiences: [Category.outfits, Category.fullLooks],
  ),
  grooming(
    label: 'Grooming',
    subtitle: 'Skin & hair routines, haircuts & beard shapes',
    canonicalCategory: Category.grooming,
    assetPath: 'assets/images/discover_cat_grooming.jpg',
    subExperiences: [Category.grooming, Category.hair, Category.beard],
  ),
  bags(
    label: 'Bags',
    subtitle: 'Totes, briefcases & everyday carry silhouettes',
    canonicalCategory: Category.accessories,
    scopedCollection: 'Bags',
    assetPath: 'assets/images/discover_cat_bags.jpg',
  ),
  watches(
    label: 'Watches',
    subtitle: 'Dress, field & minimalist dial references',
    canonicalCategory: Category.accessories,
    scopedCollection: 'Watches',
    assetPath: 'assets/images/discover_cat_watches.jpg',
  ),
  jewelry(
    label: 'Jewelry',
    subtitle: 'Rings, chains & understated metal accents',
    canonicalCategory: Category.accessories,
    scopedCollection: 'Jewellery',
    assetPath: 'assets/images/discover_cat_jewelry.jpg',
  );

  const DiscoverCategoryEntryPoint({
    required this.label,
    required this.subtitle,
    required this.canonicalCategory,
    required this.assetPath,
    this.scopedCollection,
    this.subExperiences = const [],
  });

  final String label;
  final String subtitle;
  final Category canonicalCategory;
  final String assetPath;

  /// When non-null, enforces strict sub-category isolation (e.g., Sneakers
  /// within [Category.footwear], or Bags/Watches/Jewelry within
  /// [Category.accessories]).
  final String? scopedCollection;

  /// Optional related canonical experiences reachable via scoped navigation
  /// inside this entry point (e.g., Hair & Beard inside Grooming, Full Looks
  /// inside Outfits).
  final List<Category> subExperiences;

  static DiscoverCategoryEntryPoint? fromLabel(String label) {
    final normalized = label.trim().toLowerCase();
    for (final value in values) {
      if (value.label.toLowerCase() == normalized) return value;
    }
    return null;
  }
}
