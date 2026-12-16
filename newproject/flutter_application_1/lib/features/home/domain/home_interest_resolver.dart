import 'package:flutter/foundation.dart';

import 'home_behavioural_evidence.dart';
import 'home_customer_context.dart';

/// Configurable policy parameters for emerging-interest resolution.
///
/// The H04 prototype used 2 distinct views within 14 days; those values are
/// treated as provisional parameters rather than calibrated production rules.
@immutable
class HomeBehaviouralPolicy {
  const HomeBehaviouralPolicy({
    this.minDistinctEvents = 2,
    this.recencyWindow = const Duration(days: 14),
    this.allowFixtureEvaluation = false,
  });

  final int minDistinctEvents;
  final Duration recencyWindow;
  final bool allowFixtureEvaluation;
}

/// Soft, non-authoritative emerging behavioural interest.
///
/// May influence soft ranking only; never overwrites confirmed preferences,
/// never creates hard constraints, and never establishes suitability.
@immutable
class HomeEmergingInterest {
  const HomeEmergingInterest({
    required this.domain,
    required this.subjectId,
    required this.label,
    required this.distinctEventCount,
    required this.lastObservedAt,
    required this.source,
    required this.reasonLabel,
    this.isFromSaveOnly = false,
    this.affinityWeight = 0.25,
  });

  final HomeTaskDomain domain;
  final String subjectId;
  final String label;
  final int distinctEventCount;
  final DateTime lastObservedAt;
  final String source;
  final String reasonLabel;
  final bool isFromSaveOnly;
  final double affinityWeight;
}

/// Deterministic, bounded resolver for emerging behavioural interests.
class HomeInterestResolver {
  const HomeInterestResolver({this.policy = const HomeBehaviouralPolicy()});

  final HomeBehaviouralPolicy policy;

  List<HomeEmergingInterest> resolve({
    required HomeCustomerContext context,
    required List<HomeBehaviouralEvent> events,
    required DateTime now,
    List<HomeBehaviouralDismissal> dismissals = const [],
  }) {
    if (!context.customer.authenticated) return const [];
    final permission = context.learningPermission;
    if (!permission.available || !permission.enabled) return const [];

    final windowStart = now.subtract(policy.recencyWindow);
    final cutoff = permission.evidenceCutoffAt;
    final effectiveStart = cutoff != null && cutoff.isAfter(windowStart)
        ? cutoff
        : windowStart;

    final dismissedSubjects = {
      for (final d in dismissals) d.subjectId.trim().toLowerCase(),
    };
    final excludedCategories = {
      for (final c in context.hardConstraints.avoidCategories)
        c.trim().toLowerCase(),
    };

    // Track unsaves per subject so an unsave cancels an earlier save.
    final latestUnsaveBySubject = <String, DateTime>{};
    for (final ev in events) {
      if (ev.ownerEpoch != context.customer.epoch) continue;
      if (ev.stage == HomeBehaviouralStage.unsave &&
          !ev.withdrawnOrDeleted &&
          ev.valid) {
        final key = ev.subjectId.trim().toLowerCase();
        final prev = latestUnsaveBySubject[key];
        if (prev == null || ev.occurredAt.isAfter(prev)) {
          latestUnsaveBySubject[key] = ev.occurredAt;
        }
      }
    }

    // Deduplicate repeated/replayed identical events and group by domain.
    final seenActionKeys = <String>{};
    final grouped = <String, List<HomeBehaviouralEvent>>{};

    for (final ev in events) {
      if (ev.ownerEpoch != context.customer.epoch) continue;
      if (!ev.occurredAt.isAfter(effectiveStart) &&
          !ev.occurredAt.isAtSameMomentAs(effectiveStart)) {
        continue;
      }
      if (!ev.isQualifyingForInterest(
        permission,
        allowFixtureEvaluation: policy.allowFixtureEvaluation,
      )) {
        continue;
      }

      final subjectKey = ev.subjectId.trim().toLowerCase();
      if (subjectKey.isEmpty || dismissedSubjects.contains(subjectKey)) {
        continue;
      }
      if (ev.category != null &&
          excludedCategories.contains(ev.category!.trim().toLowerCase())) {
        continue;
      }

      if (ev.stage == HomeBehaviouralStage.save) {
        final unsaveAt = latestUnsaveBySubject[subjectKey];
        if (unsaveAt != null && !ev.occurredAt.isAfter(unsaveAt)) {
          continue;
        }
      }

      final dedupeKey = ev.semanticActionId?.trim().isNotEmpty == true
          ? 'act:${ev.semanticActionId!.trim()}'
          : 'ev:${ev.eventId.trim()}';
      if (!seenActionKeys.add(dedupeKey)) continue;

      final groupKey = '${ev.subjectDomain.name}:$subjectKey';
      grouped.putIfAbsent(groupKey, () => <HomeBehaviouralEvent>[]).add(ev);
    }

    final interests = <HomeEmergingInterest>[];
    for (final entry in grouped.entries) {
      final list = entry.value
        ..sort((a, b) => b.occurredAt.compareTo(a.occurredAt));
      final latest = list.first;

      // Backend preference suggestions already represent aggregated distinct
      // targets; raw interaction events require >= policy.minDistinctEvents.
      final isPreAggregatedSuggestion =
          latest.source == 'preference_suggestions';
      final distinctInteractionKeys = <String>{};
      for (final ev in list) {
        distinctInteractionKeys.add(
          '${ev.stage.name}:${ev.occurredAt.year}-${ev.occurredAt.month}-${ev.occurredAt.day}:${ev.eventId}',
        );
      }
      final count = distinctInteractionKeys.length;
      if (!isPreAggregatedSuggestion && count < policy.minDistinctEvents) {
        continue;
      }

      final allSaves = list.every((e) => e.stage == HomeBehaviouralStage.save);
      final label = (latest.subjectLabel?.trim().isNotEmpty == true)
          ? latest.subjectLabel!.trim()
          : latest.subjectDomain.label;
      final reason = allSaves
          ? 'Revisit a reference you saved.'
          : 'Related to your recent ${latest.subjectDomain.label.toLowerCase()} exploration.';

      final ageDays = now.difference(latest.occurredAt).inDays.clamp(0, 30);
      final recencyFactor = (1.0 - (ageDays / 30.0)).clamp(0.1, 1.0);
      final weight = (0.15 + (count.clamp(1, 5) * 0.05)) * recencyFactor;

      interests.add(
        HomeEmergingInterest(
          domain: latest.subjectDomain,
          subjectId: latest.subjectId,
          label: label,
          distinctEventCount: count,
          lastObservedAt: latest.occurredAt,
          source: latest.source,
          reasonLabel: reason,
          isFromSaveOnly: allSaves,
          affinityWeight: weight.clamp(0.05, 0.45),
        ),
      );
    }

    interests.sort((a, b) {
      final timeCmp = b.lastObservedAt.compareTo(a.lastObservedAt);
      if (timeCmp != 0) return timeCmp;
      return a.subjectId.compareTo(b.subjectId);
    });

    return List.unmodifiable(interests);
  }
}
