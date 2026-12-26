import 'dart:typed_data';

import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/profile/presentation/skin_body_review.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:flutter/material.dart';
import 'package:fansivibe/shared/utils/appearance_collection_policy.dart';
import 'package:image_picker/image_picker.dart';

class BodyAppearanceDialog extends StatefulWidget {
  const BodyAppearanceDialog({
    super.key,
    this.client,
    this.pickPhoto,
    this.repository,
    this.photoCollectionAvailable = persistentAppearancePhotosAvailable,
  });

  final OutfitScanClient? client;
  final Future<XFile?> Function()? pickPhoto;
  final UserProfileRepositoryImpl? repository;

  /// Defaults to [persistentAppearancePhotosAvailable]; overridable only in
  /// isolated tests exercising the upload/review flow.
  final bool photoCollectionAvailable;

  @override
  State<BodyAppearanceDialog> createState() => _BodyAppearanceDialogState();
}

class _BodyAppearanceDialogState extends State<BodyAppearanceDialog> {
  static const _maxBytes = 20 * 1024 * 1024;
  late final _client = widget.client ?? OutfitScanClient();
  final _account = AuthSession.authVersion.value;
  Uint8List? _photo;
  String? _filename;
  String? _key;
  String? _runId;
  String? _message;
  Map<String, dynamic>? _observations;
  bool _saved = false;
  bool _busy = false;
  bool _invalidated = false;
  int _generation = 0;

