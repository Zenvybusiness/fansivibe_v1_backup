import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/discover/data/discover_client.dart';
import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/presentation/widgets/existing_user_for_you_widgets.dart';
import 'package:fansivibe/features/discover/presentation/widgets/product_offer_comparison_sheet.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/utils/user_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

/// Presentation tier derived strictly from live auth state and real backend
/// personalization context — never a separate user-state database.
enum CompleteLooksUserTier { guest, sparse, partial, established }

/// Honest ownership/availability status for a piece inside a complete look.
enum LookPieceStatus { owned, suggested, unknown }

/// Dedicated **Discover → Complete Looks** production experience.
///
/// Reuses existing Fansivibe contracts only:
/// - `GET /v1/discovery/looks/complete` (coordinated outfit assembly)
/// - `GET /v1/discovery/for-you` (real `UserPersonalizationContextSummary` +
///   catalog alternatives for Change One Piece)
/// - [ProductOfferComparisonSheet] for canonical retailer offer handoff
/// - [AuthSession.authVersion] for account-switch isolation
/// - [LocalStorage.savedLookIds] for authenticated look saving
///
/// Strict data honesty invariants:
/// - Never shows a fabricated personal `XX% match` badge (`CompleteLook.compatibilityScore`
///   measures garment-to-garment harmony, not user-to-outfit compatibility).
/// - Never exposes wardrobe ownership, counts, or gaps to guests.
/// - Never fabricates prices, subtotals, retailer URLs, or style traits.
/// - Never persists session-only occasion selections as confirmed profile facts.
class AdaptiveCompleteLooksView extends StatefulWidget {
  const AdaptiveCompleteLooksView({
    required this.repository,
    this.wardrobeRepository,
    this.searchController,
    this.searchFocusNode,
    this.searchQuery = '',
    this.onSignInTap,
    this.onOpenWardrobe,
    this.onSavedCountChanged,
    this.isPrototypeDemo = false,
    super.key,
  });

  final DiscoverRepository repository;
  final WardrobeRepository? wardrobeRepository;
  final TextEditingController? searchController;
  final FocusNode? searchFocusNode;
  final String searchQuery;
  final VoidCallback? onSignInTap;
  final VoidCallback? onOpenWardrobe;
  final ValueChanged<int>? onSavedCountChanged;
  final bool isPrototypeDemo;

  /// Canonical slot display order matching the approved prototype.
  static const List<String> slotOrder = [
    'top',
    'bottom',
    'footwear',
    'outerwear',
    'accessories',
  ];

  /// Derives the adaptive tier strictly from live auth state and real signals.
  static CompleteLooksUserTier deriveTier({
    required bool isGuest,
    required UserPersonalizationContextSummary? context,
  }) {
    if (isGuest || context == null) return CompleteLooksUserTier.guest;
    var signalGroups = 0;
    if ((context.styleType != null && context.styleType!.trim().isNotEmpty) ||
        context.preferredAesthetics.isNotEmpty) {
      signalGroups++;
    }
    if (context.preferredColors.isNotEmpty) signalGroups++;
    if (context.preferredFits.isNotEmpty) signalGroups++;
    if (context.preferredOccasions.isNotEmpty) signalGroups++;
    if (context.preferredCategories.isNotEmpty) signalGroups++;
    if (context.maxPrice != null) signalGroups++;
    if (context.hasWardrobe) signalGroups++;

    if (signalGroups <= 1) return CompleteLooksUserTier.sparse;
    if (signalGroups >= 3 &&
        (context.hasWardrobe || context.displayTraits.length >= 3)) {
      return CompleteLooksUserTier.established;
    }
    return CompleteLooksUserTier.partial;
  }

  /// Resolves the honest status of a slot item.
  static LookPieceStatus pieceStatus({
    required LookSlotItem item,
    required bool isGuest,
  }) {
    final src = item.source.trim().toLowerCase();
    if (src == 'wardrobe' && !isGuest) return LookPieceStatus.owned;
    if (src == 'catalog') return LookPieceStatus.suggested;
    return LookPieceStatus.unknown;
  }

  /// Computes a catalog subtotal **only** when every catalog item in [slots]
  /// has a valid non-null finite non-negative price in a single currency.
  /// Returns `null` if any catalog item is missing a price or currencies mix.
  static ({double total, String currency})? computeCatalogSubtotal(
    Iterable<LookSlotItem> slots, {
    required bool isGuest,
  }) {
    double total = 0;
    String? currency;
    var hasCatalogItem = false;

    for (final item in slots) {
      if (pieceStatus(item: item, isGuest: isGuest) == LookPieceStatus.owned) {
        continue;
      }
      hasCatalogItem = true;
      final price = item.price;
      if (price == null || !price.isFinite || price < 0) return null;
      final itemCur = item.currency.trim().toUpperCase();
      if (itemCur.isEmpty) return null;
      if (currency == null) {
        currency = itemCur;
      } else if (currency != itemCur) {
        return null;
      }
      total += price;
    }

    if (!hasCatalogItem) return (total: 0, currency: currency ?? 'INR');
    return (total: total, currency: currency!);
  }

  /// Returns a human-friendly slot label.
  static String slotLabel(String slot) {
    switch (slot.trim().toLowerCase()) {
      case 'top':
        return 'Top';
      case 'bottom':
        return 'Bottom';
      case 'footwear':
        return 'Shoes';
      case 'outerwear':
        return 'Layer';
      case 'accessories':
        return 'Accessory';
      case 'one_piece':
        return 'One-piece';
      default:
        if (slot.isEmpty) return 'Piece';
        return '${slot[0].toUpperCase()}${slot.substring(1)}';
    }
  }

  /// Maps a backend slot name to canonical product category.
  static String canonicalCategoryForSlot(String slot) {
    switch (slot.trim().toLowerCase()) {
      case 'top':
        return 'tops';
      case 'bottom':
        return 'bottoms';
      case 'footwear':
        return 'footwear';
      case 'outerwear':
        return 'outerwear';
      case 'accessories':
        return 'accessories';
      default:
        return slot.trim().toLowerCase();
    }
  }

  /// Formats currency honestly.
  static String formatPrice(double? price, String currency) {
    if (price == null || !price.isFinite || price < 0) {
      return 'Price unavailable';
    }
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

  @override
  State<AdaptiveCompleteLooksView> createState() =>
      _AdaptiveCompleteLooksViewState();
}

enum _BudgetOption {
  under2500('Under ₹2,500', 2500),
  under5000('Under ₹5,000', 5000),
  under10000('Under ₹10,000', 10000);

  const _BudgetOption(this.label, this.maxBudget);
  final String label;
  final double maxBudget;
}

class _AdaptiveCompleteLooksViewState extends State<AdaptiveCompleteLooksView> {
  // Design tokens matching the approved prototype & Fansivibe Digital Atelier.
  static const Color _cream = Color(0xFFFAF8F3);
  static const Color _creamSoft = Color(0xFFF4F0E6);
  static const Color _paper = Color(0xFFFFFFFF);
  static const Color _forest = Color(0xFF204735);
  static const Color _sage = Color(0xFFE3E9D8);
  static const Color _sand = Color(0xFFF0E9D8);
  static const Color _ink = Color(0xFF1D1D1B);
  static const Color _inkMuted = Color(0xFF595852);
  static const Color _inkSubtle = Color(0xFF6D6B63);
  static const Color _border = Color(0x171D1D1B);

  static const List<String> _quickOccasions = [
    'Work',
    'Weekend',
    'Date',
    'Party',
    'Travel',
  ];

  static const List<String> _filterStyles = [
    'Minimal',
    'Classic',
    'Street',
    'Smart casual',
    'Relaxed',
  ];

  static const List<String> _sparseQuestionOptions = [
    'Work',
    'Weekend',
    'Date',
    'Party',
    'Travel',
    'Just browsing',
  ];

  late final TextEditingController _localSearchCtrl;
  late final FocusNode _localSearchFocus;
  bool _ownsSearchCtrl = false;
  bool _ownsSearchFocus = false;

  bool _loading = true;
  DiscoverFailure? _failure;
  CompleteLooksDiscoveryResponse? _looksResponse;
  UserPersonalizationContextSummary? _personalizationContext;
  List<ProductRecommendationItem> _catalogPool = const [];

  // Session-only filter & search state (never persisted to user profile).
  String? _selectedOccasion;
  String? _selectedStyle;
  _BudgetOption? _selectedBudget;
  String _searchText = '';
  String? _featuredLookId;

  // Per-look slot overrides for "Change One Piece": lookId -> (slot -> replacement).
  final Map<String, Map<String, LookSlotItem>> _slotOverrides = {};

  // Saved look IDs synced only when authenticated.
  Set<String> _savedLookIds = {};

  int _requestEpoch = 0;

  TextEditingController get _searchCtrl =>
      widget.searchController ?? _localSearchCtrl;

