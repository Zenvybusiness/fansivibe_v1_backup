import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/domain/discover_2_session.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discover_widgets.dart';
import 'package:fansivibe/features/discover/presentation/widgets/product_offer_comparison_sheet.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

/// Human-readable trend stage mapped strictly from backend `catalogActivityStatus`.
enum TrendDisplayStatus {
  rising('Rising'),
  sustained('Sustained'),
  worthWatching('Worth Watching'),
  declining('Declining');

  const TrendDisplayStatus(this.label);
  final String label;

  static TrendDisplayStatus? fromBackend(String raw) {
    switch (raw.trim().toLowerCase()) {
      case 'rising':
        return TrendDisplayStatus.rising;
      case 'plateau':
      case 'sustained':
      case 'flat':
        return TrendDisplayStatus.sustained;
      case 'declining':
        return TrendDisplayStatus.declining;
      case 'insufficient_evidence':
      case 'emerging':
        return TrendDisplayStatus.worthWatching;
      default:
        return null;
    }
  }
}

enum _TrendFreshnessFilter {
  today('Today', Duration(hours: 24)),
  thisWeek('This week', Duration(days: 7)),
  thisMonth('This month', Duration(days: 30));

  const _TrendFreshnessFilter(this.label, this.maxAge);
  final String label;
  final Duration maxAge;
}

/// Conservative qualitative label derived from backend data-quality `confidence` (0–1).
/// Returns null if value is missing/non-finite/non-positive so we never invent confidence.
String? trendSignalStrengthLabel(double? confidence) {
  if (confidence == null || !confidence.isFinite || confidence <= 0) {
    return null;
  }
  if (confidence >= 0.75) return 'Strong signal';
  if (confidence >= 0.45) return 'Moderate signal';
  return 'Early signal';
}

/// Dedicated **Discover → Trending** production view.
///
/// Reuses existing Fansivibe contracts only:
/// - `GET /v1/discovery/trending` (catalog observation intelligence, auth-gated)
/// - `GET /v1/discovery/for-you` for real matched products in "Shop the Trend"
/// - `GET /v1/discovery/looks/complete` for owner-scoped "Style with My Wardrobe"
/// - `GET /v1/discovery/products/{id}/offers` via [ProductOfferComparisonSheet]
/// - `POST /v1/discovery/events` for session-local save/unsave telemetry
///
/// Strict data honesty invariants:
/// - Never claims live Pinterest, TikTok, Google Trends, Instagram, or social scraping.
/// - Never renders fake regional filtering (backend exposes no regional trend breakdown).
/// - Never fabricates trend status, confidence labels, prices, MRPs, discounts, or URLs.
/// - Clears all user-scoped/saved state on account switch (`AuthSession.authVersion`).
class AdaptiveTrendingView extends StatefulWidget {
  const AdaptiveTrendingView({
    required this.repository,
    this.showCategoryRail = true,
    this.showHeading = true,
    this.onSignInTap,
    this.onOpenWardrobe,
    this.onSavedCountChanged,
    super.key,
  });

  final DiscoverRepository repository;
  final bool showCategoryRail;
  final bool showHeading;
  final VoidCallback? onSignInTap;
  final VoidCallback? onOpenWardrobe;
  final ValueChanged<int>? onSavedCountChanged;

  @override
  State<AdaptiveTrendingView> createState() => _AdaptiveTrendingViewState();
}

class _AdaptiveTrendingViewState extends State<AdaptiveTrendingView> {
  static const List<DiscoverCategoryEntryPoint> _approvedCategories =
      DiscoverCategoryEntryPoint.values;

  final TextEditingController _searchController = TextEditingController();
  final FocusNode _searchFocusNode = FocusNode();

  bool _loading = true;
  DiscoverFailure? _failure;
  DiscoveryTrendingResponse? _response;

  DiscoverCategoryEntryPoint? _selectedCategory;
  final DiscoverySession _categorySession = DiscoverySession();
  TrendDisplayStatus? _selectedStatus;
  _TrendFreshnessFilter? _selectedFreshness;
  String _searchText = '';

  final Set<String> _savedConcepts = {};
  int _requestEpoch = 0;

  @override
  void initState() {
    super.initState();
    AuthSession.authVersion.addListener(_onAuthChanged);
    _load();
  }

