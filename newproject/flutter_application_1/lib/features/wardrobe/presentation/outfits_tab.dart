import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/features/profile/presentation/widgets/saved_look_mosaic_image.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansi_error_view.dart';
import 'package:fansivibe/shared/components/fansi_hero_card.dart';
import 'package:fansivibe/shared/components/fansi_image_well.dart';
import 'package:fansivibe/shared/components/fansi_loading_view.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/user_session.dart';

class OutfitsTab extends StatefulWidget {
  const OutfitsTab({
    required this.onCreateOutfit,
    required this.onAddClothes,
    required this.hasGarments,
    required this.refreshNotifier,
    this.repository,
    super.key,
  });

  final VoidCallback onCreateOutfit;
  final VoidCallback onAddClothes;
  final bool hasGarments;
  final ValueNotifier<int> refreshNotifier;
  final SavedLooksRepository? repository;

  @override
  State<OutfitsTab> createState() => _OutfitsTabState();
}

class _OutfitsTabState extends State<OutfitsTab> {
  late SavedLooksRepository _repository;
  final TextEditingController _searchController = TextEditingController();
  List<SavedLookItem> _looks = const [];
  bool _loading = true;
  String? _error;
  String _query = '';
  String? _occasion;
  String? _availability;
  String? _wearFilter;
  String _sort = 'recentlySaved';

  @override
  void initState() {
    super.initState();
    _repository = widget.repository ?? SavedLooksRepositoryImpl();
    UserSession.savedLooksVersion.addListener(_onChanged);
    AuthSession.authVersion.addListener(_onAuthChanged);
    widget.refreshNotifier.addListener(_onChanged);
    _load();
  }

  @override
  void dispose() {
    UserSession.savedLooksVersion.removeListener(_onChanged);
    AuthSession.authVersion.removeListener(_onAuthChanged);
    widget.refreshNotifier.removeListener(_onChanged);
    _searchController.dispose();
    super.dispose();
  }

  void _onChanged() {
    if (mounted) _load();
  }

  void _onAuthChanged() {
    if (!mounted) return;
    setState(() {
      _looks = const [];
      _query = '';
      _occasion = null;
      _availability = null;
      _wearFilter = null;
      _sort = 'recentlySaved';
      _searchController.clear();
    });
    _load();
  }

