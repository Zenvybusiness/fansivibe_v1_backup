import 'package:flutter/material.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:flutter/services.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';

import '../../data/discover_2_catalogue.dart';
import '../../domain/discover_2_session.dart';
import 'discover_category_visuals.dart';

part 'discover_category_detail_sections.dart';

void openEntry(
  BuildContext context,
  DiscoverySession session,
  Entry entry, {
  String origin = 'Discovery',
  String? variation,
}) {
  Navigator.of(context).push<void>(
    MaterialPageRoute(
      builder: (_) => EntryDetail(
        session: session,
        entry: entry,
        origin: origin,
        variation: variation,
      ),
    ),
  );
}

class SaveEntryButton extends StatelessWidget {
  const SaveEntryButton(this.session, this.entry, {super.key});
  final DiscoverySession session;
  final Entry entry;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: session,
    builder: (context, _) {
      final saved = session.isSaved(entry.id);
      return IconButton.filledTonal(
        tooltip: saved ? 'Unsave ${entry.name}' : 'Save ${entry.name}',
        isSelected: saved,
        icon: const Icon(Icons.bookmark_outline),
        selectedIcon: const Icon(Icons.bookmark),
        onPressed: () => session.toggleSave(entry.id),
      );
    },
  );
}

class EntryDetail extends StatefulWidget {
  const EntryDetail({
    super.key,
    required this.session,
    required this.entry,
    required this.origin,
    this.variation,
  });
  final DiscoverySession session;
  final Entry entry;
  final String origin;
  final String? variation;

  @override
  State<EntryDetail> createState() => _EntryDetailState();
}

class _EntryDetailState extends State<EntryDetail> {
  int _page = 0;
  final _gallery = PageController();

  @override
  void dispose() {
    _gallery.dispose();
    super.dispose();
  }

  void _goToImage(int index) {
    if (MediaQuery.disableAnimationsOf(context)) {
      _gallery.jumpToPage(index);
    } else {
      _gallery.animateToPage(
        index,
        duration: const Duration(milliseconds: 180),
        curve: Curves.easeOut,
      );
    }
  }

  Entry get entry => widget.entry;
  DiscoverySession get session => widget.session;

  void _linked(String id, {String? variation}) => openEntry(
    context,
    session,
    entriesById[id]!,
    origin: entry.name,
    variation: variation,
  );

  void _guidance(String intention) {
    final handoff = StylistHandoff(
      entry.id,
      intention,
      widget.origin,
      variation: widget.variation,
      occasion: entry.attributes['Occasion'],
    );
    openSheet(context, GuidancePreview(session: session, handoff: handoff));
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final visuals = entry.visuals;
    return Scaffold(
      appBar: AppBar(
        title: Text(entry.category.label),
        actions: [SaveEntryButton(session, entry), const SizedBox(width: 8)],
      ),
      body: DiscoveryWidth(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(18, 2, 18, 28),
          children: [
            ClipRRect(
              borderRadius: FansivibeRadius.baseBorder,
              child: AspectRatio(
                aspectRatio: 1.32,
                child: visuals.length < 2
                    ? ReferenceImage(entry)
                    : PageView.builder(
                        itemCount: visuals.length,
                        controller: _gallery,
                        onPageChanged: (value) => setState(() => _page = value),
                        itemBuilder: (_, index) =>
                            ReferenceImage(entry, visual: visuals[index]),
                      ),
              ),
            ),
            if (visuals.isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        visuals[_page].caption,
                        style: theme.textTheme.labelSmall,
                      ),
                    ),
                    if (visuals.length > 1) ...[
                      IconButton(
                        tooltip: 'Previous reference image',
                        icon: const Icon(Icons.chevron_left),
                        onPressed: _page == 0
                            ? null
                            : () => _goToImage(_page - 1),
                      ),
                      Text('${_page + 1} / ${visuals.length}'),
                      IconButton(
                        tooltip: 'Next reference image',
                        icon: const Icon(Icons.chevron_right),
                        onPressed: _page == visuals.length - 1
                            ? null
                            : () => _goToImage(_page + 1),
                      ),
                    ],
                  ],
                ),
              ),
            if (visuals.length > 1)
              Wrap(
                spacing: FansivibeSpacing.sm,
                children: [
                  for (final (index, visual) in visuals.indexed)
                    ChoiceChip(
                      label: Text(_viewLabel(entry, visual, index)),
                      selected: _page == index,
                      onSelected: (_) => _goToImage(index),
                    ),
                ],
              ),
            const SizedBox(height: FansivibeSpacing.md),
            Text(
              entry.collections.join(' · '),
              style: theme.textTheme.labelLarge?.copyWith(
                color: theme.colorScheme.primary,
              ),
            ),
            const SizedBox(height: FansivibeSpacing.xs),
            Text(entry.name, style: theme.textTheme.headlineMedium),
            Text(_identity(entry), style: theme.textTheme.labelMedium),
            const SizedBox(height: FansivibeSpacing.md),
            _AttributeGrid(_attributes(entry)),
            _DetailSections(
              entry: entry,
              session: session,
              open: _linked,
              guidance: _guidance,
            ),
          ],
        ),
      ),
    );
  }
}

