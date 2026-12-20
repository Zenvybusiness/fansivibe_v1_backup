import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/events/data/event_models.dart';
import 'package:fansivibe/features/events/data/events_repository.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/wardrobe/data/local_wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_item_photo.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/user_session.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

/// Legacy action descriptor retained for backward compatibility with existing tests.
class StylistActionData {
  const StylistActionData({
    required this.id,
    required this.title,
    required this.subtitle,
    required this.icon,
    this.accentColor = FansivibeColors.accentGold,
  });

  final String id;
  final String title;
  final String subtitle;
  final IconData icon;
  final Color accentColor;

  static const List<StylistActionData> mockActions = [
    StylistActionData(
      id: 'scan_outfit',
      title: 'Scan My Outfit',
      subtitle: 'Get styling feedback on an outfit photo',
      icon: Icons.crop_free,
    ),
    StylistActionData(
      id: 'build_outfit',
      title: 'Build Outfit',
      subtitle: 'Utilize your existing collection',
      icon: Icons.checkroom_outlined,
      accentColor: Color(0xFF8B7D6B),
    ),
    StylistActionData(
      id: 'hairstyle',
      title: 'Hairstyle',
      subtitle: 'Find your perfect hairstyle',
      icon: Icons.content_cut_rounded,
      accentColor: Color(0xFF7B8E6B),
    ),
    StylistActionData(
      id: 'grooming',
      title: 'Beard / Glasses',
      subtitle: 'Grooming and accessory suggestions',
      icon: Icons.face_retouching_natural_outlined,
      accentColor: Color(0xFF6B8E8E),
    ),
    StylistActionData(
      id: 'event',
      title: 'Event Planning',
      subtitle: 'Plan outfits for upcoming events',
      icon: Icons.event_outlined,
      accentColor: Color(0xFF8E6B8E),
    ),
  ];
}

/// Fansivibe AI Stylist Screen (AS02-UI-R1 restored Digital Atelier layout).
class StylistScreen extends StatefulWidget {
  const StylistScreen({
    this.wardrobeRepository,
    this.eventsRepository,
    this.scrollController,
    super.key,
  });

  final WardrobeRepository? wardrobeRepository;
  final EventsRepository? eventsRepository;
  final ScrollController? scrollController;

  @override
  State<StylistScreen> createState() => _StylistScreenState();
}

class _StylistScreenState extends State<StylistScreen> {
  late WardrobeRepository _wardrobeRepository;
  late EventsRepository _eventsRepository;

  Future<int>? _wardrobeCountFuture;
  Future<EventListPage?>? _eventsFuture;

