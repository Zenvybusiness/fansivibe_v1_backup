import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/discover/data/discover_2_catalogue.dart';
import 'package:fansivibe/features/discover/domain/discover_2_session.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_detail_screen.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:fansivibe/features/discover/presentation/complete_looks/adaptive_complete_looks_view.dart';
import 'package:fansivibe/features/discover/presentation/for_you/adaptive_for_you_view.dart';
import 'package:fansivibe/features/discover/presentation/trending/adaptive_trending_view.dart';
import 'package:fansivibe/features/discover/presentation/look_details_screen.dart';
import 'package:fansivibe/shared/components/fansi_editorial.dart';
import 'package:flutter/material.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discovery_edit.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/discover/data/discover_mock_data.dart';
import 'package:fansivibe/features/discover/discover.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discover_widgets.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_service.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_service.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_service.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_service.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_service.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_service.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/components/curated_outfit_card.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/utils/user_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Active Discover feed tabs matching Trending.jpg and ForYou.jpg.
enum _DiscoverTab { trending, forYou, complete }

/// The Discover screen — high-fashion editorial inspiration & discovery.
///
/// Implements the two distinct tab states:
/// - [Trending]: The DEFAULT Discover screen for new users (matching Trending.jpg)
/// - [For You]: Personalized feed & calibration path shown only upon explicit tap (matching ForYou.jpg)
class DiscoverScreen extends StatefulWidget {
  /// Creates a [DiscoverScreen].
  const DiscoverScreen({
    super.key,
    this.repository,
    this.wardrobeRepository,
    this.userProfileRepository,
    this.isEstablishedUser,
    this.colorGuidanceServiceFactory,
    this.garmentGuidanceServiceFactory,
    this.outfitGuidanceServiceFactory,
    this.aestheticGuidanceServiceFactory,
    this.occasionGuidanceServiceFactory,
    this.trendIntelligenceServiceFactory,
    this.enableCategoryExperience,
    this.isPrototypeCatalogFeed = false,
    this.initialCategoryLabel,
    this.initialStyleFilter,
    this.onboardingJourneyId,
  });

  final String? initialCategoryLabel;
  final String? initialStyleFilter;
  final String? onboardingJourneyId;

  /// Injectable for tests; when null the screen owns its own repository.
  final DiscoverRepository? repository;

  /// Wardrobe source for clothes; injectable for tests.
  final WardrobeRepository? wardrobeRepository;

  /// Optional profile repository for persisting supported Refine choices.
  final UserProfileRepository? userProfileRepository;

  /// Override for whether the user is considered an established user.
  /// When null, computes authoritative status dynamically via user/learning state.
  final bool? isEstablishedUser;

  /// Optional color-guidance service factory. Production supplies none; the
  /// K9.3 synthetic contract stays hidden until it is customer-eligible.
  final ColorGuidanceService Function()? colorGuidanceServiceFactory;
  final GarmentGuidanceService Function()? garmentGuidanceServiceFactory;
  final OutfitGuidanceService Function()? outfitGuidanceServiceFactory;
  final AestheticGuidanceService Function()? aestheticGuidanceServiceFactory;

  /// Optional K13 occasion-guidance service factory. Production supplies none.
  final OccasionGuidanceService Function()? occasionGuidanceServiceFactory;

  /// Optional K14.3 trend-intelligence service factory. Production supplies none.
  final TrendIntelligenceService Function()? trendIntelligenceServiceFactory;

  /// Optional override for D03-R1 category-specific Discover 2.0 experiences.
  /// Defaults to [AppConfig.discoverCategoryExperienceEnabledForBuild];
  /// production eligibility still requires its explicit approval define.
  final bool? enableCategoryExperience;

  /// When true (offline development candidate), labels the Catalog Feed
  /// explicitly as local prototype fixtures separate from live backend data.
  final bool isPrototypeCatalogFeed;

  @override
  State<DiscoverScreen> createState() => _DiscoverScreenState();
}

class _DiscoverScreenState extends State<DiscoverScreen> {
  bool get _categoryExperienceEnabled =>
      AppConfig.discoverCategoryExperienceEnabledForBuild &&
      (widget.enableCategoryExperience ?? true);

  String _searchQuery = '';
  final TextEditingController _searchController = TextEditingController();
  final TextEditingController _forYouSearchController = TextEditingController();
  final FocusNode _forYouSearchFocusNode = FocusNode();
  final TextEditingController _completeLooksSearchController =
      TextEditingController();
  final FocusNode _completeLooksSearchFocusNode = FocusNode();
  final ScrollController _landingScrollController = ScrollController();
  final DiscoverySession _categorySession = DiscoverySession();
  int _forYouSavedCount = 0;
  int _completeLooksSavedCount = 0;

  // Initial state for new user: TRENDING is active!
  _DiscoverTab _tab = _DiscoverTab.trending;

  // Selected category in Atelier rail
  String _selectedCategory = 'Clothing';

  // Saved look IDs synced reactively with LocalStorage
  late Set<String> _savedLookIds;

  // Filter states (`all` = omitted from the backend query).
  String _selectedOccasion = 'all';
  String _selectedStyle = 'all';
  String _selectedFit = 'all';

  // Filter options
  List<FilterOption> _occasionOptions = OccasionFilters.options;
  List<FilterOption> _styleOptions = StyleFilters.options;
  List<FilterOption> _fitOptions = FitFilters.options;

  late final DiscoverRepository _repository;

  bool _loading = false;
  DiscoverFailure? _failure;
  List<LookSummary> _items = [];
  String? _nextCursor;
  bool _hasMore = false;
  bool _loadingMore = false;
  bool _feedLoaded = false;

  // For You bucket: separate feed state per tab
  bool _forYouLoading = false;
  bool _forYouLoaded = false;
  DiscoverFailure? _forYouFailure;
  List<LookSummary> _forYouItems = [];
  String? _forYouCursor;
  bool _forYouHasMore = false;
  bool _forYouLoadingMore = false;
  bool _forYouPersonalized = false;

  // Trending intelligence state (GET /v1/discovery/trending)
  bool _trendingLoading = false;
  DiscoveryTrendingResponse? _trendingResponse;
  TrendIntelligenceService? _trendIntelligenceService;

