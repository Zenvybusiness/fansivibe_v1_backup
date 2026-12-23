import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/features/outfit_scan/presentation/scan_stylist_screen.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// Reopens an owned scan without submitting the photo for analysis again.
class ScanRestoreScreen extends StatefulWidget {
  const ScanRestoreScreen({super.key, required this.runId});
  final String runId;

  @override
  State<ScanRestoreScreen> createState() => _ScanRestoreScreenState();
}

class _ScanRestoreScreenState extends State<ScanRestoreScreen> {
  final _client = OutfitScanClient();
  late final int _epoch = AuthSession.authVersion.value;
  Map<String, dynamic>? _snapshot;
  Uint8List? _image;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    final run = await _client.getAnalysisRun(widget.runId);
    final image = run.isCompleted
        ? await _client.getScanImage(widget.runId)
        : null;
    if (!mounted) return;
    setState(() {
      _loading = false;
      if (AuthSession.authVersion.value == _epoch && run.isCompleted) {
        final result = run.data?['result'];
        if (result is Map<String, dynamic>) _snapshot = result;
        _image = image;
      }
    });
  }

  Future<void> _delete() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
        title: const Text('Delete this scan?'),
        content: const Text(
          'The original photo and scan will be removed. Saved looks remain.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialog, false),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(dialog, true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );
    if (confirmed != true ||
        !mounted ||
        AuthSession.authVersion.value != _epoch) {
      return;
    }
    final deleted = await _client.deleteScan(widget.runId);
    if (!mounted) return;
    if (deleted) {
      Navigator.of(context).pop();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Could not delete this scan.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!_loading &&
        _snapshot != null &&
        AuthSession.authVersion.value == _epoch) {
      return ScanStylistScreen(
        snapshot: _snapshot!,
        runId: widget.runId,
        image: _image,
      );
    }
    return Scaffold(
      appBar: AppBar(title: const Text('Your AI Stylist')),
      body: Center(
        child: _loading
            ? const CircularProgressIndicator()
            : Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Text('This scan is unavailable.'),
                  TextButton(onPressed: _load, child: const Text('Retry')),
                  if (AuthSession.authVersion.value == _epoch)
                    TextButton(
                      onPressed: _delete,
                      child: const Text('Delete Scan'),
                    ),
                ],
              ),
      ),
    );
  }
}
