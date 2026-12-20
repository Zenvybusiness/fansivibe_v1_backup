import 'package:flutter/material.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/domain/wardrobe_week.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

class WardrobeWeekPanel extends StatefulWidget {
  const WardrobeWeekPanel({super.key, required this.items, this.revision = 0});

  final List<WardrobeItemData> items;
  final int revision;

  @override
  State<WardrobeWeekPanel> createState() => _WardrobeWeekPanelState();
}

class _WardrobeWeekPanelState extends State<WardrobeWeekPanel> {
  final _client = WardrobeClient();
  Future<WardrobeWeek?>? _week;

  Future<WardrobeWeek?> _load() async {
    final account = AuthSession.authVersion.value;
    final result = await _client.recentWears();
    if (!mounted ||
        account != AuthSession.authVersion.value ||
        result == null) {
      return null;
    }
    return WardrobeWeek(result.items, result.total, DateTime.now());
  }

  @override
  void didUpdateWidget(covariant WardrobeWeekPanel oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.revision != widget.revision && _week != null) {
      _week = _load();
    }
  }

  @override
  void dispose() {
    _client.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ExpansionTile(
    title: const Text('Weekly style recap'),
    subtitle: const Text('Confirmed wear · last seven calendar days'),
    onExpansionChanged: (open) {
      if (open) setState(() => _week = _load());
    },
    children: [
      FutureBuilder<WardrobeWeek?>(
        future: _week,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const LinearProgressIndicator();
          }
          final week = snapshot.data;
          if (week == null) {
            return TextButton(
              onPressed: () => setState(() => _week = _load()),
              child: const Text('Could not load wear records. Retry'),
            );
          }
          if (week.loggedGroups == 0) {
            return const ListTile(
              title: Text('No confirmed wear in this period.'),
            );
          }
          final names = {for (final item in widget.items) item.id: item.name};
          final counts = week.itemCounts.entries.toList()
            ..sort((a, b) {
              final byCount = b.value.compareTo(a.value);
              return byCount != 0 ? byCount : a.key.compareTo(b.key);
            });
          return Column(
            children: [
              ListTile(
                title: Text(
                  '${week.loggedGroups} wear logs · ${week.ensembleGroups} outfits',
                ),
                subtitle: Text(
                  week.partial
                      ? 'Based on the 100 most recent wear rows. Counts may be incomplete.'
                      : '${week.repeatedCombinations} repeated garment combinations',
                ),
              ),
              ListTile(
                title: const Text('Recently worn'),
                subtitle: Text(
                  week.recentItemIds
                      .map((id) => names[id] ?? 'Garment name unavailable')
                      .join(' · '),
                ),
              ),
              const ListTile(title: Text('Most worn garments')),
              for (final entry in counts.take(3))
                ListTile(
                  title: Text(names[entry.key] ?? 'Garment name unavailable'),
                  trailing: Text('${entry.value} confirmed wear(s)'),
                ),
            ],
          );
        },
      ),
    ],
  );
}
