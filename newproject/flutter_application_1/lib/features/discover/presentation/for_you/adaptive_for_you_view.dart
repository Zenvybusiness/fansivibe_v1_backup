import 'package:fansivibe/features/discover/discover.dart';
import 'package:fansivibe/features/discover/domain/discover_2_session.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:fansivibe/features/discover/presentation/look_details_screen.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discover_widgets.dart';
import 'package:fansivibe/features/discover/presentation/widgets/product_offer_comparison_sheet.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:flutter/material.dart';

/// Isolated adaptive For You prototype (D05-B) reusing F02/F12/F13 contracts.
///
/// Strictly separates:
/// - `GET /v1/discovery/for-you` (UserState preferences + Wardrobe affinity)
/// - `GET /v1/looks/for-you` (SavedLookRepository +0.03 boost, no double-counting)
/// - `GET /v1/discovery/looks/complete` (Wardrobe-aware complete looks)
///
/// Never uses unavailable trend-demand signals or deferred style-goal weights.
class AdaptiveForYouView extends StatefulWidget {
  const AdaptiveForYouView({
    required this.repository,
    this.searchQuery = '',
    this.onResetFilters,
    this.isPrototypeDemo = false,
    this.prototypeStateLabel,
    this.onSignInTap,
    super.key,
  });

  final DiscoverRepository repository;
  final String searchQuery;
  final VoidCallback? onResetFilters;
  final bool isPrototypeDemo;
  final String? prototypeStateLabel;
  final VoidCallback? onSignInTap;

  @override
  State<AdaptiveForYouView> createState() => _AdaptiveForYouViewState();
}

class _AdaptiveForYouViewState extends State<AdaptiveForYouView> {
  final DiscoverySession _categorySession = DiscoverySession();

  bool _loading = true;
  DiscoverFailure? _failure;

  ForYouDiscoveryResponse? _discoveryResponse;
  ForYouFeedPage? _savedLookFeed;
  CompleteLooksDiscoveryResponse? _completeLooks;

  String? _selectedCategoryFilter;
  double? _selectedMaxBudget;
  final Set<String> _savedProductIds = {};
  final Set<String> _dismissedProductIds = {};
  final Set<String> _expandedExplanations = {};

  int _requestEpoch = 0;

  @override
  void initState() {
    super.initState();
    AuthSession.authVersion.addListener(_onAuthChanged);
    _load();
  }

