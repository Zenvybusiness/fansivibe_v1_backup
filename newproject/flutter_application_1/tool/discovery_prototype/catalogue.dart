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

enum ReferenceKind {
  knowledge('Style reference'),
  routine('Grooming routine'),
  productType('Generic product reference'),
  outfit('Editorial outfit'),
  complete('Complete appearance');

  const ReferenceKind(this.label);
  final String label;
}

class Visual {
  const Visual(this.asset, this.caption, {this.tile, this.columns = 3});
  final String asset;
  final String caption;
  final int? tile;
  final int columns;
}

class Piece {
  const Piece(this.role, this.id, {this.optional = false, this.alternative});
  final String role;
  final String id;
  final bool optional;
  final String? alternative;
}

class Entry {
  const Entry(
    this.id,
    this.category,
    this.name,
    this.collections,
    this.attributes,
    this.description, {
    this.visuals = const [],
    this.requirements = const [],
    this.knowledge = const {},
    this.related = const [],
    this.variations = const [],
    this.pieces = const [],
    this.kind = ReferenceKind.knowledge,
    this.steps = const [],
  });
  final String id;
  final Category category;
  final String name;
  final List<String> collections;
  final Map<String, String> attributes;
  final String description;
  final List<Visual> visuals;
  final List<String> requirements;
  final Map<String, String> knowledge;
  final List<String> related;
  final List<String> variations;
  final List<Piece> pieces;
  final ReferenceKind kind;
  final List<String> steps;
}

Visual photo(String asset, String caption) => Visual(asset, caption);
Visual componentPhoto(int tile, String caption) =>
    Visual('ui04a-component-references.webp', caption, tile: tile);

Visual editorial(int tile, String caption) =>
    Visual('ui04a-editorial-references.webp', caption, tile: tile, columns: 2);

Visual studio(int tile, String caption) =>
    Visual('ui04a-grooming-references.webp', caption, tile: tile);

Entry hair(
  String id,
  String name,
  List<String> groups,
  String top,
  String texture,
  String sides,
  String finish,
  String direction,
  String upkeep,
  String note, {
  int? tile,
  List<String> variations = const [],
  String volume = 'Controlled',
  String fade = 'None',
  String change = 'Moderate',
}) => Entry(
  id,
  Category.hair,
  name,
  groups,
  {
    'Top length': top,
    'Texture': texture,
    'Sides and back': sides,
    'Styling finish': finish,
    'Direction': direction,
    'Maintenance': upkeep,
    'Fade height': fade,
    'Volume': volume,
    'Occasion': 'Everyday',
    'Change level': change,
  },
  note,
  visuals: [
    if (tile != null) studio(tile, 'Illustrative haircut reference'),
    if (id == 'french-crop')
      editorial(2, 'Separate French crop reference example'),
    if (id == 'tapered-crop')
      editorial(3, 'Illustrative low taper crop reference'),
  ],
  requirements: [
    'Ask how your hairline, growth direction and usual styling routine affect the cut.',
    'Agree on the length in its dry state and on the sides before cutting.',
  ],
  knowledge: {
    'Styling and maintenance': upkeep == 'Low'
        ? 'Start with air-drying or finger styling. Product is optional. Keep the outline tidy as it grows.'
        : 'Set the direction while damp. The time required depends on how readily your hair holds the shape.',
    'Practical limitations':
        'Cowlicks, curl shrinkage and density can change how the reference translates.',
  },
  variations: variations,
  related: [id == 'french-crop' ? 'crew-cut' : 'french-crop'],
);