  FocusNode get _searchFocus => widget.searchFocusNode ?? _localSearchFocus;

  bool get _isGuest => isGuestUser || !AuthSession.isAuthenticated;

  CompleteLooksUserTier get _tier => AdaptiveCompleteLooksView.deriveTier(
    isGuest: _isGuest,
    context: _personalizationContext,
  );

  @override
  void initState() {
    super.initState();
    if (widget.searchController == null) {
      _localSearchCtrl = TextEditingController(text: widget.searchQuery);
      _ownsSearchCtrl = true;
    } else {
      _localSearchCtrl = TextEditingController();
    }
    if (widget.searchFocusNode == null) {
      _localSearchFocus = FocusNode();
      _ownsSearchFocus = true;
    } else {
      _localSearchFocus = FocusNode();
    }
    _searchText = widget.searchQuery;
    if (!_isGuest) {
      _savedLookIds = Set<String>.from(LocalStorage.savedLookIds);
    }
    AuthSession.authVersion.addListener(_handleAuthChanged);
    UserSession.profileVersion.addListener(_handleProfileChanged);
    _load();
  }

  @override
  void didUpdateWidget(AdaptiveCompleteLooksView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.searchQuery != widget.searchQuery &&
        widget.searchQuery != _searchText) {
      setState(() => _searchText = widget.searchQuery);
    }
    if (oldWidget.repository != widget.repository) {
      _load();
    }
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_handleAuthChanged);
    UserSession.profileVersion.removeListener(_handleProfileChanged);
    if (_ownsSearchCtrl) _localSearchCtrl.dispose();
    if (_ownsSearchFocus) _localSearchFocus.dispose();
    super.dispose();
  }

  void _handleAuthChanged() {
    if (!mounted) return;
    setState(() {
      _requestEpoch++;
      _loading = true;
      _failure = null;
      _looksResponse = null;
      _personalizationContext = null;
      _catalogPool = const [];
      _selectedOccasion = null;
      _selectedStyle = null;
      _selectedBudget = null;
      _searchText = '';
      _featuredLookId = null;
      _slotOverrides.clear();
      _savedLookIds = _isGuest ? {} : Set<String>.from(LocalStorage.savedLookIds);
    });
    _searchCtrl.clear();
    widget.onSavedCountChanged?.call(_savedLookIds.length);
    _load();
  }

  void _handleProfileChanged() {
    if (!mounted || _isGuest) return;
    setState(() {
      _requestEpoch++;
      _loading = true;
      _failure = null;
      _looksResponse = null;
      _personalizationContext = null;
      _catalogPool = const [];
    });
    _load();
  }

  Future<void> _load() async {
    final authEpoch = AuthSession.authVersion.value;
    final profileEpoch = UserSession.profileVersion.value;
    final reqEpoch = ++_requestEpoch;
    final guest = _isGuest;

    setState(() {
      _loading = true;
      _failure = null;
    });

    final looksFuture = widget.repository.getCompleteLooks(
      limit: 12,
      maxBudget: _selectedBudget?.maxBudget,
      targetOccasion: _occasionQueryValue(_selectedOccasion),
      targetAesthetic: _styleQueryValue(_selectedStyle),
      allowWardrobe: !guest,
      includeSynthetic: widget.isPrototypeDemo,
    );

    final contextFuture = widget.repository.getForYouRecommendations(
      page: 1,
      pageSize: 20,
      includeSynthetic: widget.isPrototypeDemo,
      isGuest: guest,
    );

    final looksResult = await looksFuture;
    final contextResult = await contextFuture;

    if (!mounted ||
        authEpoch != AuthSession.authVersion.value ||
        profileEpoch != UserSession.profileVersion.value ||
        reqEpoch != _requestEpoch) {
      return;
    }

    setState(() {
      _loading = false;
      if (looksResult.isSuccess && looksResult.response != null) {
        _looksResponse = looksResult.response;
        _failure = null;
      } else {
        _looksResponse = null;
        _failure = looksResult.failure;
      }

      if (contextResult.isSuccess && contextResult.response != null) {
        _personalizationContext = guest
            ? null
            : contextResult.response!.appliedContext;
        _catalogPool = contextResult.response!.items;
      } else {
        _personalizationContext = null;
        _catalogPool = const [];
      }
    });
  }

  String? _occasionQueryValue(String? label) {
    if (label == null || label == 'Just browsing') return null;
    switch (label.toLowerCase()) {
      case 'work':
        return 'business-casual';
      case 'weekend':
        return 'casual';
      case 'date':
        return 'date';
      case 'party':
        return 'party';
      case 'travel':
        return 'travel';
      default:
        return label.toLowerCase();
    }
  }

  String? _styleQueryValue(String? label) {
    if (label == null) return null;
    switch (label.toLowerCase()) {
      case 'minimal':
        return 'minimalist';
      case 'street':
        return 'streetwear';
      default:
        return label.toLowerCase();
    }
  }

  /// Resolves effective slots for a look after applying any user-selected
  /// Change One Piece override.
  Map<String, LookSlotItem> _effectiveSlots(CompleteLook look) {
    final overrides = _slotOverrides[look.lookId];
    if (overrides == null || overrides.isEmpty) return look.slots;
    return {...look.slots, ...overrides};
  }

  List<String> _orderedSlotNames(Map<String, LookSlotItem> slots) {
    final names = <String>[];
    for (final slot in AdaptiveCompleteLooksView.slotOrder) {
      if (slots.containsKey(slot)) names.add(slot);
    }
    for (final key in slots.keys) {
      if (!names.contains(key)) names.add(key);
    }
    return names;
  }

  bool _hasOverrides(String lookId) =>
      _slotOverrides[lookId]?.isNotEmpty ?? false;

  int _ownedCount(Map<String, LookSlotItem> slots) {
    if (_isGuest) return 0;
    return slots.values
        .where(
          (item) =>
              AdaptiveCompleteLooksView.pieceStatus(
                item: item,
                isGuest: _isGuest,
              ) ==
              LookPieceStatus.owned,
        )
        .length;
  }

  List<CompleteLook> _filteredAndRankedLooks() {
    final raw = _looksResponse?.looks ?? const <CompleteLook>[];
    final q = _searchText.trim().toLowerCase();

    final filtered = raw.where((look) {
      if (q.isEmpty) return true;
      final slots = _effectiveSlots(look);
      final haystack = StringBuffer()
        ..write(look.lookId.toLowerCase())
        ..write(' ')
        ..write(_looksResponse?.targetOccasion?.toLowerCase() ?? '')
        ..write(' ')
        ..write(_looksResponse?.targetAesthetic?.toLowerCase() ?? '')
        ..write(' ')
        ..write(look.explanation.summary.toLowerCase())
        ..write(' ')
        ..write(look.compatibilityReasons.join(' ').toLowerCase());
      for (final item in slots.values) {
        haystack
          ..write(' ')
          ..write(item.title.toLowerCase())
          ..write(' ')
          ..write(item.brand?.toLowerCase() ?? '')
          ..write(' ')
          ..write(item.category.toLowerCase())
          ..write(' ')
          ..write(item.color?.toLowerCase() ?? '')
          ..write(' ')
          ..write(item.material?.toLowerCase() ?? '')
          ..write(' ')
          ..write(item.fit?.toLowerCase() ?? '')
          ..write(' ')
          ..write(item.ffoConcepts.join(' ').toLowerCase());
      }
      return haystack.toString().contains(q);
    }).toList();

    // Established users prioritize looks incorporating real owned wardrobe pieces.
    if (_tier == CompleteLooksUserTier.established && !_isGuest) {
      filtered.sort((a, b) {
        final ownedDiff = _ownedCount(
          _effectiveSlots(b),
        ).compareTo(_ownedCount(_effectiveSlots(a)));
        if (ownedDiff != 0) return ownedDiff;
        return b.compatibilityScore.compareTo(a.compatibilityScore);
      });
    }

    return filtered;
  }

  CompleteLook? _resolveFeaturedLook(List<CompleteLook> looks) {
    if (looks.isEmpty) return null;
    if (_featuredLookId != null) {
      for (final look in looks) {
        if (look.lookId == _featuredLookId) return look;
      }
    }
    return looks.first;
  }

  int _activeFilterCount() {
    var count = 0;
    if (_selectedOccasion != null && _selectedOccasion != 'Just browsing') {
      count++;
    }
    if (_selectedStyle != null) count++;
    if (_selectedBudget != null) count++;
    return count;
  }

  /// Deterministic display label composed strictly from real backend fields
  /// because `CompleteLook` has no dedicated server-side title field.
  String _lookDisplayTitle(CompleteLook look) {
    final rawOcc = _looksResponse?.targetOccasion?.trim();
    final rawAes = _looksResponse?.targetAesthetic?.trim();
    final occ = (rawOcc != null && rawOcc.isNotEmpty)
        ? _titleCase(rawOcc.replaceAll('-', ' '))
        : (_selectedOccasion != null && _selectedOccasion != 'Just browsing'
              ? _selectedOccasion
              : null);
    final aes = (rawAes != null && rawAes.isNotEmpty)
        ? _titleCase(rawAes.replaceAll('-', ' '))
        : null;

    if (aes != null && occ != null) {
      return '$aes · $occ';
    }
    if (aes != null) {
      return '$aes Edit';
    }
    if (occ != null) {
      return '$occ Look';
    }
    final top = _effectiveSlots(look)['top'];
    if (top != null && top.color != null && top.color!.trim().isNotEmpty) {
      return '${_titleCase(top.color!)} Outfit';
    }
    return 'Coordinated Look';
  }

  String _titleCase(String input) {
    return input
        .trim()
        .split(RegExp(r'\s+'))
        .where((w) => w.isNotEmpty)
        .map((w) => '${w[0].toUpperCase()}${w.substring(1).toLowerCase()}')
        .join(' ');
  }

  void _promptSignIn(String action) {
    if (widget.onSignInTap != null) {
      widget.onSignInTap!();
      return;
    }
    promptGuestSignIn(context, action: action);
  }

  void _toggleSaveLook(CompleteLook look) {
    if (_isGuest) {
      _promptSignIn('Sign in to save complete looks to your account.');
      return;
    }
    final next = Set<String>.from(_savedLookIds);
    final nowSaved = !next.contains(look.lookId);
    if (nowSaved) {
      next.add(look.lookId);
    } else {
      next.remove(look.lookId);
    }
    LocalStorage.savedLookIds = next.toList();
    setState(() => _savedLookIds = next);
    widget.onSavedCountChanged?.call(next.length);
    widget.repository.recordEvents([
      DiscoveryEventItem(
        eventId: newDiscoveryEventId(),
        eventType: nowSaved ? 'save' : 'unsave',
        targetType: 'complete_look',
        targetId: look.lookId,
        surface: 'complete_looks',
        occurredAt: DateTime.now().toUtc().toIso8601String(),
      ),
    ]);
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          content: Text(
            nowSaved ? 'Saved to your looks' : 'Removed from saved looks',
          ),
          behavior: SnackBarBehavior.floating,
          duration: const Duration(seconds: 2),
        ),
      );
  }

  void _openWardrobe() {
    if (_isGuest) {
      _promptSignIn('Sign in to recreate looks with your wardrobe.');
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

  void _resetFilters() {
    _searchCtrl.clear();
    setState(() {
      _selectedOccasion = null;
      _selectedStyle = null;
      _selectedBudget = null;
      _searchText = '';
    });
    _load();
  }

  void _replaceSlot({
    required CompleteLook look,
    required String slot,
    required LookSlotItem replacement,
  }) {
    setState(() {
      final current = Map<String, LookSlotItem>.from(
        _slotOverrides[look.lookId] ?? const {},
      );
      final original = look.slots[slot];
      if (original != null && original.itemId == replacement.itemId) {
        current.remove(slot);
      } else {
        current[slot] = replacement;
      }
      if (current.isEmpty) {
        _slotOverrides.remove(look.lookId);
      } else {
        _slotOverrides[look.lookId] = current;
      }
    });
  }

  void _restoreOriginalLook(String lookId) {
    setState(() {
      _slotOverrides.remove(lookId);
    });
  }

  List<LookSlotItem> _alternativesForSlot({
    required CompleteLook look,
    required String slot,
    required LookSlotItem currentItem,
  }) {
    final targetCat = AdaptiveCompleteLooksView.canonicalCategoryForSlot(slot);
    final seenIds = <String>{currentItem.itemId};
    final alternatives = <LookSlotItem>[];

    void tryAdd(LookSlotItem candidate) {
      if (seenIds.contains(candidate.itemId)) return;
      if (_isGuest &&
          candidate.source.trim().toLowerCase() == 'wardrobe') {
        return;
      }
      seenIds.add(candidate.itemId);
      alternatives.add(candidate);
    }

    // 1. Real items from other loaded complete looks in the same slot/category.
    for (final other in _looksResponse?.looks ?? const <CompleteLook>[]) {
      final slotItem = other.slots[slot];
      if (slotItem != null) {
        tryAdd(slotItem);
      } else {
        for (final entry in other.slots.values) {
          if (entry.category.trim().toLowerCase() == targetCat) {
            tryAdd(entry);
          }
        }
      }
    }

    // 2. Real catalog recommendations matching the slot's category.
    for (final rec in _catalogPool) {
      if ((rec.category ?? '').trim().toLowerCase() == targetCat) {
        tryAdd(
          LookSlotItem(
            itemId: rec.id,
            source: 'catalog',
            title: rec.title,
            category: rec.category ?? targetCat,
            brand: rec.brand,
            color: rec.attributes['color']?.toString(),
            material: rec.attributes['material']?.toString(),
            fit: rec.attributes['fit']?.toString(),
            price: rec.price,
            currency: rec.currency,
            imageUrl: rec.imageUrls.isNotEmpty ? rec.imageUrls.first : null,
            isSynthetic: rec.isSynthetic,
            isFixture: rec.isFixture,
            ffoConcepts: rec.ffoConcepts,
          ),
        );
      }
    }

    return alternatives;
  }

  // ---------------------------------------------------------------------------
  // Sheets
  // ---------------------------------------------------------------------------

  void _openFilterSheet() {
    String? tempOccasion = _selectedOccasion;
    String? tempStyle = _selectedStyle;
    _BudgetOption? tempBudget = _selectedBudget;
    final canFilterBudget =
        (_looksResponse?.looks ?? const <CompleteLook>[]).any(
          (l) => l.totalCatalogPrice != null,
        ) ||
        _selectedBudget != null;

    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) => Container(
          decoration: const BoxDecoration(
            color: _cream,
            borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
          ),
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
          child: SafeArea(
            top: false,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Center(
                  child: Container(
                    width: 40,
                    height: 4,
                    decoration: BoxDecoration(
                      color: _border,
                      borderRadius: BorderRadius.circular(2),
                    ),
                  ),
                ),
                const SizedBox(height: 14),
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        'Filter looks',
                        style: FansivibeTypography.headlineMedium.copyWith(
                          color: _ink,
                          fontSize: 21,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                    IconButton(
                      icon: const Icon(Icons.close_rounded, color: _ink),
                      onPressed: () => Navigator.of(ctx).pop(),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                _sheetGroupLabel('Occasion'),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    for (final occ in _quickOccasions)
                      _ChoicePill(
                        label: occ,
                        selected: tempOccasion == occ,
                        onTap: () => setSheetState(
                          () => tempOccasion = tempOccasion == occ ? null : occ,
                        ),
                      ),
                  ],
                ),
                const SizedBox(height: 16),
                _sheetGroupLabel('Style'),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    for (final style in _filterStyles)
                      _ChoicePill(
                        label: style,
                        selected: tempStyle == style,
                        onTap: () => setSheetState(
                          () => tempStyle = tempStyle == style ? null : style,
                        ),
                      ),
                  ],
                ),
                if (canFilterBudget) ...[
                  const SizedBox(height: 16),
                  _sheetGroupLabel('Budget (complete catalog subtotal)'),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      for (final opt in _BudgetOption.values)
                        _ChoicePill(
                          label: opt.label,
                          selected: tempBudget == opt,
                          onTap: () => setSheetState(
                            () => tempBudget = tempBudget == opt ? null : opt,
                          ),
                        ),
                    ],
                  ),
                ],
                const SizedBox(height: 22),
                Row(
                  children: [
                    Expanded(
                      child: OutlinedButton(
                        onPressed: () {
                          setSheetState(() {
                            tempOccasion = null;
                            tempStyle = null;
                            tempBudget = null;
                          });
                        },
                        style: OutlinedButton.styleFrom(
                          foregroundColor: _ink,
                          side: const BorderSide(color: _border),
                          minimumSize: const Size.fromHeight(44),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(999),
                          ),
                        ),
                        child: const Text('Clear'),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      flex: 2,
                      child: FilledButton(
                        onPressed: () {
                          Navigator.of(ctx).pop();
                          setState(() {
                            _selectedOccasion = tempOccasion;
                            _selectedStyle = tempStyle;
                            _selectedBudget = tempBudget;
                          });
                          _load();
                        },
                        style: FilledButton.styleFrom(
                          backgroundColor: _forest,
                          foregroundColor: Colors.white,
                          minimumSize: const Size.fromHeight(44),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(999),
                          ),
                        ),
                        child: const Text('Show looks'),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  void _openChangeOnePieceSheet(CompleteLook look, String initialSlot) {
    final slots = _effectiveSlots(look);
    final slotNames = _orderedSlotNames(slots);
    var selectedSlot = slotNames.contains(initialSlot)
        ? initialSlot
        : (slotNames.isNotEmpty ? slotNames.first : initialSlot);

    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) {
          final activeSlots = _effectiveSlots(look);
          final current = activeSlots[selectedSlot];
          final alternatives = current == null
              ? const <LookSlotItem>[]
              : _alternativesForSlot(
                  look: look,
                  slot: selectedSlot,
                  currentItem: current,
                );
          final isModified = _slotOverrides[look.lookId]?.containsKey(selectedSlot) ?? false;

          return Container(
            constraints: BoxConstraints(
              maxHeight: MediaQuery.of(ctx).size.height * 0.82,
            ),
            decoration: const BoxDecoration(
              color: _cream,
              borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
            ),
            padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
            child: SafeArea(
              top: false,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Center(
                    child: Container(
                      width: 40,
                      height: 4,
                      decoration: BoxDecoration(
                        color: _border,
                        borderRadius: BorderRadius.circular(2),
                      ),
                    ),
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Change one piece',
                              style: FansivibeTypography.headlineMedium.copyWith(
                                color: _ink,
                                fontSize: 21,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                            const SizedBox(height: 2),
                            const Text(
                              'All other pieces stay exactly the same.',
                              style: TextStyle(fontSize: 12.5, color: _inkMuted),
                            ),
                          ],
                        ),
                      ),
                      IconButton(
                        icon: const Icon(Icons.close_rounded, color: _ink),
                        onPressed: () => Navigator.of(ctx).pop(),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: Row(
                      children: [
                        for (final slotName in slotNames)
                          Padding(
                            padding: const EdgeInsets.only(right: 8),
                            child: _ChoicePill(
                              label: AdaptiveCompleteLooksView.slotLabel(
                                slotName,
                              ),
                              selected: selectedSlot == slotName,
                              onTap: () => setSheetState(
                                () => selectedSlot = slotName,
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 14),
                  if (isModified && look.slots[selectedSlot] != null)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 10),
                      child: TextButton.icon(
                        onPressed: () {
                          _replaceSlot(
                            look: look,
                            slot: selectedSlot,
                            replacement: look.slots[selectedSlot]!,
                          );
                          setSheetState(() {});
                        },
                        icon: const Icon(Icons.restore_rounded, size: 18),
                        label: const Text('Restore original'),
                        style: TextButton.styleFrom(
                          foregroundColor: _forest,
                          padding: const EdgeInsets.symmetric(horizontal: 8),
                        ),
                      ),
                    ),
                  Flexible(
                    child: SingleChildScrollView(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          if (current != null) ...[
                            _sheetGroupLabel('Current piece'),
                            const SizedBox(height: 6),
                            _PieceRowTile(
                              slotName: selectedSlot,
                              item: current,
                              status: AdaptiveCompleteLooksView.pieceStatus(
                                item: current,
                                isGuest: _isGuest,
                              ),
                              trailing: const _StatusTag(
                                label: 'Selected',
                                bg: _sage,
                                fg: _forest,
                              ),
                            ),
                            const SizedBox(height: 14),
                          ],
                          _sheetGroupLabel('Alternatives'),
                          const SizedBox(height: 6),
                          if (alternatives.isEmpty)
                            Container(
                              width: double.infinity,
                              padding: const EdgeInsets.all(14),
                              decoration: BoxDecoration(
                                color: _paper,
                                borderRadius: BorderRadius.circular(14),
                                border: Border.all(color: _border),
                              ),
                              child: const Text(
                                'No alternative pieces available for this slot right now.',
                                style: TextStyle(
                                  fontSize: 13,
                                  color: _inkMuted,
                                ),
                              ),
                            )
                          else
                            for (final alt in alternatives)
                              Padding(
                                padding: const EdgeInsets.only(bottom: 8),
                                child: InkWell(
                                  onTap: () {
                                    _replaceSlot(
                                      look: look,
                                      slot: selectedSlot,
                                      replacement: alt,
                                    );
                                    Navigator.of(ctx).pop();
                                  },
                                  borderRadius: BorderRadius.circular(14),
                                  child: _PieceRowTile(
                                    slotName: selectedSlot,
                                    item: alt,
                                    status:
                                        AdaptiveCompleteLooksView.pieceStatus(
                                          item: alt,
                                          isGuest: _isGuest,
                                        ),
                                    trailing: const Text(
                                      'Use',
                                      style: TextStyle(
                                        fontSize: 12.5,
                                        fontWeight: FontWeight.w600,
                                        color: _forest,
                                      ),
                                    ),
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
        },
      ),
    );
  }

  void _openWardrobeSheet(CompleteLook look) {
    if (_isGuest) {
      _promptSignIn('Sign in to recreate looks with your wardrobe.');
      return;
    }

    final slots = _effectiveSlots(look);
    final ordered = _orderedSlotNames(slots);
    final owned = <MapEntry<String, LookSlotItem>>[];
    final missing = <MapEntry<String, LookSlotItem>>[];

    for (final slotName in ordered) {
      final item = slots[slotName]!;
      final status = AdaptiveCompleteLooksView.pieceStatus(
        item: item,
        isGuest: _isGuest,
      );
      if (status == LookPieceStatus.owned) {
        owned.add(MapEntry(slotName, item));
      } else {
        missing.add(MapEntry(slotName, item));
      }
    }

    final totalCount = ordered.length;
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => Container(
        constraints: BoxConstraints(
          maxHeight: MediaQuery.of(ctx).size.height * 0.82,
        ),
        decoration: const BoxDecoration(
          color: _cream,
          borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        ),
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
        child: SafeArea(
          top: false,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 40,
                  height: 4,
                  decoration: BoxDecoration(
                    color: _border,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: Text(
                      'Recreate with my wardrobe',
                      style: FansivibeTypography.headlineMedium.copyWith(
                        color: _ink,
                        fontSize: 21,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.close_rounded, color: _ink),
                    onPressed: () => Navigator.of(ctx).pop(),
                  ),
                ],
              ),
              const SizedBox(height: 4),
              Text(
                owned.isNotEmpty
                    ? 'You already own ${owned.length} of $totalCount pieces.'
                    : 'No pieces from this look are matched in your wardrobe yet.',
                style: const TextStyle(
                  fontSize: 13.5,
                  fontWeight: FontWeight.w600,
                  color: _forest,
                ),
              ),
              const SizedBox(height: 14),
              Flexible(
                child: SingleChildScrollView(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      if (owned.isNotEmpty) ...[
                        _sheetGroupLabel('You already own'),
                        const SizedBox(height: 6),
                        for (final entry in owned)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 8),
                            child: _PieceRowTile(
                              slotName: entry.key,
                              item: entry.value,
                              status: LookPieceStatus.owned,
                            ),
                          ),
                        const SizedBox(height: 10),
                      ],
                      if (missing.isNotEmpty) ...[
                        _sheetGroupLabel('Missing pieces'),
                        const SizedBox(height: 6),
                        for (final entry in missing)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 8),
                            child: _PieceRowTile(
                              slotName: entry.key,
                              item: entry.value,
                              status: LookPieceStatus.suggested,
                            ),
                          ),
                      ],
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 14),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: () {
                        Navigator.of(ctx).pop();
                        _openWardrobe();
                      },
                      style: OutlinedButton.styleFrom(
                        foregroundColor: _ink,
                        side: const BorderSide(color: _border),
                        minimumSize: const Size.fromHeight(44),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(999),
                        ),
                      ),
                      child: const Text('Use my wardrobe'),
                    ),
                  ),
                  if (missing.isNotEmpty) ...[
                    const SizedBox(width: 10),
                    Expanded(
                      child: FilledButton(
                        onPressed: () {
                          Navigator.of(ctx).pop();
                          _openShopLookSheet(look);
                        },
                        style: FilledButton.styleFrom(
                          backgroundColor: _forest,
                          foregroundColor: Colors.white,
                          minimumSize: const Size.fromHeight(44),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(999),
                          ),
                        ),
                        child: const Text('Find the missing piece'),
                      ),
                    ),
                  ],
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _openShopLookSheet(CompleteLook look) {
    final slots = _effectiveSlots(look);
    final ordered = _orderedSlotNames(slots);
    final subtotal = AdaptiveCompleteLooksView.computeCatalogSubtotal(
      slots.values,
      isGuest: _isGuest,
    );

    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => Container(
        constraints: BoxConstraints(
          maxHeight: MediaQuery.of(ctx).size.height * 0.85,
        ),
        decoration: const BoxDecoration(
          color: _cream,
          borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        ),
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
        child: SafeArea(
          top: false,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 40,
                  height: 4,
                  decoration: BoxDecoration(
                    color: _border,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Shop the look',
                          style: FansivibeTypography.headlineMedium.copyWith(
                            color: _ink,
                            fontSize: 21,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        const SizedBox(height: 2),
                        const Text(
                          'Compare real retailer offers piece by piece.',
                          style: TextStyle(fontSize: 12.5, color: _inkMuted),
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.close_rounded, color: _ink),
                    onPressed: () => Navigator.of(ctx).pop(),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Flexible(
                child: SingleChildScrollView(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      for (final slotName in ordered)
                        _buildShopPieceRow(
                          ctx,
                          slotName: slotName,
                          item: slots[slotName]!,
                        ),
                      const SizedBox(height: 8),
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.all(14),
                        decoration: BoxDecoration(
                          color: _sand,
                          borderRadius: BorderRadius.circular(14),
                        ),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            const Text(
                              'Estimated subtotal',
                              style: TextStyle(
                                fontSize: 13,
                                fontWeight: FontWeight.w600,
                                color: _ink,
                              ),
                            ),
                            Text(
                              subtotal != null
                                  ? AdaptiveCompleteLooksView.formatPrice(
                                      subtotal.total,
                                      subtotal.currency,
                                    )
                                  : 'Price unavailable',
                              style: const TextStyle(
                                fontSize: 14,
                                fontWeight: FontWeight.w700,
                                color: _ink,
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
      ),
    );
  }

  Widget _buildShopPieceRow(
    BuildContext sheetCtx, {
    required String slotName,
    required LookSlotItem item,
  }) {
    final status = AdaptiveCompleteLooksView.pieceStatus(
      item: item,
      isGuest: _isGuest,
    );
    final isOwned = status == LookPieceStatus.owned;

    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: _PieceRowTile(
        slotName: slotName,
        item: item,
        status: status,
        trailing: isOwned
            ? const _StatusTag(label: 'Owned', bg: _sage, fg: _forest)
            : TextButton(
                onPressed: () {
                  Navigator.of(sheetCtx).pop();
                  _openOfferSheetForSlotItem(item);
                },
                style: TextButton.styleFrom(
                  foregroundColor: _forest,
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 6,
                  ),
                  minimumSize: Size.zero,
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                ),
                child: const Text(
                  'View offers',
                  style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600),
                ),
              ),
      ),
    );
  }

  void _openOfferSheetForSlotItem(LookSlotItem item) {
    final product = ForYouProductItem(
      id: item.itemId,
      brand: item.brand ?? '',
      title: item.title,
      price: AdaptiveCompleteLooksView.formatPrice(item.price, item.currency),
      imageAsset: item.imageUrl ?? '',
      category: item.category,
      isSyntheticFixture: item.isSynthetic || item.isFixture,
      rawPrice: item.price,
      currency: item.currency,
    );
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (_) => ProductOfferComparisonSheet(
        product: product,
        repository: widget.repository,
      ),
    );
  }

  void _openLookDetailSheet(CompleteLook look) {
    final slots = _effectiveSlots(look);
    final ordered = _orderedSlotNames(slots);

    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => Container(
        constraints: BoxConstraints(
          maxHeight: MediaQuery.of(ctx).size.height * 0.88,
        ),
        decoration: const BoxDecoration(
          color: _cream,
          borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        ),
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
        child: SafeArea(
          top: false,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 40,
                  height: 4,
                  decoration: BoxDecoration(
                    color: _border,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: Text(
                      _lookDisplayTitle(look),
                      style: FansivibeTypography.headlineMedium.copyWith(
                        color: _ink,
                        fontSize: 21,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.close_rounded, color: _ink),
                    onPressed: () => Navigator.of(ctx).pop(),
                  ),
                ],
              ),
              Flexible(
                child: SingleChildScrollView(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      _LookCollage(slots: slots, orderedNames: ordered, height: 220),
                      const SizedBox(height: 14),
                      if (look.explanation.summary.isNotEmpty) ...[
                        Text(
                          look.explanation.summary,
                          style: const TextStyle(
                            fontSize: 13.5,
                            color: _inkMuted,
                            height: 1.45,
                          ),
                        ),
                        const SizedBox(height: 14),
                      ],
                      _buildWhyItWorksCard(look),
                      const SizedBox(height: 14),
                      _sheetGroupLabel('Inside this look'),
                      const SizedBox(height: 8),
                      for (final slotName in ordered)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 8),
                          child: _PieceRowTile(
                            slotName: slotName,
                            item: slots[slotName]!,
                            status: AdaptiveCompleteLooksView.pieceStatus(
                              item: slots[slotName]!,
                              isGuest: _isGuest,
                            ),
                            trailing: TextButton(
                              onPressed: () {
                                Navigator.of(ctx).pop();
                                _openChangeOnePieceSheet(look, slotName);
                              },
                              style: TextButton.styleFrom(
                                foregroundColor: _forest,
                                minimumSize: Size.zero,
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 8,
                                  vertical: 4,
                                ),
                                tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                              ),
                              child: const Text(
                                'Change',
                                style: TextStyle(
                                  fontSize: 12.5,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: () {
                        Navigator.of(ctx).pop();
                        _openWardrobeSheet(look);
                      },
                      style: OutlinedButton.styleFrom(
                        foregroundColor: _ink,
                        side: const BorderSide(color: _border),
                        minimumSize: const Size.fromHeight(44),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(999),
                        ),
                      ),
                      child: const Text('Recreate'),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: FilledButton(
                      onPressed: () {
                        Navigator.of(ctx).pop();
                        _openShopLookSheet(look);
                      },
                      style: FilledButton.styleFrom(
                        backgroundColor: _forest,
                        foregroundColor: Colors.white,
                        minimumSize: const Size.fromHeight(44),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(999),
                        ),
                      ),
                      child: const Text('Shop pieces'),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  // ---------------------------------------------------------------------------
  // Build helpers
  // ---------------------------------------------------------------------------

  Widget _sheetGroupLabel(String label) {
    return Text(
      label,
      style: const TextStyle(
        fontSize: 12,
        fontWeight: FontWeight.w600,
        color: _inkMuted,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final looks = _filteredAndRankedLooks();
    final featured = _resolveFeaturedLook(looks);
    final moreLooks = featured == null
        ? const <CompleteLook>[]
        : looks.where((l) => l.lookId != featured.lookId).toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _buildAdaptiveIntro(),
        const SizedBox(height: 12),
        _buildSearchBar(),
        const SizedBox(height: 12),
        _buildOccasionRail(),
        if (_tier == CompleteLooksUserTier.sparse) ...[
          const SizedBox(height: 14),
          _buildSparseContextQuestion(),
        ],
        if (_activeFilterCount() > 0 || _searchText.trim().isNotEmpty) ...[
          const SizedBox(height: 10),
          _buildActiveFilterMeta(looks.length),
        ],
        const SizedBox(height: 18),
        if (_loading)
          _buildLoadingState()
        else if (_failure != null)
          _buildErrorState()
        else if (featured == null)
          _buildEmptyState()
        else ...[
          _buildFeaturedHero(featured),
          const SizedBox(height: 18),
          _buildWhyItWorksCard(featured),
          const SizedBox(height: 18),
          _buildInsideThisLookSection(featured),
          const SizedBox(height: 18),
          if (!_isGuest) ...[
            _buildWardrobeCoverageCard(featured),
            const SizedBox(height: 18),
          ],
          _buildChangeOnePieceCard(featured),
          if (moreLooks.isNotEmpty) ...[
            const SizedBox(height: 24),
            _buildMoreLooksSection(moreLooks),
          ],
        ],
      ],
    );
  }

  Widget _buildAdaptiveIntro() {
    final tier = _tier;
    final String heading;
    final String subtitle;

    switch (tier) {
      case CompleteLooksUserTier.guest:
        heading = 'Start with a look you love';
        subtitle = 'Explore complete outfits and adjust them piece by piece.';
      case CompleteLooksUserTier.sparse:
        heading = 'Starting with what you like';
        subtitle = 'Outfits shaped by the preferences you have shared so far.';
      case CompleteLooksUserTier.partial:
        heading = 'Looks built around your style';
        subtitle =
            'Coordinated outfits guided by your preferences and wardrobe.';
      case CompleteLooksUserTier.established:
        heading = 'Your Complete Look Edit';
        subtitle =
            'Outfits prioritized around your style and owned wardrobe pieces.';
    }

    final realTraits = _isGuest
        ? const <String>[]
        : (_personalizationContext?.displayTraits ?? const <String>[])
              .where((t) => t.trim().isNotEmpty)
              .take(4)
              .toList();

    final filterCount = _activeFilterCount();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    heading,
                    style: FansivibeTypography.headlineMedium.copyWith(
                      fontSize: 22,
                      fontWeight: FontWeight.w600,
                      color: _ink,
                      height: 1.2,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    subtitle,
                    style: const TextStyle(
                      fontSize: 13.5,
                      color: _inkMuted,
                      height: 1.38,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 10),
            Semantics(
              button: true,
              label: 'Filter complete looks',
              child: InkWell(
                onTap: _openFilterSheet,
                borderRadius: BorderRadius.circular(999),
                child: Container(
                  constraints: const BoxConstraints(minHeight: 38),
                  padding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 8,
                  ),
                  decoration: BoxDecoration(
                    color: _paper,
                    borderRadius: BorderRadius.circular(999),
                    border: Border.all(
                      color: filterCount > 0 ? _forest : _border,
                    ),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(
                        Icons.tune_rounded,
                        size: 15,
                        color: _ink,
                      ),
                      const SizedBox(width: 6),
                      const Text(
                        'Filters',
                        style: TextStyle(
                          fontSize: 12.5,
                          fontWeight: FontWeight.w600,
                          color: _ink,
                        ),
                      ),
                      if (filterCount > 0) ...[
                        const SizedBox(width: 6),
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 6,
                            vertical: 1,
                          ),
                          decoration: BoxDecoration(
                            color: _forest,
                            borderRadius: BorderRadius.circular(999),
                          ),
                          child: Text(
                            '$filterCount',
                            style: const TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.w700,
                              color: Colors.white,
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
        if (realTraits.isNotEmpty) ...[
          const SizedBox(height: 10),
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: [
              for (final trait in realTraits)
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 4,
                  ),
                  decoration: BoxDecoration(
                    color: _sand,
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    trait,
                    style: const TextStyle(
                      fontSize: 11.5,
                      fontWeight: FontWeight.w500,
                      color: _ink,
                    ),
                  ),
                ),
            ],
          ),
        ],
      ],
    );
  }

  Widget _buildSearchBar() {
    return Container(
      decoration: BoxDecoration(
        color: _paper,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: _border),
      ),
      child: TextField(
        controller: _searchCtrl,
        focusNode: _searchFocus,
        onChanged: (value) => setState(() => _searchText = value),
        textInputAction: TextInputAction.search,
        style: const TextStyle(fontSize: 13.5, color: _ink),
        decoration: InputDecoration(
          hintText: 'Search complete looks',
          hintStyle: const TextStyle(fontSize: 13.5, color: _inkSubtle),
          prefixIcon: const Icon(
            Icons.search_rounded,
            size: 19,
            color: _inkMuted,
          ),
          suffixIcon: _searchText.isNotEmpty
              ? IconButton(
                  icon: const Icon(Icons.close_rounded, size: 18),
                  color: _inkMuted,
                  onPressed: () {
                    _searchCtrl.clear();
                    setState(() => _searchText = '');
                  },
                )
              : null,
          border: InputBorder.none,
          contentPadding: const EdgeInsets.symmetric(
            horizontal: 12,
            vertical: 12,
          ),
        ),
      ),
    );
  }

  Widget _buildOccasionRail() {
    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: Row(
        children: [
          for (final occ in _quickOccasions)
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: _ChoicePill(
                label: occ,
                selected: _selectedOccasion == occ,
                onTap: () {
                  setState(() {
                    _selectedOccasion = _selectedOccasion == occ ? null : occ;
                  });
                  _load();
                },
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildSparseContextQuestion() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: _creamSoft,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: _border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'What are you dressing for?',
            style: TextStyle(
              fontSize: 13.5,
              fontWeight: FontWeight.w600,
              color: _ink,
            ),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final option in _sparseQuestionOptions)
                _ChoicePill(
                  label: option,
                  selected: _selectedOccasion == option,
                  onTap: () {
                    setState(() {
                      _selectedOccasion = _selectedOccasion == option
                          ? null
                          : option;
                    });
                    _load();
                  },
                ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildActiveFilterMeta(int resultCount) {
    return Row(
      children: [
        Expanded(
          child: Text(
            '$resultCount ${resultCount == 1 ? 'look' : 'looks'} shown',
            style: const TextStyle(fontSize: 12, color: _inkMuted),
          ),
        ),
        TextButton(
          onPressed: _resetFilters,
          style: TextButton.styleFrom(
            foregroundColor: _forest,
            minimumSize: Size.zero,
            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
            tapTargetSize: MaterialTapTargetSize.shrinkWrap,
          ),
          child: const Text(
            'Reset',
            style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600),
          ),
        ),
      ],
    );
  }

  Widget _buildFeaturedHero(CompleteLook look) {
    final slots = _effectiveSlots(look);
    final ordered = _orderedSlotNames(slots);
    final isSaved = !_isGuest && _savedLookIds.contains(look.lookId);
    final ownedCount = _ownedCount(slots);
    final isModified = _hasOverrides(look.lookId);
    final subtotal = AdaptiveCompleteLooksView.computeCatalogSubtotal(
      slots.values,
      isGuest: _isGuest,
    );

    final tags = <String>[
      if (_looksResponse?.targetOccasion != null &&
          _looksResponse!.targetOccasion!.trim().isNotEmpty)
        _titleCase(_looksResponse!.targetOccasion!.replaceAll('-', ' ')),
      if (_looksResponse?.targetAesthetic != null &&
          _looksResponse!.targetAesthetic!.trim().isNotEmpty)
        _titleCase(_looksResponse!.targetAesthetic!),
      if (!_isGuest && ownedCount > 0)
        '$ownedCount of ${ordered.length} owned',
      if (isModified) 'Customized',
    ];

    return Container(
      decoration: BoxDecoration(
        color: _paper,
        borderRadius: BorderRadius.circular(22),
        border: Border.all(color: _border),
        boxShadow: const [
          BoxShadow(
            color: Color(0x0D1D1D1B),
            blurRadius: 18,
            offset: Offset(0, 8),
          ),
        ],
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Stack(
            children: [
              _LookCollage(slots: slots, orderedNames: ordered, height: 240),
              if (look.containsSyntheticFixtures)
                Positioned(
                  top: 12,
                  left: 12,
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 4,
                    ),
                    decoration: BoxDecoration(
                      color: const Color(0xE6FFFFFF),
                      borderRadius: BorderRadius.circular(999),
                    ),
                    child: const Text(
                      'Fixture preview',
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                        color: _inkMuted,
                      ),
                    ),
                  ),
                ),
              Positioned(
                top: 10,
                right: 10,
                child: Semantics(
                  button: true,
                  label: isSaved ? 'Remove saved look' : 'Save look',
                  child: InkWell(
                    onTap: () => _toggleSaveLook(look),
                    borderRadius: BorderRadius.circular(999),
                    child: Container(
                      width: 38,
                      height: 38,
                      decoration: BoxDecoration(
                        color: const Color(0xEBFFFFFF),
                        shape: BoxShape.circle,
                        border: Border.all(color: _border),
                      ),
                      child: Icon(
                        isSaved
                            ? Icons.bookmark_rounded
                            : Icons.bookmark_border_rounded,
                        size: 19,
                        color: isSaved ? _forest : _ink,
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 16, 16, 16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (tags.isNotEmpty) ...[
                  Wrap(
                    spacing: 6,
                    runSpacing: 6,
                    children: [
                      for (final tag in tags)
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 9,
                            vertical: 3,
                          ),
                          decoration: BoxDecoration(
                            color: tag.contains('owned') ? _sage : _sand,
                            borderRadius: BorderRadius.circular(999),
                          ),
                          child: Text(
                            tag,
                            style: TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.w600,
                              color: tag.contains('owned') ? _forest : _ink,
                            ),
                          ),
                        ),
                    ],
                  ),
                  const SizedBox(height: 10),
                ],
                Text(
                  _lookDisplayTitle(look),
                  style: FansivibeTypography.headlineMedium.copyWith(
                    fontSize: 22,
                    fontWeight: FontWeight.w600,
                    color: _ink,
                  ),
                ),
                const SizedBox(height: 3),
                Text(
                  subtotal != null
                      ? AdaptiveCompleteLooksView.formatPrice(
                          subtotal.total,
                          subtotal.currency,
                        )
                      : 'Price unavailable',
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: _inkMuted,
                  ),
                ),
                if (look.explanation.summary.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Text(
                    look.explanation.summary,
                    style: const TextStyle(
                      fontSize: 13.5,
                      color: _inkMuted,
                      height: 1.4,
                    ),
                    maxLines: 3,
                    overflow: TextOverflow.ellipsis,
                  ),
                ],
                const SizedBox(height: 14),
                Row(
                  children: [
                    Expanded(
                      child: FilledButton(
                        onPressed: () => _openLookDetailSheet(look),
                        style: FilledButton.styleFrom(
                          backgroundColor: _forest,
                          foregroundColor: Colors.white,
                          minimumSize: const Size.fromHeight(42),
                          padding: const EdgeInsets.symmetric(horizontal: 10),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(999),
                          ),
                        ),
                        child: const Text(
                          'Explore look',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: OutlinedButton(
                        onPressed: () => _openShopLookSheet(look),
                        style: OutlinedButton.styleFrom(
                          foregroundColor: _ink,
                          side: const BorderSide(color: _border),
                          minimumSize: const Size.fromHeight(42),
                          padding: const EdgeInsets.symmetric(horizontal: 10),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(999),
                          ),
                        ),
                        child: const Text(
                          'Shop pieces',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                SizedBox(
                  width: double.infinity,
                  child: TextButton.icon(
                    onPressed: () => _openWardrobeSheet(look),
                    icon: const Icon(Icons.checkroom_outlined, size: 17),
                    label: const Text('Recreate with My Wardrobe'),
                    style: TextButton.styleFrom(
                      foregroundColor: _forest,
                      minimumSize: const Size.fromHeight(40),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(999),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildWhyItWorksCard(CompleteLook look) {
    final bd = look.compatibilityBreakdown;
    final isModified = _hasOverrides(look.lookId);
    final reasons = <({String title, String detail})>[];

    if (isModified) {
      final changed = _slotOverrides[look.lookId]!.keys
          .map(AdaptiveCompleteLooksView.slotLabel)
          .join(', ');
      reasons.add((
        title: 'Customized combination',
        detail:
            'You replaced the $changed while keeping the rest of this look intact.',
      ));
    }

    if (bd.colorHarmony > 0) {
      reasons.add((
        title: 'Color harmony',
        detail:
            'Balanced tones keep the pieces cohesive across the outfit.',
      ));
    }
    if (bd.silhouetteFormality > 0) {
      reasons.add((
        title: 'Silhouette and formality',
        detail:
            'Proportions and dress level stay consistent from top to shoes.',
      ));
    }
    if (bd.materialConsistency > 0) {
      reasons.add((
        title: 'Material consistency',
        detail:
            'Fabric weights and textures pair cleanly for the same setting.',
      ));
    }
    if (bd.styleConceptMatch > 0) {
      reasons.add((
        title: 'Style coherence',
        detail: 'Pieces share overlapping aesthetic direction.',
      ));
    }

    final extraEvidence = look.explanation.positiveEvidence
        .where((e) => e.trim().isNotEmpty)
        .take(2)
        .toList();

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: _paper,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: _border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Why this look works',
            style: FansivibeTypography.titleLarge.copyWith(
              fontSize: 16.5,
              fontWeight: FontWeight.w600,
              color: _ink,
            ),
          ),
          const SizedBox(height: 10),
          if (reasons.isEmpty && extraEvidence.isEmpty)
            const Text(
              'Pieces are assembled by category compatibility.',
              style: TextStyle(fontSize: 13, color: _inkMuted),
            )
          else ...[
            for (final r in reasons.take(3))
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Container(
                      margin: const EdgeInsets.only(top: 4),
                      width: 7,
                      height: 7,
                      decoration: const BoxDecoration(
                        color: _forest,
                        shape: BoxShape.circle,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            r.title,
                            style: const TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w600,
                              color: _ink,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            r.detail,
                            style: const TextStyle(
                              fontSize: 12.5,
                              color: _inkMuted,
                              height: 1.35,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            for (final line in extraEvidence)
              Padding(
                padding: const EdgeInsets.only(bottom: 6),
                child: Text(
                  line,
                  style: const TextStyle(fontSize: 12.5, color: _inkMuted),
                ),
              ),
          ],
        ],
      ),
    );
  }

  Widget _buildInsideThisLookSection(CompleteLook look) {
    final slots = _effectiveSlots(look);
    final ordered = _orderedSlotNames(slots);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Inside this look',
          style: FansivibeTypography.titleLarge.copyWith(
            fontSize: 16.5,
            fontWeight: FontWeight.w600,
            color: _ink,
          ),
        ),
        const SizedBox(height: 10),
        for (final slotName in ordered)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: _PieceRowTile(
              slotName: slotName,
              item: slots[slotName]!,
              status: AdaptiveCompleteLooksView.pieceStatus(
                item: slots[slotName]!,
                isGuest: _isGuest,
              ),
              trailing: TextButton(
                onPressed: () => _openChangeOnePieceSheet(look, slotName),
                style: TextButton.styleFrom(
                  foregroundColor: _forest,
                  minimumSize: Size.zero,
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 4,
                  ),
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                ),
                child: const Text(
                  'Swap',
                  style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600),
                ),
              ),
            ),
          ),
      ],
    );
  }

  Widget _buildWardrobeCoverageCard(CompleteLook look) {
    final slots = _effectiveSlots(look);
    final ordered = _orderedSlotNames(slots);
    final owned = <LookSlotItem>[];
    final suggested = <LookSlotItem>[];

    for (final slotName in ordered) {
      final item = slots[slotName]!;
      if (AdaptiveCompleteLooksView.pieceStatus(
            item: item,
            isGuest: _isGuest,
          ) ==
          LookPieceStatus.owned) {
        owned.add(item);
      } else {
        suggested.add(item);
      }
    }

    final hasAnyWardrobe =
        owned.isNotEmpty || (_personalizationContext?.hasWardrobe ?? false);

    if (!hasAnyWardrobe) {
      return Container(
        width: double.infinity,
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: _creamSoft,
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: _border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Wardrobe coverage',
              style: TextStyle(
                fontSize: 14.5,
                fontWeight: FontWeight.w600,
                color: _ink,
              ),
            ),
            const SizedBox(height: 6),
            const Text(
              'Add clothes to your wardrobe to see which parts of a look you already own.',
              style: TextStyle(fontSize: 13, color: _inkMuted, height: 1.4),
            ),
            const SizedBox(height: 10),
            OutlinedButton(
              onPressed: _openWardrobe,
              style: OutlinedButton.styleFrom(
                foregroundColor: _forest,
                side: const BorderSide(color: _forest),
                minimumSize: const Size(0, 38),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(999),
                ),
              ),
              child: const Text('Add clothes to wardrobe'),
            ),
          ],
        ),
      );
    }

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: _paper,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: _border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'You already own ${owned.length} of ${ordered.length} pieces',
            style: FansivibeTypography.titleLarge.copyWith(
              fontSize: 16.5,
              fontWeight: FontWeight.w600,
              color: _forest,
            ),
          ),
          const SizedBox(height: 12),
          if (owned.isNotEmpty) ...[
            const Text(
              'You already own',
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: _inkMuted,
              ),
            ),
            const SizedBox(height: 4),
            for (final item in owned)
              Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Text(
                  '• ${item.title}',
                  style: const TextStyle(fontSize: 13, color: _ink),
                ),
              ),
            const SizedBox(height: 10),
          ],
          if (suggested.isNotEmpty) ...[
            const Text(
              'Suggested',
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: _inkMuted,
              ),
            ),
            const SizedBox(height: 4),
            for (final item in suggested)
              Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Text(
                  '• ${item.title}',
                  style: const TextStyle(fontSize: 13, color: _inkMuted),
                ),
              ),
          ],
        ],
      ),
    );
  }

  Widget _buildChangeOnePieceCard(CompleteLook look) {
    final slots = _effectiveSlots(look);
    final ordered = _orderedSlotNames(slots);
    final isModified = _hasOverrides(look.lookId);

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: _creamSoft,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: _border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Expanded(
                child: Text(
                  'Change one piece',
                  style: TextStyle(
                    fontSize: 14.5,
                    fontWeight: FontWeight.w600,
                    color: _ink,
                  ),
                ),
              ),
              if (isModified)
                TextButton(
                  onPressed: () => _restoreOriginalLook(look.lookId),
                  style: TextButton.styleFrom(
                    foregroundColor: _forest,
                    minimumSize: Size.zero,
                    padding: const EdgeInsets.symmetric(
                      horizontal: 6,
                      vertical: 2,
                    ),
                    tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                  ),
                  child: const Text(
                    'Restore original',
                    style: TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 4),
          const Text(
            'Swap a single slot while keeping the rest of the outfit intact.',
            style: TextStyle(fontSize: 12.5, color: _inkMuted),
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final slotName in ordered)
                _ChoicePill(
                  label: AdaptiveCompleteLooksView.slotLabel(slotName),
                  selected:
                      _slotOverrides[look.lookId]?.containsKey(slotName) ??
                      false,
                  onTap: () => _openChangeOnePieceSheet(look, slotName),
                ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildMoreLooksSection(List<CompleteLook> moreLooks) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'More complete looks',
          style: FansivibeTypography.titleLarge.copyWith(
            fontSize: 16.5,
            fontWeight: FontWeight.w600,
            color: _ink,
          ),
        ),
        const SizedBox(height: 10),
        for (final look in moreLooks)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: _buildCompactLookCard(look),
          ),
      ],
    );
  }

  Widget _buildCompactLookCard(CompleteLook look) {
    final slots = _effectiveSlots(look);
    final ordered = _orderedSlotNames(slots);
    final ownedCount = _ownedCount(slots);
    final subtotal = AdaptiveCompleteLooksView.computeCatalogSubtotal(
      slots.values,
      isGuest: _isGuest,
    );

    return InkWell(
      onTap: () => setState(() => _featuredLookId = look.lookId),
      borderRadius: BorderRadius.circular(18),
      child: Container(
        decoration: BoxDecoration(
          color: _paper,
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: _border),
        ),
        padding: const EdgeInsets.all(12),
        child: Row(
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(12),
              child: SizedBox(
                width: 84,
                height: 92,
                child: _LookCollage(
                  slots: slots,
                  orderedNames: ordered,
                  height: 92,
                ),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    _lookDisplayTitle(look),
                    style: const TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w600,
                      color: _ink,
                    ),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                  const SizedBox(height: 3),
                  Text(
                    '${ordered.length} pieces${!_isGuest && ownedCount > 0 ? ' · $ownedCount owned' : ''}',
                    style: const TextStyle(fontSize: 12, color: _inkMuted),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    subtotal != null
                        ? AdaptiveCompleteLooksView.formatPrice(
                            subtotal.total,
                            subtotal.currency,
                          )
                        : 'Price unavailable',
                    style: const TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w600,
                      color: _forest,
                    ),
                  ),
                ],
              ),
            ),
            const Icon(Icons.chevron_right_rounded, color: _inkMuted),
          ],
        ),
      ),
    );
  }

  Widget _buildLoadingState() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(vertical: 48, horizontal: 20),
      decoration: BoxDecoration(
        color: _paper,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: _border),
      ),
      child: const Column(
        children: [
          SizedBox(
            width: 26,
            height: 26,
            child: CircularProgressIndicator(
              strokeWidth: 2.2,
              valueColor: AlwaysStoppedAnimation<Color>(_forest),
            ),
          ),
          SizedBox(height: 12),
          Text(
            'Assembling complete looks...',
            style: TextStyle(fontSize: 13.5, color: _inkMuted),
          ),
        ],
      ),
    );
  }

  Widget _buildErrorState() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: _paper,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: _border),
      ),
      child: Column(
        children: [
          const Icon(Icons.cloud_off_rounded, size: 32, color: _inkMuted),
          const SizedBox(height: 10),
          const Text(
            'Unable to load complete looks right now.',
            style: TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w600,
              color: _ink,
            ),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 12),
          FilledButton(
            onPressed: _load,
            style: FilledButton.styleFrom(
              backgroundColor: _forest,
              foregroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(999),
              ),
            ),
            child: const Text('Try again'),
          ),
        ],
      ),
    );
  }

  Widget _buildEmptyState() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(22),
      decoration: BoxDecoration(
        color: _paper,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: _border),
      ),
      child: Column(
        children: [
          const Text(
            'No looks match that edit',
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w600,
              color: _ink,
            ),
          ),
          const SizedBox(height: 6),
          const Text(
            'Try clearing a filter or searching for another style or piece.',
            style: TextStyle(fontSize: 13, color: _inkMuted),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 14),
          FilledButton(
            onPressed: _resetFilters,
            style: FilledButton.styleFrom(
              backgroundColor: _forest,
              foregroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(999),
              ),
            ),
            child: const Text('Show all looks'),
          ),
        ],
      ),
    );
  }
}

