import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:flutter/material.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_presentation.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_widgets.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/features/wardrobe/data/garment_models.dart';
import 'package:fansivibe/features/wardrobe/data/local_wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

/// Deterministic, vocabulary-based interpretation for explicit descriptions.
/// Unrecognized words remain in the description for customer review.
List<GarmentCandidate> interpretClothes(String description) {
  final parts = description.split(
    RegExp(r'[,;\n]|\band\b', caseSensitive: false),
  );
  final result = <GarmentCandidate>[];
  for (final part in parts) {
    final text = part.trim();
    if (text.isEmpty) continue;
    final lower = text.toLowerCase();
    bool has(String word) => RegExp(
      r'\b' + RegExp.escape(word.toLowerCase()) + r'\b',
    ).hasMatch(lower);
    String? category;
    String? type;
    final matches = <(String, String)>[];
    for (final config in AddItemConfig.categories) {
      for (final candidate in config.types) {
        final word = candidate.toLowerCase();
        final singular = word.endsWith('s')
            ? word.substring(0, word.length - 1)
            : word;
        if (has(word) || has(singular)) {
          matches.add((config.wardrobeCategoryId, candidate));
        }
      }
    }
    if (matches.isNotEmpty) {
      final longest = matches
          .map((m) => m.$2.length)
          .reduce((a, b) => a > b ? a : b);
      final specific = matches.where((m) => m.$2.length == longest).toList();
      if (specific.length == 1) {
        category = specific.first.$1;
        type = specific.first.$2;
      }
    } else if (has('shirt')) {
      category = 'tops';
      type = 'Shirt';
    }
    final colors = AddItemConfig.colors
        .where((option) => has(option.name))
        .toList();
    final color = colors.length == 1 ? colors.single.name : null;
    String? material;
    for (final option in AddItemConfig.textures) {
      if (has(option.name)) {
        material = option.name;
        break;
      }
    }
    result.add(
      GarmentCandidate(
        id: result.length.toString(),
        category: category,
        subcategory: type,
        color: color,
        material: material,
        description: text,
        needsReview: true,
      ),
    );
  }
  return result;
}

class DescribeClothesScreen extends StatefulWidget {
  const DescribeClothesScreen({super.key, this.repository});
  final WardrobeRepository? repository;

  @override
  State<DescribeClothesScreen> createState() => _DescribeClothesScreenState();
}

class _DescribeClothesScreenState extends State<DescribeClothesScreen> {
  final _description = TextEditingController();
  final _saved = <WardrobeItemData>[];
  List<GarmentCandidate> _candidates = [];
  String? _error;
  bool _saving = false;
  late WardrobeAccountScope _account;
  @override
  void initState() {
    super.initState();
    _account = WardrobeAccountScope.capture();
    AuthSession.authVersion.addListener(_onAccountChanged);
  }