  @override
  void initState() {
    super.initState();
    _savedLookIds = Set<String>.from(LocalStorage.savedLookIds);
    _repository = widget.repository ?? DiscoverRepositoryImpl();
    _trendIntelligenceService = widget.trendIntelligenceServiceFactory?.call();
    final initialCategoryLabel = widget.initialCategoryLabel;
    final initialCategory = Category.values
        .where((category) => category.label == initialCategoryLabel)
        .firstOrNull;
    final initialEntryPoint =
        DiscoverCategoryEntryPoint.fromLabel(initialCategoryLabel ?? '') ??
        DiscoverCategoryEntryPoint.values
            .where(
              (point) =>
                  point.canonicalCategory == initialCategory ||
                  point.subExperiences.contains(initialCategory),
            )
            .firstOrNull;
    if (widget.onboardingJourneyId != null && initialEntryPoint != null) {
      _selectedCategory = initialEntryPoint.label;
    }
    if (widget.onboardingJourneyId != null &&
        initialCategory != null &&
        initialEntryPoint != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!mounted || !_categoryExperienceEnabled) return;
        Navigator.of(context).push<void>(
          MaterialPageRoute<void>(
            builder: (_) => DiscoverCategoryScreen(
              entryPoint: initialEntryPoint,
              session: _categorySession,
              initialCategory: initialCategory,
              onboardingJourneyId: widget.onboardingJourneyId,
            ),
          ),
        );
      });
    }
    final initialStyle = widget.initialStyleFilter;
    if (initialStyle != null &&
        StyleFilters.options.any((option) => option.id == initialStyle)) {
      _selectedStyle = initialStyle;
      _styleOptions = StyleFilters.options
          .map((o) => o.copyWith(isSelected: o.id == initialStyle))
          .toList();
    }
    AuthSession.authVersion.addListener(_handleAuthVersionChanged);

    // If an external repository is injected (e.g. in test suites), fetch feed immediately.
    // In production, when user is not a guest, refresh feed as well.
    if (!isGuestUser) {
      _refresh();
      _loadTrendingIntelligence();
    }
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_handleAuthVersionChanged);
    _trendIntelligenceService?.dispose();
    _searchController.dispose();
    _forYouSearchController.dispose();
    _forYouSearchFocusNode.dispose();
    _completeLooksSearchController.dispose();
    _completeLooksSearchFocusNode.dispose();
    _landingScrollController.dispose();
    _categorySession.dispose();
    super.dispose();
  }

  void _handleCategoryTap(DiscoverCategoryEntryPoint entryPoint) {
    setState(() => _selectedCategory = entryPoint.label);
    if (!_categoryExperienceEnabled) return;
    Navigator.of(context).push<void>(
      MaterialPageRoute<void>(
        builder: (_) => DiscoverCategoryScreen(
          entryPoint: entryPoint,
          session: _categorySession,
          sourceMode: _tab == _DiscoverTab.forYou
              ? DiscoveryMode.forYou
              : DiscoveryMode.trending,
        ),
      ),
    );
  }

  void _handleAuthVersionChanged() {
    if (!mounted) return;
    setState(() {
      _forYouPersonalized = false;
      _forYouItems = [];
      _forYouLoaded = false;
      _feedLoaded = false;
      _items = [];
      _nextCursor = null;
      _hasMore = false;
      _loading = false;
      _loadingMore = false;
      _failure = null;
      _forYouCursor = null;
      _forYouHasMore = false;
      _forYouLoading = false;
      _forYouLoadingMore = false;
      _forYouFailure = null;
      _trendingLoading = false;
      _trendingResponse = null;
      _savedLookIds = Set<String>.from(LocalStorage.savedLookIds);
      _forYouSavedCount = 0;
      _completeLooksSavedCount = 0;
    });
    if (AuthSession.isAuthenticated) {
      _refresh();
      _loadTrendingIntelligence();
    }
  }

  Future<void> _loadTrendingIntelligence() async {
    final account = AuthSession.authVersion.value;
    if (!AuthSession.isAuthenticated) {
      return;
    }

    setState(() {
      _trendingLoading = true;
    });

    try {
      final result = await _repository.getTrending();
      if (!mounted || account != AuthSession.authVersion.value) return;
      setState(() {
        _trendingLoading = false;
        if (result.isSuccess) {
          _trendingResponse = result.response;
        } else {
          _trendingResponse = null;
        }
      });
    } catch (_) {
      if (!mounted || account != AuthSession.authVersion.value) return;
      setState(() {
        _trendingLoading = false;
        _trendingResponse = null;
      });
    }
  }

  String? _activeOrNull(String id) => id == 'all' ? null : id;

  /// Authoritative check for whether the current user is an established/existing user.
  bool get _isEstablishedUser {
    if (widget.isEstablishedUser != null) {
      return widget.isEstablishedUser!;
    }
    // Auth boundary: local leftovers (returning flags, saved items,
    // wardrobe, signals, prefs) are not a session. Without a live
    // session there is no personalized For You — only Trending/guest.
    if (!AuthSession.isAuthenticated) return false;
    // 1. Returning user explicitly marked
    if (UserSession.isReturningUser || LocalStorage.isReturningUser) {
      return true;
    }
    // 2. Previously had saved wardrobe items
    if (UserSession.hasSavedWardrobeItem || LocalStorage.hasSavedWardrobeItem) {
      return true;
    }
    // 3. User has wardrobe items in learning service
    try {
      if (LearningService.instance.wardrobe.isNotEmpty) return true;
    } catch (_) {}
    // 4. Saved looks or signals in learning service or local storage
    if (LocalStorage.savedLookIds.isNotEmpty) return true;
    try {
      if (LearningService.instance.savedLooks.isNotEmpty) return true;
      if (LearningService.instance.signals.isNotEmpty) return true;
    } catch (_) {}
    // 5. Configured user profile / preferences
    if (LocalStorage.userProfile.isNotEmpty) return true;
    try {
      if (LearningService.instance.preferredOccasions.isNotEmpty ||
          LearningService.instance.styleType != null ||
          LearningService.instance.face != null) {
        return true;
      }
    } catch (_) {}
    // 6. Authenticated user who has completed initial exploration
    if (AuthSession.isAuthenticated &&
        !UserSession.isNewUserInInitialExploration) {
      return true;
    }
    return false;
  }

  Future<void> _refresh() async {
    final account = AuthSession.authVersion.value;
    if (isGuestUser) return;
    setState(() {
      _loading = true;
      _failure = null;
    });
    final result = await _repository.getLookFeed(
      occasion: _activeOrNull(_selectedOccasion),
      style: _activeOrNull(_selectedStyle),
      fit: _activeOrNull(_selectedFit),
    );
    if (!mounted || account != AuthSession.authVersion.value) return;
    setState(() {
      _loading = false;
      if (result.isPage) {
        _feedLoaded = true;
        _items = result.page!.items;
        _nextCursor = result.page!.nextCursor;
        _hasMore = result.page!.hasMore;
      } else {
        _feedLoaded = false;
        _failure = result.failure;
        _items = [];
        _nextCursor = null;
        _hasMore = false;
      }
    });
  }

  Future<void> _loadMore() async {
    final account = AuthSession.authVersion.value;
    if (isGuestUser && widget.repository == null) return;
    if (_loadingMore || !_hasMore || _nextCursor == null) return;
    setState(() => _loadingMore = true);
    final result = await _repository.getLookFeed(
      occasion: _activeOrNull(_selectedOccasion),
      style: _activeOrNull(_selectedStyle),
      fit: _activeOrNull(_selectedFit),
      cursor: _nextCursor,
    );
    if (!mounted || account != AuthSession.authVersion.value) return;
    setState(() => _loadingMore = false);
    if (result.isPage) {
      setState(() {
        _items = [..._items, ...result.page!.items];
        _nextCursor = result.page!.nextCursor;
        _hasMore = result.page!.hasMore;
      });
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(_failureCopy(result.failure)),
          backgroundColor: FansivibeColors.accentGold,
          behavior: SnackBarBehavior.floating,
          shape: RoundedRectangleBorder(
            borderRadius: FansivibeRadius.smdBorder,
          ),
        ),
      );
    }
  }

  void _selectTab(_DiscoverTab tab) {
    if (_tab == tab) return;
    setState(() => _tab = tab);
    if (tab == _DiscoverTab.forYou && !_forYouLoaded) _refreshForYou();
    if (tab == _DiscoverTab.trending &&
        _trendingResponse == null &&
        !_trendingLoading) {
      _loadTrendingIntelligence();
    }
  }

  Future<void> _refreshForYou() async {
    final account = AuthSession.authVersion.value;
    // Auth boundary: never request the personalized feed while signed
    // out (injected test repos keep their scripted contract).
    if (!AuthSession.isAuthenticated && widget.repository == null) return;
    if (isGuestUser && widget.repository == null) return;
    setState(() {
      _forYouLoading = true;
      _forYouFailure = null;
    });
    final result = await _repository.getForYouFeed();
    if (!mounted || account != AuthSession.authVersion.value) return;
    setState(() {
      _forYouLoading = false;
      _forYouLoaded = true;
      if (result.isPage) {
        _forYouItems = result.page!.items;
        _forYouCursor = result.page!.nextCursor;
        _forYouHasMore = result.page!.hasMore;
        _forYouPersonalized = result.page!.personalized;
      } else {
        _forYouFailure = result.failure;
        _forYouItems = [];
        _forYouCursor = null;
        _forYouHasMore = false;
        _forYouPersonalized = false;
      }
    });
  }

  Future<void> _loadMoreForYou() async {
    final account = AuthSession.authVersion.value;
    if (!AuthSession.isAuthenticated && widget.repository == null) return;
    if (isGuestUser && widget.repository == null) return;
    if (_forYouLoadingMore || !_forYouHasMore || _forYouCursor == null) return;
    setState(() => _forYouLoadingMore = true);
    final result = await _repository.getForYouFeed(cursor: _forYouCursor);
    if (!mounted || account != AuthSession.authVersion.value) return;
    setState(() => _forYouLoadingMore = false);
    if (result.isPage) {
      setState(() {
        final seen = _forYouItems.map((e) => e.id).toSet();
        _forYouItems = [
          ..._forYouItems,
          ...result.page!.items.where((e) => seen.add(e.id)),
        ];
        _forYouCursor = result.page!.nextCursor;
        _forYouHasMore = result.page!.hasMore;
        _forYouPersonalized = result.page!.personalized;
      });
    }
  }

  static String _failureCopy(DiscoverFailure? failure) {
    switch (failure) {
      case DiscoverFailure.unauthorized:
        return 'Your session expired. Please sign in again.';
      case DiscoverFailure.invalidInput:
        return 'These filters aren\u2019t supported by the current look catalog yet.';
      case DiscoverFailure.rateLimited:
        return 'Too many requests. Please try again shortly.';
      case DiscoverFailure.networkError:
        return 'Check your connection and try again.';
      case DiscoverFailure.unknown:
      case null:
        return 'Something went wrong. Please try again.';
    }
  }

  void _onOccasionChanged(FilterOption option) {
    setState(() {
      _selectedOccasion = option.id;
      _occasionOptions = _occasionOptions
          .map((o) => o.copyWith(isSelected: o.id == option.id))
          .toList();
    });
    _refresh();
  }

  void _onStyleChanged(FilterOption option) {
    setState(() {
      _selectedStyle = option.id;
      _styleOptions = _styleOptions
          .map((o) => o.copyWith(isSelected: o.id == option.id))
          .toList();
    });
    _refresh();
  }

  void _onFitChanged(FilterOption option) {
    setState(() {
      _selectedFit = option.id;
      _fitOptions = _fitOptions
          .map((o) => o.copyWith(isSelected: o.id == option.id))
          .toList();
    });
    _refresh();
  }

  void _onSearchChanged(String query) {
    setState(() {
      _searchQuery = query;
    });
  }

  void _clearSearch() {
    _searchController.clear();
    setState(() {
      _searchQuery = '';
    });
  }

  void _resetAll() {
    _searchController.clear();
    setState(() {
      _searchQuery = '';
      _selectedOccasion = 'all';
      _selectedStyle = 'all';
      _selectedFit = 'all';
      _occasionOptions = OccasionFilters.options;
      _styleOptions = StyleFilters.options;
      _fitOptions = FitFilters.options;
    });
    _refresh();
  }

  void _toggleSaveLook(String id, String title) {
    setState(() {
      if (_savedLookIds.contains(id)) {
        _savedLookIds.remove(id);
      } else {
        _savedLookIds.add(id);
        LearningService.instance.addSavedLook(title);
      }
      LocalStorage.savedLookIds = _savedLookIds.toList();
    });
  }

  List<LookSummary> _getVisibleLooks([List<LookSummary>? source]) {
    final rows = source ?? _items;
    if (_searchQuery.isEmpty) return rows;
    final query = _searchQuery.toLowerCase();
    return rows
        .where(
          (look) =>
              look.title.toLowerCase().contains(query) ||
              look.description.toLowerCase().contains(query),
        )
        .toList();
  }

  int _activeFilterCount() {
    int count = 0;
    if (_selectedOccasion != 'all') count++;
    if (_selectedStyle != 'all') count++;
    if (_selectedFit != 'all') count++;
    return count;
  }

  void _showFilterSheet(BuildContext context) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => _FilterSheet(
        occasionOptions: _occasionOptions,
        styleOptions: _styleOptions,
        fitOptions: _fitOptions,
        onOccasionChanged: (option) {
          _onOccasionChanged(option);
          setState(() {});
        },
        onStyleChanged: (option) {
          _onStyleChanged(option);
          setState(() {});
        },
        onFitChanged: (option) {
          _onFitChanged(option);
          setState(() {});
        },
        onClearAll: () {
          setState(() {
            _selectedOccasion = 'all';
            _selectedStyle = 'all';
            _selectedFit = 'all';
            _occasionOptions = OccasionFilters.options;
            _styleOptions = StyleFilters.options;
            _fitOptions = FitFilters.options;
          });
          Navigator.of(ctx).pop();
          _refresh();
        },
      ),
    );
  }

  void _toggleCatalogSaveLook(BuildContext context, LookSummary look) {
    if (isGuestUser) {
      promptGuestSignIn(
        context,
        action: 'Sign in to save looks. Browsing stays free.',
      );
      return;
    }
    final key = 'catalog_${look.id}';
    final wasSaved = _savedLookIds.contains(key);
    _toggleSaveLook(key, look.title);
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          content: Text(
            wasSaved
                ? 'Removed ${look.title} from saved looks'
                : 'Saved ${look.title} locally (prototype)',
          ),
          behavior: SnackBarBehavior.floating,
          shape: RoundedRectangleBorder(
            borderRadius: FansivibeRadius.smdBorder,
          ),
        ),
      );
  }

  void _handleLookTap(BuildContext context, LookSummary look) {
    if (isGuestUser) {
      promptGuestSignIn(
        context,
        action: 'Sign in to open look details. Browsing stays free.',
      );
      return;
    }
    final router = GoRouter.maybeOf(context);
    if (router != null) {
      router.pushNamed(RouteNames.lookDetails, extra: look.id);
    } else {
      Navigator.of(context).push<void>(
        MaterialPageRoute<void>(
          builder: (_) =>
              LookDetailsScreen(lookId: look.id, repository: _repository),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    // Account identity is session-derived: never show a stored name
    // while signed out.

    return Scaffold(
      backgroundColor: Theme.of(context).colorScheme.surface,
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final horizontalPadding = maxWidth > 600 ? 48.0 : 20.0;
            final contentMaxWidth = maxWidth > 600 ? 840.0 : double.infinity;

            return SingleChildScrollView(
              controller: _landingScrollController,
              keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
              physics: const BouncingScrollPhysics(),
              child: Center(
                child: ConstrainedBox(
                  constraints: BoxConstraints(maxWidth: contentMaxWidth),
                  child: Padding(
                    padding: EdgeInsets.symmetric(
                      horizontal: horizontalPadding,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const SizedBox(height: 14),

                        if (_tab == _DiscoverTab.forYou) ...[
                          Row(
                            children: [
                              const Expanded(child: FansiBrandHeader()),
                              _DiscoverHeaderIconButton(
                                icon: Icons.favorite_border_rounded,
                                semanticLabel: 'Wishlist',
                                badgeCount: _forYouSavedCount,
                                onTap: () {
                                  if (isGuestUser ||
                                      !AuthSession.isAuthenticated) {
                                    promptGuestSignIn(
                                      context,
                                      action:
                                          'Sign in to view your saved items.',
                                    );
                                    return;
                                  }
                                  context.pushNamed(
                                    RouteNames.profileSavedLooks,
                                  );
                                },
                              ),
                              const SizedBox(width: 6),
                              _DiscoverHeaderIconButton(
                                icon: Icons.search_rounded,
                                semanticLabel: 'Search recommendations',
                                onTap: () {
                                  _forYouSearchFocusNode.requestFocus();
                                },
                              ),
                            ],
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'Discover',
                            style: FansivibeTypography.headlineMedium.copyWith(
                              fontSize: 32,
                              fontWeight: FontWeight.w700,
                              color: const Color(0xFF1D1D1B),
                            ),
                          ),
                          const SizedBox(height: 4),
                          const Text(
                            'Explore styles, trends and new looks.',
                            style: TextStyle(
                              fontFamily: FansivibeTypography.textFamily,
                              fontSize: 13.5,
                              color: Color(0xFF595852),
                            ),
                          ),
                          const SizedBox(height: 14),
                          _DiscoverSegmentedSwitcher(
                            activeTab: _tab,
                            onSelect: _selectTab,
                          ),
                          const SizedBox(height: 16),
                          _buildForYouContent(context),
                        ] else if (_tab == _DiscoverTab.complete) ...[
                          Row(
                            children: [
                              const Expanded(child: FansiBrandHeader()),
                              _DiscoverHeaderIconButton(
                                icon: Icons.bookmark_border_rounded,
                                semanticLabel: 'Saved looks',
                                badgeCount: _completeLooksSavedCount,
                                onTap: () {
                                  if (isGuestUser ||
                                      !AuthSession.isAuthenticated) {
                                    promptGuestSignIn(
                                      context,
                                      action:
                                          'Sign in to view your saved looks.',
                                    );
                                    return;
                                  }
                                  context.pushNamed(
                                    RouteNames.profileSavedLooks,
                                  );
                                },
                              ),
                              const SizedBox(width: 6),
                              _DiscoverHeaderIconButton(
                                icon: Icons.search_rounded,
                                semanticLabel: 'Search complete looks',
                                onTap: () {
                                  _completeLooksSearchFocusNode.requestFocus();
                                },
                              ),
                            ],
                          ),
                          const SizedBox(height: 8),
                          Text(
                            'Discover',
                            style: FansivibeTypography.headlineMedium.copyWith(
                              fontSize: 32,
                              fontWeight: FontWeight.w700,
                              color: const Color(0xFF1D1D1B),
                            ),
                          ),
                          const SizedBox(height: 4),
                          const Text(
                            'Explore styles, trends and new looks.',
                            style: TextStyle(
                              fontFamily: FansivibeTypography.textFamily,
                              fontSize: 13.5,
                              color: Color(0xFF595852),
                            ),
                          ),
                          const SizedBox(height: 14),
                          _DiscoverSegmentedSwitcher(
                            activeTab: _tab,
                            onSelect: _selectTab,
                          ),
                          const SizedBox(height: 16),
                          AdaptiveCompleteLooksView(
                            repository: _repository,
                            wardrobeRepository: widget.wardrobeRepository,
                            searchController: _completeLooksSearchController,
                            searchFocusNode: _completeLooksSearchFocusNode,
                            onSignInTap: () => promptGuestSignIn(
                              context,
                              action:
                                  'Sign in to save looks or recreate them with your wardrobe.',
                            ),
                            onOpenWardrobe: () =>
                                context.goNamed(RouteNames.wardrobe),
                            onSavedCountChanged: (count) {
                              if (mounted) {
                                setState(
                                  () => _completeLooksSavedCount = count,
                                );
                              }
                            },
                          ),
                        ] else ...[
                          const FansiBrandHeader(),
                          const SizedBox(height: 8),
                          Text(
                            'Discover',
                            style: FansivibeTypography.headlineMedium.copyWith(
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          const SizedBox(height: 4),
                          const Text('Explore styles, trends and new looks.'),
                          const SizedBox(height: 10),
                          // 3. Search Bar + Filter
                          DiscoverSearchBarWidget(
                            controller: _searchController,
                            onChanged: _onSearchChanged,
                            onFilterTap: () => _showFilterSheet(context),
                            activeFilterCount: _activeFilterCount(),
                            onClear: _clearSearch,
                            hintText: 'Search outfits, styles, brands...',
                          ),
                          const SizedBox(height: 20),
                          _DiscoverSegmentedSwitcher(
                            activeTab: _tab,
                            onSelect: _selectTab,
                          ),
                          const SizedBox(height: 12),
                          if (!(widget.repository != null &&
                              (_loading ||
                                  _failure != null ||
                                  (_feedLoaded &&
                                      _items.isEmpty &&
                                      !_loading)))) ...[
                            _buildTrendingHeroSection(context),
                            const SizedBox(height: 18),
                          ],
                          DiscoveryEdit(
                            key: ValueKey(AuthSession.authVersion.value),
                            repository: _repository,
                            onShopLooks: () =>
                                _selectTab(_DiscoverTab.complete),
                            outfitGuidanceServiceFactory:
                                widget.outfitGuidanceServiceFactory,
                            aestheticGuidanceServiceFactory:
                                widget.aestheticGuidanceServiceFactory,
                            occasionGuidanceServiceFactory:
                                widget.occasionGuidanceServiceFactory,
                          ),
                          const SizedBox(height: 18),
                          _buildTrendingContent(context),
                        ],
                        const SizedBox(height: 48),
                      ],
                    ),
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }

  void _openTrendingSpotlight(BuildContext context) {
    openEntry(
      context,
      _categorySession,
      entriesById['effortless']!,
      origin: 'Trending Now · Quiet Luxury',
    );
  }

  void _openTrendingSeeAll(BuildContext context) {
    Navigator.of(context).push<void>(
      MaterialPageRoute<void>(
        builder: (_) =>
            DiscoverCategoryScreen.trending(session: _categorySession),
      ),
    );
  }

  Widget _buildTrendingHeroSection(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (isGuestUser)
          FansiEditorialHero(
            image: Image.asset(
              'assets/images/wp1_city_layers_v1_768.webp',
              alignment: Alignment.topCenter,
              fit: BoxFit.cover,
            ),
            title: 'City layers',
            subtitle: 'AI-generated outfit example',
            onTap: () => showModalBottomSheet<void>(
              context: context,
              isScrollControlled: true,
              builder: (context) => const SafeArea(
                child: FractionallySizedBox(
                  heightFactor: .87,
                  child: SingleChildScrollView(
                    child: Padding(
                      padding: EdgeInsets.all(16),
                      child: CuratedOutfitCard(),
                    ),
                  ),
                ),
              ),
            ),
          )
        else ...[
          EditorialSectionHeader(
            tag: '',
            title: 'Trending Now',
            subtitle: 'Explore styling ideas from the editorial collection.',
            onActionTap: () => _openTrendingSeeAll(context),
          ),
          const SizedBox(height: 10),
          SpotlightHeroCard(onTap: () => _openTrendingSpotlight(context)),
        ],
      ],
    );
  }

  void _openStylistEnsemblesSeeAll(BuildContext context) {
    Navigator.of(context).push<void>(
      MaterialPageRoute<void>(
        builder: (_) => DiscoverCategoryScreen(
          entryPoint: DiscoverCategoryEntryPoint.outfits,
          session: _categorySession,
          sourceMode: DiscoveryMode.trending,
        ),
      ),
    );
  }

  // ==========================================================
  // TRENDING TAB CONTENT (matching Trending.jpg)
  // ==========================================================
  Widget _buildTrendingContent(BuildContext context) {
    final visibleBackendLooks = _getVisibleLooks();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // ----------------------------------------------------
        // SECTION 2: EXPLORE BY CATEGORY / Atelier Rail
        // ----------------------------------------------------
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Explore by Category',
                    style: TextStyle(
                      fontFamily: 'Noto Serif',
                      fontSize: 22,
                      fontWeight: FontWeight.w500,
                      color: FansivibeColors.onSurface,
                    ),
                  ),
                  const SizedBox(height: 3),
                  Text(
                    'Browse thematic collections',
                    style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                      fontSize: 13,
                      color: FansivibeColors.secondary,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 8),
            Text(
              'ATELIER RAIL',
              style: FansivibeTypography.labelMediumWithFamily.copyWith(
                fontSize: 11,
                fontWeight: FontWeight.w700,
                letterSpacing: 1.5,
                color: FansivibeColors.primary,
              ),
            ),
          ],
        ),
        const SizedBox(height: 16),
        SizedBox(
          height: MediaQuery.textScalerOf(context).scale(12) > 16
              ? 120.0
              : 104.0,
          child: ListView(
            scrollDirection: Axis.horizontal,
            physics: const BouncingScrollPhysics(),
            children: [
              for (final entryPoint in DiscoverCategoryEntryPoint.values)
                CircularCategoryTile(
                  name: entryPoint.label,
                  assetPath: entryPoint.assetPath,
                  isSelected: _selectedCategory == entryPoint.label,
                  onTap: () => _handleCategoryTap(entryPoint),
                ),
            ],
          ),
        ),

        const SizedBox(height: 32),

        // ----------------------------------------------------
        // SECTION 3: STYLIST ENSEMBLES / Explore the collection
        // ----------------------------------------------------
        EditorialSectionHeader(
          tag: 'STYLIST ENSEMBLES',
          title: 'Explore the collection',
          subtitle: 'Curated editorial looks \u00b7 Local prototype fixtures',
          onActionTap: () => _openStylistEnsemblesSeeAll(context),
        ),
        const SizedBox(height: 14),
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: EditorialLookCard(
                id: 'look_urban_minimal',
                title: 'Urban Minimal',
                subtitle: 'Monochrome architectural layering',
                badge: 'CURATED',
                imageAsset: 'assets/images/discover_look_urban_minimal.jpg',
                isSaved: _savedLookIds.contains('look_urban_minimal'),
                onFavoriteToggle: () =>
                    _toggleSaveLook('look_urban_minimal', 'Urban Minimal'),
                onTap: () => openEntry(
                  context,
                  _categorySession,
                  entriesById['city-layers']!,
                  origin: 'Stylist Ensembles \u00b7 Urban Minimal',
                ),
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: EditorialLookCard(
                id: 'look_modern_classics',
                title: 'Modern Classics',
                subtitle: 'Tailored heritage essentials',
                badge: 'CURATED',
                imageAsset: 'assets/images/discover_look_modern_classics.jpg',
                isSaved: _savedLookIds.contains('look_modern_classics'),
                onFavoriteToggle: () =>
                    _toggleSaveLook('look_modern_classics', 'Modern Classics'),
                onTap: () => openEntry(
                  context,
                  _categorySession,
                  entriesById['quiet-classic']!,
                  origin: 'Stylist Ensembles \u00b7 Modern Classics',
                ),
              ),
            ),
          ],
        ),

        // Separately labeled backend catalog feed section (never replaces curated editorial)
        if (widget.repository != null || visibleBackendLooks.isNotEmpty) ...[
          const SizedBox(height: 32),
          EditorialSectionHeader(
            tag: 'CATALOG FEED',
            title: 'From the catalogue',
            subtitle: widget.isPrototypeCatalogFeed
                ? 'Prototype catalogue fixtures \u00b7 Local preview'
                : 'Live backend looks matching your current filters',
            actionLabel: '',
          ),
          const SizedBox(height: 14),
          if (isGuestUser &&
              widget.repository != null &&
              _items.isEmpty &&
              !_loading &&
              _failure == null &&
              !_feedLoaded)
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: Theme.of(context).colorScheme.surfaceContainerLow,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(
                  color: Theme.of(
                    context,
                  ).colorScheme.outlineVariant.withValues(alpha: 0.4),
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Sign in to browse the live catalogue',
                    style: FansivibeTypography.titleLargeWithFamily.copyWith(
                      fontSize: 16,
                      fontWeight: FontWeight.w600,
                      color: Theme.of(context).colorScheme.onSurface,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    'Your curated ensembles and category collections above stay open while browsing as a guest.',
                    style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                      fontSize: 13,
                      color: Theme.of(context).colorScheme.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            )
          else if (widget.repository != null && _loading)
            const Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: CircularProgressIndicator(),
              ),
            )
          else if (widget.repository != null && _failure != null)
            _buildErrorState(context, _failure!)
          else if (widget.repository != null &&
              _feedLoaded &&
              visibleBackendLooks.isEmpty &&
              !_loading)
            _buildEmptyState(context)
          else if (visibleBackendLooks.isNotEmpty) ...[
            LayoutBuilder(
              builder: (context, gridConstraints) {
                final columns = gridConstraints.maxWidth >= 660 ? 3 : 2;
                return GridView.builder(
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                    crossAxisCount: columns,
                    crossAxisSpacing: 14,
                    mainAxisSpacing: 14,
                    childAspectRatio: 0.60,
                  ),
                  itemCount: visibleBackendLooks.length,
                  itemBuilder: (context, index) {
                    final look = visibleBackendLooks[index];
                    return LookCard(
                      data: look,
                      isSaved: _savedLookIds.contains('catalog_${look.id}'),
                      onFavoriteToggle: () =>
                          _toggleCatalogSaveLook(context, look),
                      onTap: () => _handleLookTap(context, look),
                    );
                  },
                );
              },
            ),
            if (_hasMore) ...[
              const SizedBox(height: 20),
              Center(
                child: _loadingMore
                    ? const CircularProgressIndicator()
                    : FansiButton.secondary(
                        label: 'Load more',
                        icon: Icons.expand_more_rounded,
                        onPressed: _loadMore,
                      ),
              ),
            ],
          ],
        ],

        const SizedBox(height: 32),

        // ----------------------------------------------------
        // SECTION 3.5: TREND INTELLIGENCE (Dedicated Trending View)
        // ----------------------------------------------------
        AdaptiveTrendingView(
          repository: _repository,
          showCategoryRail: false,
          showHeading: false,
          onSignInTap: () => context.pushNamed(RouteNames.signIn),
        ),

        const SizedBox(height: 32),

        // ----------------------------------------------------
        // SECTION 4: ACQUISITION WATCH / Trending Items
        // ----------------------------------------------------
        if (!isGuestUser) ...[
          EditorialSectionHeader(
            tag: 'ACQUISITION WATCH',
            title: 'Trending Items',
            subtitle: 'Curated staple silhouettes & studio concept references',
            onActionTap: () => context.pushNamed(RouteNames.dailyOutfit),
          ),
          const SizedBox(height: 14),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: EditorialCommerceItemCard(
                  brand: 'STUDIO ATELIER',
                  productName: 'Tailored Wool Coat',
                  price: '\$179',
                  imageAsset: 'assets/images/discover_item_wool_coat.jpg',
                  isSyntheticFixture: true,
                  isSaved: _savedLookIds.contains('item_wool_coat'),
                  onFavoriteToggle: () =>
                      _toggleSaveLook('item_wool_coat', 'Tailored Wool Coat'),
                  onTap: () => context.pushNamed(RouteNames.dailyOutfit),
                ),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: EditorialCommerceItemCard(
                  brand: 'HERITAGE ARCHIVE',
                  productName: 'Samba OG Archive',
                  price: '\$120',
                  imageAsset: 'assets/images/discover_item_samba.jpg',
                  isSyntheticFixture: true,
                  isSaved: _savedLookIds.contains('item_samba_archive'),
                  onFavoriteToggle: () =>
                      _toggleSaveLook('item_samba_archive', 'Samba OG Archive'),
                  onTap: () => context.pushNamed(RouteNames.dailyOutfit),
                ),
              ),
            ],
          ),

          const SizedBox(height: 32),
        ],

        // ----------------------------------------------------
        // SECTION 5: EDITORIAL MOODBOARD / Style Inspiration
        // ----------------------------------------------------
        EditorialSectionHeader(
          tag: 'EDITORIAL MOODBOARD',
          title: 'Style Inspiration',
          subtitle: 'Runway textures and street silhouettes',
          onActionTap: () => context.pushNamed(RouteNames.dailyOutfit),
        ),
        const SizedBox(height: 14),
        EditorialMoodboardGrid(
          onTextureTap: () => context.pushNamed(RouteNames.dailyOutfit),
          onSilhouetteTap: () => context.pushNamed(RouteNames.dailyOutfit),
          onAccentsTap: () => context.pushNamed(RouteNames.dailyOutfit),
        ),
      ],
    );
  }

  // ==========================================================
  // FOR YOU TAB CONTENT (matching ForYou.jpg)
  // ==========================================================
  Widget _buildForYouContent(BuildContext context) {
    if (_categoryExperienceEnabled) {
      return AdaptiveForYouView(
        repository: _repository,
        userProfileRepository: widget.userProfileRepository,
        searchQuery: _searchQuery,
        onResetFilters: _resetAll,
        isPrototypeDemo: widget.isPrototypeCatalogFeed,
        searchController: _forYouSearchController,
        searchFocusNode: _forYouSearchFocusNode,
        onSavedCountChanged: (count) {
          if (mounted) setState(() => _forYouSavedCount = count);
        },
        onOpenWardrobe: () {
          final router = GoRouter.maybeOf(context);
          if (router != null) {
            router.goNamed(RouteNames.wardrobe);
          }
        },
      );
    }

    if (widget.repository != null && _forYouLoading) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(48),
          child: CircularProgressIndicator(),
        ),
      );
    }

    if (widget.repository != null && _forYouFailure != null) {
      return _buildErrorState(
        context,
        _forYouFailure!,
        onRetry: _refreshForYou,
      );
    }

    // If an external repository was injected in tests and provided items, preserve scripted test contract
    if (widget.repository != null && _forYouItems.isNotEmpty) {
      final visible = _getVisibleLooks(_forYouItems);
      final bannerCopy = _forYouPersonalized
          ? 'For You — based on looks you\u2019ve saved.'
          : 'Browse classic looks to get started — save looks you love and this space becomes yours.';
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            bannerCopy,
            style: FansivibeTypography.headlineMediumWithFamily.copyWith(
              fontSize: 22,
              color: FansivibeColors.onSurface,
            ),
          ),
          const SizedBox(height: 16),
          GridView.builder(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 2,
              crossAxisSpacing: 14,
              mainAxisSpacing: 14,
              childAspectRatio: 0.60,
            ),
            itemCount: visible.length,
            itemBuilder: (context, index) {
              final look = visible[index];
              return LookCard(
                data: look,
                isSaved: _savedLookIds.contains('catalog_${look.id}'),
                onFavoriteToggle: () => _toggleCatalogSaveLook(context, look),
                onTap: () => _handleLookTap(context, look),
              );
            },
          ),
          if (_forYouHasMore) ...[
            const SizedBox(height: 20),
            Center(
              child: _forYouLoadingMore
                  ? const CircularProgressIndicator()
                  : FansiButton.secondary(
                      label: 'Load more',
                      icon: Icons.expand_more_rounded,
                      onPressed: _loadMoreForYou,
                    ),
            ),
          ],
        ],
      );
    }

    // Established User For You experience:
    // Produces a polished, production-quality, personalized fashion-commerce feed
    // based on real profile, style preferences, wardrobe, and interaction data.
    if (_isEstablishedUser) {
      final repo =
          widget.repository ??
          (AuthSession.isAuthenticated ? _repository : null);
      return EstablishedUserForYouFeed(
        repository: repo,
        wardrobeRepository: widget.wardrobeRepository,
        searchQuery: _searchQuery,
        onResetFilters: _resetAll,
        colorGuidanceServiceFactory: widget.colorGuidanceServiceFactory,
        garmentGuidanceServiceFactory: widget.garmentGuidanceServiceFactory,
        outfitGuidanceServiceFactory: widget.outfitGuidanceServiceFactory,
        aestheticGuidanceServiceFactory: widget.aestheticGuidanceServiceFactory,
        occasionGuidanceServiceFactory: widget.occasionGuidanceServiceFactory,
      );
    }

    // Default New-User For You state: Exact reproduction of ForYou.jpg
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // 1. Overlapping Editorial Hero (Archive Vol. 01 & Silhouette Nº 4)
        const ForYouOverlappingHero(),

        const SizedBox(height: 20),

        // 2. Headline: Your personal style feed starts here.
        Text.rich(
          TextSpan(
            style: const TextStyle(
              fontFamily: 'Noto Serif',
              fontSize: 24,
              fontWeight: FontWeight.w500,
              color: FansivibeColors.onSurface,
              height: 1.25,
            ),
            children: const [
              TextSpan(text: 'Your personal '),
              TextSpan(
                text: 'style feed',
                style: TextStyle(
                  fontStyle: FontStyle.italic,
                  color: FansivibeColors.primary,
                ),
              ),
              TextSpan(text: ' starts here.'),
            ],
          ),
        ),

        const SizedBox(height: 8),

        // 3. Subtitle description
        Text(
          'As you explore Fansivibe, save looks, catalog your wardrobe, and interact with sartorial aesthetics, our atelier AI curates recommendations tuned exclusively to your silhouette.',
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            fontSize: 13,
            color: FansivibeColors.secondary,
            height: 1.45,
          ),
        ),

        const SizedBox(height: 22),

        // 4. Primary CTA: EXPLORE TRENDING LOOKS →
        Semantics(
          button: true,
          label: 'Explore Trending Looks',
          child: InkWell(
            onTap: () => _selectTab(_DiscoverTab.trending),
            borderRadius: BorderRadius.circular(26),
            child: Container(
              height: 50,
              decoration: BoxDecoration(
                color: FansivibeColors.primary,
                borderRadius: BorderRadius.circular(26),
                boxShadow: [
                  BoxShadow(
                    color: FansivibeColors.primary.withValues(alpha: 0.3),
                    blurRadius: 12,
                    offset: const Offset(0, 4),
                  ),
                ],
              ),
              child: Center(
                child: Text(
                  'EXPLORE TRENDING LOOKS →',
                  style: TextStyle(
                    fontFamily: 'Inter',
                    fontSize: 13,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 1.2,
                    color: const Color(0xFF131313),
                  ),
                ),
              ),
            ),
          ),
        ),

        const SizedBox(height: 12),

        // 5. Secondary CTA: SET YOUR STYLE PREFERENCES
        Semantics(
          button: true,
          label: 'Set Your Style Preferences',
          child: InkWell(
            onTap: () {
              context.pushNamed(RouteNames.profilePreferences);
            },
            borderRadius: BorderRadius.circular(26),
            child: Container(
              height: 50,
              decoration: BoxDecoration(
                color: Colors.transparent,
                borderRadius: BorderRadius.circular(26),
                border: Border.all(
                  color: Colors.white.withValues(alpha: 0.18),
                  width: 1.2,
                ),
              ),
              child: Center(
                child: Text(
                  'SET YOUR STYLE PREFERENCES',
                  style: TextStyle(
                    fontFamily: 'Inter',
                    fontSize: 12.5,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 1.2,
                    color: FansivibeColors.onSurface,
                  ),
                ),
              ),
            ),
          ),
        ),

        const SizedBox(height: 36),

        // 6. CALIBRATION PATH
        Text(
          'CALIBRATION PATH',
          style: FansivibeTypography.labelMediumWithFamily.copyWith(
            fontSize: 11,
            fontWeight: FontWeight.w700,
            letterSpacing: 1.5,
            color: FansivibeColors.primary,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          'How to unlock your feed',
          style: TextStyle(
            fontFamily: 'Noto Serif',
            fontSize: 22,
            fontWeight: FontWeight.w500,
            color: FansivibeColors.onSurface,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          'Four quiet steps to calibrate your personal sartorial intelligence.',
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            fontSize: 13,
            color: FansivibeColors.secondary,
          ),
        ),

        const SizedBox(height: 16),

        // 4 Vertical Calibration Steps
        const CalibrationStepCard(
          stepNumber: '01',
          stepTitle: 'Explore Curations',
          stepDescription:
              'Browse trending silhouettes, designer archives, and sartorial directives tailored to upcoming seasons.',
          icon: Icons.explore_outlined,
        ),
        const SizedBox(height: 10),
        const CalibrationStepCard(
          stepNumber: '02',
          stepTitle: 'Save What Resonates',
          stepDescription:
              'Pin outfits, investment pieces, and tactile textures directly into your personal atelier lookbook.',
          icon: Icons.bookmark_outline_rounded,
        ),
        const SizedBox(height: 10),
        const CalibrationStepCard(
          stepNumber: '03',
          stepTitle: 'Catalog Wardrobe Pieces',
          stepDescription:
              'Add foundational items from your closet to enable smart layering formulas and palette harmonizing.',
          icon: Icons.checkroom_outlined,
        ),
        const SizedBox(height: 10),
        const CalibrationStepCard(
          stepNumber: '04',
          stepTitle: 'Receive AI Directives',
          stepDescription:
              'Unlock precision algorithmic recommendations, body proportions, and custom morning styling cues.',
          icon: Icons.auto_awesome_outlined,
        ),

        const SizedBox(height: 36),

        // 7. PREVIEW ARCHIVE
        PreviewArchiveBox(savedLooksCount: _savedLookIds.length),

        const SizedBox(height: 32),

        // 8. Protocol Footer
        Center(
          child: Text(
            'ALEXANDRIA CURATION PROTOCOL • FANSIVIBE ATELIER',
            style: FansivibeTypography.labelSmallWithFamily.copyWith(
              fontSize: 10,
              fontWeight: FontWeight.w600,
              letterSpacing: 2.0,
              color: FansivibeColors.secondary.withValues(alpha: 0.5),
            ),
          ),
        ),
      ],
    );
  }

  // ==========================================================
  // ERROR & EMPTY STATES
  // ==========================================================
  Widget _buildErrorState(
    BuildContext context,
    DiscoverFailure failure, {
    VoidCallback? onRetry,
    String title = 'Looks unavailable',
  }) {
    final theme = Theme.of(context);

    return Center(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              failure == DiscoverFailure.networkError
                  ? Icons.cloud_off_rounded
                  : Icons.info_outline_rounded,
              size: 48,
              color: FansivibeColors.accentGold.withValues(alpha: 0.4),
            ),
            const SizedBox(height: 12),
            Text(
              failure == DiscoverFailure.invalidInput
                  ? 'Filters not supported yet'
                  : title,
              style: theme.textTheme.headlineMedium?.copyWith(
                fontWeight: FontWeight.w600,
                color: theme.colorScheme.onSurface,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              _failureCopy(failure),
              style: theme.textTheme.bodyLarge?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 16),
            if (failure == DiscoverFailure.invalidInput)
              FansiButton.primary(
                label: 'Reset filters',
                icon: Icons.refresh_rounded,
                onPressed: _resetAll,
              )
            else
              FansiButton.primary(
                label: 'Try Again',
                icon: Icons.refresh_rounded,
                onPressed: onRetry ?? _refresh,
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildEmptyState(BuildContext context) {
    final theme = Theme.of(context);

    return Center(
      child: Padding(
        padding: const EdgeInsets.all(48),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.search_off_rounded,
              size: 64,
              color: FansivibeColors.accentGold.withValues(alpha: 0.4),
            ),
            const SizedBox(height: 16),
            Text(
              'No looks found',
              style: theme.textTheme.headlineMedium?.copyWith(
                fontWeight: FontWeight.w600,
                color: theme.colorScheme.onSurface,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              _searchQuery.isNotEmpty
                  ? 'Try adjusting your search or filters'
                  : 'No looks match your current filters',
              style: theme.textTheme.bodyLarge?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 20),
            FansiButton.primary(
              label: 'Reset filters',
              icon: Icons.refresh_rounded,
              onPressed: _resetAll,
            ),
          ],
        ),
      ),
    );
  }
}