class _ChoicePill extends StatelessWidget {
  const _ChoicePill({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(999),
      child: Container(
        constraints: const BoxConstraints(minHeight: 34),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
        decoration: BoxDecoration(
          color: selected ? const Color(0xFF204735) : const Color(0xFFFFFFFF),
          borderRadius: BorderRadius.circular(999),
          border: Border.all(
            color: selected
                ? const Color(0xFF204735)
                : const Color(0x171D1D1B),
          ),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: 12.5,
            fontWeight: FontWeight.w600,
            color: selected ? Colors.white : const Color(0xFF1D1D1B),
          ),
        ),
      ),
    );
  }
}

class _StatusTag extends StatelessWidget {
  const _StatusTag({required this.label, required this.bg, required this.fg});

  final String label;
  final Color bg;
  final Color fg;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w600, color: fg),
      ),
    );
  }
}

class _PieceRowTile extends StatelessWidget {
  const _PieceRowTile({
    required this.slotName,
    required this.item,
    required this.status,
    this.trailing,
  });

  final String slotName;
  final LookSlotItem item;
  final LookPieceStatus status;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    final badge = switch (status) {
      LookPieceStatus.owned => (
        label: 'Owned',
        bg: const Color(0xFFE3E9D8),
        fg: const Color(0xFF204735),
      ),
      LookPieceStatus.suggested => (
        label: 'Suggested',
        bg: const Color(0xFFF0E9D8),
        fg: const Color(0xFF595852),
      ),
      LookPieceStatus.unknown => (
        label: 'Unknown',
        bg: const Color(0xFFECEAE4),
        fg: const Color(0xFF6D6B63),
      ),
    };

    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0x171D1D1B)),
      ),
      child: Row(
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(10),
            child: SizedBox(
              width: 48,
              height: 54,
              child: _PieceImage(imageUrl: item.imageUrl, slotName: slotName),
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Wrap(
                  spacing: 6,
                  runSpacing: 4,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Text(
                      AdaptiveCompleteLooksView.slotLabel(slotName),
                      style: const TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                        color: Color(0xFF6D6B63),
                      ),
                    ),
                    _StatusTag(label: badge.label, bg: badge.bg, fg: badge.fg),
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  item.title,
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: Color(0xFF1D1D1B),
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
                const SizedBox(height: 2),
                Text(
                  [
                    if (item.brand != null && item.brand!.trim().isNotEmpty)
                      item.brand!,
                    if (status != LookPieceStatus.owned)
                      AdaptiveCompleteLooksView.formatPrice(
                        item.price,
                        item.currency,
                      ),
                  ].join(' · '),
                  style: const TextStyle(
                    fontSize: 11.5,
                    color: Color(0xFF595852),
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ],
            ),
          ),
          if (trailing != null) ...[
            const SizedBox(width: 6),
            trailing!,
          ],
        ],
      ),
    );
  }
}

