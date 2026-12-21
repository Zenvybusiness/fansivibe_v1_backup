import 'package:flutter/material.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_widgets.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_presentation.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/discover/discover.dart';
import 'package:fansivibe/shared/utils/user_session.dart';
import 'package:fansivibe/features/events/data/event_models.dart';
import 'package:fansivibe/features/events/data/events_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/domain/wardrobe_styling_context.dart';
import 'package:fansivibe/features/wardrobe/data/local_wardrobe_repository.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_composition_client.dart';
import 'package:fansivibe/features/wardrobe/domain/wardrobe_collection_insights.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_client.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';
import 'package:fansivibe/features/wardrobe/presentation/ensemble_wear_confirmation_sheet.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';

enum WardrobeExperience { studio, recreate, occasion, saved, insights }

const wardrobeSlots = <String, String>{
  'tops': 'Top',
  'bottoms': 'Bottom',
  'one_piece': 'One-piece',
  'footwear': 'Footwear',
  'outerwear': 'Layer',
  'accessories': 'Accessory',
};
const wardrobeOccasions = <String, String>{
  'Everyday': 'casual',
  'Interview': 'interview',
  'Date': 'date',
  'Wedding': 'wedding',
  'Workplace': 'office',
  'Party': 'party',
};

class WardrobeExperienceScreen extends StatefulWidget {
  const WardrobeExperienceScreen({
    super.key,
    required this.mode,
    required this.items,
    this.initialIds = const [],
    this.occasion = 'Everyday',
    this.client,
    this.initialEventId,
    this.initialWeather,
    this.discoveryLookId,
    this.initialGoal,
    this.initialStylingContext = const WardrobeStylingContext(),
    this.discoverRepository,
    this.repository,
  });
  final WardrobeExperience mode;
  final List<WardrobeItemData> items;
  final List<String> initialIds;
  final String occasion;
  final WardrobeCompositionClient? client;
  final String? initialEventId;
  final String? initialWeather;
  final String? discoveryLookId;
  final String? initialGoal;
  final WardrobeStylingContext initialStylingContext;
  final DiscoverRepository? discoverRepository;
  final WardrobeRepository? repository;
  @override
  State<WardrobeExperienceScreen> createState() => _WardrobeExperienceState();
}

class _WardrobeExperienceState extends State<WardrobeExperienceScreen> {
  late final client = widget.client ?? WardrobeCompositionClient();
  final account = AuthSession.authVersion.value;
  final selected = <String, WardrobeItemData>{};
  final matches = <String, String>{};
  late List<WardrobeItemData> items;
  int refreshGeneration = 0;
  String occasion = 'Everyday';
  String? message;
  Map<String, dynamic>? evaluation;
  Map<String, dynamic>? reference;
  List<Map<String, dynamic>> references = [];
  List<Map<String, dynamic>> suggestions = [];
  Map<String, dynamic>? insight;
  Map<String, dynamic>? outfitUsage;
  bool busy = false, more = false;
  bool saved = false;
  int page = 0, revision = 0;
  String? saveKey;
  Map<String, dynamic>? pendingSaveSnapshot;
  EventItem? event;
  String? linkedEventId;
  String? linkedDiscoveryId;
  String? weather;
  String goal = '';
  bool get current => mounted && account == AuthSession.authVersion.value;
  bool get signedIn => AuthSession.isAuthenticated;
  bool get hasUnavailableSelection => selected.entries.any(
    (entry) => !items.any(
      (item) => item.id == entry.value.id && item.category == entry.key,
    ),
  );
  bool get hasCompleteCore =>
      selected.containsKey('one_piece') ||
      (selected.containsKey('tops') && selected.containsKey('bottoms'));
  @override
  void initState() {
    super.initState();
    items = List.of(widget.items);
    occasion = wardrobeOccasions.containsKey(widget.occasion)
        ? widget.occasion
        : 'Everyday';
    linkedEventId = widget.initialEventId;
    linkedDiscoveryId = widget.discoveryLookId;
    goal = widget.initialGoal ?? '';
    weather =
        const [
          'rain',
          'snow',
          'drizzle',
          'thunderstorm',
        ].contains(widget.initialWeather)
        ? widget.initialWeather
        : null;
    for (final item in items) {
      if (widget.initialIds.contains(item.id) &&
          wardrobeSlots.containsKey(item.category)) {
        selected[item.category] = item;
      }
    }
    AuthSession.authVersion.addListener(_accountChanged);
    LearningService.instance.addListener(_collectionChanged);
    UserSession.profileVersion.addListener(_preferencesChanged);
    UserSession.savedLooksVersion.addListener(_savedChanged);
    if (widget.mode == WardrobeExperience.recreate &&
        widget.discoveryLookId != null &&
        signedIn) {
      openReference(widget.discoveryLookId!, discovery: true);
    } else if (widget.mode == WardrobeExperience.recreate &&
        widget.initialStylingContext.referenceSource == 'saved' &&
        widget.initialStylingContext.referenceId != null &&
        signedIn) {
      openReference(widget.initialStylingContext.referenceId!);
    } else if (widget.mode == WardrobeExperience.saved ||
        widget.mode == WardrobeExperience.recreate) {
      _loadReferences();
    }
    if (widget.mode == WardrobeExperience.insights) _loadInsight();
  }

  void _accountChanged() {
    if (!mounted) return;
    setState(() {
      selected.clear();
      matches.clear();
      references.clear();
      reference = null;
      evaluation = null;
      insight = null;
      outfitUsage = null;
      suggestions.clear();
      message = null;
      revision++;
    });
  }

