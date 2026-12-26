import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/discover/data/discover_client.dart';
import 'package:fansivibe/features/discover/discover.dart';
import 'package:fansivibe/features/discover/domain/discover_2_session.dart';
import 'package:fansivibe/features/discover/domain/discover_category_taxonomy.dart';
import 'package:fansivibe/features/discover/presentation/category_experience/discover_category_screen.dart';
import 'package:fansivibe/features/discover/presentation/widgets/discover_widgets.dart';
import 'package:fansivibe/features/discover/presentation/widgets/product_offer_comparison_sheet.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/user_session.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

/// Dedicated **Discover → For You** experience matching the approved prototype.
///
/// Reuses existing Fansivibe contracts:
/// - `GET /v1/discovery/for-you` (UserState preferences + Wardrobe affinity)
/// - `GET /v1/discovery/looks/complete` (Wardrobe-aware complete looks)
/// - `GET /v1/discovery/products/{id}/offers` via [ProductOfferComparisonSheet]
/// - `POST /v1/discovery/events` for interaction telemetry
///
/// Strict data honesty invariants:
/// - Never fabricates profile traits, prices, MRPs, discounts, URLs, or reasons.
/// - Distinguishes guest, sparse profile, empty results, empty wardrobe, and API failure.
/// - Clears all user-scoped state immediately on account switch (`AuthSession.authVersion`).
class AdaptiveForYouView extends StatefulWidget {
  const AdaptiveForYouView({
    required this.repository,
    this.userProfileRepository,
    this.searchQuery = '',
    this.onResetFilters,
    this.isPrototypeDemo = false,
    this.prototypeStateLabel,
    this.onSignInTap,
    this.onSavedCountChanged,
    this.searchFocusNode,
    this.searchController,
    this.onOpenWardrobe,
    super.key,
  });

  final DiscoverRepository repository;
  final UserProfileRepository? userProfileRepository;
  final String searchQuery;
  final VoidCallback? onResetFilters;
  final bool isPrototypeDemo;
  final String? prototypeStateLabel;
  final VoidCallback? onSignInTap;
  final ValueChanged<int>? onSavedCountChanged;
  final FocusNode? searchFocusNode;
  final TextEditingController? searchController;
  final VoidCallback? onOpenWardrobe;

  @override
  State<AdaptiveForYouView> createState() => _AdaptiveForYouViewState();
}

enum _BudgetPreset {
  under999('Under ₹999', null, 999),
  under1999('Under ₹1,999', null, 1999),
  under2999('Under ₹2,999', null, 2999),
  premium('Premium', 3000, null);

  const _BudgetPreset(this.label, this.minPrice, this.maxPrice);
  final String label;
  final double? minPrice;
  final double? maxPrice;
}

/// Presentation-only tier derived strictly from verified server context.
enum _ForYouTier { guest, sparse, partial, established }

class _AdaptiveForYouViewState extends State<AdaptiveForYouView> {
  static const List<DiscoverCategoryEntryPoint> _approvedCategories = [
    DiscoverCategoryEntryPoint.clothing,
    DiscoverCategoryEntryPoint.sneakers,
    DiscoverCategoryEntryPoint.hairstyles,
    DiscoverCategoryEntryPoint.beards,
    DiscoverCategoryEntryPoint.accessories,
    DiscoverCategoryEntryPoint.outfits,
    DiscoverCategoryEntryPoint.grooming,
  ];

  static const List<String> _goalOptions = [
    'Work',
    'Weekend',
    'Date',
    'Party',
    'Travel',
  ];

  static const List<String> _contextQuestionOptions = [
    'Work',
    'Weekend',
    'Date',
    'Travel',
    'Just browsing',
  ];

  static const List<String> _refineStyleOptions = [
    'Minimal',
    'Smart casual',
    'Classic',
    'Street',
  ];

  static const List<String> _refineFitOptions = [
    'Relaxed',
    'Tailored',
    'Slim',
    'Regular',
  ];

  static const List<String> _refinePaletteOptions = [
    'Neutral',
    'Earth tones',
    'Monochrome',
    'Navy',
  ];

