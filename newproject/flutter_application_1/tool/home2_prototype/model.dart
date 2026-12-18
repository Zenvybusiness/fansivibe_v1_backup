import 'package:flutter/foundation.dart';

import 'progress_data.dart';

enum Topic {
  hair('Find Hairstyle', 'ui04a-grooming-references.webp'),
  outfit('Create Outfit', 'wp1_city_layers_v1_768.webp'),
  check('Look Check', 'discover_look_modern_classics.jpg'),
  occasion('Occasion', 'ui04a-interview-ready.webp'),
  grooming('Grooming', 'ui04a-grooming-references.webp'),
  explore('Explore Style', 'wp1_soft_contrast_v1_768.webp');

  const Topic(this.label, this.image);
  final String label;
  final String image;
}

enum Scenario {
  guest('A · New guest'),
  partial('B · Partial profile'),
  hair('C · Hairstyle interest', Topic.hair),
  fashion('D · Fashion enthusiast', Topic.outfit),
  occasion('E · Upcoming occasion', Topic.occasion),
  wardrobe('F · Wardrobe focused', Topic.outfit),
  grooming('G · Grooming focused', Topic.grooming),
  casual('H · Casual explorer'),
  goals('I · Multiple goals', Topic.hair),
  changed('J · Changed intention', Topic.outfit),
  completed('K · Completed goal', Topic.hair),
  disabled('L · Learning disabled', Topic.hair),
  stale('M · Stale information', Topic.hair),
  offline('N · Partial service failure'),
  account('O · Account switch', Topic.grooming);

  const Scenario(this.label, [this.topic]);
  final String label;
  final Topic? topic;
}

enum Destination { discover, stylist, looks, me }

enum Activity {
  impression,
  view,
  repeated,
  save,
  preference,
  select,
  prepare,
  action,
  outcome,
  negative,
}

enum LoadState { ready, loading, unavailable }

typedef Handoff = ({
  Destination destination,
  Topic topic,
  String? intention,
  String? reference,
  String? goalId,
});
typedef HeroContent = ({
  String label,
  String title,
  String description,
  String cta,
  Topic topic,
  String? reason,
  String? reference,
  String? goalId,
});
const hairReferences = ['Textured French crop', 'Low taper crop'];

class Goal {
  Goal(this.id, this.title, this.topic);
  final String id;
  String title;
  final Topic topic;
  final extraTasks = <String>[];
  List<String> get tasks => [..._defaultTasks, ...extraTasks];
  List<String> get _defaultTasks => switch (topic) {
    Topic.hair => const [
      'Compare hairstyle references',
      'Prepare a barber brief',
      'Set aside time for the appointment',
    ],
    Topic.outfit || Topic.occasion => const [
      'Confirm the occasion requirements',
      'Check available pieces',
      'Try the outfit together',
    ],
    _ => const [
      'Review the reference',
      'Check what you have',
      'Plan the next step',
    ],
  };
  final done = <int>{};
  Routine? routine;
  bool paused = false;
  bool completed = false;
  bool cancelled = false;
  String? selected;
  String? action;
  String? outcome;

  double get progress => done.length / tasks.length;
  bool get milestone => done.length == tasks.length;

  int streak(DateTime today) => routine?.streaks(today).current ?? 0;
}

class HomeRepository {
  final saved = <String>{};
  final wardrobe = <String>{};
  final history = <String>[];
  final goals = <Goal>[];
  final routines = <Routine>[];
  final routineSchedules = <String, Set<int>>{};
  final pausedRoutines = <String>{};
  final progress = <String, ProgressEntry>{};
  final challenges = <Challenge>[];
  final events = <String, ({Topic topic, Activity kind, DateTime time})>{};
  final preferences = <Topic>{};
  final dismissed = <Topic>{};
  final exclusions = <Topic>{};
  String? upkeep;
  bool stale = false;
  bool skipped = false;
  bool dismissedQuestion = false;
  bool learning = true;
}

class HomeModel extends ChangeNotifier {
  HomeModel({DateTime Function()? clock}) : clock = clock ?? DateTime.now {
    load(Scenario.guest);
  }

  final DateTime Function() clock;
  late HomeRepository _repo;
  Scenario scenario = Scenario.guest;
  int _generation = 0;
  int _nextId = 0;
  bool _disposed = false;
  Handoff? handoff;
  Topic? explicitTopic;
  String? intention;
  LoadState resources = LoadState.ready;

