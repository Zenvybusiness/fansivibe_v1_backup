import 'dart:async';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

/// Onboarding analysis step: runs the real guest preview when photo bytes
/// are supplied, otherwise opens the empty result state.
///
/// With [imageBytes] (guest path from [PhotoCaptureScreen]), this screen is
/// the "analysis in progress" state for one synchronous preview pass over
/// `POST /v1/analysis/outfit/ephemeral`, which returns the face observation
/// and the single garment observation together. No run row is created,
/// nothing is persisted server-side, and no result is fabricated: whatever
/// the backend returns verbatim travels to [RouteNames.yourAnalysis].
class AiAnalysisScreen extends StatefulWidget {
  const AiAnalysisScreen({super.key, this.imageBytes, this.outfitClient});

  /// Captured photo bytes (in-memory route extra, never persisted).
  final Uint8List? imageBytes;

  /// Injectable transport (tests supply a fake via an `http/testing`
  /// MockClient-backed instance; production uses the default).
  final OutfitScanClient? outfitClient;

  @override
  State<AiAnalysisScreen> createState() => _AiAnalysisScreenState();
}

class _AiAnalysisScreenState extends State<AiAnalysisScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      final bytes = widget.imageBytes;
      if (bytes == null || bytes.isEmpty) {
        context.pushReplacementNamed(RouteNames.yourAnalysis);
      } else {
        unawaited(_runPreview(bytes));
      }
    });
  }

  Future<void> _runPreview(Uint8List bytes) async {
    clearPendingEphemeralResult(feature: EphemeralFeature.outfit);
    final outfit = widget.outfitClient ?? OutfitScanClient();
    final result = await outfit.submitOutfitEphemeralBytes(
      bytes,
      filename: 'style_capture.jpg',
    );
    if (!mounted) return;
    final snapshot = result.snapshot;
    if (snapshot != null) {
      stashPendingEphemeralResult(
        feature: EphemeralFeature.outfit,
        snapshot: snapshot,
      );
    }
    context.pushReplacementNamed(
      RouteNames.yourAnalysis,
      extra: <String, dynamic>{
        'imageBytes': bytes,
        'outfitSnapshot': snapshot,
        'outfitFailure': result.failureReason,
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Style assessment')),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                if (MediaQuery.disableAnimationsOf(context))
                  const Icon(
                    Icons.hourglass_top_rounded,
                    color: FansivibeColors.primary,
                  )
                else
                  const CircularProgressIndicator(),
                const SizedBox(height: 24),
                Semantics(
                  liveRegion: true,
                  child: Text(
                    'Analyzing your style…',
                    textAlign: TextAlign.center,
                    style: FansivibeTypography.headlineMediumWithFamily,
                  ),
                ),
                const SizedBox(height: 8),
                const Text(
                  'We’re looking for visible features in the photo you submitted.',
                  textAlign: TextAlign.center,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