class _LookCollage extends StatelessWidget {
  const _LookCollage({
    required this.slots,
    required this.orderedNames,
    required this.height,
  });

  final Map<String, LookSlotItem> slots;
  final List<String> orderedNames;
  final double height;

  @override
  Widget build(BuildContext context) {
    final displaySlots = orderedNames.take(4).toList();
    if (displaySlots.isEmpty) {
      return Container(
        height: height,
        color: const Color(0xFFF0E9D8),
        alignment: Alignment.center,
        child: const Icon(
          Icons.checkroom_outlined,
          size: 36,
          color: Color(0xFF595852),
        ),
      );
    }
    if (displaySlots.length == 1) {
      final name = displaySlots.first;
      return SizedBox(
        height: height,
        width: double.infinity,
        child: _PieceImage(imageUrl: slots[name]!.imageUrl, slotName: name),
      );
    }

    final first = displaySlots.first;
    final rest = displaySlots.sublist(1);
    return SizedBox(
      height: height,
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(
            flex: 3,
            child: _PieceImage(
              imageUrl: slots[first]!.imageUrl,
              slotName: first,
            ),
          ),
          const SizedBox(width: 2),
          Expanded(
            flex: 2,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                for (var i = 0; i < rest.length; i++) ...[
                  if (i > 0) const SizedBox(height: 2),
                  Expanded(
                    child: _PieceImage(
                      imageUrl: slots[rest[i]]!.imageUrl,
                      slotName: rest[i],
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

class _PieceImage extends StatelessWidget {
  const _PieceImage({required this.imageUrl, required this.slotName});

  final String? imageUrl;
  final String slotName;

  @override
  Widget build(BuildContext context) {
    final url = imageUrl?.trim() ?? '';
    Widget content;
    if (url.isNotEmpty &&
        (url.startsWith('http://') || url.startsWith('https://'))) {
      content = Image.network(
        url,
        fit: BoxFit.cover,
        frameBuilder: (_, child, frame, wasSync) =>
            (wasSync || frame != null) ? child : _placeholder(),
        errorBuilder: (_, __, ___) => _placeholder(),
      );
    } else if (url.startsWith('assets/')) {
      content = Image.asset(
        url,
        fit: BoxFit.cover,
        frameBuilder: (_, child, frame, wasSync) =>
            (wasSync || frame != null) ? child : _placeholder(),
        errorBuilder: (_, __, ___) => _placeholder(),
      );
    } else {
      content = _placeholder();
    }
    return ColoredBox(color: const Color(0xFFF0E9D8), child: content);
  }

  Widget _placeholder() {
    final icon = switch (slotName.trim().toLowerCase()) {
      'top' => Icons.checkroom_outlined,
      'bottom' => Icons.straighten_outlined,
      'footwear' => Icons.directions_walk_outlined,
      'outerwear' => Icons.layers_outlined,
      'accessories' => Icons.watch_outlined,
      _ => Icons.style_outlined,
    };
    return Container(
      color: const Color(0xFFF0E9D8),
      alignment: Alignment.center,
      child: Icon(icon, size: 22, color: const Color(0xFF595852)),
    );
  }
}
