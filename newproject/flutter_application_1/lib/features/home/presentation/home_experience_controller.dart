import 'package:flutter/foundation.dart';

import 'package:fansivibe/shared/utils/user_session.dart';

import '../domain/home_experience.dart';

class HomeExperienceController extends ChangeNotifier {
  HomeExperienceController({
    required this.repository,
    required this.currentCustomer,
    required this.sessionChanges,
    this.contextPort,
    this.knowledgePort,
    this.behaviouralPort,
    this.progressPort,
    this.routinesPort,
    this.challengesPort,
    this.unifiedPort,
    this.loadWardrobeOptions,
    this.behaviouralPolicy = const HomeBehaviouralPolicy(),
    this.now = DateTime.now,
  }) : _customer = currentCustomer(),
       _interestResolver = HomeInterestResolver(policy: behaviouralPolicy) {
    _context = _customer.authenticated
        ? HomeCustomerContext(customer: _customer)
        : HomeCustomerContext.guest(_customer);
    sessionChanges.addListener(_sessionChanged);
    UserSession.profileVersion.addListener(_onProfileChanged);
  }

  bool _ignoreOwnProfileNotification = false;

  /// Refresh goal progress after another surface (Profile) wrote the shared
  /// structured goals. Writes from this controller already refresh locally,
  /// so their own notification is ignored exactly once.
  void _onProfileChanged() {
    if (_ignoreOwnProfileNotification) {
      _ignoreOwnProfileNotification = false;
      return;
    }
    if (_disposed) return;
    final owner = currentCustomer();
    if (!owner.authenticated) return;
    _refreshStyleProgress(owner);
  }

  void _notifyProfileChanged() {
    _ignoreOwnProfileNotification = true;
    UserSession.notifyProfileChanged();
  }

  final HomeExperienceRepository repository;
  final HomeCustomer Function() currentCustomer;
  final Listenable sessionChanges;
  final HomeContextPort? contextPort;
  final HomeKnowledgePort? knowledgePort;
  final HomeBehaviouralEvidencePort? behaviouralPort;
  final HomeStyleProgressPort? progressPort;
  final HomeRoutinesPort? routinesPort;
  final HomeChallengesAndOutcomesPort? challengesPort;
  final HomeUnifiedProgressPort? unifiedPort;
  final Future<List<({String id, String label})>> Function()?
  loadWardrobeOptions;
  final HomeBehaviouralPolicy behaviouralPolicy;
  final DateTime Function() now;

  final _authority = const HomeAuthorityResolver();
  final _sufficiencyEvaluator = const HomeSufficiencyEvaluator();
  final _questionResolver = const HomeQuestionResolver();
  final _opportunityResolver = const HomeOpportunityResolver();
  final HomeInterestResolver _interestResolver;

  HomeCustomer _customer;
  late HomeCustomerContext _context;
  final _results = <HomeSource, HomeSummary>{};
  final _requests = <HomeSource, int>{};
  int _nextRequest = 0;
  int _contextRequest = 0;
  int _knowledgeRequest = 0;
  int _behaviouralRequest = 0;
  int _progressRequest = 0;
  HomeStyleProgressSnapshot? _progressSnapshot;
  int _routinesRequest = 0;
  HomeRoutinesSnapshot? _routinesSnapshot;
  bool _routineMutationInFlight = false;
  String? _routineMutationError;
  String? _routineMutationSuccess;
  final Map<String, String> _pendingRoutineIdempotencyKeys = <String, String>{};
  final Map<String, String> _pendingCheckInIdempotencyKeys = <String, String>{};
  bool _progressMutationInFlight = false;
  String? _progressMutationError;
  String? _progressMutationSuccess;
  final Map<String, String> _pendingGoalIdempotencyKeys = <String, String>{};
  final Map<String, String> _pendingTaskIdempotencyKeys = <String, String>{};
  int _challengesRequest = 0;
  HomeChallengesSnapshot? _challengesSnapshot;
  int _actionsRequest = 0;
  HomeActionsSnapshot? _actionsSnapshot;
  int _journeyRequest = 0;
  HomeJourneySnapshot? _journeySnapshot;
  int _unifiedRequest = 0;
  HomeUnifiedProgressSnapshot? _unifiedSnapshot;
  int _weeklyReviewWeekOffset = 0;
  final Set<String> _dismissedNextActionKeys = <String>{};
  bool _challengeMutationInFlight = false;
  String? _challengeMutationError;
  String? _challengeMutationSuccess;
  bool _actionMutationInFlight = false;
  String? _actionMutationError;
  String? _actionMutationSuccess;
  final Map<String, String> _pendingChallengeIdempotencyKeys =
      <String, String>{};
  final Map<String, String> _pendingActionIdempotencyKeys = <String, String>{};
  final Map<String, String> _pendingOutcomeIdempotencyKeys = <String, String>{};
  int _idempotencyNonce = 0;
  HomeDependencyAvailability _knowledgeAvailability =
      HomeDependencyAvailability.notRequested;
  HomeDependencyAvailability _behaviouralAvailability =
      HomeDependencyAvailability.notRequested;
  List<HomeKnowledgeRecord> _knowledgeRecords = const [];
  List<HomeBehaviouralEvent> _behaviouralEvents = const [];
  List<HomeBehaviouralDismissal> _behaviouralDismissals = const [];
  bool _behaviouralIsFixtureOnly = false;
  final Set<String> _dismissedOpportunities = <String>{};
  bool _disposed = false;
  static const Duration intentionFreshnessWindow = Duration(hours: 24);

  String _draftIntention = '';
  String? _submittedIntention;
  HomeValidatedIntention? _validatedIntention;
  int _latestIntentionSeq = 0;
  int _minAcceptedIntentionSeq = 0;
  String? _taskLocalOccasion;
  final Set<String> _dismissedQuestions = <String>{};
  String? _questionError;
  bool _savingQuestion = false;

  static const _editorial = HomeHero(
    label: 'THE STYLE EDIT',
    title: 'Quiet luxury',
    description: 'Explore considered layers and understated details.',
    imageAsset: 'assets/images/discover_hero_quiet_luxury.jpg',
    action: HomeAction(HomeDestination.discover),
    ctaLabel: 'Explore the edit',
  );

  bool get isSavingQuestion => _savingQuestion;
  String get draftIntention => _draftIntention;
  String? get submittedIntention => _submittedIntention;
  HomeValidatedIntention? get validatedIntention => _activeValidatedIntention();

  HomeValidatedIntention? _activeValidatedIntention() {
    final current = _validatedIntention;
    if (current == null) return null;
    final validatedAt = current.validatedAt;
    if (validatedAt != null &&
        now().difference(validatedAt) > intentionFreshnessWindow) {
      return null;
    }
    return current;
  }

  HomeStyleProgressSnapshot? get styleProgress => _progressSnapshot;
  HomeRoutinesSnapshot? get styleRoutines => _routinesSnapshot;
  List<HomeStyleRoutine> get routines =>
      _routinesSnapshot?.routines ?? const <HomeStyleRoutine>[];
  List<HomeStyleRoutine> get activeRoutines =>
      routines.where((r) => r.isActive).toList(growable: false);
  bool get isMutatingProgress => _progressMutationInFlight;
  bool get isMutatingRoutine => _routineMutationInFlight;
  String? get progressMutationError => _progressMutationError;
  String? get progressMutationSuccess => _progressMutationSuccess;
  String? get routineMutationError => _routineMutationError;
  String? get routineMutationSuccess => _routineMutationSuccess;
  HomeChallengesSnapshot? get styleChallenges => _challengesSnapshot;
  HomeActionsSnapshot? get styleActions => _actionsSnapshot;
  HomeJourneySnapshot? get styleJourney => _journeySnapshot;
  HomeUnifiedProgressSnapshot? get unifiedProgress => _unifiedSnapshot;
  int get weeklyReviewWeekOffset => _weeklyReviewWeekOffset;
  Set<String> get dismissedNextActionKeys =>
      Set.unmodifiable(_dismissedNextActionKeys);
  bool get isMutatingChallenge => _challengeMutationInFlight;
  bool get isMutatingAction => _actionMutationInFlight;
  String? get challengeMutationError => _challengeMutationError;
  String? get challengeMutationSuccess => _challengeMutationSuccess;
  String? get actionMutationError => _actionMutationError;
  String? get actionMutationSuccess => _actionMutationSuccess;

  HomeRoutinesPort? get _effectiveRoutinesPort =>
      routinesPort ??
      (progressPort is HomeRoutinesPort
          ? progressPort as HomeRoutinesPort
          : null);

  HomeUnifiedProgressPort? get _effectiveUnifiedPort =>
      unifiedPort ??
      (progressPort is HomeUnifiedProgressPort
          ? progressPort as HomeUnifiedProgressPort
          : null);

  void clearProgressMutationMessages() {
    if (_progressMutationError == null && _progressMutationSuccess == null) {
      return;
    }
    _progressMutationError = null;
    _progressMutationSuccess = null;
    notifyListeners();
  }

  HomeCustomerContext _effectiveContext() {
    final goals = _progressSnapshot?.goals;
    final ranked =
        goals
            ?.where((g) => g.isActive && g.status != HomeGoalStatus.paused)
            .toList()
          ?..sort((a, b) {
            final rank = (a.priorityRank ?? 9999).compareTo(
              b.priorityRank ?? 9999,
            );
            if (rank != 0) return rank;
            final priority = (a.priority ?? HomeGoalPriority.medium).index
                .compareTo((b.priority ?? HomeGoalPriority.medium).index);
            if (priority != 0) return priority;
            final date = (a.targetDate ?? '9999').compareTo(
              b.targetDate ?? '9999',
            );
            return date == 0 ? a.goalId.compareTo(b.goalId) : date;
          });
    final activeIntention = _activeValidatedIntention();
    return _context.copyWith(
      activeGoals:
          ranked != null &&
              _progressSnapshot?.availability ==
                  HomeDependencyAvailability.ready
          ? [
              for (final g in ranked)
                HomeGoalSummary(
                  id: g.goalId,
                  category: g.category,
                  outcome: g.desiredOutcome,
                  status: g.status.wireValue,
                  targetDate: g.targetDate,
                ),
            ]
          : _progressSnapshot?.availability == HomeDependencyAvailability.empty
          ? const []
          : null,
      customer: _customer,
      currentIntention: activeIntention?.title,
      clearIntention: activeIntention == null,
      validatedIntention: activeIntention,
      clearValidatedIntention: activeIntention == null,
      taskLocalOccasion: _taskLocalOccasion,
      clearTaskLocalOccasion: _taskLocalOccasion == null,
    );
  }

