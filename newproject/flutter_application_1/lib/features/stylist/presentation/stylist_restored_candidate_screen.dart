import 'package:fansivibe/features/events/data/events_repository.dart';
import 'package:fansivibe/features/stylist/presentation/stylist_screen.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:flutter/material.dart';

/// AS02-UI Candidate wrapper delegating directly to [StylistScreen] without
/// duplicating layout or state logic.
class StylistRestoredCandidateScreen extends StatelessWidget {
  const StylistRestoredCandidateScreen({
    this.wardrobeRepository,
    this.eventsRepository,
    this.scrollController,
    super.key,
  });

  final WardrobeRepository? wardrobeRepository;
  final EventsRepository? eventsRepository;
  final ScrollController? scrollController;

  @override
  Widget build(BuildContext context) {
    return StylistScreen(
      wardrobeRepository: wardrobeRepository,
      eventsRepository: eventsRepository,
      scrollController: scrollController,
    );
  }
}
