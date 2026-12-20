import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';

import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/profile/data/saved_looks_client.dart';
import 'package:fansivibe/features/try_on/data/try_on_device_saver.dart';
import 'package:fansivibe/features/try_on/data/try_on_models.dart';
import 'package:fansivibe/features/try_on/data/try_on_repository.dart';
import 'package:fansivibe/features/try_on/presentation/widgets/try_on_step_choose_look.dart';
import 'package:fansivibe/features/try_on/presentation/widgets/try_on_step_preview.dart';
import 'package:fansivibe/features/try_on/presentation/widgets/try_on_step_start_photo.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart'
    show WardrobeItemData;
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_service.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/pending_auth_intent.dart';

/// Complete 3-Screen Virtual Try-On Experience:
/// 1. Start Try-On / Upload Photo (`TryOnStepStartPhoto`)
/// 2. Choose a Look (`TryOnStepChooseLook`)
/// 3. Try-On Preview (`TryOnStepPreview`)
class TryOnScreen extends StatefulWidget {
  const TryOnScreen({
    required this.outfitSource,
    required this.garmentIds,
    required this.title,
    this.initialJobId,
    this.tryOnRepository,
    this.wardrobeRepository,
    this.pickImage,
    this.saveResultImage,
    this.saveLookCallback,
    this.capabilities,
    this.strictImageValidation,
    this.pollInterval = defaultPollInterval,
    this.maxPollDuration = defaultMaxPollDuration,
    this.now,
    this.aestheticGuidanceServiceFactory,
    super.key,
  });

  static const Duration defaultPollInterval = Duration(seconds: 1);
  static const Duration defaultMaxPollDuration = Duration(seconds: 135);

  final String outfitSource;
  final List<String> garmentIds;
  final String title;

  /// Optional job ID to recover/revisit immediately.
  final String? initialJobId;

  /// Backend try-on repository seam. Defaults to live implementation.
  final TryOnRepository? tryOnRepository;

  /// Wardrobe repository seam for fetching user garments.
  final WardrobeRepository? wardrobeRepository;

  /// Photo picker seam (gallery/camera). Defaults to [ImagePicker].
  final Future<XFile?> Function(ImageSource source)? pickImage;

  /// Optional device image saver seam for tests.
  final Future<TryOnSaveOutcome> Function(Uint8List bytes, String jobId)?
  saveResultImage;

  /// Optional saved-look persistence seam for tests.
  final Future<bool> Function({
    required String title,
    required String sourceContext,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  })?
  saveLookCallback;

  /// Optional capabilities override for deterministic testing.
  final TryOnCapabilities? capabilities;

  /// When true, enforces magic-byte MIME, size, and dimension validation on
  /// picked person photos. Defaults to `true` in production (`pickImage == null`)
  /// and `false` when a legacy test injects `pickImage` without opting in.
  final bool? strictImageValidation;

  /// Interval between status polls.
  final Duration pollInterval;

  /// Maximum client polling window aligned with backend 120s timeout + headroom.
  final Duration maxPollDuration;

  /// Clock seam for deterministic elapsed-time testing.
  final DateTime Function()? now;

  /// Optional K12 aesthetic-guidance service factory. Production supplies none.
  final AestheticGuidanceService Function()? aestheticGuidanceServiceFactory;

  @override
  State<TryOnScreen> createState() => _TryOnScreenState();
}

enum _TryOnStep { startPhoto, chooseLook, preview }

class _TryOnScreenState extends State<TryOnScreen> with WidgetsBindingObserver {
  static const int _maxConsecutivePollFailures = 5;

  late final TryOnRepository _repository;
  late final WardrobeRepository _wardrobeRepo;

  TryOnCapabilities _capabilities = TryOnCapabilities.fallback;
  AestheticGuidanceService? _aestheticGuidanceService;

  _TryOnStep _step = _TryOnStep.startPhoto;
  TryOnGarmentCategory _activeCategory = TryOnGarmentCategory.all;
  TryOnGarmentSource _activeSource = TryOnGarmentSource.wardrobe;

  bool _consent = false;
  bool _isProcessingPhoto = false;
  Uint8List? _personBytes;
  String _personFilename = 'tryon_person.jpg';
  String? _personMimeType;
  (int, int)? _personDimensions;
  String? _imageError;

  List<WardrobeItemData> _wardrobeItems = [];
  final List<String> _selectedGarmentIds = [];
  final Map<String, WardrobeItemData> _selectedGarmentMap = {};
  bool _isLoadingWardrobe = false;
  bool _wardrobeLoaded = false;
  String? _wardrobeLoadError;
  String? _garmentSelectionWarning;
  int _wardrobeLoadGeneration = 0;
  String? _lastAuthToken;
  bool _lastIsGuest = false;

  TryOnPreviewPhase _phase = TryOnPreviewPhase.idle;
  TryOnFailure? _failure;
  String? _failureDetail;
  int _pollCount = 0;
  int _consecutivePollFailures = 0;
  String? _activeJobId;
  String? _pendingIdempotencyKey;
  TryOnJobState? _lastJobState;
  int? _backendProgress;
  bool _isMock = true;
  Uint8List? _resultBytes;
  String? _imageFetchError;
  bool _isSavingToDevice = false;
  bool _isSavingLook = false;
  bool _lookSaved = false;
  bool _isSubmittingGuard = false;
  bool _recoveredJobBanner = false;

  DateTime? _pollingStartedAt;
  bool _isAppBackgrounded = false;
  bool _pollInFlight = false;
  int _pollSessionToken = 0;

  bool get _strictValidation =>
      widget.strictImageValidation ?? (widget.pickImage == null);

  bool get _isWardrobeFlow => widget.outfitSource == TryOnOutfitSource.wardrobe;

  Duration get _effectivePollInterval {
    if (widget.pollInterval != TryOnScreen.defaultPollInterval) {
      return widget.pollInterval;
    }
    return _capabilities.pollInterval;
  }

  Duration get _effectiveMaxPollDuration {
    if (widget.maxPollDuration != TryOnScreen.defaultMaxPollDuration) {
      return widget.maxPollDuration;
    }
    return _capabilities.maxPollDuration;
  }

  DateTime _currentTime() => (widget.now ?? DateTime.now)();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _repository = widget.tryOnRepository ?? TryOnRepositoryImpl();
    _wardrobeRepo = widget.wardrobeRepository ?? WardrobeRepositoryImpl();
    _aestheticGuidanceService = widget.aestheticGuidanceServiceFactory?.call();
    _lastAuthToken = AuthSession.token;
    _lastIsGuest = isGuestUser;
    AuthSession.authVersion.addListener(_onAuthSessionChanged);
    if (widget.capabilities != null) {
      _capabilities = widget.capabilities!;
      _isMock = _capabilities.isMock;
    }