Entry beard(
  String id,
  String name,
  String group,
  String length,
  String coverage,
  String shape,
  String density,
  String upkeep,
  String note, {
  int? tile,
}) => Entry(
  id,
  Category.beard,
  name,
  [group],
  {
    'Length': length,
    'Coverage': coverage,
    'Shape': shape,
    'Density requirements': density,
    'Growth requirements': coverage,
    'Maintenance': upkeep,
    'Finish': 'Natural',
  },
  note,
  visuals: [if (tile != null) studio(tile, 'Illustrative beard reference')],
  requirements: [
    'Check current growth and density before choosing the outline.',
  ],
  knowledge: {
    'Cheek line':
        'Follow the strongest natural growth and avoid lowering the line before checking both sides.',
    'Neckline':
        'Confirm a comfortable neckline with your barber, then check its shape with your head upright.',
    'Trimming':
        'Start with a longer guard, check symmetry and shorten in small increments.',
  },
  variations: [id == 'boxed-beard' ? 'stubble' : 'boxed-beard'],
);

Entry outfit(
  String id,
  String name,
  List<String> groups,
  String occasion,
  String formality,
  String season,
  String palette,
  String fit,
  String note,
  String image,
  List<Piece> pieces, {
  String silhouette = 'Clean lines',
  String layering = 'Light layer',
  List<String> variations = const [],
}) => Entry(
  id,
  Category.outfits,
  name,
  groups,
  {
    'Aesthetic': groups.first,
    'Occasion': occasion,
    'Formality': formality,
    'Season': season,
    'Palette': palette,
    'Silhouette': silhouette,
    'Fit': fit,
    'Layering': layering,
  },
  note,
  kind: ReferenceKind.outfit,
  visuals: id == 'effortless'
      ? [
          editorial(0, 'Human-worn editorial reference'),
          editorial(1, 'Outfit component flat lay'),
        ]
      : [photo(image, 'Human-worn editorial reference')],
  pieces: pieces,
  variations: variations,
  requirements: [
    'Check the dress code and the way your own pieces fit when worn together.',
  ],
  knowledge: {
    'Colour harmony':
        '$palette gives the outfit a consistent colour direction. Check the pieces together in daylight.',
    'Fit and proportion':
        '$fit pieces and a $silhouette silhouette define this example. Check the trouser break with the shoes on.',
    'Layering and occasions':
        '$layering. Adjust the outer layer to venue, temperature and formality.',
  },
  related: [id == 'effortless' ? 'city-layers' : 'effortless'],
);

Entry look(
  String id,
  String name,
  String occasion,
  String aesthetic,
  String formality,
  String climate,
  String image,
  List<Piece> pieces,
  String note,
) => Entry(
  id,
  Category.fullLooks,
  name,
  [occasion, if (occasion == 'Date') 'Evening'],
  {
    'Occasion': occasion,
    'Aesthetic': aesthetic,
    'Formality': formality,
    'Climate': climate,
    'Change level': 'Moderate',
    'Preparation requirements': 'Fit check',
  },
  note,
  kind: ReferenceKind.complete,
  visuals: [photo(image, 'Complete appearance inspiration')],
  pieces: pieces,
  requirements: [
    'Confirm the venue and dress code before adapting this example.',
  ],
  steps: [
    'Lay out the outfit and check all pieces together.',
    'Test fit and movement in your shoes.',
    'Prepare hair and grooming with products you already tolerate.',
  ],
  related: [id == 'interview-ready' ? 'work-ready' : 'interview-ready'],
);

const _componentTiles = {
  'oxford-shirt': 0,
  'straight-trousers': 1,
  'cream-tee': 2,
  'brown-loafers': 3,
  'plain-oxfords': 4,
  'canvas-trainers': 5,
  'leather-watch': 6,
  'round-frames': 7,
  'canvas-tote': 8,
};

Entry piece(
  String id,
  Category category,
  String name,
  String group,
  Map<String, String> attributes,
  String note, {
  String? image,
  required Map<String, String> guidance,
  List<String> related = const ['effortless'],
}) => Entry(
  id,
  category,
  name,
  [group],
  attributes,
  note,
  knowledge: guidance,
  visuals: [
    if (_componentTiles[id] case final int tile)
      componentPhoto(tile, 'Illustrative component reference')
    else if (image != null)
      photo(image, 'Related editorial reference'),
  ],
  requirements: [
    'Check fit, construction and care details on the actual piece.',
  ],
  related: related,
);