  String get owner => switch (scenario) {
    Scenario.guest => 'guest',
    Scenario.account => 'Morgan',
    Scenario.partial => 'Sam',
    _ => 'Avery',
  };
  Set<String> get saved => Set.unmodifiable(_repo.saved);
  Set<String> get wardrobe => Set.unmodifiable(_repo.wardrobe);
  List<String> get history => List.unmodifiable(_repo.history);
  List<Goal> get goals => List.unmodifiable(_repo.goals);
  Set<Topic> get preferences => Set.unmodifiable(_repo.preferences);
  bool get learning => _repo.learning;
  String? get upkeep => _repo.upkeep;
  bool get needsUpkeep =>
      focusedTopic == Topic.hair &&
      !_repo.skipped &&
      !_repo.dismissedQuestion &&
      (upkeep == null || _repo.stale);

  Goal? goalFor(String? id) =>
      _repo.goals.where((goal) => goal.id == id).firstOrNull;

  Goal? get primaryGoal => _repo.goals
      .where(
        (goal) =>
            !goal.paused &&
            !goal.cancelled &&
            !goal.completed &&
            !_repo.exclusions.contains(goal.topic) &&
            (explicitTopic == null || goal.topic == explicitTopic),
      )
      .firstOrNull;

  Topic? get interest {
    if (!learning) return null;
    final minimum = clock().subtract(const Duration(days: 14));
    final counts = <Topic, int>{};
    for (final event in _repo.events.values) {
      if (event.time.isBefore(minimum) ||
          _repo.dismissed.contains(event.topic) ||
          _repo.exclusions.contains(event.topic)) {
        continue;
      }
      if (event.kind == Activity.view || event.kind == Activity.repeated) {
        counts.update(event.topic, (value) => value + 1, ifAbsent: () => 1);
      }
    }
    final ranked =
        Topic.values.where((topic) => (counts[topic] ?? 0) >= 2).toList()
          ..sort((left, right) {
            final strength = counts[right]!.compareTo(counts[left]!);
            return strength != 0 ? strength : left.index.compareTo(right.index);
          });
    return ranked.firstOrNull;
  }

  Topic? get focusedTopic =>
      (explicitTopic != null && !_repo.exclusions.contains(explicitTopic)
          ? explicitTopic
          : null) ??
      primaryGoal?.topic ??
      preferences
          .where((topic) => !_repo.exclusions.contains(topic))
          .firstOrNull ??
      interest;

  HeroContent get hero {
    final goal = primaryGoal;
    final topic = focusedTopic;
    if (goal != null) {
      final label = goal.selected != null
          ? 'PREPARATION'
          : goal.topic == Topic.occasion
          ? 'UPCOMING OCCASION'
          : 'ACTIVE GOAL';
      return (
        label: label,
        title: goal.title,
        description: goal.outcome != null
            ? 'Your outcome is recorded. You can revisit it any time.'
            : goal.action != null
            ? 'You reported taking action. Add feedback whenever you’re ready.'
            : goal.milestone
            ? 'Preparation is complete. Report what happened when you’re ready.'
            : goal.selected == null
            ? 'Pick up where you left off and review your next step.'
            : 'Get ready for ${goal.selected!.toLowerCase()} at your own pace.',
        cta: goal.action != null ? 'Review goal' : 'Continue goal',
        topic: goal.topic,
        reason: null,
        reference: goal.selected,
        goalId: goal.id,
      );
    }
    final completed = goals
        .where(
          (goal) =>
              goal.completed &&
              !goal.cancelled &&
              !_repo.exclusions.contains(goal.topic),
        )
        .firstOrNull;
    if (topic == null && completed != null) {
      return (
        label: 'FOLLOW-UP',
        title: completed.title,
        description: completed.outcome == null
            ? 'Reflect on how it went when you’re ready.'
            : 'Your outcome is recorded.',
        cta: 'Review outcome',
        topic: completed.topic,
        reason: null,
        reference: null,
        goalId: completed.id,
      );
    }
    if (topic != null) {
      final explicit = topic == explicitTopic;
      final confirmed = preferences.contains(topic);
      return (
        label: explicit
            ? 'YOUR INTENTION'
            : confirmed
            ? 'YOUR PREFERENCE'
            : 'RECENT EXPLORATION',
        title: explicit
            ? intention ?? topic.label
            : topic == Topic.hair
            ? 'A fresh shape for your hair'
            : topic.label,
        description: explicit
            ? 'Take the context you shared into AI Stylist.'
            : 'Explore a reference and decide what you’d like to keep.',
        cta: explicit ? 'Open in AI Stylist' : 'Explore references',
        topic: topic,
        reason: explicit
            ? null
            : confirmed
            ? 'Based on a preference you confirmed.'
            : 'You explored this topic more than once recently.',
        reference: topic == Topic.hair ? hairReferences.first : null,
        goalId: null,
      );
    }
    if (_repo.wardrobe.isNotEmpty && !_repo.exclusions.contains(Topic.outfit)) {
      return (
        label: 'FROM YOUR WARDROBE',
        title: 'Start with a piece you have',
        description:
            'Review your recorded pieces before planning another look.',
        cta: 'View wardrobe',
        topic: Topic.outfit,
        reason: null,
        reference: null,
        goalId: null,
      );
    }
    return (
      label: 'THE STYLE EDIT',
      title: 'Easy layers, considered details',
      description: 'Explore relaxed proportions and warm neutrals.',
      cta: 'Explore the edit',
      topic: Topic.explore,
      reason: null,
      reference: 'Easy layers, considered details',
      goalId: null,
    );
  }