    for (final id in widget.garmentIds) {
      if (id.isNotEmpty && !_selectedGarmentIds.contains(id)) {
        if (_selectedGarmentIds.length < _capabilities.maxGarments) {
          _selectedGarmentIds.add(id);
        }
      }
    }

    unawaited(_initializeScreenData());
  }

  Future<void> _initializeScreenData() async {
    await Future.wait([_loadCapabilities(), _loadWardrobeItems()]);
    if (!mounted) return;
    await _attemptJobRecovery();
  }

  Future<void> _loadCapabilities() async {
    if (widget.capabilities != null) return;
    final caps = await _repository.getCapabilities();
    if (!mounted || caps == null) return;
    setState(() {
      _capabilities = caps;
      if (_activeJobId == null) {
        _isMock = caps.isMock;
      }
      if (_selectedGarmentIds.length > caps.maxGarments) {
        _selectedGarmentIds.removeRange(
          caps.maxGarments,
          _selectedGarmentIds.length,
        );
        _syncSelectedMap();
        _garmentSelectionWarning =
            'Only ${caps.maxGarments} garment(s) can be selected at a time.';
      }
    });
  }

  @override
  void dispose() {
    _pollSessionToken++;
    _wardrobeLoadGeneration++;
    AuthSession.authVersion.removeListener(_onAuthSessionChanged);
    WidgetsBinding.instance.removeObserver(this);
    _aestheticGuidanceService?.dispose();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused ||
        state == AppLifecycleState.hidden ||
        state == AppLifecycleState.detached) {
      _isAppBackgrounded = true;
      return;
    }
    if (state == AppLifecycleState.resumed) {
      _isAppBackgrounded = false;
      final jobId = _activeJobId;
      if (jobId != null && _phase == TryOnPreviewPhase.polling) {
        unawaited(_pollOnce(jobId, _pollSessionToken));
      }
    }
  }

  void _syncSelectedMap() {
    _selectedGarmentMap.clear();
    for (final id in _selectedGarmentIds) {
      final match = _wardrobeItems.where((i) => i.id == id);
      if (match.isNotEmpty) {
        _selectedGarmentMap[id] = match.first;
      }
    }
  }

  void _onAuthSessionChanged() {
    if (!mounted) return;
    final nowToken = AuthSession.token;
    final nowGuest = isGuestUser;
    if (nowToken == _lastAuthToken && nowGuest == _lastIsGuest) return;
    _lastAuthToken = nowToken;
    _lastIsGuest = nowGuest;
    _wardrobeLoadGeneration++;
    setState(() {
      _wardrobeItems = [];
      _selectedGarmentIds.clear();
      _selectedGarmentMap.clear();
      _wardrobeLoaded = false;
      _wardrobeLoadError = null;
      _isLoadingWardrobe = false;
      _garmentSelectionWarning = null;
    });
    if (!nowGuest) {
      unawaited(_loadWardrobeItems());
      unawaited(_attemptJobRecovery());
    }
  }

  Future<void> _loadWardrobeItems() async {
    if (!mounted) return;
    if (isGuestUser) {
      _wardrobeLoadGeneration++;
      setState(() {
        _isLoadingWardrobe = false;
        _wardrobeLoaded = false;
        _wardrobeLoadError = null;
        _wardrobeItems = [];
        _selectedGarmentIds.clear();
        _selectedGarmentMap.clear();
      });
      return;
    }
    final generation = ++_wardrobeLoadGeneration;
    setState(() {
      _isLoadingWardrobe = true;
      _wardrobeLoadError = null;
    });
    try {
      const pageSize = 100;
      const maxPages = 100;
      final allItems = <WardrobeItemData>[];
      final seenIds = <String>{};

      for (var page = 1; page <= maxPages; page++) {
        final pageItems = await _wardrobeRepo.listItems(
          page: page,
          pageSize: pageSize,
        );
        if (!mounted || generation != _wardrobeLoadGeneration) return;

        var addedThisPage = 0;
        for (final item in pageItems) {
          if (seenIds.add(item.id)) {
            allItems.add(item);
            addedThisPage++;
          }
        }

        if (pageItems.isEmpty ||
            pageItems.length < pageSize ||
            (page > 1 && addedThisPage == 0)) {
          break;
        }
      }

      if (!mounted || generation != _wardrobeLoadGeneration) return;
      setState(() {
        _wardrobeItems = allItems;
        _wardrobeLoaded = true;
        _isLoadingWardrobe = false;
        if (_isWardrobeFlow && _selectedGarmentIds.isNotEmpty) {
          final ownedIds = allItems.map((e) => e.id).toSet();
          final validIds = _selectedGarmentIds
              .where(ownedIds.contains)
              .toList();
          if (validIds.length != _selectedGarmentIds.length) {
            _selectedGarmentIds
              ..clear()
              ..addAll(validIds);
            _garmentSelectionWarning =
                'Removed garment selection that does not belong to your Digital Wardrobe.';
          }
        }
        _syncSelectedMap();
      });
    } catch (_) {
      if (!mounted || generation != _wardrobeLoadGeneration) return;
      setState(() {
        _isLoadingWardrobe = false;
        _wardrobeLoadError = 'Could not load your Digital Wardrobe.';
      });
    }
  }

  Future<void> _attemptJobRecovery() async {
    if (isGuestUser || _phase != TryOnPreviewPhase.idle) return;
    final persisted = TryOnJobPersistence.load();
    final targetJobId = widget.initialJobId ?? persisted?.jobId;
    if (targetJobId == null || targetJobId.isEmpty) return;

    final outcome = await _repository.getJobStatusOutcome(targetJobId);
    if (!mounted || _phase != TryOnPreviewPhase.idle) return;

    if (outcome.statusCode == 404 ||
        outcome.failure == TryOnFailure.notFound ||
        outcome.failure == TryOnFailure.unauthorized) {
      TryOnJobPersistence.clear();
      return;
    }

    final status = outcome.status;
    if (status == null) return;

    if (status.state == TryOnJobState.queued ||
        status.state == TryOnJobState.processing) {
      setState(() {
        _step = _TryOnStep.preview;
        _activeJobId = status.jobId;
        _isMock = status.isMock;
        _lastJobState = status.state;
        _backendProgress = status.progress;
        _recoveredJobBanner = true;
        _phase = TryOnPreviewPhase.polling;
        _pollingStartedAt = _currentTime();
        if (status.garmentIds.isNotEmpty) {
          _selectedGarmentIds
            ..clear()
            ..addAll(status.garmentIds);
          _syncSelectedMap();
        }
      });
      await _pollUntilDone(status.jobId);
      return;
    }

    if (status.state == TryOnJobState.cancelled) {
      TryOnJobPersistence.clear();
      return;
    }

    final allowTerminalRestore =
        widget.initialJobId != null || widget.garmentIds.isEmpty;
    if (allowTerminalRestore && status.state == TryOnJobState.failed) {
      setState(() {
        _step = _TryOnStep.preview;
        _activeJobId = status.jobId;
        _isMock = status.isMock;
        _lastJobState = status.state;
        _backendProgress = status.progress;
        _failure = TryOnFailure.unknown;
        _failureDetail = status.errorMessage ?? 'Try-on processing failed.';
        _recoveredJobBanner = true;
        if (status.garmentIds.isNotEmpty) {
          _selectedGarmentIds
            ..clear()
            ..addAll(status.garmentIds);
          _syncSelectedMap();
        }
        _phase = TryOnPreviewPhase.failed;
      });
      return;
    }

    if (allowTerminalRestore && status.state == TryOnJobState.completed) {
      final imgOutcome = await _repository.getJobImageOutcome(status.jobId);
      if (!mounted || _phase != TryOnPreviewPhase.idle) return;
      setState(() {
        _step = _TryOnStep.preview;
        _activeJobId = status.jobId;
        _isMock = status.isMock;
        _lastJobState = status.state;
        _backendProgress = status.progress;
        _resultBytes = imgOutcome.bytes;
        _imageFetchError = imgOutcome.bytes == null
            ? (imgOutcome.errorMessage ??
                  'Could not load the generated image. Tap retry below.')
            : null;
        _recoveredJobBanner = true;
        if (status.garmentIds.isNotEmpty) {
          _selectedGarmentIds
            ..clear()
            ..addAll(status.garmentIds);
          _syncSelectedMap();
        }
        _phase = TryOnPreviewPhase.done;
      });
    }
  }

  Future<XFile?> _defaultPickImage(ImageSource source) {
    return ImagePicker().pickImage(
      source: source,
      maxWidth: 1600,
      maxHeight: 1600,
      imageQuality: 90,
    );
  }

  Future<void> _onAttachPhoto(ImageSource source) async {
    if (_phase == TryOnPreviewPhase.submitting ||
        _phase == TryOnPreviewPhase.polling ||
        _isProcessingPhoto) {
      return;
    }
    setState(() {
      _isProcessingPhoto = true;
      _imageError = null;
    });

    XFile? picked;
    try {
      picked = await (widget.pickImage ?? _defaultPickImage)(source);
    } on PlatformException catch (e) {
      if (!mounted) return;
      final code = e.code.toLowerCase();
      final msg = (e.message ?? '').toLowerCase();
      final isPermission =
          code.contains('denied') ||
          code.contains('permission') ||
          code.contains('access') ||
          msg.contains('permission') ||
          msg.contains('denied');
      final isPermanent =
          code.contains('permanent') ||
          code == 'camera_access_denied' ||
          code == 'photo_access_denied' ||
          msg.contains('permanently');
      setState(() {
        _isProcessingPhoto = false;
        _imageError = isPermission
            ? (source == ImageSource.camera
                  ? (isPermanent
                        ? 'Camera permission denied. Open device Settings to enable camera access, or choose a photo from gallery.'
                        : 'Camera permission denied. Enable camera access in settings or choose from gallery.')
                  : (isPermanent
                        ? 'Photo library permission denied. Open device Settings to enable photo access.'
                        : 'Photo library permission denied. Enable photo access in settings to select a photo.'))
            : 'Could not access photo (${e.message ?? e.code}).';
      });
      return;
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _isProcessingPhoto = false;
        _imageError = source == ImageSource.camera
            ? 'Could not open the camera. Please try again or choose from gallery.'
            : 'Could not open the photo gallery. Please try again.';
      });
      return;
    }

    if (picked == null || !mounted) {
      if (mounted) setState(() => _isProcessingPhoto = false);
      return;
    }

    Uint8List bytes;
    try {
      bytes = await picked.readAsBytes();
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _isProcessingPhoto = false;
        _imageError = 'Could not read the selected photo file.';
      });
      return;
    }
    if (!mounted) return;

    if (bytes.isEmpty) {
      setState(() {
        _isProcessingPhoto = false;
        _imageError = 'Selected photo is empty. Please choose another image.';
      });
      return;
    }

    String? detectedMime;
    (int, int)? dims;
    if (_strictValidation) {
      final validation = await validateTryOnPersonImage(
        bytes,
        capabilities: _capabilities,
      );
      if (!mounted) return;
      if (!validation.isValid) {
        setState(() {
          _isProcessingPhoto = false;
          _imageError =
              validation.errorMessage ?? 'Selected photo is not valid.';
        });
        return;
      }
      detectedMime = validation.mimeType;
      if (validation.width != null && validation.height != null) {
        dims = (validation.width!, validation.height!);
      }
    }

    setState(() {
      _isProcessingPhoto = false;
      _imageError = null;
      _personBytes = bytes;
      _personFilename = picked!.name.isNotEmpty ? picked.name : _personFilename;
      _personMimeType = detectedMime;
      _personDimensions = dims;
      _pendingIdempotencyKey = null;
      _activeJobId = null;
      _recoveredJobBanner = false;
      _lookSaved = false;
      if (_phase == TryOnPreviewPhase.failed ||
          _phase == TryOnPreviewPhase.done ||
          _phase == TryOnPreviewPhase.timedOut ||
          _phase == TryOnPreviewPhase.networkInterrupted) {
        _phase = TryOnPreviewPhase.idle;
        _failure = null;
        _failureDetail = null;
        _resultBytes = null;
      }
    });
  }

  void _onRemovePersonPhoto() {
    if (_phase == TryOnPreviewPhase.submitting ||
        _phase == TryOnPreviewPhase.polling) {
      return;
    }
    setState(() {
      _personBytes = null;
      _personMimeType = null;
      _personDimensions = null;
      _imageError = null;
      _pendingIdempotencyKey = null;
      _activeJobId = null;
      _lookSaved = false;
      if (_phase == TryOnPreviewPhase.failed) {
        _phase = TryOnPreviewPhase.idle;
        _failure = null;
        _failureDetail = null;
      }
    });
  }

  void _onStep1Continue() {
    final bytes = _personBytes;
    if (bytes == null || bytes.isEmpty) {
      _showSnackBar('Please select or take a photo to continue.');
      return;
    }
    if (!_consent) {
      _showSnackBar('Please accept the privacy and photo processing consent.');
      return;
    }
    setState(() {
      _step = _TryOnStep.chooseLook;
    });
  }

  void _showSnackBar(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: FansivibeColors.primary,
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  void _onToggleGarment(WardrobeItemData item) {
    if (_phase == TryOnPreviewPhase.submitting ||
        _phase == TryOnPreviewPhase.polling) {
      return;
    }
    if (!_wardrobeItems.any((owned) => owned.id == item.id)) {
      setState(() {
        _garmentSelectionWarning =
            'Only garments from your own Digital Wardrobe can be selected.';
      });
      return;
    }

    setState(() {
      _garmentSelectionWarning = null;
      if (_selectedGarmentIds.contains(item.id)) {
        _selectedGarmentIds.remove(item.id);
      } else if (_capabilities.maxGarments == 1) {
        if (_selectedGarmentIds.isNotEmpty) {
          _garmentSelectionWarning =
              'Only 1 garment can be selected at a time; replaced previous selection.';
        }
        _selectedGarmentIds
          ..clear()
          ..add(item.id);
      } else if (_selectedGarmentIds.length >= _capabilities.maxGarments) {
        _garmentSelectionWarning =
            'You can select up to ${_capabilities.maxGarments} garments for one try-on.';
        return;
      } else {
        _selectedGarmentIds.add(item.id);
      }
      _syncSelectedMap();
      _pendingIdempotencyKey = null;
      _activeJobId = null;
      _recoveredJobBanner = false;
      _lookSaved = false;
      if (_phase == TryOnPreviewPhase.failed ||
          _phase == TryOnPreviewPhase.done ||
          _phase == TryOnPreviewPhase.timedOut ||
          _phase == TryOnPreviewPhase.networkInterrupted) {
        _phase = TryOnPreviewPhase.idle;
        _failure = null;
        _failureDetail = null;
        _resultBytes = null;
      }
    });
  }

  void _onRemoveGarment(String garmentId) {
    if (_phase == TryOnPreviewPhase.submitting ||
        _phase == TryOnPreviewPhase.polling) {
      return;
    }
    setState(() {
      _garmentSelectionWarning = null;
      _selectedGarmentIds.remove(garmentId);
      _selectedGarmentMap.remove(garmentId);
      _pendingIdempotencyKey = null;
      _activeJobId = null;
      _lookSaved = false;
      if (_phase == TryOnPreviewPhase.failed) {
        _phase = TryOnPreviewPhase.idle;
        _failure = null;
        _failureDetail = null;
      }
    });
  }

  void _navigateToAuth({required bool createAccount}) {
    try {
      final path = GoRouterState.of(context).uri.path;
      recordPendingAuthIntent(
        PendingAuthIntent(
          action: 'try_on_wardrobe',
          route: path,
          createdAt: DateTime.now(),
        ),
      );
    } catch (_) {
      // No GoRouterState in scope (tests).
    }
    final router = GoRouter.maybeOf(context);
    if (router != null) {
      router.pushNamed(
        createAccount ? RouteNames.createAccount : RouteNames.signIn,
      );
    }
  }

  void _navigateToAddGarment() {
    if (GoRouter.maybeOf(context) != null) {
      context.pushNamed(RouteNames.wardrobeAddCategory).then((_) {
        if (mounted) _loadWardrobeItems();
      });
    }
  }

  void _navigateToWardrobe() {
    if (GoRouter.maybeOf(context) != null) {
      context.goNamed(RouteNames.wardrobe);
    }
  }

  void _navigateToStylist() {
    if (GoRouter.maybeOf(context) != null) {
      context.goNamed(RouteNames.stylist);
    }
  }

  Future<void> _onContinueToPreview() async {
    if (isGuestUser) {
      promptGuestSignIn(
        context,
        action: 'Sign in to preview try-ons. Browsing stays free.',
      );
      return;
    }
    if (_isSubmittingGuard ||
        _phase == TryOnPreviewPhase.submitting ||
        _phase == TryOnPreviewPhase.polling) {
      return;
    }
    if (!_consent) {
      _showSnackBar('Please accept the privacy and photo processing consent.');
      setState(() => _step = _TryOnStep.startPhoto);
      return;
    }
    final bytes = _personBytes;
    if (bytes == null || bytes.isEmpty) {
      _showSnackBar('Attach a person photo to preview.');
      setState(() => _step = _TryOnStep.startPhoto);
      return;
    }
    if (_selectedGarmentIds.isEmpty) {
      _showSnackBar('Select a garment from your Digital Wardrobe.');
      return;
    }
    if (_selectedGarmentIds.length > _capabilities.maxGarments) {
      _showSnackBar(
        'Select at most ${_capabilities.maxGarments} garment(s) for try-on.',
      );
      return;
    }
    if (_isWardrobeFlow && _wardrobeLoaded && _wardrobeLoadError == null) {
      final owned = _wardrobeItems.map((e) => e.id).toSet();
      if (_selectedGarmentIds.any((id) => !owned.contains(id))) {
        _showSnackBar('Selected garment is not in your Digital Wardrobe.');
        return;
      }
    }

    setState(() {
      _step = _TryOnStep.preview;
    });

    if (_activeJobId != null &&
        (_phase == TryOnPreviewPhase.timedOut ||
            _phase == TryOnPreviewPhase.networkInterrupted)) {
      await _onResumePolling();
      return;
    }

    final key = _pendingIdempotencyKey ??= newTryOnIdempotencyKey();
    await _submitWithKey(
      bytes: bytes,
      garmentIds: List<String>.from(_selectedGarmentIds),
      idempotencyKey: key,
    );
  }

  Future<void> _submitWithKey({
    required Uint8List bytes,
    required List<String> garmentIds,
    required String idempotencyKey,
  }) async {
    if (_isSubmittingGuard) return;
    _isSubmittingGuard = true;
    setState(() {
      _step = _TryOnStep.preview;
      _phase = TryOnPreviewPhase.submitting;
      _failure = null;
      _failureDetail = null;
      _recoveredJobBanner = false;
      _lookSaved = false;
    });

    try {
      final result = await _repository.submitTryOn(
        personBytes: bytes,
        personFilename: _personFilename,
        personContentType: _personMimeType,
        outfitSource: widget.outfitSource,
        garmentIds: garmentIds,
        consentVersion: _capabilities.consentVersion,
        consentAccepted: true,
        idempotencyKey: idempotencyKey,
        maxBytes: _capabilities.maxPersonImageBytes,
      );
      if (!mounted) return;
      final job = result.job;
      if (job == null) {
        if (result.failure == TryOnFailure.conflict) {
          _pendingIdempotencyKey = null;
        }
        setState(() {
          _phase = TryOnPreviewPhase.failed;
          _failure = result.failure ?? TryOnFailure.networkError;
          _failureDetail = result.errorMessage;
        });
        return;
      }

      TryOnJobPersistence.save(
        TryOnSavedJobRef(
          jobId: job.jobId,
          outfitSource: widget.outfitSource,
          garmentIds: garmentIds,
          title: widget.title,
          isMock: job.isMock,
          savedAtIso: _currentTime().toUtc().toIso8601String(),
        ),
      );

      setState(() {
        _phase = TryOnPreviewPhase.polling;
        _activeJobId = job.jobId;
        _lastJobState = job.state;
        _backendProgress = job.state == TryOnJobState.completed ? 100 : 0;
        _isMock = job.isMock;
        _pollCount = 0;
        _consecutivePollFailures = 0;
        _pollingStartedAt = _currentTime();
      });

      await _pollUntilDone(job.jobId);
    } finally {
      _isSubmittingGuard = false;
    }
  }

  Future<bool> _pollOnce(String jobId, int token) async {
    if (!mounted ||
        token != _pollSessionToken ||
        _phase != TryOnPreviewPhase.polling) {
      return true;
    }
    if (_pollInFlight) {
      return false;
    }
    _pollInFlight = true;
    try {
      final outcome = await _repository.getJobStatusOutcome(jobId);
      if (!mounted ||
          token != _pollSessionToken ||
          _phase != TryOnPreviewPhase.polling) {
        return true;
      }

      if (outcome.failure == TryOnFailure.unauthorized) {
        setState(() {
          _phase = TryOnPreviewPhase.failed;
          _failure = TryOnFailure.unauthorized;
          _failureDetail =
              outcome.errorMessage ??
              'Your session expired. Please sign in again.';
        });
        return true;
      }

      if (outcome.failure == TryOnFailure.notFound) {
        TryOnJobPersistence.clear();
        setState(() {
          _phase = TryOnPreviewPhase.failed;
          _failure = TryOnFailure.notFound;
          _failureDetail = 'This try-on job could not be found or has expired.';
        });
        return true;
      }

      final status = outcome.status;
      if (status == null) {
        final failures = _consecutivePollFailures + 1;
        if (failures >= _maxConsecutivePollFailures) {
          setState(() {
            _pollCount++;
            _consecutivePollFailures = failures;
            _phase = TryOnPreviewPhase.networkInterrupted;
          });
          return true;
        }
        setState(() {
          _pollCount++;
          _consecutivePollFailures = failures;
        });
        return false;
      }

      setState(() {
        _pollCount++;
        _consecutivePollFailures = 0;
        _isMock = status.isMock;
        _lastJobState = status.state;
        _backendProgress = status.progress;
      });

      if (status.state == TryOnJobState.completed) {
        final imgOutcome = await _repository.getJobImageOutcome(jobId);
        if (!mounted || token != _pollSessionToken) return true;
        if (imgOutcome.failure == TryOnFailure.unauthorized) {
          setState(() {
            _phase = TryOnPreviewPhase.failed;
            _failure = TryOnFailure.unauthorized;
            _failureDetail =
                imgOutcome.errorMessage ??
                'Your session expired. Please sign in again.';
            _pendingIdempotencyKey = null;
          });
          return true;
        }
        setState(() {
          _phase = TryOnPreviewPhase.done;
          _resultBytes = imgOutcome.bytes;
          _imageFetchError = imgOutcome.bytes == null
              ? (imgOutcome.errorMessage ??
                    'Result is ready, but loading the image failed. Check connection and retry.')
              : null;
          _pendingIdempotencyKey = null;
        });
        return true;
      }
      if (status.state == TryOnJobState.failed) {
        setState(() {
          _phase = TryOnPreviewPhase.failed;
          _failure = TryOnFailure.unknown;
          _failureDetail = status.errorMessage ?? 'Try-on processing failed.';
          _pendingIdempotencyKey = null;
        });
        return true;
      }
      if (status.state == TryOnJobState.cancelled) {
        TryOnJobPersistence.clear();
        setState(() {
          _phase = TryOnPreviewPhase.failed;
          _failure = TryOnFailure.unknown;
          _failureDetail =
              status.errorMessage ??
              (!status.isMock
                  ? 'Cancelled locally. An already-submitted remote generation may still consume a credit.'
                  : 'Try-on request was cancelled.');
          _pendingIdempotencyKey = null;
        });
        return true;
      }
      return false;
    } finally {
      _pollInFlight = false;
    }
  }

  Future<void> _pollUntilDone(String jobId) async {
    final token = ++_pollSessionToken;
    _pollingStartedAt ??= _currentTime();
    final interval = _effectivePollInterval;
    final maxDuration = _effectiveMaxPollDuration;

    while (mounted &&
        token == _pollSessionToken &&
        _phase == TryOnPreviewPhase.polling) {
      await Future<void>.delayed(interval);
      if (!mounted ||
          token != _pollSessionToken ||
          _phase != TryOnPreviewPhase.polling) {
        return;
      }

      if (!_isAppBackgrounded) {
        final terminal = await _pollOnce(jobId, token);
        if (terminal || !mounted || token != _pollSessionToken) {
          return;
        }
      }

      final elapsed = _currentTime().difference(_pollingStartedAt!);
      if (elapsed >= maxDuration && !_pollInFlight) {
        setState(() {
          _phase = TryOnPreviewPhase.timedOut;
        });
        return;
      }
    }
  }

  Future<void> _onResumePolling() async {
    final jid = _activeJobId;
    if (jid == null) return;
    setState(() {
      _phase = TryOnPreviewPhase.polling;
      _consecutivePollFailures = 0;
      _pollingStartedAt = _currentTime();
    });
    await _pollUntilDone(jid);
  }

  Future<void> _onRetryFetchImage() async {
    final jid = _activeJobId;
    if (jid == null) return;
    setState(() {
      _imageFetchError = null;
    });
    final imgOutcome = await _repository.getJobImageOutcome(jid);
    if (!mounted) return;
    if (imgOutcome.failure == TryOnFailure.unauthorized) {
      setState(() {
        _phase = TryOnPreviewPhase.failed;
        _failure = TryOnFailure.unauthorized;
        _failureDetail = 'Please sign in again to view your try-on result.';
      });
      return;
    }
    setState(() {
      _resultBytes = imgOutcome.bytes;
      _imageFetchError = imgOutcome.bytes == null
          ? (imgOutcome.errorMessage ?? 'Could not load result image.')
          : null;
    });
  }

  Future<void> _onCancel() async {
    final jid = _activeJobId;
    if (jid == null) return;
    _pollSessionToken++;
    final res = await _repository.cancelJob(jid);
    if (!mounted) return;
    if (res != null) {
      TryOnJobPersistence.clear();
      setState(() {
        _phase = TryOnPreviewPhase.failed;
        _failure = TryOnFailure.unknown;
        _failureDetail =
            res.errorMessage ??
            (!res.isMock
                ? 'Cancelled locally. An already-submitted remote generation may still consume a credit.'
                : 'Try-on request cancelled by user.');
        _pendingIdempotencyKey = null;
      });
      _showSnackBar(
        !res.isMock
            ? 'Cancelled locally (submitted remote job may still use a credit).'
            : 'Try-on job cancelled.',
      );
    } else {
      _showSnackBar('Could not cancel right now. Checking current job status…');
    }
  }

  Future<void> _onRetrySubmit() async {
    if (_isSubmittingGuard) return;
    final jid = _activeJobId;
    if (jid == null) {
      final bytes = _personBytes;
      final pendingKey = _pendingIdempotencyKey;
      if (bytes != null &&
          bytes.isNotEmpty &&
          _selectedGarmentIds.isNotEmpty &&
          pendingKey != null) {
        await _submitWithKey(
          bytes: bytes,
          garmentIds: List<String>.from(_selectedGarmentIds),
          idempotencyKey: pendingKey,
        );
        return;
      }
      _onStartOver();
      return;
    }

    _isSubmittingGuard = true;
    setState(() {
      _phase = TryOnPreviewPhase.submitting;
      _failure = null;
      _failureDetail = null;
    });
    try {
      final res = await _repository.retryJob(jid);
      if (!mounted) return;
      final job = res.job;
      if (job == null) {
        setState(() {
          _phase = TryOnPreviewPhase.failed;
          _failure = res.failure ?? TryOnFailure.networkError;
          _failureDetail = res.errorMessage;
        });
        return;
      }
      setState(() {
        _phase = TryOnPreviewPhase.polling;
        _activeJobId = job.jobId;
        _lastJobState = job.state;
        _backendProgress = 0;
        _isMock = job.isMock;
        _pollCount = 0;
        _consecutivePollFailures = 0;
        _pollingStartedAt = _currentTime();
      });
      await _pollUntilDone(job.jobId);
    } finally {
      _isSubmittingGuard = false;
    }
  }

  Future<void> _onDeleteResult() async {
    final jid = _activeJobId;
    if (jid == null) {
      _onStartOver();
      return;
    }
    final success = await _repository.deleteJob(jid);
    if (!mounted) return;
    if (success) {
      TryOnJobPersistence.clear();
      _showSnackBar('Try-on result and media deleted.');
      _onStartOver();
    } else {
      _showSnackBar('Could not delete result. Please try again.');
    }
  }

  Future<void> _onSaveLook() async {
    if (_isMock || _isSavingLook || _lookSaved) return;
    final bytes = _resultBytes;
    if (bytes == null || bytes.isEmpty) {
      _showSnackBar('Preview image is not loaded yet.');
      return;
    }

    setState(() => _isSavingLook = true);
    try {
      final garmentSummaries = [
        for (final id in _selectedGarmentIds)
          {
            'id': id,
            if (_selectedGarmentMap[id] != null) ...{
              'name': _selectedGarmentMap[id]!.name,
              'category': _selectedGarmentMap[id]!.category,
              'color': _selectedGarmentMap[id]!.color,
            },
          },
      ];
      final lookTitle = garmentSummaries.isNotEmpty
          ? (garmentSummaries.first['name'] ?? widget.title)
          : widget.title;
      final snapshot = <String, dynamic>{
        'tryOnJobId': _activeJobId,
        'outfitSource': widget.outfitSource,
        'garmentIds': List<String>.from(_selectedGarmentIds),
        'items': garmentSummaries,
      };
      final idempKey = newTryOnIdempotencyKey();

      final saved = widget.saveLookCallback != null
          ? await widget.saveLookCallback!(
              title: lookTitle,
              sourceContext: 'try_on',
              snapshot: snapshot,
              idempotencyKey: idempKey,
            )
          : await _saveViaClient(
              title: lookTitle,
              snapshot: snapshot,
              idempotencyKey: idempKey,
            );
      if (!mounted) return;
      if (saved) {
        setState(() => _lookSaved = true);
        _showSnackBar('Look saved to your Saved Looks.');
      } else {
        _showSnackBar('Could not save look right now. Please try again.');
      }
    } finally {
      if (mounted) setState(() => _isSavingLook = false);
    }
  }

  Future<bool> _saveViaClient({
    required String title,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  }) async {
    final client = SavedLooksClient();
    try {
      return await client.saveAdvisorLook(
        title: title,
        sourceContext: 'try_on',
        snapshot: snapshot,
        idempotencyKey: idempotencyKey,
      );
    } finally {
      client.dispose();
    }
  }

  Future<String?> _onSaveToDevice({BuildContext? feedbackContext}) async {
    if (_isMock || _isSavingToDevice) return null;
    final bytes = _resultBytes;
    final jid = _activeJobId ?? 'result';
    if (bytes == null || bytes.isEmpty) {
      const msg = 'Image is not loaded yet.';
      if (feedbackContext != null && feedbackContext.mounted) {
        ScaffoldMessenger.of(
          feedbackContext,
        ).showSnackBar(const SnackBar(content: Text(msg)));
      } else {
        _showSnackBar(msg);
      }
      return msg;
    }
    setState(() => _isSavingToDevice = true);
    try {
      final outcome = await (widget.saveResultImage != null
          ? widget.saveResultImage!(bytes, jid)
          : TryOnDeviceSaver.saveImage(bytes, jobId: jid));
      if (!mounted) return null;
      final msg = switch (outcome.status) {
        TryOnSaveStatus.saved =>
          outcome.message ?? 'Result saved to your device.',
        TryOnSaveStatus.permissionDenied =>
          outcome.message ??
              'Storage permission denied. Please grant permission in device settings.',
        _ => outcome.message ?? 'Could not save result to your device.',
      };
      if (feedbackContext != null && feedbackContext.mounted) {
        ScaffoldMessenger.of(
          feedbackContext,
        ).showSnackBar(SnackBar(content: Text(msg)));
      } else {
        _showSnackBar(msg);
      }
      return msg;
    } finally {
      if (mounted) setState(() => _isSavingToDevice = false);
    }
  }

  void _openFullScreenViewer() {
    final bytes = _resultBytes;
    if (bytes == null || bytes.isEmpty) return;
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        fullscreenDialog: true,
        builder: (ctx) => _FullScreenResultViewer(
          imageBytes: bytes,
          isMock: _isMock,
          onSave: _isMock
              ? null
              : (viewerCtx) => _onSaveToDevice(feedbackContext: viewerCtx),
        ),
      ),
    );
  }

  void _onStartOver() {
    _pollSessionToken++;
    TryOnJobPersistence.clear();
    setState(() {
      _step = _TryOnStep.chooseLook;
      _phase = TryOnPreviewPhase.idle;
      _failure = null;
      _failureDetail = null;
      _pollCount = 0;
      _consecutivePollFailures = 0;
      _resultBytes = null;
      _imageFetchError = null;
      _activeJobId = null;
      _pendingIdempotencyKey = null;
      _lastJobState = null;
      _backendProgress = null;
      _pollingStartedAt = null;
      _recoveredJobBanner = false;
      _lookSaved = false;
      _isMock = _capabilities.isMock;
    });
  }

  void _onRefineOutfit(TryOnGarmentCategory? category) {
    _pollSessionToken++;
    setState(() {
      if (category != null) {
        _activeCategory = category;
      }
      _activeSource = TryOnGarmentSource.wardrobe;
      _step = _TryOnStep.chooseLook;
      _phase = TryOnPreviewPhase.idle;
      _failure = null;
      _failureDetail = null;
    });
  }

  void _onSelectGarmentFromRefinement(WardrobeItemData item) {
    _onToggleGarment(item);
    if (_selectedGarmentIds.isNotEmpty) {
      unawaited(_onContinueToPreview());
    }
  }

  void _handleStepBack() {
    if (_step == _TryOnStep.preview) {
      _onRefineOutfit(null);
    } else if (_step == _TryOnStep.chooseLook) {
      setState(() => _step = _TryOnStep.startPhoto);
    } else {
      Navigator.of(context).maybePop();
    }
  }

  String _failureMessage(TryOnFailure? failure) {
    if (_failureDetail != null && _failureDetail!.isNotEmpty) {
      return _failureDetail!;
    }
    switch (failure) {
      case TryOnFailure.unauthorized:
        return 'Please sign in again to preview try-ons.';
      case TryOnFailure.notFound:
        return 'The requested try-on job or garment was not found.';
      case TryOnFailure.conflict:
        return 'This request conflicted with an existing try-on job state. Refresh or start a new request.';
      case TryOnFailure.invalidInput:
        return 'That preview request was invalid. Check the photo and try again.';
      case TryOnFailure.quotaExceeded:
        return 'Daily preview limit reached. Please try again tomorrow.';
      case TryOnFailure.rateLimited:
        return 'Too many active try-on jobs. Please wait for in-progress jobs to finish.';
      case TryOnFailure.serviceUnavailable:
        return 'Virtual Try-On is currently unavailable. Please try again later.';
      case TryOnFailure.timeout:
        return 'Try-on processing timed out. Please retry with the button below.';
      case TryOnFailure.networkError:
        return 'Please check your connection and try again.';
      default:
        return 'Something went wrong during try-on processing. Please try again.';
    }
  }

  @override
  Widget build(BuildContext context) {
    final showEmptyLegacyOutfit =
        !_isWardrobeFlow &&
        widget.garmentIds.isEmpty &&
        _selectedGarmentIds.isEmpty &&
        _phase == TryOnPreviewPhase.idle;

    final totalSeconds = _effectiveMaxPollDuration.inSeconds;
    final elapsedSeconds = _pollingStartedAt != null
        ? _currentTime()
              .difference(_pollingStartedAt!)
              .inSeconds
              .clamp(0, totalSeconds)
        : 0;

    return PopScope(
      canPop: _step == _TryOnStep.startPhoto,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) {
          _handleStepBack();
        }
      },
      child: Scaffold(
        backgroundColor: FansivibeColors.surface,
        appBar: AppBar(
          backgroundColor: FansivibeColors.surface,
          surfaceTintColor: Colors.transparent,
          elevation: 0,
          scrolledUnderElevation: 0,
          centerTitle: true,
          title: Text(
            'Fansivibe',
            style: TextStyle(
              fontFamily: FansivibeTypography.displayFamily,
              fontSize: 22,
              fontWeight: FontWeight.w500,
              color: FansivibeColors.onSurface,
            ),
          ),
          leading: IconButton(
            tooltip: 'Back',
            icon: const Icon(
              Icons.arrow_back,
              color: FansivibeColors.onSurface,
            ),
            onPressed: _handleStepBack,
          ),
          bottom: PreferredSize(
            preferredSize: const Size.fromHeight(1),
            child: Divider(
              height: 1,
              thickness: 1,
              color: FansivibeColors.outlineVariant.withValues(alpha: 0.65),
            ),
          ),
        ),
        body: SafeArea(
          child: LayoutBuilder(
            builder: (context, constraints) {
              final isWide = constraints.maxWidth > 600;
              final horizontalPad = isWide ? 32.0 : 18.0;
              final Widget? pinnedBottomBar = showEmptyLegacyOutfit
                  ? null
                  : switch (_step) {
                      _TryOnStep.startPhoto => TryOnStartPhotoBottomBar(
                        isProcessingPhoto: _isProcessingPhoto,
                        onContinue: _onStep1Continue,
                      ),
                      _TryOnStep.chooseLook => TryOnChooseLookBottomBar(
                        onContinueToPreview: _onContinueToPreview,
                      ),
                      _TryOnStep.preview => null,
                    };

              return Column(
                children: [
                  Expanded(
                    child: SingleChildScrollView(
                      physics: const BouncingScrollPhysics(),
                      padding: EdgeInsets.symmetric(
                        horizontal: horizontalPad,
                        vertical: 16,
                      ),
                      child: Center(
                        child: ConstrainedBox(
                          constraints: BoxConstraints(
                            maxWidth: isWide ? 640.0 : double.infinity,
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              if (_recoveredJobBanner) ...[
                                Container(
                                  width: double.infinity,
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 12,
                                    vertical: 8,
                                  ),
                                  margin: const EdgeInsets.only(bottom: 12),
                                  decoration: BoxDecoration(
                                    color: FansivibeColors.primaryContainer,
                                    borderRadius: BorderRadius.circular(8),
                                  ),
                                  child: Row(
                                    children: [
                                      const Icon(
                                        Icons.restore_rounded,
                                        size: 16,
                                        color: FansivibeColors.primary,
                                      ),
                                      const SizedBox(width: 8),
                                      Expanded(
                                        child: Text(
                                          'Resumed your previous try-on job.',
                                          style: FansivibeTypography
                                              .labelMediumWithFamily
                                              .copyWith(
                                                color: FansivibeColors.primary,
                                              ),
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                              ],
                              if (showEmptyLegacyOutfit)
                                const Text(
                                  'No outfit selected. Go back and pick a look.',
                                )
                              else
                                switch (_step) {
                                  _TryOnStep.startPhoto => TryOnStepStartPhoto(
                                    personBytes: _personBytes,
                                    personDimensions: _personDimensions,
                                    imageError: _imageError,
                                    isProcessingPhoto: _isProcessingPhoto,
                                    consentAccepted: _consent,
                                    capabilities: _capabilities,
                                    onPickImage: _onAttachPhoto,
                                    onRemovePhoto: _onRemovePersonPhoto,
                                    onConsentChanged: (val) =>
                                        setState(() => _consent = val),
                                    onContinue: _onStep1Continue,
                                  ),
                                  _TryOnStep.chooseLook => TryOnStepChooseLook(
                                    personBytes: _personBytes,
                                    personDimensions: _personDimensions,
                                    wardrobeItems: _wardrobeItems,
                                    selectedGarmentIds: _selectedGarmentIds,
                                    selectedGarmentMap: _selectedGarmentMap,
                                    capabilities: _capabilities,
                                    isLoadingWardrobe: _isLoadingWardrobe,
                                    wardrobeLoaded: _wardrobeLoaded,
                                    wardrobeLoadError: _wardrobeLoadError,
                                    isGuest: isGuestUser,
                                    garmentSelectionWarning:
                                        _garmentSelectionWarning,
                                    activeCategory: _activeCategory,
                                    activeSource: _activeSource,
                                    onChangePhoto: () => setState(
                                      () => _step = _TryOnStep.startPhoto,
                                    ),
                                    onCategoryChanged: (cat) =>
                                        setState(() => _activeCategory = cat),
                                    onSourceChanged: (src) =>
                                        setState(() => _activeSource = src),
                                    onToggleGarment: _onToggleGarment,
                                    onRemoveGarment: _onRemoveGarment,
                                    onRetryLoadWardrobe: _loadWardrobeItems,
                                    onNavigateToAddGarment:
                                        _navigateToAddGarment,
                                    onSignIn: () =>
                                        _navigateToAuth(createAccount: false),
                                    onCreateAccount: () =>
                                        _navigateToAuth(createAccount: true),
                                    onContinueToPreview: _onContinueToPreview,
                                  ),
                                  _TryOnStep.preview => TryOnStepPreview(
                                    phase: _phase,
                                    isMock: _isMock,
                                    personBytes: _personBytes,
                                    resultBytes: _resultBytes,
                                    imageFetchError: _imageFetchError,
                                    selectedGarmentIds: _selectedGarmentIds,
                                    selectedGarmentMap: _selectedGarmentMap,
                                    wardrobeItems: _wardrobeItems,
                                    lastJobState: _lastJobState,
                                    backendProgress: _backendProgress,
                                    pollCount: _pollCount,
                                    consecutivePollFailures:
                                        _consecutivePollFailures,
                                    elapsedSeconds: elapsedSeconds,
                                    totalSeconds: totalSeconds,
                                    failureMessage: _failureMessage(_failure),
                                    isSavingToDevice: _isSavingToDevice,
                                    isSavingLook: _isSavingLook,
                                    lookSaved: _lookSaved,
                                    aestheticGuidanceService:
                                        _aestheticGuidanceService,
                                    onCancel: _onCancel,
                                    onResumePolling: _onResumePolling,
                                    onRetrySubmit: _onRetrySubmit,
                                    onRetryFetchImage: _onRetryFetchImage,
                                    onStartOver: _onStartOver,
                                    onRefineOutfit: _onRefineOutfit,
                                    onSelectGarmentFromRefinement:
                                        _onSelectGarmentFromRefinement,
                                    onOpenFullScreen: _openFullScreenViewer,
                                    onSaveLook: _onSaveLook,
                                    onSaveToDevice: _onSaveToDevice,
                                    onDeleteResult: _onDeleteResult,
                                    onNavigateToWardrobe: _navigateToWardrobe,
                                    onNavigateToStylist: _navigateToStylist,
                                  ),
                                },
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                  if (pinnedBottomBar != null)
                    Container(
                      padding: EdgeInsets.fromLTRB(
                        horizontalPad,
                        8,
                        horizontalPad,
                        12,
                      ),
                      color: FansivibeColors.surface,
                      child: Center(
                        child: ConstrainedBox(
                          constraints: BoxConstraints(
                            maxWidth: isWide ? 640.0 : double.infinity,
                          ),
                          child: pinnedBottomBar,
                        ),
                      ),
                    ),
                ],
              );
            },
          ),
        ),
      ),
    );
  }
}

class _FullScreenResultViewer extends StatelessWidget {
  const _FullScreenResultViewer({
    required this.imageBytes,
    required this.isMock,
    this.onSave,
  });

  final Uint8List imageBytes;
  final bool isMock;
  final Future<String?> Function(BuildContext viewerContext)? onSave;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(
        backgroundColor: Colors.black,
        foregroundColor: Colors.white,
        title: Text(isMock ? 'Test Preview' : 'AI Try-On Result'),
        actions: [
          if (!isMock && onSave != null)
            Builder(
              builder: (btnContext) => IconButton(
                tooltip: 'Save to Device',
                icon: const Icon(Icons.download_rounded),
                onPressed: () => unawaited(onSave!(btnContext)),
              ),
            ),
        ],
      ),
      body: SafeArea(
        child: Column(
          children: [
            if (!isMock)
              Container(
                width: double.infinity,
                padding: const EdgeInsets.symmetric(
                  horizontal: 14,
                  vertical: 6,
                ),
                color: FansivibeColors.surfaceContainerLow,
                child: Text(
                  'AI MODIFIED • Visual representation only',
                  textAlign: TextAlign.center,
                  style: FansivibeTypography.labelSmallWithFamily.copyWith(
                    color: FansivibeColors.primary,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            Expanded(
              child: Center(
                child: InteractiveViewer(
                  minScale: 0.8,
                  maxScale: 4.0,
                  child: Image.memory(
                    imageBytes,
                    fit: BoxFit.contain,
                    errorBuilder: (_, __, ___) => const Icon(
                      Icons.checkroom_rounded,
                      size: 64,
                      color: FansivibeColors.primary,
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
