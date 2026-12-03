import 'package:flutter/material.dart';
import 'package:fansivibe/features/profile/data/preference_suggestion.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';

class PreferenceSuggestionsSection extends StatefulWidget {
  const PreferenceSuggestionsSection({
    super.key,
    required this.repository,
    required this.onReviewed,
    required this.profileVersion,
    this.editsPending = false,
  });

  final PreferenceSuggestionRepository repository;
  final ValueChanged<UserProfile> onReviewed;
  final int? profileVersion;
  final bool editsPending;

  @override
  State<PreferenceSuggestionsSection> createState() =>
      _PreferenceSuggestionsSectionState();
}

class _PreferenceSuggestionsSectionState
    extends State<PreferenceSuggestionsSection> {
  PreferenceSuggestionBatch? _batch;
  bool _loading = true;
  bool _reviewing = false;
  int _loadRevision = 0;
  String? _message;
  final _account = AuthSession.authVersion.value;

  bool get _active =>
      mounted &&
      AuthSession.isAuthenticated &&
      _account == AuthSession.authVersion.value;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void didUpdateWidget(PreferenceSuggestionsSection oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (!_reviewing &&
        oldWidget.profileVersion != widget.profileVersion &&
        widget.profileVersion != _batch?.profileVersion) {
      _load();
    }
  }

  Future<void> _load({String? notice}) async {
    if (!_active) return;
    final revision = ++_loadRevision;
    setState(() {
      _loading = true;
      _message = notice;
    });
    PreferenceSuggestionBatch? batch;
    try {
      batch = await widget.repository.fetchPreferenceSuggestions();
    } catch (_) {
      batch = null;
    }
    if (!_active || revision != _loadRevision) return;
    setState(() {
      _batch = batch;
      _loading = false;
      if (batch == null) _message = 'Could not load suggestions.';
    });
  }

  Future<void> _review(
    PreferenceSuggestion item,
    PreferenceSuggestionAction action,
  ) async {
    final batch = _batch;
    if (!_active ||
        _loading ||
        _reviewing ||
        widget.editsPending ||
        batch == null) {
      return;
    }
    setState(() {
      _reviewing = true;
      _message = null;
    });
    try {
      final result = await widget.repository.reviewPreferenceSuggestion(
        suggestion: item,
        action: action,
        expectedVersion: batch.profileVersion,
      );
      if (!_active) return;
      final profile = result.profile;
      if (profile != null) {
        widget.onReviewed(profile);
        await _load(
          notice: action == PreferenceSuggestionAction.accept
              ? 'Added to your style preferences.'
              : 'Suggestion dismissed.',
        );
      } else if (result.status == 409 || result.status == 404) {
        await _load(notice: 'Suggestions changed. Review the latest list.');
      } else {
        setState(() => _message = 'Could not save your review. Try again.');
      }
    } catch (_) {
      if (_active) {
        setState(() => _message = 'Could not save your review. Try again.');
      }
    } finally {
      if (_active) setState(() => _reviewing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!_active) return const SizedBox.shrink();
    final batch = _batch;
    final enabled = !_loading && !_reviewing && !widget.editsPending;
    final text = Theme.of(context).textTheme;
    return FansivibeCard(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Suggested preferences', style: text.titleMedium),
            if (_message != null) Text(_message!, style: text.bodySmall),
            if (_loading)
              const LinearProgressIndicator(
                semanticsLabel: 'Loading suggestions',
              )
            else if (batch == null)
              TextButton(onPressed: () => _load(), child: const Text('Retry'))
            else if (batch.evidenceLimitReached)
              const Text(
                'Suggestions are unavailable for this activity window.',
              )
            else if (batch.suggestions.isEmpty)
              const Text('No suggestions to review.'),
            if (widget.editsPending && (batch?.suggestions.isNotEmpty ?? false))
              const Text(
                'Save or discard your edits before reviewing suggestions.',
              ),
            if (!_loading && batch != null)
              for (final item in batch.suggestions) ...[
                const Divider(),
                Text(item.label, style: text.titleSmall),
                Text(switch (item.group) {
                  'preferredAesthetics' => 'Preferred aesthetic',
                  'preferredColors' => 'Preferred color',
                  _ => 'Preferred material',
                }),
                Text(
                  'Recorded favorites on ${item.distinctTargets} different catalog items.',
                ),
                Text(item.limitation, style: text.bodySmall),
                Wrap(
                  spacing: 8,
                  children: [
                    FilledButton(
                      onPressed: enabled
                          ? () =>
                                _review(item, PreferenceSuggestionAction.accept)
                          : null,
                      child: const Text('Accept'),
                    ),
                    TextButton(
                      onPressed: enabled
                          ? () => _review(
                              item,
                              PreferenceSuggestionAction.dismiss,
                            )
                          : null,
                      child: const Text('Dismiss'),
                    ),
                  ],
                ),
              ],
          ],
        ),
      ),
    );
  }
}