  @override
  void initState() {
    super.initState();
    AuthSession.authVersion.addListener(_invalidate);
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_invalidate);
    _discardPhoto();
    super.dispose();
  }

  void _discardPhoto() {
    final photo = _photo;
    if (photo != null) MemoryImage(photo).evict();
    _photo = null;
  }

  void _invalidate() => setState(() {
    _invalidated = true;
    _generation++;
    _discardPhoto();
    _observations = null;
  });

  bool _active(int generation) =>
      mounted &&
      generation == _generation &&
      _account == AuthSession.authVersion.value;

  Future<void> _pick() async {
    final generation = ++_generation;
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      final picked =
          await (widget.pickPhoto?.call() ??
              ImagePicker().pickImage(source: ImageSource.gallery));
      if (!_active(generation) || picked == null) return;
      if (!RegExp(
            r'\.(jpe?g|png|webp)$',
            caseSensitive: false,
          ).hasMatch(picked.name) ||
          await picked.length() > _maxBytes) {
        if (_active(generation)) {
          setState(
            () => _message = 'Choose a JPEG, PNG or WebP photo up to 20 MB.',
          );
        }
        return;
      }
      final bytes = await picked.readAsBytes();
      if (!_active(generation)) return;
      if (bytes.isEmpty || bytes.length > _maxBytes) {
        setState(
          () => _message = 'This photo could not be read or exceeds 20 MB.',
        );
        return;
      }
      setState(() {
        _discardPhoto();
        _photo = bytes;
        _filename = picked.name;
        _key = newOutfitScanIdempotencyKey();
        _runId = null;
        _observations = null;
      });
    } catch (_) {
      if (_active(generation)) {
        setState(
          () => _message = 'Could not open the photo picker. Try again.',
        );
      }
    } finally {
      if (_active(generation)) setState(() => _busy = false);
    }
  }

  Future<void> _submit() async {
    if (!widget.photoCollectionAvailable) return;
    final photo = _photo;
    if (photo == null ||
        _busy ||
        _invalidated ||
        !AuthSession.isAuthenticated) {
      return;
    }
    final generation = ++_generation;
    setState(() {
      _busy = true;
      _message = null;
      _observations = null;
    });
    try {
      final runId =
          _runId ??
          await _client.submitBodyAppearanceBytes(
            photo,
            filename: _filename!,
            idempotencyKey: _key!,
          );
      if (!_active(generation)) return;
      if (runId == null) {
        setState(
          () => _message =
              'Could not submit the photo. Try again or choose another photo.',
        );
        return;
      }
      _runId = runId;
      for (var attempt = 0; attempt < 20; attempt++) {
        final run = await _client.getAnalysisRun(runId);
        if (!_active(generation)) return;
        if (run.isCompleted) {
          final result = run.data?['result'];
          if (result is! Map<String, dynamic> ||
              result['analysisKind'] != 'bodyAppearance') {
            setState(
              () => _message =
                  'Could not read this body analysis. Choose another photo.',
            );
            return;
          }
          final observations = result['skinBodyObservations'];
          setState(() {
            _observations = observations is Map<String, dynamic>
                ? observations
                : {};
            _discardPhoto();
          });
          return;
        }
        if (run.isFailed || run.statusCode == 404) {
          setState(() {
            _runId = null;
            _key = newOutfitScanIdempotencyKey();
            _message =
                'Analysis could not finish. Try again or choose another photo.';
          });
          return;
        }
        if (run.statusCode != 200) break;
        await Future<void>.delayed(const Duration(seconds: 2));
        if (!_active(generation)) return;
      }
      setState(
        () => _message =
            'The result is unavailable right now. Try again to check it.',
      );
    } catch (_) {
      if (_active(generation)) {
        setState(() => _message = 'Could not finish analysis. Try again.');
      }
    } finally {
      if (_active(generation)) setState(() => _busy = false);
    }
  }

  Widget _estimate(String field, String label) {
    final item = _observations?[field];
    if (item is! Map ||
        item['status'] != 'estimated' ||
        item['value'] is! String) {
      return Text('$label: insufficient evidence');
    }
    final value = (item['value'] as String).replaceAll('_', ' ');
    final limitations = item['limitations'];
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('$label: $value'),
          if (limitations is List)
            for (final text in limitations.whereType<String>()) Text(text),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('Analyze body appearance'),
    scrollable: true,
    content: SizedBox(
      width: 420,
      child: _invalidated
          ? const Text('Your account changed. Return to the editor.')
          : Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Photo collection is temporarily unavailable. You can enter body characteristics manually.'),
                TextButton(
                  onPressed: _busy || !widget.photoCollectionAvailable ? null : _pick,
                  child: Text(
                    _photo != null || _observations != null
                        ? 'Replace photo'
                        : 'Choose photo',
                  ),
                ),
                if (_photo case final photo?)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 12),
                    child: Image.memory(
                      photo,
                      height: 220,
                      fit: BoxFit.contain,
                      semanticLabel: 'Selected body photo preview',
                      errorBuilder: (_, _, _) => const Text(
                        'Preview unavailable. You can choose another photo.',
                      ),
                    ),
                  ),
                if (_busy) const LinearProgressIndicator(),
                if (_message case final message?)
                  Semantics(liveRegion: true, child: Text(message)),
                if (_observations != null) ...[
                  const SizedBox(height: 12),
                  const Text(
                    'Approximate photo estimates. Your profile has not changed.',
                  ),
                  if (_observations!.isEmpty)
                    const Text('Insufficient evidence for body estimates.')
                  else ...[
                    _estimate('bodyType', 'Body type'),
                    _estimate('bodyShape', 'Body shape'),
                    const SizedBox(height: 8),
                    SkinBodyReviewButton(
                      runId: _runId,
                      observations: _observations,
                      repository: widget.repository,
                      onSaved: () => _saved = true,
                    ),
                  ],
                ],
              ],
            ),
    ),
    actions: [
      TextButton(
        onPressed: () {
          _generation++;
          _discardPhoto();
          Navigator.pop(context, _saved);
        },
        child: const Text('Return to manual editing'),
      ),
      if (!_invalidated && _photo != null)
        FilledButton(
          onPressed: _busy ? null : _submit,
          child: Text(
            _busy
                ? 'Working…'
                : _message != null
                ? 'Try again'
                : 'Analyze photo',
          ),
        ),
    ],
  );
}