Entry grooming(
  String id,
  String name,
  String group,
  Map<String, String> attributes,
  String note, {
  required ReferenceKind kind,
  int? tile,
  List<String> steps = const [],
  List<Piece> pieces = const [],
  List<String> related = const [],
}) => Entry(
  id,
  Category.grooming,
  name,
  [group],
  attributes,
  note,
  kind: kind,
  visuals: [
    if (tile != null) studio(tile, 'Illustrative product-type reference'),
  ],
  requirements: [
    'Follow the actual label. Stop using a product if irritation develops.',
  ],
  knowledge: {
    'Use and precautions':
        'Introduce unfamiliar products one at a time. Ingredient and strength claims require a specific verified label.',
  },
  steps: steps,
  pieces: pieces,
  related: related,
);

const refinement = [
  Piece('Shirt', 'oxford-shirt', alternative: 'cream-tee'),
  Piece('Trousers', 'straight-trousers'),
  Piece('Shoes', 'brown-loafers', alternative: 'canvas-trainers'),
  Piece('Watch', 'leather-watch', optional: true),
];

final List<Entry> catalogue = List.unmodifiable([
  hair(
    'french-crop',
    'Textured French Crop',
    ['Crops & Fringes', 'Fades & Tapers'],
    'Short',
    'Straight or wavy',
    'Short sides',
    'Matte',
    'Forward',
    'Low',
    'A soft, broken fringe keeps a short crop relaxed.',
    tile: 0,
    fade: 'Low',
    variations: ['caesar', 'tapered-crop'],
  ),
  hair(
    'tapered-crop',
    'Low Taper Crop',
    ['Fades & Tapers', 'Crops & Fringes'],
    'Medium',
    'Wavy',
    'Short sides',
    'Natural',
    'Forward',
    'Low',
    'A soft taper follows the edges while retaining the top.',
    fade: 'Low',
    variations: ['french-crop'],
  ),
  hair(
    'caesar',
    'Soft Caesar',
    ['Crops & Fringes'],
    'Short',
    'Straight',
    'Scissor cut',
    'Natural',
    'Forward',
    'Low',
    'A short, even fringe paired with a less exposed side profile.',
  ),
  hair(
    'side-part',
    'Classic Side Part',
    ['Parted Styles'],
    'Medium',
    'Straight',
    'Scissor cut',
    'Satin',
    'Sideward',
    'Medium',
    'A deliberate part gives the top a clear direction.',
  ),
  hair(
    'quiff',
    'Brushed Quiff',
    ['Quiffs & Volume'],
    'Long',
    'Wavy',
    'Short sides',
    'Matte',
    'Upward',
    'High',
    'The front rises away from the forehead with length through the top.',
    volume: 'High',
  ),
  hair(
    'buzz',
    'Even Buzz Cut',
    ['Buzz & Crew Cuts'],
    'Very short',
    'Any texture',
    'Clipper cut',
    'Natural',
    'Natural growth',
    'Low',
    'A uniform clipper length shows the head shape and hairline.',
    tile: 1,
    change: 'High',
  ),
  hair(
    'crew-cut',
    'Rounded Crew Cut',
    ['Buzz & Crew Cuts', 'Fades & Tapers'],
    'Short',
    'Straight',
    'Clipper cut',
    'Natural',
    'Upward',
    'Low',
    'A little extra length through the front softens the clipper outline.',
  ),
  hair(
    'flow',
    'Soft Layered Flow',
    ['Flow & Layers', 'Parted Styles'],
    'Long',
    'Wavy',
    'Scissor cut',
    'Natural',
    'Back',
    'Medium',
    'Layers let medium-length waves move away from the face.',
    tile: 2,
    volume: 'Full',
  ),
  hair(
    'undercut',
    'Disconnected Undercut',
    ['Undercuts'],
    'Long',
    'Straight',
    'Short sides',
    'Satin',
    'Back',
    'High',
    'A strong separation sets the top apart from the sides.',
    change: 'High',
  ),
  hair(
    'shag',
    'Short Modern Shag',
    ['Mullets & Shags', 'Flow & Layers'],
    'Medium',
    'Wavy',
    'Scissor cut',
    'Natural',
    'Forward',
    'Medium',
    'Feathered layers create texture at the temples and crown.',
  ),
  hair(
    'mullet',
    'Soft Tapered Mullet',
    ['Mullets & Shags', 'Fades & Tapers'],
    'Medium',
    'Wavy',
    'Short sides',
    'Natural',
    'Forward',
    'Medium',
    'Short temple sections leave more length at the back.',
    fade: 'Low',
  ),
  hair(
    'curly-fringe',
    'Open Curly Fringe',
    ['Crops & Fringes', 'Quiffs & Volume'],
    'Medium',
    'Curly',
    'Scissor cut',
    'Natural',
    'Forward',
    'Medium',
    'An open fringe leaves room for the curl to settle in its own shape.',
    volume: 'Full',
  ),
  outfit(
    'effortless',
    'Effortless Refinement',
    ['Smart Casual', 'Minimal'],
    'Interview',
    'Smart casual',
    'Spring',
    'Warm neutrals',
    'Relaxed tailored',
    'Quiet neutrals and clean proportions make this an adaptable starting point.',
    'wp4_inspiration_weekend_640.webp',
    refinement,
    variations: ['city-layers'],
  ),
  outfit(
    'city-layers',
    'City Layers',
    ['Classic', 'Minimal'],
    'Work',
    'Smart casual',
    'Autumn',
    'Warm neutrals',
    'Straight',
    'A clean coat line frames a tonal base.',
    'wp1_city_layers_v1_768.webp',
    [const Piece('Coat', 'wool-coat'), ...refinement],
    variations: ['effortless'],
  ),
  outfit(
    'street-uniform',
    'Weekend Street Uniform',
    ['Streetwear'],
    'Weekend',
    'Casual',
    'Autumn',
    'Indigo',
    'Relaxed',
    'Denim and a simple neckline keep the silhouette informal.',
    'editorial_look_streetwear.jpg',
    [
      const Piece('Jeans', 'straight-jeans'),
      const Piece('Shoes', 'canvas-trainers'),
    ],
  ),
  outfit(
    'court-side',
    'Court-Side Layers',
    ['Sporty'],
    'Everyday',
    'Casual',
    'Spring',
    'Green and cream',
    'Relaxed',
    'Easy layers work with a flexible trainer.',
    'wp4_silhouette_a_640.webp',
    [const Piece('Knit', 'knit-polo'), const Piece('Shoes', 'canvas-trainers')],
  ),
  outfit(
    'courtyard',
    'Courtyard Fusion',
    ['Heritage', 'Traditional'],
    'Wedding',
    'Festive',
    'Summer',
    'Ivory and navy',
    'Straight',
    'An ivory kurta sits comfortably under a contemporary layer.',
    'wp4_inspiration_fusion_640.webp',
    [
      const Piece('Kurta', 'ivory-kurta'),
      const Piece('Trousers', 'straight-trousers'),
      const Piece('Shoes', 'brown-loafers'),
    ],
  ),
  outfit(
    'quiet-classic',
    'Quiet Classic',
    ['Classic'],
    'Evening',
    'Formal',
    'Winter',
    'Charcoal',
    'Tailored',
    'A dark tailored base leaves room for subtle texture.',
    'discover_look_modern_classics.jpg',
    [const Piece('Coat', 'wool-coat'), const Piece('Shoes', 'plain-oxfords')],
  ),
  outfit(
    'coastal',
    'Coastal Neutrals',
    ['Minimal'],
    'Date',
    'Casual',
    'Summer',
    'Warm neutrals',
    'Relaxed',
    'Soft colours keep a simple summer outfit cohesive.',
    'wp1_soft_contrast_v2_768.webp',
    [const Piece('Top', 'cream-tee'), const Piece('Shoes', 'flat-sandals')],
    layering: 'Unlayered',
  ),
  outfit(
    'modern-kurta',
    'Modern Kurta Layers',
    ['Traditional', 'Heritage'],
    'Celebration',
    'Festive',
    'Spring',
    'Cream and earth',
    'Straight',
    'Use a restrained palette to bring a traditional piece into a layered look.',
    'wp2_courtyard_celebration_v1_768.webp',
    [
      const Piece('Kurta', 'ivory-kurta'),
      const Piece('Shoes', 'brown-loafers'),
    ],
  ),
  beard(
    'boxed-beard',
    'Short Boxed Beard',
    'Boxed',
    'Short',
    'Cheeks and jaw',
    'Defined edges',
    'Even cheek growth',
    'Medium',
    'A short beard with a deliberate cheek line and shaped jaw.',
    tile: 3,
  ),
  beard(
    'stubble',
    'Even Stubble',
    'Stubble',
    'Very short',
    'Cheeks and jaw',
    'Natural outline',
    'Even growth helps',
    'Low',
    'Keep short growth at an even length without defining sharp edges.',
    tile: 4,
  ),
  beard(
    'full-beard',
    'Rounded Full Beard',
    'Full Beard',
    'Long',
    'Full coverage',
    'Rounded',
    'Full chin and cheek growth',
    'High',
    'A rounded silhouette keeps longer growth soft around the jaw.',
    tile: 5,
  ),
  beard(
    'goatee',
    'Soft Goatee',
    'Goatee',
    'Short',
    'Chin and lip',
    'Rounded chin',
    'Chin and lip growth',
    'Medium',
    'Keep length focused around the mouth and chin.',
  ),
  beard(
    'mustache',
    'Natural Chevron',
    'Mustache',
    'Medium',
    'Upper lip',
    'Broad',
    'Upper-lip density',
    'Medium',
    'Follow the natural width of upper-lip growth.',
  ),
  beard(
    'clean-shaven',
    'Clean Shaven',
    'Clean Shaven',
    'None',
    'None',
    'Natural jaw',
    'None',
    'Medium',
    'A clean outline with no visible beard length.',
  ),
  grooming(
    'morning-care',
    'Simple Morning Skin Care',
    'Skin Care',
    {
      'Routine type': 'Morning',
      'Purpose': 'Basic care',
      'Preferences': 'Minimal steps',
    },
    'A short routine centred on cleansing, comfortable hydration and daytime protection.',
    kind: ReferenceKind.routine,
    tile: 6,
    steps: [
      'Cleanse gently or rinse as appropriate for your skin.',
      'Apply a moisturizer you already tolerate.',
      'Use sunscreen according to its actual label for daytime exposure.',
    ],
    pieces: [const Piece('Cleanser reference', 'gentle-cleanser')],
  ),
  grooming(
    'gentle-cleanser',
    'Gentle Cleanser Reference',
    'Skin Care',
    {
      'Product type': 'Cleanser',
      'Purpose': 'Cleansing',
      'Concern': 'Dry feeling',
    },
    'A generic rinse-off cleanser reference for comparing product labels.',
    kind: ReferenceKind.productType,
    tile: 6,
    related: ['morning-care'],
  ),
  grooming(
    'wash-day',
    'Light Wash Day',
    'Hair Care',
    {
      'Routine type': 'Wash day',
      'Purpose': 'Cleansing',
      'Preferences': 'Low effort',
    },
    'A basic wash and dry routine that leaves room for natural texture.',
    kind: ReferenceKind.routine,
    tile: 7,
    steps: [
      'Cleanse the scalp with a familiar shampoo.',
      'Condition lengths if needed.',
      'Blot dry and let the hair settle before styling.',
    ],
  ),
  grooming(
    'beard-brush',
    'Beard Brushing Routine',
    'Beard Care',
    {
      'Routine type': 'Daily',
      'Purpose': 'Detangling',
      'Preferences': 'Low effort',
    },
    'A light brushing routine to lay longer growth in a consistent direction.',
    kind: ReferenceKind.routine,
    steps: [
      'Check for tangles.',
      'Brush gently in the growth direction.',
      'Check the outline in natural light.',
    ],
    related: ['boxed-beard'],
  ),
  grooming(
    'body-wash',
    'Body Wash Reference',
    'Body Care',
    {
      'Product type': 'Body wash',
      'Purpose': 'Cleansing',
      'Preferences': 'Simple routine',
    },
    'An example product type for a rinse-off body care routine.',
    kind: ReferenceKind.productType,
  ),
  grooming(
    'light-fragrance',
    'Light Fragrance Reference',
    'Fragrance',
    {'Product type': 'Fragrance', 'Purpose': 'Scent', 'Preferences': 'Subtle'},
    'A generic fragrance reference for checking concentration and application directions.',
    kind: ReferenceKind.productType,
    tile: 8,
  ),
  look(
    'interview-ready',
    'Interview Ready',
    'Interview',
    'Classic',
    'Smart casual',
    'Temperate',
    'ui04a-interview-ready.webp',
    [
      const Piece('Hair', 'french-crop'),
      const Piece('Beard', 'boxed-beard', optional: true),
      const Piece('Grooming', 'morning-care'),
      const Piece('Outfit', 'effortless'),
      const Piece('Footwear', 'brown-loafers'),
      const Piece('Accessory', 'leather-watch', optional: true),
    ],
    'A composed set of appearance references for a workplace introduction.',
  ),
  look(
    'work-ready',
    'Quiet Workday',
    'Work',
    'Minimal',
    'Smart casual',
    'Cool',
    'wp1_city_layers_v1_768.webp',
    [const Piece('Outfit', 'city-layers'), const Piece('Hair', 'side-part')],
    'Light structure for an ordinary office day.',
  ),
  look(
    'everyday-ready',
    'Everyday Ease',
    'Everyday',
    'Sporty',
    'Casual',
    'Mild',
    'wp4_silhouette_a_640.webp',
    [const Piece('Outfit', 'court-side'), const Piece('Hair', 'crew-cut')],
    'An unstructured appearance for a day on the move.',
  ),
  look(
    'date-ready',
    'After Hours',
    'Date',
    'Minimal',
    'Casual',
    'Warm',
    'wp1_soft_contrast_v2_768.webp',
    [
      const Piece('Outfit', 'coastal'),
      const Piece('Grooming', 'light-fragrance', optional: true),
    ],
    'Soft texture and a simple palette for an informal evening.',
  ),
  look(
    'wedding-ready',
    'Courtyard Guest',
    'Wedding',
    'Heritage',
    'Festive',
    'Warm',
    'wp2_courtyard_celebration_v1_768.webp',
    [
      const Piece('Outfit', 'courtyard'),
      const Piece('Footwear', 'brown-loafers'),
    ],
    'An occasion reference built around an ivory kurta.',
  ),
  ...clothing,
  ...footwear,
  ...accessories,
]);