  void load(Scenario value) {
    _generation++;
    scenario = value;
    _repo = HomeRepository();
    explicitTopic = null;
    intention = null;
    handoff = null;
    resources = value == Scenario.offline
        ? LoadState.unavailable
        : LoadState.ready;
    final topic = value.topic;
    if (topic != null && value != Scenario.wardrobe) {
      for (var index = 0; index < 2; index++) {
        _repo.events['seed-$index'] = (
          topic: topic,
          kind: Activity.view,
          time: clock(),
        );
      }
    }
    if (value == Scenario.partial || value == Scenario.stale) {
      _repo.upkeep = 'Low upkeep';
      _repo.stale = value == Scenario.stale;
    }
    if (value == Scenario.wardrobe || value == Scenario.fashion) {
      _repo.wardrobe.addAll(['Relaxed oxford', 'Brown loafers']);
      _repo.saved.add('Relaxed layers');
    }
    if (value == Scenario.casual) _repo.history.add('Quiet weekend layers');
    if (value == Scenario.goals ||
        value == Scenario.occasion ||
        value == Scenario.completed) {
      final item = Goal(
        'seed-goal',
        value == Scenario.occasion
            ? 'Prepare for an interview'
            : 'Plan a haircut',
        topic!,
      );
      _repo.goals.add(item);
      if (value == Scenario.completed) {
        _repo.events.clear();
        item.done.addAll([0, 1, 2]);
        item.completed = true;
        item.action = 'Haircut completed';
      }
      if (value == Scenario.goals) {
        _repo.goals.add(
          Goal('second-goal', 'Build a weekend outfit', Topic.outfit),
        );
      }
    }
    if (value == Scenario.changed) {
      explicitTopic = Topic.occasion;
      intention = 'Dress for an interview';
      _repo.goals.add(
        Goal('prior-goal', 'Plan a weekend outfit', Topic.outfit),
      );
    }
    if (value == Scenario.disabled) _repo.learning = false;
    notifyListeners();
  }

  Future<void> refreshResources({Future<void>? wait}) async {
    final generation = ++_generation;
    resources = LoadState.loading;
    notifyListeners();
    var success = true;
    try {
      await (wait ?? Future<void>.delayed(const Duration(milliseconds: 250)));
    } catch (_) {
      success = false;
    }
    if (_disposed || generation != _generation) return;
    resources = success ? LoadState.ready : LoadState.unavailable;
    notifyListeners();
  }

  bool record(String id, Topic topic, Activity activity) {
    if (!learning &&
        (activity == Activity.view || activity == Activity.repeated)) {
      return false;
    }
    if (_repo.events.containsKey(id)) return false;
    _repo.events[id] = (topic: topic, kind: activity, time: clock());
    return true;
  }

  void view(Topic topic, String reference) {
    record('view-${++_nextId}', topic, Activity.view);
    _repo.history.remove(reference);
    _repo.history.insert(0, reference);
    notifyListeners();
  }

  void toggleSaved(Topic topic, String reference) {
    if (!_repo.saved.remove(reference)) {
      _repo.saved.add(reference);
      record('save-${++_nextId}', topic, Activity.save);
    }
    notifyListeners();
  }

  void addResource() {
    _repo.wardrobe.add('Sample garment ${_repo.wardrobe.length + 1}');
    notifyListeners();
  }