Future<void> openSheet(BuildContext context, Widget content) =>
    showModalBottomSheet<void>(
      context: context,
      useRootNavigator: true,
      sheetAnimationStyle: MediaQuery.disableAnimationsOf(context)
          ? AnimationStyle.noAnimation
          : null,
      useSafeArea: true,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (context) => SafeArea(
        top: false,
        child: FractionallySizedBox(
          heightFactor: .86,
          child: DiscoveryWidth(child: content),
        ),
      ),
    );

class BarberPreview extends StatelessWidget {
  const BarberPreview({super.key, required this.entry, required this.session});
  final Entry entry;
  final DiscoverySession session;

  @override
  Widget build(BuildContext context) {
    final hair = entry.category == Category.hair;
    final heading = hair ? 'Barber reference' : 'Trimming reference';
    final instructions = hair
        ? 'Ask for ${entry.name}. Keep the top ${entry.attributes['Top length']?.toLowerCase()} with ${entry.attributes['Sides and back']?.toLowerCase()}. Set the direction ${entry.attributes['Direction']?.toLowerCase()} with a ${entry.attributes['Styling finish']?.toLowerCase()} finish.'
        : 'Ask for ${entry.name}. Discuss ${entry.attributes['Coverage']?.toLowerCase()} coverage, a ${entry.attributes['Length']?.toLowerCase()} length and ${entry.attributes['Shape']?.toLowerCase()} shaping.';
    final confirmation = hair
        ? 'Confirm the length, hairline and taper with your barber before cutting.'
        : 'Confirm growth, cheek line and neckline before trimming. Feasibility depends on actual growth.';
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 0, 20, 20),
      children: [
        Text(heading, style: Theme.of(context).textTheme.headlineMedium),
        Text(entry.name),
        const SizedBox(height: 12),
        ClipRRect(
          borderRadius: FansivibeRadius.baseBorder,
          child: AspectRatio(aspectRatio: 1.7, child: ReferenceImage(entry)),
        ),
        const SizedBox(height: 12),
        SelectableText(instructions),
        const SizedBox(height: 8),
        Text(confirmation),
        const SizedBox(height: 16),
        FilledButton.icon(
          onPressed: () async {
            await Clipboard.setData(
              ClipboardData(text: '$instructions\n$confirmation'),
            );
            if (context.mounted) {
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(content: Text('Instructions copied')),
              );
            }
          },
          icon: const Icon(Icons.copy_outlined),
          label: const Text('Copy instructions'),
        ),
        ListenableBuilder(
          listenable: session,
          builder: (_, _) => OutlinedButton(
            onPressed: () => session.toggleReference(entry.id),
            child: Text(
              session.hasReference(entry.id)
                  ? 'Remove saved reference'
                  : 'Save reference',
            ),
          ),
        ),
      ],
    );
  }
}

class RecreationPreview extends StatefulWidget {
  const RecreationPreview({super.key, required this.entry});
  final Entry entry;

  @override
  State<RecreationPreview> createState() => _RecreationPreviewState();
}

