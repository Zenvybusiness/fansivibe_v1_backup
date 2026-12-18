// A UTC-shaped calendar key, not an instant. The clock supplies the customer's
// local wall date. Calendar math then stays independent of DST and UTC offsets.
DateTime calendarDay(DateTime local) =>
    DateTime.utc(local.year, local.month, local.day);
const oneDay = Duration(days: 1);

class Routine {
  Routine(this.id, this.title, DateTime day, Set<int> weekdays, {this.resource})
    : started = calendarDay(day),
      _schedules = {calendarDay(day): Set.unmodifiable(weekdays)};

  final String id;
  final String title;
  final String? resource;
  final DateTime started;
  final Map<DateTime, Set<int>> _schedules;
  final _checkIns = <DateTime>{};
  Set<DateTime> get checkIns => Set.unmodifiable(_checkIns);

  Set<int> weekdaysAt(DateTime localDay) {
    final day = calendarDay(localDay);
    final revisions =
        _schedules.keys.where((date) => !date.isAfter(day)).toList()..sort();
    return revisions.isEmpty ? const {} : _schedules[revisions.last]!;
  }

  bool eligible(DateTime day) => weekdaysAt(day).contains(day.weekday);

  void change(DateTime today, Set<int> weekdays) {
    final day = calendarDay(today);
    // A recorded check-in retains the schedule under which it was accepted.
    _schedules.removeWhere((date, _) => date.isAfter(day));
    _schedules[_checkIns.contains(day) ? day.add(oneDay) : day] =
        Set.unmodifiable(weekdays);
  }

  bool toggle(DateTime day, DateTime today) {
    final date = calendarDay(day);
    if (date.isAfter(calendarDay(today)) || !eligible(date)) return false;
    if (!_checkIns.remove(date)) _checkIns.add(date);
    return true;
  }

  ({int current, int longest}) streaks(DateTime today) {
    var running = 0;
    var longest = 0;
    final end = calendarDay(today);
    for (var day = started; !day.isAfter(end); day = day.add(oneDay)) {
      if (!eligible(day)) continue;
      if (_checkIns.contains(day)) {
        running++;
        if (running > longest) longest = running;
      } else if (day != end) {
        running = 0;
      }
    }
    return (current: running, longest: longest);
  }
}

enum ProgressKind {
  goal('Goal started'),
  decision('Decision confirmed'),
  task('Preparation task completed'),
  action('Real-world action reported'),
  outcome('Outcome reported'),
  challenge('Challenge completed'),
  checkIn('Routine check-in');

  const ProgressKind(this.label);
  final String label;
}

typedef ProgressEntry = ({
  String id,
  ProgressKind kind,
  String detail,
  DateTime day,
  DateTime time,
});

class Challenge {
  Challenge(this.id, this.title, this.criteria);
  final String id;
  final String title;
  final List<String> criteria;
  final checked = <int>{};
  bool get complete => checked.length == criteria.length;
}

class WeeklyReview {
  const WeeklyReview(
    this.weekStart,
    this.entries,
    this.checkIns,
    this.unresolved,
  );
  final DateTime weekStart;
  final List<ProgressEntry> entries;
  final int checkIns;
  final int unresolved;
  int count(ProgressKind kind) =>
      entries.where((entry) => entry.kind == kind).length;
}