  static List<String> _backendCategoriesFor(DiscoverCategoryEntryPoint entry) {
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
        return const ['accessories'];
      case DiscoverCategoryEntryPoint.outfits:
        return const ['outfits', 'full_looks'];
      case DiscoverCategoryEntryPoint.grooming:
        return const ['grooming'];
      case DiscoverCategoryEntryPoint.bags:
      case DiscoverCategoryEntryPoint.watches:
      case DiscoverCategoryEntryPoint.jewelry:
        return const ['accessories'];
    }
  }

  late final TextEditingController _localSearchController;
  late final FocusNode _localSearchFocusNode;

  TextEditingController get _searchCtrl =>
      widget.searchController ?? _localSearchController;
  FocusNode get _searchFocus => widget.searchFocusNode ?? _localSearchFocusNode;

  bool _loading = true;
  bool _loadingMore = false;
  DiscoverFailure? _failure;

  ForYouDiscoveryResponse? _discoveryResponse;
  List<ProductRecommendationItem> _loadedItems = const [];
  CompleteLooksDiscoveryResponse? _completeLooks;

  DiscoverCategoryEntryPoint? _selectedCategory;
  final DiscoverySession _categorySession = DiscoverySession();
  _BudgetPreset? _selectedBudget;
  String? _selectedGoal;
  String _searchText = '';
  bool _showAll = false;

  final Set<String> _savedProductIds = {};
  final Set<String> _expandedMatchProductIds = {};
  final Set<String> _sessionRefinedStyles = {};
  final Set<String> _sessionRefinedFits = {};
  final Set<String> _sessionRefinedPalette = {};

  int _requestEpoch = 0;
  int _currentPage = 1;
  bool _hasNextPage = false;

  @override
  void initState() {
    super.initState();
    _localSearchController = TextEditingController(text: widget.searchQuery);
    _localSearchFocusNode = FocusNode();
    _searchText = widget.searchQuery.trim();
    if (widget.searchController != null &&
        widget.searchController!.text.isEmpty &&
        widget.searchQuery.isNotEmpty) {
      widget.searchController!.text = widget.searchQuery;
    }
    AuthSession.authVersion.addListener(_onAuthChanged);
    UserSession.profileVersion.addListener(_onProfileChanged);
    _load();
  }

  @override
  void didUpdateWidget(covariant AdaptiveForYouView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.repository != widget.repository ||
        oldWidget.prototypeStateLabel != widget.prototypeStateLabel) {
      _resetUserScopedState();
      _load();
    } else if (oldWidget.searchQuery != widget.searchQuery &&
        widget.searchQuery.trim() != _searchText) {
      _searchText = widget.searchQuery.trim();
      _searchCtrl.text = widget.searchQuery;
      _load();
    }
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAuthChanged);
    UserSession.profileVersion.removeListener(_onProfileChanged);
    _categorySession.dispose();
    _localSearchController.dispose();
    _localSearchFocusNode.dispose();
    super.dispose();
  }

  void _resetUserScopedState() {
    _discoveryResponse = null;
    _loadedItems = const [];
    _completeLooks = null;
    _savedProductIds.clear();
    _expandedMatchProductIds.clear();
    _sessionRefinedStyles.clear();
    _sessionRefinedFits.clear();
    _sessionRefinedPalette.clear();
    _selectedCategory = null;
    _selectedBudget = null;
    _selectedGoal = null;
    _showAll = false;
    _currentPage = 1;
    _hasNextPage = false;
    widget.onSavedCountChanged?.call(0);
  }

  void _onAuthChanged() {
    if (!mounted) return;
    _resetUserScopedState();
    _load();
  }

  void _onProfileChanged() {
    if (!mounted || _isGuest) return;
    // Drop cached recommendations immediately so newly excluded aesthetics cannot
    // remain visible while fresh server-filtered data loads. Preserve filters/navigation.
    setState(() {
      _requestEpoch++;
      _discoveryResponse = null;
      _loadedItems = const [];
      _completeLooks = null;
      _currentPage = 1;
      _hasNextPage = false;
    });
    _load();
  }

  bool get _isGuest => isGuestUser || !AuthSession.isAuthenticated;

  Future<void> _load({bool append = false}) async {
    final authEpoch = AuthSession.authVersion.value;
    final profileEpoch = UserSession.profileVersion.value;
    final reqEpoch = ++_requestEpoch;
    final guest = _isGuest;
    final targetPage = append ? _currentPage + 1 : 1;

    setState(() {
      if (append) {
        _loadingMore = true;
      } else {
        _loading = true;
        _failure = null;
      }
    });

    final trimmedQuery = _searchText.trim();
    final forYouFuture = widget.repository.getForYouRecommendations(
      page: targetPage,
      pageSize: 20,
      q: trimmedQuery.isEmpty ? null : trimmedQuery,
      categories: _selectedCategory == null
          ? null
          : _backendCategoriesFor(_selectedCategory!),
      minPrice: _selectedBudget?.minPrice,
      maxPrice: _selectedBudget?.maxPrice,
      currency: _selectedBudget == null ? null : 'INR',
      includeSynthetic: widget.isPrototypeDemo,
      isGuest: guest,
    );

    final Future<CompleteLooksDiscoveryResult>? completeLooksFuture =
        (!append && !guest)
        ? widget.repository.getCompleteLooks(
            limit: 4,
            allowWardrobe: true,
            includeSynthetic: widget.isPrototypeDemo,
          )
        : null;

    final forYouResult = await forYouFuture;
    final completeLooksResult = completeLooksFuture != null
        ? await completeLooksFuture
        : null;

    if (!mounted ||
        authEpoch != AuthSession.authVersion.value ||
        profileEpoch != UserSession.profileVersion.value ||
        reqEpoch != _requestEpoch) {
      return;
    }

    setState(() {
      _loading = false;
      _loadingMore = false;
      if (forYouResult.isSuccess && forYouResult.response != null) {
        final resp = forYouResult.response!;
        _discoveryResponse = resp;
        _currentPage = resp.page;
        _hasNextPage = resp.hasNext;
        if (append) {
          final seen = _loadedItems.map((e) => e.id).toSet();
          _loadedItems = [
            ..._loadedItems,
            ...resp.items.where((e) => seen.add(e.id)),
          ];
        } else {
          _loadedItems = List<ProductRecommendationItem>.from(resp.items);
        }
      } else if (!append) {
        _discoveryResponse = null;
        _loadedItems = const [];
        _hasNextPage = false;
        _failure = forYouResult.failure;
      }
      if (completeLooksResult != null && completeLooksResult.isSuccess) {
        _completeLooks = completeLooksResult.response;
      }
    });
  }

  void _resetAllFilters() {
    _searchCtrl.clear();
    setState(() {
      _selectedCategory = null;
      _selectedBudget = null;
      _selectedGoal = null;
      _searchText = '';
      _showAll = false;
    });
    widget.onResetFilters?.call();
    _load();
  }

  bool _matchesSelectedGoal(ProductRecommendationItem item) {
    final goal = _selectedGoal;
    if (goal == null) return true;
    final token = goal.toLowerCase();
    final attrOccasion = item.attributes['occasion'];
    final attrOccasions = item.attributes['occasions'];
    if (attrOccasion is String && attrOccasion.toLowerCase().contains(token)) {
      return true;
    }
    if (attrOccasions is List &&
        attrOccasions.any((e) => e.toString().toLowerCase().contains(token))) {
      return true;
    }
    if (item.ffoConcepts.any((c) => c.toLowerCase().contains(token))) {
      return true;
    }
    if (item.explanation.reasons.any((r) => r.toLowerCase().contains(token))) {
      return true;
    }
    return false;
  }

  List<ProductRecommendationItem> get _filteredItems {
    if (_selectedGoal == null) return _loadedItems;
    return _loadedItems.where(_matchesSelectedGoal).toList();
  }

  bool get _hasActiveFilters =>
      _selectedCategory != null ||
      _selectedBudget != null ||
      _selectedGoal != null ||
      _searchText.trim().isNotEmpty;

  int get _sheetFilterCount =>
      (_selectedBudget != null ? 1 : 0) + (_selectedGoal != null ? 1 : 0);

  void _toggleSaveProduct(ProductRecommendationItem item) {
    if (_isGuest) {
      if (widget.onSignInTap != null) {
        widget.onSignInTap!();
      } else {
        promptGuestSignIn(
          context,
          action: 'Sign in to save items to your wishlist. Browsing stays free.',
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
    widget.onSavedCountChanged?.call(_savedProductIds.length);
    final now = DateTime.now().toUtc();
    widget.repository.recordEvents([
      DiscoveryEventItem(
        eventId: newDiscoveryEventId(),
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
            nowSaved ? 'Saved to your wishlist' : 'Removed from wishlist',
          ),
          behavior: SnackBarBehavior.floating,
          duration: const Duration(seconds: 2),
        ),
      );
  }

  void _openProductSheet(ProductRecommendationItem item) {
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
  }

  String _formatPrice(double price, String currency) {
    final rounded = price.round();
    final cur = currency.trim().toUpperCase();
    if (cur == 'INR') {
      final str = rounded.toString();
      if (str.length <= 3) return '₹$str';
      final last3 = str.substring(str.length - 3);
      var rest = str.substring(0, str.length - 3);
      final parts = <String>[];
      while (rest.length > 2) {
        parts.insert(0, rest.substring(rest.length - 2));
        rest = rest.substring(0, rest.length - 2);
      }
      if (rest.isNotEmpty) parts.insert(0, rest);
      return '₹${parts.join(',')},$last3';
    }
    if (cur.isEmpty) return '$rounded';
    return '$cur $rounded';
  }

  double? _realOriginalPrice(ProductRecommendationItem item) {
    final raw = item.attributes['originalPrice'] ?? item.attributes['mrp'];
    if (raw is num && raw.isFinite) {
      final val = raw.toDouble();
      if (item.price != null && val > item.price!) return val;
    }
    return null;
  }

  _ForYouTier _deriveTier(
    UserPersonalizationContextSummary? ctx,
    bool isGuest,
  ) {
    if (isGuest || ctx == null) return _ForYouTier.guest;
    var signalGroups = 0;
    if ((ctx.styleType != null && ctx.styleType!.trim().isNotEmpty) ||
        ctx.preferredAesthetics.isNotEmpty) {
      signalGroups++;
    }
    if (ctx.preferredColors.isNotEmpty) signalGroups++;
    if (ctx.preferredFits.isNotEmpty) signalGroups++;
    if (ctx.preferredOccasions.isNotEmpty) signalGroups++;
    if (ctx.preferredCategories.isNotEmpty) signalGroups++;
    if (ctx.maxPrice != null) signalGroups++;
    if (ctx.hasWardrobe) signalGroups++;

    if (signalGroups <= 1) return _ForYouTier.sparse;
    if (signalGroups >= 3 &&
        (ctx.hasWardrobe || ctx.displayTraits.length >= 3)) {
      return _ForYouTier.established;
    }
    return _ForYouTier.partial;
  }

  /// Personal-match % derived ONLY from personal compatibility dimensions:
  /// `(preference_match + style_profile_match + wardrobe_complementarity) / 85 * 100`,
  /// rounded and clamped to 1–99. Excludes `budget_availability` so stock/price
  /// points never inflate personal compatibility (ranking itself is unchanged).
  int? _eligibleMatchPercentage(
    ProductRecommendationItem item,
    _ForYouTier tier,
  ) {
    if (tier != _ForYouTier.partial && tier != _ForYouTier.established) {
      return null;
    }
    final bd = item.scoreBreakdown;
    if (!bd.preferenceMatch.isFinite ||
        !bd.styleProfileMatch.isFinite ||
        !bd.wardrobeComplementarity.isFinite) {
      return null;
    }
    final personalScore =
        bd.preferenceMatch + bd.styleProfileMatch + bd.wardrobeComplementarity;
    if (!personalScore.isFinite || personalScore <= 0) return null;
    return ((personalScore / 85.0) * 100.0).round().clamp(1, 99);
  }

  String? _matchExplanation(ProductRecommendationItem item, _ForYouTier tier) {
    if (_eligibleMatchPercentage(item, tier) == null) return null;
    final bd = item.scoreBreakdown;
    final dims = <String>[
      if (bd.styleProfileMatch > 0) 'Style',
      if (bd.preferenceMatch > 0) 'Preferences',
      if (bd.wardrobeComplementarity > 0) 'Wardrobe',
    ];
    if (dims.isEmpty) return null;
    if (dims.length == 1) return 'Based on your ${dims.first} signal';
    final joined =
        '${dims.sublist(0, dims.length - 1).join(', ')} and ${dims.last}';
    return 'Based on your $joined signals';
  }

  String _polishVerifiedReason(String raw) {
    final trimmed = raw.trim();
    final fitMatch = RegExp(
      r"^Matches preferred fit '([^']+)'$",
      caseSensitive: false,
    ).firstMatch(trimmed);
    if (fitMatch != null) {
      final fit = fitMatch.group(1)!.trim();
      final suffix = fit.toLowerCase().endsWith('fit') ? '' : '-fit';
      return 'Fits your $fit$suffix preference';
    }
    final colorMatch = RegExp(
      r"^Matches preferred color '([^']+)'$",
      caseSensitive: false,
    ).firstMatch(trimmed);
    if (colorMatch != null) {
      final color = colorMatch.group(1)!.trim();
      return 'Matches your $color color preference';
    }
    if (trimmed == 'Versatile neutral color complements your wardrobe palette') {
      return 'Neutral tone that pairs with your wardrobe';
    }
    return trimmed;
  }

  String? _honestReason(ProductRecommendationItem item, bool isGuest) {
    if (item.explanation.reasons.isNotEmpty) {
      return _polishVerifiedReason(item.explanation.reasons.first);
    }
    if (item.scoreBreakdown.matchReasons.isNotEmpty) {
      return _polishVerifiedReason(item.scoreBreakdown.matchReasons.first);
    }
    if (!isGuest &&
        item.explanation.summary.isNotEmpty &&
        !item.explanation.summary.startsWith('Catalog recommendation in')) {
      return _polishVerifiedReason(item.explanation.summary);
    }
    return null;
  }

  List<String> _displayProfileChips(
    UserPersonalizationContextSummary? ctx,
    bool isGuest,
  ) {
    if (isGuest) return const [];
    final serverTraits = ctx?.displayTraits ?? const [];
    if (serverTraits.isNotEmpty) return serverTraits;
    final sessionTraits = <String>[
      ..._sessionRefinedStyles,
      ..._sessionRefinedFits,
      ..._sessionRefinedPalette,
    ];
    return sessionTraits;
  }

  Future<void> _openRefineSheet() async {
    if (_isGuest) {
      if (widget.onSignInTap != null) {
        widget.onSignInTap!();
      } else {
        promptGuestSignIn(
          context,
          action: 'Sign in to save style preferences to your account.',
        );
      }
      return;
    }

    final draftStyles = Set<String>.from(_sessionRefinedStyles);
    final draftFits = Set<String>.from(_sessionRefinedFits);
    final draftPalette = Set<String>.from(_sessionRefinedPalette);
    final ctx = _discoveryResponse?.appliedContext;
    if (draftStyles.isEmpty && ctx?.styleType != null) {
      draftStyles.add(
        '${ctx!.styleType![0].toUpperCase()}${ctx.styleType!.substring(1)}',
      );
    }
    if (draftFits.isEmpty && ctx != null) {
      draftFits.addAll(ctx.preferredFits);
    }
    if (draftPalette.isEmpty && ctx != null) {
      draftPalette.addAll(ctx.preferredColors);
    }

    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (sheetCtx) {
        return StatefulBuilder(
          builder: (sheetCtx, setSheetState) {
            Widget chipGroup(
              String label,
              List<String> options,
              Set<String> target,
            ) {
              return Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    label.toUpperCase(),
                    style: FansivibeTypography.labelSmallWithFamily.copyWith(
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
                      for (final opt in options)
                        _SelectablePill(
                          label: opt,
                          selected: target.any(
                            (e) => e.toLowerCase() == opt.toLowerCase(),
                          ),
                          sageVariant: true,
                          onTap: () => setSheetState(() {
                            final existing = target
                                .where(
                                  (e) => e.toLowerCase() == opt.toLowerCase(),
                                )
                                .toList();
                            if (existing.isNotEmpty) {
                              for (final e in existing) {
                                target.remove(e);
                              }
                            } else {
                              target.add(opt);
                            }
                          }),
                        ),
                    ],
                  ),
                ],
              );
            }

            return _PrototypeSheetFrame(
              title: 'Refine your edit',
              onClose: () => Navigator.of(sheetCtx).pop(),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    widget.userProfileRepository != null
                        ? 'Changes save to your Fansivibe style profile.'
                        : 'Session refinement — open Profile preferences to save permanently.',
                    style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                      fontSize: 12.5,
                      color: FansivibeColors.secondary,
                    ),
                  ),
                  const SizedBox(height: 16),
                  chipGroup('Style direction', _refineStyleOptions, draftStyles),
                  const SizedBox(height: 16),
                  chipGroup('Fit', _refineFitOptions, draftFits),
                  const SizedBox(height: 16),
                  chipGroup('Palette', _refinePaletteOptions, draftPalette),
                  const SizedBox(height: 20),
                  Row(
                    children: [
                      Expanded(
                        child: OutlinedButton(
                          onPressed: () {
                            setState(() {
                              _sessionRefinedStyles.clear();
                              _sessionRefinedFits.clear();
                              _sessionRefinedPalette.clear();
                            });
                            Navigator.of(sheetCtx).pop();
                          },
                          style: OutlinedButton.styleFrom(
                            minimumSize: const Size.fromHeight(44),
                            shape: const StadiumBorder(),
                            side: BorderSide(
                              color: FansivibeColors.primary.withValues(
                                alpha: 0.28,
                              ),
                            ),
                          ),
                          child: const Text('Clear'),
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        flex: 2,
                        child: FilledButton(
                          onPressed: () async {
                            final profileRepo = widget.userProfileRepository;
                            var persisted = false;
                            if (profileRepo != null &&
                                AuthSession.isAuthenticated) {
                              if (draftStyles.isNotEmpty) {
                                final updated = await profileRepo
                                    .updateStyleType(
                                      draftStyles.first.toLowerCase(),
                                    );
                                persisted = updated != null;
                              }
                            }
                            if (!mounted) return;
                            setState(() {
                              _sessionRefinedStyles
                                ..clear()
                                ..addAll(draftStyles);
                              _sessionRefinedFits
                                ..clear()
                                ..addAll(draftFits);
                              _sessionRefinedPalette
                                ..clear()
                                ..addAll(draftPalette);
                            });
                            if (sheetCtx.mounted) {
                              Navigator.of(sheetCtx).pop();
                            }
                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(
                                content: Text(
                                  persisted
                                      ? 'Style direction saved to your profile'
                                      : 'Updated for this session only',
                                ),
                                behavior: SnackBarBehavior.floating,
                              ),
                            );
                            if (persisted) {
                              _load();
                            }
                          },
                          style: FilledButton.styleFrom(
                            backgroundColor: FansivibeColors.primary,
                            foregroundColor: FansivibeColors.surface,
                            minimumSize: const Size.fromHeight(44),
                            shape: const StadiumBorder(),
                          ),
                          child: const Text('Apply preferences'),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }

  Future<void> _openFilterSheet() async {
    var draftBudget = _selectedBudget;
    var draftGoal = _selectedGoal;

    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (sheetCtx) {
        return StatefulBuilder(
          builder: (sheetCtx, setSheetState) {
            return _PrototypeSheetFrame(
              title: 'Filter your edit',
              onClose: () => Navigator.of(sheetCtx).pop(),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'BUDGET',
                    style: FansivibeTypography.labelSmallWithFamily.copyWith(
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
                      for (final preset in _BudgetPreset.values)
                        _SelectablePill(
                          label: preset.label,
                          selected: draftBudget == preset,
                          onTap: () => setSheetState(() {
                            draftBudget = draftBudget == preset ? null : preset;
                          }),
                        ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'FOR YOUR GOALS',
                    style: FansivibeTypography.labelSmallWithFamily.copyWith(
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
                      for (final goal in _goalOptions)
                        _SelectablePill(
                          label: goal,
                          selected: draftGoal == goal,
                          sageVariant: true,
                          onTap: () => setSheetState(() {
                            draftGoal = draftGoal == goal ? null : goal;
                          }),
                        ),
                    ],
                  ),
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
                            side: BorderSide(
                              color: FansivibeColors.primary.withValues(
                                alpha: 0.28,
                              ),
                            ),
                          ),
                          child: const Text('Reset all'),
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        flex: 2,
                        child: FilledButton(
                          onPressed: () {
                            final budgetChanged =
                                draftBudget != _selectedBudget;
                            setState(() {
                              _selectedBudget = draftBudget;
                              _selectedGoal = draftGoal;
                            });
                            Navigator.of(sheetCtx).pop();
                            if (budgetChanged) _load();
                          },
                          style: FilledButton.styleFrom(
                            backgroundColor: FansivibeColors.primary,
                            foregroundColor: FansivibeColors.surface,
                            minimumSize: const Size.fromHeight(44),
                            shape: const StadiumBorder(),
                          ),
                          child: const Text('Show results'),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }

  void _handleWardrobeCta(bool isGuest, bool hasWardrobe) {
    if (isGuest) {
      if (widget.onSignInTap != null) {
        widget.onSignInTap!();
      } else {
        promptGuestSignIn(
          context,
          action: 'Sign in to match products with clothes you already own.',
        );
      }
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

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Padding(
        padding: EdgeInsets.symmetric(vertical: 48),
        child: Center(
          child: CircularProgressIndicator(color: FansivibeColors.primary),
        ),
      );
    }

    if (_failure != null && _discoveryResponse == null) {
      return _buildErrorCard();
    }

    final response = _discoveryResponse;
    final ctx = response?.appliedContext;
    final isGuest = (ctx?.isGuest ?? true) || _isGuest;
    final hasWardrobe = !isGuest && (ctx?.hasWardrobe ?? false);
    final tier = _deriveTier(ctx, isGuest);
    final traits = _displayProfileChips(ctx, isGuest);
    final allFiltered = _filteredItems;
    final visibleProducts = (!_hasActiveFilters && !_showAll && allFiltered.length > 4)
        ? allFiltered.take(4).toList()
        : allFiltered;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // 1. Adaptive For You intro / current edit
        _buildPersonalEditCard(
          tier: tier,
          isGuest: isGuest,
          hasWardrobe: hasWardrobe,
          traits: traits,
          isPersonalized: !isGuest && (response?.isPersonalized ?? false),
        ),

        // 2. Optional lightweight contextual question (session-only)
        if (tier == _ForYouTier.guest || tier == _ForYouTier.partial) ...[
          const SizedBox(height: 16),
          _buildContextualQuestionCard(isGuest: isGuest),
        ],
        const SizedBox(height: 22),

        // 3. Explore by Category (immediately after contextual question)
        _buildCategorySection(context),
        const SizedBox(height: 22),

        // Search + Filter
        _buildSearchAndFilterRow(),
        if (_hasActiveFilters) ...[
          const SizedBox(height: 10),
          _buildActiveFilterBar(),
        ],
        const SizedBox(height: 22),

        // 4. Personalized recommendations
        _buildSelectedForYouHeader(
          totalLoaded: allFiltered.length,
          totalBackend: response?.totalCount ?? allFiltered.length,
        ),
        const SizedBox(height: 12),
        if (visibleProducts.isEmpty)
          _buildEmptyState()
        else
          _buildProductGrid(visibleProducts, isGuest, tier),
        if (_hasNextPage && (_showAll || _hasActiveFilters)) ...[
          const SizedBox(height: 14),
          Center(
            child: _loadingMore
                ? const CircularProgressIndicator(
                    color: FansivibeColors.primary,
                  )
                : OutlinedButton(
                    onPressed: () => _load(append: true),
                    style: OutlinedButton.styleFrom(
                      shape: const StadiumBorder(),
                      foregroundColor: FansivibeColors.primary,
                      side: BorderSide(
                        color: FansivibeColors.primary.withValues(alpha: 0.35),
                      ),
                    ),
                    child: const Text('Load more recommendations'),
                  ),
          ),
        ],

        // 5. Why these were picked (only when real evidence exists)
        if ((tier == _ForYouTier.partial || tier == _ForYouTier.established) &&
            visibleProducts.isNotEmpty)
          _buildWhyPickedSummary(visibleProducts),

        const SizedBox(height: 22),

        // 6. Works with Your Wardrobe
        _buildWardrobeCard(
          isGuest: isGuest,
          hasWardrobe: hasWardrobe,
          ctx: ctx,
        ),
      ],
    );
  }

  Widget _buildContextualQuestionCard({required bool isGuest}) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(
          color: FansivibeColors.primary.withValues(alpha: 0.14),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'What are you dressing for today?',
            style: TextStyle(
              fontFamily: FansivibeTypography.displayFamily,
              fontSize: 16,
              fontWeight: FontWeight.w700,
              color: Color(0xFF1D1D1B),
            ),
          ),
          const SizedBox(height: 3),
          Text(
            isGuest
                ? 'Quick session choice to narrow what you see right now.'
                : 'Refines this session only without changing your saved profile.',
            style: const TextStyle(
              fontFamily: FansivibeTypography.textFamily,
              fontSize: 12,
              color: Color(0xFF595852),
            ),
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final option in _contextQuestionOptions)
                _SelectablePill(
                  label: option,
                  selected: option == 'Just browsing'
                      ? _selectedGoal == null
                      : _selectedGoal == option,
                  sageVariant: true,
                  onTap: () => setState(() {
                    if (option == 'Just browsing') {
                      _selectedGoal = null;
                    } else {
                      _selectedGoal = _selectedGoal == option ? null : option;
                    }
                  }),
                ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildWhyPickedSummary(List<ProductRecommendationItem> items) {
    final wardrobeCount = items
        .where((e) => e.scoreBreakdown.wardrobeComplementarity > 0)
        .length;
    final prefCount = items
        .where((e) => e.scoreBreakdown.preferenceMatch > 0)
        .length;
    final styleCount = items
        .where((e) => e.scoreBreakdown.styleProfileMatch > 0)
        .length;
    final lines = <String>[
      if (wardrobeCount > 0)
        '$wardrobeCount ${wardrobeCount == 1 ? 'pick matches' : 'picks match'} your wardrobe',
      if (prefCount > 0)
        '$prefCount ${prefCount == 1 ? 'recommendation fits' : 'recommendations fit'} your saved preferences',
      if (styleCount > 0)
        '$styleCount ${styleCount == 1 ? 'pick aligns' : 'picks align'} with your style profile',
    ];
    if (lines.isEmpty) return const SizedBox.shrink();

    return Padding(
      padding: const EdgeInsets.only(top: 18),
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 14),
        decoration: BoxDecoration(
          color: FansivibeColors.primaryContainer.withValues(alpha: 0.65),
          borderRadius: BorderRadius.circular(18),
          border: Border.all(
            color: FansivibeColors.primary.withValues(alpha: 0.14),
          ),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Why these were picked',
              style: TextStyle(
                fontFamily: FansivibeTypography.displayFamily,
                fontSize: 16,
                fontWeight: FontWeight.w700,
                color: Color(0xFF1D1D1B),
              ),
            ),
            const SizedBox(height: 8),
            for (final line in lines)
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
                          fontFamily: FansivibeTypography.textFamily,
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
        ),
      ),
    );
  }

  Widget _buildPersonalEditCard({
    required _ForYouTier tier,
    required bool isGuest,
    required bool hasWardrobe,
    required List<String> traits,
    required bool isPersonalized,
  }) {
    final String heading;
    final String bodyText;
    switch (tier) {
      case _ForYouTier.guest:
        heading = 'Find your direction';
        bodyText =
            'Browse curated picks now. Make a quick session choice below or sign in to personalize your edit.';
      case _ForYouTier.sparse:
        heading = 'Starting with what you like';
        bodyText = traits.isNotEmpty
            ? 'Picks shaped by the signals you have shared so far.'
            : 'Fresh catalog picks ready to explore right now.';
      case _ForYouTier.partial:
        heading = 'Picked for your current style';
        bodyText =
            'Shaped by your confirmed preferences. Choose an occasion below to sharpen today\'s edit.';
      case _ForYouTier.established:
        heading = 'Your Edit Today';
        bodyText = hasWardrobe
            ? 'Built from your confirmed preferences, wardrobe context and style signals.'
            : 'Built from your confirmed preferences and style signals.';
    }

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(18, 16, 18, 16),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFFE8EFE0), Color(0xFFE3E9D8), Color(0xFFF0E9D8)],
        ),
        borderRadius: BorderRadius.circular(24),
        border: Border.all(
          color: FansivibeColors.primary.withValues(alpha: 0.14),
        ),
        boxShadow: [
          BoxShadow(
            color: const Color(0xFF1D1D1B).withValues(alpha: 0.045),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Expanded(
                child: Text(
                  'YOUR PERSONAL EDIT',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontFamily: FansivibeTypography.textFamily,
                    fontSize: 10,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 1.4,
                    color: FansivibeColors.primary,
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Semantics(
                button: true,
                label: 'Refine',
                child: InkWell(
                  onTap: _openRefineSheet,
                  borderRadius: BorderRadius.circular(999),
                  child: Container(
                    constraints: const BoxConstraints(minHeight: 34),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 6,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white.withValues(alpha: 0.88),
                      borderRadius: BorderRadius.circular(999),
                      border: Border.all(
                        color: FansivibeColors.primary.withValues(alpha: 0.2),
                      ),
                    ),
                    child: const Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(
                          Icons.edit_outlined,
                          size: 13,
                          color: FansivibeColors.primary,
                        ),
                        SizedBox(width: 5),
                        Text(
                          'Refine',
                          style: TextStyle(
                            fontFamily: FansivibeTypography.textFamily,
                            fontSize: 12,
                            fontWeight: FontWeight.w600,
                            color: FansivibeColors.primary,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            heading,
            style: const TextStyle(
              fontFamily: FansivibeTypography.displayFamily,
              fontSize: 24,
              fontWeight: FontWeight.w700,
              height: 1.15,
              color: Color(0xFF1D1D1B),
            ),
          ),
          const SizedBox(height: 6),
          Text(
            bodyText,
            style: const TextStyle(
              fontFamily: FansivibeTypography.textFamily,
              fontSize: 13,
              height: 1.4,
              color: Color(0xFF41423B),
            ),
          ),
          if (traits.isNotEmpty) ...[
            const SizedBox(height: 12),
            Wrap(
              spacing: 7,
              runSpacing: 7,
              children: [
                for (final trait in traits)
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 11,
                      vertical: 6,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white.withValues(alpha: 0.86),
                      borderRadius: BorderRadius.circular(999),
                      border: Border.all(
                        color: FansivibeColors.primary.withValues(alpha: 0.14),
                      ),
                    ),
                    child: Text(
                      trait,
                      style: const TextStyle(
                        fontFamily: FansivibeTypography.textFamily,
                        fontSize: 12,
                        fontWeight: FontWeight.w500,
                        color: FansivibeColors.primary,
                      ),
                    ),
                  ),
              ],
            ),
          ] else if (isGuest) ...[
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed:
                  widget.onSignInTap ??
                  () => promptGuestSignIn(
                    context,
                    action: 'Sign in to unlock personalized recommendations.',
                  ),
              icon: const Icon(Icons.person_outline_rounded, size: 16),
              label: const Text('Sign in to personalize'),
              style: FilledButton.styleFrom(
                backgroundColor: FansivibeColors.primary,
                foregroundColor: FansivibeColors.surface,
                minimumSize: const Size(0, 38),
                padding: const EdgeInsets.symmetric(horizontal: 16),
                shape: const StadiumBorder(),
                textStyle: const TextStyle(
                  fontSize: 12.5,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ] else if (widget.isPrototypeDemo &&
              widget.prototypeStateLabel != null) ...[
            const SizedBox(height: 10),
            Text(
              widget.prototypeStateLabel!,
              style: const TextStyle(
                fontFamily: FansivibeTypography.textFamily,
                fontSize: 11.5,
                color: FansivibeColors.primary,
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildCategorySection(BuildContext context) {
    final textScale = MediaQuery.textScalerOf(context).scale(11.5);
    final railHeight = textScale > 14 ? 112.0 : 94.0;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Explore by Category',
          style: TextStyle(
            fontFamily: FansivibeTypography.displayFamily,
            fontSize: 20,
            fontWeight: FontWeight.w700,
            height: 1.2,
            color: Color(0xFF1D1D1B),
          ),
        ),
        const SizedBox(height: 3),
        const Text(
          'Browse thematic collections',
          style: TextStyle(
            fontFamily: FansivibeTypography.textFamily,
            fontSize: 12.5,
            color: Color(0xFF595852),
          ),
        ),
        const SizedBox(height: 12),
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
                          sourceMode: DiscoveryMode.forYou,
                          personalizationContext: _isGuest
                              ? null
                              : _discoveryResponse?.appliedContext,
                          isGuest: _isGuest,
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
                          width: 62,
                          height: 62,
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
                            fontFamily: FansivibeTypography.textFamily,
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
              boxShadow: [
                BoxShadow(
                  color: const Color(0xFF1D1D1B).withValues(alpha: 0.04),
                  blurRadius: 8,
                  offset: const Offset(0, 2),
                ),
              ],
            ),
            child: Row(
              children: [
                const Icon(
                  Icons.search_rounded,
                  size: 18,
                  color: Color(0xFF7B7970),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: TextField(
                    controller: _searchCtrl,
                    focusNode: _searchFocus,
                    onChanged: (value) {
                      setState(() => _searchText = value.trim());
                    },
                    onSubmitted: (_) => _load(),
                    textInputAction: TextInputAction.search,
                    style: const TextStyle(
                      fontFamily: FansivibeTypography.textFamily,
                      fontSize: 13,
                      color: Color(0xFF1D1D1B),
                    ),
                    decoration: const InputDecoration(
                      hintText: 'Search your recommendations',
                      hintStyle: TextStyle(
                        fontFamily: FansivibeTypography.textFamily,
                        fontSize: 13,
                        color: Color(0xFF6F6D65),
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
                    label: 'Clear search',
                    child: InkWell(
                      onTap: () {
                        _searchCtrl.clear();
                        setState(() => _searchText = '');
                        _load();
                      },
                      borderRadius: BorderRadius.circular(999),
                      child: Container(
                        width: 24,
                        height: 24,
                        decoration: const BoxDecoration(
                          color: FansivibeColors.sand,
                          shape: BoxShape.circle,
                        ),
                        child: const Icon(
                          Icons.close_rounded,
                          size: 14,
                          color: Color(0xFF595852),
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ),
        const SizedBox(width: 9),
        Semantics(
          button: true,
          label: activeCount > 0
              ? 'Open filters ($activeCount active)'
              : 'Open filters',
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
    final pills = <(String, VoidCallback)>[
      if (_selectedCategory != null)
        (
          _selectedCategory!.label,
          () {
            setState(() => _selectedCategory = null);
            _load();
          },
        ),
      if (_selectedBudget != null)
        (
          _selectedBudget!.label,
          () {
            setState(() => _selectedBudget = null);
            _load();
          },
        ),
      if (_selectedGoal != null)
        (
          _selectedGoal!,
          () => setState(() => _selectedGoal = null),
        ),
      if (_searchText.isNotEmpty)
        (
          '“$_searchText”',
          () {
            _searchCtrl.clear();
            setState(() => _searchText = '');
            _load();
          },
        ),
    ];

    return Wrap(
      spacing: 6,
      runSpacing: 6,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        for (final (label, onClear) in pills)
          InkWell(
            onTap: onClear,
            borderRadius: BorderRadius.circular(999),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
              decoration: BoxDecoration(
                color: FansivibeColors.primaryContainer,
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

  Widget _buildSelectedForYouHeader({
    required int totalLoaded,
    required int totalBackend,
  }) {
    final canToggleViewAll = !_hasActiveFilters && totalLoaded > 4;
    return Row(
      crossAxisAlignment: CrossAxisAlignment.end,
      children: [
        const Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Selected for You',
                style: TextStyle(
                  fontFamily: FansivibeTypography.displayFamily,
                  fontSize: 20,
                  fontWeight: FontWeight.w700,
                  height: 1.2,
                  color: Color(0xFF1D1D1B),
                ),
              ),
              SizedBox(height: 3),
              Text(
                'Personalized picks you can shop',
                style: TextStyle(
                  fontFamily: FansivibeTypography.textFamily,
                  fontSize: 12.5,
                  color: Color(0xFF595852),
                ),
              ),
            ],
          ),
        ),
        if (canToggleViewAll)
          TextButton(
            onPressed: () => setState(() => _showAll = !_showAll),
            style: TextButton.styleFrom(
              padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 4),
              minimumSize: const Size(0, 36),
              foregroundColor: FansivibeColors.primary,
            ),
            child: Text(
              _showAll ? 'Show top 4' : 'View all ($totalBackend)',
              style: const TextStyle(
                fontFamily: FansivibeTypography.textFamily,
                fontSize: 12.5,
                fontWeight: FontWeight.w600,
                decoration: TextDecoration.underline,
              ),
            ),
          ),
      ],
    );
  }

  Widget _buildProductGrid(
    List<ProductRecommendationItem> items,
    bool isGuest,
    _ForYouTier tier,
  ) {
    const gap = 12.0;
    final rows = <Widget>[];
    for (var i = 0; i < items.length; i += 2) {
      final first = items[i];
      final second = i + 1 < items.length ? items[i + 1] : null;
      if (i > 0) rows.add(const SizedBox(height: gap));
      rows.add(
        IntrinsicHeight(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Expanded(child: _buildProductCard(first, isGuest, tier)),
              const SizedBox(width: gap),
              Expanded(
                child: second != null
                    ? _buildProductCard(second, isGuest, tier)
                    : const SizedBox.shrink(),
              ),
            ],
          ),
        ),
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: rows,
    );
  }

  Widget _buildProductCard(
    ProductRecommendationItem item,
    bool isGuest,
    _ForYouTier tier,
  ) {
    final isSaved = _savedProductIds.contains(item.id);
    final imageUrl = item.imageUrls.isNotEmpty ? item.imageUrls.first : '';
    final reason = _honestReason(item, isGuest);
    final matchPct = _eligibleMatchPercentage(item, tier);
    final matchNote = _matchExplanation(item, tier);
    final isMatchExpanded = _expandedMatchProductIds.contains(item.id);
    final originalPrice = _realOriginalPrice(item);
    final discountPct = (originalPrice != null && item.price != null)
        ? (((originalPrice - item.price!) / originalPrice) * 100).round()
        : null;

    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(
          color: const Color(0xFF1D1D1B).withValues(alpha: 0.09),
        ),
        boxShadow: [
          BoxShadow(
            color: const Color(0xFF1D1D1B).withValues(alpha: 0.045),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => _openProductSheet(item),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            AspectRatio(
              aspectRatio: 4 / 4.2,
              child: Stack(
                fit: StackFit.expand,
                children: [
                  Container(
                    color: const Color(0xFFF5F1E8),
                    child: AtelierImage(
                      assetPath: imageUrl,
                      fit: BoxFit.cover,
                      alignment: Alignment.topCenter,
                    ),
                  ),
                  if (matchPct != null)
                    Positioned(
                      top: 8,
                      left: 8,
                      right: 48,
                      child: Align(
                        alignment: Alignment.topLeft,
                        child: Semantics(
                          button: matchNote != null,
                          label: '$matchPct% match',
                          child: InkWell(
                            onTap: matchNote == null
                                ? null
                                : () => setState(() {
                                    if (!_expandedMatchProductIds.remove(
                                      item.id,
                                    )) {
                                      _expandedMatchProductIds.add(item.id);
                                    }
                                  }),
                            borderRadius: BorderRadius.circular(999),
                            child: Container(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 8,
                                vertical: 4,
                              ),
                              decoration: BoxDecoration(
                                color: FansivibeColors.primary.withValues(
                                  alpha: 0.92,
                                ),
                                borderRadius: BorderRadius.circular(999),
                              ),
                              child: Text(
                                '$matchPct% match',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  fontFamily: FansivibeTypography.textFamily,
                                  fontSize: 10.5,
                                  fontWeight: FontWeight.w700,
                                  color: FansivibeColors.surface,
                                ),
                              ),
                            ),
                          ),
                        ),
                      ),
                    ),
                  if (item.isSyntheticFixture)
                    Positioned(
                      left: 8,
                      bottom: 8,
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 6,
                          vertical: 3,
                        ),
                        decoration: BoxDecoration(
                          color: Colors.black.withValues(alpha: 0.65),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: const Text(
                          'DEMO',
                          style: TextStyle(
                            fontSize: 9,
                            fontWeight: FontWeight.w700,
                            color: Colors.white,
                          ),
                        ),
                      ),
                    ),
                  Positioned(
                    top: 8,
                    right: 8,
                    child: Semantics(
                      button: true,
                      label: isSaved
                          ? 'Remove from wishlist: ${item.title}'
                          : 'Save to wishlist: ${item.title}',
                      child: Material(
                        color: isSaved
                            ? const Color(0xFFFFF9F8)
                            : Colors.white.withValues(alpha: 0.94),
                        shape: CircleBorder(
                          side: BorderSide(
                            color: isSaved
                                ? const Color(0xFFB43F3B).withValues(
                                    alpha: 0.25,
                                  )
                                : const Color(0xFF1D1D1B).withValues(
                                    alpha: 0.08,
                                  ),
                          ),
                        ),
                        child: InkWell(
                          onTap: () => _toggleSaveProduct(item),
                          customBorder: const CircleBorder(),
                          child: SizedBox(
                            width: 34,
                            height: 34,
                            child: Icon(
                              isSaved
                                  ? Icons.favorite_rounded
                                  : Icons.favorite_border_rounded,
                              size: 16,
                              color: isSaved
                                  ? const Color(0xFFB43F3B)
                                  : const Color(0xFF595852),
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
            Expanded(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(10, 10, 10, 11),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (item.brand != null && item.brand!.trim().isNotEmpty) ...[
                      Text(
                        item.brand!,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontFamily: FansivibeTypography.textFamily,
                          fontSize: 10.5,
                          fontWeight: FontWeight.w600,
                          letterSpacing: 0.4,
                          color: Color(0xFF6F6D65),
                        ),
                      ),
                      const SizedBox(height: 2),
                    ],
                    Text(
                      item.title,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontFamily: FansivibeTypography.textFamily,
                        fontSize: 13.5,
                        fontWeight: FontWeight.w600,
                        height: 1.25,
                        color: Color(0xFF1D1D1B),
                      ),
                    ),
                    if (reason != null && reason.trim().isNotEmpty) ...[
                      const SizedBox(height: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 5,
                        ),
                        decoration: BoxDecoration(
                          color: FansivibeColors.primaryContainer,
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Padding(
                              padding: EdgeInsets.only(top: 1),
                              child: Icon(
                                Icons.auto_awesome,
                                size: 11,
                                color: FansivibeColors.primary,
                              ),
                            ),
                            const SizedBox(width: 4),
                            Expanded(
                              child: Text(
                                reason,
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  fontFamily: FansivibeTypography.textFamily,
                                  fontSize: 11,
                                  height: 1.28,
                                  color: FansivibeColors.primary,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                    if (isMatchExpanded && matchNote != null) ...[
                      const SizedBox(height: 6),
                      Text(
                        matchNote,
                        style: const TextStyle(
                          fontFamily: FansivibeTypography.textFamily,
                          fontSize: 10.5,
                          height: 1.3,
                          color: Color(0xFF41423B),
                        ),
                      ),
                    ],
                    const Spacer(),
                    const SizedBox(height: 8),
                  if (item.price != null)
                    Wrap(
                      spacing: 5,
                      runSpacing: 2,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: [
                        Text(
                          _formatPrice(item.price!, item.currency),
                          style: const TextStyle(
                            fontFamily: FansivibeTypography.textFamily,
                            fontSize: 14,
                            fontWeight: FontWeight.w700,
                            color: Color(0xFF1D1D1B),
                          ),
                        ),
                        if (originalPrice != null)
                          Text(
                            _formatPrice(originalPrice, item.currency),
                            style: const TextStyle(
                              fontFamily: FansivibeTypography.textFamily,
                              fontSize: 11,
                              color: Color(0xFF6F6D65),
                              decoration: TextDecoration.lineThrough,
                            ),
                          ),
                        if (discountPct != null && discountPct > 0)
                          Text(
                            '$discountPct% off',
                            style: const TextStyle(
                              fontFamily: FansivibeTypography.textFamily,
                              fontSize: 10.5,
                              fontWeight: FontWeight.w700,
                              color: FansivibeColors.primary,
                            ),
                          ),
                      ],
                    )
                  else
                    const Text(
                      'Price unavailable',
                      style: TextStyle(
                        fontFamily: FansivibeTypography.textFamily,
                        fontSize: 12,
                        color: Color(0xFF6F6D65),
                      ),
                    ),
                  const SizedBox(height: 9),
                  SizedBox(
                    width: double.infinity,
                    height: 38,
                    child: FilledButton(
                      onPressed: () => _openProductSheet(item),
                      style: FilledButton.styleFrom(
                        backgroundColor: FansivibeColors.primary,
                        foregroundColor: FansivibeColors.surface,
                        padding: const EdgeInsets.symmetric(horizontal: 8),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(11),
                        ),
                        textStyle: const TextStyle(
                          fontFamily: FansivibeTypography.textFamily,
                          fontSize: 12.5,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      child: const Text(
                        'View Product',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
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
    );
  }

  Widget _buildWardrobeCard({
    required bool isGuest,
    required bool hasWardrobe,
    UserPersonalizationContextSummary? ctx,
  }) {
    final wardrobeLooks = hasWardrobe
        ? (_completeLooks?.looks
                  .where((CompleteLook l) => l.wardrobeItemCount > 0)
                  .toList() ??
              const <CompleteLook>[])
        : const <CompleteLook>[];

    final ownedCategories = ctx?.ownedCategories ?? const [];
    final String desc;
    final String ctaLabel;
    if (isGuest) {
      desc = 'Sign in to match products with clothes you already own.';
      ctaLabel = 'Sign in to unlock';
    } else if (hasWardrobe) {
      desc = 'Find products that pair with clothes you already own.';
      ctaLabel = 'Shop wardrobe matches';
    } else {
      desc =
          'Add clothes to your wardrobe to unlock outfit matches built around what you own.';
      ctaLabel = 'Add clothes to wardrobe';
    }

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(18, 20, 18, 18),
      decoration: BoxDecoration(
        color: FansivibeColors.primary,
        borderRadius: BorderRadius.circular(24),
        boxShadow: [
          BoxShadow(
            color: FansivibeColors.primary.withValues(alpha: 0.2),
            blurRadius: 24,
            offset: const Offset(0, 10),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'WARDROBE INTELLIGENCE',
            style: TextStyle(
              fontFamily: FansivibeTypography.textFamily,
              fontSize: 10,
              fontWeight: FontWeight.w700,
              letterSpacing: 1.4,
              color: FansivibeColors.primaryContainer,
            ),
          ),
          const SizedBox(height: 10),
          const Text(
            'Works with Your Wardrobe',
            style: TextStyle(
              fontFamily: FansivibeTypography.displayFamily,
              fontSize: 23,
              fontWeight: FontWeight.w700,
              height: 1.16,
              color: FansivibeColors.surface,
            ),
          ),
          const SizedBox(height: 7),
          Text(
            desc,
            style: TextStyle(
              fontFamily: FansivibeTypography.textFamily,
              fontSize: 13,
              height: 1.4,
              color: FansivibeColors.surface.withValues(alpha: 0.86),
            ),
          ),
          if (hasWardrobe && ownedCategories.isNotEmpty) ...[
            const SizedBox(height: 12),
            Wrap(
              spacing: 7,
              runSpacing: 7,
              children: [
                for (final cat in ownedCategories
                    .where((c) => c.trim().isNotEmpty)
                    .take(4))
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 11,
                      vertical: 6,
                    ),
                    decoration: BoxDecoration(
                      color: FansivibeColors.surface.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: FansivibeColors.surface.withValues(alpha: 0.2),
                      ),
                    ),
                    child: Text(
                      '${cat[0].toUpperCase()}${cat.substring(1)}',
                      style: const TextStyle(
                        fontFamily: FansivibeTypography.textFamily,
                        fontSize: 11.5,
                        fontWeight: FontWeight.w500,
                        color: FansivibeColors.surface,
                      ),
                    ),
                  ),
              ],
            ),
          ],
          if (hasWardrobe && wardrobeLooks.isNotEmpty) ...[
            const SizedBox(height: 10),
            Text(
              '${wardrobeLooks.length} wardrobe-matched ${wardrobeLooks.length == 1 ? 'look' : 'looks'} ready',
              style: const TextStyle(
                fontFamily: FansivibeTypography.textFamily,
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: FansivibeColors.primaryContainer,
              ),
            ),
          ],
          const SizedBox(height: 16),
          FilledButton.icon(
            onPressed: () => _handleWardrobeCta(isGuest, hasWardrobe),
            iconAlignment: IconAlignment.end,
            icon: const Icon(Icons.arrow_forward_rounded, size: 16),
            label: Text(ctaLabel),
            style: FilledButton.styleFrom(
              backgroundColor: FansivibeColors.surface,
              foregroundColor: FansivibeColors.primary,
              minimumSize: const Size(0, 44),
              padding: const EdgeInsets.symmetric(horizontal: 18),
              shape: const StadiumBorder(),
              textStyle: const TextStyle(
                fontFamily: FansivibeTypography.textFamily,
                fontSize: 13,
                fontWeight: FontWeight.w700,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildEmptyState() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 28),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(
          color: FansivibeColors.primary.withValues(alpha: 0.2),
        ),
      ),
      child: Column(
        children: [
          Container(
            width: 44,
            height: 44,
            decoration: const BoxDecoration(
              color: FansivibeColors.primaryContainer,
              shape: BoxShape.circle,
            ),
            child: const Icon(
              Icons.search_off_rounded,
              color: FansivibeColors.primary,
              size: 20,
            ),
          ),
          const SizedBox(height: 10),
          const Text(
            'No matching picks',
            style: TextStyle(
              fontFamily: FansivibeTypography.displayFamily,
              fontSize: 18,
              fontWeight: FontWeight.w600,
              color: Color(0xFF1D1D1B),
            ),
          ),
          const SizedBox(height: 6),
          const Text(
            'No recommendations match your current search and filters. Try broadening them to explore more.',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontFamily: FansivibeTypography.textFamily,
              fontSize: 12.5,
              color: Color(0xFF595852),
            ),
          ),
          const SizedBox(height: 14),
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

  Widget _buildErrorCard() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 28),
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
            size: 32,
            color: FansivibeColors.error,
          ),
          const SizedBox(height: 10),
          const Text(
            'Recommendations unavailable',
            style: TextStyle(
              fontFamily: FansivibeTypography.displayFamily,
              fontSize: 18,
              fontWeight: FontWeight.w600,
              color: Color(0xFF1D1D1B),
            ),
          ),
          const SizedBox(height: 6),
          const Text(
            'We could not load your recommendations right now. Please try again.',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontFamily: FansivibeTypography.textFamily,
              fontSize: 12.5,
              color: Color(0xFF595852),
            ),
          ),
          const SizedBox(height: 14),
          FansiButton.primary(
            label: 'Retry',
            icon: Icons.refresh_rounded,
            onPressed: _load,
          ),
        ],
      ),
    );
  }
}

class _PrototypeSheetFrame extends StatelessWidget {
  const _PrototypeSheetFrame({
    required this.title,
    required this.onClose,
    required this.child,
  });

  final String title;
  final VoidCallback onClose;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Container(
      constraints: BoxConstraints(
        maxHeight: MediaQuery.of(context).size.height * 0.85,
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
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Text(
                      title,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontFamily: FansivibeTypography.displayFamily,
                        fontSize: 20,
                        fontWeight: FontWeight.w700,
                        color: Color(0xFF1D1D1B),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton(
                    onPressed: onClose,
                    icon: const Icon(Icons.close_rounded, size: 20),
                    style: IconButton.styleFrom(
                      backgroundColor: Colors.white,
                      foregroundColor: const Color(0xFF1D1D1B),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              child,
            ],
          ),
        ),
      ),
    );
  }
}

class _SelectablePill extends StatelessWidget {
  const _SelectablePill({
    required this.label,
    required this.selected,
    required this.onTap,
    this.sageVariant = false,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;
  final bool sageVariant;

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
            color: selected
                ? FansivibeColors.primary
                : (sageVariant ? FansivibeColors.sand : Colors.white),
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
              fontFamily: FansivibeTypography.textFamily,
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
