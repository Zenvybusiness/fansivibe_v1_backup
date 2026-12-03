class StructuredGoal {
  const StructuredGoal({
    required this.id,
    required this.category,
    required this.outcome,
    required this.status,
    required this.createdAt,
    required this.updatedAt,
    this.subject,
    this.priority,
    this.targetDate,
    this.successCriteria,
    this.desiredChanges,
    this.preserveCharacteristics,
    this.acceptableTradeoffs,
  });

  final String id, category, outcome, status, createdAt, updatedAt;
  final String? subject, priority, targetDate, successCriteria;

  final String? desiredChanges;
  final String? preserveCharacteristics;
  final String? acceptableTradeoffs;

  static StructuredGoal? fromJson(Object? raw) {
    if (raw case {
      'goalId': final String id,
      'category': final String category,
      'desiredOutcome': final String outcome,
      'status': final String status,
      'createdAt': final String createdAt,
      'updatedAt': final String updatedAt,
    }) {
      final json = raw as Map;
      String? optional(String key) =>
          json[key] is String ? json[key] as String : null;
      return StructuredGoal(
        id: id,
        category: category,
        outcome: outcome,
        status: status,
        createdAt: createdAt,
        updatedAt: updatedAt,
        subject: optional('targetSubject'),
        priority: optional('priority'),
        targetDate: optional('targetDate'),
        successCriteria: optional('successCriteria'),
        desiredChanges: optional('desiredChanges'),
        preserveCharacteristics: optional('preserveCharacteristics'),
        acceptableTradeoffs: optional('acceptableTradeoffs'),
      );
    }
    return null;
  }

  Map<String, String?> toJson() => {
    'goalId': id,
    'category': category,
    'desiredOutcome': outcome,
    'status': status,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
    'targetSubject': subject,
    'priority': priority,
    'targetDate': targetDate,
    'successCriteria': successCriteria,
    'desiredChanges': desiredChanges,
    'preserveCharacteristics': preserveCharacteristics,
    'acceptableTradeoffs': acceptableTradeoffs,
    'source': 'user',
  };
}
