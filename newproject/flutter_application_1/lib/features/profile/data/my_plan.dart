/// Independent personal styling plan stored in `preferences.my_plans`.
class MyPlanStep {
  const MyPlanStep({required this.title, required this.isCompleted});

  final String title;
  final bool isCompleted;

  static MyPlanStep? fromJson(Object? raw) {
    if (raw case {
      'title': final String title,
      'isCompleted': final bool done,
    }) {
      return MyPlanStep(title: title, isCompleted: done);
    }
    return null;
  }

  Map<String, Object?> toJson() => {'title': title, 'isCompleted': isCompleted};
}

/// Eight approved experience dimensions (D09). Each is 1-5 or absent.
/// For effort and difficulty 5 means most demanding; for the other
/// dimensions 5 means most favourable.
class MyPlanOutcome {
  const MyPlanOutcome({
    this.overall,
    this.appearanceSatisfaction,
    this.confidence,
    this.comfort,
    this.maintenanceEffort,
    this.practicalDifficulty,
    this.contextSuitability,
    this.costExperience,
    this.futureIntention,
    this.note,
    this.recordedAt,
    this.correctedAt,
    this.withdrawnAt,
    this.correctionReason,
  });

  static const dimensions = [
    'appearanceSatisfaction',
    'confidence',
    'comfort',
    'maintenanceEffort',
    'practicalDifficulty',
    'contextSuitability',
    'costExperience',
    'futureIntention',
  ];
  static const overalls = [
    'positive',
    'mixed',
    'negative',
    'prefer_not_to_answer',
  ];

  final String? overall;
  final int? appearanceSatisfaction;
  final int? confidence;
  final int? comfort;
  final int? maintenanceEffort;
  final int? practicalDifficulty;
  final int? contextSuitability;
  final int? costExperience;
  final int? futureIntention;
  final String? note;
  final String? recordedAt;
  final String? correctedAt;
  final String? withdrawnAt;
  final String? correctionReason;

  bool get isWithdrawn => withdrawnAt != null;
  bool get isCorrected => correctedAt != null && withdrawnAt == null;
  bool get isPositive => overall == 'positive';
  bool get isMixed => overall == 'mixed';

  int? valueFor(String dimension) => switch (dimension) {
    'appearanceSatisfaction' => appearanceSatisfaction,
    'confidence' => confidence,
    'comfort' => comfort,
    'maintenanceEffort' => maintenanceEffort,
    'practicalDifficulty' => practicalDifficulty,
    'contextSuitability' => contextSuitability,
    'costExperience' => costExperience,
    'futureIntention' => futureIntention,
    _ => null,
  };

  static int? _rating(Object? raw) =>
      raw is int && raw >= 1 && raw <= 5 ? raw : null;

  static String? _text(Object? raw) =>
      raw is String && raw.trim().isNotEmpty ? raw.trim() : null;

  static MyPlanOutcome? fromJson(Object? raw) {
    if (raw is! Map) return null;
    final overall = raw['overall'];
    return MyPlanOutcome(
      overall: overall is String && overalls.contains(overall) ? overall : null,
      appearanceSatisfaction: _rating(raw['appearanceSatisfaction']),
      confidence: _rating(raw['confidence']),
      comfort: _rating(raw['comfort']),
      maintenanceEffort: _rating(raw['maintenanceEffort']),
      practicalDifficulty: _rating(raw['practicalDifficulty']),
      contextSuitability: _rating(raw['contextSuitability']),
      costExperience: _rating(raw['costExperience']),
      futureIntention: _rating(raw['futureIntention']),
      note: _text(raw['note']),
      recordedAt: _text(raw['recordedAt']),
      correctedAt: _text(raw['correctedAt']),
      withdrawnAt: _text(raw['withdrawnAt']),
      correctionReason: _text(raw['correctionReason']),
    );
  }

  Map<String, Object?> toJson() => {
    if (overall != null) 'overall': overall,
    if (appearanceSatisfaction != null)
      'appearanceSatisfaction': appearanceSatisfaction,
    if (confidence != null) 'confidence': confidence,
    if (comfort != null) 'comfort': comfort,
    if (maintenanceEffort != null) 'maintenanceEffort': maintenanceEffort,
    if (practicalDifficulty != null) 'practicalDifficulty': practicalDifficulty,
    if (contextSuitability != null) 'contextSuitability': contextSuitability,
    if (costExperience != null) 'costExperience': costExperience,
    if (futureIntention != null) 'futureIntention': futureIntention,
    if (note != null) 'note': note,
    if (recordedAt != null) 'recordedAt': recordedAt,
    if (correctedAt != null) 'correctedAt': correctedAt,
    if (withdrawnAt != null) 'withdrawnAt': withdrawnAt,
    if (correctionReason != null) 'correctionReason': correctionReason,
  };

  MyPlanOutcome corrected({
    required MyPlanOutcome replacement,
    required String at,
    String? reason,
  }) => MyPlanOutcome(
    overall: replacement.overall,
    appearanceSatisfaction: replacement.appearanceSatisfaction,
    confidence: replacement.confidence,
    comfort: replacement.comfort,
    maintenanceEffort: replacement.maintenanceEffort,
    practicalDifficulty: replacement.practicalDifficulty,
    contextSuitability: replacement.contextSuitability,
    costExperience: replacement.costExperience,
    futureIntention: replacement.futureIntention,
    note: replacement.note,
    recordedAt: recordedAt,
    correctedAt: at,
    correctionReason: reason,
  );

