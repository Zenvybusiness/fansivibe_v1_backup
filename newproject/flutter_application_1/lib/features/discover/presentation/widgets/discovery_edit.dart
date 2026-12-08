import 'dart:async';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/discover/data/discover_client.dart';
import 'package:fansivibe/features/discover/data/discover_models.dart';
import 'package:fansivibe/features/discover/data/discover_repository.dart';
import 'package:fansivibe/features/discover/domain/discovery_edit.dart';
import 'package:fansivibe/features/discover/presentation/widgets/existing_user_for_you_widgets.dart';
import 'package:fansivibe/features/discover/presentation/widgets/product_offer_comparison_sheet.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_models.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_panel.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_service.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_models.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_panel.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_service.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_models.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_panel.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_service.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/utils/currency_formatter.dart';

enum _Activity { battle, outfit, budget, reveal }

class _InspirationCardData {
  const _InspirationCardData({
    required this.assetId,
    required this.title,
    required this.subtitle,
    required this.tag,
    required this.semanticLabel,
    required this.presetPieces,
  });

  final String assetId;
  final String title;
  final String subtitle;
  final String tag;
  final String semanticLabel;
  final Map<String, String> presetPieces;
}

const _inspirationCards = [
  _InspirationCardData(
    assetId: 'wp4_inspiration_fusion',
    title: 'Courtyard Fusion',
    subtitle: 'Ivory kurta · charcoal overshirt · loafers',
    tag: 'AI Editorial · Fusion',
    semanticLabel:
        'Indian man in an ivory mandarin-collar kurta under a charcoal linen overshirt with pleated trousers and brown loafers',
    presetPieces: {
      'Top': 'Ivory mandarin kurta',
      'Bottom': 'Navy straight trousers',
      'Footwear': 'Brown loafers',
      'Layer': 'Navy overshirt',
      'Accessory': 'Brown leather watch',
    },
  ),
  _InspirationCardData(
    assetId: 'wp4_inspiration_weekend',
    title: 'Boulevard Smart Casual',
    subtitle: 'Sage knit polo · off-white chinos · suede sneakers',
    tag: 'AI Editorial · Casual',
    semanticLabel:
        'Indian man in a sage-green knit polo, off-white relaxed chinos, leather watch and white suede sneakers',
    presetPieces: {
      'Top': 'Cream crewneck tee',
      'Bottom': 'Off-white relaxed chinos',
      'Footwear': 'Off-white canvas trainers',
      'Layer': 'No layer',
      'Accessory': 'Brown leather watch',
    },
  ),
];

class DiscoveryEdit extends StatefulWidget {
  const DiscoveryEdit({
    super.key,
    required this.repository,
    this.outfitGuidanceServiceFactory,
    this.aestheticGuidanceServiceFactory,
    this.occasionGuidanceServiceFactory,
  });

  final DiscoverRepository repository;
  final OutfitGuidanceService Function()? outfitGuidanceServiceFactory;
  final AestheticGuidanceService Function()? aestheticGuidanceServiceFactory;

  /// Optional K13 occasion-guidance service factory. Production supplies none.
  final OccasionGuidanceService Function()? occasionGuidanceServiceFactory;

  @override
  State<DiscoveryEdit> createState() => _DiscoveryEditState();
}

class _DiscoveryEditState extends State<DiscoveryEdit> {
  final _choices = <String, BattleChoice>{};
  final _outcomeContracts = <String, StyleBattleOutcomeContract>{};
  final _sessionReactions = <String, String>{};
  String? _reactionTarget;
  final _savedDraftLooks = <String>{};

  void _open(_Activity activity, {Map<String, String>? initialOutfitPieces}) {
    final router = GoRouter.maybeOf(context);
    showModalBottomSheet<void>(
      context: context,
      useRootNavigator: true,
      useSafeArea: true,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (context) => _EditSheet(
        activity: activity,
        choices: _choices,
        outcomeContracts: _outcomeContracts,
        sessionReactions: _sessionReactions,
        reactionTarget: _reactionTarget,
        onColorReaction: (target) => _reactionTarget = target,
        savedDraftLooks: _savedDraftLooks,
        initialOutfitPieces: initialOutfitPieces,
        onChoicesChanged: () {
          if (mounted) setState(() {});
        },
        repository: widget.repository,
        outfitGuidanceServiceFactory: widget.outfitGuidanceServiceFactory,
        aestheticGuidanceServiceFactory: widget.aestheticGuidanceServiceFactory,
        occasionGuidanceServiceFactory: widget.occasionGuidanceServiceFactory,
        onReview: router == null
            ? null
            : () {
                Navigator.of(context).pop();
                router.pushNamed(RouteNames.profilePreferences);
              },
      ),
    );
  }