  void confirm(Topic topic) {
    if (_repo.exclusions.contains(topic)) return;
    _repo.preferences.add(topic);
    record('preference-${++_nextId}', topic, Activity.preference);
    notifyListeners();
  }

  void dismiss(Topic topic, {bool exclude = false}) {
    _repo.dismissed.add(topic);
    if (exclude) _repo.exclusions.add(topic);
    record('negative-${++_nextId}', topic, Activity.negative);
    notifyListeners();
  }

  void setLearning(bool enabled) {
    _repo.learning = enabled;
    _repo.events.removeWhere(
      (_, event) =>
          event.kind == Activity.view || event.kind == Activity.repeated,
    );
    notifyListeners();
  }

  void answerUpkeep(String value) {
    _repo.upkeep = value;
    _repo.stale = false;
    _repo.skipped = false;
    _repo.dismissedQuestion = false;
    notifyListeners();
  }

  void skipUpkeep({bool dismiss = false}) {
    if (dismiss) {
      _repo.dismissedQuestion = true;
    } else {
      _repo.skipped = true;
    }
    notifyListeners();
  }

  void setIntention(String value) {
    final text = value.trim();
    if (text.isEmpty) return;
    intention = text;
    _repo.skipped = false;
    final lower = text.toLowerCase();
    explicitTopic = lower.contains('hair') || lower.contains('barber')
        ? Topic.hair
        : lower.contains('interview') || lower.contains('wedding')
        ? Topic.occasion
        : lower.contains('outfit')
        ? Topic.outfit
        : lower.contains('beard') || lower.contains('groom')
        ? Topic.grooming
        : Topic.explore;
    notifyListeners();
  }

  Handoff open(
    Destination destination,
    Topic topic, {
    String? reference,
    String? goalId,
    String? taskIntention,
  }) {
    final value = (
      destination: destination,
      topic: topic,
      intention: taskIntention ?? intention,
      reference: reference,
      goalId: goalId,
    );
    handoff = value;
    notifyListeners();
    return value;
  }

  DateTime get today => calendarDay(clock());
  List<Routine> get routines => List.unmodifiable(_repo.routines);
  List<Challenge> get challenges => List.unmodifiable(_repo.challenges);
  List<ProgressEntry> get journey =>
      _repo.progress.values.toList()..sort((a, b) {
        final order = b.time.compareTo(a.time);
        return order != 0 ? order : a.id.compareTo(b.id);
      });
  List<ProgressEntry> get timeline =>
      [
        ...journey,
        for (final routine in routines)
          for (final day in routine.checkIns)
            (
              id: '${routine.id}:$day',
              kind: ProgressKind.checkIn,
              detail: routine.title,
              day: day,
              time: day,
            ),
      ]..sort((a, b) {
        final day = b.day.compareTo(a.day);
        return day == 0 ? b.time.compareTo(a.time) : day;
      });

  int get todayCheckIns =>
      routines.where((routine) => routine.checkIns.contains(today)).length;

  void _entry(
    String id,
    ProgressKind kind,
    String detail, {
    bool correction = false,
  }) {
    final existing = correction ? _repo.progress[id] : null;
    final time = existing?.time ?? clock();
    _repo.progress[id] = (
      id: id,
      kind: kind,
      detail: detail,
      day: existing?.day ?? calendarDay(time),
      time: time,
    );
  }

  WeeklyReview weeklyReview([int weeksAgo = 0]) {
    final monday = today.subtract(
      Duration(days: today.weekday - 1 + 7 * weeksAgo),
    );
    final end = monday.add(const Duration(days: 7));
    bool within(DateTime day) => !day.isBefore(monday) && day.isBefore(end);
    return WeeklyReview(
      monday,
      journey.where((item) => within(item.day)).toList(),
      routines.fold(
        0,
        (sum, routine) => sum + routine.checkIns.where(within).length,
      ),
      goals.where((goal) => !goal.completed && !goal.cancelled).length,
    );
  }

  Set<String> get milestones => {
    if (journey.any((item) => item.kind == ProgressKind.goal))
      'First appearance goal started',
    if (journey.any((item) => item.kind == ProgressKind.decision))
      'First appearance decision confirmed',
    if (goals.any((goal) => !goal.cancelled && goal.milestone))
      'First preparation plan completed',
    if (journey.any((item) => item.kind == ProgressKind.action))
      'First real-world action reported',
    if (routines.any((routine) => routine.checkIns.isNotEmpty))
      'First scheduled routine completed',
  };

