import 'package:flutter/material.dart';
import '../../today_look.dart';

/// The displayed look and save payload must always refer to the same snapshot.
class LookDetails extends StatelessWidget {
  const LookDetails({
    super.key,
    required this.look,
    required this.title,
    required this.source,
  });
  final TodayLook look;
  final String title, source;
  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(title, style: Theme.of(context).textTheme.headlineMedium),
      Text(source),
      if (look.description.trim().isNotEmpty) ...[
        const SizedBox(height: 12),
        Text(look.description),
      ],
      if (look.weather?.summary case final weather?
          when weather.trim().isNotEmpty)
        Text(weather),
      if (look.components.isNotEmpty) ...[
        const SizedBox(height: 16),
        Text(
          'Pieces in this look',
          style: Theme.of(context).textTheme.titleMedium,
        ),
        for (final piece in look.components) Text(piece.name),
      ],
      if (look.reasons.any((reason) => reason.trim().isNotEmpty)) ...[
        const SizedBox(height: 16),
        Text('Why it works', style: Theme.of(context).textTheme.titleMedium),
        for (final reason in look.reasons.where(
          (reason) => reason.trim().isNotEmpty,
        ))
          Text(reason),
      ],
    ],
  );
}
