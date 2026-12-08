import 'package:flutter/material.dart';
import 'package:fansivibe/features/home/today_look.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_item_notes.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/ensemble_wear_confirmation_sheet.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_models.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_panel.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_service.dart';

class WardrobeItemCoach extends StatefulWidget {
  const WardrobeItemCoach({
    super.key,
    required this.item,
    required this.repository,
    this.occasionGuidanceServiceFactory,
  });

  final WardrobeItemData item;
  final WardrobeRepository repository;

  /// Optional K13 occasion-guidance factory (Pack My Bag trip guidance).
  /// Production supplies none, so the panel stays hidden fail-closed.
  final OccasionGuidanceService Function()? occasionGuidanceServiceFactory;

  @override
  State<WardrobeItemCoach> createState() => _WardrobeItemCoachState();
}

class _WardrobeItemCoachState extends State<WardrobeItemCoach> {
  final _account = AuthSession.authVersion.value;
  final _looks = TodayLookRepositoryImpl();
  Future<List<TodayLook>?>? _results;
  bool _packing = false;
  int _days = 2;
  bool _tripWork = false;
  bool _tripDinner = false;
  OccasionGuidanceService? _occasionGuidanceService;

  static final RegExp _uuidRegex = RegExp(
    r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$',
  );
  late Future<List<String?>> _notes;
  bool _saving = false;
  bool _confirmingWear = false;

  bool get _current => mounted && _account == AuthSession.authVersion.value;
  bool get _owner => _current && AuthSession.isAuthenticated;

  @override
  void initState() {
    super.initState();
    _occasionGuidanceService = widget.occasionGuidanceServiceFactory?.call();
    _notes = _loadNotes();
    AuthSession.authVersion.addListener(_onAccountChanged);
  }