  void _onAccountChanged() {
    if (!mounted) return;
    setState(() {
      _account = WardrobeAccountScope.capture();
      _description.clear();
      _candidates = [];
      _saved.clear();
      _saving = false;
      _error = null;
    });
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAccountChanged);
    _description.dispose();
    super.dispose();
  }

  void _interpret() {
    final candidates = interpretClothes(_description.text);
    setState(() {
      _candidates = candidates;
      _error = candidates.isEmpty ? 'Enter a description first.' : null;
    });
  }

  Future<void> _save() async {
    final account = _account;
    if (_saving || _candidates.isEmpty) return;
    if (_candidates.any(
      (c) =>
          c.category == null ||
          AddItemConfig.supportedColor(c.color) == null ||
          (c.subcategory ?? '').trim().isEmpty,
    )) {
      setState(
        () => _error =
            'Review each item and choose a category, type and supported color.',
      );
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    final repo = isGuestUser
        ? LocalWardrobeRepository()
        : widget.repository ?? WardrobeRepositoryImpl();
    final remaining = <GarmentCandidate>[];
    for (final candidate in _candidates) {
      if (!mounted || !account.isCurrent) return;
      try {
        final item = await repo.createItem(
          name: candidate.subcategory!,
          category: candidate.category!,
          color: AddItemConfig.supportedColor(candidate.color)!,
          material: candidate.material,
        );
        if (!mounted || !account.isCurrent) return;
        if (item == null) {
          remaining.add(candidate);
        } else {
          _saved.add(item);
        }
      } catch (_) {
        if (!mounted || !account.isCurrent) return;
        remaining.add(candidate);
      }
    }
    if (!mounted || !account.isCurrent) return;
    setState(() {
      _saving = false;
      _candidates = remaining;
      _error = remaining.isEmpty
          ? null
          : 'Saved ${_saved.length} item(s). Remaining items could not be saved. Retry when ready.';
    });
    if (remaining.isEmpty) Navigator.of(context).pop(_saved);
  }

  void _edit(int index) {
    final account = _account;
    final candidate = _candidates[index];
    final name = TextEditingController(text: candidate.subcategory);
    var category = candidate.category;
    var material = candidate.material;
    var color = AddItemConfig.supportedColor(candidate.color);
    showDialog<GarmentCandidate>(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, update) => AlertDialog(
          title: const Text('Review garment'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(
                  controller: name,
                  decoration: const InputDecoration(labelText: 'Type or name'),
                ),
                DropdownButtonFormField<String>(
                  initialValue: category,
                  decoration: const InputDecoration(labelText: 'Category'),
                  items: [
                    for (final c in AddItemConfig.categories)
                      DropdownMenuItem(
                        value: c.wardrobeCategoryId,
                        child: Text(c.name),
                      ),
                  ],
                  onChanged: (value) => update(() => category = value),
                ),
                DropdownButtonFormField<String>(
                  initialValue:
                      AddItemConfig.textures.any((t) => t.name == material)
                      ? material
                      : null,
                  decoration: const InputDecoration(
                    labelText: 'Material (optional)',
                  ),
                  items: [
                    const DropdownMenuItem<String>(
                      value: '',
                      child: Text('Unknown'),
                    ),
                    for (final t in AddItemConfig.textures)
                      DropdownMenuItem(value: t.name, child: Text(t.name)),
                  ],
                  onChanged: (value) =>
                      update(() => material = value == '' ? null : value),
                ),
                DropdownButtonFormField<String>(
                  initialValue: color,
                  decoration: const InputDecoration(labelText: 'Color'),
                  items: [
                    for (final c in AddItemConfig.colors)
                      if (AddItemConfig.supportedColor(c.name) != null)
                        DropdownMenuItem(value: c.name, child: Text(c.name)),
                  ],
                  onChanged: (value) => update(() => color = value),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Cancel'),
            ),
            TextButton(
              onPressed: () {
                if (name.text.trim().isEmpty ||
                    category == null ||
                    color == null) {
                  return;
                }
                Navigator.pop(
                  context,
                  candidate.copyWith(
                    subcategory: name.text.trim(),
                    category: category,
                    color: color,
                    material: material,
                    clearMaterial: material == null,
                  ),
                );
              },
              child: const Text('Confirm changes'),
            ),
          ],
        ),
      ),
    ).then((updated) {
      name.dispose();
      if (mounted &&
          account.isCurrent &&
          updated != null &&
          index < _candidates.length) {
        setState(() => _candidates[index] = updated);
      }
    });
  }

  @override
  Widget build(BuildContext context) => PopScope(
    canPop: !_saving && _saved.isEmpty,
    onPopInvokedWithResult: (didPop, result) {
      if (!didPop && !_saving && _saved.isNotEmpty) {
        Navigator.of(context).pop(_saved);
      }
    },
    child: Scaffold(
      appBar: AppBar(title: const Text('Describe my clothes')),
      body: ListView(
        padding: const EdgeInsets.all(18),
        children: [
          const Text(
            'Describe each garment. Separate pieces with “and” or a comma.',
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _description,
            maxLines: 3,
            maxLength: 500,
            decoration: const InputDecoration(
              hintText: 'A navy cotton shirt and beige chinos',
              border: OutlineInputBorder(),
            ),
          ),
          TextButton(
            onPressed: _saving || _saved.isNotEmpty ? null : _interpret,
            child: const Text('Review description'),
          ),
          for (var i = 0; i < _candidates.length; i++)
            Card(
              elevation: 0,
              color: FansivibeColors.surfaceContainerLowest,
              shape: RoundedRectangleBorder(
                borderRadius: FansivibeRadius.baseBorder,
                side: const BorderSide(color: FansivibeColors.outlineVariant),
              ),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        ClipRRect(
                          borderRadius: BorderRadius.circular(10),
                          child: SizedBox(
                            width: 58,
                            height: 68,
                            child: ColoredBox(
                              color: Theme.of(context).colorScheme.surface,
                              child: WardrobeIllustration(
                                category: _candidates[i].category ?? '',
                                color: wardrobeSwatchFor(
                                  _candidates[i].color ?? '',
                                ),
                                type: _candidates[i].subcategory,
                                padding: 4,
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                _candidates[i].subcategory ??
                                    'Unclassified garment',
                                style: Theme.of(context).textTheme.titleMedium,
                              ),
                              const SizedBox(height: 4),
                              Text(
                                'Category · ${_candidates[i].category ?? 'Unknown'}',
                              ),
                              Text(
                                'Colour · ${_candidates[i].color ?? 'Unknown'}',
                              ),
                              Text(
                                'Material · ${_candidates[i].material ?? 'Unknown'}',
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                    if (_candidates[i].description?.isNotEmpty == true)
                      ExpansionTile(
                        tilePadding: EdgeInsets.zero,
                        title: const Text('Original description'),
                        children: [Text(_candidates[i].description!)],
                      ),
                    Wrap(
                      spacing: 8,
                      children: [
                        TextButton.icon(
                          onPressed: _saving ? null : () => _edit(i),
                          icon: const Icon(Icons.edit_outlined),
                          label: const Text('Correct'),
                        ),
                        TextButton.icon(
                          onPressed: _saving
                              ? null
                              : () => setState(() => _candidates.removeAt(i)),
                          icon: const Icon(Icons.close),
                          label: const Text('Remove'),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          if (_error != null)
            Text(
              _error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          if (_candidates.isNotEmpty)
            FilledButton(
              onPressed: _saving ? null : _save,
              child: Text(_saving ? 'Saving…' : 'Confirm and add'),
            ),
          if (_saved.isNotEmpty && _candidates.isNotEmpty)
            TextButton(
              onPressed: _saving ? null : () => Navigator.pop(context, _saved),
              child: const Text('Finish with saved items'),
            ),
        ],
      ),
    ),
  );
}
