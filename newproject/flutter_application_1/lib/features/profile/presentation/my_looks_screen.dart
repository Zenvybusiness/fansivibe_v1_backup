import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/profile/data/saved_looks_models.dart';
import 'package:fansivibe/features/profile/data/saved_looks_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

/// My Looks: four collections over existing records, never a second store.
class MyLooksScreen extends StatefulWidget {
  const MyLooksScreen({super.key, this.repository});

  final SavedLooksRepository? repository;

  @override
  State<MyLooksScreen> createState() => _MyLooksScreenState();
}

class _MyLooksScreenState extends State<MyLooksScreen> {
  late final SavedLooksRepository _repository =
      widget.repository ?? SavedLooksRepositoryImpl();

  static const _categories = [
    'All',
    'Hairstyles',
    'Outfits',
    'Beard styles',
    'Grooming',
    'Accessories',
    'Complete looks',
  ];

  List<SavedLookItem> _saved = const [];
  String _category = 'All';
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    AuthSession.authVersion.addListener(_onAuthChanged);
    _load();
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAuthChanged);
    super.dispose();
  }

  void _onAuthChanged() {
    if (!mounted) return;
    setState(() {
      _saved = const [];
      _category = 'All';
      _loading = true;
      _error = null;
    });
    _load();
  }

  Future<void> _load() async {
    final authVersion = AuthSession.authVersion.value;
    setState(() => _loading = true);
    try {
      final page = await _repository.listSavedLooks(page: 1, pageSize: 50);
      if (!mounted || authVersion != AuthSession.authVersion.value) return;
      setState(() {
        _saved = page?.items ?? const [];
        _loading = false;
        _error = null;
      });
    } catch (_) {
      if (!mounted || authVersion != AuthSession.authVersion.value) return;
      setState(() {
        _loading = false;
        _error = 'Could not load your looks.';
      });
    }
  }

  Set<String> _categoriesFor(SavedLookItem look) => {
    switch (look.sourceContext) {
      'hairstyle' => 'Hairstyles',
      'grooming' => 'Grooming',
      'outfit' => 'Outfits',
      'daily' => 'Complete looks',
      _ => null,
    },
    if (look.sourceContext == 'grooming') 'Beard styles',
    if ((look.items ?? const []).any(
      (item) => item.category.trim().toLowerCase() == 'accessories',
    ))
      'Accessories',
  }.whereType<String>().toSet();

  List<SavedLookItem> _filtered(Iterable<SavedLookItem> source) =>
      (_category == 'All'
              ? source
              : source.where(
                  (look) => _categoriesFor(look).contains(_category),
                ))
          .toList();

  /// A save is not a selection: only looks that record selected items.
  List<SavedLookItem> get _selected =>
      _filtered(_saved.where((look) => look.selectedItemIds.isNotEmpty));

  List<SavedLookItem> get _savedOnly =>
      _filtered(_saved.where((look) => look.selectedItemIds.isEmpty));

  @override
  Widget build(BuildContext context) {
    final inspirationCount = LocalStorage.savedLookIds.length;
    return Scaffold(
      backgroundColor: FansivibeColors.surface,
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final horizontalPadding = maxWidth > 600 ? 48.0 : 20.0;
            final contentMaxWidth = maxWidth > 600 ? 520.0 : double.infinity;
            return SingleChildScrollView(
              physics: const BouncingScrollPhysics(),
              child: Center(
                child: ConstrainedBox(
                  constraints: BoxConstraints(maxWidth: contentMaxWidth),
                  child: Padding(
                    padding: EdgeInsets.symmetric(
                      horizontal: horizontalPadding,
                      vertical: FansivibeSpacing.sm,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Row(
                          children: [
                            IconButton(
                              tooltip: 'Back',
                              onPressed: () => context.canPop()
                                  ? context.pop()
                                  : context.goNamed(RouteNames.profile),
                              icon: const Icon(Icons.arrow_back),
                            ),
                            Expanded(
                              child: Text(
                                'My Looks',
                                textAlign: TextAlign.center,
                                style: FansivibeTypography.titleLarge,
                              ),
                            ),
                            const SizedBox(width: 48),
                          ],
                        ),
                        const SizedBox(height: FansivibeSpacing.md),
                        Text(
                          'MY LOOKS',
                          style: FansivibeTypography.labelSmall.copyWith(
                            color: FansivibeColors.primary,
                            fontWeight: FontWeight.w700,
                            letterSpacing: 1.4,
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          'Revisit what you saved and tried',
                          style: FansivibeTypography.headlineMedium,
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Saved interest, explicit selections and past recommendations stay separate records.',
                          style: FansivibeTypography.bodyMedium,
                        ),
                        const SizedBox(height: FansivibeSpacing.lg),
                        _collection(
                          title: 'Saved inspiration',
                          subtitle: inspirationCount == 0
                              ? 'No inspiration saved on this device'
                              : '$inspirationCount saved on this device',
                          action: 'Open Discover',
                          onAction: () => context.goNamed(RouteNames.discover),
                        ),
                        const SizedBox(height: FansivibeSpacing.lg),
                        Text(
                          'Selected looks',
                          style: FansivibeTypography.titleLarge,
                        ),
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            for (final category in _categories)
                              ChoiceChip(
                                label: Text(category),
                                selected: _category == category,
                                onSelected: (_) =>
                                    setState(() => _category = category),
                              ),
                          ],
                        ),
                        const SizedBox(height: 10),
                        if (_loading)
                          const Padding(
                            padding: EdgeInsets.symmetric(vertical: 32),
                            child: Center(child: CircularProgressIndicator()),
                          )
                        else if (_error != null)
                          _collection(
                            title: 'Could not load',
                            subtitle: _error!,
                            action: 'Retry',
                            onAction: _load,
                          )
                        else ...[
                          if (_selected.isEmpty)
                            _collection(
                              title: 'No selected looks',
                              subtitle: _category == 'All'
                                  ? 'A saved look counts as selected only when it records selected items.'
                                  : 'No selected look is categorized as $_category.',
                              action: 'Open Saved Looks',
                              onAction: () => context.pushNamed(
                                RouteNames.profileSavedLooks,
                              ),
                            )
                          else
                            for (final look in _selected)
                              _lookCard(look, selected: true),
                          const SizedBox(height: 12),
                          Text(
                            'Saved looks (not selected)',
                            style: FansivibeTypography.titleLarge,
                          ),
                          const SizedBox(height: 6),
                          if (_savedOnly.isEmpty)
                            _collection(
                              title: 'No other saved looks',
                              subtitle: _category == 'All'
                                  ? 'Nothing else is saved.'
                                  : 'No saved look is categorized as $_category.',
                              action: 'Open Saved Looks',
                              onAction: () => context.pushNamed(
                                RouteNames.profileSavedLooks,
                              ),
                            )
                          else
                            for (final look in _savedOnly) _lookCard(look),
                        ],
                        const SizedBox(height: FansivibeSpacing.lg),
                        _collection(
                          title: 'Tried looks',
                          subtitle:
                              'Confirmed real-world execution is recorded in Style Progress.',
                          action: 'Open Style Progress',
                          onAction: () => context.pushNamed(
                            RouteNames.profileStyleProgress,
                          ),
                        ),
                        const SizedBox(height: FansivibeSpacing.lg),
                        _collection(
                          title: 'Previous solutions',
                          subtitle: 'Past analyses and saved recommendations.',
                          action: 'Open analysis history',
                          onAction: () =>
                              context.pushNamed(RouteNames.analysisHistory),
                        ),
                        const SizedBox(height: FansivibeSpacing.lg),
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

  Widget _collection({
    required String title,
    required String subtitle,
    required String action,
    required VoidCallback onAction,
  }) => Container(
    padding: const EdgeInsets.all(FansivibeSpacing.md),
    decoration: BoxDecoration(
      color: FansivibeColors.surfaceContainerLow,
      borderRadius: FansivibeRadius.mdBorder,
      border: Border.all(color: FansivibeColors.outlineVariant),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title, style: FansivibeTypography.titleLarge),
        const SizedBox(height: 2),
        Text(subtitle, style: FansivibeTypography.bodyMedium),
        Align(
          alignment: Alignment.centerRight,
          child: TextButton(onPressed: onAction, child: Text(action)),
        ),
      ],
    ),
  );

  Widget _lookCard(SavedLookItem look, {bool selected = false}) => Container(
    margin: const EdgeInsets.only(bottom: FansivibeSpacing.sm),
    padding: const EdgeInsets.all(FansivibeSpacing.md),
    decoration: BoxDecoration(
      color: FansivibeColors.surfaceContainerLow,
      borderRadius: FansivibeRadius.baseBorder,
      border: Border.all(color: FansivibeColors.outlineVariant),
    ),
    child: Row(
      children: [
        const Icon(Icons.bookmark_border, color: FansivibeColors.primary),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                look.title,
                style: FansivibeTypography.bodyMedium.copyWith(
                  color: FansivibeColors.onSurface,
                  fontWeight: FontWeight.w700,
                ),
              ),
              Text(
                [
                  look.sourceContext ?? 'saved look',
                  if (look.selectedItemIds.isNotEmpty)
                    '${look.selectedItemIds.length} selected items',
                ].join(' · '),
                style: FansivibeTypography.bodyMedium.copyWith(fontSize: 12),
              ),
            ],
          ),
        ),
        TextButton(
          onPressed: () => context.pushNamed(
            RouteNames.savedLookDetails,
            pathParameters: {'id': look.id},
          ),
          child: const Text('Open'),
        ),
      ],
    ),
  );
}
