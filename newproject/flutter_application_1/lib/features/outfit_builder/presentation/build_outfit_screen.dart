import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_builder_mock_data.dart';
import 'package:fansivibe/features/outfit_builder/domain/outfit_profile_personalization.dart';
import 'package:fansivibe/features/outfit_builder/presentation/widgets/outfit_builder_widgets.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/wardrobe/data/local_wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart'
    show WardrobeItemData;
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

class BuildOutfitScreen extends StatefulWidget {
  /// Optional event handoff from the event flow (`eventId`, `eventTitle`,
  /// `occasion` = frozen event-type code). The occasion preselects only
  /// when it matches a builder option; otherwise the user picks.
  const BuildOutfitScreen({
    super.key,
    this.eventId,
    this.eventTitle,
    this.initialOccasion,
    this.preferredItemId,
    this.userProfileRepository,
    this.wardrobeRepository,
  });

  final String? eventId;
  final String? eventTitle;
  final String? initialOccasion;

  /// C-04 handoff: saved wardrobe UUID carried as the single C-03
  /// anchored item. Display-neutral — the user can keep, replace, or
  /// remove the anchor before submitting.
  final String? preferredItemId;

  /// Optional canonical profile repository; defaults to [UserProfileRepositoryImpl].
  final UserProfileRepository? userProfileRepository;

  /// Optional wardrobe repository for picking/resolving the anchored item.
  final WardrobeRepository? wardrobeRepository;

  @override
  State<BuildOutfitScreen> createState() => _BuildOutfitScreenState();
}

class _BuildOutfitScreenState extends State<BuildOutfitScreen> {
  final TextEditingController _naturalLanguageController =
      TextEditingController();
  late final UserProfileRepository _profileRepository;
  late final WardrobeRepository _wardrobeRepository;

  String? _selectedOccasion;
  String? _selectedMood;
  String? _selectedFit;
  String? _selectedColorPalette;
  String? _anchorItemId;
  WardrobeItemData? _anchorItem;

  bool _userTouchedOccasion = false;
  bool _userTouchedMood = false;
  bool _userTouchedFit = false;
  bool _submitting = false;

  int _lastAuthVersion = AuthSession.authVersion.value;
  String? _lastAuthToken = AuthSession.token;
  int _hydrationEpoch = 0;

  @override
  void initState() {
    super.initState();
    _profileRepository =
        widget.userProfileRepository ?? UserProfileRepositoryImpl();
    _wardrobeRepository =
        widget.wardrobeRepository ??
        (isGuestUser || !AuthSession.isAuthenticated
            ? LocalWardrobeRepository()
            : WardrobeRepositoryImpl());

    // Event-derived occasion preselects only on an exact option match —
    // never an invented mapping.
    final initial = widget.initialOccasion;
    if (initial != null &&
        BuilderOption.occasionOptions.any((o) => o.id == initial)) {
      _selectedOccasion = initial;
    }

    if (widget.preferredItemId != null && widget.preferredItemId!.isNotEmpty) {
      _anchorItemId = widget.preferredItemId;
      _resolveAnchorItem(widget.preferredItemId!);
    }

    _lastAuthVersion = AuthSession.authVersion.value;
    _lastAuthToken = AuthSession.token;
    AuthSession.authVersion.addListener(_onAuthChanged);
    _hydrateProfileIfEligible();
  }

  @override
  void dispose() {
    _hydrationEpoch++;
    AuthSession.authVersion.removeListener(_onAuthChanged);
    _naturalLanguageController.dispose();
    super.dispose();
  }

  Future<void> _resolveAnchorItem(String itemId) async {
    if (isGuestUser || !AuthSession.isAuthenticated) return;
    try {
      final item = await _wardrobeRepository.getItem(itemId: itemId);
      if (!mounted || _anchorItemId != itemId || item == null) return;
      setState(() => _anchorItem = item);
    } catch (_) {
      // Keep the anchor ID even if metadata lookup fails.
    }
  }

