import 'package:flutter/foundation.dart';

import 'home_customer_context.dart';

/// Authorized destination for a progressive Home question answer.
enum HomeQuestionDestination {
  taskLocalOccasion,
  profileStyleType,
  profileMaintenancePreference,
  profilePreferredOccasions,
  profileRouteFallback,
}

@immutable
class HomeQuestionOption {
  const HomeQuestionOption({
    required this.id,
    required this.label,
    required this.value,
  });

  final String id;
  final String label;
  final String value;
}

/// Lightweight progressive-understanding question (Package E).
///
/// At most one eligible question is shown on Home. Guests only see task-local
/// questions; persistent profile mutations require explicit user selection and
/// an authenticated session.
@immutable
class HomeContextualQuestion {
  const HomeContextualQuestion({
    required this.id,
    required this.requestedFact,
    required this.domain,
    required this.prompt,
    required this.reason,
    required this.evidenceStatus,
    required this.options,
    required this.destination,
    required this.isTaskLocal,
    this.answeredValue,
    this.supportsCorrection = true,
  });

  final String id;
  final String requestedFact;
  final HomeTaskDomain domain;
  final String prompt;
  final String reason;
  final HomeInformationAuthority evidenceStatus;
  final List<HomeQuestionOption> options;
  final HomeQuestionDestination destination;
  final bool isTaskLocal;
  final String? answeredValue;
  final bool supportsCorrection;
}

/// Selects at most one eligible Home question without blocking general browsing.
class HomeQuestionResolver {
  const HomeQuestionResolver();

  static const _styleOptions = [
    HomeQuestionOption(id: 'minimalist', label: 'Minimalist', value: 'Minimalist'),
    HomeQuestionOption(id: 'classic', label: 'Classic', value: 'Classic'),
    HomeQuestionOption(id: 'smart_casual', label: 'Smart Casual', value: 'Smart Casual'),
    HomeQuestionOption(id: 'streetwear', label: 'Streetwear', value: 'Streetwear'),
  ];

  static const _maintenanceOptions = [
    HomeQuestionOption(id: 'low', label: 'Low effort', value: 'low'),
    HomeQuestionOption(id: 'moderate', label: 'Balanced', value: 'moderate'),
    HomeQuestionOption(id: 'high', label: 'Detailed', value: 'high'),
  ];

  static const _occasionOptions = [
    HomeQuestionOption(id: 'work', label: 'Work / Interview', value: 'business'),
    HomeQuestionOption(id: 'casual', label: 'Everyday casual', value: 'casual'),
    HomeQuestionOption(id: 'formal', label: 'Formal event', value: 'formal'),
    HomeQuestionOption(id: 'date', label: 'Date / Evening', value: 'date'),
  ];

  HomeContextualQuestion? resolve({
    required HomeCustomerContext context,
    required Set<String> dismissedQuestionIds,
    String? lastAnsweredQuestionId,
    String? lastAnsweredValue,
  }) {
    // 1. Authenticated users with unknown/cleared styleType get a persistent
    // style archetype question (authorized via UserProfileRepository.updateStyleType).
    if (context.customer.authenticated &&
        context.profileAvailability == HomeDependencyAvailability.ready &&
        !context.styleType.isUsableForPersonalization &&
        !dismissedQuestionIds.contains('q_style_type')) {
      return HomeContextualQuestion(
        id: 'q_style_type',
        requestedFact: 'styleType',
        domain: HomeTaskDomain.clothing,
        prompt: 'Which style direction feels closest to you?',
        reason: 'Helps tailor outfit and editorial suggestions to your taste.',
        evidenceStatus: context.styleType.authority,
        options: _styleOptions,
        destination: HomeQuestionDestination.profileStyleType,
        isTaskLocal: false,
      );
    }

    // 2. Authenticated users with unknown maintenance preference.
    if (context.customer.authenticated &&
        context.profileAvailability == HomeDependencyAvailability.ready &&
        !context.maintenancePreference.isUsableForPersonalization &&
        !dismissedQuestionIds.contains('q_maintenance')) {
      return HomeContextualQuestion(
        id: 'q_maintenance',
        requestedFact: 'maintenancePreference',
        domain: HomeTaskDomain.hair,
        prompt: 'How much daily styling effort do you prefer?',
        reason: 'Keeps hair and grooming ideas realistic for your routine.',
        evidenceStatus: context.maintenancePreference.authority,
        options: _maintenanceOptions,
        destination: HomeQuestionDestination.profileMaintenancePreference,
        isTaskLocal: false,
      );
    }

    // 3. Task-local occasion question (safe for both guests and signed-in users
    // when no upcoming event or task-local occasion is active).
    if (context.upcomingOccasions.isEmpty &&
        !dismissedQuestionIds.contains('q_task_occasion')) {
      return HomeContextualQuestion(
        id: 'q_task_occasion',
        requestedFact: 'taskLocalOccasion',
        domain: HomeTaskDomain.occasionPreparation,
        prompt: 'What are you dressing for right now?',
        reason: 'Focuses Home for this session without changing your saved profile.',
        evidenceStatus: context.taskLocalOccasion == null
            ? HomeInformationAuthority.unknown
            : HomeInformationAuthority.currentIntention,
        options: _occasionOptions,
        destination: HomeQuestionDestination.taskLocalOccasion,
        isTaskLocal: true,
        answeredValue: context.taskLocalOccasion,
      );
    }

    return null;
  }
}