  Goal? _duplicate(String title, Topic topic, {Goal? except}) => goals
      .where(
        (goal) =>
            goal != except &&
            !goal.completed &&
            !goal.cancelled &&
            goal.topic == topic &&
            goal.title.toLowerCase() == title.trim().toLowerCase(),
      )
      .firstOrNull;

  Goal createGoal(String title, Topic topic) {
    final duplicate = _duplicate(title, topic);
    if (duplicate != null) return duplicate;
    if (title.trim().isEmpty) throw ArgumentError('A goal title is required.');
    final goal = Goal('goal-${++_nextId}', title.trim(), topic);
    _repo.goals.insert(0, goal);
    _entry(goal.id, ProgressKind.goal, goal.title);
    notifyListeners();
    return goal;
  }

  bool editGoal(Goal goal, String title) {
    if (!_editable(goal) ||
        title.trim().isEmpty ||
        _duplicate(title, goal.topic, except: goal) != null) {
      return false;
    }
    goal.title = title.trim();
    if (_repo.progress.containsKey(goal.id)) {
      _entry(goal.id, ProgressKind.goal, goal.title, correction: true);
    }
    notifyListeners();
    return true;
  }

  bool _editable(Goal goal) =>
      goals.contains(goal) && !goal.cancelled && !goal.completed;

  void addTask(Goal goal, String title) {
    final task = title.trim();
    if (!_editable(goal) ||
        task.isEmpty ||
        goal.tasks.any((item) => item.toLowerCase() == task.toLowerCase())) {
      return;
    }
    goal.extraTasks.add(task);
    notifyListeners();
  }

  void prioritize(Goal goal) {
    if (!_editable(goal) || goal.paused) return;
    _repo.goals.remove(goal);
    _repo.goals.insert(0, goal);
    notifyListeners();
  }

  void cancel(Goal goal) {
    if (!_editable(goal)) return;
    goal.cancelled = true;
    notifyListeners();
  }

  void select(Goal goal, String reference) {
    if (!_editable(goal) || goal.selected == reference) return;
    goal.selected = reference;
    _entry(
      '${goal.id}:choice',
      ProgressKind.decision,
      reference,
      correction: true,
    );
    notifyListeners();
  }

  void toggleTask(Goal goal, int index) {
    if (!_editable(goal) || index < 0 || index >= goal.tasks.length) return;
    final key = '${goal.id}:task:$index';
    if (goal.done.remove(index)) {
      _repo.progress.remove(key);
    } else {
      goal.done.add(index);
      _entry(key, ProgressKind.task, goal.tasks[index]);
    }
    notifyListeners();
  }

  void pause(Goal goal) {
    if (!_editable(goal)) return;
    goal.paused = !goal.paused;
    notifyListeners();
  }

  void complete(Goal goal) {
    if (!goals.contains(goal) || goal.cancelled) return;
    goal.completed = !goal.completed;
    notifyListeners();
  }

  Routine createRoutine(String title, Set<int> weekdays, {String? resource}) {
    if (title.trim().isEmpty || weekdays.isEmpty) {
      throw ArgumentError('Name and schedule are required.');
    }
    final routine = Routine(
      'routine-${++_nextId}',
      title.trim(),
      today,
      weekdays,
      resource: resource,
    );
    _repo.routines.add(routine);
    _repo.routineSchedules[routine.id] = Set.unmodifiable(weekdays);
    notifyListeners();
    return routine;
  }

  Set<int> selectedDays(Routine routine) =>
      _repo.routineSchedules[routine.id] ?? const {};
  bool routinePaused(Routine routine) =>
      _repo.pausedRoutines.contains(routine.id);

  void changeSchedule(Routine routine, Set<int> weekdays) {
    if (!routines.contains(routine)) return;
    _repo.routineSchedules[routine.id] = Set.unmodifiable(weekdays);
    if (!routinePaused(routine)) routine.change(today, weekdays);
    notifyListeners();
  }

  void pauseRoutine(Routine routine) {
    if (!routines.contains(routine)) return;
    if (_repo.pausedRoutines.remove(routine.id)) {
      routine.change(today, selectedDays(routine));
    } else {
      _repo.pausedRoutines.add(routine.id);
      routine.change(today, const {});
    }
    notifyListeners();
  }