  MyPlanOutcome withdrawn({required String at, String? reason}) =>
      MyPlanOutcome(
        overall: overall,
        appearanceSatisfaction: appearanceSatisfaction,
        confidence: confidence,
        comfort: comfort,
        maintenanceEffort: maintenanceEffort,
        practicalDifficulty: practicalDifficulty,
        contextSuitability: contextSuitability,
        costExperience: costExperience,
        futureIntention: futureIntention,
        note: note,
        recordedAt: recordedAt,
        correctedAt: correctedAt,
        withdrawnAt: at,
        correctionReason: reason ?? correctionReason,
      );
}

/// One actual execution of a plan; may be partial or repeat an earlier one.
class MyPlanExecution {
  const MyPlanExecution({
    required this.executionId,
    required this.executedOn,
    this.occasion,
    this.components = const [],
    this.modifications = const [],
    this.isPartial = false,
    this.repeatOf,
    this.outcome,
  });

  final String executionId;
  final String executedOn;
  final String? occasion;
  final List<String> components;
  final List<String> modifications;
  final bool isPartial;
  final String? repeatOf;
  final MyPlanOutcome? outcome;

  bool get isRepeated => repeatOf != null;
  bool get hasOutcome => outcome != null && !outcome!.isWithdrawn;

  MyPlanExecution withOutcome(MyPlanOutcome? value) => MyPlanExecution(
    executionId: executionId,
    executedOn: executedOn,
    occasion: occasion,
    components: components,
    modifications: modifications,
    isPartial: isPartial,
    repeatOf: repeatOf,
    outcome: value,
  );

  static List<String> _strings(Object? raw) => [
    if (raw is List)
      for (final entry in raw)
        if (entry is String && entry.trim().isNotEmpty) entry.trim(),
  ];

  static MyPlanExecution? fromJson(Object? raw) {
    if (raw case {
      'executionId': final String id,
      'executedOn': final String executedOn,
    }) {
      return MyPlanExecution(
        executionId: id,
        executedOn: executedOn,
        occasion: raw['occasion'] as String?,
        components: _strings(raw['components']),
        modifications: _strings(raw['modifications']),
        isPartial: raw['isPartial'] == true,
        repeatOf: raw['repeatOf'] as String?,
        outcome: MyPlanOutcome.fromJson(raw['outcome']),
      );
    }
    return null;
  }

  Map<String, Object?> toJson() => {
    'executionId': executionId,
    'executedOn': executedOn,
    if (occasion != null) 'occasion': occasion,
    if (components.isNotEmpty) 'components': components,
    if (modifications.isNotEmpty) 'modifications': modifications,
    'isPartial': isPartial,
    if (repeatOf != null) 'repeatOf': repeatOf,
    if (outcome != null) 'outcome': outcome!.toJson(),
  };
}

class MyPlan {
  const MyPlan({
    required this.id,
    required this.title,
    required this.status,
    required this.steps,
    required this.createdAt,
    required this.updatedAt,
    this.objective,
    this.category,
    this.linkedLookId,
    this.goalId,
    this.targetDate,
    this.priority,
    this.requirements,
    this.budget,
    this.currency,
    this.executions = const [],
  });

  static const statuses = [
    'draft',
    'active',
    'preparing',
    'ready',
    'executed',
    'reviewed',
    'paused',
    'cancelled',
  ];

  final String id;
  final String title;
  final String status;
  final List<MyPlanStep> steps;
  final String createdAt;
  final String updatedAt;
  final String? objective;
  final String? category;
  final String? linkedLookId;
  final String? goalId;
  final String? targetDate;
  final String? priority;
  final String? requirements;
  final double? budget;
  final String? currency;
  final List<MyPlanExecution> executions;

  /// Executions that are not withdrawn and carry a recorded outcome.
  List<MyPlanExecution> get reflectedExecutions =>
      executions.where((e) => e.hasOutcome).toList(growable: false);

  int get completedSteps => steps.where((step) => step.isCompleted).length;

  static MyPlan? fromJson(Object? raw) {
    if (raw is! Map) return null;
    final id = raw['planId'];
    final title = raw['title'];
    final status = raw['status'];
    if (id is! String || title is! String || status is! String) return null;
    return MyPlan(
      id: id,
      title: title,
      status: status,
      steps: [
        for (final step in (raw['steps'] as List?) ?? const [])
          if (MyPlanStep.fromJson(step) case final parsed?) parsed,
      ],
      createdAt: raw['createdAt']?.toString() ?? '',
      updatedAt: raw['updatedAt']?.toString() ?? '',
      objective: raw['objective'] as String?,
      category: raw['category'] as String?,
      linkedLookId: raw['linkedLookId'] as String?,
      goalId: raw['goalId'] as String?,
      targetDate: raw['targetDate'] as String?,
      priority: raw['priority'] as String?,
      requirements: raw['requirements'] as String?,
      budget: raw['budget'] is num ? (raw['budget'] as num).toDouble() : null,
      currency: raw['currency'] as String?,
      executions: [
        for (final execution in (raw['executions'] as List?) ?? const [])
          if (MyPlanExecution.fromJson(execution) case final parsed?) parsed,
      ],
    );
  }
}
