import 'dart:async';
import 'dart:typed_data';

import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';

import 'package:fansivibe/features/hairstyle/domain/hairstyle_advisor_models.dart';
import 'package:fansivibe/shared/camera/camera_lifecycle_coordinator.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

/// Abstraction over `package:camera` so widget tests can exercise camera
/// initialization, front/back switching, capture, errors, and disposal
/// deterministically while production uses the live device camera.
abstract class HairstyleCameraBackend {
  Future<List<CameraDescription>> listCameras();

  HairstyleCameraControllerHandle createController(
    CameraDescription description,
  );
}

abstract class HairstyleCameraControllerHandle {
  bool get isInitialized;
  double get aspectRatio;
  Future<void> initialize();
  Future<XFile> takePicture();
  Future<void> dispose();
  Widget buildPreview(BuildContext context);
}

class DefaultHairstyleCameraBackend implements HairstyleCameraBackend {
  const DefaultHairstyleCameraBackend();

  @override
  Future<List<CameraDescription>> listCameras() => availableCameras();

  @override
  HairstyleCameraControllerHandle createController(
    CameraDescription description,
  ) {
    return _CameraControllerHandleImpl(
      CameraController(
        description,
        ResolutionPreset.medium,
        enableAudio: false,
        imageFormatGroup: ImageFormatGroup.jpeg,
      ),
    );
  }
}

class _CameraControllerHandleImpl implements HairstyleCameraControllerHandle {
  _CameraControllerHandleImpl(this._controller);

  final CameraController _controller;

  @override
  bool get isInitialized => _controller.value.isInitialized;

  @override
  double get aspectRatio => _controller.value.aspectRatio;

  @override
  Future<void> initialize() => _controller.initialize();

  @override
  Future<XFile> takePicture() => _controller.takePicture();

  @override
  Future<void> dispose() => _controller.dispose();

  @override
  Widget buildPreview(BuildContext context) => CameraPreview(_controller);
}

enum _CaptureUiPhase {
  initializing,
  livePreview,
  capturedPreview,
  permissionDenied,
  unavailable,
  error,
}

/// Dedicated live-camera capture screen for Screen 3 (`HairstylePhotosScreen`).
///
/// Supports explicit Front / Back camera selection, live preview, capture,
/// captured photo preview, Retake, and Confirm & Attach, while guaranteeing
/// camera disposal on exit and app lifecycle transitions.
class HairstyleCameraScreen extends StatefulWidget {
  const HairstyleCameraScreen({
    super.key,
    required this.angle,
    this.cameraBackend = const DefaultHairstyleCameraBackend(),
  });

  final HairPhotoAngle angle;
  final HairstyleCameraBackend cameraBackend;

  @override
  State<HairstyleCameraScreen> createState() => _HairstyleCameraScreenState();
}