  void _onAuthChanged() {
    final currentVersion = AuthSession.authVersion.value;
    final currentToken = AuthSession.token;
    if (currentVersion == _lastAuthVersion && currentToken == _lastAuthToken) {
      return;
    }
    _lastAuthVersion = currentVersion;
    _lastAuthToken = currentToken;
    _hydrationEpoch++;
    if (!mounted) return;
    setState(() {
      if (!_userTouchedOccasion) {
        final initial = widget.initialOccasion;
        _selectedOccasion =
            (initial != null &&
                BuilderOption.occasionOptions.any((o) => o.id == initial))
            ? initial
            : null;
      }
      if (!_userTouchedMood) {
        _selectedMood = null;
      }
      if (!_userTouchedFit) {
        _selectedFit = null;
      }
      _anchorItem = null;
      _anchorItemId = widget.preferredItemId;
    });
    _hydrateProfileIfEligible();
  }

  Future<void> _hydrateProfileIfEligible() async {
    if (!AuthSession.isAuthenticated || isGuestUser) return;

    final requestAuthVersion = AuthSession.authVersion.value;
    final requestToken = AuthSession.token;
    final requestEpoch = ++_hydrationEpoch;

    try {
      final profile = await _profileRepository.fetchProfile();
      if (!mounted ||
          requestEpoch != _hydrationEpoch ||
          requestAuthVersion != AuthSession.authVersion.value ||
          requestToken != AuthSession.token ||
          !AuthSession.isAuthenticated ||
          isGuestUser ||
          profile == null) {
        return;
      }

      final defaults = OutfitProfilePersonalizer.resolveDefaults(
        profile,
        initialOccasion: widget.initialOccasion,
      );
      final nextOccasion =
          (widget.initialOccasion == null &&
              !_userTouchedOccasion &&
              _selectedOccasion == null)
          ? defaults.occasionId
          : null;
      final nextMood = (!_userTouchedMood && _selectedMood == null)
          ? defaults.moodId
          : null;
      final nextFit = (!_userTouchedFit && _selectedFit == null)
          ? defaults.fitId
          : null;

      if (nextOccasion == null && nextMood == null && nextFit == null) {
        return;
      }

      setState(() {
        if (nextOccasion != null) _selectedOccasion = nextOccasion;
        if (nextMood != null) _selectedMood = nextMood;
        if (nextFit != null) _selectedFit = nextFit;
      });
    } catch (_) {
      // Profile fetch failures must never block outfit building.
    }
  }

  bool get _allSelected =>
      _selectedOccasion != null &&
      _selectedMood != null &&
      _selectedFit != null &&
      _selectedColorPalette != null;

  bool get _canBuild =>
      _allSelected || _naturalLanguageController.text.trim().isNotEmpty;

  String? _labelFor(List<BuilderOption> options, String? id) {
    if (id == null) return null;
    for (final o in options) {
      if (o.id == id) return o.label;
    }
    return null;
  }

  Future<void> _pickOccasion() async {
    final picked = await showOutfitPreferencePicker(
      context: context,
      title: 'Occasion',
      subtitle: 'What\'s the event?',
      options: BuilderOption.occasionOptions,
      selectedId: _selectedOccasion,
      helper: _buildOccasionTransparencyNotice(context),
    );
    if (!mounted || picked == null) return;
    setState(() {
      _userTouchedOccasion = true;
      _selectedOccasion = picked;
    });
  }

  Future<void> _pickMood() async {
    final picked = await showOutfitPreferencePicker(
      context: context,
      title: 'Mood',
      subtitle: 'What vibe are you going for?',
      options: BuilderOption.moodOptions,
      selectedId: _selectedMood,
    );
    if (!mounted || picked == null) return;
    setState(() {
      _userTouchedMood = true;
      _selectedMood = picked;
    });
  }

  Future<void> _pickFit() async {
    final picked = await showOutfitPreferencePicker(
      context: context,
      title: 'Fit',
      subtitle: 'How do you like your clothes to fit?',
      options: BuilderOption.fitOptions,
      selectedId: _selectedFit,
    );
    if (!mounted || picked == null) return;
    setState(() {
      _userTouchedFit = true;
      _selectedFit = picked;
    });
  }