final clothing = [
  piece(
    'oxford-shirt',
    Category.clothing,
    'Relaxed Oxford Shirt',
    'Shirts',
    {
      'Garment type': 'Shirt',
      'Subtype': 'Oxford',
      'Fit': 'Relaxed fit',
      'Fabric': 'Cotton',
      'Colour': 'White',
      'Pattern': 'Solid',
      'Silhouette': 'Straight',
    },
    'A stable weave gives a relaxed shirt a clean outline.',
    image: 'discover_cat_clothing.jpg',
    guidance: {
      'Coordination': 'Wear with straight trousers or dark jeans.',
      'Care': 'Check the label and reshape the collar after washing.',
    },
  ),
  piece(
    'cream-tee',
    Category.clothing,
    'Cream Crewneck Tee',
    'T-shirts',
    {
      'Garment type': 'T-shirt',
      'Fit': 'Regular',
      'Fabric': 'Cotton jersey',
      'Colour': 'Cream',
      'Pattern': 'Solid',
    },
    'A plain crew neckline makes a quiet base layer.',
    guidance: {
      'Coordination': 'Layer under an overshirt or knit.',
      'Care': 'Follow the label and air-dry if appropriate.',
    },
  ),
  piece(
    'straight-trousers',
    Category.clothing,
    'Straight Tailored Trousers',
    'Trousers',
    {
      'Garment type': 'Trousers',
      'Fit': 'Straight',
      'Fabric': 'Wool blend',
      'Colour': 'Charcoal',
      'Silhouette': 'Straight',
    },
    'A straight leg makes the relationship between hem and shoe easy to assess.',
    guidance: {
      'Proportion': 'Check the hem with both loafers and trainers.',
      'Care': 'Use the garment label for washing and pressing.',
    },
  ),
  piece(
    'straight-jeans',
    Category.clothing,
    'Straight Indigo Jeans',
    'Jeans',
    {
      'Garment type': 'Jeans',
      'Fit': 'Straight',
      'Fabric': 'Denim',
      'Colour': 'Indigo',
    },
    'A clean denim line works with low-volume shoes.',
    guidance: {'Care': 'Follow the label and wash with similar colours.'},
  ),
  piece(
    'knit-polo',
    Category.clothing,
    'Sage Knit Polo',
    'Knitwear',
    {
      'Garment type': 'Polo',
      'Fit': 'Regular',
      'Fabric': 'Cotton knit',
      'Colour': 'Sage',
    },
    'A soft collar adds shape without a rigid shirt front.',
    guidance: {'Care': 'Check the label and dry flat if required.'},
  ),
  piece(
    'wool-coat',
    Category.clothing,
    'Oat Wool Coat',
    'Outerwear',
    {
      'Garment type': 'Coat',
      'Fit': 'Relaxed fit',
      'Fabric': 'Wool',
      'Colour': 'Oat',
      'Silhouette': 'Long line',
    },
    'A long outer layer keeps a tonal outfit connected.',
    image: 'discover_item_wool_coat.jpg',
    guidance: {
      'Layering': 'Leave room for a knit or shirt underneath.',
      'Care': 'Follow the care label and air between wears.',
    },
    related: ['city-layers', 'quiet-classic'],
  ),
  piece(
    'ivory-kurta',
    Category.clothing,
    'Ivory Mandarin Kurta',
    'Traditional',
    {
      'Garment type': 'Kurta',
      'Fit': 'Straight',
      'Fabric': 'Cotton',
      'Colour': 'Ivory',
    },
    'A simple neckline lets the long garment line lead.',
    guidance: {'Coordination': 'Pair with narrow or straight trousers.'},
    related: ['courtyard', 'modern-kurta'],
  ),
  piece(
    'navy-overshirt',
    Category.clothing,
    'Navy Overshirt',
    'Outerwear',
    {
      'Garment type': 'Overshirt',
      'Fit': 'Relaxed fit',
      'Fabric': 'Cotton twill',
      'Colour': 'Navy',
      'Pattern': 'Solid',
    },
    'A midweight layer between a shirt and a jacket.',
    guidance: {
      'Coordination': 'Leave open over a plain knit or tee.',
      'Care': 'Check the label before pressing.',
    },
  ),
];