  HomeExperience get experience => compose();
  HomeExperience compose({bool Function(HomeCustomerContext)? dailyEligible}) {
    final resources = Map<HomeSource, HomeSummary>.unmodifiable({
      for (final source in HomeSource.values)
        source: _results[source] ?? const HomeSummary.unavailable(),
    });
    final effectiveContext = _effectiveContext();
    final emergingInterests = _interestResolver.resolve(
      context: effectiveContext,
      events: _behaviouralEvents,
      dismissals: _behaviouralDismissals,
      now: now(),
    );
    final opportunities = _evaluateOpportunities(
      effectiveContext,
      resources,
      emergingInterests,
    );
    final dailyAvailable = dailyEligible?.call(effectiveContext) ?? false;
    final hero = _selectHero(
      effectiveContext,
      resources,
      emergingInterests,
      opportunities,
      dailyAvailable,
    );
    final assistance = _buildAssistance(effectiveContext, emergingInterests);
    final adaptive = _buildAdaptive(effectiveContext, hero);
    final sufficiency = _sufficiencyEvaluator.evaluateAll(
      effectiveContext,
      resources,
    );
    final activeQuestion = _questionResolver.resolve(
      context: effectiveContext,
      dismissedQuestionIds: _dismissedQuestions,
    );
    final tags = _buildContextTags(effectiveContext);
    final insights = _buildInsights(
      effectiveContext,
      hero,
      sufficiency,
      opportunities,
    );
    final decisionStatus = _buildDecisionStatus(effectiveContext);
    final handoff = HomeStylistHandoff.fromContext(
      effectiveContext,
      intention: effectiveContext.validatedIntention?.title,
      exactReferenceId: hero.referenceId,
      exactReferenceTitle: hero.referenceId != null ? hero.title : null,
      domain: _domainForDestination(hero.action.destination),
    );

    return HomeExperience(
      customer: _customer,
      hero: hero,
      dailyPrimary:
          dailyAvailable &&
          effectiveContext.validatedIntention == null &&
          effectiveContext.currentIntention == null &&
          effectiveContext.taskLocalOccasion == null &&
          hero.action.event == null &&
          effectiveContext.activeGoals.isEmpty &&
          !effectiveContext.hasUnfinishedJourney,
      intention: effectiveContext.validatedIntention?.title,
      assistance: assistance,
      resources: resources,
      adaptive: adaptive,
      context: effectiveContext,
      sufficiency: sufficiency,
      activeQuestion: activeQuestion,
      questionError: _questionError,
      contextTags: tags,
      knowledgeAvailability: _knowledgeAvailability,
      behaviouralAvailability: _behaviouralAvailability,
      behaviouralIsFixtureOnly: _behaviouralIsFixtureOnly,
      emergingInterests: emergingInterests,
      insights: insights,
      opportunities: opportunities,
      decisionStatus: decisionStatus,
      stylistHandoff: handoff,
    );
  }

  HomeAction intentionAction(String value) {
    final trimmed = value.trim();
    final submitted = trimmed.isEmpty ? null : trimmed;
    _submittedIntention = submitted;
    final effectiveContext = _effectiveContext();
    final handoff = HomeStylistHandoff.fromContext(
      effectiveContext,
      intention: submitted,
      domain: submitted != null
          ? _domainForDestination(_destinationForIntention(submitted))
          : null,
    );
    return HomeAction(
      HomeDestination.stylist,
      intention: submitted,
      handoff: handoff,
    );
  }

  /// Updates the editable draft input without modifying the Active Home focus.
  void updateIntentionDraft(String value) {
    _draftIntention = value;
  }

  /// Records an explicitly submitted request without changing the previous
  /// valid Home state until intelligence validates it.
  void recordSubmittedIntention(String value) {
    final trimmed = value.trim();
    _submittedIntention = trimmed.isEmpty ? null : trimmed;
  }

  /// Issues a monotonically increasing sequence number for a Home Stylist request.
  int nextIntentionSequence() => ++_latestIntentionSeq;

  /// Marks the active validated intention as completed and reverts Home focus.
  void completeValidatedIntention() {
    if (_disposed) return;
    _validatedIntention = null;
    _submittedIntention = null;
    _minAcceptedIntentionSeq = ++_latestIntentionSeq;
    notifyListeners();
  }

  /// Cancels the active validated intention without mutating saved preferences.
  void cancelValidatedIntention() {
    if (_disposed) return;
    _validatedIntention = null;
    _submittedIntention = null;
    _minAcceptedIntentionSeq = ++_latestIntentionSeq;
    notifyListeners();
  }

  /// Applies a Stylist intelligence outcome to Adaptive Home only when the
  /// outcome represents a validated, sufficiently understood appearance intention.
  void applyStylistOutcome(StylistOutcome outcome) {
    if (_disposed) return;
    final current = currentCustomer();
    if (!current.authenticated || outcome.epoch != current.epoch) return;
    if (outcome.sequence != null &&
        outcome.sequence! < _minAcceptedIntentionSeq) {
      return;
    }
    final resolved = resolveValidatedIntention(outcome, now: now());
    if (resolved == null) return;
    if (outcome.sequence != null) {
      if (outcome.sequence! > _latestIntentionSeq) {
        _latestIntentionSeq = outcome.sequence!;
      }
      _minAcceptedIntentionSeq = outcome.sequence!;
    }
    _validatedIntention = resolved;
    notifyListeners();
    _refreshUnifiedProgress(current);
  }

  @visibleForTesting
  static HomeValidatedIntention? resolveValidatedIntention(
    StylistOutcome outcome, {
    DateTime? now,
  }) {
    final intent = outcome.intent.trim().toLowerCase();
    const nonActionable = {
      '',
      'unknown',
      'clarify',
      'greeting',
      'thanks',
      'navigate',
      'tip',
    };
    if (nonActionable.contains(intent)) return null;
    final stamp = now ?? DateTime.now();

    if (intent == 'hairstyle') {
      if (outcome.hasClarifications && !outcome.hasCards) return null;
      final cardTitle = outcome.primaryCardTitle?.trim();
      return HomeValidatedIntention(
        domain: HomeTaskDomain.hair,
        destination: HomeDestination.hairstyle,
        title: (cardTitle != null && cardTitle.isNotEmpty)
            ? 'Hairstyle: $cardTitle'
            : 'Hairstyle direction',
        description:
            'Explore hairstyle shapes and proportions tailored to your profile.',
        ctaLabel: 'Open Hairstyle',
        referenceId: outcome.primaryCardReferenceId,
        validatedAt: stamp,
      );
    }

    if (intent == 'grooming') {
      if (outcome.hasClarifications && !outcome.hasCards) return null;
      final cardTitle = outcome.primaryCardTitle?.trim();
      return HomeValidatedIntention(
        domain: HomeTaskDomain.grooming,
        destination: HomeDestination.grooming,
        title: (cardTitle != null && cardTitle.isNotEmpty)
            ? 'Grooming: $cardTitle'
            : 'Grooming & beard direction',
        description:
            'Refine your grooming and beard routine with focused options.',
        ctaLabel: 'Open Grooming',
        referenceId: outcome.primaryCardReferenceId,
        validatedAt: stamp,
      );
    }

    if (intent == 'wardrobe') {
      if (outcome.hasClarifications &&
          !outcome.hasCards &&
          outcome.outfitStatus == null) {
        return null;
      }
      final occasion = _normalizedOccasion(outcome.occasion);
      final occasionLabel = occasion != null ? _occasionLabel(occasion) : null;
      return HomeValidatedIntention(
        domain: HomeTaskDomain.outfitCreation,
        destination: HomeDestination.wardrobe,
        title: occasionLabel != null
            ? 'Wardrobe outfit for $occasionLabel'
            : 'Wardrobe outfit direction',
        description: 'Style complete combinations from pieces you already own.',
        ctaLabel: 'Open Wardrobe',
        occasion: occasion,
        referenceId: outcome.primaryCardReferenceId,
        validatedAt: stamp,
      );
    }

    if (intent == 'outfit' || intent == 'clothing_intelligence') {
      final occasion = _normalizedOccasion(outcome.occasion);
      if (outcome.hasClarifications && !outcome.hasCards && occasion == null) {
        return null;
      }
      if (!outcome.hasCards &&
          occasion == null &&
          outcome.outfitStatus == null) {
        return null;
      }
      final occasionLabel = occasion != null ? _occasionLabel(occasion) : null;
      return HomeValidatedIntention(
        domain: HomeTaskDomain.outfitCreation,
        destination: HomeDestination.outfit,
        title: occasionLabel != null
            ? 'Outfit direction for $occasionLabel'
            : 'Curated outfit direction',
        description: occasionLabel != null
            ? 'Your Stylist direction for $occasionLabel is ready to explore.'
            : 'Explore outfit combinations tailored to your current focus.',
        ctaLabel: 'Build an Outfit',
        occasion: occasion,
        referenceId: outcome.primaryCardReferenceId,
        validatedAt: stamp,
      );
    }

    return null;
  }

  static String? _normalizedOccasion(String? raw) {
    final trimmed = raw?.trim().toLowerCase();
    if (trimmed == null || trimmed.isEmpty || trimmed == 'today') return null;
    return trimmed;
  }

  static String _occasionLabel(String occasion) => switch (occasion) {
    'office' => 'office & work',
    'formal' => 'formal events',
    'date' => 'date night',
    'party' => 'a party',
    'travel' => 'travel',
    'casual' => 'casual wear',
    _ => occasion,
  };

  void dismissQuestion(String questionId) {
    _dismissedQuestions.add(questionId);
    _questionError = null;
    notifyListeners();
  }

  void clearTaskLocalOccasion() {
    _taskLocalOccasion = null;
    _dismissedQuestions.remove('q_task_occasion');
    _questionError = null;
    notifyListeners();
  }

  /// Scoped dismissal of an inferred suggestion or opportunity.
  ///
  /// Does not mutate the authoritative customer profile or create a global
  /// dislike.
  Future<void> dismissOpportunity(
    String opportunityId, {
    HomeTaskDomain? domain,
    String? subjectId,
  }) async {
    _dismissedOpportunities.add(opportunityId);
    if (subjectId != null && subjectId.trim().isNotEmpty) {
      _dismissedOpportunities.add(subjectId.trim());
      if (domain != null) {
        _behaviouralDismissals = List.unmodifiable([
          ..._behaviouralDismissals,
          HomeBehaviouralDismissal(
            subjectId: subjectId.trim(),
            domain: domain,
            dismissedAt: now(),
          ),
        ]);
      }
    }
    notifyListeners();
    final port = behaviouralPort;
    final owner = _customer;
    if (port != null && owner.authenticated && domain != null) {
      try {
        await port.dismissSuggestion(
          customer: owner,
          suggestionId: subjectId ?? opportunityId,
          domain: domain,
        );
      } catch (_) {
        // Scoped local dismissal remains effective even if remote dismiss fails.
      }
    }
  }

  void setTaskLocalOccasion(String? value) {
    if (_disposed || _taskLocalOccasion == value) return;
    _taskLocalOccasion = value;
    _context = _context.copyWith(
      taskLocalOccasion: value,
      clearTaskLocalOccasion: value == null,
    );
    notifyListeners();
  }