  Future<void> _pickColorPalette() async {
    final picked = await showOutfitPreferencePicker(
      context: context,
      title: 'Colour palette',
      subtitle: 'What color direction?',
      options: BuilderOption.colorPaletteOptions,
      selectedId: _selectedColorPalette,
    );
    if (!mounted || picked == null) return;
    setState(() => _selectedColorPalette = picked);
  }

  Future<void> _pickAnchorItem() async {
    final picked = await showWardrobeAnchorPicker(
      context: context,
      wardrobeRepository: _wardrobeRepository,
      selectedItemId: _anchorItemId,
    );
    if (!mounted || picked == null) return;
    setState(() {
      _anchorItem = picked;
      _anchorItemId = picked.id;
    });
  }

  void _clearAnchorItem() {
    setState(() {
      _anchorItem = null;
      _anchorItemId = null;
    });
  }

  Future<void> _buildOutfit() async {
    if (!_canBuild || _submitting) return;
    // Phase 2 guests: deriving an outfit (POST /v1/outfits/generate)
    // is account-only — prompt at the button instead of pushing into
    // a 401-backed generation screen.
    if (isGuestUser) {
      promptGuestSignIn(
        context,
        action: 'Sign in to build outfits. Browsing stays free.',
      );
      return;
    }

    setState(() => _submitting = true);
    final occ =
        _selectedOccasion ??
        OutfitProfilePersonalizer.defaultNaturalLanguageOccasion;
    final mood =
        _selectedMood ?? OutfitProfilePersonalizer.defaultNaturalLanguageMood;
    final fit =
        _selectedFit ?? OutfitProfilePersonalizer.defaultNaturalLanguageFit;
    final pal =
        _selectedColorPalette ??
        OutfitProfilePersonalizer.defaultNaturalLanguageColorPalette;
    final queryText = _naturalLanguageController.text.trim();

    try {
      await context.pushNamed(
        RouteNames.outfitGeneration,
        extra: <String, String>{
          'occasion': occ,
          'mood': mood,
          'fit': fit,
          'colorPalette': pal,
          if (queryText.isNotEmpty) 'query': queryText,
          if (widget.eventId != null) 'eventId': widget.eventId!,
          if (widget.eventTitle != null) 'eventTitle': widget.eventTitle!,
          if (_anchorItemId != null && _anchorItemId!.isNotEmpty)
            'preferredItemId': _anchorItemId!,
        },
      );
    } finally {
      if (mounted) {
        setState(() => _submitting = false);
      }
    }
  }

