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
  });

  final String id, category, outcome, status, createdAt, updatedAt;
  final String? subject, priority, targetDate, successCriteria;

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
    'source': 'user',
  };
}