Entry shoe(
  String id,
  String name,
  String group,
  String material,
  String colour,
  String closure,
  String formality,
  String description, {
  String? image,
}) => piece(
  id,
  Category.footwear,
  name,
  group,
  {
    'Footwear type': group,
    'Occasion': formality,
    'Material': material,
    'Colour': colour,
    'Closure': closure,
    'Formality': formality,
  },
  description,
  image: image,
  guidance: {
    'Fit and coordination':
        'Walk in both shoes and check heel movement, toe room and trouser break. Fit can vary by maker.',
    'Construction and care':
        'Inspect the actual sole and upper. Follow material-specific instructions and air between wears.',
  },
);

final footwear = [
  shoe(
    'canvas-trainers',
    'Low-Profile Trainers',
    'Sneakers',
    'Canvas',
    'Cream',
    'Lace-up',
    'Casual',
    'A low sole keeps the trouser hem in view.',
    image: 'discover_item_samba.jpg',
  ),
  shoe(
    'brown-loafers',
    'Brown Penny Loafers',
    'Loafers',
    'Leather',
    'Brown',
    'Slip-on',
    'Smart casual',
    'A quiet slip-on shape that pairs easily with straight trousers.',
  ),
  shoe(
    'plain-derbies',
    'Plain-Toe Derbies',
    'Derbies',
    'Leather',
    'Black',
    'Open lacing',
    'Smart casual',
    'Open lacing gives the upper an adaptable opening.',
  ),
  shoe(
    'plain-oxfords',
    'Cap-Toe Oxfords',
    'Oxfords',
    'Leather',
    'Black',
    'Closed lacing',
    'Formal',
    'A closed-laced shape for more formal clothing.',
  ),
  shoe(
    'suede-boots',
    'Suede Chukka Boots',
    'Boots',
    'Suede',
    'Brown',
    'Lace-up',
    'Casual',
    'A short shaft pairs naturally with straight-leg denim.',
  ),
  shoe(
    'flat-sandals',
    'Two-Strap Sandals',
    'Sandals',
    'Leather',
    'Tan',
    'Buckle',
    'Casual',
    'An open foot shape that works with summer fabrics.',
  ),
];