  Widget _buildWardrobeBanner() {
    return Container(
      width: double.infinity,
      height: 100,
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [
            FansivibeColors.primaryContainer.withValues(alpha: 0.78),
            FansivibeColors.sand.withValues(alpha: 0.75),
          ],
          begin: Alignment.centerLeft,
          end: Alignment.centerRight,
        ),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: FansivibeColors.outlineVariant.withValues(alpha: 0.7),
        ),
      ),
      clipBehavior: Clip.antiAlias,
      child: Row(
        children: [
          Expanded(
            flex: 6,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
              child: Row(
                children: [
                  const Icon(
                    Icons.checkroom_outlined,
                    size: 26,
                    color: FansivibeColors.primary,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      'Use your wardrobe to create new looks',
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                        fontSize: 13.5,
                        fontWeight: FontWeight.w600,
                        color: FansivibeColors.onSurface,
                        height: 1.3,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
          Expanded(
            flex: 4,
            child: Image.asset(
              'assets/images/wp3_wardrobe_layers_v1_480.webp',
              fit: BoxFit.cover,
              height: double.infinity,
              errorBuilder: (_, _, _) => Container(
                color: FansivibeColors.sand,
                child: const Center(
                  child: Icon(
                    Icons.dry_cleaning_outlined,
                    color: FansivibeColors.primary,
                    size: 32,
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildEventChip(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
        decoration: BoxDecoration(
          color: FansivibeColors.primaryContainer.withValues(alpha: 0.5),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: FansivibeColors.primary.withValues(alpha: 0.35),
          ),
        ),
        child: Row(
          children: [
            const Icon(
              Icons.event_outlined,
              size: 18,
              color: FansivibeColors.primary,
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                'Styling for: ${widget.eventTitle}',
                style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  color: FansivibeColors.onSurface,
                  fontWeight: FontWeight.w600,
                ),
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildNaturalLanguageCard() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: FansivibeColors.outlineVariant.withValues(alpha: 0.8),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.chat_bubble_outline_rounded,
                size: 18,
                color: FansivibeColors.primary,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: RichText(
                  text: TextSpan(
                    style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                      fontSize: 14,
                      color: FansivibeColors.onSurface,
                    ),
                    children: [
                      const TextSpan(
                        text: 'Natural-language request ',
                        style: TextStyle(fontWeight: FontWeight.w600),
                      ),
                      TextSpan(
                        text: '(optional)',
                        style: TextStyle(
                          color: FansivibeColors.secondary,
                          fontWeight: FontWeight.w400,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          TextField(
            key: const Key('input_outfit_natural_language'),
            controller: _naturalLanguageController,
            style: FansivibeTypography.bodyMediumWithFamily.copyWith(
              color: FansivibeColors.onSurface,
              fontSize: 13.5,
            ),
            decoration: InputDecoration(
              hintText: 'e.g. Smart casual dinner this evening',
              hintStyle: FansivibeTypography.bodyMediumWithFamily.copyWith(
                color: FansivibeColors.secondary.withValues(alpha: 0.75),
                fontSize: 13.5,
              ),
              filled: true,
              fillColor: FansivibeColors.surfaceContainerLowest,
              isDense: true,
              contentPadding: const EdgeInsets.symmetric(
                horizontal: 12,
                vertical: 12,
              ),
              suffixIcon: _naturalLanguageController.text.isNotEmpty
                  ? IconButton(
                      tooltip: 'Clear request',
                      icon: const Icon(
                        Icons.close_rounded,
                        size: 18,
                        color: FansivibeColors.secondary,
                      ),
                      onPressed: () {
                        _naturalLanguageController.clear();
                        setState(() {});
                      },
                    )
                  : const Icon(
                      Icons.chevron_right_rounded,
                      size: 18,
                      color: FansivibeColors.secondary,
                    ),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
                borderSide: BorderSide(
                  color: FansivibeColors.outlineVariant.withValues(alpha: 0.8),
                ),
              ),
              enabledBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
                borderSide: BorderSide(
                  color: FansivibeColors.outlineVariant.withValues(alpha: 0.8),
                ),
              ),
              focusedBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
                borderSide: const BorderSide(
                  color: FansivibeColors.primary,
                  width: 1.4,
                ),
              ),
            ),
            onChanged: (_) => setState(() {}),
          ),
        ],
      ),
    );
  }

  Widget _buildAnchorWardrobeCard() {
    final hasAnchor = _anchorItemId != null && _anchorItemId!.isNotEmpty;
    final anchorName = _anchorItem?.name ?? 'Selected garment';
    final anchorImageUrl = _anchorItem?.imageUrl;

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: FansivibeColors.outlineVariant.withValues(alpha: 0.8),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.layers_outlined,
                size: 18,
                color: FansivibeColors.primary,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: RichText(
                  text: TextSpan(
                    style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                      fontSize: 14,
                      color: FansivibeColors.onSurface,
                    ),
                    children: [
                      const TextSpan(
                        text: 'Anchor a wardrobe item ',
                        style: TextStyle(fontWeight: FontWeight.w600),
                      ),
                      TextSpan(
                        text: '(optional)',
                        style: TextStyle(
                          color: FansivibeColors.secondary,
                          fontWeight: FontWeight.w400,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          if (hasAnchor)
            Material(
              color: FansivibeColors.surfaceContainerLowest,
              borderRadius: BorderRadius.circular(12),
              child: InkWell(
                key: const Key('btn_select_anchor_item'),
                onTap: _pickAnchorItem,
                borderRadius: BorderRadius.circular(12),
                child: Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 8,
                  ),
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(
                      color: FansivibeColors.outlineVariant.withValues(
                        alpha: 0.8,
                      ),
                    ),
                  ),
                  child: Row(
                    children: [
                      Container(
                        width: 42,
                        height: 42,
                        decoration: BoxDecoration(
                          color: FansivibeColors.surfaceContainerLow,
                          borderRadius: BorderRadius.circular(8),
                        ),
                        clipBehavior: Clip.antiAlias,
                        child:
                            anchorImageUrl != null && anchorImageUrl.isNotEmpty
                            ? Image.network(
                                anchorImageUrl,
                                fit: BoxFit.cover,
                                errorBuilder: (_, _, _) => const Icon(
                                  Icons.checkroom_outlined,
                                  color: FansivibeColors.primary,
                                  size: 20,
                                ),
                              )
                            : const Icon(
                                Icons.checkroom_outlined,
                                color: FansivibeColors.primary,
                                size: 20,
                              ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          anchorName,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: FansivibeTypography.bodyMediumWithFamily
                              .copyWith(
                                fontSize: 14,
                                fontWeight: FontWeight.w500,
                                color: FansivibeColors.onSurface,
                              ),
                        ),
                      ),
                      IconButton(
                        key: const Key('btn_remove_anchor_item'),
                        tooltip: 'Remove anchor',
                        icon: const Icon(
                          Icons.close_rounded,
                          size: 18,
                          color: FansivibeColors.onSurface,
                        ),
                        onPressed: _clearAnchorItem,
                      ),
                    ],
                  ),
                ),
              ),
            )
          else
            Material(
              color: FansivibeColors.surfaceContainerLowest,
              borderRadius: BorderRadius.circular(12),
              child: InkWell(
                key: const Key('btn_select_anchor_item'),
                onTap: _pickAnchorItem,
                borderRadius: BorderRadius.circular(12),
                child: Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 12,
                  ),
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(
                      color: FansivibeColors.outlineVariant.withValues(
                        alpha: 0.8,
                      ),
                    ),
                  ),
                  child: Row(
                    children: [
                      Expanded(
                        child: Text(
                          'Select a wardrobe item',
                          style: FansivibeTypography.bodyMediumWithFamily
                              .copyWith(
                                fontSize: 13.5,
                                color: FansivibeColors.secondary,
                              ),
                        ),
                      ),
                      const Icon(
                        Icons.chevron_right_rounded,
                        size: 18,
                        color: FansivibeColors.secondary,
                      ),
                    ],
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildOccasionTransparencyNotice(BuildContext context) {
    const copy =
        'Your outfit recommendations are tailored to the occasion you select. '
        'Date and location are not automatically considered.';
    return Semantics(
      container: true,
      label: copy,
      child: Container(
        key: const Key('occasion_context_transparency_notice'),
        width: double.infinity,
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        decoration: BoxDecoration(
          color: FansivibeColors.surfaceContainerLow,
          borderRadius: FansivibeRadius.smdBorder,
          border: Border.all(
            color: FansivibeColors.outlineVariant.withValues(alpha: 0.75),
          ),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Icon(
              Icons.info_outline_rounded,
              size: 18,
              color: FansivibeColors.primary,
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                copy,
                style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  fontSize: 12,
                  height: 1.35,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final occasionLabel = _labelFor(
      BuilderOption.occasionOptions,
      _selectedOccasion,
    );
    final moodLabel = _labelFor(BuilderOption.moodOptions, _selectedMood);
    final fitLabel = _labelFor(BuilderOption.fitOptions, _selectedFit);
    final paletteLabel = _labelFor(
      BuilderOption.colorPaletteOptions,
      _selectedColorPalette,
    );

    return Scaffold(
      backgroundColor: FansivibeColors.surface,
      appBar: buildOutfitAtelierAppBar(context),
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: LayoutBuilder(
                builder: (context, constraints) {
                  final maxWidth = constraints.maxWidth;
                  final horizontalPadding = maxWidth > 600 ? 48.0 : 18.0;
                  final contentMaxWidth = maxWidth > 600
                      ? 520.0
                      : double.infinity;

                  return SingleChildScrollView(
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
                              Text(
                                'Build an Outfit',
                                style: FansivibeTypography
                                    .headlineMediumWithFamily
                                    .copyWith(
                                      fontSize: 28,
                                      fontWeight: FontWeight.w600,
                                      color: FansivibeColors.onSurface,
                                    ),
                              ),
                              const SizedBox(height: 4),
                              Text(
                                'Create a complete look from your wardrobe with AI styling.',
                                style: FansivibeTypography.bodyMediumWithFamily
                                    .copyWith(
                                      fontSize: 14,
                                      color: FansivibeColors.secondary,
                                    ),
                              ),
                              const SizedBox(height: 14),
                              if (widget.eventTitle != null)
                                _buildEventChip(context),
                              _buildWardrobeBanner(),
                              const SizedBox(height: 18),
                              Text(
                                'Choose your styling preferences',
                                style: FansivibeTypography.bodyLargeWithFamily
                                    .copyWith(
                                      fontSize: 15,
                                      fontWeight: FontWeight.w700,
                                      color: FansivibeColors.onSurface,
                                    ),
                              ),
                              const SizedBox(height: 10),
                              Row(
                                children: [
                                  Expanded(
                                    child: OutfitPreferenceCard(
                                      key: const Key('pref_card_occasion'),
                                      title: 'Occasion',
                                      icon: Icons.calendar_today_outlined,
                                      valueLabel: occasionLabel,
                                      onTap: _pickOccasion,
                                    ),
                                  ),
                                  const SizedBox(width: 10),
                                  Expanded(
                                    child: OutfitPreferenceCard(
                                      key: const Key('pref_card_mood'),
                                      title: 'Mood',
                                      icon: Icons.auto_awesome_outlined,
                                      valueLabel: moodLabel,
                                      onTap: _pickMood,
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 10),
                              Row(
                                children: [
                                  Expanded(
                                    child: OutfitPreferenceCard(
                                      key: const Key('pref_card_fit'),
                                      title: 'Fit',
                                      icon: Icons.tune_rounded,
                                      valueLabel: fitLabel,
                                      onTap: _pickFit,
                                    ),
                                  ),
                                  const SizedBox(width: 10),
                                  Expanded(
                                    child: OutfitPreferenceCard(
                                      key: const Key('pref_card_color_palette'),
                                      title: 'Colour palette',
                                      icon: Icons.palette_outlined,
                                      valueLabel: paletteLabel,
                                      colorSwatches: outfitPaletteSwatches(
                                        _selectedColorPalette,
                                      ),
                                      onTap: _pickColorPalette,
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 14),
                              _buildNaturalLanguageCard(),
                              const SizedBox(height: 12),
                              _buildAnchorWardrobeCard(),
                              const SizedBox(height: 20),
                            ],
                          ),
                        ),
                      ),
                    ),
                  );
                },
              ),
            ),
            Container(
              padding: const EdgeInsets.fromLTRB(18, 8, 18, 14),
              decoration: BoxDecoration(
                color: FansivibeColors.surface,
                border: Border(
                  top: BorderSide(
                    color: FansivibeColors.outlineVariant.withValues(
                      alpha: 0.45,
                    ),
                  ),
                ),
              ),
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 520),
                  child: SizedBox(
                    width: double.infinity,
                    height: 50,
                    child: FilledButton(
                      key: const Key('btn_find_outfits'),
                      onPressed: (_canBuild && !_submitting)
                          ? _buildOutfit
                          : null,
                      style: FilledButton.styleFrom(
                        backgroundColor: FansivibeColors.primary,
                        foregroundColor: FansivibeColors.onPrimary,
                        disabledBackgroundColor:
                            FansivibeColors.disabledSurface,
                        disabledForegroundColor: FansivibeColors.disabledText,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(14),
                        ),
                        textStyle: FansivibeTypography.bodyLargeWithFamily
                            .copyWith(
                              fontSize: 16,
                              fontWeight: FontWeight.w600,
                            ),
                      ),
                      child: const Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Text('Find outfits'),
                          SizedBox(width: 8),
                          Icon(Icons.arrow_forward_rounded, size: 18),
                        ],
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