  Widget _buildInspirationCard(
    BuildContext context,
    _InspirationCardData card,
    double width,
  ) {
    final imageSize = width >= 400 ? 640 : 320;
    return Material(
      color: FansivibeColors.surfaceContainer,
      borderRadius: BorderRadius.circular(14),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () =>
            _open(_Activity.outfit, initialOutfitPieces: card.presetPieces),
        child: Container(
          width: width,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: FansivibeColors.outlineVariant),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // 65% visual / 35% content card proportion
              SizedBox(
                height: 210,
                width: double.infinity,
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    Image.asset(
                      'assets/images/${card.assetId}_$imageSize.webp',
                      fit: BoxFit.cover,
                      alignment: Alignment.topCenter,
                      semanticLabel: card.semanticLabel,
                      errorBuilder: (_, _, _) => Container(
                        color: FansivibeColors.surfaceContainerHigh,
                        alignment: Alignment.center,
                        padding: const EdgeInsets.all(12),
                        child: Text(
                          card.title,
                          style: Theme.of(context).textTheme.titleSmall,
                        ),
                      ),
                    ),
                    Positioned(
                      left: 10,
                      top: 10,
                      child: Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
                        ),
                        decoration: BoxDecoration(
                          color: FansivibeColors.surfaceContainerLowest
                              .withValues(alpha: 0.86),
                          borderRadius: BorderRadius.circular(999),
                        ),
                        child: Text(
                          card.tag,
                          style: Theme.of(context).textTheme.labelSmall
                              ?.copyWith(color: FansivibeColors.primary),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      card.title,
                      style: Theme.of(context).textTheme.titleSmall?.copyWith(
                        color: FansivibeColors.onSurface,
                      ),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                    const SizedBox(height: 2),
                    Text(
                      card.subtitle,
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: FansivibeColors.secondary,
                      ),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'Remix in Dream Outfit →',
                      style: Theme.of(context).textTheme.labelSmall?.copyWith(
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

  @override
  Widget build(BuildContext context) {
    final hasSessionPicks = _choices.values.any(
      (c) => c != BattleChoice.skip && c != BattleChoice.neither,
    );
    final exploredCount = _choices.length;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  'THE DISCOVERY EDIT',
                  style: Theme.of(context).textTheme.labelSmall?.copyWith(
                    color: FansivibeColors.primary,
                    letterSpacing: 1.4,
                  ),
                ),
              ),
              if (exploredCount > 0)
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 2,
                  ),
                  decoration: BoxDecoration(
                    color: FansivibeColors.surfaceContainerHigh,
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    '$exploredCount/${styleBattles.length} session picks',
                    style: Theme.of(context).textTheme.labelSmall?.copyWith(
                      color: FansivibeColors.secondary,
                    ),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            'Optional visual tools · browse the feed freely anytime',
            style: Theme.of(
              context,
            ).textTheme.bodySmall?.copyWith(color: FansivibeColors.secondary),
          ),
          const SizedBox(height: 12),
          LayoutBuilder(
            builder: (context, constraints) {
              if (constraints.maxWidth >= 560) {
                final cardWidth = (constraints.maxWidth - 12) / 2;
                return Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _buildInspirationCard(
                      context,
                      _inspirationCards[0],
                      cardWidth,
                    ),
                    const SizedBox(width: 12),
                    _buildInspirationCard(
                      context,
                      _inspirationCards[1],
                      cardWidth,
                    ),
                  ],
                );
              }
              return SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(
                  children: [
                    _buildInspirationCard(context, _inspirationCards[0], 232),
                    const SizedBox(width: 12),
                    _buildInspirationCard(context, _inspirationCards[1], 232),
                  ],
                ),
              );
            },
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              OutlinedButton(
                onPressed: () => _open(_Activity.battle),
                child: const Text('Style Battles'),
              ),
              OutlinedButton(
                onPressed: () => _open(_Activity.outfit),
                child: const Text('Build your dream outfit'),
              ),
              OutlinedButton(
                onPressed: () => _open(_Activity.budget),
                child: const Text('Shop within a budget'),
              ),
              if (hasSessionPicks)
                TextButton(
                  onPressed: () => _open(_Activity.reveal),
                  child: const Text('Style DNA Reveal'),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _EditSheet extends StatefulWidget {
  const _EditSheet({
    required this.activity,
    required this.choices,
    required this.outcomeContracts,
    required this.sessionReactions,
    required this.reactionTarget,
    required this.onColorReaction,
    required this.savedDraftLooks,
    required this.onChoicesChanged,
    required this.repository,
    required this.onReview,
    this.initialOutfitPieces,
    this.outfitGuidanceServiceFactory,
    this.aestheticGuidanceServiceFactory,
    this.occasionGuidanceServiceFactory,
  });

  final _Activity activity;
  final Map<String, BattleChoice> choices;
  final Map<String, StyleBattleOutcomeContract> outcomeContracts;
  final Map<String, String> sessionReactions;
  final String? reactionTarget;
  final ValueChanged<String?> onColorReaction;
  final Set<String> savedDraftLooks;
  final VoidCallback onChoicesChanged;
  final DiscoverRepository repository;
  final VoidCallback? onReview;
  final Map<String, String>? initialOutfitPieces;
  final OutfitGuidanceService Function()? outfitGuidanceServiceFactory;
  final AestheticGuidanceService Function()? aestheticGuidanceServiceFactory;

  /// Optional K13 occasion-guidance service factory. Production supplies none.
  final OccasionGuidanceService Function()? occasionGuidanceServiceFactory;

  @override
  State<_EditSheet> createState() => _EditSheetState();
}

class _EditSheetState extends State<_EditSheet> {
  final _account = AuthSession.authVersion.value;
  final _cap = TextEditingController();
  final _form = GlobalKey<FormState>();
  late final Map<String, String> _pieces;
  OutfitGuidanceService? _outfitGuidanceService;
  AestheticGuidanceService? _aestheticGuidanceService;
  OccasionGuidanceService? _occasionGuidanceService;
  bool _wearIntent = false;
  Future<CompleteLooksDiscoveryResult>? _draftExamples;
  Future<CompleteLooksDiscoveryResult>? _battleInspiration;
  bool _totalMode = false;
  String? _occasion;
  bool _reveal = false;
  String? _reactionTarget;
  late int _pairIndex;
  late _Activity _activeActivity;
  Map<String, String> get _sessionReactions => widget.sessionReactions;
  Future<
    ({
      double cap,
      List<ProductRecommendationItem>? items,
      List<CompleteLook>? looks,
    })?
  >?
  _budget;

  @override
  void initState() {
    super.initState();
    _pieces = <String, String>{
      'Top': 'Pale blue oxford shirt',
      'Bottom': 'Navy straight trousers',
      'Footwear': 'Brown loafers',
      'Layer': 'Beige jacket',
      'Accessory': 'No accessory',
      ...?widget.initialOutfitPieces,
    };
    _activeActivity = widget.activity;
    _outfitGuidanceService = widget.outfitGuidanceServiceFactory?.call();
    _aestheticGuidanceService = widget.aestheticGuidanceServiceFactory?.call();
    _occasionGuidanceService = widget.occasionGuidanceServiceFactory?.call();
    _reactionTarget = widget.reactionTarget;
    _pairIndex = styleBattles.indexWhere(
      (pair) => !widget.choices.containsKey(pair.id),
    );
    _reveal = widget.activity == _Activity.reveal || _pairIndex < 0;
    if (_pairIndex < 0) _pairIndex = 0;
    AuthSession.authVersion.addListener(_authChanged);
  }

  void _authChanged() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_authChanged);
    _outfitGuidanceService?.dispose();
    _aestheticGuidanceService?.dispose();
    _occasionGuidanceService?.dispose();
    _cap.dispose();
    super.dispose();
  }

  Widget _image(
    String id,
    String label, {
    double height = 220,
  }) => LayoutBuilder(
    builder: (context, constraints) => Image.asset(
      'assets/images/wp4_${id}_${constraints.maxWidth >= 400 ? 640 : 320}.webp',
      height: height,
      width: constraints.maxWidth,
      fit: BoxFit.contain,
      semanticLabel: label,
      errorBuilder: (_, _, _) =>
          SizedBox(height: 64, child: Center(child: Text(label))),
    ),
  );

  void _syncBattleContract(StyleBattle pair, BattleChoice choice) {
    final reaction =
        pair.scopedReaction &&
            (_reactionTarget?.startsWith('${pair.id}.') ?? false)
        ? _battleReactionLabel(pair)
        : _sessionReactions[pair.id];
    widget.outcomeContracts[pair.id] = pair.toOutcomeContract(
      choice: choice,
      reactionTag: reaction,
      accountScoped: AuthSession.isAuthenticated,
      authVersion: _account,
    );
  }

  void _choose(StyleBattle pair, BattleChoice choice) {
    setState(() {
      final changed = widget.choices[pair.id] != choice;
      widget.choices[pair.id] = choice;
      _battleInspiration = null;
      if (changed && (_reactionTarget?.startsWith('${pair.id}.') ?? false)) {
        _reactionTarget = null;
        widget.onColorReaction(null);
      }
      if (changed) {
        _sessionReactions.remove(pair.id);
      }
      _syncBattleContract(pair, choice);
    });
    widget.onChoicesChanged();
  }

  String _battleReactionLabel(StyleBattle pair) => switch (pair.id) {
    'color' => 'Love this color',
    'pattern' => 'Like this pattern',
    'silhouette' => 'Prefer this fit',
    _ => 'Like this style',
  };

  DreamOutfitSelectionContract _currentDreamContract() {
    final key = _pieces.values.join(' · ');
    return buildDreamOutfitContract(
      pieces: _pieces,
      wearIntent: _wearIntent,
      savedInSession: widget.savedDraftLooks.contains(key),
      accountScoped: AuthSession.isAuthenticated,
      authVersion: _account,
    );
  }

  List<Widget> _battle() {
    final pair = styleBattles[_pairIndex];
    final choice = widget.choices[pair.id];
    // Stable for this pair and relative to its definition, independent of votes.
    final flip = _pairIndex.isOdd;
    final first = flip ? pair.b : pair.a;
    final second = flip ? pair.a : pair.b;
    final takeaway = choice == null ? null : pair.stylingTakeaway(choice);
    return [
      Text(
        'Style Battles · ${pair.dimension}',
        style: Theme.of(context).textTheme.headlineSmall,
      ),
      const Text('Optional · AI-generated outfit examples'),
      const SizedBox(height: 12),
      Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          for (final (tag, suffix, label) in [
            ('A', flip ? 'b' : 'a', first),
            ('B', flip ? 'a' : 'b', second),
          ])
            Expanded(
              child: Column(
                children: [
                  _image('${pair.id}_$suffix', label),
                  Text('$tag · $label', textAlign: TextAlign.center),
                ],
              ),
            ),
        ],
      ),
      const SizedBox(height: 8),
      Text(pair.evidenceScopeLabel),
      Text(
        'Matched: ${pair.matchedCharacteristics}',
        style: Theme.of(
          context,
        ).textTheme.bodySmall?.copyWith(color: FansivibeColors.secondary),
      ),
      Text(pair.confounds),
      const SizedBox(height: 8),
      Wrap(
        spacing: 8,
        runSpacing: 6,
        children: [
          for (final (label, value) in [
            ('Choose A', flip ? BattleChoice.b : BattleChoice.a),
            ('Choose B', flip ? BattleChoice.a : BattleChoice.b),
            ('Both', BattleChoice.both),
            ('Neither', BattleChoice.neither),
            ('Skip', BattleChoice.skip),
          ])
            ChoiceChip(
              label: Text(label),
              selected: choice == value,
              onSelected: (_) => _choose(pair, value),
            ),
        ],
      ),
      if (choice != null) ...[
        const SizedBox(height: 8),
        Text(switch (choice) {
          BattleChoice.skip => 'Skipped. No preference recorded.',
          BattleChoice.neither => 'Neither look selected for this session.',
          _ => 'For this session · ${pair.direction(choice)}',
        }),
        if (takeaway != null &&
            _sessionReactions[pair.id] != 'Not my style') ...[
          const SizedBox(height: 6),
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: FansivibeColors.surfaceContainer,
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: FansivibeColors.outlineVariant),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(takeaway),
                const SizedBox(height: 6),
                Wrap(
                  spacing: 8,
                  runSpacing: 4,
                  children: [
                    ActionChip(
                      label: const Text('Explore matching catalog looks'),
                      onPressed: () => setState(() {
                        _battleInspiration = widget.repository.getCompleteLooks(
                          limit: 2,
                          targetOccasion: pair.catalogOccasionHint(choice),
                          allowWardrobe: false,
                          includeSynthetic: false,
                        );
                      }),
                    ),
                    ActionChip(
                      label: const Text('Build around this'),
                      onPressed: () => setState(() {
                        _activeActivity = _Activity.outfit;
                      }),
                    ),
                  ],
                ),
                if (_battleInspiration != null)
                  FutureBuilder<CompleteLooksDiscoveryResult>(
                    future: _battleInspiration,
                    builder: (context, snapshot) {
                      if (snapshot.connectionState != ConnectionState.done) {
                        return const Padding(
                          padding: EdgeInsets.only(top: 8),
                          child: LinearProgressIndicator(),
                        );
                      }
                      final looks = snapshot.data?.response?.looks
                          .where((look) => !look.containsSyntheticFixtures)
                          .toList();
                      if (looks == null || looks.isEmpty) {
                        return const Padding(
                          padding: EdgeInsets.only(top: 6),
                          child: Text(
                            'No catalog looks matched right now — continue browsing the feed anytime.',
                          ),
                        );
                      }
                      return Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          for (final look in looks)
                            ListTile(
                              contentPadding: EdgeInsets.zero,
                              dense: true,
                              title: Text(
                                look.slots.values
                                    .map((item) => item.title)
                                    .join(' · '),
                              ),
                              subtitle: Text(look.explanation.summary),
                            ),
                        ],
                      );
                    },
                  ),
              ],
            ),
          ),
        ],
        if (choice == BattleChoice.a || choice == BattleChoice.b)
          Wrap(
            spacing: 8,
            children: [
              FilterChip(
                label: Text(_battleReactionLabel(pair)),
                selected: pair.scopedReaction
                    ? _reactionTarget == '${pair.id}.${choice.name}'
                    : _sessionReactions[pair.id] == _battleReactionLabel(pair),
                onSelected: (selected) => setState(() {
                  if (pair.scopedReaction) {
                    if (selected) _sessionReactions.remove(pair.id);
                    _reactionTarget = selected
                        ? '${pair.id}.${choice.name}'
                        : null;
                    widget.onColorReaction(_reactionTarget);
                  } else if (selected) {
                    _sessionReactions[pair.id] = _battleReactionLabel(pair);
                  } else {
                    _sessionReactions.remove(pair.id);
                  }
                  _syncBattleContract(pair, choice);
                }),
              ),
              FilterChip(
                label: const Text('Not my style'),
                selected: _sessionReactions[pair.id] == 'Not my style',
                onSelected: (selected) => setState(() {
                  if (selected) {
                    _sessionReactions[pair.id] = 'Not my style';
                    if (pair.scopedReaction) {
                      _reactionTarget = null;
                      widget.onColorReaction(null);
                    }
                  } else {
                    _sessionReactions.remove(pair.id);
                  }
                  _syncBattleContract(pair, choice);
                }),
              ),
            ],
          ),
        if (_pairIndex < styleBattles.length - 1)
          TextButton(
            onPressed: () => setState(() {
              _battleInspiration = null;
              final remaining = styleBattles.indexWhere(
                (candidate) => !widget.choices.containsKey(candidate.id),
              );
              if (remaining < 0) {
                _reveal = true;
              } else {
                _pairIndex = remaining;
              }
            }),
            child: const Text('Try another comparison'),
          ),
      ],
      TextButton(
        onPressed: () => setState(() => _reveal = true),
        child: const Text('Reveal my session picks'),
      ),
    ];
  }

  List<Widget> _sessionReveal() {
    final selected = [
      for (final pair in styleBattles)
        if (widget.outcomeContracts[pair.id]?.overallLookSignal
            case final direction?)
          (pair.id, pair.dimension, direction),
    ];
    return [
      Text(
        'Your Discovery direction',
        style: Theme.of(context).textTheme.headlineSmall,
      ),
      const Text(
        'Based on picks in this session. Your profile stays the same.',
      ),
      if (selected.isEmpty)
        const ListTile(title: Text('No outfit direction selected yet.')),
      for (final (pairId, dimension, direction) in selected)
        ListTile(
          title: Text(direction),
          subtitle: Text(
            _sessionReactions[pairId] != null
                ? '$dimension · ${_sessionReactions[pairId]}'
                : dimension,
          ),
          trailing: TextButton(
            onPressed: () {
              setState(() {
                widget.choices.remove(pairId);
                widget.outcomeContracts.remove(pairId);
                _sessionReactions.remove(pairId);
                if (_reactionTarget?.startsWith('$pairId.') ?? false) {
                  _reactionTarget = null;
                  widget.onColorReaction(null);
                }
              });
              widget.onChoicesChanged();
            },
            child: const Text('Disagree'),
          ),
        ),
      if (_reactionTarget case final target?)
        Text(
          target.endsWith('.a')
              ? 'Color highlight: navy overshirt'
              : 'Color highlight: olive overshirt',
        ),
      if (widget.choices.isNotEmpty)
        TextButton(
          onPressed: () {
            setState(() {
              widget.choices.clear();
              widget.outcomeContracts.clear();
              _sessionReactions.clear();
              _reactionTarget = null;
              widget.onColorReaction(null);
            });
            widget.onChoicesChanged();
          },
          child: const Text('Clear session picks'),
        ),
      if (AuthSession.isAuthenticated && widget.onReview != null)
        TextButton(
          onPressed: widget.onReview,
          child: const Text('Review profile preferences'),
        )
      else if (!AuthSession.isAuthenticated)
        const Text(
          'Sign in from Profile to review or save permanent preferences.',
        ),
      TextButton(
        onPressed: () => Navigator.of(context).pop(),
        child: const Text('Back to browsing'),
      ),
    ];
  }

  List<Widget> _outfit() {
    final contract = _currentDreamContract();
    return [
      Text(
        'Build your dream outfit',
        style: Theme.of(context).textTheme.headlineSmall,
      ),
      _image(
        'dream',
        'Pale blue oxford shirt, navy trousers, beige jacket and brown loafers',
      ),
      const Text(
        'AI-generated starting example. Your selections are shown below.',
      ),
      const SizedBox(height: 6),
      Align(
        alignment: Alignment.centerLeft,
        child: Chip(
          label: Text(
            contract.isComplete
                ? 'Illustrative draft · Complete base outfit'
                : 'Incomplete draft · Missing ${contract.missingRequiredSlots.map((s) => s.label.toLowerCase()).join(', ')}',
          ),
        ),
      ),
      for (final entry in dreamOutfitOptions.entries)
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 4),
          child: Row(
            children: [
              SizedBox(
                width: 96,
                child: Text(
                  entry.key,
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: DropdownButton<String>(
                  isExpanded: true,
                  value: _pieces[entry.key],
                  onChanged: (value) {
                    if (value != null) {
                      setState(() {
                        _pieces[entry.key] = value;
                        _draftExamples = null;
                      });
                    }
                  },
                  items: [
                    for (final option in entry.value)
                      DropdownMenuItem(
                        value: option,
                        child: Text(option, overflow: TextOverflow.ellipsis),
                      ),
                  ],
                ),
              ),
            ],
          ),
        ),
      Text(outfitCombinationExplanation(_pieces)),
      const SizedBox(height: 4),
      const Text(
        'Illustrative outfit · Your selected combination. Owned garments are not included, and no stock or prices are implied.',
      ),
      if (!AuthSession.isAuthenticated)
        Padding(
          padding: const EdgeInsets.only(top: 4),
          child: Text(
            'Sign in from Profile to include owned wardrobe garments or save looks permanently.',
            style: Theme.of(
              context,
            ).textTheme.bodySmall?.copyWith(color: FansivibeColors.secondary),
          ),
        ),
      const SizedBox(height: 6),
      Wrap(
        spacing: 8,
        children: [
          FilterChip(
            label: const Text('Save this look'),
            selected: widget.savedDraftLooks.contains(
              _pieces.values.join(' · '),
            ),
            onSelected: (selected) => setState(() {
              final key = _pieces.values.join(' · ');
              if (selected) {
                widget.savedDraftLooks.add(key);
              } else {
                widget.savedDraftLooks.remove(key);
              }
            }),
          ),
          ActionChip(
            label: const Text('More affordable'),
            onPressed: () => setState(() => _activeActivity = _Activity.budget),
          ),
        ],
      ),
      SwitchListTile(
        title: Text(_wearIntent ? 'I’d wear this' : 'Inspiration only'),
        subtitle: const Text('Outfit intent for this draft'),
        value: _wearIntent,
        onChanged: (value) => setState(() => _wearIntent = value),
      ),
      OutlinedButton(
        onPressed: () => setState(() {
          _draftExamples = widget.repository.getCompleteLooks(
            limit: 3,
            targetOccasion: _pieces['Footwear'] == 'Brown loafers'
                ? 'formal'
                : 'casual',
            allowWardrobe: false,
            includeSynthetic: false,
          );
        }),
        child: const Text('See compatible catalog examples'),
      ),
      if (_outfitGuidanceService != null) ...[
        const SizedBox(height: 12),
        OutfitGuidancePanel(
          service: _outfitGuidanceService!,
          title: 'Dream Outfit Guidance',
          subtitle: 'ILLUSTRATIVE DRAFT CHECK',
          allowPinning: false,
          extraLimitations: const [
            'Dream Outfit pieces are illustrative drafts only. No product IDs, ownership, stock, or prices are assigned.',
          ],
          request: OutfitGuidanceRequest(
            sourceContext: 'dream_outfit',
            featureContext: 'discovery_dream_outfit',
            currentItems: [
              for (final entry in _pieces.entries)
                if (entry.value != 'Not selected yet' &&
                    entry.value != 'No layer' &&
                    entry.value != 'No accessory')
                  OutfitItemInput(
                    name: entry.value,
                    role: entry.key.toLowerCase(),
                    category: entry.key.toLowerCase(),
                    source: 'illustrative',
                  ),
            ],
            occasion: _pieces['Footwear'] == 'Brown loafers'
                ? 'formal'
                : 'casual',
          ),
        ),
      ],
      if (_aestheticGuidanceService != null) ...[
        const SizedBox(height: 12),
        AestheticGuidancePanel(
          service: _aestheticGuidanceService!,
          title: 'Dream Outfit Aesthetic Guidance',
          subtitle: 'ILLUSTRATIVE DRAFT CHECK',
          allowPinning: false,
          allowOwnedOnlyToggle: false,
          extraLimitations: const [
            'Dream Outfit pieces are illustrative drafts only. No product IDs, ownership, stock, or prices are assigned.',
          ],
          request: AestheticGuidanceRequest(
            purpose: AestheticPurpose.outfitEvaluation,
            sourceContext: 'dream_outfit',
            items: [
              for (final entry in _pieces.entries)
                if (entry.value != 'Not selected yet' &&
                    entry.value != 'No layer' &&
                    entry.value != 'No accessory')
                  AestheticItemInput(
                    name: entry.value,
                    role: entry.key.toLowerCase(),
                    category: entry.key.toLowerCase(),
                    source: 'illustrative',
                  ),
            ],
            occasion: _pieces['Footwear'] == 'Brown loafers'
                ? 'formal'
                : 'casual',
          ),
        ),
      ],
      if (_occasionGuidanceService != null) ...[
        const SizedBox(height: 12),
        OccasionGuidancePanel(
          service: _occasionGuidanceService!,
          title: 'Dream Outfit Occasion Guidance',
          subtitle: 'ILLUSTRATIVE DRAFT CHECK',
          request: OccasionGuidanceRequest(
            purpose: OccasionPurpose.completeOutfitEvaluation,
            sourceContext: 'dream_outfit',
            occasion: _pieces['Footwear'] == 'Brown loafers'
                ? 'formal'
                : 'casual',
            items: [
              for (final entry in _pieces.entries)
                if (entry.value != 'Not selected yet' &&
                    entry.value != 'No layer' &&
                    entry.value != 'No accessory')
                  OccasionTemporaryItem(
                    name: entry.value,
                    role: entry.key.toLowerCase(),
                    category: entry.key.toLowerCase(),
                    source: 'dream',
                  ),
            ],
          ),
        ),
      ],
      if (_draftExamples != null)
        FutureBuilder<CompleteLooksDiscoveryResult>(
          future: _draftExamples,
          builder: (context, snapshot) {
            if (snapshot.connectionState != ConnectionState.done) {
              return const LinearProgressIndicator();
            }
            final looks = snapshot.data?.response?.looks
                .where(
                  (look) =>
                      !look.containsSyntheticFixtures &&
                      look.slots.values.every(
                        (item) => item.isCatalog && !item.isSyntheticFixture,
                      ),
                )
                .toList();
            if (looks == null || looks.isEmpty) {
              return const Text(
                'No catalog examples are available. Your draft is still here.',
              );
            }
            return Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Catalog combinations for a similar occasion'),
                for (final look in looks)
                  ListTile(
                    title: Text(
                      look.slots.values.map((item) => item.title).join(' · '),
                    ),
                    subtitle: Text(look.explanation.summary),
                  ),
              ],
            );
          },
        ),
    ];
  }

  Future<
    ({
      double cap,
      List<ProductRecommendationItem>? items,
      List<CompleteLook>? looks,
    })?
  >
  _fetchBudget(double cap, bool totalMode) async {
    if (totalMode) {
      final result = await widget.repository.getCompleteLooks(
        maxBudget: cap,
        targetOccasion: _occasion,
        allowWardrobe: false,
        includeSynthetic: false,
      );
      final looks = result.response?.looks;
      if (looks == null) return null;
      return (
        cap: cap,
        items: null,
        looks: [
          for (final look in looks)
            if (verifiedLookSubtotal(look, cap) != null) look,
        ],
      );
    }
    final result = await widget.repository.getForYouRecommendations(
      maxPrice: cap,
      currency: 'INR',
      inStockOnly: true,
      includeSynthetic: false,
      isGuest: !AuthSession.isAuthenticated,
    );
    final items = result.response?.items;
    if (items == null) return null;
    return (
      cap: cap,
      looks: null,
      items: [
        for (final item in items)
          if (!item.isSyntheticFixture &&
              item.availability == true &&
              qualifiesForInrCap(
                price: item.price,
                currency: item.currency,
                cap: cap,
              ))
            item,
      ]..sort((a, b) => a.price!.compareTo(b.price!)),
    );
  }

  Future<void> _openOffers(ProductRecommendationItem item, double cap) async {
    if (AuthSession.authVersion.value != _account) return;
    final activeSearch = _budget;
    if (AuthSession.isAuthenticated &&
        RegExp(
          r'^[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$',
        ).hasMatch(item.id)) {
      unawaited(
        widget.repository.recordEvents([
          DiscoveryEventItem(
            eventId: newDiscoveryEventId(),
            eventType: 'product_click',
            targetType: 'product',
            targetId: item.id,
            surface: 'discovery_budget',
            occurredAt: DateTime.now().toUtc().toIso8601String(),
          ),
        ]),
      );
    }
    final result = await widget.repository.getProductOffers(item.id);
    if (!mounted ||
        AuthSession.authVersion.value != _account ||
        !identical(_budget, activeSearch)) {
      return;
    }
    final response = result.response;
    if (response == null || response.productId != item.id) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Current retailer offers are unavailable.'),
        ),
      );
      return;
    }
    final offers = response.offers
        .where(
          (offer) =>
              offer.availability &&
              offer.inStock &&
              offer.isPriceFresh &&
              offer.lastCheckedAt != null &&
              qualifiesForInrCap(
                price: offer.price,
                currency: offer.currency,
                cap: cap,
              ),
        )
        .toList();
    if (offers.isEmpty || response.isSyntheticFixture) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('No current verified offer fits this cap.'),
        ),
      );
      return;
    }
    showProductOfferComparisonSheet(
      context: context,
      repository: widget.repository,
      initialOffers: offers,
      product: ForYouProductItem.fromRecommendation(item),
      aestheticGuidanceServiceFactory: widget.aestheticGuidanceServiceFactory,
      occasionGuidanceServiceFactory: widget.occasionGuidanceServiceFactory,
    );
  }

  String? _validateCap(String? input) {
    final value = double.tryParse(input?.trim() ?? '');
    return value == null || !value.isFinite || value < 0
        ? 'Enter a valid INR amount.'
        : null;
  }

  List<Widget> _budgetWidgets() => [
    Text(
      'Look expensive for less',
      style: Theme.of(context).textTheme.headlineSmall,
    ),
    const Text(
      'Choose an INR cap for this search. Unknown-price and non-INR items are excluded. Fees and delivery are excluded; check the retailer’s current price before buying.',
    ),
    Form(
      key: _form,
      child: TextFormField(
        controller: _cap,
        keyboardType: const TextInputType.numberWithOptions(decimal: true),
        decoration: const InputDecoration(labelText: 'Maximum price in INR'),
        validator: _validateCap,
        onChanged: (_) {
          if (_budget != null) setState(() => _budget = null);
        },
      ),
    ),
    SwitchListTile(
      title: Text(_totalMode ? 'Outfit subtotal' : 'Individual item price'),
      subtitle: const Text('Choose what your cap applies to'),
      value: _totalMode,
      onChanged: (value) => setState(() {
        _totalMode = value;
        _budget = null;
      }),
    ),
    if (_totalMode)
      Wrap(
        spacing: 8,
        children: [
          for (final (label, code) in [
            ('More casual', 'casual'),
            ('More formal', 'formal'),
          ])
            FilterChip(
              label: Text(label),
              selected: _occasion == code,
              onSelected: (selected) => setState(() {
                _occasion = selected ? code : null;
                _budget = null;
              }),
            ),
        ],
      ),
    FilledButton(
      onPressed: () {
        if (!(_form.currentState?.validate() ?? false)) return;
        final cap = double.parse(_cap.text.trim());
        setState(() {
          _budget = _fetchBudget(cap, _totalMode);
        });
      },
      child: const Text('Search within cap'),
    ),
    if (_budget != null)
      FutureBuilder(
        future: _budget,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const LinearProgressIndicator();
          }
          final result = snapshot.data;
          if (result == null) {
            return const Text(
              'Catalog pricing is unavailable. You can still use the outfit idea below.',
            );
          }
          if (result.items?.isEmpty ?? result.looks?.isEmpty ?? true) {
            return const Text(
              'No verified price matches this cap in the current results.',
            );
          }
          return Column(
            children: [
              for (final item
                  in result.items ?? const <ProductRecommendationItem>[])
                ListTile(
                  title: Text(item.title),
                  subtitle: Text(
                    '${item.category ?? 'Catalog item'} · Check retailer offers',
                  ),
                  trailing: Text(
                    formatPriceOr(
                      item.price,
                      'Price on request',
                      currency: item.currency,
                    ),
                  ),
                  onTap: () => _openOffers(item, result.cap),
                ),
              for (final look in result.looks ?? const <CompleteLook>[])
                ListTile(
                  title: Text(
                    look.slots.values.map((item) => item.title).join(' · '),
                  ),
                  subtitle: Text(
                    'Catalog subtotal ${formatPriceOr(verifiedLookSubtotal(look, result.cap), 'unavailable', currency: look.currency)} · Listed pieces only',
                  ),
                ),
            ],
          );
        },
      ),
    const SizedBox(height: 16),
    _image(
      'budget',
      'Cream tee, dark straight jeans and off-white canvas trainers',
    ),
    const Text(
      'AI-generated example · Try a clean neutral tee, dark denim and plain canvas shoes. The example has no price or stock claim.',
    ),
  ];

  @override
  Widget build(BuildContext context) {
    if (AuthSession.authVersion.value != _account) {
      return const Padding(
        padding: EdgeInsets.all(24),
        child: Text('Your account changed. Close and reopen Discovery.'),
      );
    }
    return FractionallySizedBox(
      heightFactor: 0.88,
      child: ListView(
        padding: const EdgeInsets.all(20),
        children: switch (_activeActivity) {
          _Activity.battle => _reveal ? _sessionReveal() : _battle(),
          _Activity.outfit => _outfit(),
          _Activity.budget => _budgetWidgets(),
          _Activity.reveal => _sessionReveal(),
        },
      ),
    );
  }
}