class _HairstyleCameraScreenState extends State<HairstyleCameraScreen>
    with WidgetsBindingObserver {
  HairstyleCameraControllerHandle? _controller;
  List<CameraDescription> _cameras = const [];
  CameraLensDirection _preferredDirection = CameraLensDirection.front;
  int _selectedCameraIndex = -1;
  _CaptureUiPhase _phase = _CaptureUiPhase.initializing;
  String? _errorMessage;
  bool _isDisposed = false;
  bool _isInitializing = false;
  bool _isCapturing = false;
  bool _isConfirming = false;

  Uint8List? _capturedBytes;
  String? _capturedFilename;

  @override
  void initState() {
    super.initState();
    _preferredDirection = widget.angle == HairPhotoAngle.front
        ? CameraLensDirection.front
        : CameraLensDirection.back;
    WidgetsBinding.instance.addObserver(this);
    CameraLifecycleCoordinator.register(_disposeCamera);
    SchedulerBinding.instance.addPostFrameCallback((_) {
      if (mounted && !_isDisposed) {
        _initCamera();
      }
    });
  }

  @override
  void dispose() {
    _isDisposed = true;
    CameraLifecycleCoordinator.unregister(_disposeCamera);
    WidgetsBinding.instance.removeObserver(this);
    unawaited(_disposeCamera());
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.inactive ||
        state == AppLifecycleState.paused ||
        state == AppLifecycleState.hidden ||
        state == AppLifecycleState.detached) {
      unawaited(_disposeCamera());
    }
  }

  bool get _hasFrontCamera =>
      _cameras.any((c) => c.lensDirection == CameraLensDirection.front);

  bool get _hasBackCamera =>
      _cameras.any((c) => c.lensDirection == CameraLensDirection.back);

  CameraLensDirection? get _activeDirection {
    if (_selectedCameraIndex >= 0 && _selectedCameraIndex < _cameras.length) {
      return _cameras[_selectedCameraIndex].lensDirection;
    }
    return null;
  }

  Future<void> _disposeCamera() async {
    final controller = _controller;
    _controller = null;
    if (controller != null) {
      try {
        await controller.dispose();
      } catch (_) {}
    }
  }

  int _resolveCameraIndex(
    List<CameraDescription> cameras,
    CameraLensDirection preferred,
  ) {
    final preferredIdx = cameras.indexWhere(
      (c) => c.lensDirection == preferred,
    );
    if (preferredIdx >= 0) return preferredIdx;
    return 0;
  }

  Future<void> _initCamera({CameraLensDirection? directionOverride}) async {
    if (_isDisposed || !mounted || _isInitializing) return;
    _isInitializing = true;
    if (directionOverride != null) {
      _preferredDirection = directionOverride;
    }

    setState(() {
      _phase = _CaptureUiPhase.initializing;
      _errorMessage = null;
    });

    try {
      await _disposeCamera();
      final cameras = await widget.cameraBackend.listCameras();
      if (_isDisposed || !mounted) return;

      if (cameras.isEmpty) {
        setState(() {
          _cameras = const [];
          _selectedCameraIndex = -1;
          _phase = _CaptureUiPhase.unavailable;
          _errorMessage = 'No camera is available on this device.';
        });
        return;
      }

      _cameras = cameras;
      _selectedCameraIndex = _resolveCameraIndex(cameras, _preferredDirection);
      final selectedCamera = cameras[_selectedCameraIndex];
      _preferredDirection = selectedCamera.lensDirection;

      final controller = widget.cameraBackend.createController(selectedCamera);
      await controller.initialize();
      if (_isDisposed || !mounted) {
        try {
          await controller.dispose();
        } catch (_) {}
        return;
      }

      _controller = controller;
      setState(() {
        _phase = _CaptureUiPhase.livePreview;
        _errorMessage = null;
      });
    } on CameraException catch (e) {
      if (_isDisposed || !mounted) return;
      final code = e.code.toLowerCase();
      if (code.contains('denied') ||
          code.contains('accessdenied') ||
          code.contains('permission')) {
        setState(() {
          _phase = _CaptureUiPhase.permissionDenied;
          _errorMessage =
              'Camera permission was denied. Enable camera access in settings or choose a photo from your gallery.';
        });
      } else {
        setState(() {
          _phase = _CaptureUiPhase.error;
          _errorMessage = e.description?.isNotEmpty == true
              ? e.description!
              : 'Camera is unavailable or already in use (${e.code}).';
        });
      }
    } catch (e) {
      if (_isDisposed || !mounted) return;
      setState(() {
        _phase = _CaptureUiPhase.error;
        _errorMessage = 'Unable to start camera: $e';
      });
    } finally {
      _isInitializing = false;
    }
  }

  Future<void> _selectCameraDirection(CameraLensDirection direction) async {
    if (_isInitializing || _isCapturing || _isConfirming) return;
    if (direction == CameraLensDirection.front && !_hasFrontCamera) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('No front camera is available on this device.'),
          behavior: SnackBarBehavior.floating,
        ),
      );
      return;
    }
    if (direction == CameraLensDirection.back && !_hasBackCamera) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('No back camera is available on this device.'),
          behavior: SnackBarBehavior.floating,
        ),
      );
      return;
    }
    if (_activeDirection == direction &&
        _phase == _CaptureUiPhase.livePreview) {
      return;
    }
    await _initCamera(directionOverride: direction);
  }

  Future<void> _capturePhoto() async {
    final controller = _controller;
    if (_isCapturing ||
        _isInitializing ||
        controller == null ||
        !controller.isInitialized) {
      return;
    }
    setState(() {
      _isCapturing = true;
      _errorMessage = null;
    });
    try {
      final file = await controller.takePicture();
      final bytes = await file.readAsBytes();
      if (_isDisposed || !mounted) return;
      if (bytes.isEmpty) {
        setState(() {
          _isCapturing = false;
          _errorMessage = 'Captured photo was empty. Please try again.';
        });
        return;
      }
      setState(() {
        _isCapturing = false;
        _capturedBytes = bytes;
        _capturedFilename = file.name.isNotEmpty
            ? file.name
            : '${widget.angle.name}_${DateTime.now().millisecondsSinceEpoch}.jpg';
        _phase = _CaptureUiPhase.capturedPreview;
      });
    } catch (e) {
      if (_isDisposed || !mounted) return;
      setState(() {
        _isCapturing = false;
        _errorMessage = 'Could not capture photo. Please try again.';
      });
    }
  }

  Future<void> _retake() async {
    if (_isConfirming) return;
    setState(() {
      _capturedBytes = null;
      _capturedFilename = null;
      _errorMessage = null;
    });
    final controller = _controller;
    if (controller != null && controller.isInitialized) {
      setState(() => _phase = _CaptureUiPhase.livePreview);
    } else {
      await _initCamera();
    }
  }

  Future<void> _confirmAndAttach() async {
    final bytes = _capturedBytes;
    final filename = _capturedFilename;
    if (bytes == null || filename == null || _isConfirming) return;

    setState(() => _isConfirming = true);
    await _disposeCamera();
    if (!mounted) return;

    Navigator.of(context).pop(
      HairPhotoAttachment(
        angle: widget.angle,
        bytes: bytes,
        filename: filename,
        attachedAt: DateTime.now(),
      ),
    );
  }

  Future<void> _closeScreen() async {
    await _disposeCamera();
    if (!mounted) return;
    Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final onSurface = theme.colorScheme.onSurface;
    final secondary = theme.colorScheme.onSurfaceVariant;
    final primary = theme.colorScheme.primary;

    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) {
          unawaited(_closeScreen());
        }
      },
      child: Scaffold(
        backgroundColor: theme.scaffoldBackgroundColor,
        appBar: AppBar(
          backgroundColor: theme.scaffoldBackgroundColor,
          surfaceTintColor: Colors.transparent,
          elevation: 0,
          leading: IconButton(
            key: const Key('camera_close_button'),
            icon: Icon(Icons.close_rounded, color: onSurface),
            tooltip: 'Close camera',
            onPressed: _closeScreen,
          ),
          title: Text(
            '${widget.angle.label.toUpperCase()} CAMERA',
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: FansivibeTypography.labelMediumWithFamily.copyWith(
              letterSpacing: 1.4,
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: isLight ? FansivibeColors.primary : onSurface,
            ),
          ),
          centerTitle: true,
        ),
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (_phase == _CaptureUiPhase.livePreview ||
                    _phase == _CaptureUiPhase.initializing)
                  _buildCameraSelectorBar(context),
                const SizedBox(height: 12),
                if (_errorMessage != null &&
                    _phase == _CaptureUiPhase.livePreview) ...[
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: FansivibeColors.error.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(FansivibeRadius.smd),
                    ),
                    child: Text(
                      _errorMessage!,
                      style: FansivibeTypography.bodyMedium.copyWith(
                        color: FansivibeColors.error,
                      ),
                    ),
                  ),
                  const SizedBox(height: 10),
                ],
                Expanded(child: _buildStage(context, primary, secondary)),
                const SizedBox(height: 16),
                _buildBottomControls(context),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildCameraSelectorBar(BuildContext context) {
    final theme = Theme.of(context);
    final isLight = theme.brightness == Brightness.light;
    final primary = theme.colorScheme.primary;
    final onSurface = theme.colorScheme.onSurface;
    final active = _activeDirection ?? _preferredDirection;

    return Row(
      children: [
        Expanded(
          child: ChoiceChip(
            key: const Key('camera_select_front'),
            label: Text(
              _cameras.isNotEmpty && !_hasFrontCamera
                  ? 'Front (Unavailable)'
                  : 'Front Camera',
              overflow: TextOverflow.ellipsis,
            ),
            selected: active == CameraLensDirection.front && _hasFrontCamera,
            selectedColor: isLight
                ? FansivibeColors.primaryContainer
                : primary.withValues(alpha: 0.22),
            avatar: Icon(
              Icons.camera_front_rounded,
              size: 18,
              color: onSurface,
            ),
            onSelected: _isInitializing || _isCapturing
                ? null
                : (_) => _selectCameraDirection(CameraLensDirection.front),
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: ChoiceChip(
            key: const Key('camera_select_back'),
            label: Text(
              _cameras.isNotEmpty && !_hasBackCamera
                  ? 'Back (Unavailable)'
                  : 'Back Camera',
              overflow: TextOverflow.ellipsis,
            ),
            selected: active == CameraLensDirection.back && _hasBackCamera,
            selectedColor: isLight
                ? FansivibeColors.primaryContainer
                : primary.withValues(alpha: 0.22),
            avatar: Icon(Icons.camera_rear_rounded, size: 18, color: onSurface),
            onSelected: _isInitializing || _isCapturing
                ? null
                : (_) => _selectCameraDirection(CameraLensDirection.back),
          ),
        ),
      ],
    );
  }

  Widget _buildStage(BuildContext context, Color primary, Color secondary) {
    final theme = Theme.of(context);
    final onSurface = theme.colorScheme.onSurface;
    final surface = theme.colorScheme.surfaceContainerLow;

    switch (_phase) {
      case _CaptureUiPhase.initializing:
        return Container(
          decoration: BoxDecoration(
            color: surface,
            borderRadius: BorderRadius.circular(FansivibeRadius.base),
          ),
          child: const Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                CircularProgressIndicator(),
                SizedBox(height: 12),
                Text('Starting camera...'),
              ],
            ),
          ),
        );

      case _CaptureUiPhase.livePreview:
        final controller = _controller;
        if (controller == null || !controller.isInitialized) {
          return Container(
            decoration: BoxDecoration(
              color: surface,
              borderRadius: BorderRadius.circular(FansivibeRadius.base),
            ),
            child: const Center(child: CircularProgressIndicator()),
          );
        }
        return ClipRRect(
          borderRadius: BorderRadius.circular(FansivibeRadius.base),
          child: Stack(
            fit: StackFit.expand,
            children: [
              ColoredBox(
                color: Colors.black,
                child: Center(
                  child: AspectRatio(
                    aspectRatio: controller.aspectRatio > 0
                        ? controller.aspectRatio
                        : 3 / 4,
                    child: controller.buildPreview(context),
                  ),
                ),
              ),
              Positioned(
                top: 12,
                left: 12,
                right: 12,
                child: Center(
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 6,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.black.withValues(alpha: 0.55),
                      borderRadius: BorderRadius.circular(FansivibeRadius.full),
                    ),
                    child: Text(
                      'Align your ${widget.angle.label.toLowerCase()} in frame',
                      style: FansivibeTypography.labelSmall.copyWith(
                        color: Colors.white,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
        );

      case _CaptureUiPhase.capturedPreview:
        final bytes = _capturedBytes;
        return ClipRRect(
          borderRadius: BorderRadius.circular(FansivibeRadius.base),
          child: Container(
            color: Colors.black,
            child: bytes == null
                ? const Center(child: Icon(Icons.broken_image_outlined))
                : Image.memory(
                    bytes,
                    key: const Key('camera_captured_preview_image'),
                    fit: BoxFit.contain,
                    errorBuilder: (context, _, __) => Center(
                      child: Text(
                        'Photo captured (${_capturedFilename ?? 'image'})',
                        style: FansivibeTypography.bodyMedium.copyWith(
                          color: Colors.white,
                        ),
                      ),
                    ),
                  ),
          ),
        );

      case _CaptureUiPhase.permissionDenied:
      case _CaptureUiPhase.unavailable:
      case _CaptureUiPhase.error:
        return Container(
          padding: const EdgeInsets.all(24),
          decoration: BoxDecoration(
            color: surface,
            borderRadius: BorderRadius.circular(FansivibeRadius.base),
            border: Border.all(
              color: theme.colorScheme.outlineVariant.withValues(alpha: 0.65),
            ),
          ),
          child: Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(
                  _phase == _CaptureUiPhase.permissionDenied
                      ? Icons.no_photography_outlined
                      : Icons.videocam_off_outlined,
                  size: 40,
                  color: FansivibeColors.error,
                ),
                const SizedBox(height: 14),
                Text(
                  _phase == _CaptureUiPhase.permissionDenied
                      ? 'Camera Permission Required'
                      : (_phase == _CaptureUiPhase.unavailable
                            ? 'Camera Unavailable'
                            : 'Camera Error'),
                  textAlign: TextAlign.center,
                  style: FansivibeTypography.titleLargeWithFamily.copyWith(
                    color: onSurface,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  _errorMessage ?? 'Unable to access the camera.',
                  textAlign: TextAlign.center,
                  style: FansivibeTypography.bodyMedium.copyWith(
                    color: secondary,
                  ),
                ),
              ],
            ),
          ),
        );
    }
  }

  Widget _buildBottomControls(BuildContext context) {
    switch (_phase) {
      case _CaptureUiPhase.initializing:
        return FansiButton.secondary(label: 'Cancel', onPressed: _closeScreen);

      case _CaptureUiPhase.livePreview:
        return FansiButton.primary(
          key: const Key('camera_capture_button'),
          label: _isCapturing ? 'Capturing...' : 'Capture Photo',
          icon: Icons.camera_alt_rounded,
          onPressed: _isCapturing ? null : _capturePhoto,
        );

      case _CaptureUiPhase.capturedPreview:
        return Row(
          children: [
            Expanded(
              child: FansiButton.secondary(
                key: const Key('camera_retake_button'),
                label: 'Retake',
                icon: Icons.refresh_rounded,
                onPressed: _isConfirming ? null : _retake,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: FansiButton.primary(
                key: const Key('camera_confirm_button'),
                label: _isConfirming ? 'Attaching...' : 'Confirm Photo',
                icon: Icons.check_rounded,
                onPressed: _isConfirming ? null : _confirmAndAttach,
              ),
            ),
          ],
        );

      case _CaptureUiPhase.permissionDenied:
      case _CaptureUiPhase.unavailable:
      case _CaptureUiPhase.error:
        return Row(
          children: [
            Expanded(
              child: FansiButton.secondary(
                key: const Key('camera_back_button'),
                label: 'Back',
                onPressed: _closeScreen,
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: FansiButton.primary(
                key: const Key('camera_retry_button'),
                label: 'Try Again',
                icon: Icons.refresh_rounded,
                onPressed: () => _initCamera(),
              ),
            ),
          ],
        );
    }
  }
}