  Future<void> _load() async {
    if (isGuestUser || !AuthSession.isAuthenticated) {
      if (!mounted) return;
      setState(() {
        _looks = const [];
        _loading = false;
        _error = null;
      });
      return;
    }
    final account = AuthSession.authVersion.value;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      const pageSize = 50;
      const maxPages = 100;
      final all = <SavedLookItem>[];
      final seen = <String>{};
      for (var page = 1; page <= maxPages; page++) {
        final result = await _repository.listSavedLooks(
          page: page,
          pageSize: pageSize,
        );
        if (!mounted || account != AuthSession.authVersion.value) return;
        if (result == null) {
          setState(() {
            _loading = false;
            _error = 'Could not load your saved outfits.';
          });
          return;
        }
        for (final item in result.items) {
          if (item.id.isNotEmpty && seen.add(item.id)) all.add(item);
        }
        if (result.items.isEmpty ||
            result.items.length < pageSize ||
            all.length >= result.total) {
          break;
        }
      }
      if (!mounted || account != AuthSession.authVersion.value) return;
      final looks = all.where(_isOutfitLook).toList();
      final occasions = _occasionValues(looks).toSet();
      setState(() {
        _looks = looks;
        if (_occasion != null && !occasions.contains(_occasion)) {
          _occasion = null;
        }
        _loading = false;
      });
    } catch (_) {
      if (!mounted || account != AuthSession.authVersion.value) return;
      setState(() {
        _loading = false;
        _error = 'Could not load your saved outfits.';
      });
    }
  }

  bool _isOutfitLook(SavedLookItem look) =>
      look.sourceContext == 'outfit' || look.sourceContext == 'daily';

  String? _occasionOf(SavedLookItem look) {
    final raw = look.snapshot['selectedOccasion'] ??
        look.snapshot['occasion'] ??
        look.snapshot['occasionMatch'];
    if (raw is! String) return null;
    final trimmed = raw.trim();
    return trimmed.isEmpty ? null : trimmed;
  }

  Iterable<String> _occasionValues(List<SavedLookItem> looks) sync* {
    for (final look in looks) {
      final occasion = _occasionOf(look);
      if (occasion != null) yield occasion;
    }
  }

  bool _isFullyAvailable(SavedLookItem look) {
    final items = look.items;
    return items != null &&
        items.isNotEmpty &&
        items.every((garment) => !garment.isArchived);
  }

  bool _hasUnavailable(SavedLookItem look) =>
      look.items?.any((garment) => garment.isArchived) ?? false;

  bool _isUpdateable(SavedLookItem look) {
    final items = look.items;
    return items != null &&
        items.isNotEmpty &&
        items.any((garment) => garment.isArchived);
  }

  bool _matchesOccasion(SavedLookItem look) =>
      _occasion == null || _occasionOf(look) == _occasion;

  /// Ready-to-wear rediscovery: fully available looks only. Worn looks with a
  /// real timestamp come first, oldest last-worn first; then recorded wear
  /// without a timestamp; then no recorded wear. Ties use saved date, then id.
  /// If nothing is ready, one unavailable look is offered for updating instead.
  SavedLookItem? _rediscoveryCandidate() {
    final ready = _looks
        .where(_isFullyAvailable)
        .where(_matchesOccasion)
        .toList();
    if (ready.isNotEmpty) {
      ready.sort(_compareReadyRediscovery);
      return ready.first;
    }
    final updateable = _looks
        .where(_isUpdateable)
        .where(_matchesOccasion)
        .toList();
    if (updateable.isEmpty) return null;
    updateable.sort((a, b) {
      final saved = b.createdAt.compareTo(a.createdAt);
      return saved != 0 ? saved : a.id.compareTo(b.id);
    });
    return updateable.first;
  }

  int _compareReadyRediscovery(SavedLookItem a, SavedLookItem b) {
    int rank(SavedLookItem look) {
      if (_lastWornAt(look) != null) return 0;
      return _hasRecordedWear(look) ? 1 : 2;
    }

    final rankCompare = rank(a).compareTo(rank(b));
    if (rankCompare != 0) return rankCompare;
    final lastA = _lastWornAt(a);
    final lastB = _lastWornAt(b);
    if (lastA != null && lastB != null) {
      final worn = lastA.compareTo(lastB);
      if (worn != 0) return worn;
    }
    final saved = a.createdAt.compareTo(b.createdAt);
    return saved != 0 ? saved : a.id.compareTo(b.id);
  }

  bool _hasHydration() => _looks.any((look) => look.items?.isNotEmpty ?? false);
  bool _hasWearStats() => _looks.any((look) => look.wear != null);
  bool _hasRecordedWear(SavedLookItem look) =>
      look.wear?.hasRecordedWear ?? false;
  DateTime? _lastWornAt(SavedLookItem look) => look.wear?.lastWornAt;

  List<SavedLookItem> get _visibleLooks {
    final query = _query.trim().toLowerCase();
    final visible = _looks.where((look) {
      if (_occasion != null && _occasionOf(look) != _occasion) return false;
      if (_availability == 'available' && !_isFullyAvailable(look)) return false;
      if (_availability == 'unavailable' && !_hasUnavailable(look)) {
        return false;
      }
      if (_wearFilter == 'worn' && !_hasRecordedWear(look)) return false;
      if (_wearFilter == 'unworn' && _hasRecordedWear(look)) return false;
      if (query.isEmpty) return true;
      if (look.title.toLowerCase().contains(query)) return true;
      return (look.items ?? const <HydratedGarmentItem>[]).any((garment) =>
          garment.name.toLowerCase().contains(query) ||
          garment.category.toLowerCase().contains(query) ||
          garment.color.toLowerCase().contains(query) ||
          (garment.material?.toLowerCase().contains(query) ?? false));
    }).toList();
    visible.sort((a, b) {
      switch (_sort) {
        case 'oldestSaved':
          return a.createdAt.compareTo(b.createdAt);
        case 'recentlyWorn':
          final lastA = _lastWornAt(a);
          final lastB = _lastWornAt(b);
          if (lastA == null && lastB == null) {
            return b.createdAt.compareTo(a.createdAt);
          }
          if (lastA == null) return 1;
          if (lastB == null) return -1;
          return lastB.compareTo(lastA);
        case 'mostWorn':
          final countCompare = (b.wear?.wearCount ?? 0)
              .compareTo(a.wear?.wearCount ?? 0);
          return countCompare != 0
              ? countCompare
              : b.createdAt.compareTo(a.createdAt);
        case 'leastRecentlyWorn':
          final lastA = _lastWornAt(a);
          final lastB = _lastWornAt(b);
          if (lastA == null && lastB == null) {
            return b.createdAt.compareTo(a.createdAt);
          }
          if (lastA == null) return 1;
          if (lastB == null) return -1;
          return lastA.compareTo(lastB);
        default:
          return b.createdAt.compareTo(a.createdAt);
      }
    });
    return visible;
  }

  String _formatDate(DateTime value) {
    const months = [
      'Jan',
      'Feb',
      'Mar',
      'Apr',
      'May',
      'Jun',
      'Jul',
      'Aug',
      'Sep',
      'Oct',
      'Nov',
      'Dec',
    ];
    final local = value.toLocal();
    return '${local.day} ${months[local.month - 1]} ${local.year}';
  }

  String _availabilityLabel(SavedLookItem look) {
    final items = look.items;
    if (items == null || items.isEmpty) return 'Availability unknown';
    final unavailable = items.where((g) => g.isArchived).length;
    if (unavailable == 0) return 'All available';
    return '$unavailable unavailable';
  }

  void _clearFilters() {
    setState(() {
      _query = '';
      _occasion = null;
      _availability = null;
      _wearFilter = null;
      _searchController.clear();
    });
  }

  void _openDetails(BuildContext context, SavedLookItem look) {
    context.pushNamed(RouteNames.savedLookDetails, extra: look);
  }

  Widget _header() => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text('My lookbook', style: FansivibeTypography.displayLarge),
      const SizedBox(height: FansivibeSpacing.xs),
      Text(
        'Your style, already put together.',
        style: FansivibeTypography.bodyLargeWithFamily.copyWith(
          color: FansivibeColors.secondary,
        ),
      ),
      const SizedBox(height: FansivibeSpacing.md),
      FansiButton.secondary(
        label: 'Create outfit',
        icon: Icons.add_rounded,
        expanded: false,
        onPressed: widget.onCreateOutfit,
      ),
    ],
  );

  Widget _statTile(String label, int value) => Expanded(
    child: FansivibeCard(
      variant: CardVariant.low,
      padding: const EdgeInsets.symmetric(
        horizontal: FansivibeSpacing.sm,
        vertical: FansivibeSpacing.md,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            '$value',
            style: FansivibeTypography.titleLargeWithFamily.copyWith(
              color: FansivibeColors.primary,
            ),
          ),
          const SizedBox(height: FansivibeSpacing.xs),
          Text(
            label,
            style: FansivibeTypography.labelSmallWithFamily.copyWith(
              color: FansivibeColors.secondary,
            ),
          ),
        ],
      ),
    ),
  );

  Widget _stats() {
    final recorded = _looks.where(_hasRecordedWear).length;
    final noRecorded = _looks.length - recorded;
    final missingStats = _looks.any((look) => look.wear == null);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            _statTile('Saved looks', _looks.length),
            const SizedBox(width: FansivibeSpacing.sm),
            _statTile('Looks with recorded wear', recorded),
            const SizedBox(width: FansivibeSpacing.sm),
            _statTile('Looks with no recorded wear', noRecorded),
          ],
        ),
        if (missingStats)
          Padding(
            padding: const EdgeInsets.only(top: FansivibeSpacing.sm),
            child: Text(
              'Wear history is shown only when available.',
              style: FansivibeTypography.labelSmallWithFamily.copyWith(
                color: FansivibeColors.secondary,
              ),
            ),
          ),
      ],
    );
  }

  Widget _chip(String label, bool selected, VoidCallback onTap) => FilterChip(
    label: Text(label),
    selected: selected,
    showCheckmark: false,
    onSelected: (_) => onTap(),
  );

  Widget _controls(List<String> occasions) {
    final hasHydration = _hasHydration();
    final hasWearStats = _hasWearStats();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        TextField(
          controller: _searchController,
          onChanged: (value) => setState(() => _query = value),
          textInputAction: TextInputAction.search,
          decoration: const InputDecoration(
            hintText: 'Search your lookbook',
            prefixIcon: Icon(Icons.search_rounded),
            isDense: true,
          ),
        ),
        if (occasions.isNotEmpty) ...[
          const SizedBox(height: FansivibeSpacing.sm),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.xs,
            children: [
              _chip('All occasions', _occasion == null, () {
                setState(() => _occasion = null);
              }),
              for (final occasion in occasions)
                _chip(occasion, _occasion == occasion, () {
                  setState(() => _occasion = occasion);
                }),
            ],
          ),
        ],
        if (hasHydration) ...[
          const SizedBox(height: FansivibeSpacing.sm),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.xs,
            children: [
              _chip('Any availability', _availability == null, () {
                setState(() => _availability = null);
              }),
              _chip('Fully available', _availability == 'available', () {
                setState(() => _availability = 'available');
              }),
              _chip('Has unavailable', _availability == 'unavailable', () {
                setState(() => _availability = 'unavailable');
              }),
            ],
          ),
        ],
        if (hasWearStats) ...[
          const SizedBox(height: FansivibeSpacing.sm),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.xs,
            children: [
              _chip('Any wear', _wearFilter == null, () {
                setState(() => _wearFilter = null);
              }),
              _chip('Recorded wear', _wearFilter == 'worn', () {
                setState(() => _wearFilter = 'worn');
              }),
              _chip('No recorded wear', _wearFilter == 'unworn', () {
                setState(() => _wearFilter = 'unworn');
              }),
            ],
          ),
        ],
        const SizedBox(height: FansivibeSpacing.sm),
        Text(
          'Sort',
          style: FansivibeTypography.labelMediumWithFamily.copyWith(
            color: FansivibeColors.secondary,
          ),
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        Wrap(
          spacing: FansivibeSpacing.sm,
          runSpacing: FansivibeSpacing.xs,
          children: [
            _chip('Recently saved', _sort == 'recentlySaved', () {
              setState(() => _sort = 'recentlySaved');
            }),
            _chip('Oldest saved', _sort == 'oldestSaved', () {
              setState(() => _sort = 'oldestSaved');
            }),
            if (hasWearStats) ...[
              _chip('Recently worn', _sort == 'recentlyWorn', () {
                setState(() => _sort = 'recentlyWorn');
              }),
              _chip('Most worn', _sort == 'mostWorn', () {
                setState(() => _sort = 'mostWorn');
              }),
              _chip('Least recently worn', _sort == 'leastRecentlyWorn', () {
                setState(() => _sort = 'leastRecentlyWorn');
              }),
            ],
          ],
        ),
      ],
    );
  }

  Widget _lookCard(BuildContext context, SavedLookItem look) {
    final items = look.items ?? const <HydratedGarmentItem>[];
    final wearLabel =
        look.wear == null ? null : (look.wear!.summaryLabel ?? 'No wear recorded');
    final subtitle = 'Saved ${_formatDate(look.createdAt)} · ${items.length} '
        '${items.length == 1 ? 'piece' : 'pieces'}';
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        FansiHeroCard(
          eyebrow: 'From your lookbook.',
          image: SavedLookMosaicImage(
            items: items,
            fallbackIcon: Icons.checkroom_outlined,
            fallbackColor: FansivibeColors.primary,
          ),
          title: look.title.isNotEmpty ? look.title : 'Saved outfit',
          subtitle: subtitle,
          tags: [
            if (_occasionOf(look) case final String occasion) occasion,
            _availabilityLabel(look),
          ],
          onTap: () => _openDetails(context, look),
        ),
        _wearLine(wearLabel),
      ],
    );
  }

  Widget _wearLine(String? label) {
    if (label == null) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: FansivibeSpacing.xs),
      child: Text(
        label,
        maxLines: 2,
        overflow: TextOverflow.ellipsis,
        style: FansivibeTypography.labelSmallWithFamily.copyWith(
          color: FansivibeColors.secondary,
        ),
      ),
    );
  }

  Widget _rediscovery(BuildContext context, SavedLookItem look) {
    final updateOnly = !_isFullyAvailable(look);
    final worn = _hasRecordedWear(look);
    final lastWorn = _lastWornAt(look);
    final wearLabel =
        look.wear == null ? null : (look.wear!.summaryLabel ?? 'No wear recorded');
    final message = updateOnly
        ? 'Update this look.'
        : worn
        ? 'Wear it again.'
        : 'Revisit a saved look.';
    final eyebrow = updateOnly
        ? 'Unavailable pieces.'
        : lastWorn != null
        ? 'Last worn ${_formatDate(lastWorn)}.'
        : 'Saved outfit.';
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'From your lookbook.',
          style: FansivibeTypography.labelMediumWithFamily.copyWith(
            color: FansivibeColors.primary,
            letterSpacing: 0.8,
          ),
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        Text(
          message,
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            color: FansivibeColors.secondary,
          ),
        ),
        const SizedBox(height: FansivibeSpacing.sm),
        FansiHeroCard(
          eyebrow: eyebrow,
          image: SavedLookMosaicImage(
            items: look.items ?? const <HydratedGarmentItem>[],
            fallbackIcon: Icons.checkroom_outlined,
            fallbackColor: FansivibeColors.primary,
          ),
          title: look.title.isNotEmpty ? look.title : 'Saved outfit',
          subtitle: 'Saved ${_formatDate(look.createdAt)}',
          tags: [
            if (_occasionOf(look) case final String occasion) occasion,
            _availabilityLabel(look),
          ],
          onTap: () => _openDetails(context, look),
        ),
        _wearLine(wearLabel),
      ],
    );
  }

  Widget _grid(BuildContext context, List<SavedLookItem> items) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final largeText =
            MediaQuery.textScalerOf(context).scale(14) / 14 > 1.25;
        final columns = (largeText || constraints.maxWidth < 260) ? 1 : 2;
        final rows = <Widget>[];
        for (var i = 0; i < items.length; i += columns) {
          final slice = items.skip(i).take(columns).toList();
          rows.add(
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                for (var j = 0; j < columns; j++) ...[
                  if (j > 0) const SizedBox(width: FansivibeSpacing.sm),
                  Expanded(
                    child: j < slice.length
                        ? _lookCard(context, slice[j])
                        : const SizedBox.shrink(),
                  ),
                ],
              ],
            ),
          );
          rows.add(const SizedBox(height: FansivibeSpacing.sm));
        }
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: rows,
        );
      },
    );
  }

  Widget _emptyState({required bool guest}) {
    if (guest) {
      return GuestSignInCard(
        title: 'Your lookbook needs an account',
        message:
            'Explore and create outfits freely. Sign in to save them to your lookbook and keep them across devices.',
        actionLabel: 'Sign In',
      );
    }
    final noGarments = !widget.hasGarments;
    return FansivibeCard(
      padding: const EdgeInsets.all(FansivibeSpacing.lg),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          FansiImageWell(
            icon: Icons.checkroom_outlined,
            color: FansivibeColors.primary,
            showLabel: false,
            iconSize: 36,
          ),
          const SizedBox(height: FansivibeSpacing.md),
          Text('Your first look starts here.', style: FansivibeTypography.titleLarge),
          const SizedBox(height: FansivibeSpacing.sm),
          Text(
            'Create combinations from your wardrobe and save the ones you love.',
            style: FansivibeTypography.bodyMediumWithFamily.copyWith(
              color: FansivibeColors.secondary,
            ),
          ),
          if (noGarments) ...[
            const SizedBox(height: FansivibeSpacing.sm),
            Text(
              'Add clothes first, then put them together into outfits.',
              style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                color: FansivibeColors.secondary,
              ),
            ),
          ],
          const SizedBox(height: FansivibeSpacing.md),
          FansiButton.primary(
            label: 'Create outfit',
            icon: Icons.add_rounded,
            onPressed: widget.onCreateOutfit,
          ),
          if (noGarments) ...[
            const SizedBox(height: FansivibeSpacing.sm),
            FansiButton.secondary(
              label: 'Add clothes',
              icon: Icons.add_a_photo_outlined,
              onPressed: widget.onAddClothes,
            ),
          ],
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final guest = isGuestUser || !AuthSession.isAuthenticated;
    final hasFilters = _query.trim().isNotEmpty ||
        _occasion != null ||
        _availability != null ||
        _wearFilter != null;
    final occasions = _occasionValues(_looks).toList()..sort();
    final visible = _visibleLooks;
    final rediscovery = _rediscoveryCandidate();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _header(),
        const SizedBox(height: FansivibeSpacing.lg),
        if (guest) ...[
          _emptyState(guest: true),
        ] else ...[
          _stats(),
          const SizedBox(height: FansivibeSpacing.lg),
          if (_loading && _looks.isEmpty)
            const FansiLoadingView(message: 'Loading your lookbook…')
          else if (_error != null && _looks.isEmpty)
            FansiErrorView(message: _error!, onRetry: _load)
          else if (_looks.isEmpty)
            _emptyState(guest: false)
          else ...[
            if (rediscovery != null) ...[
              _rediscovery(context, rediscovery),
              const SizedBox(height: FansivibeSpacing.xl),
            ],
            _controls(occasions),
            const SizedBox(height: FansivibeSpacing.md),
            if (_error != null)
              Padding(
                padding: const EdgeInsets.only(bottom: FansivibeSpacing.sm),
                child: TextButton(
                  onPressed: _load,
                  child: const Text('Could not refresh · Retry'),
                ),
              ),
            if (visible.isEmpty)
              FansivibeCard(
                padding: const EdgeInsets.all(FansivibeSpacing.lg),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'No saved outfits match these filters.',
                      style: FansivibeTypography.titleLargeWithFamily,
                    ),
                    const SizedBox(height: FansivibeSpacing.sm),
                    FansiButton.tertiary(
                      label: 'Clear filters',
                      onPressed: hasFilters ? _clearFilters : null,
                    ),
                  ],
                ),
              )
            else
              _grid(context, visible),
          ],
        ],
        const SizedBox(height: FansivibeSpacing.xxl),
      ],
    );
  }
}
