import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/home/data/style_progress_client.dart';
import 'package:fansivibe/features/home/domain/home_style_progress.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Read-only Style Progress from the shared authoritative projection.
///
/// The same `/v1/style-progress/unified` data feeds Home; this screen never
/// derives its own counts or fabricates achievements.
class StyleProgressScreen extends StatefulWidget {
  const StyleProgressScreen({super.key, this.client});

  final StyleProgressClient? client;

  @override
  State<StyleProgressScreen> createState() => _StyleProgressScreenState();
}

class _StyleProgressScreenState extends State<StyleProgressScreen> {
  late final StyleProgressClient _client =
      widget.client ?? StyleProgressClient();

  HomeUnifiedProgressSnapshot? _snapshot;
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
      _snapshot = null;
      _loading = true;
      _error = null;
    });
    _load();
  }

  Future<void> _load() async {
    final authVersion = AuthSession.authVersion.value;
    setState(() {
      _loading = true;
      _error = null;
    });
    if (!AuthSession.isAuthenticated) {
      setState(() => _loading = false);
      return;
    }
    final response = await _client.getUnifiedProgress();
    if (!mounted || authVersion != AuthSession.authVersion.value) return;
    final body = response.body;
    final snapshot = response.status == 200 && body != null
        ? HomeUnifiedProgressSnapshot.fromApiJson(body, epoch: 0)
        : null;
    setState(() {
      _snapshot = snapshot;
      _loading = false;
      _error = snapshot == null ? 'Could not load your style progress.' : null;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: FansivibeColors.surface,
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final wide = constraints.maxWidth > 600;
            return SingleChildScrollView(
              physics: const BouncingScrollPhysics(),
              padding: EdgeInsets.symmetric(
                horizontal: wide ? 48 : 20,
                vertical: FansivibeSpacing.sm,
              ),
              child: Center(
                child: ConstrainedBox(
                  constraints: BoxConstraints(
                    maxWidth: wide ? 520 : double.infinity,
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
                              'Style Progress',
                              textAlign: TextAlign.center,
                              style: FansivibeTypography.titleLarge,
                            ),
                          ),
                          const SizedBox(width: 48),
                        ],
                      ),
                      const SizedBox(height: FansivibeSpacing.md),
                      ..._body(context),
                      const SizedBox(height: FansivibeSpacing.xl),
                    ],
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }

  List<Widget> _body(BuildContext context) {
    if (!AuthSession.isAuthenticated) {
      return [
        _card(
          'Sign in required',
          'Sign in to view your verified progress and achievements.',
          action: TextButton(
            onPressed: () => context.pushNamed(RouteNames.signIn),
            child: const Text('Sign in'),
          ),
        ),
      ];
    }
    if (_loading) {
      return const [
        Padding(
          padding: EdgeInsets.symmetric(vertical: 48),
          child: Center(child: CircularProgressIndicator()),
        ),
      ];
    }
    if (_snapshot == null) {
      return [
        _card(
          'Could not load',
          _error ?? 'Try again in a moment.',
          action: TextButton(onPressed: _load, child: const Text('Retry')),
        ),
      ];
    }
    final snapshot = _snapshot!;
    final growth = snapshot.growth;
    return [
      if (snapshot.dataStatus == 'empty')
        _card(
          'Nothing verified yet',
          'Progress appears here after you record real actions, goals or outcomes.',
        ),
      if (growth != null) ...[
        Text('Your progress', style: FansivibeTypography.titleLarge),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final metric in growth.metrics)
              Chip(
                label: Text(
                  metric.available
                      ? '${metric.title}: ${metric.count}'
                      : '${metric.title}: unavailable',
                ),
              ),
          ],
        ),
        const SizedBox(height: 16),
        Text(
          'What your records support',
          style: FansivibeTypography.titleLarge,
        ),
        const SizedBox(height: 8),
        for (final domain in growth.domains)
          _row(
            domain.title,
            '${domain.state.replaceAll('_', ' ')} Â· ${domain.evidence}',
          ),
        const SizedBox(height: 16),
        Text('Achievements', style: FansivibeTypography.titleLarge),
        const SizedBox(height: 8),
        for (final achievement in growth.achievements)
          _row(
            achievement.title,
            achievement.qualified
                ? (achievement.achievedDateKnown &&
                          achievement.achievedAt != null
                      ? 'Earned ${achievement.achievedAt!.split('T').first}'
                      : 'Earned Â· date not established')
                : 'Not yet Â· ${achievement.reconciliation}',
            icon: achievement.qualified
                ? Icons.emoji_events
                : Icons.emoji_events_outlined,
          ),
      ],
      if (snapshot.weeklyReview case final review?) ...[
        const SizedBox(height: 16),
        Text('This period', style: FansivibeTypography.titleLarge),
        const SizedBox(height: 4),
        Text(
          '${review.periodLabel} Â· ${review.dataStatus}',
          style: FansivibeTypography.bodyMedium,
        ),
        for (final metric in review.metrics)
          _row(metric.label, '${metric.count} ${metric.countingUnit}'),
      ],
      if (snapshot.qualifiedMilestones.isNotEmpty) ...[
        const SizedBox(height: 16),
        Text('Milestones', style: FansivibeTypography.titleLarge),
        for (final milestone in snapshot.qualifiedMilestones)
          _row(milestone.title, milestone.safeWording),
      ],
    ];
  }

  Widget _row(String title, String detail, {IconData? icon}) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(
          icon ?? Icons.insights_outlined,
          size: 18,
          color: FansivibeColors.primary,
        ),
        const SizedBox(width: 8),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: FansivibeTypography.bodyMedium.copyWith(
                  fontWeight: FontWeight.w700,
                  color: FansivibeColors.onSurface,
                ),
              ),
              Text(detail, style: FansivibeTypography.bodyMedium),
            ],
          ),
        ),
      ],
    ),
  );

  Widget _card(String title, String subtitle, {Widget? action}) => Container(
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
        if (action != null)
          Align(alignment: Alignment.centerRight, child: action),
      ],
    ),
  );
}