class _RecreationPreviewState extends State<RecreationPreview> {
  final _selected = <String>{};

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 0, 20, 20),
      children: [
        Text('Recreate this outfit', style: theme.textTheme.headlineMedium),
        Text(widget.entry.name, style: theme.textTheme.titleMedium),
        const SizedBox(height: 8),
        const Text(
          'Choose from Avery’s sample wardrobe. Missing pieces can stay open while you plan.',
        ),
        const SizedBox(height: 12),
        for (final piece in widget.entry.pieces) _pieceRow(piece),
        const SizedBox(height: 12),
        Text(
          '${_selected.length} sample pieces selected',
          style: theme.textTheme.titleMedium,
        ),
        const SizedBox(height: 8),
        FilledButton(
          onPressed: _selected.isEmpty
              ? null
              : () => showDialog<void>(
                  context: context,
                  builder: (context) => AlertDialog(
                    title: const Text('Your recreation plan'),
                    content: Text(
                      _selected.map((id) => entriesById[id]!.name).join('\n'),
                    ),
                    actions: [
                      TextButton(
                        onPressed: () => Navigator.pop(context),
                        child: const Text('Done'),
                      ),
                    ],
                  ),
                ),
          child: const Text('Review selections'),
        ),
      ],
    );
  }

  Widget _pieceRow(Piece piece) {
    final status = wardrobeStatus(piece);
    final target = entriesById[piece.id]!;
    final replacement = piece.alternative == null
        ? null
        : entriesById[piece.alternative];
    final selectedId = status == Requirement.owned ? piece.id : replacement?.id;
    final subtitle = switch (status) {
      Requirement.owned =>
        piece.optional
            ? 'Matching owned item · Optional'
            : 'Matching owned item',
      Requirement.similar => 'Similar owned item · ${replacement!.name}',
      Requirement.missing => 'Missing essential',
      Requirement.optional => 'Optional component',
    };
    final message = replacement == null || status == Requirement.similar
        ? subtitle
        : '$subtitle\nPossible substitution · ${replacement.name}';
    if (selectedId == null || !sampleProfile.owned.contains(selectedId)) {
      return ListTile(
        contentPadding: EdgeInsets.zero,
        title: Text(target.name),
        subtitle: Text(message),
      );
    }
    return CheckboxListTile(
      contentPadding: EdgeInsets.zero,
      title: Text(target.name),
      subtitle: Text(message),
      value: _selected.contains(selectedId),
      onChanged: (value) => setState(() {
        if (value == true) {
          _selected.add(selectedId);
        } else {
          _selected.remove(selectedId);
        }
      }),
    );
  }
}

class GuidancePreview extends StatelessWidget {
  const GuidancePreview({
    super.key,
    required this.session,
    required this.handoff,
  });
  final DiscoverySession session;
  final StylistHandoff handoff;

  @override
  Widget build(BuildContext context) {
    final entry = entriesById[handoff.entityId]!;
    final reasons = session.sample ? relevance(entry) : <String>[];
    final theme = Theme.of(context);
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 0, 20, 20),
      children: [
        Text('Stylist preview', style: theme.textTheme.headlineMedium),
        const SizedBox(height: 8),
        Text(handoff.intention, style: theme.textTheme.titleLarge),
        Text(entry.name),
        Text('From ${handoff.origin}'),
        if (handoff.variation case final id?)
          Text('Variation · ${entriesById[id]!.name}'),
        if (handoff.occasion case final occasion?) Text('Occasion · $occasion'),
        const SizedBox(height: 14),
        Text(
          session.sample
              ? 'Illustrative assessment for Avery'
              : 'Limited-information preview',
          style: theme.textTheme.titleMedium,
        ),
        _assessment(
          context,
          'Preference',
          reasons.isEmpty
              ? 'Missing information · No applicable sample preference.'
              : reasons.join(' '),
        ),
        _assessment(
          context,
          'Compatibility',
          session.sample && entry.attributes['Texture'] == sampleProfile.hair
              ? 'Potential compatibility · Reference includes Avery’s sample texture. Confirm hair density and growth direction.'
              : 'Requires confirmation · Check the reference against fit, texture or occasion as applicable.',
        ),
        _assessment(
          context,
          'Feasibility',
          entry.pieces.any(
                (piece) => wardrobeStatus(piece) == Requirement.missing,
              )
              ? 'Possible limitation · Confirm the missing pieces before recreating this look.'
              : (entry.requirements.firstOrNull ??
                    'Confirm requirements with the relevant professional or product label.'),
        ),
        const SizedBox(height: 12),
        OutlinedButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Back to reference'),
        ),
      ],
    );
  }

  Widget _assessment(BuildContext context, String title, String body) =>
      Padding(
        padding: const EdgeInsets.only(top: 14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 4),
            Text(body),
          ],
        ),
      );
}