  Future<void> _handleExtractGarments(BuildContext context) async {
    if (ModalRoute.of(context)?.isCurrent == false) return;
    final dynamic result = await context.pushNamed<dynamic>(
      RouteNames.wardrobeExtraction,
    );
    if (!context.mounted) return;
    if (result is List && result.isNotEmpty) {
      for (final item in result.whereType<WardrobeItemData>()) {
        if (!LearningService.instance.wardrobe.any((e) => e.id == item.id)) {
          LearningService.instance.addItem(wardrobeEntryFromItem(item));
        }
      }
      UserSession.hasSavedWardrobeItem = true;
      setState(() {
        _loadData();
      });
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            result.length == 1
                ? '1 garment saved to your Digital Wardrobe'
                : '${result.length} garments saved to your Digital Wardrobe',
          ),
          backgroundColor: FansivibeColors.accentGold,
          behavior: SnackBarBehavior.floating,
          action: SnackBarAction(
            label: 'View',
            textColor: FansivibeColors.onPrimary,
            onPressed: () => context.goNamed(RouteNames.wardrobe),
          ),
        ),
      );
    }
  }

  void _pushNamedGuarded(String routeName, {Object? extra}) {
    if (ModalRoute.of(context)?.isCurrent == false) return;
    final config = GoRouter.maybeOf(
      context,
    )?.routerDelegate.currentConfiguration;
    final lastRoute = config != null && config.matches.isNotEmpty
        ? config.last.route
        : null;
    if (lastRoute is GoRoute && lastRoute.name == routeName) return;
    context.pushNamed(routeName, extra: extra);
  }

  @override
  void initState() {
    super.initState();
    _initRepositories();
    _loadData();
    AuthSession.authVersion.addListener(_onAuthChanged);
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAuthChanged);
    super.dispose();
  }

  void _onAuthChanged() {
    if (!mounted) return;
    _initRepositories();
    _loadData();
    setState(() {});
  }

  void _initRepositories() {
    _wardrobeRepository =
        widget.wardrobeRepository ??
        (AuthSession.isAuthenticated
            ? WardrobeRepositoryImpl()
            : LocalWardrobeRepository());
    _eventsRepository = widget.eventsRepository ?? EventsRepositoryImpl();
  }

  void _loadData() {
    _wardrobeCountFuture = _wardrobeRepository
        .listItems(pageSize: 1)
        .then((items) => items.length)
        .catchError((_) => 0);

    if (isGuestUser) {
      _eventsFuture = Future.value(null);
    } else {
      _eventsFuture = _eventsRepository
          .listEvents(pageSize: 2)
          .then<EventListPage?>((page) => page)
          .catchError((_) => null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final canvasColor = Theme.of(context).brightness == Brightness.light
        ? FansivibeColors.surface
        : colorScheme.surface;

    return Scaffold(
      backgroundColor: canvasColor,
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final horizontalPadding = maxWidth > 600
                ? 48.0
                : (maxWidth < 360 ? 16.0 : 20.0);
            final contentMaxWidth = maxWidth > 600 ? 760.0 : double.infinity;

            return SingleChildScrollView(
              controller: widget.scrollController,
              physics: const BouncingScrollPhysics(),
              child: Center(
                child: ConstrainedBox(
                  constraints: BoxConstraints(maxWidth: contentMaxWidth),
                  child: Padding(
                    padding: EdgeInsets.symmetric(
                      horizontal: horizontalPadding,
                      vertical: 12,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        _buildHeader(context),
                        const SizedBox(height: 20),
                        _buildAskStylistHero(context),
                        const SizedBox(height: 18),
                        _buildScanOutfitHero(context),
                        const SizedBox(height: 16),
                        _buildBuildOutfitCard(context),
                        const SizedBox(height: 14),
                        _buildVirtualTryOnCard(context),
                        const SizedBox(height: 26),
                        _buildFaceAndGroomingSection(context),
                        const SizedBox(height: 24),
                        _buildMoreToolsSection(context),
                        const SizedBox(height: 14),
                        _buildAnalysisHistoryCard(context),
                        const SizedBox(height: 36),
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

  BoxDecoration _cardDecoration(BuildContext context, {double radius = 20}) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    return BoxDecoration(
      color: isLight
          ? FansivibeColors.surfaceContainerLowest
          : theme.colorScheme.surfaceContainerLow,
      borderRadius: BorderRadius.circular(radius),
      border: Border.all(
        color: isLight
            ? FansivibeColors.outlineVariant
            : theme.colorScheme.outlineVariant,
        width: 1.0,
      ),
      boxShadow: [
        BoxShadow(
          color: Colors.black.withValues(alpha: isLight ? 0.04 : 0.18),
          blurRadius: 12,
          offset: const Offset(0, 4),
        ),
      ],
    );
  }

  Widget _buildHeader(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final primary = theme.colorScheme.primary;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = isLight
        ? FansivibeColors.secondary
        : theme.colorScheme.onSurfaceVariant;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            Flexible(
              child: Text(
                'F A N S I V I B E',
                style: FansivibeTypography.labelMediumWithFamily.copyWith(
                  color: onSurface.withValues(alpha: 0.85),
                  letterSpacing: 3.0,
                  fontSize: 11.5,
                  fontWeight: FontWeight.w600,
                ),
                overflow: TextOverflow.ellipsis,
              ),
            ),
            Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Semantics(
                  button: true,
                  label: 'Notifications',
                  child: InkWell(
                    onTap: () {
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(
                          content: const Text('No new notifications'),
                          behavior: SnackBarBehavior.floating,
                          shape: RoundedRectangleBorder(
                            borderRadius: FansivibeRadius.smBorder,
                          ),
                          duration: const Duration(seconds: 2),
                        ),
                      );
                    },
                    borderRadius: BorderRadius.circular(20),
                    child: Container(
                      width: 38,
                      height: 38,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: isLight
                            ? FansivibeColors.surfaceContainerLowest
                            : theme.colorScheme.surfaceContainerLow,
                        border: Border.all(
                          color: isLight
                              ? FansivibeColors.outlineVariant
                              : theme.colorScheme.outlineVariant,
                        ),
                      ),
                      child: Stack(
                        alignment: Alignment.center,
                        children: [
                          Icon(
                            Icons.notifications_none_rounded,
                            size: 19,
                            color: onSurface,
                          ),
                          Positioned(
                            top: 8,
                            right: 9,
                            child: Container(
                              width: 6,
                              height: 6,
                              decoration: BoxDecoration(
                                color: primary,
                                shape: BoxShape.circle,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Semantics(
                  button: true,
                  label: 'Profile',
                  child: InkWell(
                    onTap: () => context.goNamed(RouteNames.profile),
                    borderRadius: BorderRadius.circular(20),
                    child: Container(
                      width: 38,
                      height: 38,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: isLight
                            ? FansivibeColors.primaryContainer
                            : primary.withValues(alpha: 0.16),
                        border: Border.all(
                          color: primary.withValues(alpha: 0.4),
                          width: 1.2,
                        ),
                      ),
                      child: Icon(
                        Icons.person_outline_rounded,
                        size: 19,
                        color: primary,
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
        const SizedBox(height: 14),
        Text(
          'AI Stylist',
          style: FansivibeTypography.headlineMedium.copyWith(
            fontSize: 30,
            fontWeight: FontWeight.w700,
            color: onSurface,
            height: 1.15,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          'What do you need help with today?',
          style: FansivibeTypography.bodyMediumWithFamily.copyWith(
            fontSize: 14.5,
            color: secondary,
          ),
        ),
      ],
    );
  }

  Widget _buildAskStylistHero(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final primary = theme.colorScheme.primary;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = isLight
        ? FansivibeColors.secondary
        : theme.colorScheme.onSurfaceVariant;

    return Semantics(
      button: true,
      label: 'Ask AI Stylist',
      child: InkWell(
        onTap: () => _pushNamedGuarded(RouteNames.assistant),
        borderRadius: BorderRadius.circular(20),
        child: Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 16),
          decoration: _cardDecoration(context, radius: 20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    width: 40,
                    height: 40,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: isLight
                          ? FansivibeColors.primaryContainer
                          : primary.withValues(alpha: 0.16),
                    ),
                    child: Icon(
                      Icons.auto_awesome_rounded,
                      color: primary,
                      size: 20,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Ask AI Stylist',
                          style: FansivibeTypography.titleLargeWithFamily
                              .copyWith(
                                fontSize: 16.5,
                                fontWeight: FontWeight.w700,
                                color: onSurface,
                              ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          'Chat for custom outfits, event styling & advice',
                          style: FansivibeTypography.bodyMediumWithFamily
                              .copyWith(fontSize: 12, color: secondary),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  Icon(Icons.arrow_forward_rounded, size: 20, color: primary),
                ],
              ),
              const SizedBox(height: 12),
              Wrap(
                spacing: 8,
                runSpacing: 6,
                children: [
                  _buildQuickPromptChip(context, 'What should I wear today?'),
                  _buildQuickPromptChip(context, 'Wedding outfit'),
                  _buildQuickPromptChip(context, 'Style my pieces'),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildQuickPromptChip(BuildContext context, String prompt) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    return InkWell(
      onTap: () => _pushNamedGuarded(
        RouteNames.assistant,
        extra: {'initialQuery': prompt},
      ),
      borderRadius: BorderRadius.circular(14),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        decoration: BoxDecoration(
          color: isLight
              ? FansivibeColors.surfaceContainerLow
              : theme.colorScheme.surfaceContainerHigh,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(
            color: isLight
                ? FansivibeColors.outlineVariant
                : theme.colorScheme.outlineVariant,
          ),
        ),
        child: Text(
          prompt,
          style: FansivibeTypography.labelSmallWithFamily.copyWith(
            color: theme.colorScheme.onSurface,
            fontSize: 11.5,
          ),
        ),
      ),
    );
  }

  Widget _buildScanOutfitHero(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final sageBg = isLight
        ? FansivibeColors.primaryContainer
        : theme.colorScheme.primaryContainer;
    final sageFg = isLight
        ? FansivibeColors.onPrimaryContainer
        : theme.colorScheme.onPrimaryContainer;

    return Semantics(
      button: true,
      label: 'Scan My Outfit',
      child: InkWell(
        onTap: () => _pushNamedGuarded(RouteNames.scanOutfit),
        borderRadius: BorderRadius.circular(24),
        child: Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 22),
          decoration: BoxDecoration(
            color: sageBg,
            borderRadius: BorderRadius.circular(24),
            border: Border.all(
              color: theme.colorScheme.primary.withValues(alpha: 0.16),
            ),
            boxShadow: [
              BoxShadow(
                color: theme.colorScheme.primary.withValues(alpha: 0.08),
                blurRadius: 16,
                offset: const Offset(0, 6),
              ),
            ],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Container(
                    width: 36,
                    height: 36,
                    decoration: BoxDecoration(
                      color: sageFg.withValues(alpha: 0.10),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Icon(Icons.crop_free, size: 22, color: sageFg),
                  ),
                  Icon(Icons.arrow_outward_rounded, size: 22, color: sageFg),
                ],
              ),
              const SizedBox(height: 22),
              Text(
                'Scan My Outfit',
                style: FansivibeTypography.headlineMediumWithFamily.copyWith(
                  fontSize: 24,
                  fontWeight: FontWeight.w700,
                  color: sageFg,
                  letterSpacing: -0.3,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                'Get styling feedback on an outfit photo',
                style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  fontSize: 13.5,
                  fontWeight: FontWeight.w500,
                  color: sageFg.withValues(alpha: 0.82),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildBuildOutfitCard(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = isLight
        ? FansivibeColors.secondary
        : theme.colorScheme.onSurfaceVariant;

    return FutureBuilder<int>(
      future: _wardrobeCountFuture,
      builder: (context, snapshot) {
        final hasItems = (snapshot.data ?? 0) > 0;
        final subtitle = hasItems
            ? 'Utilize your existing collection'
            : 'Add a few favorite pieces to start creating outfits with AI';

        return Semantics(
          button: true,
          label: 'Build Outfit From My Wardrobe',
          child: InkWell(
            onTap: () => _pushNamedGuarded(RouteNames.buildOutfit),
            borderRadius: BorderRadius.circular(20),
            child: Container(
              width: double.infinity,
              padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 18),
              decoration: _cardDecoration(context, radius: 20),
              child: Row(
                children: [
                  Container(
                    width: 48,
                    height: 48,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: isLight
                          ? FansivibeColors.surfaceContainer
                          : theme.colorScheme.surfaceContainerHigh,
                    ),
                    child: Icon(
                      Icons.checkroom_outlined,
                      color: theme.colorScheme.primary,
                      size: 24,
                    ),
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Build Outfit\nFrom My Wardrobe',
                          style: FansivibeTypography.titleLargeWithFamily
                              .copyWith(
                                fontSize: 17,
                                fontWeight: FontWeight.w600,
                                color: onSurface,
                                height: 1.2,
                              ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          subtitle,
                          style: FansivibeTypography.bodyMediumWithFamily
                              .copyWith(fontSize: 12.5, color: secondary),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  Icon(
                    Icons.arrow_forward_ios_rounded,
                    size: 16,
                    color: secondary,
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }

  Widget _buildVirtualTryOnCard(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final primary = theme.colorScheme.primary;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = isLight
        ? FansivibeColors.secondary
        : theme.colorScheme.onSurfaceVariant;

    return Semantics(
      button: true,
      label: 'Virtual Try-On',
      child: InkWell(
        onTap: () => _pushNamedGuarded(
          RouteNames.tryOn,
          extra: {
            'outfitSource': 'wardrobe',
            'garmentIds': const <String>[],
            'title': 'Virtual Try-On',
          },
        ),
        borderRadius: BorderRadius.circular(20),
        child: Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 18),
          decoration: _cardDecoration(context, radius: 20),
          child: Row(
            children: [
              Container(
                width: 48,
                height: 48,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: isLight
                      ? FansivibeColors.primaryContainer
                      : primary.withValues(alpha: 0.16),
                ),
                child: Icon(
                  Icons.auto_fix_high_rounded,
                  color: primary,
                  size: 24,
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Virtual Try-On',
                      style: FansivibeTypography.titleLargeWithFamily.copyWith(
                        fontSize: 17,
                        fontWeight: FontWeight.w600,
                        color: onSurface,
                        height: 1.2,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Simulated wardrobe preview on your photo',
                      style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                        fontSize: 12.5,
                        color: secondary,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Icon(Icons.arrow_forward_ios_rounded, size: 16, color: secondary),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildFaceAndGroomingSection(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final primary = theme.colorScheme.primary;
    final secondary = isLight
        ? FansivibeColors.secondary
        : theme.colorScheme.onSurfaceVariant;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'FACE & GROOMING',
          style: FansivibeTypography.labelMediumWithFamily.copyWith(
            letterSpacing: 1.8,
            fontSize: 11.5,
            fontWeight: FontWeight.w600,
            color: primary,
          ),
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            Expanded(
              child: _buildCompactToolCard(
                context,
                icon: Icons.content_cut_rounded,
                title: 'Hairstyle Advisor',
                subtitle: 'Explore cuts & photo analysis',
                onTap: () => _pushNamedGuarded(RouteNames.hairstyle),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: _buildCompactToolCard(
                context,
                icon: Icons.face_rounded,
                title: 'Beard Advisor',
                subtitle: 'Find, shape and maintain the right beard style.',
                onTap: () => _pushNamedGuarded(RouteNames.beardAdvisor),
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        _buildActionTile(
          context,
          icon: Icons.spa_outlined,
          title: 'Grooming Advisor',
          subtitle: 'Build a personalized grooming routine.',
          trailingColor: secondary,
          onTap: () => _pushNamedGuarded(RouteNames.groomingAdvisor),
        ),
        const SizedBox(height: 12),
        _buildActionTile(
          context,
          icon: Icons.person_outline_rounded,
          title: 'Appearance Assessment',
          subtitle: 'Review appearance information and what is known',
          trailingColor: secondary,
          onTap: () => _pushNamedGuarded(RouteNames.profile),
        ),
      ],
    );
  }

  Widget _buildMoreToolsSection(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final primary = theme.colorScheme.primary;
    final secondary = isLight
        ? FansivibeColors.secondary
        : theme.colorScheme.onSurfaceVariant;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'STYLING TOOLS & EVENTS',
          style: FansivibeTypography.labelMediumWithFamily.copyWith(
            letterSpacing: 1.8,
            fontSize: 11.5,
            fontWeight: FontWeight.w600,
            color: primary,
          ),
        ),
        const SizedBox(height: 12),
        _buildActionTile(
          context,
          icon: Icons.document_scanner_outlined,
          title: 'Extract Garments',
          subtitle: 'Detect individual items from an outfit photo',
          trailingColor: secondary,
          onTap: () => _handleExtractGarments(context),
        ),
        const SizedBox(height: 10),
        FutureBuilder<EventListPage?>(
          future: _eventsFuture,
          builder: (context, snapshot) {
            final count = snapshot.data?.items.length ?? 0;
            final subtitle = isGuestUser
                ? 'Sign in to plan looks for upcoming events'
                : count > 0
                ? '$count upcoming event${count == 1 ? '' : 's'} — plan a look'
                : 'Plan a look for an upcoming event';
            return _buildActionTile(
              context,
              icon: Icons.calendar_today_outlined,
              title: 'Event Styling',
              subtitle: subtitle,
              trailingColor: secondary,
              onTap: () => _pushNamedGuarded(RouteNames.events),
            );
          },
        ),
      ],
    );
  }

  Widget _buildCompactToolCard(
    BuildContext context, {
    required IconData icon,
    required String title,
    required String subtitle,
    required VoidCallback onTap,
  }) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = isLight
        ? FansivibeColors.secondary
        : theme.colorScheme.onSurfaceVariant;

    return Semantics(
      button: true,
      label: title,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(18),
        child: Container(
          padding: const EdgeInsets.all(14),
          decoration: _cardDecoration(context, radius: 18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 36,
                height: 36,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: isLight
                      ? FansivibeColors.primaryContainer
                      : theme.colorScheme.primary.withValues(alpha: 0.16),
                ),
                child: Icon(icon, color: theme.colorScheme.primary, size: 18),
              ),
              const SizedBox(height: 10),
              Text(
                title,
                style: FansivibeTypography.bodyLargeWithFamily.copyWith(
                  fontSize: 13.5,
                  fontWeight: FontWeight.w600,
                  color: onSurface,
                ),
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
              ),
              const SizedBox(height: 2),
              Text(
                subtitle,
                style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                  fontSize: 11.5,
                  color: secondary,
                ),
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildActionTile(
    BuildContext context, {
    required IconData icon,
    required String title,
    required String subtitle,
    required Color trailingColor,
    required VoidCallback onTap,
  }) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = isLight
        ? FansivibeColors.secondary
        : theme.colorScheme.onSurfaceVariant;

    return Semantics(
      button: true,
      label: title,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(16),
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
          decoration: _cardDecoration(context, radius: 16),
          child: Row(
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: isLight
                      ? FansivibeColors.surfaceContainer
                      : theme.colorScheme.surfaceContainerHigh,
                ),
                child: Icon(icon, size: 20, color: theme.colorScheme.primary),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: FansivibeTypography.bodyLargeWithFamily.copyWith(
                        fontSize: 14.5,
                        fontWeight: FontWeight.w600,
                        color: onSurface,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      subtitle,
                      style: FansivibeTypography.bodyMediumWithFamily.copyWith(
                        fontSize: 12,
                        color: secondary,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Icon(
                Icons.arrow_forward_ios_rounded,
                size: 14,
                color: trailingColor,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildAnalysisHistoryCard(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final secondary = isLight
        ? FansivibeColors.secondary
        : theme.colorScheme.onSurfaceVariant;

    return _buildActionTile(
      context,
      icon: Icons.history_rounded,
      title: 'Analysis History',
      subtitle: 'Review your past outfit, hairstyle & grooming analyses',
      trailingColor: secondary,
      onTap: () => _pushNamedGuarded(RouteNames.analysisHistory),
    );
  }
}