class _DiscoverSegmentedSwitcher extends StatelessWidget {
  const _DiscoverSegmentedSwitcher({
    required this.activeTab,
    required this.onSelect,
  });

  final _DiscoverTab activeTab;
  final ValueChanged<_DiscoverTab> onSelect;

  @override
  Widget build(BuildContext context) {
    final tabs = [
      ('Trending', _DiscoverTab.trending),
      ('For You', _DiscoverTab.forYou),
      ('Complete Looks', _DiscoverTab.complete),
    ];

    return Semantics(
      label: 'Discover sections',
      child: Container(
        padding: const EdgeInsets.all(4),
        decoration: BoxDecoration(
          color: FansivibeColors.sand,
          borderRadius: BorderRadius.circular(999),
          border: Border.all(
            color: const Color(0xFF1D1D1B).withValues(alpha: 0.09),
          ),
        ),
        child: Row(
          children: [
            for (final (label, tab) in tabs)
              Expanded(
                flex: tab == _DiscoverTab.complete ? 13 : 10,
                child: Semantics(
                  button: true,
                  selected: activeTab == tab,
                  child: InkWell(
                    onTap: () => onSelect(tab),
                    borderRadius: BorderRadius.circular(999),
                    child: AnimatedContainer(
                      duration: const Duration(milliseconds: 180),
                      constraints: const BoxConstraints(minHeight: 38),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 6,
                        vertical: 8,
                      ),
                      decoration: BoxDecoration(
                        color: activeTab == tab
                            ? FansivibeColors.primary
                            : Colors.transparent,
                        borderRadius: BorderRadius.circular(999),
                        boxShadow: activeTab == tab
                            ? [
                                BoxShadow(
                                  color: FansivibeColors.primary.withValues(
                                    alpha: 0.24,
                                  ),
                                  blurRadius: 10,
                                  offset: const Offset(0, 3),
                                ),
                              ]
                            : null,
                      ),
                      alignment: Alignment.center,
                      child: FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text(
                          label,
                          maxLines: 1,
                          style: TextStyle(
                            fontFamily: FansivibeTypography.textFamily,
                            fontSize: 12.5,
                            fontWeight: FontWeight.w600,
                            color: activeTab == tab
                                ? FansivibeColors.surface
                                : const Color(0xFF595852),
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _DiscoverHeaderIconButton extends StatelessWidget {
  const _DiscoverHeaderIconButton({
    required this.icon,
    required this.semanticLabel,
    required this.onTap,
    this.badgeCount = 0,
  });

  final IconData icon;
  final String semanticLabel;
  final VoidCallback onTap;
  final int badgeCount;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      label: semanticLabel,
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          Material(
            color: Colors.white,
            shape: CircleBorder(
              side: BorderSide(
                color: badgeCount > 0
                    ? FansivibeColors.primary.withValues(alpha: 0.28)
                    : const Color(0xFF1D1D1B).withValues(alpha: 0.09),
              ),
            ),
            child: InkWell(
              onTap: onTap,
              customBorder: const CircleBorder(),
              child: SizedBox(
                width: 42,
                height: 42,
                child: Icon(
                  icon,
                  size: 19,
                  color: badgeCount > 0
                      ? FansivibeColors.primary
                      : const Color(0xFF1D1D1B),
                ),
              ),
            ),
          ),
          if (badgeCount > 0)
            Positioned(
              top: -2,
              right: -2,
              child: Container(
                constraints: const BoxConstraints(minWidth: 17, minHeight: 17),
                padding: const EdgeInsets.symmetric(horizontal: 4),
                decoration: BoxDecoration(
                  color: FansivibeColors.primary,
                  borderRadius: BorderRadius.circular(999),
                  border: Border.all(
                    color: FansivibeColors.surface,
                    width: 1.5,
                  ),
                ),
                alignment: Alignment.center,
                child: Text(
                  '$badgeCount',
                  style: const TextStyle(
                    fontSize: 10,
                    fontWeight: FontWeight.w700,
                    color: Colors.white,
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _FilterSheet extends StatelessWidget {
  const _FilterSheet({
    required this.occasionOptions,
    required this.styleOptions,
    required this.fitOptions,
    required this.onOccasionChanged,
    required this.onStyleChanged,
    required this.onFitChanged,
    required this.onClearAll,
  });

  final List<FilterOption> occasionOptions;
  final List<FilterOption> styleOptions;
  final List<FilterOption> fitOptions;
  final void Function(FilterOption) onOccasionChanged;
  final void Function(FilterOption) onStyleChanged;
  final void Function(FilterOption) onFitChanged;
  final VoidCallback onClearAll;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Container(
      decoration: BoxDecoration(
        color: FansivibeColors.surface,
        borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
      ),
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Filters',
                style: theme.textTheme.titleLarge?.copyWith(
                  fontWeight: FontWeight.bold,
                  color: FansivibeColors.textPrimary,
                ),
              ),
              TextButton(onPressed: onClearAll, child: const Text('Clear All')),
            ],
          ),
          const SizedBox(height: 16),
          DiscoverFilterChipsRow(
            title: 'OCCASION',
            options: occasionOptions,
            onOptionChanged: onOccasionChanged,
          ),
          const SizedBox(height: 16),
          DiscoverFilterChipsRow(
            title: 'STYLE',
            options: styleOptions,
            onOptionChanged: onStyleChanged,
          ),
          const SizedBox(height: 16),
          DiscoverFilterChipsRow(
            title: 'FIT',
            options: fitOptions,
            onOptionChanged: onFitChanged,
          ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }
}

// =========================================================================
// TRENDING INTELLIGENCE WIDGETS (M14 / DISCOVERY-06)
// =========================================================================

/// Displays catalog observation status and demand limitations truthfully.
class TrendingEvidenceStatusCard extends StatelessWidget {
  const TrendingEvidenceStatusCard({
    required this.response,
    this.onRetry,
    super.key,
  });

  final DiscoveryTrendingResponse response;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) {
    final directDemand = response.directDemandAvailable;
    final limitations = response.limitations;

    return Container(
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: Colors.white.withValues(alpha: 0.06),
          width: 1,
        ),
      ),
      padding: const EdgeInsets.all(18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Expanded(
                child: Text(
                  'CATALOG OBSERVATION INTELLIGENCE',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontFamily: 'Inter',
                    fontSize: 10.5,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 1.2,
                    color: FansivibeColors.primary,
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                decoration: BoxDecoration(
                  color: directDemand
                      ? const Color(0xFF2ECC71).withValues(alpha: 0.2)
                      : const Color(0xFFD35400).withValues(alpha: 0.2),
                  borderRadius: BorderRadius.circular(6),
                  border: Border.all(
                    color: directDemand
                        ? const Color(0xFF2ECC71)
                        : const Color(0xFFD35400),
                    width: 0.8,
                  ),
                ),
                child: Text(
                  directDemand
                      ? 'DIRECT DEMAND VERIFIED'
                      : 'DEMAND SIGNALS UNAVAILABLE',
                  style: TextStyle(
                    fontFamily: 'Inter',
                    fontSize: 9,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 0.6,
                    color: directDemand
                        ? const Color(0xFF2ECC71)
                        : const Color(0xFFE67E22),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          const Text(
            'Observed Catalog Assortment & Velocity',
            style: TextStyle(
              fontFamily: 'Noto Serif',
              fontSize: 18,
              fontWeight: FontWeight.w500,
              color: FansivibeColors.onSurface,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            directDemand
                ? 'Trends confirmed by active consumer demand and sales signals.'
                : 'Customer demand data is unavailable. These observations describe catalog activity. Labeled demo fixtures represent synthetic test data.',
            style: FansivibeTypography.bodyMediumWithFamily.copyWith(
              fontSize: 12.5,
              height: 1.4,
              color: FansivibeColors.secondary,
            ),
          ),
          const SizedBox(height: 12),
          // Evidence Signal Domains (Phase 3: Catalog Activity vs Media Attention vs Consumer Demand)
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: FansivibeColors.surfaceContainer,
              borderRadius: BorderRadius.circular(10),
              border: Border.all(
                color: Colors.white.withValues(alpha: 0.04),
                width: 0.8,
              ),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'EVIDENCE SIGNAL DOMAINS',
                  style: TextStyle(
                    fontFamily: 'Inter',
                    fontSize: 10,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 1.0,
                    color: FansivibeColors.secondary,
                  ),
                ),
                const SizedBox(height: 8),
                _buildEvidenceDomainRow(
                  domain: 'Catalog Activity',
                  status:
                      '${response.catalogActivityStatus.toUpperCase()} (${response.observationCount} observations)',
                  isAvailable: true,
                  color: const Color(0xFF2ECC71),
                ),
                const SizedBox(height: 6),
                _buildEvidenceDomainRow(
                  domain: 'Media Attention',
                  status: 'Inactive / Unverified',
                  isAvailable: false,
                  color: FansivibeColors.secondary,
                ),
                const SizedBox(height: 6),
                _buildEvidenceDomainRow(
                  domain: 'Consumer Demand',
                  status: directDemand
                      ? 'Verified Demand'
                      : 'Unavailable (insufficient evidence)',
                  isAvailable: directDemand,
                  color: directDemand
                      ? const Color(0xFF2ECC71)
                      : const Color(0xFFE67E22),
                ),
              ],
            ),
          ),
          if (limitations.isNotEmpty) ...[
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: FansivibeColors.surfaceContainer,
                borderRadius: BorderRadius.circular(10),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'OBSERVATION LIMITATIONS',
                    style: TextStyle(
                      fontFamily: 'Inter',
                      fontSize: 10,
                      fontWeight: FontWeight.w700,
                      letterSpacing: 1.0,
                      color: FansivibeColors.secondary,
                    ),
                  ),
                  const SizedBox(height: 6),
                  ...limitations.map(
                    (lim) => Padding(
                      padding: const EdgeInsets.symmetric(vertical: 2),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            '• ',
                            style: TextStyle(
                              color: FansivibeColors.secondary,
                              fontSize: 12,
                            ),
                          ),
                          Expanded(
                            child: Text(
                              lim,
                              style: TextStyle(
                                fontFamily: 'Inter',
                                fontSize: 11.5,
                                color: FansivibeColors.secondary,
                              ),
                            ),
                          ),
                        ],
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

  Widget _buildEvidenceDomainRow({
    required String domain,
    required String status,
    required bool isAvailable,
    required Color color,
  }) {
    return Row(
      children: [
        Icon(
          isAvailable
              ? Icons.check_circle_outline_rounded
              : Icons.radio_button_unchecked_rounded,
          size: 13,
          color: color,
        ),
        const SizedBox(width: 8),
        Text(
          '$domain:',
          style: const TextStyle(
            fontFamily: 'Inter',
            fontSize: 11,
            fontWeight: FontWeight.w600,
            color: FansivibeColors.onSurface,
          ),
        ),
        const SizedBox(width: 6),
        Expanded(
          child: Text(
            status,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
              fontFamily: 'Inter',
              fontSize: 11,
              fontWeight: FontWeight.w500,
              color: color,
            ),
          ),
        ),
      ],
    );
  }
}

/// Prompt card for guests when viewing trend analytics requiring authentication.
class TrendingGuestNoticeCard extends StatelessWidget {
  const TrendingGuestNoticeCard({required this.onSignInTap, super.key});

  final VoidCallback onSignInTap;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: Colors.white.withValues(alpha: 0.06),
          width: 1,
        ),
      ),
      padding: const EdgeInsets.all(18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.analytics_outlined,
                color: FansivibeColors.primary,
                size: 16,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'TREND INTELLIGENCE ACCESS',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontFamily: 'Inter',
                    fontSize: 10.5,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 1.5,
                    color: FansivibeColors.primary,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          const Text(
            'Authenticated Fashion Analytics',
            style: TextStyle(
              fontFamily: 'Noto Serif',
              fontSize: 18,
              fontWeight: FontWeight.w500,
              color: FansivibeColors.onSurface,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            'Direct catalog observation metrics and brand assortment velocity require an active account session. Sign in to view global trends.',
            style: FansivibeTypography.bodyMediumWithFamily.copyWith(
              fontSize: 12.5,
              height: 1.4,
              color: FansivibeColors.secondary,
            ),
          ),
          const SizedBox(height: 14),
          InkWell(
            onTap: onSignInTap,
            borderRadius: BorderRadius.circular(20),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
              decoration: BoxDecoration(
                color: FansivibeColors.primary.withValues(alpha: 0.15),
                borderRadius: BorderRadius.circular(20),
                border: Border.all(
                  color: FansivibeColors.primary.withValues(alpha: 0.5),
                  width: 1,
                ),
              ),
              child: const Text(
                'SIGN IN FOR TREND ANALYTICS →',
                style: TextStyle(
                  fontFamily: 'Inter',
                  fontSize: 11.5,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 1.0,
                  color: FansivibeColors.primary,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// One card in the catalog trend candidates grid adhering to 65/35 proportion rule.
class TrendingCandidateCard extends StatelessWidget {
  const TrendingCandidateCard({
    required this.item,
    this.onExploreTrend,
    super.key,
  });

  final DiscoveryTrendItem item;
  final VoidCallback? onExploreTrend;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: Colors.white.withValues(alpha: 0.05),
          width: 1,
        ),
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // 65% Visual Area
          AspectRatio(
            aspectRatio: 0.95,
            child: Stack(
              fit: StackFit.expand,
              children: [
                const AtelierImage(
                  assetPath: 'assets/images/discover_look_urban_minimal.jpg',
                  fit: BoxFit.cover,
                ),
                // Top-left catalog status
                Positioned(
                  top: 8,
                  left: 8,
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 6,
                      vertical: 3,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.black.withValues(alpha: 0.7),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(
                        color: FansivibeColors.primary.withValues(alpha: 0.5),
                        width: 0.8,
                      ),
                    ),
                    child: Text(
                      item.catalogActivityStatus.toUpperCase(),
                      style: const TextStyle(
                        fontFamily: 'Inter',
                        fontSize: 9.5,
                        fontWeight: FontWeight.w700,
                        color: FansivibeColors.primary,
                      ),
                    ),
                  ),
                ),
                // Fixture badge if fixtureDerived
                if (item.fixtureDerived)
                  Positioned(
                    top: 8,
                    right: 8,
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 6,
                        vertical: 3,
                      ),
                      decoration: BoxDecoration(
                        color: const Color(0xFFD35400).withValues(alpha: 0.9),
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: const Text(
                        'FIXTURE',
                        style: TextStyle(
                          fontFamily: 'Inter',
                          fontSize: 9,
                          fontWeight: FontWeight.w700,
                          color: Colors.white,
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          ),

          // 35% Information Hierarchy
          Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  item.category.toUpperCase(),
                  style: TextStyle(
                    fontFamily: 'Inter',
                    fontSize: 10,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 1.0,
                    color: FansivibeColors.primary,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
                const SizedBox(height: 3),
                Text(
                  item.canonicalName,
                  style: const TextStyle(
                    fontFamily: 'Inter',
                    fontSize: 13,
                    fontWeight: FontWeight.w500,
                    color: FansivibeColors.onSurface,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
                const SizedBox(height: 4),
                Text(
                  '${item.distinctProducts} products • ${item.distinctSources} sources',
                  style: TextStyle(
                    fontFamily: 'Inter',
                    fontSize: 11,
                    color: FansivibeColors.secondary,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
                if (item.catalogGrowth != null) ...[
                  const SizedBox(height: 4),
                  Text(
                    '+${(item.catalogGrowth! * 100).toInt()}% catalog additions',
                    style: const TextStyle(
                      fontFamily: 'Inter',
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                      color: Color(0xFF2ECC71),
                    ),
                  ),
                ],
                if (onExploreTrend != null) ...[
                  const SizedBox(height: 6),
                  Align(
                    alignment: Alignment.centerLeft,
                    child: TextButton.icon(
                      onPressed: onExploreTrend,
                      style: TextButton.styleFrom(
                        padding: EdgeInsets.zero,
                        minimumSize: const Size(0, 28),
                        tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                      ),
                      icon: const Icon(
                        Icons.insights_rounded,
                        size: 14,
                        color: FansivibeColors.primary,
                      ),
                      label: const Text(
                        'Explore trend',
                        style: TextStyle(
                          fontFamily: 'Inter',
                          fontSize: 11.5,
                          color: FansivibeColors.primary,
                        ),
                      ),
                    ),
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}
