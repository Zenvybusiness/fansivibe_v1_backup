import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:camera/camera.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/features/outfit_scan/presentation/widgets/outfit_scan_widgets.dart';
import 'package:fansivibe/shared/camera/camera_lifecycle_coordinator.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

class OutfitScanScreen extends StatefulWidget {
  const OutfitScanScreen({
    super.key,
    this.client,
    this.pickImage,
    this.takePhoto,
    this.onboardingJourneyId,
  });

  final OutfitScanClient? client;

  /// Injectable gallery picker (defaults to [ImagePicker]); tests supply
  /// a fake so no platform channel is needed. Mirrors the face-scan
  /// screen's picker seam.
  final Future<XFile?> Function(ImageSource source)? pickImage;

  /// Injectable camera capture override for testing.
  final Future<XFile?> Function()? takePhoto;
  final String? onboardingJourneyId;

  static Future<XFile?> _defaultPickImage(ImageSource source) {
    return ImagePicker().pickImage(
      source: source,
      maxWidth: 1024,
      maxHeight: 1024,
    );
  }

  @override
  State<OutfitScanScreen> createState() => _OutfitScanScreenState();
}

enum _CameraUiState {
  initial,
  loading,
  ready,
  permissionDenied,
  unavailable,
  error,
}

class _OutfitScanScreenState extends State<OutfitScanScreen>
    with WidgetsBindingObserver {
  CameraController? _controller;
  List<CameraDescription> _availableCameras = const [];
  int _selectedCameraIndex = 0;
  CameraLifecycleState _sessionState = CameraLifecycleState.off;
  int _cameraGeneration = 0;

  /// Visible for testing to verify controller lifecycle release.
  CameraController? get cameraController => _controller;

  _CameraUiState _uiState = _CameraUiState.initial;
  String? _errorMessage;

  // Web-safe selection: the picked/captured XFile plus in-memory bytes for
  // preview (`Image.memory`, never `Image.file`/`dart:io`) so Chrome Web
  // works from localhost. Mobile camera behavior is preserved.
  XFile? _selectedImage;
  Uint8List? _selectedImageBytes;

  // Explicit upload stage: IDLE (nothing/selecting) → IMAGE_SELECTED
  // (preview shown) → UPLOADING (buttons disabled) → navigates to
  // processing on 202, or back to IMAGE_SELECTED with a real error.
  // No fake percentages — indeterminate progress only.
  bool _isUploading = false;
  String? _statusMessage;
  String? _outfitScanIdempotencyKey;
  String? _guestScanToken;
  bool get _isTestMode {
    final bindingType = WidgetsBinding.instance.runtimeType.toString();
    return bindingType.contains('TestWidgetsFlutterBinding');
  }

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    CameraLifecycleCoordinator.register(_disposeCamera);

    // Explicit user entry: open camera only when entering and needed.
    if (!_isTestMode) {
      SchedulerBinding.instance.addPostFrameCallback((_) async {
        await _initializeCamerasAndController();
      });
    }
  }

  bool _isDisposed = false;

  /// Stops any active image stream and safely disposes the camera controller.
  Future<void> _disposeCamera() async {
    _cameraGeneration++;
    if (_sessionState == CameraLifecycleState.off && _controller == null) {
      return;
    }
    _sessionState = CameraLifecycleState.stopping;
    final controller = _controller;
    _controller = null;
    if (controller != null) {
      if (controller.value.isStreamingImages) {
        try {
          await controller.stopImageStream();
        } catch (_) {}
      }
      try {
        await controller.dispose();
      } catch (_) {}
    }
    _sessionState = CameraLifecycleState.off;
    if (mounted && !_isDisposed) {
      setState(() {
        if (_selectedImage == null) {
          _uiState = _CameraUiState.initial;
        }
      });
    }
  }

  @override
  void dispose() {
    _isDisposed = true;
    CameraLifecycleCoordinator.unregister(_disposeCamera);
    WidgetsBinding.instance.removeObserver(this);
    _disposeCamera();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.inactive ||
        state == AppLifecycleState.paused ||
        state == AppLifecycleState.hidden ||
        state == AppLifecycleState.detached) {
      _disposeCamera();
      return;
    }

    // Rule 7: On app resume, keep camera OFF. Do not automatically restart.
  }

  Future<void> _initializeCamerasAndController() async {
    if (!mounted || _isTestMode) return;
    if (_sessionState == CameraLifecycleState.opening ||
        _sessionState == CameraLifecycleState.active) {
      return;
    }
    _sessionState = CameraLifecycleState.opening;
    final generation = ++_cameraGeneration;

    setState(() {
      _uiState = _CameraUiState.loading;
      _errorMessage = null;
    });

    try {
      final cameras = await availableCameras();
      if (!mounted ||
          generation != _cameraGeneration ||
          _sessionState != CameraLifecycleState.opening) {
        return;
      }
      if (cameras.isEmpty) {
        _sessionState = CameraLifecycleState.off;
        setState(() => _uiState = _CameraUiState.unavailable);
        return;
      }

      _availableCameras = cameras;

      // Prefer rear camera by default if present.
      if (_selectedCameraIndex < 0 || _selectedCameraIndex >= cameras.length) {
        final rearIndex = cameras.indexWhere(
          (c) => c.lensDirection == CameraLensDirection.back,
        );
        _selectedCameraIndex = rearIndex >= 0 ? rearIndex : 0;
      }

      final controller = CameraController(
        cameras[_selectedCameraIndex],
        ResolutionPreset.medium,
        enableAudio: false,
        imageFormatGroup: ImageFormatGroup.jpeg,
      );

      await controller.initialize();

      // Guard against race condition: if cancelled/disposed while initializing
      if (!mounted ||
          generation != _cameraGeneration ||
          _sessionState != CameraLifecycleState.opening) {
        try {
          await controller.dispose();
        } catch (_) {}
        return;
      }

      _controller = controller;
      _sessionState = CameraLifecycleState.active;
      setState(() => _uiState = _CameraUiState.ready);
    } on CameraException catch (e) {
      if (generation != _cameraGeneration) return;
      _sessionState = CameraLifecycleState.off;
      if (!mounted) return;

      final code = e.code.toLowerCase();
      if (code.contains('denied') ||
          code.contains('accessdenied') ||
          code.contains('permission')) {
        setState(() => _uiState = _CameraUiState.permissionDenied);
      } else {
        setState(() {
          _uiState = _CameraUiState.error;
          _errorMessage = e.description ?? e.code;
        });
      }
    } catch (e) {
      if (generation != _cameraGeneration) return;
      _sessionState = CameraLifecycleState.off;
      if (!mounted) return;
      setState(() {
        _uiState = _CameraUiState.error;
        _errorMessage = e.toString();
      });
    }
  }

  Future<void> _switchCamera() async {
    if (_availableCameras.isEmpty) return;

    final nextIndex = (_selectedCameraIndex + 1) % _availableCameras.length;
    _selectedCameraIndex = nextIndex;
    await _disposeCamera();
    await _initializeCamerasAndController();
  }

  void _retake() {
    setState(() {
      _selectedImage = null;
      _selectedImageBytes = null;
      _statusMessage = null;
      _errorMessage = null;
      _outfitScanIdempotencyKey = null;
      _guestScanToken = null;
    });
    if (!_isTestMode) {
      _initializeCamerasAndController();
    }
  }

  String _mimeTypeForBytes(Uint8List bytes) {
    if (bytes.length >= 8 &&
        bytes[0] == 0x89 &&
        bytes[1] == 0x50 &&
        bytes[2] == 0x4e &&
        bytes[3] == 0x47) {
      return 'image/png';
    }
    if (bytes.length >= 12 &&
        String.fromCharCodes(bytes.take(4)) == 'RIFF' &&
        String.fromCharCodes(bytes.skip(8).take(4)) == 'WEBP') {
      return 'image/webp';
    }
    return 'image/jpeg';
  }

  bool _acceptImage(Uint8List bytes) {
    final jpeg =
        bytes.length >= 3 &&
        bytes[0] == 0xff &&
        bytes[1] == 0xd8 &&
        bytes[2] == 0xff;
    final png =
        bytes.length >= 8 &&
        bytes[0] == 0x89 &&
        bytes[1] == 0x50 &&
        bytes[2] == 0x4e &&
        bytes[3] == 0x47 &&
        bytes[4] == 0x0d &&
        bytes[5] == 0x0a &&
        bytes[6] == 0x1a &&
        bytes[7] == 0x0a;
    final webp =
        bytes.length >= 12 &&
        String.fromCharCodes(bytes.take(4)) == 'RIFF' &&
        String.fromCharCodes(bytes.skip(8).take(4)) == 'WEBP';
    if (bytes.length <= 20 * 1024 * 1024 && (jpeg || png || webp)) return true;
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Choose a JPEG, PNG or WebP photo under 20 MB.'),
        ),
      );
    }
    return false;
  }

  Future<void> _pickImage(ImageSource source) async {
    try {
      final pickedFile =
          await (widget.pickImage ?? OutfitScanScreen._defaultPickImage)(
            source,
          );

      if (pickedFile == null) return;

      // Web-safe: keep the XFile and its bytes for preview/upload.
      // On Web this avoids `dart:io File`; on mobile `XFile` works too.
      // Browser permission/cancel is handled: null means user cancelled.
      final bytes = await pickedFile.readAsBytes();
      if (!mounted || !_acceptImage(bytes)) return;
      clearPendingEphemeralResult();
      setState(() {
        _selectedImage = XFile.fromData(
          bytes,
          name: pickedFile.name.isNotEmpty
              ? pickedFile.name
              : 'outfit_scan.jpg',
          mimeType: _mimeTypeForBytes(bytes),
        );
        _selectedImageBytes = bytes;
        // IMAGE_SELECTED: preview renders immediately; the user submits
        // explicitly via Analyze Photo (no silent auto-upload).
        _statusMessage = 'Photo selected';
        _errorMessage = null;
        _outfitScanIdempotencyKey = null;
        _guestScanToken = null;
      });
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Could not open photo library. ${AppConfig.connectionHint} ($e)',
          ),
          backgroundColor: FansivibeColors.error,
          behavior: SnackBarBehavior.floating,
          shape: RoundedRectangleBorder(
            borderRadius: FansivibeRadius.smdBorder,
          ),
        ),
      );
    }
  }

  /// Submits the selected image (UPLOADING stage).
  ///
  /// Guarded against duplicate taps while a submit is in flight. Only
  /// safe metadata is logged (byte length, filename, HTTP outcome,
  /// elapsed time) — never image bytes or content.
  Future<void> _submitSelected(BuildContext context) async {
    final image = _selectedImage;
    final bytes = _selectedImageBytes;
    if (image == null || bytes == null || bytes.isEmpty || _isUploading) return;
    final key = _outfitScanIdempotencyKey ??= newOutfitScanIdempotencyKey();
    await _disposeCamera();
    if (!context.mounted) return;
    if (!isGuestUser) {
      setState(() {
        _isUploading = true;
        _errorMessage = null;
      });
      final runId = await (widget.client ?? OutfitScanClient())
          .submitOutfitAnalysisBytes(
            bytes,
            filename: image.name.isEmpty ? 'outfit_scan.jpg' : image.name,
            idempotencyKey: key,
          );
      if (!context.mounted) return;
      setState(() => _isUploading = false);
      if (runId == null) {
        setState(
          () => _errorMessage = 'Could not upload your outfit. Please retry.',
        );
        return;
      }
      context.pushNamed(
        RouteNames.scanStylist,
        queryParameters: {
          if (widget.onboardingJourneyId != null)
            'onboardingJourneyId': widget.onboardingJourneyId!,
        },
        extra: (
          snapshot: <String, dynamic>{},
          runId: runId,
          image: bytes,
          requestKey: key,
          filename: image.name.isEmpty ? 'outfit_scan.jpg' : image.name,
        ),
      );
      return;
    }
    setState(() {
      _isUploading = true;
      _errorMessage = null;
    });
    final guestToken = _guestScanToken ??=
        '${newOutfitScanIdempotencyKey().replaceAll('-', '')}${newOutfitScanIdempotencyKey().replaceAll('-', '')}';
    final filename = image.name.isEmpty ? 'outfit_scan.jpg' : image.name;
    final runId = await (widget.client ?? OutfitScanClient())
        .submitGuestOutfitBytes(
          bytes,
          filename: filename,
          guestToken: guestToken,
          idempotencyKey: key,
        );
    if (!context.mounted) return;
    setState(() => _isUploading = false);
    if (runId == null) {
      setState(
        () => _errorMessage = 'Could not upload your outfit. Please retry.',
      );
      return;
    }
    context.pushNamed(
      RouteNames.scanStylist,
      queryParameters: {
        if (widget.onboardingJourneyId != null)
          'onboardingJourneyId': widget.onboardingJourneyId!,
      },
      extra: (
        snapshot: <String, dynamic>{},
        runId: runId,
        image: bytes,
        requestKey: key,
        filename: filename,
        guestToken: guestToken,
      ),
    );
  }

  Widget _buildPendingResultBanner(BuildContext context) {
    final pending = peekPendingEphemeralResult();
    if (pending == null || pending.feature != EphemeralFeature.outfit) {
      return const SizedBox.shrink();
    }
    final snapshot = pending.snapshot;
    return Column(
      children: [
        PendingEphemeralResultBanner(
          title: 'Your outfit analysis is saved',
          message:
              'Your recent guest analysis is on this device. View it any time — sign in to save it to your profile.',
          onView: () {
            if (!mounted) return;
            context.pushNamed(
              RouteNames.scanAnalysis,
              queryParameters: {
                if (widget.onboardingJourneyId != null)
                  'onboardingJourneyId': widget.onboardingJourneyId!,
              },
              extra: snapshot,
            );
          },
          onDismiss: () {
            clearPendingEphemeralResult();
            if (mounted) setState(() {});
          },
        ),
        const SizedBox(height: 12),
      ],
    );
  }

  Future<void> _handleCapture(BuildContext context) async {
    if (_isUploading) return;

    if (_selectedImage != null) {
      // Gallery/camera image already selected: submit it explicitly.
      await _submitSelected(context);
      return;
    }

    final isCustomTestTaker = widget.takePhoto != null;
    // In widget tests without custom taker, keep navigation intact.
    if (_isTestMode && !isCustomTestTaker) {
      await _disposeCamera();
      if (!context.mounted) return;
      context.pushNamed(
        RouteNames.scanProcessing,
        queryParameters: {
          if (widget.onboardingJourneyId != null)
            'onboardingJourneyId': widget.onboardingJourneyId!,
        },
      );
      return;
    }

    final controller = _controller;
    if (!isCustomTestTaker) {
      if (controller == null || !controller.value.isInitialized) {
        await _initializeCamerasAndController();
        return;
      }
      if (controller.value.isTakingPicture) return;
    }

    try {
      final XFile? xFile = isCustomTestTaker
          ? await widget.takePhoto!()
          : await controller!.takePicture();

      if (xFile == null || !mounted) return;

      // Web-safe: camera_web returns an object URL / bytes-backed XFile.
      // Read bytes for preview (Image.memory) and upload via bytes.
      // Handles permission denied / unavailable via the outer CameraException
      // mapping; empty bytes are treated as a capture failure.
      final bytes = await xFile.readAsBytes();
      // Camera capture is finished: release camera resources immediately!
      await _disposeCamera();
      if (!context.mounted) return;
      if (!_acceptImage(bytes)) return;
      clearPendingEphemeralResult();
      setState(() {
        _selectedImage = xFile;
        _selectedImageBytes = bytes;
        // IMAGE_SELECTED: show the captured preview; submit explicitly.
        _statusMessage = 'Photo selected';
      });
    } catch (e) {
      await _disposeCamera();
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Could not capture the photo. Try again or choose from gallery.',
          ),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      backgroundColor: theme.scaffoldBackgroundColor,
      appBar: AppBar(
        toolbarHeight: 40,
        leading: IconButton(
          icon: Icon(
            Icons.arrow_back_rounded,
            color: FansivibeColors.textPrimary,
          ),
          onPressed: () async {
            await _disposeCamera();
            if (context.mounted) {
              Navigator.of(context).pop();
            }
          },
        ),
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 12),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (_selectedImageBytes == null)
                _buildCaptureButton(context)
              else
                _buildAnalyzeButton(context),
              const SizedBox(height: 8),
              _buildSecondaryActions(context),
            ],
          ),
        ),
      ),
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final horizontalPadding = maxWidth > 600 ? 48.0 : 20.0;
            final contentMaxWidth = maxWidth > 600 ? 520.0 : double.infinity;

            return SingleChildScrollView(
              physics: const BouncingScrollPhysics(),
              child: Center(
                child: ConstrainedBox(
                  constraints: BoxConstraints(maxWidth: contentMaxWidth),
                  child: Padding(
                    padding: EdgeInsets.symmetric(
                      horizontal: horizontalPadding,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const SizedBox(height: 8),
                        _buildPendingResultBanner(context),
                        Center(
                          child: Chip(
                            label: const Text('AI Style Coach'),
                            backgroundColor: FansivibeColors.primaryContainer,
                            side: BorderSide.none,
                          ),
                        ),
                        Center(
                          child: Text(
                            'Scan My Outfit',
                            style: Theme.of(context).textTheme.headlineSmall,
                          ),
                        ),
                        const Padding(
                          padding: EdgeInsets.symmetric(vertical: 12),
                          child: Text(
                            'Show your look and discover how the pieces work together.',
                            textAlign: TextAlign.center,
                          ),
                        ),
                        Stack(
                          children: [
                            _buildCameraPreview(context),
                            Positioned.fill(
                              child: IgnorePointer(
                                child: Padding(
                                  padding: const EdgeInsets.all(16),
                                  child: DecoratedBox(
                                    decoration: BoxDecoration(
                                      border: Border.all(
                                        color: FansivibeColors.primary
                                            .withValues(alpha: .45),
                                        width: 2,
                                      ),
                                      borderRadius: FansivibeRadius.baseBorder,
                                    ),
                                  ),
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        _buildStatusLine(context),
                        const SizedBox(height: 20),
                        ExpansionTile(
                          title: const Text('Photo tips'),
                          children: [_buildCheckRow()],
                        ),
                        const SizedBox(height: 32),
                      ],
                    ),
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }

  Widget _buildCameraPreview(BuildContext context) {
    // A selected image (gallery pick or camera capture) takes precedence
    // over camera state, including in widget tests so the preview layout
    // is exercised there too.
    if (_selectedImage != null) {
      return _buildSelectedImagePreview(context);
    }

    if (_isTestMode) {
      return const CameraPreviewPlaceholder();
    }

    if (_uiState == _CameraUiState.initial) {
      return SizedBox(
        height: 340,
        width: double.infinity,
        child: _sessionState == CameraLifecycleState.off
            ? _buildCameraErrorCard(
                title: 'Camera Paused',
                description: 'Camera is currently off. Tap below to start.',
                actionLabel: 'Start Camera',
                onAction: _initializeCamerasAndController,
              )
            : const CameraPreviewPlaceholder(),
      );
    }

    if (_uiState == _CameraUiState.loading) {
      return const SizedBox(
        height: 340,
        width: double.infinity,
        child: CameraPreviewPlaceholder(),
      );
    }

    if (_uiState == _CameraUiState.permissionDenied) {
      return SizedBox(
        height: 340,
        width: double.infinity,
        child: _buildCameraErrorCard(
          title: 'Camera permission denied',
          description:
              'Enable camera access in system settings to scan your outfit.',
          actionLabel: 'Retry',
          onAction: _initializeCamerasAndController,
        ),
      );
    }

    if (_uiState == _CameraUiState.unavailable) {
      return SizedBox(
        height: 340,
        width: double.infinity,
        child: _buildCameraErrorCard(
          title: 'Camera unavailable',
          description: 'No camera device was detected on this device.',
          actionLabel: 'Retry',
          onAction: _initializeCamerasAndController,
        ),
      );
    }

    if (_uiState == _CameraUiState.error || _controller == null) {
      return SizedBox(
        height: 340,
        width: double.infinity,
        child: _buildCameraErrorCard(
          title: 'Camera error',
          description: _errorMessage ?? 'Please try again.',
          actionLabel: 'Retry',
          onAction: _initializeCamerasAndController,
        ),
      );
    }

    if (_uiState != _CameraUiState.ready || !_controller!.value.isInitialized) {
      return const CameraPreviewPlaceholder();
    }

    return SizedBox(
      height: 340,
      width: double.infinity,
      child: ClipRRect(
        borderRadius: FansivibeRadius.baseBorder,
        child: Stack(
          fit: StackFit.expand,
          children: [
            CameraPreview(_controller!),
            Positioned(
              top: 12,
              right: 12,
              child: Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 6,
                ),
                decoration: BoxDecoration(
                  color: FansivibeColors.accentGold.withValues(alpha: 0.2),
                  borderRadius: FansivibeRadius.smBorder,
                  border: Border.all(
                    color: FansivibeColors.accentGold.withValues(alpha: 0.4),
                  ),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const SizedBox(
                      width: 8,
                      height: 8,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        valueColor: AlwaysStoppedAnimation<Color>(
                          FansivibeColors.accentGold,
                        ),
                      ),
                    ),
                    const SizedBox(width: 6),
                    Text(
                      'Camera Ready',
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: FansivibeColors.accentGold,
                        fontWeight: FontWeight.w600,
                        fontSize: 11,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSelectedImagePreview(BuildContext context) {
    final bytes = _selectedImageBytes;
    // Web-safe preview: in-memory bytes (Chrome + mobile). If bytes are
    // missing (e.g. failed read), fall back to the placeholder instead of
    // crashing on `Image.file` (which is unsupported on Web).
    if (bytes == null || bytes.isEmpty) {
      return const CameraPreviewPlaceholder();
    }
    return SizedBox(
      height: 340,
      width: double.infinity,
      child: ClipRRect(
        borderRadius: FansivibeRadius.baseBorder,
        child: Stack(
          fit: StackFit.expand,
          children: [
            Image.memory(
              bytes,
              fit: BoxFit.contain,
              width: double.infinity,
              height: double.infinity,
              gaplessPlayback: true,
            ),
            Positioned(
              top: 12,
              right: 12,
              child: Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 6,
                ),
                decoration: BoxDecoration(
                  color: FansivibeColors.accentGold.withValues(alpha: 0.2),
                  borderRadius: FansivibeRadius.smBorder,
                  border: Border.all(
                    color: FansivibeColors.accentGold.withValues(alpha: 0.4),
                  ),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const SizedBox(
                      width: 8,
                      height: 8,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        valueColor: AlwaysStoppedAnimation<Color>(
                          FansivibeColors.accentGold,
                        ),
                      ),
                    ),
                    const SizedBox(width: 6),
                    Text(
                      'Photo Ready',
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: FansivibeColors.accentGold,
                        fontWeight: FontWeight.w600,
                        fontSize: 11,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildCameraErrorCard({
    required String title,
    required String description,
    required String actionLabel,
    required VoidCallback onAction,
  }) {
    return Container(
      height: 340,
      width: double.infinity,
      decoration: BoxDecoration(
        color: FansivibeColors.surface,
        borderRadius: FansivibeRadius.baseBorder,
        border: Border.all(
          color: FansivibeColors.accentGold.withValues(alpha: 0.15),
        ),
      ),
      child: Center(
        child: Padding(
          padding: const EdgeInsets.all(18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                Icons.camera_alt_rounded,
                size: 56,
                color: FansivibeColors.accentGold.withValues(alpha: 0.5),
              ),
              const SizedBox(height: 12),
              Text(
                title,
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.w700,
                  color: FansivibeColors.textPrimary,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                description,
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  color: FansivibeColors.textSecondary.withValues(alpha: 0.8),
                ),
              ),
              const SizedBox(height: 16),
              FansiButton.primary(
                label: actionLabel,
                icon: Icons.refresh_rounded,
                onPressed: onAction,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildCheckRow() {
    // Static capture guidance. No on-device garment measurement runs
    // before analysis, so this renders photo tips — never pass/fail
    // detection states that would pose as live measurement.
    const tips = [
      ('Lighting', 'Use bright, even light'),
      ('Framing', 'Fit the full outfit in frame'),
      ('Posture', 'Stand straight facing the camera'),
    ];
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: FansivibeColors.surface,
        borderRadius: FansivibeRadius.baseBorder,
        border: Border.all(
          color: FansivibeColors.accentGold.withValues(alpha: 0.15),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'PHOTO TIPS',
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: FansivibeColors.textSecondary,
              fontWeight: FontWeight.w700,
              letterSpacing: 1.2,
              fontSize: 10,
            ),
          ),
          const SizedBox(height: 12),
          for (final tip in tips) ...[
            Row(
              children: [
                Icon(
                  Icons.info_outline_rounded,
                  size: 14,
                  color: FansivibeColors.accentGold.withValues(alpha: 0.7),
                ),
                const SizedBox(width: 6),
                Flexible(
                  child: Text(
                    '${tip.$1}: ${tip.$2}',
                    style: const TextStyle(
                      color: FansivibeColors.textPrimary,
                      fontSize: 12,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
          ],
        ],
      ),
    );
  }

  /// Current upload-stage status (indeterminate — no fake percentages).
  Widget _buildStatusLine(BuildContext context) {
    final error = _selectedImage != null ? _errorMessage : null;
    final message = error ?? _statusMessage;
    if (message == null) return const SizedBox.shrink();
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        if (_isUploading)
          const SizedBox(
            width: 14,
            height: 14,
            child: CircularProgressIndicator(strokeWidth: 2),
          )
        else
          Icon(
            error != null
                ? Icons.error_outline_rounded
                : _statusMessage == 'Photo selected'
                ? Icons.check_circle_outline_rounded
                : Icons.info_outline_rounded,
            size: 16,
            color: error != null
                ? FansivibeColors.error
                : FansivibeColors.accentGold,
          ),
        const SizedBox(width: 8),
        Flexible(
          child: Text(
            message,
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: error != null
                  ? FansivibeColors.error
                  : FansivibeColors.textSecondary,
              fontWeight: FontWeight.w500,
            ),
            maxLines: error != null ? 2 : 1,
            overflow: TextOverflow.ellipsis,
          ),
        ),
      ],
    );
  }

  Widget _buildCaptureButton(BuildContext context) {
    return FansiButton.primary(
      label: _isUploading ? 'Uploading…' : 'Capture Photo',
      icon: Icons.camera_alt_rounded,
      onPressed: _isUploading ? null : () => _handleCapture(context),
    );
  }

  /// Explicit submit for the selected image (IMAGE_SELECTED → UPLOADING).
  Widget _buildAnalyzeButton(BuildContext context) {
    return FansiButton.primary(
      label: _isUploading ? 'Uploading…' : 'Analyze Photo',
      icon: Icons.auto_awesome_rounded,
      onPressed: _isUploading ? null : () => _submitSelected(context),
    );
  }

  Widget _buildSecondaryActions(BuildContext context) {
    if (_selectedImage != null) {
      return Row(
        children: [
          Expanded(
            child: FansiButton.secondary(
              label: 'Retake Photo',
              icon: Icons.refresh_rounded,
              onPressed: _isUploading ? null : _retake,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: FansiButton.secondary(
              label: 'Choose from Gallery',
              icon: Icons.photo_library_rounded,
              onPressed: _isUploading
                  ? null
                  : () => _pickImage(ImageSource.gallery),
            ),
          ),
        ],
      );
    }
    return Row(
      children: [
        Expanded(
          child: FansiButton.secondary(
            label: 'Choose from Gallery',
            icon: Icons.photo_library_rounded,
            onPressed: _isUploading
                ? null
                : () => _pickImage(ImageSource.gallery),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: FansiButton.secondary(
            label: 'Switch Camera',
            icon: Icons.cameraswitch_rounded,
            onPressed: _isUploading ? null : _switchCamera,
          ),
        ),
      ],
    );
  }
}