  void _onAccountChanged() => setState(() {});

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAccountChanged);
    _occasionGuidanceService?.dispose();
    _looks.dispose();
    super.dispose();
  }

  Future<List<String?>> _loadNotes() => Future.wait([
    WardrobeItemNotes.read(widget.item.id, 'fit'),
    WardrobeItemNotes.read(widget.item.id, 'keep'),
  ]);

  Future<void> _note(String field, String? value) async {
    if (!_current || _saving) return;
    setState(() => _saving = true);
    final saved = await WardrobeItemNotes.write(widget.item.id, field, value);
    if (!mounted || !_current) return;
    setState(() {
      _saving = false;
      _notes = _loadNotes();
    });
    if (!saved) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Could not save the note on this device.'),
        ),
      );
    }
  }

  void _search({required bool packing}) {
    if (!_current) return;
    setState(() {
      _packing = packing;
      _results = _owner
          ? _looks.anchoredLooks(
              widget.item.id,
              occasion: packing ? 'travel' : null,
            )
          : null;
    });
  }

  Future<void> _wear(TodayLook look) async {
    if (!_owner || _confirmingWear) return;
    setState(() => _confirmingWear = true);
    final result = await showEnsembleWearConfirmationSheet(
      context: context,
      outfitTitle: look.title,
      garments: [
        for (final piece in look.components)
          EnsembleWearGarment(
            id: piece.id,
            name: piece.name,
            category: piece.category,
            color: piece.color,
            material: piece.material,
          ),
      ],
      wardrobeRepository: widget.repository,
    );
    if (!mounted || !_current) return;
    setState(() => _confirmingWear = false);
    if (result != null) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Wear recorded.')));
    }
  }

  Widget _notesControl(
    String field,
    String title,
    List<String> choices,
    String? value,
  ) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(title),
      Wrap(
        spacing: 8,
        children: [
          for (final choice in choices)
            ChoiceChip(
              label: Text(choice),
              selected: choice == value,
              onSelected: _saving
                  ? null
                  : (selected) => _note(field, selected ? choice : null),
            ),
        ],
      ),
    ],
  );

  @override
  Widget build(BuildContext context) {
    if (!_current) return const SizedBox.shrink();
    final title = _packing ? 'Pack My Bag' : 'One Item, Three Looks';
    return FractionallySizedBox(
      heightFactor: 0.88,
      child: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          Text(
            widget.item.name,
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          Wrap(
            spacing: 8,
            children: [
              OutlinedButton(
                onPressed: () => _search(packing: false),
                child: const Text('Find matching outfits'),
              ),
              OutlinedButton(
                onPressed: () => _search(packing: true),
                child: const Text('Pack My Bag'),
              ),
            ],
          ),
          if (!_owner)
            const Text(
              'Sign in for outfit matches from your account wardrobe.',
            ),
          Text(title, style: Theme.of(context).textTheme.titleLarge),
          if (_packing) ...[
            Row(
              children: [
                const Text('Trip days'),
                const SizedBox(width: 12),
                DropdownButton<int>(
                  value: _days,
                  items: [
                    for (var day = 1; day <= 7; day++)
                      DropdownMenuItem(value: day, child: Text('$day')),
                  ],
                  onChanged: (day) {
                    if (day != null) setState(() => _days = day);
                  },
                ),
              ],
            ),
            const Text(
              'Plan for rewearing pieces. Check your destination forecast and add activity-specific gear separately.',
            ),
            Wrap(
              spacing: 8,
              children: [
                FilterChip(
                  label: const Text('Work occasion'),
                  selected: _tripWork,
                  onSelected: (v) => setState(() => _tripWork = v),
                ),
                FilterChip(
                  label: const Text('Dinner occasion'),
                  selected: _tripDinner,
                  onSelected: (v) => setState(() => _tripDinner = v),
                ),
              ],
            ),
            if (_occasionGuidanceService != null)
              OccasionGuidancePanel(
                service: _occasionGuidanceService!,
                title: 'Trip Guidance',
                subtitle: 'OCCASIONS · DURATION · PRACTICALITY',
                request: OccasionGuidanceRequest(
                  purpose: OccasionPurpose.multiContextEvaluation,
                  sourceContext: 'pack_my_bag',
                  occasion: 'travel',
                  tripDurationDays: _days,
                  contexts: [
                    const OccasionMultiContext(
                      contextId: 'travel',
                      occasion: 'travel',
                      activity: 'travel',
                    ),
                    if (_tripWork)
                      const OccasionMultiContext(
                        contextId: 'work',
                        occasion: 'work',
                      ),
                    if (_tripDinner)
                      const OccasionMultiContext(
                        contextId: 'dinner',
                        occasion: 'dinner',
                      ),
                  ],
                  items: [
                    if (!(AuthSession.isAuthenticated &&
                        _uuidRegex.hasMatch(widget.item.id)))
                      OccasionTemporaryItem(
                        itemId: widget.item.id,
                        name: widget.item.name,
                        category: widget.item.category,
                        material: widget.item.material,
                        fit: widget.item.fit,
                        colors: [
                          if (widget.item.color.isNotEmpty) widget.item.color,
                        ],
                        owned: AuthSession.isAuthenticated ? true : null,
                        source: 'request',
                      ),
                  ],
                  recordReferences: [
                    if (AuthSession.isAuthenticated &&
                        _uuidRegex.hasMatch(widget.item.id))
                      OccasionRecordReference(
                        kind: 'wardrobe',
                        recordId: widget.item.id,
                      ),
                  ],
                ),
              ),
          ],
          if (_results != null)
            FutureBuilder<List<TodayLook>?>(
              future: _results,
              builder: (context, snapshot) {
                if (!_current) return const SizedBox.shrink();
                if (snapshot.connectionState != ConnectionState.done) {
                  return const LinearProgressIndicator();
                }
                final looks = snapshot.data;
                if (looks == null) {
                  return const Text(
                    'Wardrobe matches are unavailable. Try again or use the styling idea below.',
                  );
                }
                if (looks.isEmpty) {
                  return const Text(
                    'No complete owned look matched this piece. Try adding a complementary piece you already own.',
                  );
                }
                return Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('${looks.length} distinct owned outfit(s)'),
                    for (var i = 0; i < looks.length; i++)
                      ListTile(
                        title: Text(
                          looks[i].components
                              .map((piece) => piece.name)
                              .join(' · '),
                        ),
                        subtitle: Text(looks[i].reasons.join(' ')),
                        trailing: _packing
                            ? null
                            : IconButton(
                                tooltip: 'Wore this look',
                                onPressed: () => _wear(looks[i]),
                                icon: const Icon(Icons.checkroom_outlined),
                              ),
                      ),
                    if (_packing) ...[
                      for (var day = 0; day < _days; day++)
                        Text(
                          'Day ${day + 1}${day >= looks.length ? ' · rewear' : ''}: '
                          '${looks[day % looks.length].components.map((piece) => piece.name).join(' · ')}',
                        ),
                      Text(
                        'Pack list: ${looks.take(_days).expand((look) => look.components).map((piece) => piece.name).toSet().join(' · ')}.',
                      ),
                    ],
                  ],
                );
              },
            ),
          const SizedBox(height: 12),
          const Text('Styling idea · suggested pieces may be missing'),
          Text(switch (widget.item.category) {
            'tops' =>
              'Try straight trousers and simple shoes. A neutral bottom gives the top room to stand out.',
            'bottoms' =>
              'Try a plain tee or shirt and clean shoes. Repeat a color from the trousers in one other piece.',
            'footwear' =>
              'Try a simple top and trousers that end just above the shoe.',
            _ =>
              'Start with a plain top, straight trousers and simple shoes, then work this piece into the outfit.',
          }),
          ExpansionTile(
            title: const Text('See an illustrative outfit'),
            children: [
              Image.asset(
                MediaQuery.sizeOf(context).width >= 640
                    ? 'assets/images/wp3_wardrobe_layers_v1_768.webp'
                    : 'assets/images/wp3_wardrobe_layers_v1_480.webp',
                height: 230,
                semanticLabel:
                    'Navy overshirt, cream tee, stone chinos and brown loafers',
                errorBuilder: (context, error, stackTrace) =>
                    const SizedBox.shrink(),
              ),
              const ListTile(
                title: Text('AI-generated outfit example'),
                subtitle: Text(
                  'An overshirt, cream tee, stone chinos and loafers. These pieces may differ from yours.',
                ),
              ),
            ],
          ),
          const ListTile(
            contentPadding: EdgeInsets.zero,
            title: Text('Clothing care'),
            subtitle: Text(
              'Follow the care label on this garment. If it is missing or unclear, check with the maker before washing, drying or ironing.',
            ),
          ),
          FutureBuilder<List<String?>>(
            future: _notes,
            builder: (context, snapshot) {
              if (!_current || !snapshot.hasData) {
                return const SizedBox.shrink();
              }
              final notes = snapshot.requireData;
              return Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Private item notes · on this device'),
                  _notesControl('fit', 'How does this piece feel?', [
                    'Too tight',
                    'Just right',
                    'Too loose',
                  ], notes[0]),
                  _notesControl('keep', 'Replace or keep?', [
                    'Keep',
                    'Needs attention',
                    'May replace',
                  ], notes[1]),
                ],
              );
            },
          ),
        ],
      ),
    );
  }
}