  Future<bool> answerQuestion(
    HomeContextualQuestion question,
    String value,
  ) async {
    final owner = _customer;
    if (question.isTaskLocal) {
      _questionError = null;
      _taskLocalOccasion = value;
      notifyListeners();
      return true;
    }
    if (!owner.authenticated || contextPort == null) {
      _questionError = 'Sign in to save profile preferences.';
      notifyListeners();
      return false;
    }
    if (_savingQuestion) return false;
    _questionError = null;
    _savingQuestion = true;
    notifyListeners();
    HomeCustomerContext? updated;
    try {
      updated = await contextPort!.persistQuestionAnswer(
        customer: owner,
        question: question,
        value: value,
      );
    } catch (_) {
      updated = null;
    }
    if (_disposed) return false;
    final current = currentCustomer();
    if (!current.authenticated || current.epoch != owner.epoch) {
      return false;
    }
    _savingQuestion = false;
    if (updated == null) {
      _questionError = 'Could not save your answer. Please try again.';
      notifyListeners();
      return false;
    }
    if (updated.profileRevision != null &&
        _context.profileRevision != null &&
        updated.profileRevision! < _context.profileRevision!) {
      _questionError = 'Your profile was updated elsewhere. Refreshing.';
      notifyListeners();
      await _refreshContext(owner);
      return false;
    }
    _context = updated.copyWith(
      upcomingOccasions: _context.upcomingOccasions,
      eventsAvailability: _context.eventsAvailability,
      eventsPartialCoverage: _context.eventsPartialCoverage,
    );
    notifyListeners();
    return true;
  }

  void _sessionChanged() {
    _customer = currentCustomer();
    _draftIntention = '';
    _submittedIntention = null;
    _validatedIntention = null;
    _minAcceptedIntentionSeq = ++_latestIntentionSeq;
    _taskLocalOccasion = null;
    _dismissedQuestions.clear();
    _questionError = null;
    _savingQuestion = false;
    _context = _customer.authenticated
        ? HomeCustomerContext(customer: _customer)
        : HomeCustomerContext.guest(_customer);
    _results.clear();
    _requests.clear();
    _contextRequest++;
    _knowledgeRequest++;
    _behaviouralRequest++;
    _progressRequest++;
    _progressSnapshot = null;
    _routinesRequest++;
    _routinesSnapshot = null;
    _routineMutationInFlight = false;
    _routineMutationError = null;
    _routineMutationSuccess = null;
    _pendingRoutineIdempotencyKeys.clear();
    _pendingCheckInIdempotencyKeys.clear();
    _progressMutationInFlight = false;
    _progressMutationError = null;
    _progressMutationSuccess = null;
    _pendingGoalIdempotencyKeys.clear();
    _pendingTaskIdempotencyKeys.clear();
    _challengesRequest++;
    _challengesSnapshot = null;
    _actionsRequest++;
    _actionsSnapshot = null;
    _journeyRequest++;
    _journeySnapshot = null;
    _unifiedRequest++;
    _unifiedSnapshot = null;
    _weeklyReviewWeekOffset = 0;
    _dismissedNextActionKeys.clear();
    _challengeMutationInFlight = false;
    _challengeMutationError = null;
    _challengeMutationSuccess = null;
    _actionMutationInFlight = false;
    _actionMutationError = null;
    _actionMutationSuccess = null;
    _pendingChallengeIdempotencyKeys.clear();
    _pendingActionIdempotencyKeys.clear();
    _pendingOutcomeIdempotencyKeys.clear();
    _knowledgeAvailability = HomeDependencyAvailability.notRequested;
    _behaviouralAvailability = HomeDependencyAvailability.notRequested;
    _knowledgeRecords = const [];
    _behaviouralEvents = const [];
    _behaviouralDismissals = const [];
    _behaviouralIsFixtureOnly = false;
    _dismissedOpportunities.clear();
    notifyListeners();
    refresh();
  }

  Future<void> refresh() async {
    final owner = currentCustomer();
    if (owner.epoch != _customer.epoch ||
        owner.authenticated != _customer.authenticated) {
      _sessionChanged();
      return;
    }
    _customer = owner;
    if (!owner.authenticated) {
      _behaviouralAvailability = HomeDependencyAvailability.unauthorized;
      _behaviouralEvents = const [];
      await _refreshKnowledge(owner);
      return;
    }
    await Future.wait([
      ...HomeSource.values.map(retry),
      _refreshContext(owner).then(
        (_) =>
            Future.wait([_refreshKnowledge(owner), _refreshBehavioural(owner)]),
      ),
    ]);
  }

  Future<void> retryKnowledge() => _refreshKnowledge(currentCustomer());

  Future<void> _refreshKnowledge(HomeCustomer owner) async {
    final port = knowledgePort;
    if (port == null || _disposed) return;
    final request = ++_knowledgeRequest;
    _knowledgeAvailability = HomeDependencyAvailability.loading;
    notifyListeners();
    HomeKnowledgeQueryResult result;
    try {
      result = await port.fetchQualifiedKnowledge(
        customer: owner,
        context: _context,
      );
    } catch (_) {
      result = HomeKnowledgeQueryResult.unavailable(
        epoch: owner.epoch,
        errorReason: 'knowledge_fetch_failed',
      );
    }
    if (_disposed || request != _knowledgeRequest) return;
    final current = currentCustomer();
    if (current.epoch != owner.epoch ||
        current.authenticated != owner.authenticated ||
        result.epoch != current.epoch) {
      return;
    }
    _knowledgeAvailability = result.availability;
    _knowledgeRecords = result.records;
    notifyListeners();
  }

  Future<void> _refreshContext(HomeCustomer owner) async {
    final port = contextPort;
    if (port == null || _disposed || !owner.authenticated) return;
    final request = ++_contextRequest;
    try {
      final projected = await port.readContext(owner);
      if (_disposed || request != _contextRequest) return;
      final current = currentCustomer();
      if (!current.authenticated || current.epoch != owner.epoch) return;
      final prevPerm = _context.learningPermission;
      _context = projected;
      final nextPerm = projected.learningPermission;
      if (!nextPerm.available || !nextPerm.enabled) {
        _invalidateBehaviouralLearning(
          availability: HomeDependencyAvailability.unauthorized,
        );
      } else if (prevPerm.evidenceCutoffAt != nextPerm.evidenceCutoffAt) {
        _invalidateBehaviouralLearning(
          availability: HomeDependencyAvailability.notRequested,
        );
      }
      notifyListeners();
    } catch (_) {
      if (_disposed ||
          request != _contextRequest ||
          currentCustomer().epoch != owner.epoch) {
        return;
      }
      _context = HomeCustomerContext(
        customer: owner,
        profileAvailability: HomeDependencyAvailability.unavailable,
        eventsAvailability: HomeDependencyAvailability.unavailable,
      );
      _invalidateBehaviouralLearning(
        availability: HomeDependencyAvailability.unavailable,
      );
      notifyListeners();
    }
  }

  void _invalidateBehaviouralLearning({
    required HomeDependencyAvailability availability,
  }) {
    _behaviouralRequest++;
    _behaviouralAvailability = availability;
    _behaviouralEvents = const [];
    _behaviouralDismissals = const [];
    _behaviouralIsFixtureOnly = false;
  }

  Future<void> _refreshBehavioural(HomeCustomer owner) async {
    final port = behaviouralPort;
    if (port == null || _disposed) return;
    if (!owner.authenticated ||
        !_context.learningPermission.available ||
        !_context.learningPermission.enabled) {
      _invalidateBehaviouralLearning(
        availability: HomeDependencyAvailability.unauthorized,
      );
      notifyListeners();
      return;
    }
    final request = ++_behaviouralRequest;
    _behaviouralAvailability = HomeDependencyAvailability.loading;
    notifyListeners();
    HomeBehaviouralEvidenceResult result;
    try {
      result = await port.readEvidence(customer: owner, context: _context);
    } catch (_) {
      result = HomeBehaviouralEvidenceResult.unavailable(
        epoch: owner.epoch,
        errorReason: 'behavioural_fetch_failed',
      );
    }
    if (_disposed || request != _behaviouralRequest) return;
    final current = currentCustomer();
    if (!current.authenticated ||
        current.epoch != owner.epoch ||
        result.epoch != current.epoch ||
        !_context.learningPermission.available ||
        !_context.learningPermission.enabled) {
      _invalidateBehaviouralLearning(
        availability: HomeDependencyAvailability.unauthorized,
      );
      notifyListeners();
      return;
    }
    _behaviouralAvailability = result.availability;
    _behaviouralEvents = result.events;
    _behaviouralDismissals = result.dismissals;
    _behaviouralIsFixtureOnly = result.isFixtureOnly;
    notifyListeners();
  }

  Future<void> retry(HomeSource source) async {
    final owner = _customer;
    if (_disposed || !owner.authenticated) return;
    if (source == HomeSource.progress &&
        (progressPort != null ||
            _effectiveRoutinesPort != null ||
            challengesPort != null)) {
      await Future.wait([
        if (progressPort != null) _refreshStyleProgress(owner),
        if (_effectiveRoutinesPort != null) _refreshRoutines(owner),
        if (challengesPort != null) _refreshChallenges(owner),
        if (challengesPort != null) _refreshActions(owner),
        if (challengesPort != null) _refreshJourney(owner),
        if (_effectiveUnifiedPort != null) _refreshUnifiedProgress(owner),
      ]);
      return;
    }
    final request = ++_nextRequest;
    _requests[source] = request;
    _results[source] = const HomeSummary.loading();
    notifyListeners();
    HomeSummary result;
    try {
      result = await repository.read(source, owner);
    } catch (_) {
      result = const HomeSummary.unavailable(retryable: true);
    }
    if (_disposed || _requests[source] != request) return;
    final current = currentCustomer();
    if (!current.authenticated || current.epoch != owner.epoch) return;
    _results[source] = result;
    notifyListeners();
  }

  Future<void> _refreshStyleProgress(HomeCustomer owner) async {
    final port = progressPort;
    if (port == null || _disposed || !owner.authenticated) return;
    final request = ++_progressRequest;
    _results[HomeSource.progress] = const HomeSummary.loading();
    notifyListeners();
    HomeStyleProgressSnapshot snapshot;
    try {
      snapshot = await port.loadProgress(epoch: owner.epoch);
    } catch (_) {
      snapshot = HomeStyleProgressSnapshot.unavailable(
        epoch: owner.epoch,
        errorReason: 'progress_load_failed',
      );
    }
    if (_disposed || request != _progressRequest) return;
    final current = currentCustomer();
    if (!current.authenticated ||
        current.epoch != owner.epoch ||
        snapshot.epoch != current.epoch) {
      return;
    }
    _progressRequest++;
    _progressSnapshot = snapshot;
    if (snapshot.availability == HomeDependencyAvailability.ready) {
      final activeCount = snapshot.activeGoalsCount;
      _results[HomeSource.progress] = activeCount == 0
          ? HomeSummary.empty(now())
          : HomeSummary.ready(now(), count: activeCount);
    } else if (snapshot.availability == HomeDependencyAvailability.empty) {
      _results[HomeSource.progress] = HomeSummary.empty(now());
    } else {
      _results[HomeSource.progress] = const HomeSummary.unavailable(
        retryable: true,
      );
    }
    notifyListeners();
  }