  void checkIn(Routine routine, DateTime day) {
    if (!routines.contains(routine)) return;
    if (routinePaused(routine) &&
        calendarDay(day) == today &&
        !routine.checkIns.contains(today)) {
      return;
    }
    if (!routine.toggle(day, today)) return;
    if (!routines.any((item) => item.checkIns.isNotEmpty)) {
      final challenge = challenges
          .where((item) => item.id == 'routine')
          .firstOrNull;
      challenge?.checked.remove(1);
      _repo.progress.remove('challenge:routine');
    }
    notifyListeners();
  }

  // Existing H04 goal habit entry points use the same schedule engine.
  void schedule(Goal goal, int weekday) {
    if (!_editable(goal)) return;
    if (goal.routine case final routine?) {
      final days = {...selectedDays(routine)};
      if (!days.remove(weekday)) days.add(weekday);
      changeSchedule(routine, days);
    } else {
      goal.routine = createRoutine(goal.title, {weekday});
      notifyListeners();
    }
  }

  void habit(Goal goal) {
    if (!goals.contains(goal) || goal.cancelled) return;
    if (goal.routine case final routine?) checkIn(routine, today);
  }

  void report(Goal goal, String text, {bool outcome = false}) {
    final detail = text.trim();
    if (!goals.contains(goal) ||
        goal.cancelled ||
        detail.isEmpty ||
        (outcome && goal.action == null)) {
      return;
    }
    if (outcome) {
      goal.outcome = detail;
    } else {
      goal.action = detail;
    }
    _entry(
      '${goal.id}:${outcome ? 'outcome' : 'action'}',
      outcome ? ProgressKind.outcome : ProgressKind.action,
      detail,
      correction: true,
    );
    notifyListeners();
  }

  List<({String id, String title, Topic topic, List<String> criteria})>
  get offers => [
    if (resources == LoadState.ready &&
        wardrobe.any(
          (item) =>
              RegExp(r'shirt|oxford', caseSensitive: false).hasMatch(item),
        ))
      (
        id: 'shirt',
        title: 'One shirt, three outfits',
        topic: Topic.outfit,
        criteria: [
          'Choose an existing shirt',
          'Record three ways you could wear it',
        ],
      ),
    if (preferences.contains(Topic.hair) || explicitTopic == Topic.hair)
      (
        id: 'hair',
        title: 'Explore and compare hairstyles',
        topic: Topic.hair,
        criteria: [
          'Find two references',
          'Name a difference that matters to you',
        ],
      ),
    if (resources == LoadState.ready && wardrobe.isNotEmpty)
      (
        id: 'colour',
        title: 'Experiment with colour combinations',
        topic: Topic.outfit,
        criteria: [
          'Pick two colours from pieces you have',
          'Try the pairing and note what you noticed',
        ],
      ),
    if (routines.any((routine) => routine.resource == null) ||
        preferences.contains(Topic.grooming))
      (
        id: 'routine',
        title: 'Follow a selected grooming routine',
        topic: Topic.grooming,
        criteria: [
          'Choose a routine and schedule',
          'Record one scheduled check-in',
        ],
      ),
    if (resources == LoadState.ready && wardrobe.isNotEmpty)
      (
        id: 'organize',
        title: 'Organize existing wardrobe items',
        topic: Topic.outfit,
        criteria: [
          'Choose items you already have',
          'Group them for an occasion or season',
        ],
      ),
  ].where((offer) => !_repo.exclusions.contains(offer.topic)).toList();

  bool acceptChallenge(String id) {
    final offer = offers.where((offer) => offer.id == id).firstOrNull;
    if (offer == null || challenges.any((challenge) => challenge.id == id)) {
      return false;
    }
    _repo.challenges.add(Challenge(id, offer.title, offer.criteria));
    notifyListeners();
    return true;
  }

  void toggleChallenge(Challenge challenge, int index) {
    if (!challenges.contains(challenge) ||
        index < 0 ||
        index >= challenge.criteria.length) {
      return;
    }
    if (challenge.id == 'routine' && !challenge.checked.contains(index)) {
      if (routines.isEmpty ||
          (index == 1 &&
              !routines.any((routine) => routine.checkIns.isNotEmpty))) {
        return;
      }
    }
    if (!challenge.checked.remove(index)) challenge.checked.add(index);
    final key = 'challenge:${challenge.id}';
    if (challenge.complete) {
      _entry(key, ProgressKind.challenge, challenge.title);
    } else {
      _repo.progress.remove(key);
    }
    notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}