  @override
  void didUpdateWidget(covariant AdaptiveForYouView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.repository != widget.repository ||
        oldWidget.prototypeStateLabel != widget.prototypeStateLabel) {
      _savedProductIds.clear();
      _dismissedProductIds.clear();
      _expandedExplanations.clear();
      _selectedCategoryFilter = null;
      _selectedMaxBudget = null;
      _load();
    } else if (oldWidget.searchQuery != widget.searchQuery) {
      _load();
    }
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAuthChanged);
    _categorySession.dispose();
    super.dispose();
  }

  void _onAuthChanged() {
    if (!mounted) return;
    _discoveryResponse = null;
    _savedLookFeed = null;
    _completeLooks = null;
    _savedProductIds.clear();
    _dismissedProductIds.clear();
    _expandedExplanations.clear();
    _selectedCategoryFilter = null;
    _selectedMaxBudget = null;
    _load();
  }

  Future<void> _load() async {
    final authEpoch = AuthSession.authVersion.value;
    final reqEpoch = ++_requestEpoch;
    final guest = isGuestUser || !AuthSession.isAuthenticated;

    setState(() {
      _loading = true;
      _failure = null;
    });

    final trimmedQuery = widget.searchQuery.trim();
    final forYouFuture = widget.repository.getForYouRecommendations(
      q: trimmedQuery.isEmpty ? null : trimmedQuery,
      categories: _selectedCategoryFilter == null
          ? null
          : [_selectedCategoryFilter!],
      maxPrice: _selectedMaxBudget,
      includeSynthetic: widget.isPrototypeDemo,
      isGuest: guest,
    );

    final Future<ForYouFeedResult> lookFeedFuture = guest
        ? Future.value(
            const ForYouFeedResult.page(
              ForYouFeedPage(
                items: [],
                nextCursor: null,
                hasMore: false,
                personalized: false,
              ),
            ),
          )
        : widget.repository.getForYouFeed(limit: 4);

    final Future<CompleteLooksDiscoveryResult> completeLooksFuture = guest
        ? Future.value(
            const CompleteLooksDiscoveryResult.failure(
              DiscoverFailure.unauthorized,
            ),
          )
        : widget.repository.getCompleteLooks(
            limit: 4,
            allowWardrobe: true,
            includeSynthetic: widget.isPrototypeDemo,
          );

    final results = await Future.wait<Object>([
      forYouFuture,
      lookFeedFuture,
      completeLooksFuture,
    ]);

    if (!mounted ||
        authEpoch != AuthSession.authVersion.value ||
        reqEpoch != _requestEpoch) {
      return;
    }

    final forYouResult = results[0] as ForYouDiscoveryResult;
    final lookFeedResult = results[1] as ForYouFeedResult;
    final completeLooksResult = results[2] as CompleteLooksDiscoveryResult;

    setState(() {
      _loading = false;
      if (forYouResult.isSuccess && forYouResult.response != null) {
        _discoveryResponse = forYouResult.response;
      } else {
        _discoveryResponse = null;
        _failure = forYouResult.failure;
      }
      _savedLookFeed = lookFeedResult.isPage ? lookFeedResult.page : null;
      _completeLooks = completeLooksResult.isSuccess
          ? completeLooksResult.response
          : null;
    });
  }

  void _toggleSaveProduct(ProductRecommendationItem item) {
    if (isGuestUser || !AuthSession.isAuthenticated) {
      if (widget.onSignInTap != null) {
        widget.onSignInTap!();
      } else {
        promptGuestSignIn(
          context,
          action: 'Sign in to save items. Browsing stays free.',
        );
      }
      return;
    }
    final nowSaved = !_savedProductIds.contains(item.id);
    setState(() {
      if (nowSaved) {
        _savedProductIds.add(item.id);
      } else {
        _savedProductIds.remove(item.id);
      }
    });
    final now = DateTime.now().toUtc();
    widget.repository.recordEvents([
      DiscoveryEventItem(
        eventId:
            '${nowSaved ? 'save' : 'unsave'}_${item.id}_${now.microsecondsSinceEpoch}',
        eventType: nowSaved ? 'product_save' : 'product_unsave',
        targetType: 'product',
        targetId: item.id,
        surface: 'for_you_grid',
        occurredAt: now.toIso8601String(),
      ),
    ]);
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          content: Text(
            nowSaved
                ? 'Saved ${item.title} locally (session only — backend product save not yet connected)'
                : 'Removed ${item.title} from saved',
          ),
          behavior: SnackBarBehavior.floating,
        ),
      );
  }

  void _dismissProduct(ProductRecommendationItem item) {
    setState(() {
      _dismissedProductIds.add(item.id);
    });
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          content: Text(
            'Hidden "${item.title}" for this session (not yet persisted to backend)',
          ),
          behavior: SnackBarBehavior.floating,
        ),
      );
  }

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    if (_loading) {
      return const Padding(
        padding: EdgeInsets.all(32),
        child: Center(child: CircularProgressIndicator()),
      );
    }

    if (_failure != null && _discoveryResponse == null) {
      return _buildErrorCard(colors);
    }

    final response = _discoveryResponse;
    final ctx = response?.appliedContext;
    final isGuest = (ctx?.isGuest ?? true) || isGuestUser;
    final isPersonalized = !isGuest && (response?.isPersonalized ?? false);
    final hasWardrobe = !isGuest && (ctx?.hasWardrobe ?? false);
    final savedLooksPersonalized =
        !isGuest &&
        (_savedLookFeed?.personalized ?? false) &&
        (_savedLookFeed?.items.isNotEmpty ?? false);

    final wardrobeLooks = hasWardrobe
        ? (_completeLooks?.looks
                  .where((CompleteLook l) => l.wardrobeItemCount > 0)
                  .toList() ??
              const <CompleteLook>[])
        : const <CompleteLook>[];

    final visibleProducts = (response?.items ?? const [])
        .where((item) => !_dismissedProductIds.contains(item.id))
        .toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _buildIntroCard(
          colors: colors,
          isGuest: isGuest,
          isPersonalized: isPersonalized,
          hasWardrobe: hasWardrobe,
          savedLooksPersonalized: savedLooksPersonalized,
          styleType: ctx?.styleType,
          displayName: ctx?.displayName,
        ),
        const SizedBox(height: 20),
        _buildPreferenceRefinementBar(colors),
        const SizedBox(height: 24),
        _buildSectionHeading(
          colors,
          tag: isPersonalized ? 'PERSONALIZED' : 'CURATED DISCOVERY',
          title: 'Recommended for You',
          subtitle: isPersonalized
              ? 'Ranked from your verified profile preferences and exclusions'
              : 'Honest curated discovery — no personal data applied yet',
        ),
        const SizedBox(height: 12),
        if (visibleProducts.isEmpty)
          _buildEmptyRecommendations(colors)
        else
          _buildRecommendationsList(colors, visibleProducts, isPersonalized),
        if (savedLooksPersonalized) ...[
          const SizedBox(height: 28),
          _buildSectionHeading(
            colors,
            tag: 'SAVED INSPIRATION',
            title: 'Inspired by Your Saves',
            subtitle:
                'Catalog looks reordered (+0.03 boost) from your saved looks',
          ),
          const SizedBox(height: 12),
          _buildSavedLooksGrid(_savedLookFeed!.items),
        ],
        if (hasWardrobe && wardrobeLooks.isNotEmpty) ...[
          const SizedBox(height: 28),
          _buildSectionHeading(
            colors,
            tag: 'WARDROBE MATCH',
            title: 'Style With Your Wardrobe',
            subtitle:
                'Complete combinations pairing your owned pieces with catalogue items',
          ),
          const SizedBox(height: 12),
          _buildWardrobeLooksList(colors, wardrobeLooks),
        ],
        const SizedBox(height: 28),
        _buildSectionHeading(
          colors,
          tag: 'EXPLORE',
          title: 'Category Discovery',
          subtitle: 'Browse all ten categories with strict category isolation',
        ),
        const SizedBox(height: 12),
        _buildCategoryRail(context),
      ],
    );
  }

  Widget _buildIntroCard({
    required ColorScheme colors,
    required bool isGuest,
    required bool isPersonalized,
    required bool hasWardrobe,
    required bool savedLooksPersonalized,
    String? styleType,
    String? displayName,
  }) {
    final activeSignals = <String>[
      if (styleType != null && styleType.isNotEmpty) 'Style: $styleType',
      if (savedLooksPersonalized) 'Saved Looks',
      if (hasWardrobe) 'Wardrobe',
    ];

    final String headline;
    final String body;
    if (isGuest) {
      headline = 'Curated For You';
      body =
          'Browsing as a guest. Sign in and set style preferences to personalize recommendations without losing control.';
    } else if (!isPersonalized && !savedLooksPersonalized && !hasWardrobe) {
      headline = displayName != null && displayName.isNotEmpty
          ? 'Welcome, $displayName'
          : 'Your For You Feed';
      body =
          'Curated discovery is shown until you add style preferences, save looks, or add wardrobe pieces.';
    } else {
      headline = displayName != null && displayName.isNotEmpty
          ? 'Selected for $displayName'
          : 'Personalized For You';
      body = activeSignals.isEmpty
          ? 'Tailored using your verified account preferences.'
          : 'Active signals: ${activeSignals.join(' · ')}.';
    }

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: colors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: colors.outlineVariant.withValues(alpha: 0.4)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 8,
            runSpacing: 6,
            children: [
              _badge(
                colors,
                isGuest
                    ? 'GUEST MODE'
                    : (isPersonalized || savedLooksPersonalized || hasWardrobe)
                    ? 'PERSONALIZED'
                    : 'COLD START',
              ),
              if (widget.isPrototypeDemo)
                _badge(
                  colors,
                  widget.prototypeStateLabel ?? 'PROTOTYPE FIXTURE',
                ),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            headline,
            style: FansivibeTypography.headlineMediumWithFamily.copyWith(
              fontSize: 22,
              color: colors.onSurface,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            body,
            style: FansivibeTypography.bodyMediumWithFamily.copyWith(
              fontSize: 13.5,
              color: colors.onSurfaceVariant,
            ),
          ),
          if (isGuest) ...[
            const SizedBox(height: 12),
            FansiButton.primary(
              label: 'Sign in to personalize',
              icon: Icons.person_outline_rounded,
              onPressed:
                  widget.onSignInTap ??
                  () => promptGuestSignIn(
                    context,
                    action: 'Sign in to unlock personalized recommendations.',
                  ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _badge(ColorScheme colors, String label) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: colors.primaryContainer,
        borderRadius: FansivibeRadius.xsBorder,
      ),
      child: Text(
        label,
        style: FansivibeTypography.labelSmallWithFamily.copyWith(
          fontSize: 10,
          fontWeight: FontWeight.w700,
          letterSpacing: 1.0,
          color: colors.onPrimaryContainer,
        ),
      ),
    );
  }

  Widget _buildPreferenceRefinementBar(ColorScheme colors) {
    final categories = <(String?, String)>[
      (null, 'All'),
      ('tops', 'Tops'),
      ('outerwear', 'Outerwear'),
      ('bottoms', 'Bottoms'),
      ('footwear', 'Footwear'),
      ('accessories', 'Accessories'),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Refine recommendations',
          style: FansivibeTypography.labelMediumWithFamily.copyWith(
            fontSize: 12,
            fontWeight: FontWeight.w600,
            color: colors.onSurfaceVariant,
          ),
        ),
        const SizedBox(height: 8),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: [
              for (final (key, label) in categories)
                Padding(
                  padding: const EdgeInsets.only(right: 8),
                  child: ChoiceChip(
                    label: Text(label),
                    selected: _selectedCategoryFilter == key,
                    onSelected: (_) {
                      setState(() => _selectedCategoryFilter = key);
                      _load();
                    },
                  ),
                ),
              ChoiceChip(
                label: const Text('Under ₹5,000'),
                selected: _selectedMaxBudget == 5000,
                onSelected: (selected) {
                  setState(() => _selectedMaxBudget = selected ? 5000.0 : null);
                  _load();
                },
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildSectionHeading(
    ColorScheme colors, {
    required String tag,
    required String title,
    required String subtitle,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          tag,
          style: FansivibeTypography.labelSmallWithFamily.copyWith(
            fontSize: 10.5,
            fontWeight: FontWeight.w700,
            letterSpacing: 1.4,
            color: colors.primary,
          ),
        ),
        const SizedBox(height: 2),
        Text(
          title,
          style: FansivibeTypography.headlineMediumWithFamily.copyWith(
            fontSize: 20,
            color: colors.onSurface,
          ),
        ),
        const SizedBox(height: 2),
        Text(
          subtitle,
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            fontSize: 12.5,
            color: colors.onSurfaceVariant,
          ),
        ),
      ],
    );
  }

  Widget _buildRecommendationsList(
    ColorScheme colors,
    List<ProductRecommendationItem> items,
    bool isPersonalized,
  ) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 640 ? 2 : 1;
        if (columns == 1) {
          return Column(
            children: [
              for (final item in items) ...[
                _buildProductCard(colors, item, isPersonalized),
                const SizedBox(height: 14),
              ],
            ],
          );
        }
        return Wrap(
          spacing: 14,
          runSpacing: 14,
          children: [
            for (final item in items)
              SizedBox(
                width: (constraints.maxWidth - 14) / 2,
                child: _buildProductCard(colors, item, isPersonalized),
              ),
          ],
        );
      },
    );
  }

  Widget _buildProductCard(
    ColorScheme colors,
    ProductRecommendationItem item,
    bool isPersonalized,
  ) {
    final isSaved = _savedProductIds.contains(item.id);
    final isExpanded = _expandedExplanations.contains(item.id);
    final imageUrl = item.imageUrls.isNotEmpty ? item.imageUrls.first : '';
    final priceLabel = item.price == null
        ? 'Price unavailable'
        : item.currency.isEmpty
        ? '${item.price!.toStringAsFixed(0)} (currency unknown)'
        : '${item.currency} ${item.price!.toStringAsFixed(0)}';

    return InkWell(
      onTap: () {
        showModalBottomSheet<void>(
          context: context,
          isScrollControlled: true,
          useSafeArea: true,
          backgroundColor: Colors.transparent,
          builder: (_) => ProductOfferComparisonSheet(
            product: ForYouProductItem.fromRecommendation(item),
            repository: widget.repository,
          ),
        );
      },
      borderRadius: BorderRadius.circular(16),
      child: Container(
        decoration: BoxDecoration(
          color: colors.surfaceContainerLow,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(
            color: colors.outlineVariant.withValues(alpha: 0.4),
          ),
        ),
        clipBehavior: Clip.antiAlias,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            AspectRatio(
              aspectRatio: 1.4,
              child: Stack(
                fit: StackFit.expand,
                children: [
                  AtelierImage(
                    assetPath: imageUrl,
                    fit: BoxFit.cover,
                    alignment: Alignment.topCenter,
                  ),
                  if (item.isSyntheticFixture)
                    Positioned(
                      left: 10,
                      bottom: 10,
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: Colors.black.withValues(alpha: 0.65),
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Text(
                          'PROTOTYPE FIXTURE',
                          style: FansivibeTypography.labelSmallWithFamily
                              .copyWith(
                                fontSize: 9.5,
                                color: Colors.white,
                                fontWeight: FontWeight.w700,
                              ),
                        ),
                      ),
                    ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (item.brand != null && item.brand!.isNotEmpty)
                    Text(
                      item.brand!.toUpperCase(),
                      style: FansivibeTypography.labelSmallWithFamily.copyWith(
                        fontSize: 10.5,
                        letterSpacing: 1.1,
                        color: colors.primary,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  const SizedBox(height: 2),
                  Text(
                    item.title,
                    style: FansivibeTypography.titleLargeWithFamily.copyWith(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: colors.onSurface,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    [
                      if (item.category != null) item.category!,
                      priceLabel,
                    ].join(' · '),
                    style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                      fontSize: 12.5,
                      color: colors.onSurfaceVariant,
                    ),
                  ),
                  if (item.explanation.summary.isNotEmpty) ...[
                    const SizedBox(height: 8),
                    Text(
                      item.explanation.summary,
                      style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                        fontSize: 12.5,
                        color: colors.onSurface,
                      ),
                    ),
                  ],
                  if (item.explanation.reasons.isNotEmpty) ...[
                    const SizedBox(height: 4),
                    InkWell(
                      onTap: () => setState(() {
                        if (isExpanded) {
                          _expandedExplanations.remove(item.id);
                        } else {
                          _expandedExplanations.add(item.id);
                        }
                      }),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(vertical: 4),
                        child: Text(
                          isExpanded ? 'Hide why ▲' : 'Why this was chosen ▼',
                          style: FansivibeTypography.labelSmallWithFamily
                              .copyWith(
                                fontSize: 11.5,
                                fontWeight: FontWeight.w700,
                                color: colors.primary,
                              ),
                        ),
                      ),
                    ),
                    if (isExpanded)
                      for (final reason in item.explanation.reasons)
                        Padding(
                          padding: const EdgeInsets.only(top: 2),
                          child: Text(
                            '• $reason',
                            style: FansivibeTypography.bodyMediumWithFamily
                                .copyWith(
                                  fontSize: 12,
                                  color: colors.onSurfaceVariant,
                                ),
                          ),
                        ),
                  ],
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    runSpacing: 6,
                    children: [
                      OutlinedButton.icon(
                        onPressed: () => _toggleSaveProduct(item),
                        icon: Icon(
                          isSaved
                              ? Icons.favorite_rounded
                              : Icons.favorite_border_rounded,
                          size: 16,
                        ),
                        label: Text(isSaved ? 'Saved' : 'Save'),
                      ),
                      TextButton.icon(
                        onPressed: () => _dismissProduct(item),
                        icon: const Icon(
                          Icons.visibility_off_outlined,
                          size: 16,
                        ),
                        label: const Text('Not interested'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSavedLooksGrid(List<LookSummary> looks) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 660 ? 3 : 2;
        return GridView.builder(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisCount: columns,
            crossAxisSpacing: 14,
            mainAxisSpacing: 14,
            childAspectRatio: 0.62,
          ),
          itemCount: looks.length,
          itemBuilder: (context, index) {
            final look = looks[index];
            return LookCard(
              data: look,
              onTap: () => Navigator.of(context).push<void>(
                MaterialPageRoute<void>(
                  builder: (_) => LookDetailsScreen(
                    lookId: look.id,
                    repository: widget.repository,
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }

  Widget _buildWardrobeLooksList(ColorScheme colors, List<CompleteLook> looks) {
    return Column(
      children: [
        for (final look in looks) ...[
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: colors.surfaceContainerLow,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(
                color: colors.outlineVariant.withValues(alpha: 0.4),
              ),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  look.explanation.summary.isNotEmpty
                      ? look.explanation.summary
                      : 'Wardrobe-backed combination',
                  style: FansivibeTypography.titleLargeWithFamily.copyWith(
                    fontSize: 15.5,
                    fontWeight: FontWeight.w600,
                    color: colors.onSurface,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  '${look.wardrobeItemCount} owned wardrobe piece(s) · ${look.catalogItemCount} catalogue item(s)',
                  style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                    fontSize: 12.5,
                    color: colors.primary,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                if (look.slots.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 6,
                    runSpacing: 6,
                    children: [
                      for (final c in look.slots.values)
                        Chip(
                          label: Text(
                            c.isWardrobe ? '${c.title} (Owned)' : c.title,
                          ),
                        ),
                    ],
                  ),
                ],
              ],
            ),
          ),
          const SizedBox(height: 10),
        ],
      ],
    );
  }

  Widget _buildCategoryRail(BuildContext context) {
    return SizedBox(
      height: MediaQuery.textScalerOf(context).scale(12) > 16 ? 120.0 : 104.0,
      child: ListView(
        scrollDirection: Axis.horizontal,
        physics: const BouncingScrollPhysics(),
        children: [
          for (final entryPoint in DiscoverCategoryEntryPoint.values)
            CircularCategoryTile(
              name: entryPoint.label,
              assetPath: entryPoint.assetPath,
              isSelected: false,
              onTap: () => Navigator.of(context).push<void>(
                MaterialPageRoute<void>(
                  builder: (_) => DiscoverCategoryScreen(
                    entryPoint: entryPoint,
                    session: _categorySession,
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildEmptyRecommendations(ColorScheme colors) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: colors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(
        children: [
          Text(
            'No matching recommendations',
            style: FansivibeTypography.titleLargeWithFamily.copyWith(
              fontSize: 16,
              color: colors.onSurface,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            'Try clearing your category or budget filters.',
            style: FansivibeTypography.bodyMediumWithFamily.copyWith(
              color: colors.onSurfaceVariant,
            ),
          ),
          const SizedBox(height: 12),
          FansiButton.secondary(
            label: 'Reset filters',
            icon: Icons.refresh_rounded,
            onPressed: () {
              setState(() {
                _selectedCategoryFilter = null;
                _selectedMaxBudget = null;
                _dismissedProductIds.clear();
              });
              widget.onResetFilters?.call();
              _load();
            },
          ),
        ],
      ),
    );
  }

  Widget _buildErrorCard(ColorScheme colors) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: colors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(
        children: [
          Text(
            'Recommendations unavailable',
            style: FansivibeTypography.titleLargeWithFamily.copyWith(
              fontSize: 16,
              color: colors.onSurface,
            ),
          ),
          const SizedBox(height: 8),
          FansiButton.primary(
            label: 'Try Again',
            icon: Icons.refresh_rounded,
            onPressed: _load,
          ),
        ],
      ),
    );
  }
}