  Future<void> retryRoutines() => _refreshRoutines(currentCustomer());

  Future<void> _refreshRoutines(HomeCustomer owner) async {
    final port = _effectiveRoutinesPort;
    if (port == null || _disposed || !owner.authenticated) return;
    final request = ++_routinesRequest;
    notifyListeners();
    HomeRoutinesSnapshot snapshot;
    try {
      snapshot = await port.loadRoutines(epoch: owner.epoch);
    } catch (_) {
      snapshot = HomeRoutinesSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: owner.epoch,
        errorReason: 'routines_load_failed',
      );
    }
    if (_disposed || request != _routinesRequest) return;
    final current = currentCustomer();
    if (!current.authenticated ||
        current.epoch != owner.epoch ||
        snapshot.epoch != current.epoch) {
      return;
    }
    _routinesRequest++;
    _routinesSnapshot = snapshot;
    notifyListeners();
  }

  void _applyConfirmedRoutine(HomeStyleRoutine updated, int epoch, String msg) {
    final current = currentCustomer();
    if (!current.authenticated || current.epoch != epoch) return;
    _routinesRequest++;
    final existing = _routinesSnapshot?.routines ?? const <HomeStyleRoutine>[];
    final next = <HomeStyleRoutine>[];
    var replaced = false;
    for (final item in existing) {
      if (item.routineId == updated.routineId) {
        if (updated.lifecycleState != HomeRoutineLifecycle.archived) {
          next.add(updated);
        }
        replaced = true;
      } else {
        next.add(item);
      }
    }
    if (!replaced && updated.lifecycleState != HomeRoutineLifecycle.archived) {
      next.add(updated);
    }
    _routinesSnapshot = HomeRoutinesSnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      routines: next,
    );
    _routineMutationSuccess = msg;
    _routineMutationError = null;
    _refreshUnifiedProgress(current);
  }

  Future<bool> createRoutine({
    required String title,
    required String domain,
    required HomeScheduleKind scheduleKind,
    List<int>? weekdays,
    String timezone = 'UTC',
    String? description,
    String? goalId,
    String? linkedResourceId,
    String? linkedResourceType,
    String? linkedResourceRevision,
  }) async {
    final port = _effectiveRoutinesPort;
    final owner = currentCustomer();
    if (port == null || !owner.authenticated || _routineMutationInFlight) {
      return false;
    }
    final intentKey =
        '${owner.epoch}|$title|$domain|${scheduleKind.wireValue}|${weekdays?.join(",") ?? ""}|$timezone|${goalId ?? ""}|${linkedResourceType ?? ""}|${linkedResourceId ?? ""}';
    final idemKey = _pendingRoutineIdempotencyKeys.putIfAbsent(
      intentKey,
      () => 'routine-${owner.epoch}-${++_idempotencyNonce}',
    );
    _routineMutationInFlight = true;
    _routineMutationError = null;
    _routineMutationSuccess = null;
    notifyListeners();

    final res = await port.createRoutine(
      epoch: owner.epoch,
      title: title,
      domain: domain,
      scheduleKind: scheduleKind,
      weekdays: weekdays,
      timezone: timezone,
      description: description,
      goalId: goalId,
      linkedResourceId: linkedResourceId,
      linkedResourceType: linkedResourceType,
      linkedResourceRevision: linkedResourceRevision,
      idempotencyKey: idemKey,
    );
    if (_disposed) return false;
    final after = currentCustomer();
    if (!after.authenticated || after.epoch != owner.epoch) {
      return false;
    }
    if (res.unauthorized) {
      _routineMutationInFlight = false;
      _routineMutationError = res.errorMessage ?? 'Please sign in again.';
      notifyListeners();
      return false;
    }
    _routineMutationInFlight = false;
    if (!res.ok || res.value == null) {
      if (res.staleConflict || res.validationError) {
        _pendingRoutineIdempotencyKeys.remove(intentKey);
      }
      _routineMutationError = res.errorMessage ?? 'Unable to save routine.';
      notifyListeners();
      return false;
    }
    _pendingRoutineIdempotencyKeys.remove(intentKey);
    _applyConfirmedRoutine(res.value!, owner.epoch, 'Routine added.');
    notifyListeners();
    return true;
  }

  Future<bool> updateRoutine({
    required HomeStyleRoutine routine,
    String? title,
    String? description,
    HomeRoutineLifecycle? lifecycleState,
    HomeScheduleKind? scheduleKind,
    List<int>? weekdays,
    String? timezone,
  }) async {
    final port = _effectiveRoutinesPort;
    final owner = currentCustomer();
    if (port == null || !owner.authenticated || _routineMutationInFlight) {
      return false;
    }
    _routineMutationInFlight = true;
    _routineMutationError = null;
    _routineMutationSuccess = null;
    notifyListeners();

    final res = await port.updateRoutine(
      epoch: owner.epoch,
      routineId: routine.routineId,
      expectedVersion: routine.version,
      title: title,
      description: description,
      lifecycleState: lifecycleState,
      scheduleKind: scheduleKind,
      weekdays: weekdays,
      timezone: timezone,
    );
    if (_disposed) return false;
    final after = currentCustomer();
    if (!after.authenticated || after.epoch != owner.epoch) {
      return false;
    }
    if (res.unauthorized) {
      _routineMutationInFlight = false;
      _routineMutationError = res.errorMessage ?? 'Please sign in again.';
      notifyListeners();
      return false;
    }
    _routineMutationInFlight = false;
    if (!res.ok || res.value == null) {
      _routineMutationError = res.errorMessage ?? 'Unable to update routine.';
      notifyListeners();
      if (res.staleConflict) {
        await _refreshRoutines(after);
      }
      return false;
    }
    _applyConfirmedRoutine(res.value!, owner.epoch, 'Routine updated.');
    notifyListeners();
    return true;
  }

  Future<bool> recordRoutineCheckIn({
    required HomeStyleRoutine routine,
    required String action,
    String? scheduledDate,
    String? correctionReason,
  }) async {
    final port = _effectiveRoutinesPort;
    final owner = currentCustomer();
    if (port == null || !owner.authenticated || _routineMutationInFlight) {
      return false;
    }
    final intentKey =
        '${owner.epoch}|${routine.routineId}|$action|${scheduledDate ?? "today"}';
    final idemKey = _pendingCheckInIdempotencyKeys.putIfAbsent(
      intentKey,
      () => 'checkin-${owner.epoch}-${++_idempotencyNonce}',
    );
    _routineMutationInFlight = true;
    _routineMutationError = null;
    _routineMutationSuccess = null;
    notifyListeners();

    final res = await port.recordCheckIn(
      epoch: owner.epoch,
      routineId: routine.routineId,
      action: action,
      scheduledDate: scheduledDate,
      correctionReason: correctionReason,
      idempotencyKey: idemKey,
    );
    if (_disposed) return false;
    final after = currentCustomer();
    if (!after.authenticated || after.epoch != owner.epoch) {
      return false;
    }
    if (res.unauthorized) {
      _routineMutationInFlight = false;
      _routineMutationError = res.errorMessage ?? 'Please sign in again.';
      notifyListeners();
      return false;
    }
    _routineMutationInFlight = false;
    if (!res.ok || res.value == null) {
      if (res.staleConflict || res.validationError) {
        _pendingCheckInIdempotencyKeys.remove(intentKey);
      }
      _routineMutationError = res.errorMessage ?? 'Unable to record check-in.';
      notifyListeners();
      return false;
    }
    _pendingCheckInIdempotencyKeys.remove(intentKey);
    final msg = action == 'undo' || action == 'correct_undo'
        ? 'Check-in undone.'
        : 'Check-in saved.';
    _applyConfirmedRoutine(res.value!, owner.epoch, msg);
    notifyListeners();
    return true;
  }

  Future<bool> createStyleGoal({
    required String category,
    required String desiredOutcome,
    HomeGoalPriority? priority,
    int? priorityRank,
    String? targetDate,
    String? idempotencyKey,
  }) async {
    final port = progressPort;
    final owner = currentCustomer();
    final version = _progressSnapshot?.profileVersion;
    if (port == null ||
        _disposed ||
        !owner.authenticated ||
        _progressMutationInFlight ||
        version == null) {
      return false;
    }
    _progressMutationInFlight = true;
    _progressMutationError = null;
    _progressMutationSuccess = null;
    notifyListeners();

    final signature =
        '${owner.epoch}|$category|$desiredOutcome|${priority?.wireValue}|$priorityRank|$targetDate';
    final effectiveKey =
        idempotencyKey ??
        _pendingGoalIdempotencyKeys.putIfAbsent(
          signature,
          () =>
              'goal_${owner.epoch}_${now().microsecondsSinceEpoch}_${++_idempotencyNonce}',
        );

    final res = await port.createGoal(
      epoch: owner.epoch,
      expectedVersion: version,
      category: category,
      desiredOutcome: desiredOutcome,
      priority: priority,
      priorityRank: priorityRank,
      targetDate: targetDate,
      idempotencyKey: effectiveKey,
    );
    if (_disposed) return false;
    final current = currentCustomer();
    if (!current.authenticated || current.epoch != owner.epoch) {
      return false;
    }
    _progressMutationInFlight = false;
    if (!res.ok || res.value == null || res.profileVersion == null) {
      if (res.validationError || res.unauthorized) {
        _pendingGoalIdempotencyKeys.remove(signature);
      }
      _progressMutationError =
          res.errorMessage ?? 'Could not save your goal. Try again.';
      notifyListeners();
      return false;
    }
    _pendingGoalIdempotencyKeys.remove(signature);
    final existing = _progressSnapshot?.goals ?? const <HomeStyleGoal>[];
    final nextGoals = [
      for (final g in existing)
        if (g.goalId != res.value!.goalId) g,
      res.value!,
    ];
    _applyConfirmedProgressSnapshot(
      epoch: owner.epoch,
      version: res.profileVersion!,
      goals: nextGoals,
      message: 'Goal saved.',
    );
    _notifyProfileChanged();
    return true;
  }

  Future<bool> updateStyleGoal({
    required String goalId,
    String? desiredOutcome,
    HomeGoalPriority? priority,
    int? priorityRank,
    HomeGoalStatus? status,
  }) async {
    final port = progressPort;
    final owner = currentCustomer();
    final version = _progressSnapshot?.profileVersion;
    if (port == null ||
        _disposed ||
        !owner.authenticated ||
        _progressMutationInFlight ||
        version == null) {
      return false;
    }
    _progressMutationInFlight = true;
    _progressMutationError = null;
    _progressMutationSuccess = null;
    notifyListeners();

    final res = await port.updateGoal(
      epoch: owner.epoch,
      goalId: goalId,
      expectedVersion: version,
      desiredOutcome: desiredOutcome,
      priority: priority,
      priorityRank: priorityRank,
      status: status,
    );
    if (_disposed) return false;
    final current = currentCustomer();
    if (!current.authenticated || current.epoch != owner.epoch) {
      return false;
    }
    _progressMutationInFlight = false;
    if (!res.ok || res.value == null || res.profileVersion == null) {
      _progressMutationError =
          res.errorMessage ?? 'Could not update your goal. Try again.';
      notifyListeners();
      return false;
    }
    final existing = _progressSnapshot?.goals ?? const <HomeStyleGoal>[];
    final nextGoals = [
      for (final g in existing) g.goalId == goalId ? res.value! : g,
    ];
    _applyConfirmedProgressSnapshot(
      epoch: owner.epoch,
      version: res.profileVersion!,
      goals: nextGoals,
      message: 'Goal updated.',
    );
    _notifyProfileChanged();
    return true;
  }

  Future<bool> createPreparationTask({
    required String goalId,
    required String title,
    String? description,
    String? idempotencyKey,
  }) async {
    final port = progressPort;
    final owner = currentCustomer();
    if (port == null ||
        _disposed ||
        !owner.authenticated ||
        _progressMutationInFlight) {
      return false;
    }
    _progressMutationInFlight = true;
    _progressMutationError = null;
    _progressMutationSuccess = null;
    notifyListeners();

    final taskSignature = '${owner.epoch}|$goalId|$title|$description';
    final effectiveKey =
        idempotencyKey ??
        _pendingTaskIdempotencyKeys.putIfAbsent(
          taskSignature,
          () =>
              'task_${owner.epoch}_${now().microsecondsSinceEpoch}_${++_idempotencyNonce}',
        );

    final res = await port.createTask(
      epoch: owner.epoch,
      goalId: goalId,
      title: title,
      description: description,
      idempotencyKey: effectiveKey,
    );
    if (_disposed) return false;
    final current = currentCustomer();
    if (!current.authenticated || current.epoch != owner.epoch) {
      return false;
    }
    _progressMutationInFlight = false;
    if (!res.ok || res.value == null) {
      if (res.validationError || res.unauthorized) {
        _pendingTaskIdempotencyKeys.remove(taskSignature);
      }
      _progressMutationError =
          res.errorMessage ?? 'Could not add preparation task.';
      notifyListeners();
      return false;
    }
    _pendingTaskIdempotencyKeys.remove(taskSignature);
    final existing = _progressSnapshot?.goals ?? const <HomeStyleGoal>[];
    final nextGoals = [
      for (final g in existing)
        if (g.goalId == goalId)
          g.copyWith(
            preparationProgress: res.value!.progress,
            tasks: [
              for (final t in g.tasks)
                if (t.taskId != res.value!.task.taskId) t,
              res.value!.task,
            ],
          )
        else
          g,
    ];
    _applyConfirmedProgressSnapshot(
      epoch: owner.epoch,
      version: _progressSnapshot?.profileVersion ?? 0,
      goals: nextGoals,
      message: 'Preparation task added.',
    );
    return true;
  }

  Future<bool> togglePreparationTask({
    required String goalId,
    required HomePreparationTask task,
  }) async {
    final port = progressPort;
    final owner = currentCustomer();
    if (port == null ||
        _disposed ||
        !owner.authenticated ||
        _progressMutationInFlight) {
      return false;
    }
    _progressMutationInFlight = true;
    _progressMutationError = null;
    _progressMutationSuccess = null;
    notifyListeners();

    final nextCompleted = !task.isCompleted;
    final res = await port.updateTask(
      epoch: owner.epoch,
      taskId: task.taskId,
      expectedVersion: task.version,
      isCompleted: nextCompleted,
    );
    if (_disposed) return false;
    final current = currentCustomer();
    if (!current.authenticated || current.epoch != owner.epoch) {
      return false;
    }
    _progressMutationInFlight = false;
    if (!res.ok || res.value == null) {
      _progressMutationError =
          res.errorMessage ?? 'Could not update preparation task.';
      notifyListeners();
      return false;
    }
    final existing = _progressSnapshot?.goals ?? const <HomeStyleGoal>[];
    final nextGoals = [
      for (final g in existing)
        if (g.goalId == goalId)
          g.copyWith(
            preparationProgress: res.value!.progress,
            tasks: [
              for (final t in g.tasks)
                t.taskId == task.taskId ? res.value!.task : t,
            ],
          )
        else
          g,
    ];
    _applyConfirmedProgressSnapshot(
      epoch: owner.epoch,
      version: _progressSnapshot?.profileVersion ?? 0,
      goals: nextGoals,
      message: nextCompleted
          ? 'Preparation task completed.'
          : 'Preparation task marked incomplete.',
    );
    return true;
  }

  void _applyConfirmedProgressSnapshot({
    required int epoch,
    required int version,
    required List<HomeStyleGoal> goals,
    required String message,
  }) {
    final snapshot = HomeStyleProgressSnapshot(
      availability: goals.isEmpty
          ? HomeDependencyAvailability.empty
          : HomeDependencyAvailability.ready,
      epoch: epoch,
      profileVersion: version,
      goals: List.unmodifiable(goals),
    );
    _progressRequest++;
    _progressSnapshot = snapshot;
    _progressMutationSuccess = message;
    final activeCount = snapshot.activeGoalsCount;
    _results[HomeSource.progress] = activeCount == 0
        ? HomeSummary.empty(now())
        : HomeSummary.ready(now(), count: activeCount);
    notifyListeners();
    _refreshUnifiedProgress(currentCustomer());
  }

  HomeHero _selectHero(
    HomeCustomerContext context,
    Map<HomeSource, HomeSummary> resources,
    List<HomeEmergingInterest> emergingInterests,
    List<HomeOpportunityDecision> opportunities,
    bool dailyAvailable,
  ) {
    final stamp = context.checkedAt ?? now();

    // 1. Validated Stylist intention overrides historical soft preferences.
    final validated = context.validatedIntention;
    if (validated != null) {
      final imageAsset =
          (validated.occasion == 'formal' || validated.occasion == 'office')
          ? 'assets/images/ui04a-interview-ready.webp'
          : _imageForDestination(validated.destination);
      return HomeHero(
        label: 'CURRENT INTENTION',
        title: validated.title,
        description: validated.description,
        imageAsset: imageAsset,
        action: HomeAction(validated.destination, occasion: validated.occasion),
        ctaLabel: validated.ctaLabel,
        claimScope: HomeKnowledgeClaimScope.contextualAssistance,
        referenceId: validated.referenceId,
        reason: HomeEvidenceReason(
          label: 'Based on your validated Stylist direction.',
          source: 'validated_intention',
          observedAt: validated.validatedAt ?? stamp,
          scope: 'task_local',
        ),
      );
    }

    if (context.taskLocalOccasion != null) {
      final occasion = context.taskLocalOccasion!;
      return HomeHero(
        label: 'SESSION FOCUS',
        title: 'Dressing for $occasion',
        description:
            'Tailoring this session around $occasion without changing your saved profile.',
        imageAsset: 'assets/images/ui04a-interview-ready.webp',
        action: HomeAction(HomeDestination.outfit, occasion: occasion),
        ctaLabel: 'Create an outfit',
        reason: HomeEvidenceReason(
          label: 'Focused on your $occasion selection for this session.',
          source: 'task_local_occasion',
          observedAt: stamp,
          scope: 'task_local',
        ),
      );
    }

    // 2. Relevant known upcoming occasion or active goal (or task-local occasion).
    final local = now();
    final tomorrow = DateTime(local.year, local.month, local.day + 1);
    final next = context.upcomingOccasions.firstOrNull;
    final date = DateTime.tryParse(next?.eventDate ?? '');
    if (next != null &&
        date != null &&
        (!date.isAfter(tomorrow) ||
            (!dailyAvailable &&
                context.activeGoals.isEmpty &&
                !context.hasUnfinishedJourney))) {
      final event = context.upcomingOccasions.first;
      final when = [
        event.displayDate ?? event.eventDate,
        if (event.displayTime != null) event.displayTime!,
      ].join(' · ');
      return HomeHero(
        label: 'UPCOMING OCCASION',
        title: event.title,
        description: 'Plan what to wear for $when.',
        imageAsset: 'assets/images/ui04a-interview-ready.webp',
        action: HomeAction(
          HomeDestination.occasion,
          event: event,
          epoch: context.customer.epoch,
        ),
        ctaLabel: 'Plan my look',
        claimScope: HomeKnowledgeClaimScope.contextualAssistance,
        reason: HomeEvidenceReason(
          label: 'Continue preparing for your recorded ${event.title}.',
          source: 'events_repository',
          observedAt: stamp,
          scope: 'owner_events',
        ),
      );
    }

    if (context.activeGoals.isNotEmpty) {
      final goal = context.activeGoals.first;
      final preparing =
          _progressSnapshot?.goals.any(
            (g) =>
                g.goalId == goal.id &&
                g.tasks.any(
                  (t) => !t.isCompleted && t.lifecycleState == 'active',
                ),
          ) ??
          false;
      final destination = preparing
          ? HomeDestination.progress
          : _destinationForDomain(goal.category);
      return HomeHero(
        label: 'ACTIVE GOAL',
        title: goal.outcome,
        description: 'Keep moving toward your ${goal.category} goal.',
        imageAsset: _imageForDestination(destination),
        action: HomeAction(destination),
        ctaLabel: preparing ? 'Continue preparation' : 'Work on goal',
        reason: HomeEvidenceReason(
          label: 'Aligned with your active ${goal.category} goal.',
          source: 'structured_goals',
          observedAt: stamp,
          scope: 'owner_goals',
        ),
      );
    }

    // 3. Existing unfinished journey where supported.
    if (context.hasUnfinishedJourney) {
      return HomeHero(
        label: 'CONTINUE JOURNEY',
        title: context.unfinishedJourneyTitle ?? 'Resume your style journey',
        description: 'Pick up where you left off in your recorded progress.',
        imageAsset: 'assets/images/ui04a-editorial-references.webp',
        action: const HomeAction(HomeDestination.progress),
        ctaLabel: 'Open Style Progress',
        reason: HomeEvidenceReason(
          label: 'Based on your recorded style journey.',
          source: 'style_journey',
          observedAt: stamp,
          scope: 'owner_journey',
        ),
      );
    }

    // 4. Confirmed preferences and resources.
    if (context.styleType.isUsableForPersonalization) {
      final style = context.styleType.value!;
      return HomeHero(
        label: 'CONFIRMED STYLE',
        title: '$style direction',
        description: 'Explore looks and references aligned with $style.',
        imageAsset: 'assets/images/discover_hero_quiet_luxury.jpg',
        action: const HomeAction(HomeDestination.discover),
        ctaLabel: 'Explore the edit',
        claimScope: HomeKnowledgeClaimScope.preferenceRelevance,
        reason: HomeEvidenceReason(
          label: 'Based on your confirmed preference for $style.',
          source: context.styleType.source ?? 'user_preference',
          observedAt: context.styleType.confirmedAt ?? stamp,
          scope: 'confirmed_preference',
        ),
      );
    }

    if (contextPort != null &&
        resources[HomeSource.savedLooks]?.availability ==
            HomeAvailability.ready &&
        (resources[HomeSource.savedLooks]?.count ?? 0) > 0) {
      return HomeHero(
        label: 'YOUR SAVED REFERENCES',
        title: 'Revisit your saved looks',
        description:
            'Return to the references you kept for your personal edit.',
        imageAsset: 'assets/images/ui04a-editorial-references.webp',
        action: const HomeAction(HomeDestination.savedLooks),
        ctaLabel: 'View Saved Looks',
        reason: HomeEvidenceReason(
          label: 'Revisit your saved style references.',
          source: 'saved_looks',
          observedAt: resources[HomeSource.savedLooks]?.checkedAt ?? stamp,
          scope: 'owner_saved_looks',
        ),
      );
    }

    // 5. Qualified emerging interest (only when no higher-priority goal exists,
    // routed through HomeOpportunityResolver so rejected candidates never appear).
    if (context.learningPermission.available &&
        context.learningPermission.enabled &&
        emergingInterests.isNotEmpty) {
      final tier6 = opportunities.where(
        (d) =>
            d.eligible &&
            d.priorityTier == 6 &&
            d.reasonScope == 'emerging_interest',
      );
      if (tier6.isNotEmpty) {
        final chosen = tier6.first;
        final c = chosen.candidate;
        return HomeHero(
          label: 'EMERGING INTEREST',
          title: c.title,
          description: c.description,
          imageAsset: _imageForDestination(c.destination),
          action: HomeAction(c.destination),
          ctaLabel: 'Open ${c.destination.label}',
          claimScope: c.claimScope,
          referenceId: c.referenceId,
          limitations: chosen.limitations,
          reason: HomeEvidenceReason(
            label: chosen.reasonLabel,
            source: chosen.reasonSource,
            observedAt: emergingInterests.first.lastObservedAt,
            scope: 'emerging_interest',
          ),
        );
      }
      final top = emergingInterests.first;
      final dest = _destinationForTaskDomain(top.domain);
      final hasWardrobe =
          resources[HomeSource.wardrobe]?.availability ==
          HomeAvailability.ready;
      final candidate = HomeOpportunityCandidate(
        id: 'interest_${top.subjectId}',
        title: top.label,
        description:
            'Continue exploring ${top.domain.label.toLowerCase()} references at your pace.',
        destination: dest,
        domain: top.domain,
        claimScope: HomeKnowledgeClaimScope.generalEducation,
        referenceId: top.subjectId,
        source: top.source,
      );
      final decision = _opportunityResolver.evaluateCandidate(
        context: context,
        candidate: candidate,
        hasWardrobeItems: hasWardrobe,
        emergingInterests: emergingInterests,
        dismissedOpportunityIds: _dismissedOpportunities,
      );
      if (decision.eligible) {
        return HomeHero(
          label: 'EMERGING INTEREST',
          title: candidate.title,
          description: candidate.description,
          imageAsset: _imageForDestination(dest),
          action: HomeAction(dest),
          ctaLabel: 'Open ${dest.label}',
          claimScope: candidate.claimScope,
          referenceId: candidate.referenceId,
          reason: HomeEvidenceReason(
            label: decision.reasonLabel,
            source: decision.reasonSource,
            observedAt: top.lastObservedAt,
            scope: 'emerging_interest',
          ),
        );
      }
    }

    // 6. General editorial fallback (no constraint compatibility claims).
    return _editorial;
  }

  List<HomeAction> _buildAssistance(
    HomeCustomerContext context,
    List<HomeEmergingInterest> emergingInterests,
  ) {
    final focus = _authority.effectiveTaskFocus(context)?.toLowerCase() ?? '';
    HomeDestination? emphasized;
    if (focus.contains('hair') || focus.contains('cut')) {
      emphasized = HomeDestination.hairstyle;
    } else if (focus.contains('beard') ||
        focus.contains('groom') ||
        focus.contains('skin')) {
      emphasized = HomeDestination.grooming;
    } else if (context.upcomingOccasions.isNotEmpty ||
        focus.contains('interview') ||
        focus.contains('event') ||
        focus.contains('wedding')) {
      emphasized = HomeDestination.occasion;
    } else if (focus.contains('outfit') || focus.contains('wardrobe')) {
      emphasized = HomeDestination.outfit;
    } else if (context.learningPermission.available &&
        context.learningPermission.enabled &&
        emergingInterests.isNotEmpty) {
      emphasized = _destinationForTaskDomain(emergingInterests.first.domain);
    }

    const ordered = [
      HomeDestination.hairstyle,
      HomeDestination.outfit,
      HomeDestination.lookCheck,
      HomeDestination.occasion,
      HomeDestination.grooming,
      HomeDestination.discover,
    ];
    return [
      for (final dest in ordered)
        HomeAction(dest, emphasized: dest == emphasized),
    ];
  }

  List<HomeAction> _buildAdaptive(HomeCustomerContext context, HomeHero hero) {
    final actions = <HomeAction>[const HomeAction(HomeDestination.progress)];
    final seen = <HomeDestination>{
      HomeDestination.progress,
      hero.action.destination,
    };

    void addIfUnique(HomeDestination destination) {
      if (seen.add(destination)) {
        actions.add(HomeAction(destination));
      }
    }

    if (context.upcomingOccasions.isNotEmpty) {
      addIfUnique(HomeDestination.occasion);
    }
    if (context.activeGoals.isNotEmpty) {
      addIfUnique(_destinationForDomain(context.activeGoals.first.category));
    }
    return actions;
  }

  List<String> _buildContextTags(HomeCustomerContext context) {
    final tags = <String>[];
    if (context.styleType.isUsableForPersonalization) {
      tags.add('Style: ${context.styleType.value}');
    }
    if (context.hardConstraints.budget.isValid) {
      final b = context.hardConstraints.budget;
      if (b.maxBudget != null) {
        tags.add('Budget: ${b.currency} ${b.maxBudget}');
      } else if (b.minBudget != null) {
        tags.add('Min budget: ${b.currency} ${b.minBudget}');
      }
    }
    if (context.upcomingOccasions.isNotEmpty) {
      final prefix = context.eventsPartialCoverage ? 'Upcoming' : 'Next';
      tags.add('$prefix: ${context.upcomingOccasions.first.title}');
    }
    return List.unmodifiable(tags);
  }

  HomeDestination _destinationForIntention(String intention) {
    final lower = intention.toLowerCase();
    if (lower.contains('hair') || lower.contains('cut')) {
      return HomeDestination.hairstyle;
    }
    if (lower.contains('beard') || lower.contains('groom')) {
      return HomeDestination.grooming;
    }
    if (lower.contains('event') ||
        lower.contains('interview') ||
        lower.contains('wedding')) {
      return HomeDestination.occasion;
    }
    if (lower.contains('outfit') || lower.contains('wear')) {
      return HomeDestination.outfit;
    }
    return HomeDestination.stylist;
  }

  HomeDestination _destinationForDomain(String category) {
    final lower = category.toLowerCase();
    if (lower.contains('hair')) return HomeDestination.hairstyle;
    if (lower.contains('beard') || lower.contains('groom')) {
      return HomeDestination.grooming;
    }
    if (lower.contains('occasion') || lower.contains('event')) {
      return HomeDestination.occasion;
    }
    return HomeDestination.outfit;
  }

  String _imageForDestination(
    HomeDestination destination,
  ) => switch (destination) {
    HomeDestination.hairstyle =>
      'assets/images/ui04a-component-references.webp',
    HomeDestination.grooming => 'assets/images/ui04a-grooming-references.webp',
    HomeDestination.occasion => 'assets/images/ui04a-interview-ready.webp',
    HomeDestination.outfit => 'assets/images/ui04a-editorial-references.webp',
    HomeDestination.wardrobe => 'assets/images/wp3_wardrobe_layers_v1_768.webp',
    _ => 'assets/images/discover_hero_quiet_luxury.jpg',
  };

  List<HomeOpportunityDecision> _evaluateOpportunities(
    HomeCustomerContext context,
    Map<HomeSource, HomeSummary> resources,
    List<HomeEmergingInterest> emergingInterests,
  ) {
    final hasWardrobe =
        resources[HomeSource.wardrobe]?.availability == HomeAvailability.ready;
    final candidates = <HomeOpportunityCandidate>[];
    for (final record in _knowledgeRecords) {
      final dest = _destinationForTaskDomain(record.domain);
      candidates.add(
        HomeOpportunityCandidate(
          id: 'kn_${record.conceptId}',
          title: record.title,
          description: record.summary,
          destination: dest,
          domain: record.domain,
          claimScope: record.claimScope,
          knowledgeRecord: record,
          referenceId: record.conceptId,
          imageAsset: record.mediaAsset,
          imageVerified: record.mediaVerified,
          source: record.source,
        ),
      );
    }
    if (candidates.isEmpty) return const [];
    return _opportunityResolver.evaluateAndRank(
      context: context,
      candidates: candidates,
      hasWardrobeItems: hasWardrobe,
      emergingInterests: emergingInterests,
      dismissedOpportunityIds: _dismissedOpportunities,
      maxResults: 4,
    );
  }

  HomeDestination _destinationForTaskDomain(HomeTaskDomain domain) =>
      switch (domain) {
        HomeTaskDomain.hair => HomeDestination.hairstyle,
        HomeTaskDomain.beard ||
        HomeTaskDomain.grooming => HomeDestination.grooming,
        HomeTaskDomain.occasionPreparation => HomeDestination.occasion,
        HomeTaskDomain.clothing ||
        HomeTaskDomain.outfitCreation => HomeDestination.outfit,
      };

  List<HomeContextualInsight> _buildInsights(
    HomeCustomerContext context,
    HomeHero hero,
    Map<HomeTaskDomain, HomeTaskSufficiency> sufficiency,
    List<HomeOpportunityDecision> opportunities,
  ) {
    final insights = <HomeContextualInsight>[];
    final seenIds = <String>{};

    // 1. Qualified knowledge insights (not duplicating the hero reference).
    for (final decision in opportunities) {
      if (insights.length >= 2) break;
      final c = decision.candidate;
      if (c.referenceId != null && c.referenceId == hero.referenceId) continue;
      if (!seenIds.add(c.id)) continue;
      final qualified = decision.qualifiedKnowledge;
      if (qualified == null) continue;
      if (!qualified.canDisplayCustomerClaim &&
          !qualified.canDisplayGeneralEducation) {
        continue;
      }
      insights.add(
        HomeContextualInsight(
          id: c.id,
          title: c.title,
          body: c.description,
          claimScope: c.claimScope,
          source: c.source,
          evidenceRefs: qualified.record.evidenceRefs,
          limitations: decision.limitations,
          destination: c.destination == hero.action.destination
              ? null
              : c.destination,
          ctaLabel: c.destination == hero.action.destination
              ? null
              : 'Open ${c.destination.label}',
          referenceId: c.referenceId,
        ),
      );
    }

    // 2. Missing-information insight for the active domain when helpful.
    if (insights.length < 3 && context.customer.authenticated) {
      final activeDomain = _domainForDestination(hero.action.destination);
      final domainSuff = sufficiency[activeDomain];
      if (domainSuff != null &&
          domainSuff.missingSignals.isNotEmpty &&
          (domainSuff.level == HomeSufficiencyLevel.d0 ||
              domainSuff.level == HomeSufficiencyLevel.d1)) {
        final missingPreview = domainSuff.missingSignals.take(2).join(', ');
        insights.add(
          HomeContextualInsight(
            id: 'missing_${activeDomain.name}',
            title:
                'More context unlocks deeper ${activeDomain.label.toLowerCase()} guidance',
            body:
                'Still needed for personal suitability: $missingPreview. General exploration remains open.',
            claimScope: HomeKnowledgeClaimScope.generalEducation,
            source: 'home_task_sufficiency',
          ),
        );
      }
    }

    return List.unmodifiable(insights.take(3));
  }

  HomeDecisionIntelligenceStatus _buildDecisionStatus(
    HomeCustomerContext context,
  ) {
    return HomeDecisionIntelligenceStatus(
      generalKnowledge:
          _knowledgeAvailability == HomeDependencyAvailability.ready
          ? HomeEvaluatorState.available
          : HomeEvaluatorState.unavailable,
      preferenceRelevance:
          context.customer.authenticated &&
              context.styleType.isUsableForPersonalization
          ? HomeEvaluatorState.available
          : HomeEvaluatorState.unavailable,
      personalCompatibility: HomeEvaluatorState.dormant,
      practicalFeasibility: HomeEvaluatorState.dormant,
      detailedRecommendation: HomeEvaluatorState.dormant,
      sharedDecisionSessionActive: false,
    );
  }

  HomeTaskDomain _domainForDestination(HomeDestination destination) =>
      switch (destination) {
        HomeDestination.hairstyle => HomeTaskDomain.hair,
        HomeDestination.grooming => HomeTaskDomain.grooming,
        HomeDestination.occasion => HomeTaskDomain.occasionPreparation,
        HomeDestination.outfit => HomeTaskDomain.outfitCreation,
        _ => HomeTaskDomain.clothing,
      };

  @override
  void dispose() {
    _disposed = true;
    sessionChanges.removeListener(_sessionChanged);
    UserSession.profileVersion.removeListener(_onProfileChanged);
    super.dispose();
  }

  // -------------------------------------------------------------------------
  // H05.5-D · Style Challenges, Real-World Actions, Outcomes & Journey
  // -------------------------------------------------------------------------

  Future<void> retryChallenges() => _refreshChallenges(currentCustomer());
  Future<void> retryActions() => _refreshActions(currentCustomer());
  Future<void> retryJourney() => _refreshJourney(currentCustomer());

  Future<void> _refreshChallenges(HomeCustomer owner) async {
    final port = challengesPort;
    if (port == null || _disposed || !owner.authenticated) return;
    final request = ++_challengesRequest;
    notifyListeners();
    HomeChallengesSnapshot snapshot;
    try {
      snapshot = await port.loadChallenges(epoch: owner.epoch);
    } catch (_) {
      snapshot = HomeChallengesSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: owner.epoch,
        errorReason: 'challenges_load_failed',
      );
    }
    if (_disposed || request != _challengesRequest) return;
    final current = currentCustomer();
    if (!current.authenticated ||
        current.epoch != owner.epoch ||
        snapshot.epoch != current.epoch) {
      return;
    }
    _challengesRequest++;
    _challengesSnapshot = snapshot;
    notifyListeners();
  }

  Future<void> _refreshActions(HomeCustomer owner) async {
    final port = challengesPort;
    if (port == null || _disposed || !owner.authenticated) return;
    final request = ++_actionsRequest;
    notifyListeners();
    HomeActionsSnapshot snapshot;
    try {
      snapshot = await port.loadActions(epoch: owner.epoch);
    } catch (_) {
      snapshot = HomeActionsSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: owner.epoch,
        errorReason: 'actions_load_failed',
      );
    }
    if (_disposed || request != _actionsRequest) return;
    final current = currentCustomer();
    if (!current.authenticated ||
        current.epoch != owner.epoch ||
        snapshot.epoch != current.epoch) {
      return;
    }
    _actionsRequest++;
    _actionsSnapshot = snapshot;
    notifyListeners();
  }

  Future<void> _refreshJourney(HomeCustomer owner) async {
    final port = challengesPort;
    if (port == null || _disposed || !owner.authenticated) return;
    final request = ++_journeyRequest;
    notifyListeners();
    HomeJourneySnapshot snapshot;
    try {
      snapshot = await port.loadJourney(epoch: owner.epoch);
    } catch (_) {
      snapshot = HomeJourneySnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: owner.epoch,
        errorReason: 'journey_load_failed',
      );
    }
    if (_disposed || request != _journeyRequest) return;
    final current = currentCustomer();
    if (!current.authenticated ||
        current.epoch != owner.epoch ||
        snapshot.epoch != current.epoch) {
      return;
    }
    _journeyRequest++;
    _journeySnapshot = snapshot;
    notifyListeners();
  }

  void _applyConfirmedChallenge(
    HomeStyleChallenge updated,
    int epoch,
    String msg,
  ) {
    final current = currentCustomer();
    if (!current.authenticated || current.epoch != epoch) return;
    _challengesRequest++;
    final existing =
        _challengesSnapshot?.challenges ?? const <HomeStyleChallenge>[];
    final next = <HomeStyleChallenge>[];
    var replaced = false;
    for (final item in existing) {
      if (item.challengeId == updated.challengeId) {
        next.add(updated);
        replaced = true;
      } else {
        next.add(item);
      }
    }
    if (!replaced) next.insert(0, updated);
    final eligible =
        (_challengesSnapshot?.eligibleSuggestions ??
                const <HomeChallengeSuggestion>[])
            .where((s) => s.challengeKey != updated.challengeKey)
            .toList(growable: false);
    _challengesSnapshot = HomeChallengesSnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      eligibleSuggestions: eligible,
      unavailableSuggestions:
          _challengesSnapshot?.unavailableSuggestions ?? const [],
      challenges: next,
    );
    _challengeMutationSuccess = msg;
    _challengeMutationError = null;
    _refreshUnifiedProgress(current);
  }

  void _applyConfirmedAction(
    HomeRealWorldAction updated,
    int epoch,
    String msg,
  ) {
    final current = currentCustomer();
    if (!current.authenticated || current.epoch != epoch) return;
    _actionsRequest++;
    final existing = _actionsSnapshot?.actions ?? const <HomeRealWorldAction>[];
    final next = <HomeRealWorldAction>[];
    var replaced = false;
    for (final item in existing) {
      if (item.actionId == updated.actionId) {
        next.add(updated);
        replaced = true;
      } else {
        next.add(item);
      }
    }
    if (!replaced) next.insert(0, updated);
    _actionsSnapshot = HomeActionsSnapshot(
      availability: HomeDependencyAvailability.ready,
      epoch: epoch,
      actions: next,
    );
    _actionMutationSuccess = msg;
    _actionMutationError = null;
    _refreshUnifiedProgress(current);
  }

  Future<bool> acceptOrDismissChallenge({
    required String challengeKey,
    required String action,
    bool explicitlyAccepted = true,
    String? goalId,
  }) async {
    final port = challengesPort;
    final owner = currentCustomer();
    if (port == null || !owner.authenticated || _challengeMutationInFlight) {
      return false;
    }
    final intentKey = '${owner.epoch}:$challengeKey:$action';
    final idemKey = _pendingChallengeIdempotencyKeys.putIfAbsent(
      intentKey,
      () => 'challenge-${owner.epoch}-${++_idempotencyNonce}',
    );
    _challengeMutationInFlight = true;
    _challengeMutationError = null;
    _challengeMutationSuccess = null;
    notifyListeners();

    final res = await port.acceptOrDismissChallenge(
      epoch: owner.epoch,
      challengeKey: challengeKey,
      action: action,
      explicitlyAccepted: explicitlyAccepted,
      goalId: goalId,
      idempotencyKey: idemKey,
    );
    if (_disposed) return false;
    final after = currentCustomer();
    if (!after.authenticated || after.epoch != owner.epoch) return false;
    _challengeMutationInFlight = false;
    if (res.unauthorized || !res.ok || res.value == null) {
      if (res.staleConflict || res.validationError) {
        _pendingChallengeIdempotencyKeys.remove(intentKey);
      }
      _challengeMutationError =
          res.errorMessage ?? 'Unable to update challenge.';
      notifyListeners();
      return false;
    }
    _pendingChallengeIdempotencyKeys.remove(intentKey);
    _applyConfirmedChallenge(
      res.value!,
      owner.epoch,
      action == 'accept' ? 'Challenge accepted.' : 'Suggestion dismissed.',
    );
    notifyListeners();
    _refreshJourney(owner);
    return true;
  }

  Future<bool> updateChallenge({
    required String challengeId,
    required int expectedVersion,
    String? action,
    String? stepId,
    bool? stepCompleted,
    bool? evidenceConfirmed,
    String? customerConfirmationNote,
  }) async {
    final port = challengesPort;
    final owner = currentCustomer();
    if (port == null || !owner.authenticated || _challengeMutationInFlight) {
      return false;
    }
    _challengeMutationInFlight = true;
    _challengeMutationError = null;
    _challengeMutationSuccess = null;
    notifyListeners();

    final res = await port.updateChallenge(
      epoch: owner.epoch,
      challengeId: challengeId,
      expectedVersion: expectedVersion,
      action: action,
      stepId: stepId,
      stepCompleted: stepCompleted,
      evidenceConfirmed: evidenceConfirmed,
      customerConfirmationNote: customerConfirmationNote,
    );
    if (_disposed) return false;
    final after = currentCustomer();
    if (!after.authenticated || after.epoch != owner.epoch) return false;
    _challengeMutationInFlight = false;
    if (res.unauthorized || !res.ok || res.value == null) {
      _challengeMutationError =
          res.errorMessage ?? 'Unable to update challenge.';
      notifyListeners();
      return false;
    }
    _applyConfirmedChallenge(res.value!, owner.epoch, 'Challenge updated.');
    notifyListeners();
    _refreshJourney(owner);
    return true;
  }

  Future<bool> reportRealWorldAction({
    required HomeActionType actionType,
    required String title,
    HomeActionDatePrecision datePrecision = HomeActionDatePrecision.unknown,
    String? occurredOn,
    String? approximatePeriod,
    String? goalId,
    String? challengeId,
  }) async {
    final port = challengesPort;
    final owner = currentCustomer();
    if (port == null || !owner.authenticated || _actionMutationInFlight) {
      return false;
    }
    final intentKey =
        '${owner.epoch}:${actionType.wireValue}:$title:${goalId ?? ""}';
    final idemKey = _pendingActionIdempotencyKeys.putIfAbsent(
      intentKey,
      () => 'action-${owner.epoch}-${++_idempotencyNonce}',
    );
    _actionMutationInFlight = true;
    _actionMutationError = null;
    _actionMutationSuccess = null;
    notifyListeners();

    final res = await port.reportAction(
      epoch: owner.epoch,
      actionType: actionType,
      title: title,
      datePrecision: datePrecision,
      occurredOn: occurredOn,
      approximatePeriod: approximatePeriod,
      goalId: goalId,
      challengeId: challengeId,
      idempotencyKey: idemKey,
    );
    if (_disposed) return false;
    final after = currentCustomer();
    if (!after.authenticated || after.epoch != owner.epoch) return false;
    _actionMutationInFlight = false;
    if (res.unauthorized || !res.ok || res.value == null) {
      if (res.staleConflict || res.validationError) {
        _pendingActionIdempotencyKeys.remove(intentKey);
      }
      _actionMutationError = res.errorMessage ?? 'Unable to report action.';
      notifyListeners();
      return false;
    }
    _pendingActionIdempotencyKeys.remove(intentKey);
    _applyConfirmedAction(res.value!, owner.epoch, 'Action reported.');
    notifyListeners();
    _refreshJourney(owner);
    return true;
  }

  Future<bool> correctOrWithdrawAction({
    required String actionId,
    required int expectedVersion,
    required String operation,
    String? title,
    String? datePrecision,
    String? occurredOn,
    String? approximatePeriod,
    String? correctionReason,
  }) async {
    final port = challengesPort;
    final owner = currentCustomer();
    if (port == null || !owner.authenticated || _actionMutationInFlight) {
      return false;
    }
    _actionMutationInFlight = true;
    _actionMutationError = null;
    _actionMutationSuccess = null;
    notifyListeners();

    final res = await port.correctOrWithdrawAction(
      epoch: owner.epoch,
      actionId: actionId,
      expectedVersion: expectedVersion,
      operation: operation,
      title: title,
      datePrecision: datePrecision,
      occurredOn: occurredOn,
      approximatePeriod: approximatePeriod,
      correctionReason: correctionReason,
    );
    if (_disposed) return false;
    final after = currentCustomer();
    if (!after.authenticated || after.epoch != owner.epoch) return false;
    _actionMutationInFlight = false;
    if (res.unauthorized || !res.ok || res.value == null) {
      _actionMutationError = res.errorMessage ?? 'Unable to update action.';
      notifyListeners();
      return false;
    }
    _applyConfirmedAction(
      res.value!,
      owner.epoch,
      operation == 'withdraw' ? 'Action withdrawn.' : 'Action corrected.',
    );
    notifyListeners();
    _refreshJourney(owner);
    return true;
  }

  Future<bool> reportOutcome({
    required String actionId,
    required HomeOutcomeChoice outcome,
    String? feedbackNote,
  }) async {
    final port = challengesPort;
    final owner = currentCustomer();
    if (port == null || !owner.authenticated || _actionMutationInFlight) {
      return false;
    }
    final intentKey =
        '${owner.epoch}:$actionId:${outcome.wireValue}:${feedbackNote ?? ""}';
    final idemKey = _pendingOutcomeIdempotencyKeys.putIfAbsent(
      intentKey,
      () => 'outcome-${owner.epoch}-${++_idempotencyNonce}',
    );
    _actionMutationInFlight = true;
    _actionMutationError = null;
    _actionMutationSuccess = null;
    notifyListeners();

    final res = await port.reportOutcome(
      epoch: owner.epoch,
      actionId: actionId,
      outcome: outcome,
      feedbackNote: feedbackNote,
      idempotencyKey: idemKey,
    );
    if (_disposed) return false;
    final after = currentCustomer();
    if (!after.authenticated || after.epoch != owner.epoch) return false;
    _actionMutationInFlight = false;
    if (res.unauthorized || !res.ok || res.value == null) {
      if (res.staleConflict || res.validationError) {
        _pendingOutcomeIdempotencyKeys.remove(intentKey);
      }
      _actionMutationError = res.errorMessage ?? 'Unable to record outcome.';
      notifyListeners();
      return false;
    }
    _pendingOutcomeIdempotencyKeys.remove(intentKey);
    _applyConfirmedAction(res.value!, owner.epoch, 'Outcome recorded.');
    notifyListeners();
    _refreshJourney(owner);
    return true;
  }

  Future<bool> correctOrWithdrawOutcome({
    required String outcomeId,
    required int expectedVersion,
    required String operation,
    HomeOutcomeChoice? outcome,
    String? feedbackNote,
    String? correctionReason,
  }) async {
    final port = challengesPort;
    final owner = currentCustomer();
    if (port == null || !owner.authenticated || _actionMutationInFlight) {
      return false;
    }
    _actionMutationInFlight = true;
    _actionMutationError = null;
    _actionMutationSuccess = null;
    notifyListeners();

    final res = await port.correctOrWithdrawOutcome(
      epoch: owner.epoch,
      outcomeId: outcomeId,
      expectedVersion: expectedVersion,
      operation: operation,
      outcome: outcome,
      feedbackNote: feedbackNote,
      correctionReason: correctionReason,
    );
    if (_disposed) return false;
    final after = currentCustomer();
    if (!after.authenticated || after.epoch != owner.epoch) return false;
    _actionMutationInFlight = false;
    if (res.unauthorized || !res.ok || res.value == null) {
      _actionMutationError = res.errorMessage ?? 'Unable to update outcome.';
      notifyListeners();
      return false;
    }
    _applyConfirmedAction(
      res.value!,
      owner.epoch,
      operation == 'withdraw' ? 'Outcome withdrawn.' : 'Outcome corrected.',
    );
    notifyListeners();
    _refreshJourney(owner);
    _refreshUnifiedProgress(owner);
    return true;
  }

  Future<void> retryUnifiedProgress() =>
      _refreshUnifiedProgress(currentCustomer());

  Future<void> selectWeeklyReviewOffset(int weekOffset) async {
    final owner = currentCustomer();
    if (_disposed || !owner.authenticated) return;
    final clamped = weekOffset.clamp(0, 26);
    _weeklyReviewWeekOffset = clamped;
    notifyListeners();
    await _refreshUnifiedProgress(owner);
  }

  Future<void> dismissNextUsefulAction(String actionKey) async {
    final owner = currentCustomer();
    if (_disposed || !owner.authenticated || actionKey.isEmpty) return;
    _dismissedNextActionKeys.add(actionKey);
    notifyListeners();
    await _refreshUnifiedProgress(owner);
  }

  Future<void> _refreshUnifiedProgress(HomeCustomer owner) async {
    final port = _effectiveUnifiedPort;
    if (port == null || _disposed || !owner.authenticated) return;
    final request = ++_unifiedRequest;
    HomeUnifiedProgressSnapshot snapshot;
    try {
      snapshot = await port.loadUnifiedProgress(
        epoch: owner.epoch,
        weekOffset: _weeklyReviewWeekOffset,
        dismissedKeys: Set<String>.from(_dismissedNextActionKeys),
        explicitIntention: _activeValidatedIntention()?.title,
      );
    } catch (_) {
      snapshot = HomeUnifiedProgressSnapshot(
        availability: HomeDependencyAvailability.unavailable,
        epoch: owner.epoch,
        dataStatus: 'unavailable',
        errorReason: 'Unified style progress is temporarily unavailable.',
      );
    }
    if (_disposed || request != _unifiedRequest) return;
    final current = currentCustomer();
    if (!current.authenticated ||
        current.epoch != owner.epoch ||
        snapshot.epoch != current.epoch) {
      return;
    }
    _unifiedSnapshot = snapshot;
    notifyListeners();
  }

  ({String headline, String detail, String stateKind})
  get adaptiveProgressSummary {
    final u = _unifiedSnapshot;
    if (u == null) {
      final p = experience.progress;
      if (p.availability == HomeAvailability.unavailable) {
        return (
          headline: 'Style Progress unavailable',
          detail:
              'We could not load your style progress right now. Retry when ready.',
          stateKind: 'unavailable',
        );
      }
      if (p.availability == HomeAvailability.empty) {
        return (
          headline: 'No active style goals yet',
          detail:
              'Start with one small goal or explore looks at your own pace.',
          stateKind: 'new_customer',
        );
      }
      return (
        headline: '${p.count ?? 0} active style goal(s)',
        detail:
            'Open Style Progress to view your roadmap, habits, and journey.',
        stateKind: 'partial_info',
      );
    }
    if (u.availability == HomeDependencyAvailability.unavailable ||
        u.dataStatus == 'unavailable') {
      return (
        headline: 'Style Progress unavailable',
        detail:
            u.errorReason ??
            'Progress dependencies are temporarily unavailable.',
        stateKind: 'unavailable',
      );
    }
    final m = u.measures;
    switch (u.customerStateKind) {
      case 'new_customer':
        return (
          headline: 'Start your style progress',
          detail:
              'Set a single goal or log a real-world action when you are ready.',
          stateKind: 'new_customer',
        );
      case 'active_prep':
        return (
          headline:
              '${m.prepTasksCompleted}/${m.prepTasksTotal} preparation steps ready',
          detail: u.nextActions.isNotEmpty
              ? u.nextActions.first.title
              : 'Continue your active goal preparation.',
          stateKind: 'active_prep',
        );
      case 'multiple_goals':
        return (
          headline: '${m.activeGoals} active goals in progress',
          detail: u.roadmap.activeGoals.isNotEmpty
              ? 'Current focus: ${u.roadmap.activeGoals.first.title}'
              : 'Review your personal roadmap.',
          stateKind: 'multiple_goals',
        );
      case 'scheduled_routine':
        return (
          headline:
              '${m.routinesCompletedToday}/${m.routinesEligibleToday} habits completed today',
          detail: m.bestCurrentRoutineStreak > 0
              ? 'Best active streak: ${m.bestCurrentRoutineStreak} period(s).'
              : 'Scheduled check-in ready when you complete it.',
          stateKind: 'scheduled_routine',
        );
      case 'accepted_challenge':
        return (
          headline: '${m.activeChallenges} active style challenge(s)',
          detail: u.nextActions.isNotEmpty
              ? u.nextActions.first.title
              : 'Continue your accepted challenge.',
          stateKind: 'accepted_challenge',
        );
      case 'awaiting_reflection':
        return (
          headline:
              '${m.actionsAwaitingReflection} action(s) awaiting reflection',
          detail: 'Share how it worked out—or skip anytime.',
          stateKind: 'awaiting_reflection',
        );
      case 'completed_goal_or_maintenance':
        return (
          headline: '${m.completedGoals} style goal(s) completed',
          detail: 'Optional maintenance is available in Habits if helpful.',
          stateKind: 'completed_goal_or_maintenance',
        );
      default:
        return (
          headline: m.activeGoals > 0
              ? '${m.activeGoals} active goal(s)'
              : 'Style Progress',
          detail: u.dataStatus == 'partial'
              ? 'Some progress sources are temporarily unavailable.'
              : 'View your roadmap, habits, weekly review, and milestones.',
          stateKind: u.customerStateKind,
        );
    }
  }
}