  void _preferencesChanged() {
    if (!current) return;
    setState(() {
      revision++;
      evaluation = null;
      suggestions.clear();
    });
  }

  void _savedChanged() {
    if (!current || busy) return;
    if (widget.mode == WardrobeExperience.saved ||
        widget.mode == WardrobeExperience.recreate) {
      if (reference == null) _loadReferences();
    }
  }

  void _collectionChanged() {
    if (!current) return;
    final generation = ++refreshGeneration;
    Future<void>(() async {
      if (!current || generation != refreshGeneration) return;
      final WardrobeRepository repo = signedIn
          ? WardrobeRepositoryImpl()
          : LocalWardrobeRepository();
      final collected = <WardrobeItemData>[];
      try {
        for (var page = 1; page <= 100; page++) {
          final batch = await repo.listItems(page: page, pageSize: 100);
          if (!current || generation != refreshGeneration) return;
          collected.addAll(batch);
          if (batch.length < 100) break;
        }
      } catch (_) {
        if (current && generation == refreshGeneration) {
          setState(
            () => message =
                'Collection refresh failed. Existing selections are retained.',
          );
        }
        return;
      }
      if (!current || generation != refreshGeneration) return;
      setState(() {
        items = collected;
        revision++;
        evaluation = null;
        suggestions.clear();
        // Keep selected records visible until the customer removes or replaces them.
        for (final entry in selected.entries.toList()) {
          final latest = collected
              .where((i) => i.id == entry.value.id)
              .firstOrNull;
          if (latest != null) selected[entry.key] = latest;
        }
      });
    });
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_accountChanged);
    LearningService.instance.removeListener(_collectionChanged);
    UserSession.profileVersion.removeListener(_preferencesChanged);
    UserSession.savedLooksVersion.removeListener(_savedChanged);
    super.dispose();
  }

  void changed() {
    revision++;
    saved = false;
    evaluation = null;
    suggestions.clear();
    saveKey = null;
    pendingSaveSnapshot = null;
    message = null;
  }

  Future<void> pick(String slot) async {
    final choices = items.where((i) => i.category == slot).toList();
    final item = await showModalBottomSheet<WardrobeItemData>(
      context: context,
      useSafeArea: true,
      isScrollControlled: true,
      builder: (ctx) => SafeArea(
        child: ListView(
          shrinkWrap: true,
          children: [
            ListTile(title: Text('Select ${wardrobeSlots[slot]!}')),
            if (choices.isEmpty)
              const ListTile(title: Text('No owned garments in this slot.')),
            for (final i in choices)
              ListTile(
                leading: _photo(i),
                title: Text(i.name),
                subtitle: Text(
                  i.color + (i.material == null ? '' : ' · ${i.material!}'),
                ),
                onTap: () => Navigator.pop(ctx, i),
              ),
          ],
        ),
      ),
    );
    if (current && item != null) {
      setState(() {
        selected[slot] = item;
        changed();
      });
    }
  }

  Widget _photo(WardrobeItemData i) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(8),
      child: SizedBox(
        width: 56,
        height: 64,
        child: WardrobeItemImage(item: i, fit: BoxFit.contain),
      ),
    );
  }

  void cycleSlot(String slot, int direction) {
    final choices = items.where((i) => i.category == slot).toList();
    if (choices.isEmpty) return;
    final index = choices.indexWhere((i) => i.id == selected[slot]?.id);
    setState(() {
      selected[slot] = choices[(index + direction) % choices.length];
      changed();
    });
  }

  Future<void> pickEvent() async {
    setState(() {
      busy = true;
      message = null;
    });
    final result = await EventsRepositoryImpl().listEvents(pageSize: 100);
    if (!mounted || !current) return;
    setState(() {
      busy = false;
    });
    if (result == null) {
      setState(() => message = 'Events unavailable. Please retry.');
      return;
    }
    if (result.items.isEmpty) {
      setState(() => message = 'No upcoming events found.');
      return;
    }
    final choice = await showModalBottomSheet<EventItem>(
      context: context,
      useSafeArea: true,
      builder: (ctx) => ListView(
        children: [
          const ListTile(title: Text('Choose an event')),
          for (final e in result.items)
            ListTile(
              title: Text(e.title),
              subtitle: Text(e.displayDate),
              onTap: () => Navigator.pop(ctx, e),
            ),
        ],
      ),
    );
    if (current && choice != null) {
      setState(() {
        event = choice;
        linkedEventId = choice.id;
        changed();
      });
    }
  }

  Future<void> openStylist() async {
    final stylingContext = WardrobeStylingContext(
      requiredItemIds: selected.values.map((item) => item.id).toList(),
      occasion: wardrobeOccasions[occasion],
      eventId: linkedEventId,
      eventTitle:
          event?.title ??
          (linkedEventId == widget.initialStylingContext.eventId
              ? widget.initialStylingContext.eventTitle
              : null),
      weatherContext: weather,
      stylingGoal: goal.isEmpty ? null : goal,
      referenceId:
          linkedDiscoveryId ??
          (widget.initialStylingContext.referenceSource == 'saved'
              ? widget.initialStylingContext.referenceId
              : null),
      referenceSource: linkedDiscoveryId != null
          ? 'discovery'
          : (widget.initialStylingContext.referenceSource == 'saved'
                ? 'saved'
                : null),
      returnDestination:
          widget.initialStylingContext.returnDestination ?? RouteNames.wardrobe,
    );
    await context.pushNamed(
      RouteNames.buildOutfit,
      extra: stylingContext.toRouteExtra(),
    );
  }

  Future<void> evaluate() async {
    final r = revision;
    setState(() {
      busy = true;
      message = null;
    });
    final result = await client.evaluate(
      selected.values.map((i) => i.id).toList(),
      wardrobeOccasions[occasion]!,
      weather,
      eventId: linkedEventId,
      discoveryLookId: linkedDiscoveryId,
      stylingGoal: goal.trim(),
    );
    if (!mounted || !current) return;
    setState(() {
      busy = false;
      if (r == revision) {
        evaluation = result;
        if (result == null) message = 'Evaluation unavailable. Please retry.';
      }
    });
  }

  Future<void> save() async {
    setState(() {
      busy = true;
      message = null;
    });
    var snapshot = pendingSaveSnapshot ?? evaluation?['snapshot'];
    if (snapshot is! Map<String, dynamic>) {
      final result = await client.evaluate(
        selected.values.map((i) => i.id).toList(),
        wardrobeOccasions[occasion]!,
        weather,
        eventId: linkedEventId,
        discoveryLookId: linkedDiscoveryId,
        stylingGoal: goal.trim(),
      );
      if (!mounted || !current) return;
      snapshot = result?['snapshot'];
      if (snapshot is! Map<String, dynamic>) {
        setState(() => busy = false);
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text(
              'Unable to prepare this outfit for saving. Please retry.',
            ),
          ),
        );
        return;
      }
      evaluation = result;
    }
    saveKey ??= newOutfitBuilderIdempotencyKey();
    pendingSaveSnapshot = snapshot;
    final ok = await client.save(snapshot, saveKey!);
    if (!mounted || !current) return;
    if (ok) UserSession.notifySavedLooksChanged();
    setState(() {
      busy = false;
      message = null;
      if (ok) {
        evaluation = null;
        pendingSaveSnapshot = null;
        saved = true;
      }
    });
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(ok ? 'Outfit saved.' : 'Save failed. Retry safely.'),
      ),
    );
  }

  Future<void> suggest() async {
    final r = revision;
    setState(() {
      busy = true;
      message = null;
    });
    final result = await OutfitBuilderClient().composeOutfits(
      occasion: wardrobeOccasions[occasion],
      weatherContext: weather,
      query: goal.trim().isEmpty ? null : goal.trim(),
      requiredItemIds: selected.values.map((i) => i.id).toList(),
      limit: 3,
    );
    if (!mounted || !current) return;
    setState(() {
      busy = false;
      if (r == revision) {
        suggestions = [
          for (final c
              in result.composition?.candidates ?? const <OutfitCandidate>[])
            {'ids': c.components.map((i) => i.id).toList(), 'title': c.title},
        ];
        if (suggestions.isEmpty) {
          message = result.noneAvailable
              ? 'There are not enough compatible owned garments for these selections.'
              : 'Suggestions unavailable. Please retry.';
        }
      }
    });
  }

  void useIds(List<String> ids) {
    final byId = {for (final i in items) i.id: i};
    for (final id in ids) {
      final i = byId[id];
      if (i != null &&
          wardrobeSlots.containsKey(i.category) &&
          (!selected.containsKey(i.category) ||
              selected[i.category]!.id == id)) {
        selected[i.category] = i;
      }
    }
  }

  Future<void> _loadReferences({bool next = false}) async {
    if (!signedIn) return;
    setState(() {
      busy = true;
      message = null;
    });
    final result = await client.references(next ? page + 1 : 1);
    if (!mounted || !current) return;
    setState(() {
      busy = false;
      if (result == null) {
        message = 'Saved looks unavailable. Please retry.';
        return;
      }
      final rows = (result['items'] as List).cast<Map<String, dynamic>>();
      references = next ? [...references, ...rows] : rows;
      page = next ? page + 1 : 1;
      more = result['hasMore'] == true;
    });
  }

  Future<void> openReference(String id, {bool discovery = false}) async {
    setState(() {
      busy = true;
      message = null;
    });
    final result = discovery
        ? await client.discoveryMatches(id)
        : await client.matches(id);
    if (!mounted || !current) return;
    setState(() {
      busy = false;
      reference = result;
      matches.clear();
      if (result == null) message = 'Reference unavailable. Please retry.';
    });
  }

  Future<void> pickDiscovery() async {
    setState(() {
      busy = true;
      message = null;
    });
    final result = await (widget.discoverRepository ?? DiscoverRepositoryImpl())
        .getCompleteLooks(
          limit: 50,
          allowWardrobe: false,
          includeSynthetic: false,
        );
    if (!mounted || !current) return;
    final looks =
        result.response?.looks
            .where(
              (look) =>
                  !look.containsSyntheticFixtures &&
                  look.slots.isNotEmpty &&
                  look.slots.values.every(
                    (slot) => slot.isCatalog && !slot.isSyntheticFixture,
                  ),
            )
            .toList() ??
        <CompleteLook>[];
    setState(() {
      busy = false;
      if (!result.isSuccess) {
        message = 'Discovery is unavailable. Please retry.';
      } else if (looks.isEmpty) {
        message = 'No eligible Discovery references are available.';
      }
    });
    if (looks.isEmpty) return;
    final id = await showModalBottomSheet<String>(
      context: context,
      useSafeArea: true,
      isScrollControlled: true,
      builder: (ctx) => ListView(
        children: [
          const ListTile(title: Text('Discovery references')),
          for (final look in looks)
            ListTile(
              title: Text(look.slots.values.map((s) => s.title).join(' · ')),
              subtitle: Text(look.lookId),
              onTap: () => Navigator.pop(ctx, look.lookId),
            ),
        ],
      ),
    );
    if (mounted && current && id != null) {
      await openReference(id, discovery: true);
    }
  }

  Future<void> openStudio(
    List<String> ids, {
    String? selectedOccasion,
    String? eventId,
    String? initialWeather,
    String? discoveryLookId,
    String? initialGoal,
    WardrobeStylingContext? stylingContext,
  }) async {
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => WardrobeExperienceScreen(
          mode: WardrobeExperience.studio,
          items: items,
          initialIds: ids,
          client: client,
          occasion: selectedOccasion ?? occasion,
          initialEventId: eventId,
          initialWeather: initialWeather,
          discoveryLookId: discoveryLookId,
          initialGoal: initialGoal,
          initialStylingContext: stylingContext ?? widget.initialStylingContext,
        ),
      ),
    );
    if (current && widget.mode == WardrobeExperience.saved) _loadReferences();
  }

  Future<void> removeSaved(String id) async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Remove saved outfit?'),
        content: const Text('Remove this outfit from your saved collection?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: TextButton.styleFrom(foregroundColor: FansivibeColors.error),
            child: const Text('Remove'),
          ),
        ],
      ),
    );
    if (!mounted || !current || confirm != true) return;
    setState(() => busy = true);
    final ok = await client.deleteSaved(id);
    if (!mounted || !current) return;
    setState(() {
      busy = false;
      if (ok) {
        reference = null;
      } else {
        message = 'Removal failed. Please retry.';
      }
    });
    if (ok) {
      UserSession.notifySavedLooksChanged();
    }
  }

  Future<void> _loadInsight() async {
    if (!signedIn) return;
    setState(() {
      busy = true;
      message = null;
    });
    try {
      final results = await Future.wait<Object?>([
        (widget.repository ?? WardrobeRepositoryImpl()).getWearSummary(),
        client.outfitUsage(),
      ]);
      if (!mounted || !current) return;
      final summary = results[0] as WearSummary?;
      setState(() {
        busy = false;
        insight = summary == null
            ? null
            : {
                'total': summary.totalWears,
                'counts': summary.wearCounts,
                'most': summary.mostWornItemIds,
                'unworn': summary.unwornItemIds,
              };
        outfitUsage = results[1] as Map<String, dynamic>?;
        if (summary == null) message = 'Wear data unavailable. Please retry.';
      });
    } catch (_) {
      if (current) {
        setState(() {
          busy = false;
          message = 'Wear data unavailable. Please retry.';
        });
      }
    }
  }

  Widget studio() => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      const Text('Build an outfit from your clothes.'),
      const SizedBox(height: 6),
      Text(
        '${selected.length} selected ${selected.length == 1 ? 'piece' : 'pieces'}',
        style: Theme.of(context).textTheme.bodySmall,
      ),
      const SizedBox(height: 10),
      Text('Occasion', style: Theme.of(context).textTheme.labelMedium),
      DropdownButton<String>(
        value: occasion,
        isExpanded: true,
        items: [
          for (final o in wardrobeOccasions.keys)
            DropdownMenuItem(value: o, child: Text(o)),
        ],
        onChanged: busy
            ? null
            : (v) => setState(() {
                occasion = v!;
                event = null;
                linkedEventId = null;
                changed();
              }),
      ),
      const SizedBox(height: 8),
      for (final slot in wardrobeSlots.keys)
        Card(
          margin: const EdgeInsets.only(bottom: 10),
          elevation: 0,
          color: FansivibeColors.surfaceContainerLowest,
          shape: RoundedRectangleBorder(
            borderRadius: FansivibeRadius.baseBorder,
            side: const BorderSide(color: FansivibeColors.outlineVariant),
          ),
          child: Column(
            children: [
              ListTile(
                contentPadding: const EdgeInsets.symmetric(horizontal: 12),
                leading: SizedBox(
                  width: 64,
                  height: 76,
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(8),
                    child: selected[slot] == null
                        ? WardrobeIllustration(
                            category: slot,
                            color: FansivibeColors.secondary,
                            padding: 5,
                          )
                        : WardrobeItemImage(
                            item: selected[slot]!,
                            fit: BoxFit.contain,
                          ),
                  ),
                ),
                title: Text(wardrobeSlots[slot]!),
                subtitle: Text(
                  selected[slot] == null
                      ? (slot == 'outerwear' || slot == 'accessories'
                            ? 'Optional'
                            : 'Select a garment')
                      : !items.any(
                          (item) =>
                              item.id == selected[slot]!.id &&
                              item.category == slot,
                        )
                      ? 'Unavailable · replace or remove'
                      : [
                          selected[slot]!.name,
                          selected[slot]!.color,
                          if (selected[slot]!.material != null)
                            selected[slot]!.material!,
                        ].join(' · '),
                ),
                trailing: TextButton(
                  onPressed: busy ? null : () => pick(slot),
                  child: Text(selected.containsKey(slot) ? 'Replace' : 'Add'),
                ),
              ),
              if (selected.containsKey(slot))
                Wrap(
                  alignment: WrapAlignment.center,
                  children: [
                    IconButton(
                      tooltip: 'Previous ${wardrobeSlots[slot]}',
                      onPressed: busy ? null : () => cycleSlot(slot, -1),
                      icon: const Icon(Icons.chevron_left),
                    ),
                    TextButton(
                      onPressed: busy
                          ? null
                          : () => setState(() {
                              selected.remove(slot);
                              changed();
                            }),
                      child: const Text('Remove'),
                    ),
                    IconButton(
                      tooltip: 'Next ${wardrobeSlots[slot]}',
                      onPressed: busy ? null : () => cycleSlot(slot, 1),
                      icon: const Icon(Icons.chevron_right),
                    ),
                  ],
                ),
            ],
          ),
        ),
      const SizedBox(height: 10),
      ExpansionTile(
        key: const ValueKey('wardrobe-studio-context'),
        title: const Text('Event, weather and styling goal'),
        initiallyExpanded:
            linkedDiscoveryId != null ||
            linkedEventId != null ||
            weather != null ||
            goal.isNotEmpty,
        children: [
          if (linkedDiscoveryId != null)
            ListTile(
              title: const Text('Discovery inspiration linked'),
              subtitle: Text(linkedDiscoveryId!),
              trailing: IconButton(
                onPressed: busy
                    ? null
                    : () => setState(() {
                        linkedDiscoveryId = null;
                        changed();
                      }),
                icon: const Icon(Icons.close),
              ),
            ),
          if (signedIn) ...[
            if (linkedEventId != null)
              ListTile(
                title: Text(event?.title ?? 'Linked event'),
                subtitle: event == null ? null : Text(event!.displayDate),
                trailing: IconButton(
                  onPressed: busy
                      ? null
                      : () => setState(() {
                          event = null;
                          linkedEventId = null;
                          changed();
                        }),
                  icon: const Icon(Icons.close),
                ),
              ),
            TextButton(
              onPressed: busy ? null : pickEvent,
              child: const Text('Link an existing event'),
            ),
          ],
          DropdownButton<String>(
            value: weather ?? 'unknown',
            isExpanded: true,
            items: [
              for (final value in [
                'unknown',
                'rain',
                'snow',
                'drizzle',
                'thunderstorm',
              ])
                DropdownMenuItem(value: value, child: Text('Weather · $value')),
            ],
            onChanged: busy
                ? null
                : (value) => setState(() {
                    weather = value == 'unknown' ? null : value;
                    changed();
                  }),
          ),
          TextFormField(
            initialValue: goal,
            enabled: !busy,
            maxLength: 500,
            decoration: const InputDecoration(
              labelText: 'Styling goal (optional)',
            ),
            onChanged: (value) => setState(() {
              goal = value;
              changed();
            }),
          ),
        ],
      ),
      const SizedBox(height: 10),
      if (!hasCompleteCore)
        const Text(
          'A top and bottom, or a one-piece garment, are needed for a complete combination.',
        ),
      if (hasUnavailableSelection)
        const Text(
          'A selected garment is no longer available. Replace or remove it to continue.',
        ),
      if (!signedIn)
        const Text(
          'Sign in to evaluate and save. Local selections remain in this screen.',
        ),
      FilledButton(
        onPressed:
            busy || !signedIn || selected.isEmpty || hasUnavailableSelection
            ? null
            : evaluate,
        child: const Text('Evaluate selection'),
      ),
      OutlinedButton(
        onPressed: busy || !signedIn || hasUnavailableSelection
            ? null
            : suggest,
        child: const Text('Find suggestions with selected garments'),
      ),
      if (signedIn)
        OutlinedButton(
          onPressed: busy || hasUnavailableSelection ? null : openStylist,
          child: const Text('Request AI Stylist assistance'),
        ),
      if (evaluation != null) ...[
        Text(
          evaluation!['complete'] == true
              ? 'Complete combination'
              : 'Incomplete draft',
        ),
        for (final reason in (evaluation!['reasons'] as List? ?? []))
          Text(reason.toString()),
      ],
      if (signedIn && hasCompleteCore)
        FilledButton(
          onPressed: busy || saved || hasUnavailableSelection ? null : save,
          child: Text(saved ? 'Outfit saved' : 'Save outfit'),
        ),
      for (final s in suggestions)
        ListTile(
          title: Text(s['title'].toString()),
          subtitle: const Text('Review before adding'),
          trailing: TextButton(
            onPressed: () => setState(() {
              useIds((s['ids'] as List).cast<String>());
              changed();
            }),
            child: const Text('Use suggestion'),
          ),
        ),
    ],
  );

  List<Map<String, dynamic>> components(Map<String, dynamic> row) {
    final snapshot = row['snapshot'];
    if (snapshot is! Map || snapshot['components'] is! List) return [];
    return (snapshot['components'] as List)
        .whereType<Map<String, dynamic>>()
        .map((m) => Map<String, dynamic>.from(m))
        .toList();
  }

  List<WardrobeItemData> available(Map<String, dynamic> row) {
    final ids = components(row).map((c) => c['id']).toSet();
    return items.where((i) => ids.contains(i.id)).toList();
  }

  Future<void> wear(Map<String, dynamic> row) async {
    final garments = available(row);
    if (garments.length != components(row).length || garments.isEmpty) {
      setState(
        () => message = 'Replace unavailable garments before recording wear.',
      );
      return;
    }
    final result = await showEnsembleWearConfirmationSheet(
      context: context,
      outfitTitle: row['title'].toString(),
      garments: [
        for (final i in garments)
          EnsembleWearGarment(
            id: i.id,
            name: i.name,
            category: i.category,
            color: i.color,
            material: i.material,
          ),
      ],
    );
    if (current && result != null) setState(() => message = 'Wear recorded.');
  }

  Widget savedDetail(Map<String, dynamic> row) {
    final live = available(row);
    final ids = live.map((i) => i.id).toList();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        snapshotStrip(components(row)),
        const SizedBox(height: 12),
        Text(
          row['title'].toString(),
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const Text('Historical snapshot'),
        for (final c in components(row))
          ListTile(
            title: Text(c['name'].toString()),
            subtitle: Text(
              ids.contains(c['id'])
                  ? 'Currently available'
                  : 'Unavailable or archived',
            ),
          ),
        FilledButton(
          onPressed: busy
              ? null
              : () {
                  final snapshot = row['snapshot'] as Map<String, dynamic>;
                  final code = snapshot['selectedOccasion'];
                  final label = wardrobeOccasions.keys
                      .where((k) => wardrobeOccasions[k] == code)
                      .firstOrNull;
                  final eventContext = snapshot['eventContext'];
                  final inspiration = snapshot['inspirationReference'];
                  openStudio(
                    ids,
                    stylingContext: WardrobeStylingContext(
                      referenceId: row['id'] as String?,
                      referenceSource: row['id'] == null ? null : 'saved',
                      returnDestination:
                          widget.initialStylingContext.returnDestination,
                    ),
                    selectedOccasion: label,
                    initialGoal: snapshot['stylingGoal'] is String
                        ? snapshot['stylingGoal'] as String
                        : null,
                    discoveryLookId:
                        inspiration is Map<String, dynamic> &&
                            inspiration['source'] == 'discovery_complete_look'
                        ? inspiration['id'] as String?
                        : null,
                    initialWeather: snapshot['weatherContext'] is String
                        ? snapshot['weatherContext'] as String
                        : null,
                    eventId: eventContext is Map<String, dynamic>
                        ? eventContext['id'] as String?
                        : null,
                  );
                },
          child: const Text('Reuse or customize'),
        ),
        OutlinedButton(
          onPressed: busy ? null : () => wear(row),
          child: const Text('Record wear'),
        ),
        TextButton(
          onPressed: busy ? null : () => removeSaved(row['id'].toString()),
          style: TextButton.styleFrom(foregroundColor: FansivibeColors.error),
          child: const Text('Remove saved outfit'),
        ),
        TextButton(
          onPressed: () => setState(() {
            reference = null;
            message = null;
          }),
          child: const Text('Back to saved outfits'),
        ),
      ],
    );
  }

  Widget snapshotStrip(List<Map<String, dynamic>> parts) => SizedBox(
    height: 92,
    child: ListView.separated(
      scrollDirection: Axis.horizontal,
      itemCount: parts.length,
      separatorBuilder: (_, __) => const SizedBox(width: 8),
      itemBuilder: (_, index) {
        final part = parts[index];
        final owned = items.where((i) => i.id == part['id']).firstOrNull;
        return ClipRRect(
          borderRadius: BorderRadius.circular(10),
          child: SizedBox(
            width: 76,
            child: owned != null
                ? WardrobeItemImage(item: owned, fit: BoxFit.contain)
                : WardrobeIllustration(
                    category: part['category']?.toString() ?? '',
                    color: wardrobeSwatchFor(part['color']?.toString() ?? ''),
                    padding: 6,
                  ),
          ),
        );
      },
    ),
  );

  void selectReference(String key, String slot, String id) {
    final otherSlotSelected = matches.entries.any(
      (entry) =>
          entry.key != key &&
          items.any((item) => item.id == entry.value && item.category == slot),
    );
    if (otherSlotSelected) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Clear the other selection in this slot first.'),
        ),
      );
      return;
    }
    setState(() => matches[key] = id);
  }

  Widget referenceDetail() {
    final reqs = (reference!['requirements'] as List? ?? [])
        .cast<Map<String, dynamic>>();
    final byId = {for (final i in items) i.id: i};
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text('Choose owned pieces to recreate this reference.'),
        const SizedBox(height: 12),
        snapshotStrip(
          reqs
              .map((r) => (r['reference'] as Map).cast<String, dynamic>())
              .toList(),
        ),
        const SizedBox(height: 12),
        Text(
          reference!['title'].toString(),
          style: Theme.of(context).textTheme.titleLarge,
        ),
        Text(
          reference!['source'] == 'discovery_complete_look'
              ? 'Source · Discovery · ${reference!['id']}'
              : 'Source · Saved outfit',
        ),
        Text('Coverage: ${matches.length} / ${reqs.length}'),
        const SizedBox(height: 6),
        LinearProgressIndicator(
          value: reqs.isEmpty ? 0 : matches.length / reqs.length,
        ),
        for (final req in reqs) ...[
          Builder(
            builder: (_) {
              final ref = req['reference'] as Map<String, dynamic>;
              final slot = ref['category'].toString();
              final key = reqs.indexOf(req).toString();
              final options = (req['matches'] as List)
                  .cast<Map<String, dynamic>>()
                  .where((m) => byId.containsKey(m['id']))
                  .toList();
              return Card(
                elevation: 0,
                color: FansivibeColors.surfaceContainerLowest,
                shape: RoundedRectangleBorder(
                  borderRadius: FansivibeRadius.baseBorder,
                  side: const BorderSide(color: FansivibeColors.outlineVariant),
                ),
                child: Column(
                  children: [
                    ListTile(
                      title: Text('Reference · ${ref['name']}'),
                      subtitle: Text(wardrobeSlots[slot] ?? slot),
                    ),
                    if (options.isEmpty)
                      const ListTile(title: Text('Missing owned piece')),
                    for (final option in options)
                      ListTile(
                        leading: _photo(byId[option['id']]!),
                        title: Text(byId[option['id']]!.name),
                        subtitle: Text(
                          option['kind'] == 'recorded_match'
                              ? (ref['material'] != null &&
                                        byId[option['id']]!.material != null &&
                                        ref['material']
                                                .toString()
                                                .toLowerCase() ==
                                            byId[option['id']]!.material!
                                                .toLowerCase()
                                    ? 'Recorded color and material match'
                                    : 'Recorded garment match')
                              : 'Owned alternative',
                        ),
                        trailing: Icon(
                          matches[key] == option['id']
                              ? Icons.check_circle
                              : Icons.circle_outlined,
                        ),
                        onTap: () =>
                            selectReference(key, slot, option['id'].toString()),
                      ),
                    if (matches.containsKey(key))
                      TextButton(
                        onPressed: () => setState(() => matches.remove(key)),
                        child: const Text('Clear selection'),
                      ),
                  ],
                ),
              );
            },
          ),
        ],
        FilledButton(
          onPressed: matches.isEmpty
              ? null
              : () => openStudio(
                  matches.values.toList(),
                  discoveryLookId:
                      reference!['source'] == 'discovery_complete_look'
                      ? reference!['id'] as String
                      : null,
                ),
          child: const Text('Recreate using my clothes'),
        ),
        TextButton(
          onPressed: () => setState(() {
            reference = null;
            matches.clear();
          }),
          child: const Text('Back to references'),
        ),
      ],
    );
  }

  Widget lists() {
    if (!signedIn) return const Text('Sign in to access saved outfits.');
    if (reference != null) {
      return widget.mode == WardrobeExperience.saved
          ? savedDetail(reference!)
          : referenceDetail();
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (widget.mode == WardrobeExperience.recreate)
          const Text('Choose a saved outfit or Discovery look as inspiration.'),
        if (widget.mode == WardrobeExperience.recreate)
          OutlinedButton(
            onPressed: busy ? null : pickDiscovery,
            child: const Text('Browse Discovery references'),
          ),
        if (widget.mode == WardrobeExperience.recreate)
          OutlinedButton(
            onPressed: () => context.pushNamed(RouteNames.scanOutfit),
            child: const Text('Open outfit scanner'),
          ),
        if (!busy && references.isEmpty && message == null)
          const Text('No saved outfits yet.'),
        for (final row in references)
          Card(
            clipBehavior: Clip.antiAlias,
            elevation: 0,
            color: FansivibeColors.surfaceContainerLowest,
            shape: RoundedRectangleBorder(
              borderRadius: FansivibeRadius.baseBorder,
              side: const BorderSide(color: FansivibeColors.outlineVariant),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(12, 12, 12, 0),
                  child: snapshotStrip(components(row)),
                ),
                ListTile(
                  title: Text(row['title'].toString()),
                  subtitle: Text(
                    [
                      (row['snapshot'] as Map?)?['selectedOccasion']
                              ?.toString() ??
                          'Saved outfit',
                      if (components(row).isNotEmpty)
                        '${available(row).length} of ${components(row).length} pieces available',
                    ].join(' · '),
                  ),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: busy
                      ? null
                      : () {
                          if (widget.mode == WardrobeExperience.saved) {
                            setState(() {
                              reference = row;
                              message = null;
                            });
                          } else {
                            openReference(row['id'].toString());
                          }
                        },
                ),
              ],
            ),
          ),
        if (more)
          TextButton(
            onPressed: busy ? null : () => _loadReferences(next: true),
            child: const Text('Load more'),
          ),
        if (message != null)
          TextButton(
            onPressed: busy ? null : () => _loadReferences(),
            child: const Text('Reload saved outfits'),
          ),
      ],
    );
  }

  Widget _insightMetric(String value, String label) => Expanded(
    child: Container(
      constraints: const BoxConstraints(minHeight: 92),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLowest,
        borderRadius: FansivibeRadius.baseBorder,
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            value,
            style: Theme.of(context).textTheme.headlineMedium?.copyWith(
              color: FansivibeColors.primary,
            ),
          ),
          Text(label, style: Theme.of(context).textTheme.bodySmall),
        ],
      ),
    ),
  );

  Widget insights() {
    final wearCounts = insight?['counts'] as Map<String, int>?;
    final facts = WardrobeCollectionInsights(items, wearCounts);
    final counts = facts.categories;
    final ranked = facts.ranked;
    final maxWear = ranked.isEmpty ? 0 : (wearCounts![ranked.first.id] ?? 0);
    final unrecordedIds = insight?['unworn'] as List?;
    final unrecorded = unrecordedIds == null
        ? <WardrobeItemData>[]
        : items.where((item) => unrecordedIds.contains(item.id)).toList();
    final text = Theme.of(context).textTheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text('Your collection and recorded wear', style: text.bodyMedium),
        const SizedBox(height: 12),
        Row(
          children: [
            _insightMetric('${items.length}', 'Garments'),
            const SizedBox(width: 8),
            _insightMetric(
              insight == null ? '—' : '${insight!['total']}',
              'Garment wears',
            ),
            const SizedBox(width: 8),
            _insightMetric(
              outfitUsage == null ? '—' : '${outfitUsage!['outfitWearGroups']}',
              'Outfit wears',
            ),
          ],
        ),
        if (outfitUsage != null && outfitUsage!['complete'] != true)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(
              'Outfit wear count is a partial result.',
              style: text.bodySmall,
            ),
          ),
        const SizedBox(height: 20),
        Text('Collection by category', style: text.titleLarge),
        const SizedBox(height: 8),
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: FansivibeColors.surfaceContainerLowest,
            borderRadius: FansivibeRadius.baseBorder,
            border: Border.all(color: FansivibeColors.outlineVariant),
          ),
          child: Column(
            children: [
              if (counts.isEmpty) const Text('No garments recorded yet.'),
              for (final entry in counts.entries)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Semantics(
                    label:
                        '${wardrobeSlots[entry.key] ?? entry.key}: ${entry.value} of ${items.length} garments',
                    child: Column(
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: Text(
                                wardrobeSlots[entry.key] ?? entry.key,
                              ),
                            ),
                            Text('${entry.value}'),
                          ],
                        ),
                        const SizedBox(height: 5),
                        LinearProgressIndicator(
                          value: items.isEmpty ? 0 : entry.value / items.length,
                          minHeight: 7,
                          borderRadius: FansivibeRadius.fullBorder,
                        ),
                      ],
                    ),
                  ),
                ),
            ],
          ),
        ),
        const SizedBox(height: 20),
        Text('Recorded wear activity', style: text.titleLarge),
        const SizedBox(height: 8),
        if (insight == null)
          const Text('Wear data is unavailable.')
        else if (ranked.isEmpty)
          const Text('No recorded wear for current garments.')
        else
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: FansivibeColors.surfaceContainerLowest,
              borderRadius: FansivibeRadius.baseBorder,
              border: Border.all(color: FansivibeColors.outlineVariant),
            ),
            child: Column(
              children: [
                for (final item in ranked)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: Row(
                      children: [
                        _photo(item),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                item.name,
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                              ),
                              const SizedBox(height: 5),
                              LinearProgressIndicator(
                                value: maxWear == 0
                                    ? 0
                                    : (wearCounts![item.id] ?? 0) / maxWear,
                                minHeight: 6,
                                borderRadius: FansivibeRadius.fullBorder,
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(width: 10),
                        Text('${wearCounts![item.id]}'),
                      ],
                    ),
                  ),
              ],
            ),
          ),
        if (facts.leastRecorded.isNotEmpty) ...[
          const SizedBox(height: 8),
          Text(
            'Least recorded among worn garments · ${facts.leastRecorded.map((i) => i.name).join(', ')}',
            style: text.bodySmall,
          ),
        ],
        if (insight != null && unrecorded.isNotEmpty) ...[
          const SizedBox(height: 16),
          Text('No recorded wear', style: text.titleMedium),
          Text(
            'These garments have no wear entry in Fansivibe.',
            style: text.bodySmall,
          ),
          for (final item in unrecorded)
            ListTile(
              contentPadding: EdgeInsets.zero,
              leading: _photo(item),
              title: Text(item.name),
            ),
        ],
        const SizedBox(height: 16),
        const Text('Explore combinations with your existing clothes.'),
        for (final slot in ['tops', 'bottoms'])
          if (!counts.containsKey(slot))
            Text(
              'No ${wardrobeSlots[slot]!.toLowerCase()} recorded in the current collection.',
            ),
        const SizedBox(height: 8),
        OutlinedButton(
          onPressed: () => openStudio([]),
          child: const Text('Open Outfit Studio'),
        ),
        if (signedIn)
          TextButton(
            onPressed: busy ? null : _loadInsight,
            child: const Text('Refresh wear data'),
          ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final title = switch (widget.mode) {
      WardrobeExperience.studio => 'Outfit Studio',
      WardrobeExperience.recreate => 'Recreate a look',
      WardrobeExperience.occasion => 'Dress for an occasion',
      WardrobeExperience.saved => 'Saved outfits',
      WardrobeExperience.insights => 'Wardrobe insights',
    };
    return Scaffold(
      backgroundColor: FansivibeColors.surfaceContainerLow,
      appBar: AppBar(title: Text(title)),
      body: !current
          ? const Center(
              child: Text('Account changed. Return to Wardrobe to continue.'),
            )
          : ListView(
              padding: const EdgeInsets.all(20),
              children: [
                if (busy) const LinearProgressIndicator(),
                if (message != null)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 8),
                    child: Text(message!),
                  ),
                if (widget.mode == WardrobeExperience.studio) studio(),
                if (widget.mode == WardrobeExperience.saved ||
                    widget.mode == WardrobeExperience.recreate)
                  lists(),
                if (widget.mode == WardrobeExperience.insights) insights(),
                if (widget.mode == WardrobeExperience.occasion) ...[
                  const Text(
                    'Choose an occasion to prepare with your own clothes.',
                  ),
                  const SizedBox(height: 16),
                  for (var row = 0; row < 3; row++) ...[
                    if (row > 0) const SizedBox(height: 10),
                    IntrinsicHeight(
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          for (var col = 0; col < 2; col++) ...[
                            if (col > 0) const SizedBox(width: 10),
                            Expanded(
                              child: WardrobeActionCard(
                                title: wardrobeOccasions.keys.elementAt(
                                  row * 2 + col,
                                ),
                                subtitle: '',
                                icon: const [
                                  Icons.wb_sunny_outlined,
                                  Icons.work_outline,
                                  Icons.favorite_border,
                                  Icons.celebration_outlined,
                                  Icons.business_center_outlined,
                                  Icons.music_note_outlined,
                                ][row * 2 + col],
                                selected:
                                    occasion ==
                                    wardrobeOccasions.keys.elementAt(
                                      row * 2 + col,
                                    ),
                                onTap: () => setState(
                                  () => occasion = wardrobeOccasions.keys
                                      .elementAt(row * 2 + col),
                                ),
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ],
                  const SizedBox(height: 16),
                  FilledButton(
                    onPressed: () => openStudio([], selectedOccasion: occasion),
                    child: const Text('Prepare outfit'),
                  ),
                ],
              ],
            ),
    );
  }
}