  @override
  void didUpdateWidget(covariant AdaptiveTrendingView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.repository != widget.repository) {
      _resetUserScopedState();
      _load();
    }
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAuthChanged);
    _categorySession.dispose();
    _searchController.dispose();
    _searchFocusNode.dispose();
    super.dispose();
  }

  bool get _isGuest => isGuestUser || !AuthSession.isAuthenticated;

  void _resetUserScopedState() {
    _response = null;
    _failure = null;
    _savedConcepts.clear();
    _selectedCategory = null;
    _selectedStatus = null;
    _selectedFreshness = null;
    _searchText = '';
    _searchController.clear();
    widget.onSavedCountChanged?.call(0);
  }

  void _onAuthChanged() {
    if (!mounted) return;
    _resetUserScopedState();
    _load();
  }

  Future<void> _load() async {
    final authEpoch = AuthSession.authVersion.value;
    final reqEpoch = ++_requestEpoch;

    setState(() {
      _loading = true;
      _failure = null;
    });

    final result = await widget.repository.getTrending(limit: 30);
    if (!mounted ||
        authEpoch != AuthSession.authVersion.value ||
        reqEpoch != _requestEpoch) {
      return;
    }

    setState(() {
      _loading = false;
      if (result.isSuccess && result.response != null) {
        _response = result.response;
        _failure = null;
      } else {
        _response = null;
        _failure = result.failure ?? DiscoverFailure.unknown;
      }
    });
  }

  List<String> _backendCategoriesFor(DiscoverCategoryEntryPoint entry) {
    switch (entry) {
      case DiscoverCategoryEntryPoint.clothing:
        return const ['tops', 'outerwear', 'bottoms', 'clothing'];
      case DiscoverCategoryEntryPoint.sneakers:
        return const ['footwear', 'sneakers'];
      case DiscoverCategoryEntryPoint.hairstyles:
        return const ['hair', 'hairstyles'];
      case DiscoverCategoryEntryPoint.beards:
        return const ['beard', 'beards'];
      case DiscoverCategoryEntryPoint.accessories:
      case DiscoverCategoryEntryPoint.bags:
      case DiscoverCategoryEntryPoint.watches:
      case DiscoverCategoryEntryPoint.jewelry:
        return const ['accessories'];
      case DiscoverCategoryEntryPoint.outfits:
        return const ['outfits', 'full_looks'];
      case DiscoverCategoryEntryPoint.grooming:
        return const ['grooming'];
    }
  }

  String _assetForCategory(String category) {
    final c = category.trim().toLowerCase();
    if (c.contains('foot') || c.contains('sneaker') || c.contains('shoe')) {
      return DiscoverCategoryEntryPoint.sneakers.assetPath;
    }
    if (c.contains('hair')) {
      return DiscoverCategoryEntryPoint.hairstyles.assetPath;
    }
    if (c.contains('beard')) {
      return DiscoverCategoryEntryPoint.beards.assetPath;
    }
    if (c.contains('groom')) {
      return DiscoverCategoryEntryPoint.grooming.assetPath;
    }
    if (c.contains('bag')) {
      return DiscoverCategoryEntryPoint.bags.assetPath;
    }
    if (c.contains('watch')) {
      return DiscoverCategoryEntryPoint.watches.assetPath;
    }
    if (c.contains('jewel')) {
      return DiscoverCategoryEntryPoint.jewelry.assetPath;
    }
    if (c.contains('accessor')) {
      return DiscoverCategoryEntryPoint.accessories.assetPath;
    }
    if (c.contains('outfit') || c.contains('look')) {
      return DiscoverCategoryEntryPoint.outfits.assetPath;
    }
    return DiscoverCategoryEntryPoint.clothing.assetPath;
  }

  String? _freshnessLabel(String isoTimestamp) {
    final parsed = DateTime.tryParse(isoTimestamp);
    if (parsed == null) return null;
    final diff = DateTime.now().toUtc().difference(parsed.toUtc());
    if (diff.isNegative) return 'Recently observed';
    if (diff.inHours < 24) return 'Today';
    if (diff.inDays < 7) return '${diff.inDays}d ago';
    if (diff.inDays < 30) return '${(diff.inDays / 7).floor()}w ago';
    return '${(diff.inDays / 30).floor()}mo ago';
  }

  bool _matchesFreshness(String isoTimestamp, _TrendFreshnessFilter filter) {
    final parsed = DateTime.tryParse(isoTimestamp);
    if (parsed == null) return false;
    final age = DateTime.now().toUtc().difference(parsed.toUtc());
    return !age.isNegative && age <= filter.maxAge;
  }

  List<DiscoveryTrendItem> get _filteredItems {
    final all = _response?.items ?? const <DiscoveryTrendItem>[];
    final q = _searchText.trim().toLowerCase();
    return all.where((item) {
      if (_selectedCategory != null) {
        final allowed = _backendCategoriesFor(_selectedCategory!);
        final itemCat = item.category.trim().toLowerCase();
        if (!allowed.any((c) => itemCat == c || itemCat.contains(c))) {
          return false;
        }
      }
      if (_selectedStatus != null) {
        if (TrendDisplayStatus.fromBackend(item.catalogActivityStatus) !=
            _selectedStatus) {
          return false;
        }
      }
      if (_selectedFreshness != null) {
        if (!_matchesFreshness(item.lastObservedAt, _selectedFreshness!)) {
          return false;
        }
      }
      if (q.isNotEmpty) {
        final haystack = [
          item.canonicalName,
          item.concept,
          item.category,
          item.explanation.summary,
          ...item.reasons,
        ].join(' ').toLowerCase();
        if (!haystack.contains(q)) return false;
      }
      return true;
    }).toList();
  }

  bool get _hasActiveFilters =>
      _selectedCategory != null ||
      _selectedStatus != null ||
      _selectedFreshness != null ||
      _searchText.trim().isNotEmpty;

  int get _sheetFilterCount =>
      (_selectedCategory != null ? 1 : 0) +
      (_selectedStatus != null ? 1 : 0) +
      (_selectedFreshness != null ? 1 : 0);

  void _resetAllFilters() {
    _searchController.clear();
    setState(() {
      _selectedCategory = null;
      _selectedStatus = null;
      _selectedFreshness = null;
      _searchText = '';
    });
  }

  void _toggleSaveTrend(DiscoveryTrendItem item) {
    if (_isGuest) {
      _promptSignIn('Sign in to save trends to your session.');
      return;
    }
    final nowSaved = !_savedConcepts.contains(item.concept);
    setState(() {
      if (nowSaved) {
        _savedConcepts.add(item.concept);
      } else {
        _savedConcepts.remove(item.concept);
      }
    });
    widget.onSavedCountChanged?.call(_savedConcepts.length);
    final now = DateTime.now().toUtc();
    widget.repository.recordEvents([
      DiscoveryEventItem(
        eventId:
            '${nowSaved ? 'trend_save' : 'trend_unsave'}_${item.concept}_${now.microsecondsSinceEpoch}',
        eventType: nowSaved ? 'trend_save' : 'trend_unsave',
        targetType: 'trend',
        targetId: item.concept,
        surface: 'trending_feed',
        occurredAt: now.toIso8601String(),
      ),
    ]);
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          content: Text(
            nowSaved
                ? 'Saved for this session'
                : 'Removed from saved trends',
          ),
          behavior: SnackBarBehavior.floating,
          duration: const Duration(seconds: 2),
        ),
      );
  }

  void _promptSignIn(String action) {
    if (widget.onSignInTap != null) {
      widget.onSignInTap!();
    } else {
      promptGuestSignIn(context, action: action);
    }
  }

  void _handleWardrobeHandoff() {
    if (_isGuest) {
      _promptSignIn('Sign in to style trends with your own wardrobe.');
      return;
    }
    if (widget.onOpenWardrobe != null) {
      widget.onOpenWardrobe!();
      return;
    }
    final router = GoRouter.maybeOf(context);
    if (router != null) {
      router.goNamed(RouteNames.wardrobe);
    }
  }

  void _openTrendDetail(DiscoveryTrendItem item, {bool scrollToProducts = false}) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (_) => _TrendDetailSheet(
        item: item,
        response: _response,
        repository: widget.repository,
        isGuest: _isGuest,
        isSaved: _savedConcepts.contains(item.concept),
        imageAsset: _assetForCategory(item.category),
        freshnessLabel: _freshnessLabel(item.lastObservedAt),
        scrollToProducts: scrollToProducts,
        onToggleSave: () => _toggleSaveTrend(item),
        onSignInTap: () =>
            _promptSignIn('Sign in to style this trend with your wardrobe.'),
        onOpenWardrobe: _handleWardrobeHandoff,
      ),
    );
  }

  Future<void> _openFilterSheet() async {
    var draftCat = _selectedCategory;
    var draftStatus = _selectedStatus;
    var draftFreshness = _selectedFreshness;
    final hasAnyTimestamp = (_response?.items ?? const []).any(
      (e) => DateTime.tryParse(e.lastObservedAt) != null,
    );

    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (sheetCtx) {
        return StatefulBuilder(
          builder: (sheetCtx, setSheetState) {
            return Container(
              constraints: BoxConstraints(
                maxHeight: MediaQuery.of(sheetCtx).size.height * 0.85,
              ),
              decoration: const BoxDecoration(
                color: FansivibeColors.surface,
                borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
              ),
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
              child: SafeArea(
                top: false,
                child: SingleChildScrollView(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Center(
                        child: Container(
                          width: 38,
                          height: 4,
                          decoration: BoxDecoration(
                            color: FansivibeColors.outlineVariant,
                            borderRadius: BorderRadius.circular(999),
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          const Expanded(
                            child: Text(
                              'Filter trends',
                              style: TextStyle(
                                fontFamily: FansivibeTypography.displayFamily,
                                fontSize: 20,
                                fontWeight: FontWeight.w700,
                                color: Color(0xFF1D1D1B),
                              ),
                            ),
                          ),
                          IconButton(
                            onPressed: () => Navigator.of(sheetCtx).pop(),
                            icon: const Icon(Icons.close_rounded, size: 20),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      const Text(
                        'CATEGORY',
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w700,
                          letterSpacing: 1.0,
                          color: FansivibeColors.secondary,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          for (final cat in _approvedCategories)
                            _TrendPill(
                              label: cat.label,
                              selected: draftCat == cat,
                              onTap: () => setSheetState(() {
                                draftCat = draftCat == cat ? null : cat;
                              }),
                            ),
                        ],
                      ),
                      const SizedBox(height: 16),
                      const Text(
                        'TREND STATUS',
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w700,
                          letterSpacing: 1.0,
                          color: FansivibeColors.secondary,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          for (final status in const [
                            TrendDisplayStatus.rising,
                            TrendDisplayStatus.sustained,
                            TrendDisplayStatus.worthWatching,
                          ])
                            _TrendPill(
                              label: status.label,
                              selected: draftStatus == status,
                              onTap: () => setSheetState(() {
                                draftStatus = draftStatus == status
                                    ? null
                                    : status;
                              }),
                            ),
                        ],
                      ),
                      if (hasAnyTimestamp) ...[
                        const SizedBox(height: 16),
                        const Text(
                          'FRESHNESS',
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 1.0,
                            color: FansivibeColors.secondary,
                          ),
                        ),
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            for (final f in _TrendFreshnessFilter.values)
                              _TrendPill(
                                label: f.label,
                                selected: draftFreshness == f,
                                onTap: () => setSheetState(() {
                                  draftFreshness = draftFreshness == f
                                      ? null
                                      : f;
                                }),
                              ),
                          ],
                        ),
                      ],
                      const SizedBox(height: 20),
                      Row(
                        children: [
                          Expanded(
                            child: OutlinedButton(
                              onPressed: () {
                                Navigator.of(sheetCtx).pop();
                                _resetAllFilters();
                              },
                              style: OutlinedButton.styleFrom(
                                minimumSize: const Size.fromHeight(44),
                                shape: const StadiumBorder(),
                              ),
                              child: const Text('Reset'),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            flex: 2,
                            child: FilledButton(
                              onPressed: () {
                                setState(() {
                                  _selectedCategory = draftCat;
                                  _selectedStatus = draftStatus;
                                  _selectedFreshness = draftFreshness;
                                });
                                Navigator.of(sheetCtx).pop();
                              },
                              style: FilledButton.styleFrom(
                                backgroundColor: FansivibeColors.primary,
                                foregroundColor: FansivibeColors.surface,
                                minimumSize: const Size.fromHeight(44),
                                shape: const StadiumBorder(),
                              ),
                              child: const Text('Show trends'),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final filtered = _filteredItems;
    final featured = filtered.isNotEmpty ? filtered.first : null;
    final rest = filtered.length > 1
        ? filtered.sublist(1)
        : const <DiscoveryTrendItem>[];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // 1. Trend Intelligence Intro
        _buildIntro(),
        const SizedBox(height: 14),

        // 2. Search + Single Filter button
        _buildSearchAndFilterRow(),
        if (_hasActiveFilters) ...[
          const SizedBox(height: 10),
          _buildActiveFilterBar(),
        ],

        // 3. Explore by Category rail (reusing existing taxonomy)
        if (widget.showCategoryRail) ...[
          const SizedBox(height: 20),
          _buildCategoryRail(context),
        ],
        const SizedBox(height: 20),

        // 4. Content states (public Trending is browsable by guests and signed-in users)
        if (_loading)
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 40),
            child: Center(
              child: CircularProgressIndicator(color: FansivibeColors.primary),
            ),
          )
        else if (_failure != null)
          _buildErrorState()
        else if ((_response?.items ?? const []).isEmpty)
          _buildNoObservationsState()
        else if (filtered.isEmpty)
          _buildFilteredEmptyState()
        else ...[
          if (featured != null) ...[
            _buildFeaturedHero(featured),
            const SizedBox(height: 18),
            _buildWhyTrendingBlock(featured),
            const SizedBox(height: 22),
          ],
          if (rest.isNotEmpty) ..._buildGroupedFeed(rest),
        ],
      ],
    );
  }

  Widget _buildIntro() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'TREND INTELLIGENCE',
          style: TextStyle(
            fontFamily: FansivibeTypography.textFamily,
            fontSize: 10.5,
            fontWeight: FontWeight.w700,
            letterSpacing: 1.4,
            color: FansivibeColors.primary,
          ),
        ),
        if (widget.showHeading) ...[
          const SizedBox(height: 4),
          const Text(
            'Trending Now',
            style: TextStyle(
              fontFamily: FansivibeTypography.displayFamily,
              fontSize: 25,
              fontWeight: FontWeight.w700,
              height: 1.15,
              color: Color(0xFF1D1D1B),
            ),
          ),
        ],
        const SizedBox(height: 5),
        const Text(
          'Styles gaining momentum based on internal catalogue observations.',
          style: TextStyle(
            fontFamily: FansivibeTypography.textFamily,
            fontSize: 13.5,
            height: 1.38,
            color: Color(0xFF595852),
          ),
        ),
        const SizedBox(height: 10),
        Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 8),
          decoration: BoxDecoration(
            color: const Color(0xFFF5F1E8),
            borderRadius: BorderRadius.circular(10),
            border: Border.all(
              color: const Color(0xFF1D1D1B).withValues(alpha: 0.09),
            ),
          ),
          child: const Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(
                Icons.info_outline_rounded,
                size: 15,
                color: FansivibeColors.primary,
              ),
              SizedBox(width: 7),
              Expanded(
                child: Text(
                  'Catalog observation signals only — external live social and search demand providers are not connected.',
                  style: TextStyle(
                    fontFamily: FansivibeTypography.textFamily,
                    fontSize: 11.5,
                    height: 1.35,
                    color: Color(0xFF595852),
                  ),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildSearchAndFilterRow() {
    final activeCount = _sheetFilterCount;
    return Row(
      children: [
        Expanded(
          child: Container(
            height: 44,
            padding: const EdgeInsets.symmetric(horizontal: 14),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(999),
              border: Border.all(
                color: const Color(0xFF1D1D1B).withValues(alpha: 0.09),
              ),
            ),
            child: Row(
              children: [
                const Icon(
                  Icons.search_rounded,
                  size: 18,
                  color: Color(0xFF6E6C64),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: TextField(
                    controller: _searchController,
                    focusNode: _searchFocusNode,
                    onChanged: (v) => setState(() => _searchText = v),
                    textInputAction: TextInputAction.search,
                    style: const TextStyle(
                      fontFamily: FansivibeTypography.textFamily,
                      fontSize: 13.5,
                      color: Color(0xFF1D1D1B),
                    ),
                    decoration: const InputDecoration(
                      hintText: 'Search trends',
                      hintStyle: TextStyle(
                        fontFamily: FansivibeTypography.textFamily,
                        fontSize: 13.5,
                        color: Color(0xFF6E6C64),
                      ),
                      border: InputBorder.none,
                      enabledBorder: InputBorder.none,
                      focusedBorder: InputBorder.none,
                      disabledBorder: InputBorder.none,
                      errorBorder: InputBorder.none,
                      filled: false,
                      isDense: true,
                      contentPadding: EdgeInsets.zero,
                    ),
                  ),
                ),
                if (_searchText.isNotEmpty)
                  Semantics(
                    button: true,
                    label: 'Clear trend search',
                    child: InkWell(
                      onTap: () {
                        _searchController.clear();
                        setState(() => _searchText = '');
                      },
                      borderRadius: BorderRadius.circular(999),
                      child: const SizedBox(
                        width: 24,
                        height: 24,
                        child: Icon(
                          Icons.close_rounded,
                          size: 15,
                          color: Color(0xFF595852),
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ),
        const SizedBox(width: 8),
        Semantics(
          button: true,
          label: activeCount > 0
              ? 'Open trend filters ($activeCount active)'
              : 'Open trend filters',
          child: Stack(
            clipBehavior: Clip.none,
            children: [
              Material(
                color: activeCount > 0 ? FansivibeColors.primary : Colors.white,
                shape: CircleBorder(
                  side: BorderSide(
                    color: activeCount > 0
                        ? FansivibeColors.primary
                        : const Color(0xFF1D1D1B).withValues(alpha: 0.09),
                  ),
                ),
                child: InkWell(
                  onTap: _openFilterSheet,
                  customBorder: const CircleBorder(),
                  child: SizedBox(
                    width: 44,
                    height: 44,
                    child: Icon(
                      Icons.tune_rounded,
                      size: 19,
                      color: activeCount > 0
                          ? Colors.white
                          : const Color(0xFF1D1D1B),
                    ),
                  ),
                ),
              ),
              if (activeCount > 0)
                Positioned(
                  top: -2,
                  right: -2,
                  child: Container(
                    constraints: const BoxConstraints(
                      minWidth: 17,
                      minHeight: 17,
                    ),
                    padding: const EdgeInsets.symmetric(horizontal: 4),
                    decoration: BoxDecoration(
                      color: FansivibeColors.surface,
                      borderRadius: BorderRadius.circular(999),
                      border: Border.all(
                        color: FansivibeColors.primary,
                        width: 1.5,
                      ),
                    ),
                    alignment: Alignment.center,
                    child: Text(
                      '$activeCount',
                      style: const TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w700,
                        color: FansivibeColors.primary,
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildActiveFilterBar() {
    final chips = <(String, VoidCallback)>[
      if (_selectedCategory != null)
        (_selectedCategory!.label, () => setState(() => _selectedCategory = null)),
      if (_selectedStatus != null)
        (_selectedStatus!.label, () => setState(() => _selectedStatus = null)),
      if (_selectedFreshness != null)
        (
          _selectedFreshness!.label,
          () => setState(() => _selectedFreshness = null),
        ),
      if (_searchText.trim().isNotEmpty)
        (
          '“${_searchText.trim()}”',
          () {
            _searchController.clear();
            setState(() => _searchText = '');
          },
        ),
    ];
    return Wrap(
      spacing: 6,
      runSpacing: 6,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        for (final (label, onClear) in chips)
          InkWell(
            onTap: onClear,
            borderRadius: BorderRadius.circular(999),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
              decoration: BoxDecoration(
                color: const Color(0xFFE3E9D8),
                borderRadius: BorderRadius.circular(999),
              ),
              child: Text(
                '$label ×',
                style: const TextStyle(
                  fontSize: 11.5,
                  fontWeight: FontWeight.w600,
                  color: FansivibeColors.primary,
                ),
              ),
            ),
          ),
        TextButton(
          onPressed: _resetAllFilters,
          style: TextButton.styleFrom(
            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
            minimumSize: const Size(0, 28),
            tapTargetSize: MaterialTapTargetSize.shrinkWrap,
          ),
          child: const Text(
            'Clear all',
            style: TextStyle(
              fontSize: 11.5,
              fontWeight: FontWeight.w600,
              color: Color(0xFF595852),
              decoration: TextDecoration.underline,
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildCategoryRail(BuildContext context) {
    final railHeight =
        MediaQuery.textScalerOf(context).scale(11.5) > 14 ? 112.0 : 94.0;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Explore by Category',
          style: TextStyle(
            fontFamily: FansivibeTypography.displayFamily,
            fontSize: 20,
            fontWeight: FontWeight.w700,
            color: Color(0xFF1D1D1B),
          ),
        ),
        const SizedBox(height: 10),
        SizedBox(
          height: railHeight,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            physics: const BouncingScrollPhysics(),
            itemCount: _approvedCategories.length,
            separatorBuilder: (_, _) => const SizedBox(width: 12),
            itemBuilder: (context, index) {
              final entry = _approvedCategories[index];
              final selected = _selectedCategory == entry;
              return Semantics(
                button: true,
                selected: selected,
                label: entry.label,
                child: InkWell(
                  onTap: () {
                    Navigator.of(context).push<void>(
                      MaterialPageRoute<void>(
                        builder: (_) => DiscoverCategoryScreen(
                          entryPoint: entry,
                          session: _categorySession,
                          sourceMode: DiscoveryMode.trending,
                          isGuest: isGuestUser || !AuthSession.isAuthenticated,
                        ),
                      ),
                    );
                  },
                  borderRadius: BorderRadius.circular(14),
                  child: SizedBox(
                    width: 68,
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Container(
                          width: 60,
                          height: 60,
                          padding: const EdgeInsets.all(3),
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            border: Border.all(
                              color: selected
                                  ? FansivibeColors.primary
                                  : Colors.transparent,
                              width: 2,
                            ),
                          ),
                          child: ClipOval(
                            child: AtelierImage(
                              assetPath: entry.assetPath,
                              fit: BoxFit.cover,
                            ),
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          entry.label,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 11.5,
                            fontWeight: selected
                                ? FontWeight.w700
                                : FontWeight.w500,
                            color: selected
                                ? FansivibeColors.primary
                                : const Color(0xFF595852),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildErrorState() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 24),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(
          color: FansivibeColors.error.withValues(alpha: 0.25),
        ),
      ),
      child: Column(
        children: [
          const Icon(
            Icons.cloud_off_rounded,
            size: 30,
            color: FansivibeColors.error,
          ),
          const SizedBox(height: 8),
          const Text(
            'Trends unavailable',
            style: TextStyle(
              fontFamily: FansivibeTypography.displayFamily,
              fontSize: 18,
              fontWeight: FontWeight.w700,
              color: Color(0xFF1D1D1B),
            ),
          ),
          const SizedBox(height: 5),
          const Text(
            'Could not load catalogue trend intelligence right now.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 12.5, color: Color(0xFF595852)),
          ),
          const SizedBox(height: 12),
          FansiButton.primary(
            label: 'Retry',
            icon: Icons.refresh_rounded,
            onPressed: _load,
          ),
        ],
      ),
    );
  }

  Widget _buildNoObservationsState() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 24),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(
          color: const Color(0xFF1D1D1B).withValues(alpha: 0.09),
        ),
      ),
      child: Column(
        children: [
          const Icon(
            Icons.insights_outlined,
            size: 30,
            color: FansivibeColors.primary,
          ),
          const SizedBox(height: 8),
          const Text(
            'No trend observations yet',
            style: TextStyle(
              fontFamily: FansivibeTypography.displayFamily,
              fontSize: 18,
              fontWeight: FontWeight.w700,
              color: Color(0xFF1D1D1B),
            ),
          ),
          const SizedBox(height: 5),
          Text(
            _response?.insufficientEvidenceReason?.trim().isNotEmpty == true
                ? _response!.insufficientEvidenceReason!
                : 'No catalogue trend observations were recorded in the current window.',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 12.5, color: Color(0xFF595852)),
          ),
        ],
      ),
    );
  }

  Widget _buildFilteredEmptyState() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 24),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(
          color: FansivibeColors.primary.withValues(alpha: 0.16),
        ),
      ),
      child: Column(
        children: [
          const Icon(
            Icons.search_off_rounded,
            size: 30,
            color: FansivibeColors.primary,
          ),
          const SizedBox(height: 8),
          const Text(
            'No matching trends',
            style: TextStyle(
              fontFamily: FansivibeTypography.displayFamily,
              fontSize: 18,
              fontWeight: FontWeight.w700,
              color: Color(0xFF1D1D1B),
            ),
          ),
          const SizedBox(height: 5),
          const Text(
            'Try clearing your search or filters to see all observed trends.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 12.5, color: Color(0xFF595852)),
          ),
          const SizedBox(height: 12),
          FilledButton(
            onPressed: _resetAllFilters,
            style: FilledButton.styleFrom(
              backgroundColor: FansivibeColors.primary,
              foregroundColor: FansivibeColors.surface,
              shape: const StadiumBorder(),
            ),
            child: const Text('Reset filters'),
          ),
        ],
      ),
    );
  }

  Widget _buildFeaturedHero(DiscoveryTrendItem item) {
    final status = TrendDisplayStatus.fromBackend(item.catalogActivityStatus);
    final signal = trendSignalStrengthLabel(item.confidence);
    final freshness = _freshnessLabel(item.lastObservedAt);
    final saved = _savedConcepts.contains(item.concept);

    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(24),
        border: Border.all(
          color: const Color(0xFF1D1D1B).withValues(alpha: 0.09),
        ),
        boxShadow: [
          BoxShadow(
            color: const Color(0xFF1D1D1B).withValues(alpha: 0.06),
            blurRadius: 18,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          AspectRatio(
            aspectRatio: 16 / 10,
            child: Stack(
              fit: StackFit.expand,
              children: [
                AtelierImage(
                  assetPath: _assetForCategory(item.category),
                  fit: BoxFit.cover,
                ),
                Positioned(
                  left: 12,
                  top: 12,
                  child: Wrap(
                    spacing: 6,
                    children: [
                      if (status != null)
                        _BadgePill(
                          label: status.label,
                          dark: true,
                        ),
                      if (item.fixtureDerived)
                        const _BadgePill(label: 'DEMO', dark: true),
                    ],
                  ),
                ),
                Positioned(
                  right: 12,
                  top: 12,
                  child: Semantics(
                    button: true,
                    label: saved
                        ? 'Remove saved trend: ${item.canonicalName}'
                        : 'Save trend: ${item.canonicalName}',
                    child: Material(
                      color: Colors.white.withValues(alpha: 0.94),
                      shape: const CircleBorder(),
                      child: InkWell(
                        onTap: () => _toggleSaveTrend(item),
                        customBorder: const CircleBorder(),
                        child: SizedBox(
                          width: 38,
                          height: 38,
                          child: Icon(
                            saved
                                ? Icons.bookmark_rounded
                                : Icons.bookmark_border_rounded,
                            size: 18,
                            color: saved
                                ? FansivibeColors.primary
                                : const Color(0xFF1D1D1B),
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 14, 16, 16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Wrap(
                  spacing: 8,
                  runSpacing: 4,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Text(
                      item.category.toUpperCase(),
                      style: const TextStyle(
                        fontSize: 10.5,
                        fontWeight: FontWeight.w700,
                        letterSpacing: 1.1,
                        color: FansivibeColors.primary,
                      ),
                    ),
                    if (signal != null) _BadgePill(label: signal),
                    if (freshness != null)
                      Text(
                        freshness,
                        style: const TextStyle(
                          fontSize: 11.5,
                          color: Color(0xFF6E6C64),
                        ),
                      ),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  item.canonicalName,
                  style: const TextStyle(
                    fontFamily: FansivibeTypography.displayFamily,
                    fontSize: 23,
                    fontWeight: FontWeight.w700,
                    height: 1.15,
                    color: Color(0xFF1D1D1B),
                  ),
                ),
                if (item.explanation.summary.trim().isNotEmpty) ...[
                  const SizedBox(height: 5),
                  Text(
                    item.explanation.summary,
                    style: const TextStyle(
                      fontSize: 13,
                      height: 1.4,
                      color: Color(0xFF595852),
                    ),
                  ),
                ],
                const SizedBox(height: 14),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    FilledButton(
                      onPressed: () => _openTrendDetail(item),
                      style: FilledButton.styleFrom(
                        backgroundColor: FansivibeColors.primary,
                        foregroundColor: FansivibeColors.surface,
                        shape: const StadiumBorder(),
                        minimumSize: const Size(0, 40),
                      ),
                      child: const Text('Explore Trend'),
                    ),
                    OutlinedButton(
                      onPressed: () =>
                          _openTrendDetail(item, scrollToProducts: true),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: FansivibeColors.primary,
                        shape: const StadiumBorder(),
                        minimumSize: const Size(0, 40),
                        side: BorderSide(
                          color: FansivibeColors.primary.withValues(alpha: 0.35),
                        ),
                      ),
                      child: const Text('Shop the Trend'),
                    ),
                    TextButton.icon(
                      onPressed: _handleWardrobeHandoff,
                      icon: const Icon(Icons.checkroom_outlined, size: 16),
                      label: const Text('Style with My Wardrobe'),
                      style: TextButton.styleFrom(
                        foregroundColor: FansivibeColors.primary,
                        minimumSize: const Size(0, 40),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildWhyTrendingBlock(DiscoveryTrendItem item) {
    final availableSignals = item.signals.where((s) => s.available).toList();
    final lines = <String>[
      ...item.reasons,
      for (final s in availableSignals)
        if (s.detail != null && s.detail!.trim().isNotEmpty) s.detail!,
    ];
    if (lines.isEmpty && item.observationCount <= 0) {
      return const SizedBox.shrink();
    }
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFFE3E9D8).withValues(alpha: 0.72),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(
          color: FansivibeColors.primary.withValues(alpha: 0.14),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            "Why it's trending",
            style: TextStyle(
              fontFamily: FansivibeTypography.displayFamily,
              fontSize: 17,
              fontWeight: FontWeight.w700,
              color: Color(0xFF1D1D1B),
            ),
          ),
          const SizedBox(height: 6),
          Text(
            '${item.observationCount} catalogue ${item.observationCount == 1 ? 'observation' : 'observations'} across ${item.distinctProducts} ${item.distinctProducts == 1 ? 'product' : 'products'} and ${item.distinctSources} ${item.distinctSources == 1 ? 'source' : 'sources'}.',
            style: const TextStyle(
              fontSize: 12.5,
              fontWeight: FontWeight.w600,
              color: FansivibeColors.primary,
            ),
          ),
          if (lines.isNotEmpty) ...[
            const SizedBox(height: 8),
            for (final line in lines.take(3))
              Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Padding(
                      padding: EdgeInsets.only(top: 5),
                      child: Icon(
                        Icons.circle,
                        size: 5,
                        color: FansivibeColors.primary,
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        line,
                        style: const TextStyle(
                          fontSize: 12.5,
                          height: 1.35,
                          color: Color(0xFF41423B),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ],
      ),
    );
  }

  List<Widget> _buildGroupedFeed(List<DiscoveryTrendItem> items) {
    final grouped = <TrendDisplayStatus?, List<DiscoveryTrendItem>>{};
    for (final item in items) {
      final status = TrendDisplayStatus.fromBackend(item.catalogActivityStatus);
      grouped.putIfAbsent(status, () => []).add(item);
    }

    final orderedKeys = <TrendDisplayStatus?>[
      TrendDisplayStatus.rising,
      TrendDisplayStatus.sustained,
      TrendDisplayStatus.worthWatching,
      TrendDisplayStatus.declining,
      null,
    ].where(grouped.containsKey);

    final widgets = <Widget>[];
    for (final key in orderedKeys) {
      final sectionItems = grouped[key]!;
      widgets.add(
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: Text(
            key?.label ?? 'More observed trends',
            style: const TextStyle(
              fontFamily: FansivibeTypography.displayFamily,
              fontSize: 19,
              fontWeight: FontWeight.w700,
              color: Color(0xFF1D1D1B),
            ),
          ),
        ),
      );
      for (final item in sectionItems) {
        widgets.add(_buildTrendCard(item));
        widgets.add(const SizedBox(height: 12));
      }
      widgets.add(const SizedBox(height: 8));
    }
    return widgets;
  }

  Widget _buildTrendCard(DiscoveryTrendItem item) {
    final status = TrendDisplayStatus.fromBackend(item.catalogActivityStatus);
    final signal = trendSignalStrengthLabel(item.confidence);
    final freshness = _freshnessLabel(item.lastObservedAt);
    final saved = _savedConcepts.contains(item.concept);

    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(
          color: const Color(0xFF1D1D1B).withValues(alpha: 0.09),
        ),
      ),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => _openTrendDetail(item),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: SizedBox(
                  width: 84,
                  height: 98,
                  child: AtelierImage(
                    assetPath: _assetForCategory(item.category),
                    fit: BoxFit.cover,
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            item.category.toUpperCase(),
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontSize: 10,
                              fontWeight: FontWeight.w700,
                              letterSpacing: 1.0,
                              color: FansivibeColors.primary,
                            ),
                          ),
                        ),
                        Semantics(
                          button: true,
                          label: saved
                              ? 'Remove saved trend: ${item.canonicalName}'
                              : 'Save trend: ${item.canonicalName}',
                          child: InkWell(
                            onTap: () => _toggleSaveTrend(item),
                            borderRadius: BorderRadius.circular(999),
                            child: Padding(
                              padding: const EdgeInsets.all(4),
                              child: Icon(
                                saved
                                    ? Icons.bookmark_rounded
                                    : Icons.bookmark_border_rounded,
                                size: 18,
                                color: saved
                                    ? FansivibeColors.primary
                                    : const Color(0xFF595852),
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                    Text(
                      item.canonicalName,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontFamily: FansivibeTypography.displayFamily,
                        fontSize: 17,
                        fontWeight: FontWeight.w700,
                        height: 1.2,
                        color: Color(0xFF1D1D1B),
                      ),
                    ),
                    if (item.explanation.summary.trim().isNotEmpty) ...[
                      const SizedBox(height: 3),
                      Text(
                        item.explanation.summary,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 12,
                          height: 1.32,
                          color: Color(0xFF595852),
                        ),
                      ),
                    ],
                    const SizedBox(height: 7),
                    Wrap(
                      spacing: 6,
                      runSpacing: 4,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: [
                        if (status != null)
                          _BadgePill(label: status.label, dark: true),
                        if (signal != null) _BadgePill(label: signal),
                        if (freshness != null)
                          Text(
                            freshness,
                            style: const TextStyle(
                              fontSize: 11,
                              color: Color(0xFF6E6C64),
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'View Trend →',
                      style: const TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                        color: FansivibeColors.primary,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _TrendDetailSheet extends StatefulWidget {
  const _TrendDetailSheet({
    required this.item,
    required this.response,
    required this.repository,
    required this.isGuest,
    required this.isSaved,
    required this.imageAsset,
    required this.freshnessLabel,
    required this.scrollToProducts,
    required this.onToggleSave,
    required this.onSignInTap,
    required this.onOpenWardrobe,
  });

  final DiscoveryTrendItem item;
  final DiscoveryTrendingResponse? response;
  final DiscoverRepository repository;
  final bool isGuest;
  final bool isSaved;
  final String imageAsset;
  final String? freshnessLabel;
  final bool scrollToProducts;
  final VoidCallback onToggleSave;
  final VoidCallback onSignInTap;
  final VoidCallback onOpenWardrobe;

  @override
  State<_TrendDetailSheet> createState() => _TrendDetailSheetState();
}

class _TrendDetailSheetState extends State<_TrendDetailSheet> {
  bool _loadingProducts = true;
  bool _productsFailed = false;
  List<ProductRecommendationItem> _products = const [];
  CompleteLooksDiscoveryResponse? _wardrobeLooks;

  @override
  void initState() {
    super.initState();
    _loadDetail();
  }

  Future<void> _loadDetail() async {
    setState(() {
      _loadingProducts = true;
      _productsFailed = false;
    });

    final productsFuture = widget.repository.getForYouRecommendations(
      page: 1,
      pageSize: 6,
      q: widget.item.canonicalName,
      includeSynthetic: false,
      isGuest: widget.isGuest,
    );
    final looksFuture = !widget.isGuest
        ? widget.repository.getCompleteLooks(
            limit: 4,
            allowWardrobe: true,
            includeSynthetic: false,
          )
        : null;

    final productsResult = await productsFuture;
    final looksResult = looksFuture != null ? await looksFuture : null;
    if (!mounted) return;
    setState(() {
      _loadingProducts = false;
      if (productsResult.isSuccess && productsResult.response != null) {
        _products = productsResult.response!.items;
      } else {
        _productsFailed = true;
      }
      if (looksResult != null && looksResult.isSuccess) {
        _wardrobeLooks = looksResult.response;
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final item = widget.item;
    final status = TrendDisplayStatus.fromBackend(item.catalogActivityStatus);
    final signal = trendSignalStrengthLabel(item.confidence);
    final availableSignals = item.signals.where((s) => s.available).toList();
    final wardrobeLooksCount = _wardrobeLooks?.looks
            .where((l) => l.wardrobeItemCount > 0)
            .length ??
        0;

    return Container(
      constraints: BoxConstraints(
        maxHeight: MediaQuery.of(context).size.height * 0.9,
      ),
      decoration: const BoxDecoration(
        color: FansivibeColors.surface,
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      clipBehavior: Clip.antiAlias,
      child: SafeArea(
        top: false,
        child: Column(
          children: [
            const SizedBox(height: 10),
            Container(
              width: 38,
              height: 4,
              decoration: BoxDecoration(
                color: FansivibeColors.outlineVariant,
                borderRadius: BorderRadius.circular(999),
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 8, 12, 6),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      item.canonicalName,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontFamily: FansivibeTypography.displayFamily,
                        fontSize: 21,
                        fontWeight: FontWeight.w700,
                        color: Color(0xFF1D1D1B),
                      ),
                    ),
                  ),
                  IconButton(
                    onPressed: () => Navigator.of(context).pop(),
                    icon: const Icon(Icons.close_rounded),
                  ),
                ],
              ),
            ),
            Expanded(
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(20, 6, 20, 24),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    ClipRRect(
                      borderRadius: BorderRadius.circular(18),
                      child: AspectRatio(
                        aspectRatio: 16 / 9,
                        child: AtelierImage(
                          assetPath: widget.imageAsset,
                          fit: BoxFit.cover,
                        ),
                      ),
                    ),
                    const SizedBox(height: 12),
                    Wrap(
                      spacing: 8,
                      runSpacing: 6,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: [
                        Text(
                          item.category.toUpperCase(),
                          style: const TextStyle(
                            fontSize: 10.5,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 1.1,
                            color: FansivibeColors.primary,
                          ),
                        ),
                        if (status != null)
                          _BadgePill(label: status.label, dark: true),
                        if (signal != null) _BadgePill(label: signal),
                        if (widget.freshnessLabel != null)
                          Text(
                            widget.freshnessLabel!,
                            style: const TextStyle(
                              fontSize: 11.5,
                              color: Color(0xFF6E6C64),
                            ),
                          ),
                      ],
                    ),
                    if (item.explanation.summary.trim().isNotEmpty) ...[
                      const SizedBox(height: 10),
                      Text(
                        item.explanation.summary,
                        style: const TextStyle(
                          fontSize: 13.5,
                          height: 1.42,
                          color: Color(0xFF41423B),
                        ),
                      ),
                    ],
                    const SizedBox(height: 18),

                    // Why it is trending
                    const Text(
                      'Why it is trending',
                      style: TextStyle(
                        fontFamily: FansivibeTypography.displayFamily,
                        fontSize: 18,
                        fontWeight: FontWeight.w700,
                        color: Color(0xFF1D1D1B),
                      ),
                    ),
                    const SizedBox(height: 8),
                    for (final reason in item.reasons)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 5),
                        child: Text(
                          '• $reason',
                          style: const TextStyle(
                            fontSize: 12.5,
                            height: 1.35,
                            color: Color(0xFF41423B),
                          ),
                        ),
                      ),
                    for (final s in availableSignals)
                      Padding(
                        padding: const EdgeInsets.only(bottom: 5),
                        child: Text(
                          '• ${s.metric}: ${s.value ?? 'available'}${s.unit != null ? ' ${s.unit}' : ''}',
                          style: const TextStyle(
                            fontSize: 12.5,
                            height: 1.35,
                            color: Color(0xFF41423B),
                          ),
                        ),
                      ),
                    const SizedBox(height: 16),

                    // Signal sources (honest)
                    const Text(
                      'Signal sources',
                      style: TextStyle(
                        fontFamily: FansivibeTypography.displayFamily,
                        fontSize: 18,
                        fontWeight: FontWeight.w700,
                        color: Color(0xFF1D1D1B),
                      ),
                    ),
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: [
                        _BadgePill(
                          label:
                              'Internal catalogue (${item.distinctSources} ${item.distinctSources == 1 ? 'source' : 'sources'})',
                        ),
                        const _BadgePill(label: 'External demand: not connected'),
                      ],
                    ),
                    const SizedBox(height: 20),

                    // Shop the Trend
                    const Text(
                      'Shop the Trend',
                      style: TextStyle(
                        fontFamily: FansivibeTypography.displayFamily,
                        fontSize: 18,
                        fontWeight: FontWeight.w700,
                        color: Color(0xFF1D1D1B),
                      ),
                    ),
                    const SizedBox(height: 10),
                    if (_loadingProducts)
                      const Padding(
                        padding: EdgeInsets.symmetric(vertical: 16),
                        child: Center(
                          child: CircularProgressIndicator(
                            color: FansivibeColors.primary,
                          ),
                        ),
                      )
                    else if (_productsFailed)
                      const Text(
                        'Could not load matched products right now.',
                        style: TextStyle(
                          fontSize: 12.5,
                          color: FansivibeColors.error,
                        ),
                      )
                    else if (_products.isEmpty)
                      const Text(
                        'No matched catalogue products found for this trend yet.',
                        style: TextStyle(
                          fontSize: 12.5,
                          color: Color(0xFF595852),
                        ),
                      )
                    else
                      Column(
                        children: [
                          for (final p in _products)
                            Padding(
                              padding: const EdgeInsets.only(bottom: 10),
                              child: _TrendProductRow(
                                product: p,
                                onTap: () => showModalBottomSheet<void>(
                                  context: context,
                                  isScrollControlled: true,
                                  useSafeArea: true,
                                  backgroundColor: Colors.transparent,
                                  builder: (_) => ProductOfferComparisonSheet(
                                    product:
                                        ForYouProductItem.fromRecommendation(p),
                                    repository: widget.repository,
                                  ),
                                ),
                              ),
                            ),
                        ],
                      ),
                    const SizedBox(height: 20),

                    // Style with My Wardrobe
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: FansivibeColors.primary,
                        borderRadius: BorderRadius.circular(18),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'Style with My Wardrobe',
                            style: TextStyle(
                              fontFamily: FansivibeTypography.displayFamily,
                              fontSize: 19,
                              fontWeight: FontWeight.w700,
                              color: FansivibeColors.surface,
                            ),
                          ),
                          const SizedBox(height: 5),
                          Text(
                            widget.isGuest
                                ? 'Sign in to see how this trend pairs with clothes you own.'
                                : (wardrobeLooksCount > 0
                                      ? '$wardrobeLooksCount wardrobe-matched ${wardrobeLooksCount == 1 ? 'look' : 'looks'} ready in your account.'
                                      : 'Add pieces to your wardrobe to build outfits around this trend.'),
                            style: TextStyle(
                              fontSize: 12.5,
                              height: 1.38,
                              color: FansivibeColors.surface.withValues(
                                alpha: 0.88,
                              ),
                            ),
                          ),
                          const SizedBox(height: 12),
                          FilledButton(
                            onPressed: widget.isGuest
                                ? widget.onSignInTap
                                : widget.onOpenWardrobe,
                            style: FilledButton.styleFrom(
                              backgroundColor: FansivibeColors.surface,
                              foregroundColor: FansivibeColors.primary,
                              shape: const StadiumBorder(),
                              minimumSize: const Size(0, 42),
                            ),
                            child: Text(
                              widget.isGuest
                                  ? 'Sign in to unlock'
                                  : (wardrobeLooksCount > 0
                                        ? 'Build this outfit'
                                        : 'Add clothes to wardrobe'),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _TrendProductRow extends StatelessWidget {
  const _TrendProductRow({required this.product, required this.onTap});

  final ProductRecommendationItem product;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final imageUrl = product.imageUrls.isNotEmpty ? product.imageUrls.first : '';
    final priceText = product.price != null
        ? '${product.currency.toUpperCase() == 'INR' ? '₹' : '${product.currency.toUpperCase()} '}${product.price!.round()}'
        : 'Price unavailable';

    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(14),
      child: Container(
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(
            color: const Color(0xFF1D1D1B).withValues(alpha: 0.09),
          ),
        ),
        child: Row(
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(10),
              child: SizedBox(
                width: 56,
                height: 66,
                child: AtelierImage(assetPath: imageUrl, fit: BoxFit.cover),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (product.brand != null && product.brand!.trim().isNotEmpty)
                    Text(
                      product.brand!,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontSize: 10.5,
                        fontWeight: FontWeight.w600,
                        color: Color(0xFF6E6C64),
                      ),
                    ),
                  Text(
                    product.title,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w600,
                      color: Color(0xFF1D1D1B),
                    ),
                  ),
                  const SizedBox(height: 3),
                  Text(
                    priceText,
                    style: const TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w700,
                      color: FansivibeColors.primary,
                    ),
                  ),
                ],
              ),
            ),
            const Icon(
              Icons.chevron_right_rounded,
              color: Color(0xFF595852),
            ),
          ],
        ),
      ),
    );
  }
}

class _BadgePill extends StatelessWidget {
  const _BadgePill({required this.label, this.dark = false});

  final String label;
  final bool dark;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
      decoration: BoxDecoration(
        color: dark ? FansivibeColors.primary : const Color(0xFFE3E9D8),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 10.5,
          fontWeight: FontWeight.w700,
          color: dark ? FansivibeColors.surface : FansivibeColors.primary,
        ),
      ),
    );
  }
}

class _TrendPill extends StatelessWidget {
  const _TrendPill({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      selected: selected,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(999),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
          decoration: BoxDecoration(
            color: selected ? FansivibeColors.primary : const Color(0xFFF0E9D8),
            borderRadius: BorderRadius.circular(999),
            border: Border.all(
              color: selected
                  ? FansivibeColors.primary
                  : const Color(0xFF1D1D1B).withValues(alpha: 0.1),
            ),
          ),
          child: Text(
            label,
            style: TextStyle(
              fontSize: 12.5,
              fontWeight: FontWeight.w600,
              color: selected
                  ? FansivibeColors.surface
                  : const Color(0xFF1D1D1B),
            ),
          ),
        ),
      ),
    );
  }
}