final accessories = [
  piece(
    'leather-watch',
    Category.accessories,
    'Leather-Strap Watch',
    'Watches',
    {
      'Type': 'Watch',
      'Material': 'Leather strap',
      'Shape': 'Round dial',
      'Colour': 'Brown',
      'Aesthetic': 'Classic',
      'Size': 'Compact dial',
    },
    'A simple dial is a quiet accent to tailored layers.',
    image: 'discover_cat_accessories.jpg',
    guidance: {
      'Proportion': 'Check whether the case sits flat under a sleeve.',
      'Care': 'Keep the strap dry and follow the watch instructions.',
    },
  ),
  piece(
    'round-frames',
    Category.accessories,
    'Round Acetate Frames',
    'Eyewear',
    {
      'Type': 'Eyewear',
      'Material': 'Acetate',
      'Shape': 'Round',
      'Colour': 'Brown',
      'Size': 'Check bridge width',
    },
    'A curved frame adds a soft line around the eyes.',
    guidance: {
      'Fit':
          'Check bridge contact, temple length and lens needs with an optician.',
    },
  ),
  piece(
    'silver-ring',
    Category.accessories,
    'Plain Silver-Tone Ring',
    'Jewellery',
    {
      'Type': 'Ring',
      'Material': 'Metal',
      'Shape': 'Band',
      'Colour': 'Silver',
      'Aesthetic': 'Minimal',
      'Size': 'Check band size',
    },
    'A plain band keeps shine concentrated in one small detail.',
    guidance: {
      'Care': 'Use the care instructions for the actual metal and finish.',
    },
  ),
  piece(
    'canvas-tote',
    Category.accessories,
    'Structured Canvas Tote',
    'Bags',
    {
      'Type': 'Tote',
      'Material': 'Canvas',
      'Shape': 'Rectangular',
      'Colour': 'Cream',
      'Size': 'Check capacity',
    },
    'A straight-sided carryall fits an understated everyday outfit.',
    guidance: {
      'Proportion': 'Check strap drop and capacity with your usual load.',
    },
  ),
  piece(
    'leather-belt',
    Category.accessories,
    'Slim Leather Belt',
    'Belts',
    {
      'Type': 'Belt',
      'Material': 'Leather',
      'Shape': 'Rectangular buckle',
      'Colour': 'Brown',
      'Size': 'Check loop width',
    },
    'A small buckle gives a clean break across the waist.',
    guidance: {'Fit': 'Match the belt width to your trouser loops.'},
  ),
  piece(
    'cotton-cap',
    Category.accessories,
    'Unstructured Cotton Cap',
    'Headwear',
    {
      'Type': 'Cap',
      'Material': 'Cotton',
      'Shape': 'Soft crown',
      'Colour': 'Olive',
      'Aesthetic': 'Casual',
      'Size': 'Adjustable',
    },
    'A soft crown sits comfortably with casual layers.',
    guidance: {'Care': 'Check whether the brim is washable before cleaning.'},
  ),
];

final entriesById = {for (final entry in catalogue) entry.id: entry};
