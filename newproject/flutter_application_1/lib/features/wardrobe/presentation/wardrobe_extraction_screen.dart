import 'package:fansivibe/features/wardrobe/data/wardrobe_client.dart'
    show WardrobeAccountScope, WardrobeSessionHttpClient;
import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/media/data/media_client.dart';
import 'package:fansivibe/features/media/domain/image_pipeline.dart';
import 'package:fansivibe/features/wardrobe/data/garment_client.dart';
import 'package:fansivibe/features/wardrobe/data/garment_models.dart';
import 'package:fansivibe/features/wardrobe/data/local_wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_item_photo.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_photo_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_presentation.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_widgets.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';
import 'package:fansivibe/shared/utils/user_session.dart';

enum ExtractionUiStage { idle, extracting, selection, saving, error }

/// End-to-end screen for extracting clothing items from an image,
/// selecting which candidates to save, and persisting them to the wardrobe.
class WardrobeExtractionScreen extends StatefulWidget {
  const WardrobeExtractionScreen({
    this.initialImageBytes,
    this.initialFilename,
    this.garmentClient,
    this.mediaClient,
    this.repository,
    this.pickImage,
    this.takePhoto,
    super.key,
  });

  final Uint8List? initialImageBytes;
  final String? initialFilename;
  final GarmentClient? garmentClient;
  final MediaClient? mediaClient;
  final WardrobeRepository? repository;
  final Future<XFile?> Function(ImageSource source)? pickImage;
  final Future<XFile?> Function()? takePhoto;

  @override
  State<WardrobeExtractionScreen> createState() =>
      _WardrobeExtractionScreenState();
}

class _WardrobeExtractionScreenState extends State<WardrobeExtractionScreen> {
  late final GarmentClient _garmentClient;
  late final MediaClient _mediaClient;
  late WardrobeRepository _repository;
  WardrobeAccountScope _flowAccount = WardrobeAccountScope.capture();
  late final bool _ownsGarmentClient;
  late final bool _ownsMediaClient;

  Uint8List? _imageBytes;
  String? _filename;
  ExtractionUiStage _stage = ExtractionUiStage.idle;
  String? _statusMessage;
  String? _errorMessage;
  String? _cleanupNotice;
  bool _stillAnalyzing = false;
  Timer? _stillAnalyzingTimer;

  final Map<String, WardrobeItemData> _savedItemsByCandidateId = {};
  final Map<String, String> _candidateSaveErrorsById = {};
  final Map<String, Set<String>> _correctedAttributes = {};
  List<GarmentCandidate> _candidates = [];
  String? _idempotencyKey;
  String? _currentRunId;
  String? _saveIdempotencyKey;
  String? _partialExtractionNotice;
  bool _isSaving = false;
  bool _assetsCleaned = false;
  bool _disposed = false;
  int _extractionGeneration = 0;

  @override
  void initState() {
    super.initState();
    AuthSession.authVersion.addListener(_onAccountChanged);
    _ownsGarmentClient = widget.garmentClient == null;
    _ownsMediaClient = widget.mediaClient == null;
    _garmentClient = widget.garmentClient ?? GarmentClient();
    _mediaClient =
        widget.mediaClient ?? MediaClient(client: WardrobeSessionHttpClient());
    _repository =
        widget.repository ??
        (isGuestUser || !AuthSession.isAuthenticated
            ? LocalWardrobeRepository()
            : WardrobeRepositoryImpl());

    if (widget.initialImageBytes != null &&
        widget.initialImageBytes!.isNotEmpty) {
      _imageBytes = widget.initialImageBytes;
      _filename = widget.initialFilename ?? 'wardrobe_item.jpg';
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!mounted || _disposed) return;
        _handleSelectedImage(
          widget.initialImageBytes!,
          widget.initialFilename ?? 'wardrobe_item.jpg',
        );
      });
    }
  }

  void _onAccountChanged() {
    if (!mounted) return;
    _extractionGeneration++;
    _garmentClient.cancelPolling();
    _stillAnalyzingTimer?.cancel();
    _flowAccount = WardrobeAccountScope.capture();
    _repository =
        widget.repository ??
        (isGuestUser || !AuthSession.isAuthenticated
            ? LocalWardrobeRepository()
            : WardrobeRepositoryImpl());
    setState(() {
      _imageBytes = null;
      _filename = null;
      _currentRunId = null;
      _idempotencyKey = null;
      _saveIdempotencyKey = null;
      _candidates = [];
      _savedItemsByCandidateId.clear();
      _candidateSaveErrorsById.clear();
      _stage = ExtractionUiStage.idle;
      _statusMessage = null;
      _errorMessage = null;
      _cleanupNotice = null;
      _partialExtractionNotice = null;
      _isSaving = false;
      _assetsCleaned = true;
      _stillAnalyzing = false;
    });
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAccountChanged);
    _disposed = true;
    _extractionGeneration++;
    _stillAnalyzingTimer?.cancel();
    _garmentClient.cancelPolling();
    final runId = _currentRunId;
    if (_flowAccount.isCurrent &&
        runId != null &&
        !_assetsCleaned &&
        !isGuestUser &&
        AuthSession.isAuthenticated) {
      unawaited(
        _garmentClient
            .cleanupExtractionAssets(runId: runId)
            .catchError((_) => false)
            .whenComplete(_disposeOwnedClients),
      );
    } else {
      _disposeOwnedClients();
    }
    super.dispose();
  }

  void _disposeOwnedClients() {
    if (_ownsGarmentClient) {
      _garmentClient.dispose();
    }
    if (_ownsMediaClient) {
      _mediaClient.dispose();
    }
  }

  Future<bool> _cleanupCurrentRunAssets({bool surfaceFailure = false}) async {
    if (!_flowAccount.isCurrent) return false;
    final runId = _currentRunId;
    if (runId == null || _assetsCleaned) return true;
    if (isGuestUser || !AuthSession.isAuthenticated) {
      _assetsCleaned = true;
      return true;
    }
    final account = _flowAccount;
    final cleaned = await _garmentClient.cleanupExtractionAssets(runId: runId);
    if (!account.isCurrent) return false;
    if (cleaned) {
      _assetsCleaned = true;
      return true;
    }
    if (surfaceFailure && mounted && !_disposed) {
      setState(() {
        _cleanupNotice =
            'Could not remove temporary preview images right now; they will expire automatically.';
      });
    }
    return false;
  }

  Future<void> _captureWithCamera() async {
    if (widget.takePhoto != null) {
      try {
        final file = await widget.takePhoto!();
        if (file == null || !mounted || _disposed) return;
        final bytes = await file.readAsBytes();
        if (!mounted || _disposed) return;
        _handleSelectedImage(
          bytes,
          file.name.isNotEmpty ? file.name : 'wardrobe_item.jpg',
        );
      } catch (_) {
        if (!mounted || _disposed) return;
        setState(() {
          _stage = ExtractionUiStage.error;
          _errorMessage =
              'Could not capture photo. Please check camera permissions and try again.';
        });
      }
      return;
    }

    final result = await Navigator.of(context).push<WardrobePhoto>(
      MaterialPageRoute(
        builder: (_) => WardrobePhotoScreen(
          pickImage: widget.pickImage,
          takePhoto: widget.takePhoto,
        ),
      ),
    );

    if (result != null && mounted && !_disposed) {
      _handleSelectedImage(result.bytes, result.filename);
    }
  }

  Future<void> _pickFromGallery() async {
    try {
      final picker =
          widget.pickImage ??
          ((source) => ImagePicker().pickImage(
            source: source,
            maxWidth: 1920,
            maxHeight: 1920,
          ));

      final file = await picker(ImageSource.gallery);
      if (file == null || !mounted || _disposed) return;
      final bytes = await file.readAsBytes();
      if (!mounted || _disposed) return;
      _handleSelectedImage(
        bytes,
        file.name.isNotEmpty ? file.name : 'wardrobe_item.jpg',
      );
    } catch (_) {
      if (!mounted || _disposed) return;
      setState(() {
        _stage = ExtractionUiStage.error;
        _errorMessage =
            'Could not open photo gallery. Please check permissions.';
      });
    }
  }

  void _handleSelectedImage(Uint8List bytes, String filename) {
    if (bytes.isEmpty) {
      setState(() {
        _imageBytes = null;
        _stage = ExtractionUiStage.error;
        _errorMessage =
            'The selected image is empty. Please choose another image.';
      });
      return;
    }

    if (bytes.length > GarmentClient.maxImageBytes) {
      setState(() {
        _imageBytes = null;
        _stage = ExtractionUiStage.error;
        _errorMessage =
            'Image exceeds 20 MB size limit. Please select a smaller photo.';
      });
      return;
    }

    final mime = detectImageMimeType(bytes);
    if (mime == null ||
        (mime != 'image/jpeg' && mime != 'image/png' && mime != 'image/webp')) {
      setState(() {
        _imageBytes = null;
        _stage = ExtractionUiStage.error;
        _errorMessage =
            'Unsupported image format. Please select a JPEG, PNG, or WebP photo.';
      });
      return;
    }

    if (_currentRunId != null && !_assetsCleaned) {
      unawaited(_cleanupCurrentRunAssets());
    }

    setState(() {
      _imageBytes = bytes;
      _filename = filename;
      _errorMessage = null;
      _cleanupNotice = null;
      _partialExtractionNotice = null;
      _idempotencyKey = null;
      _currentRunId = null;
      _saveIdempotencyKey = null;
      _assetsCleaned = false;
      _candidates = [];
      _savedItemsByCandidateId.clear();
      _candidateSaveErrorsById.clear();
    });

    _startExtraction();
  }

  Future<void> _startExtraction() async {
    final account = _flowAccount;
    final bytes = _imageBytes;
    if (bytes == null) return;

    final gen = ++_extractionGeneration;
    if (_currentRunId != null && !_assetsCleaned) {
      unawaited(_cleanupCurrentRunAssets());
    }

    setState(() {
      _stage = ExtractionUiStage.extracting;
      _statusMessage = 'Uploading photo…';
      _stillAnalyzing = false;
      _errorMessage = null;
      _cleanupNotice = null;
      _partialExtractionNotice = null;
      _currentRunId = null;
      _saveIdempotencyKey = null;
      _assetsCleaned = false;
      _savedItemsByCandidateId.clear();
      _candidateSaveErrorsById.clear();
    });

    _stillAnalyzingTimer?.cancel();
    _stillAnalyzingTimer = Timer(const Duration(seconds: 15), () {
      if (!mounted || _disposed || _stage != ExtractionUiStage.extracting) {
        return;
      }
      setState(() {
        _stillAnalyzing = true;
      });
    });

    if (isGuestUser) {
      await _extractEphemeral(bytes, gen);
      if (!mounted || !account.isCurrent) return;
      return;
    }

    final key = _idempotencyKey ??= newGarmentIdempotencyKey();
    final runId = await _garmentClient.submitGarmentAnalysisBytes(
      bytes,
      filename: _filename ?? 'wardrobe_item.jpg',
      idempotencyKey: key,
    );
    if (!mounted || !account.isCurrent) return;

    if (_disposed || !mounted || gen != _extractionGeneration) {
      if (runId != null && !isGuestUser && AuthSession.isAuthenticated) {
        unawaited(
          _garmentClient
              .cleanupExtractionAssets(runId: runId)
              .catchError((_) => false),
        );
      }
      return;
    }
    if (runId == null) {
      _stillAnalyzingTimer?.cancel();
      if (_garmentClient.lastSubmitErrorCode == 'CONFLICT') {
        _idempotencyKey = null;
      }
      setState(() {
        _stage = ExtractionUiStage.error;
        _errorMessage =
            _garmentClient.lastSubmitError ??
            'Could not upload photo for analysis. Please check your connection.';
      });
      return;
    }

    _currentRunId = runId;
    setState(() => _statusMessage = 'Extracting garments with AI…');
    final run = await _garmentClient.pollGarmentRun(runId: runId);
    if (!mounted || !account.isCurrent) return;

    if (_disposed || !mounted || gen != _extractionGeneration) {
      if (!isGuestUser && AuthSession.isAuthenticated) {
        unawaited(
          _garmentClient
              .cleanupExtractionAssets(runId: runId)
              .catchError((_) => false),
        );
      }
      return;
    }
    _stillAnalyzingTimer?.cancel();
    if (run == null) {
      setState(() {
        _stage = ExtractionUiStage.error;
        _errorMessage =
            _garmentClient.lastPollError ??
            'Garment analysis timed out. Please try again.';
      });
      return;
    }

    if (run.isFailed) {
      setState(() {
        _stage = ExtractionUiStage.error;
        _errorMessage = _failureMessage(run.failureReason);
      });
      return;
    }

    final resultMap = run.result;
    if (resultMap == null) {
      setState(() {
        _stage = ExtractionUiStage.error;
        _errorMessage = 'The analysis result was empty. Please try again.';
      });
      return;
    }

    _handleAnalysisResult(resultMap, runId: runId);
  }

  Future<void> _extractEphemeral(Uint8List bytes, int gen) async {
    final account = _flowAccount;
    final outcome = await _garmentClient.submitGarmentEphemeralBytes(
      bytes,
      filename: _filename ?? 'wardrobe_item.jpg',
    );
    if (!mounted || !account.isCurrent) return;

    if (_disposed || !mounted || gen != _extractionGeneration) return;
    _stillAnalyzingTimer?.cancel();
    final snapshot = outcome.snapshot;
    if (snapshot == null) {
      setState(() {
        _stage = ExtractionUiStage.error;
        _errorMessage = _failureMessage(outcome.failureReason);
      });
      return;
    }

    _handleAnalysisResult(snapshot);
  }

  void _handleAnalysisResult(Map<String, dynamic> resultData, {String? runId}) {
    late final GarmentAnalysisResult result;
    try {
      result = GarmentAnalysisResult.fromJson(resultData);
    } catch (_) {
      setState(() {
        _stage = ExtractionUiStage.error;
        _errorMessage = 'Unable to parse garment details. Please try again.';
      });
      return;
    }

    final rawCandidates = List<GarmentCandidate>.from(result.candidates);
    if (rawCandidates.isEmpty) {
      setState(() {
        _stage = ExtractionUiStage.error;
        _errorMessage =
            'No clothing item was clearly detected in this photo. Please retake with the item centered and in good lighting.';
      });
      return;
    }

    final usedIds = <String>{};
    final candidates = <GarmentCandidate>[];
    for (var i = 0; i < rawCandidates.length; i++) {
      final raw = rawCandidates[i];
      var cid = (raw.id ?? '').trim();
      if (cid.isEmpty || usedIds.contains(cid)) {
        var suffix = i + 1;
        cid = 'cand_$suffix';
        while (usedIds.contains(cid)) {
          suffix++;
          cid = 'cand_$suffix';
        }
      }
      usedIds.add(cid);
      candidates.add(raw.id == cid ? raw : raw.copyWith(id: cid));
    }

    String? partialNotice;
    if (result.partialFailures.isNotEmpty) {
      partialNotice =
          '${result.partialFailures.length} detected region(s) could not be extracted cleanly; review the available garments below.';
    }

    final effectiveRunId = runId ?? result.sourceRunId;
    setState(() {
      _stage = ExtractionUiStage.selection;
      _candidates = candidates;
      _partialExtractionNotice = partialNotice;
      _stillAnalyzing = false;
      _statusMessage = null;
      _idempotencyKey = null;
      if (effectiveRunId != null) {
        _currentRunId = effectiveRunId;
      }
    });

    if (runId != null && !isGuestUser) {
      _loadCandidateCrops(runId, candidates);
    }
  }

  Future<void> _loadCandidateCrops(
    String runId,
    List<GarmentCandidate> candidates,
  ) async {
    final account = _flowAccount;
    for (var i = 0; i < candidates.length; i++) {
      final c = candidates[i];
      if (!c.hasCrop || c.id == null) continue;
      if (_disposed || !mounted || _currentRunId != runId) return;
      final cropBytes = await _garmentClient.fetchCandidateCropBytes(
        runId: runId,
        candidateId: c.id!,
      );
      if (!mounted || !account.isCurrent) return;
      if (_disposed || !mounted || _currentRunId != runId) return;
      setState(() {
        final idx = _candidates.indexWhere((item) => item.id == c.id);
        if (idx != -1) {
          if (cropBytes != null && cropBytes.isNotEmpty) {
            _candidates[idx] = _candidates[idx].copyWith(cropBytes: cropBytes);
          } else {
            _candidates[idx] = _candidates[idx].copyWith(
              cropError:
                  _candidates[idx].cropError ?? 'Crop preview unavailable',
            );
          }
        }
      });
    }
  }

  String _failureMessage(String? reason) {
    switch (reason) {
      case 'no_garment_detected':
        return 'No clothing item was detected in this photo. '
            'Please take a photo where the garment is clearly visible.';
      case 'ambiguous_subject':
        return 'Multiple overlapping garments were difficult to distinguish. '
            'Please photograph one item clearly.';
      case 'low_confidence':
        return 'The photo was too unclear or dimly lit to analyze confidently. '
            'Please retake with better lighting.';
      case 'empty_image':
      case 'invalid_image':
        return 'The selected image is invalid or corrupted. Please choose a valid JPEG, PNG, or WebP photo.';
      case 'oversized_image':
        return 'The image dimensions or file size exceed supported limits. Please choose a smaller photo.';
      case 'unsupported_format':
        return 'Unsupported image format. Please select a JPEG, PNG, or WebP photo.';
      case 'analyzer_timeout':
        return 'The analysis service took too long to reply. Please try again.';
      case 'analyzer_unavailable':
      case 'service_unavailable':
        return 'AI extraction service is currently unavailable. Please try again later.';
      case 'rate_limited':
        return 'Too many extraction requests right now. Please wait a moment and try again.';
      case 'unreachable':
        return 'Could not reach the extraction service. Please check your connection and try again.';
      case 'invalid_analyzer_response':
        return 'The AI service returned an unreadable response. Please try again.';
      default:
        return 'Garment extraction failed. Please try again.';
    }
  }

  void _toggleCandidateSelection(int index) {
    setState(() {
      final current = _candidates[index];
      if (current.isSaved) return;
      _candidates[index] = current.copyWith(isSelected: !current.isSelected);
      _saveIdempotencyKey = null;
    });
  }

  void _inspectCandidate(int index) {
    final candidate = _candidates[index];
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: FansivibeColors.surfaceContainerLow,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) => _CandidateInspectSheet(
        candidate: candidate,
        fallbackPhotoBytes: _imageBytes,
        onToggleSelected: () {
          Navigator.of(ctx).pop();
          _toggleCandidateSelection(index);
        },
        onEdit: () {
          Navigator.of(ctx).pop();
          _editCandidate(index);
        },
      ),
    );
  }

  void _editCandidate(int index) async {
    final candidate = _candidates[index];
    final categoryConfig = AddItemConfig.categoryConfigFor(candidate.category);

    final updated = await showModalBottomSheet<GarmentCandidate>(
      context: context,
      isScrollControlled: true,
      backgroundColor: FansivibeColors.surfaceContainerLow,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) => _CandidateEditSheet(
        candidate: candidate,
        categoryConfig: categoryConfig,
      ),
    );

    if (updated != null && mounted) {
      setState(() {
        final changed = <String>{
          if (candidate.pattern != updated.pattern) 'pattern',
          if (candidate.sleeveType != updated.sleeveType) 'sleeve',
          if (candidate.neckline != updated.neckline) 'neckline',
          if (candidate.length != updated.length) 'length',
          if (candidate.condition != updated.condition) 'condition',
          if (!listEquals(candidate.secondaryColors, updated.secondaryColors))
            'secondaryColors',
        };
        if (changed.isNotEmpty) {
          final corrected = _correctedAttributes.putIfAbsent(
            candidate.id ?? '',
            () => <String>{},
          );
          corrected.addAll(changed);
        }
        _candidates[index] = updated;
        _saveIdempotencyKey = null;
      });
    }
  }

  Future<void> _saveSelectedGarments() async {
    final account = _flowAccount;
    if (_isSaving) return;
    final selectedCandidates = _candidates
        .where((c) => c.isSelected && !c.isSaved)
        .toList();
    if (selectedCandidates.isEmpty) return;
    if (selectedCandidates.any(
      (c) =>
          !GarmentAnalysisResult.categories.contains(c.category) ||
          AddItemConfig.supportedColor(c.color) == null,
    )) {
      setState(
        () => _errorMessage =
            'Review each selected item and choose a supported category and color before saving.',
      );
      return;
    }

    _isSaving = true;
    setState(() {
      _stage = ExtractionUiStage.saving;
      _statusMessage =
          'Saving ${selectedCandidates.length} item(s) to wardrobe…';
      _errorMessage = null;
    });

    final useServerSavePipeline =
        AuthSession.isAuthenticated &&
        !isGuestUser &&
        _currentRunId != null &&
        _repository is WardrobeRepositoryImpl;

    if (useServerSavePipeline) {
      await _saveViaExtractionEndpoint(selectedCandidates);
      if (!mounted || !account.isCurrent) return;
      return;
    }

    await _saveViaRepositoryLoop(selectedCandidates);
    if (!mounted || !account.isCurrent) return;
  }

  String _candidateIdOf(GarmentCandidate candidate) =>
      (candidate.id ?? '').trim();

  Future<void> _saveViaExtractionEndpoint(
    List<GarmentCandidate> selectedCandidates,
  ) async {
    final account = _flowAccount;
    final runId = _currentRunId!;
    var saveKey = _saveIdempotencyKey ??= newGarmentIdempotencyKey();
    var result = await _garmentClient.saveExtractedGarments(
      runId: runId,
      candidates: selectedCandidates,
      idempotencyKey: saveKey,
      correctedAttributeKeysByCandidate: _correctedAttributes,
    );
    if (!mounted || !account.isCurrent) return;

    if (result != null && result.isConflict) {
      saveKey = _saveIdempotencyKey = newGarmentIdempotencyKey();
      result = await _garmentClient.saveExtractedGarments(
        runId: runId,
        candidates: selectedCandidates,
        idempotencyKey: saveKey,
        correctedAttributeKeysByCandidate: _correctedAttributes,
      );
      if (!mounted || !account.isCurrent) return;
    }

    _isSaving = false;
    if (!mounted) return;

    if (result == null) {
      setState(() {
        _stage = ExtractionUiStage.selection;
        _errorMessage = 'Failed to save items to wardrobe. Please try again.';
      });
      return;
    }

    if (result.errorMessage != null && !result.hasSavedItems) {
      setState(() {
        _stage = ExtractionUiStage.selection;
        _errorMessage = result!.errorMessage;
      });
      return;
    }

    final selectedById = <String, GarmentCandidate>{};
    for (final c in selectedCandidates) {
      final cid = _candidateIdOf(c);
      if (cid.isNotEmpty) {
        selectedById[cid] = c;
      }
    }
    final alreadySavedIds = _candidates
        .where((c) => c.isSaved)
        .map(_candidateIdOf)
        .where((id) => id.isNotEmpty)
        .toSet();

    final newlySavedById = <String, WardrobeItemData>{};
    for (final dto in result.savedItems) {
      final candId = (dto.candidateId ?? dto.imageRef?.candidateId)?.trim();
      if (candId == null || candId.isEmpty) {
        continue;
      }
      // Preserve previously saved candidate results; never overwrite on retry.
      if (alreadySavedIds.contains(candId) ||
          _savedItemsByCandidateId.containsKey(candId)) {
        continue;
      }
      final matchingCand = selectedById[candId];
      if (matchingCand == null) {
        continue;
      }
      var uiItem = mapItemDtoToUi(dto);
      final localBytes = matchingCand.cropBytes;
      if (localBytes != null && localBytes.isNotEmpty) {
        final prepared = await prepareWardrobePhoto(localBytes);
        if (!mounted || !account.isCurrent) return;
        uiItem = uiItem.copyWith(imageBytes: prepared ?? localBytes);
      }
      final entry = wardrobeEntryFromItem(uiItem);
      if (LearningService.instance.wardrobe.any((e) => e.id == uiItem.id)) {
        LearningService.instance.updateItem(uiItem.id, entry);
      } else {
        LearningService.instance.addItem(entry);
      }
      newlySavedById[candId] = uiItem;
      _savedItemsByCandidateId[candId] = uiItem;
      _candidateSaveErrorsById.remove(candId);
    }

    if (newlySavedById.isNotEmpty) {
      UserSession.hasSavedWardrobeItem = true;
    }

    if (result.cleanedUpAssets) {
      _assetsCleaned = true;
    }

    if (!mounted || _disposed) return;
    final failedIds = <String>{};
    for (final failure in result.failedItems) {
      final fid = failure.candidateId.trim();
      if (fid.isNotEmpty) {
        failedIds.add(fid);
        _candidateSaveErrorsById[fid] = failure.error;
      }
    }
    final updatedCandidates = _candidates.map((c) {
      if (c.isSaved) {
        return c;
      }
      final cid = _candidateIdOf(c);
      if (newlySavedById.containsKey(cid) && !failedIds.contains(cid)) {
        return c.copyWith(isSelected: false, isSaved: true);
      }
      return c;
    }).toList();

    final hasRemainingSelected = updatedCandidates.any(
      (c) => c.isSelected && !c.isSaved,
    );
    if (result.failedItems.isEmpty &&
        !hasRemainingSelected &&
        _savedItemsByCandidateId.isNotEmpty) {
      _saveIdempotencyKey = null;
      _assetsCleaned = true;
      final orderedSavedItems = _orderedSavedItems(updatedCandidates);
      Navigator.of(context).pop<List<WardrobeItemData>>(orderedSavedItems);
      return;
    }

    final failedNames = result.failedItems.map((f) => f.name).join(', ');
    setState(() {
      _stage = ExtractionUiStage.selection;
      _saveIdempotencyKey = null;
      _candidates = updatedCandidates;
      _errorMessage = newlySavedById.isNotEmpty
          ? 'Saved ${newlySavedById.length} item(s). Failed to save: $failedNames. You can retry saving remaining items.'
          : (failedNames.isNotEmpty
                ? 'Failed to save: $failedNames. Please edit details and try again.'
                : 'Could not verify saved candidates. Please try again.');
    });
  }

  List<WardrobeItemData> _orderedSavedItems(List<GarmentCandidate> candidates) {
    final ordered = candidates
        .map((c) => _savedItemsByCandidateId[_candidateIdOf(c)])
        .whereType<WardrobeItemData>()
        .toList();
    return ordered.isNotEmpty
        ? ordered
        : _savedItemsByCandidateId.values.toList();
  }

  Future<void> _saveViaRepositoryLoop(
    List<GarmentCandidate> selectedCandidates,
  ) async {
    final account = _flowAccount;
    final photoBytes = _imageBytes;
    MediaRef? cloudMediaRef;

    // Authenticated legacy media upload fallback when using direct repository
    if (AuthSession.isAuthenticated &&
        !isGuestUser &&
        photoBytes != null &&
        photoBytes.isNotEmpty) {
      try {
        final detectedMime = detectImageMimeType(photoBytes) ?? 'image/jpeg';
        if (photoBytes.length <= 2 * 1024 * 1024 &&
            (detectedMime == 'image/jpeg' || detectedMime == 'image/webp')) {
          final clientSha = sha256Hex(photoBytes);
          final dims = await getImageDimensions(photoBytes);
          if (!mounted || !account.isCurrent) return;
          final idempotencyKey =
              'ext_${clientSha.substring(0, 16)}_${DateTime.now().millisecondsSinceEpoch}';

          final authRes = await _mediaClient.authorizeUpload(
            clientSizeBytes: photoBytes.length,
            clientSha256: clientSha,
            idempotencyKey: idempotencyKey,
            mimeType: detectedMime,
            clientDeclaredWidth: dims?.$1,
            clientDeclaredHeight: dims?.$2,
          );
          if (!mounted || !account.isCurrent) return;

          if (authRes != null) {
            final uploaded = await _mediaClient.uploadBytesDirect(
              presignedPutUrl: authRes.presignedPutUrl,
              bytes: photoBytes,
              contentType: detectedMime,
            );
            if (!mounted || !account.isCurrent) return;

            if (uploaded) {
              final pubRes = await _mediaClient.completeUpload(
                uploadId: authRes.uploadId,
              );
              if (!mounted || !account.isCurrent) return;
              if (pubRes != null &&
                  (pubRes.status == 'ready' || pubRes.status == 'published')) {
                cloudMediaRef = MediaRef(
                  objectKey: pubRes.canonicalKey,
                  mediaType: pubRes.mediaType,
                  uploadId: pubRes.uploadId,
                  width: pubRes.width,
                  height: pubRes.height,
                  sizeBytes: pubRes.sizeBytes,
                  contentHash: pubRes.sha256,
                );
              }
            }
          }
        }
      } catch (_) {
        // Upload failure does not crash the save; continues
      }
    }

    final savedItems = <WardrobeItemData>[];
    final savedCandidateIds = <String>{};
    final failedCandidates = <GarmentCandidate>[];

    for (final candidate in selectedCandidates) {
      final cid = _candidateIdOf(candidate);
      if (cid.isNotEmpty && _savedItemsByCandidateId.containsKey(cid)) {
        savedCandidateIds.add(cid);
        continue;
      }
      final categoryCode = candidate.category!;
      final colorCode = AddItemConfig.supportedColor(candidate.color)!;
      final rawName = candidate.subcategory?.trim();
      final name = (rawName != null && rawName.isNotEmpty)
          ? rawName
          : '${candidate.color ?? ''} ${candidate.category ?? 'Item'}'.trim();

      MediaRef? provenanceRef;
      if (isGuestUser) {
        final rawBytes = candidate.cropBytes ?? photoBytes;
        provenanceRef = MediaRef(
          objectKey: candidate.cropKey ?? 'local-$cid',
          mediaType:
              (rawBytes == null ? null : detectImageMimeType(rawBytes)) ??
              'image/jpeg',
          sourceRunId: _currentRunId,
          candidateId: cid.isNotEmpty ? cid : null,
          extractionConfidence: candidate.confidence,
        );
      } else if (cloudMediaRef != null) {
        provenanceRef = cloudMediaRef.copyWith(
          sourceRunId: _currentRunId,
          candidateId: cid.isNotEmpty ? cid : null,
          extractionConfidence: candidate.confidence,
        );
      }

      try {
        final rawBytes = candidate.cropBytes ?? photoBytes;
        final prepared = rawBytes != null && rawBytes.isNotEmpty
            ? (await prepareWardrobePhoto(rawBytes) ?? rawBytes)
            : null;
        if (!mounted || !account.isCurrent) return;
        final repository = _repository;
        final created = repository is LocalWardrobeRepository
            ? await repository.createItem(
                name: name,
                category: categoryCode,
                color: colorCode,
                material: candidate.material,
                imageRef: provenanceRef,
                fit: candidate.fit,
                imageBytes: prepared,
              )
            : await repository.createItem(
                name: name,
                category: categoryCode,
                color: colorCode,
                material: candidate.material,
                imageRef: provenanceRef,
                fit: candidate.fit,
              );
        if (!mounted || !account.isCurrent) return;

        if (created != null) {
          var attached = created.copyWith(imageBytes: prepared);
          if (attached.sourceRunId == null &&
              attached.candidateId == null &&
              attached.extractionConfidence == null) {
            attached = attached.copyWith(
              sourceRunId: _currentRunId,
              candidateId: cid.isNotEmpty ? cid : null,
              extractionConfidence: candidate.confidence,
            );
          }
          final entry = wardrobeEntryFromItem(attached);
          if (isGuestUser) {
            // Guest repository already persisted the item.
          } else if (LearningService.instance.wardrobe.any(
            (e) => e.id == attached.id,
          )) {
            LearningService.instance.updateItem(attached.id, entry);
          } else {
            LearningService.instance.addItem(entry);
          }
          savedItems.add(attached);
          if (cid.isNotEmpty) {
            savedCandidateIds.add(cid);
            _savedItemsByCandidateId.putIfAbsent(cid, () => attached);
            _candidateSaveErrorsById.remove(cid);
          }
        } else {
          failedCandidates.add(candidate);
          if (cid.isNotEmpty) {
            _candidateSaveErrorsById[cid] = 'Could not save this item.';
          }
        }
      } catch (_) {
        if (!mounted || !account.isCurrent) return;
        failedCandidates.add(candidate);
        if (cid.isNotEmpty) {
          _candidateSaveErrorsById[cid] = 'Could not save this item.';
        }
      }
    }

    if (savedItems.isNotEmpty) {
      UserSession.hasSavedWardrobeItem = true;
    }

    _isSaving = false;
    if (!mounted || _disposed) return;

    if (failedCandidates.isEmpty &&
        (savedItems.isNotEmpty || _savedItemsByCandidateId.isNotEmpty)) {
      await _cleanupCurrentRunAssets();
      if (!mounted || !account.isCurrent) return;
      if (!mounted || _disposed) return;
      Navigator.of(context).pop<List<WardrobeItemData>>(
        _savedItemsByCandidateId.isNotEmpty
            ? _orderedSavedItems(_candidates)
            : savedItems,
      );
    } else if (savedItems.isNotEmpty && failedCandidates.isNotEmpty) {
      setState(() {
        _stage = ExtractionUiStage.selection;
        // Deselect saved candidates to prevent duplicate saves on retry
        _candidates = _candidates.map((c) {
          if (c.isSaved) return c;
          final cid = _candidateIdOf(c);
          if (savedCandidateIds.contains(cid)) {
            return c.copyWith(isSelected: false, isSaved: true);
          }
          return c;
        }).toList();
        final failedNames = failedCandidates
            .map((c) => c.subcategory ?? c.category ?? 'Item')
            .join(', ');
        _errorMessage =
            'Saved ${savedItems.length} item(s). Failed to save: $failedNames. You can retry saving remaining items.';
      });
    } else {
      setState(() {
        _stage = ExtractionUiStage.selection;
        _errorMessage = 'Failed to save items to wardrobe. Please try again.';
      });
    }
  }

  Future<void> _cancelExtractionInProgress() async {
    _extractionGeneration++;
    _stillAnalyzingTimer?.cancel();
    _garmentClient.cancelPolling();
    await _cleanupCurrentRunAssets(surfaceFailure: true);
    if (!mounted || _disposed) return;
    setState(() {
      _stage = ExtractionUiStage.idle;
      _stillAnalyzing = false;
      _statusMessage = null;
      _errorMessage = null;
      _imageBytes = null;
      _currentRunId = null;
      _idempotencyKey = null;
      _saveIdempotencyKey = null;
      _candidates = [];
      _savedItemsByCandidateId.clear();
      _candidateSaveErrorsById.clear();
    });
  }

  Future<void> _retakePhoto() async {
    _extractionGeneration++;
    _stillAnalyzingTimer?.cancel();
    _garmentClient.cancelPolling();
    await _cleanupCurrentRunAssets(surfaceFailure: true);
    if (!mounted || _disposed) return;
    setState(() {
      _stage = ExtractionUiStage.idle;
      _stillAnalyzing = false;
      _statusMessage = null;
      _imageBytes = null;
      _errorMessage = null;
      _partialExtractionNotice = null;
      _currentRunId = null;
      _idempotencyKey = null;
      _saveIdempotencyKey = null;
      _candidates = [];
      _savedItemsByCandidateId.clear();
      _candidateSaveErrorsById.clear();
    });
  }

  Future<void> _handleExit() async {
    _extractionGeneration++;
    _stillAnalyzingTimer?.cancel();
    _garmentClient.cancelPolling();
    final cleaned = await _cleanupCurrentRunAssets();
    if (!mounted || _disposed) return;
    if (!cleaned) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Could not immediately clean up temporary preview images; they will expire automatically.',
          ),
          behavior: SnackBarBehavior.floating,
        ),
      );
    }
    final savedResult = _savedItemsByCandidateId.isNotEmpty
        ? _orderedSavedItems(_candidates)
        : null;
    Navigator.of(context).pop<List<WardrobeItemData>?>(savedResult);
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      backgroundColor: theme.scaffoldBackgroundColor,
      appBar: AppBar(
        title: const Text('Add via AI Extraction'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_rounded),
          onPressed: _handleExit,
        ),
      ),
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final isWide = maxWidth > 600;
            final contentMaxWidth = isWide ? 540.0 : double.infinity;
            final horizontalPadding = isWide ? 48.0 : 20.0;

            return Center(
              child: ConstrainedBox(
                constraints: BoxConstraints(maxWidth: contentMaxWidth),
                child: Padding(
                  padding: EdgeInsets.symmetric(
                    horizontal: horizontalPadding,
                    vertical: FansivibeSpacing.md,
                  ),
                  child: _buildStageContent(theme),
                ),
              ),
            );
          },
        ),
      ),
    );
  }

  Widget _buildStageContent(ThemeData theme) {
    switch (_stage) {
      case ExtractionUiStage.idle:
        return _buildIdlePickerView(theme);
      case ExtractionUiStage.extracting:
      case ExtractionUiStage.saving:
        return _buildProgressView(theme);
      case ExtractionUiStage.error:
        return _buildErrorView(theme);
      case ExtractionUiStage.selection:
        return _buildCandidateSelectionView(theme);
    }
  }

  Widget _buildIdlePickerView(ThemeData theme) {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        if (_cleanupNotice != null) ...[
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(FansivibeSpacing.sm),
            margin: const EdgeInsets.only(bottom: FansivibeSpacing.md),
            decoration: BoxDecoration(
              color: FansivibeColors.accentGold.withValues(alpha: 0.12),
              borderRadius: FansivibeRadius.smBorder,
              border: Border.all(
                color: FansivibeColors.accentGold.withValues(alpha: 0.35),
              ),
            ),
            child: Text(
              _cleanupNotice!,
              style: theme.textTheme.bodySmall?.copyWith(
                color: FansivibeColors.textPrimary,
              ),
              textAlign: TextAlign.center,
            ),
          ),
        ],
        Icon(
          Icons.auto_awesome_rounded,
          size: 64,
          color: FansivibeColors.accentGold,
        ),
        const SizedBox(height: FansivibeSpacing.lg),
        Text(
          'Extract Garments with AI',
          style: theme.textTheme.headlineSmall?.copyWith(
            fontWeight: FontWeight.bold,
            color: FansivibeColors.textPrimary,
          ),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: FansivibeSpacing.sm),
        Text(
          'Capture or upload a photo of your clothing. Our vision model identifies garments, colors, materials, and categories automatically.',
          style: theme.textTheme.bodyMedium?.copyWith(
            color: FansivibeColors.textSecondary,
          ),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: FansivibeSpacing.xl),
        SizedBox(
          width: double.infinity,
          child: FansiButton.primary(
            label: 'Take Photo',
            icon: Icons.camera_alt_rounded,
            onPressed: _captureWithCamera,
          ),
        ),
        const SizedBox(height: FansivibeSpacing.sm),
        SizedBox(
          width: double.infinity,
          child: FansiButton.secondary(
            label: 'Choose from Gallery',
            icon: Icons.photo_library_rounded,
            onPressed: _pickFromGallery,
          ),
        ),
      ],
    );
  }

  Widget _buildProgressView(ThemeData theme) {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        if (_imageBytes != null) ...[
          ClipRRect(
            borderRadius: FansivibeRadius.baseBorder,
            child: SizedBox(
              width: 140,
              height: 140,
              child: Image.memory(
                _imageBytes!,
                fit: BoxFit.cover,
                errorBuilder: (_, __, ___) => const Center(
                  child: Icon(
                    Icons.image_not_supported_outlined,
                    color: FansivibeColors.textSecondary,
                  ),
                ),
              ),
            ),
          ),
          const SizedBox(height: FansivibeSpacing.xl),
        ],
        const CircularProgressIndicator(color: FansivibeColors.accentGold),
        const SizedBox(height: FansivibeSpacing.lg),
        Text(
          _statusMessage ?? 'Processing…',
          style: theme.textTheme.titleMedium?.copyWith(
            color: FansivibeColors.textPrimary,
            fontWeight: FontWeight.w600,
          ),
        ),
        if (_stillAnalyzing) ...[
          const SizedBox(height: FansivibeSpacing.sm),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 24),
            child: Text(
              'Running local vision model on your hardware. This may take a few moments…',
              style: theme.textTheme.bodySmall?.copyWith(
                color: FansivibeColors.textSecondary,
              ),
              textAlign: TextAlign.center,
            ),
          ),
        ],
        if (_stage == ExtractionUiStage.extracting) ...[
          const SizedBox(height: FansivibeSpacing.xl),
          SizedBox(
            width: double.infinity,
            child: FansiButton.secondary(
              label: 'Cancel Extraction',
              onPressed: _cancelExtractionInProgress,
            ),
          ),
        ],
      ],
    );
  }

  Widget _buildErrorView(ThemeData theme) {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        const Icon(
          Icons.error_outline_rounded,
          size: 56,
          color: FansivibeColors.error,
        ),
        const SizedBox(height: FansivibeSpacing.md),
        Text(
          'Analysis Issue',
          style: theme.textTheme.titleLarge?.copyWith(
            color: FansivibeColors.textPrimary,
            fontWeight: FontWeight.bold,
          ),
        ),
        const SizedBox(height: FansivibeSpacing.sm),
        Text(
          _errorMessage ?? 'An error occurred during extraction.',
          style: theme.textTheme.bodyMedium?.copyWith(
            color: FansivibeColors.textSecondary,
          ),
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: FansivibeSpacing.xl),
        if (_imageBytes != null) ...[
          SizedBox(
            width: double.infinity,
            child: FansiButton.primary(
              label: 'Retry Analysis',
              icon: Icons.refresh_rounded,
              onPressed: () {
                _startExtraction();
              },
            ),
          ),
          const SizedBox(height: FansivibeSpacing.sm),
        ],
        SizedBox(
          width: double.infinity,
          child: _imageBytes != null
              ? FansiButton.secondary(
                  label: 'Try Another Photo',
                  icon: Icons.photo_library_outlined,
                  onPressed: _retakePhoto,
                )
              : FansiButton.primary(
                  label: 'Try Another Photo',
                  icon: Icons.refresh_rounded,
                  onPressed: _retakePhoto,
                ),
        ),
      ],
    );
  }

  Widget _buildCandidateSelectionView(ThemeData theme) {
    final selectedCount = _candidates
        .where((c) => c.isSelected && !c.isSaved)
        .length;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            if (_imageBytes != null)
              ClipRRect(
                borderRadius: FansivibeRadius.smBorder,
                child: SizedBox(
                  width: 52,
                  height: 52,
                  child: Image.memory(
                    _imageBytes!,
                    fit: BoxFit.cover,
                    errorBuilder: (_, __, ___) => const Icon(
                      Icons.image_not_supported_outlined,
                      color: FansivibeColors.textSecondary,
                    ),
                  ),
                ),
              ),
            const SizedBox(width: FansivibeSpacing.md),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Extracted Garments (${_candidates.length})',
                    style: theme.textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.bold,
                      color: FansivibeColors.textPrimary,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    'Inspect items and select which ones to save to your wardrobe.',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: FansivibeColors.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: FansivibeSpacing.md),
        if (isGuestUser) ...[
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(FansivibeSpacing.sm),
            decoration: BoxDecoration(
              color: FansivibeColors.surfaceContainerHigh,
              borderRadius: FansivibeRadius.smBorder,
              border: Border.all(
                color: FansivibeColors.accentGold.withValues(alpha: 0.25),
              ),
            ),
            child: Text(
              'Guest mode: items save locally on this device. Sign in to sync with your cloud wardrobe and access server-cropped previews.',
              style: theme.textTheme.bodySmall?.copyWith(
                color: FansivibeColors.textSecondary,
              ),
            ),
          ),
          const SizedBox(height: FansivibeSpacing.sm),
        ],
        if (_partialExtractionNotice != null) ...[
          Container(
            padding: const EdgeInsets.all(FansivibeSpacing.sm),
            decoration: BoxDecoration(
              color: FansivibeColors.accentGold.withValues(alpha: 0.12),
              borderRadius: FansivibeRadius.smBorder,
              border: Border.all(
                color: FansivibeColors.accentGold.withValues(alpha: 0.35),
              ),
            ),
            child: Text(
              _partialExtractionNotice!,
              style: theme.textTheme.bodySmall?.copyWith(
                color: FansivibeColors.textPrimary,
              ),
            ),
          ),
          const SizedBox(height: FansivibeSpacing.sm),
        ],
        if (_cleanupNotice != null) ...[
          Container(
            padding: const EdgeInsets.all(FansivibeSpacing.sm),
            decoration: BoxDecoration(
              color: FansivibeColors.accentGold.withValues(alpha: 0.12),
              borderRadius: FansivibeRadius.smBorder,
            ),
            child: Text(
              _cleanupNotice!,
              style: theme.textTheme.bodySmall?.copyWith(
                color: FansivibeColors.textPrimary,
              ),
            ),
          ),
          const SizedBox(height: FansivibeSpacing.sm),
        ],
        if (_errorMessage != null) ...[
          Container(
            padding: const EdgeInsets.all(FansivibeSpacing.sm),
            decoration: BoxDecoration(
              color: FansivibeColors.error.withValues(alpha: 0.1),
              borderRadius: FansivibeRadius.smBorder,
            ),
            child: Text(
              _errorMessage!,
              style: theme.textTheme.bodySmall?.copyWith(
                color: FansivibeColors.error,
              ),
            ),
          ),
          const SizedBox(height: FansivibeSpacing.md),
        ],
        Expanded(
          child: ListView.separated(
            physics: const BouncingScrollPhysics(),
            itemCount: _candidates.length,
            separatorBuilder: (_, __) =>
                const SizedBox(height: FansivibeSpacing.sm),
            itemBuilder: (context, index) {
              final candidate = _candidates[index];
              final cid = _candidateIdOf(candidate);
              return _CandidateCard(
                candidate: candidate,
                fallbackPhotoBytes: _imageBytes,
                saveError: cid.isNotEmpty
                    ? _candidateSaveErrorsById[cid]
                    : null,
                onToggle: () => _toggleCandidateSelection(index),
                onInspect: () => _inspectCandidate(index),
                onEdit: () => _editCandidate(index),
              );
            },
          ),
        ),
        const SizedBox(height: FansivibeSpacing.md),
        SizedBox(
          width: double.infinity,
          child: FansiButton.primary(
            label: 'Save Selected to Wardrobe ($selectedCount)',
            icon: Icons.checkroom_rounded,
            onPressed: selectedCount > 0 ? _saveSelectedGarments : null,
          ),
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        Row(
          children: [
            Expanded(
              child: FansiButton.secondary(
                label: 'Retake Photo',
                icon: Icons.camera_alt_outlined,
                onPressed: _retakePhoto,
              ),
            ),
            const SizedBox(width: FansivibeSpacing.sm),
            Expanded(
              child: FansiButton.secondary(
                label: 'Cancel',
                onPressed: _handleExit,
              ),
            ),
          ],
        ),
      ],
    );
  }
}

class _CandidateCard extends StatelessWidget {
  const _CandidateCard({
    required this.candidate,
    required this.onToggle,
    required this.onInspect,
    required this.onEdit,
    this.fallbackPhotoBytes,
    this.saveError,
  });

  final GarmentCandidate candidate;
  final Uint8List? fallbackPhotoBytes;
  final VoidCallback onToggle;
  final VoidCallback onInspect;
  final VoidCallback onEdit;
  final String? saveError;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final categoryLabel = (candidate.category ?? 'Item').toUpperCase();
    final name =
        candidate.subcategory ??
        '${candidate.color ?? ''} ${candidate.category ?? 'Garment'}'.trim();

    return Container(
      decoration: BoxDecoration(
        color: candidate.isSelected
            ? FansivibeColors.primaryContainer
            : FansivibeColors.surfaceContainerLowest,
        borderRadius: FansivibeRadius.baseBorder,
        border: Border.all(
          color: candidate.isSelected
              ? FansivibeColors.primary
              : FansivibeColors.outlineVariant,
        ),
      ),
      child: InkWell(
        onTap: onToggle,
        borderRadius: FansivibeRadius.baseBorder,
        child: Padding(
          padding: const EdgeInsets.all(FansivibeSpacing.md),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Checkbox(
                    value: candidate.isSelected,
                    activeColor: FansivibeColors.primary,
                    onChanged: candidate.isSaved ? null : (_) => onToggle(),
                  ),
                  GestureDetector(
                    onTap: onInspect,
                    child: ClipRRect(
                      borderRadius: FansivibeRadius.smBorder,
                      child: Container(
                        width: 52,
                        height: 52,
                        color: FansivibeColors.surfaceContainerLowest,
                        child:
                            candidate.cropBytes != null ||
                                fallbackPhotoBytes != null
                            ? Image.memory(
                                candidate.cropBytes ?? fallbackPhotoBytes!,
                                fit: BoxFit.contain,
                                errorBuilder: (_, __, ___) => Icon(
                                  Icons.broken_image_outlined,
                                  color: FansivibeColors.textSecondary,
                                  size: 24,
                                ),
                              )
                            : WardrobeIllustration(
                                category: candidate.category ?? '',
                                color: wardrobeSwatchFor(candidate.color ?? ''),
                                type: candidate.subcategory,
                                padding: 4,
                              ),
                      ),
                    ),
                  ),
                  const SizedBox(width: FansivibeSpacing.sm),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          name,
                          style: theme.textTheme.titleSmall?.copyWith(
                            fontWeight: FontWeight.bold,
                            color: FansivibeColors.textPrimary,
                          ),
                        ),
                        Text(
                          candidate.isSaved
                              ? '$categoryLabel • SAVED'
                              : categoryLabel,
                          style: theme.textTheme.labelSmall?.copyWith(
                            color: candidate.isSaved
                                ? FansivibeColors.success
                                : FansivibeColors.accentGold,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.visibility_outlined, size: 20),
                    tooltip: 'Inspect garment',
                    color: FansivibeColors.textSecondary,
                    onPressed: onInspect,
                  ),
                  IconButton(
                    icon: const Icon(Icons.edit_outlined, size: 20),
                    tooltip: 'Edit garment',
                    color: FansivibeColors.textSecondary,
                    onPressed: candidate.isSaved ? null : onEdit,
                  ),
                ],
              ),
              const SizedBox(height: FansivibeSpacing.sm),
              Text(
                candidate.cropBytes != null
                    ? 'Extracted crop · review the detected details.'
                    : fallbackPhotoBytes != null
                    ? 'Original photo · review the detected details.'
                    : 'Illustrative preview · review the detected details.',
                style: theme.textTheme.bodySmall,
              ),
              Wrap(
                spacing: 8,
                runSpacing: 4,
                children: [
                  _MetadataPill(
                    label: 'Color: ${candidate.color ?? 'Not detected'}',
                    icon: Icons.palette_outlined,
                  ),
                  if (candidate.secondaryColors != null &&
                      candidate.secondaryColors!.isNotEmpty)
                    _MetadataPill(
                      label:
                          'Secondary: ${candidate.secondaryColors!.join(", ")}',
                      icon: Icons.color_lens_outlined,
                    ),
                  if (candidate.pattern != null)
                    _MetadataPill(
                      label: 'Pattern: ${candidate.pattern}',
                      icon: Icons.grid_on_rounded,
                    ),
                  if (candidate.material != null)
                    _MetadataPill(
                      label: 'Material: ${candidate.material}',
                      icon: Icons.texture_rounded,
                    ),
                  if (candidate.fit != null)
                    _MetadataPill(
                      label: 'Fit: ${candidate.fit}',
                      icon: Icons.accessibility_new_rounded,
                    ),
                  if (candidate.sleeveType != null)
                    _MetadataPill(
                      label: 'Sleeve: ${candidate.sleeveType}',
                      icon: Icons.straighten_rounded,
                    ),
                  if (candidate.neckline != null)
                    _MetadataPill(
                      label: 'Neckline: ${candidate.neckline}',
                      icon: Icons.face_rounded,
                    ),
                  if (candidate.condition != null)
                    _MetadataPill(
                      label: 'Condition: ${candidate.condition}',
                      icon: Icons.verified_outlined,
                    ),
                  if (candidate.cropError != null &&
                      candidate.cropBytes == null)
                    _MetadataPill(
                      label: candidate.hasSegmentationMask
                          ? 'Crop unavailable'
                          : 'Crop unavailable • no mask',
                      icon: Icons.broken_image_outlined,
                    )
                  else if (candidate.hasCrop)
                    _MetadataPill(
                      label: candidate.hasSegmentationMask
                          ? 'BBox crop'
                          : 'BBox crop • no mask',
                      icon: Icons.crop_rounded,
                    )
                  else if (!candidate.hasSegmentationMask)
                    const _MetadataPill(
                      label: 'Full photo reference',
                      icon: Icons.image_outlined,
                    ),
                  if (candidate.confidence != null)
                    _MetadataPill(
                      label: '${(candidate.confidence! * 100).toInt()}% match',
                      icon: Icons.auto_awesome_rounded,
                      color: FansivibeColors.success,
                    ),
                ],
              ),
              if (saveError != null) ...[
                const SizedBox(height: FansivibeSpacing.xs),
                Text(
                  saveError!,
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: FansivibeColors.error,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ],
              if (candidate.description != null &&
                  candidate.description!.isNotEmpty) ...[
                const SizedBox(height: FansivibeSpacing.xs),
                Text(
                  candidate.description!,
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: FansivibeColors.textSecondary,
                    fontStyle: FontStyle.italic,
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _CandidateInspectSheet extends StatelessWidget {
  const _CandidateInspectSheet({
    required this.candidate,
    required this.fallbackPhotoBytes,
    required this.onToggleSelected,
    required this.onEdit,
  });

  final GarmentCandidate candidate;
  final Uint8List? fallbackPhotoBytes;
  final VoidCallback onToggleSelected;
  final VoidCallback onEdit;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final displayBytes = candidate.cropBytes ?? fallbackPhotoBytes;
    final name =
        candidate.subcategory ??
        '${candidate.color ?? ''} ${candidate.category ?? 'Garment'}'.trim();
    final segReason =
        candidate.segmentation?['reason'] as String? ??
        'Local VLM provides 2D bounding-box crops only; pixel-level segmentation masks are not supported.';

    return Padding(
      padding: const EdgeInsets.all(FansivibeSpacing.lg),
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    name,
                    style: theme.textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.bold,
                      color: FansivibeColors.textPrimary,
                    ),
                  ),
                ),
                IconButton(
                  icon: const Icon(Icons.close_rounded),
                  onPressed: () => Navigator.of(context).pop(),
                ),
              ],
            ),
            const SizedBox(height: FansivibeSpacing.md),
            if (displayBytes != null)
              Center(
                child: ClipRRect(
                  borderRadius: FansivibeRadius.baseBorder,
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxHeight: 220),
                    child: Image.memory(
                      displayBytes,
                      fit: BoxFit.contain,
                      errorBuilder: (_, __, ___) {
                        if (candidate.cropBytes != null &&
                            fallbackPhotoBytes != null) {
                          return Image.memory(
                            fallbackPhotoBytes!,
                            fit: BoxFit.contain,
                            errorBuilder: (_, __, ___) => const Icon(
                              Icons.broken_image_outlined,
                              size: 48,
                              color: FansivibeColors.textSecondary,
                            ),
                          );
                        }
                        return const Icon(
                          Icons.broken_image_outlined,
                          size: 48,
                          color: FansivibeColors.textSecondary,
                        );
                      },
                    ),
                  ),
                ),
              ),
            const SizedBox(height: FansivibeSpacing.md),
            Text(
              candidate.cropBytes != null
                  ? 'Extracted garment crop'
                  : fallbackPhotoBytes != null
                  ? 'Original photo reference'
                  : 'Preview unavailable',
              style: theme.textTheme.bodySmall,
            ),
            const SizedBox(height: FansivibeSpacing.md),
            Text(
              candidate.needsReview
                  ? 'AI estimates · Review before saving'
                  : 'Reviewed by you',
              style: theme.textTheme.bodySmall,
            ),
            const SizedBox(height: FansivibeSpacing.sm),
            const Text(
              'Name, category, color, material and fit can be saved. '
              'Other detected attributes remain in this review only.',
            ),
            _InspectRow('Category', candidate.category ?? 'Not detected'),
            _InspectRow('Subcategory', candidate.subcategory ?? 'Not detected'),
            _InspectRow('Primary Color', candidate.color ?? 'Not detected'),
            if (candidate.secondaryColors != null &&
                candidate.secondaryColors!.isNotEmpty)
              _InspectRow(
                'Secondary Colors',
                candidate.secondaryColors!.join(', '),
              ),
            _InspectRow('Pattern', candidate.pattern ?? 'Not detected'),
            _InspectRow(
              'Material',
              candidate.material != null
                  ? '${candidate.material} (visual estimate)'
                  : 'Not visually determinable',
            ),
            if (candidate.fit != null) _InspectRow('Fit', candidate.fit!),
            if (candidate.sleeveType != null)
              _InspectRow('Sleeve', candidate.sleeveType!),
            if (candidate.neckline != null)
              _InspectRow('Neckline', candidate.neckline!),
            if (candidate.length != null)
              _InspectRow('Length', candidate.length!),
            if (candidate.condition != null)
              _InspectRow('Condition', candidate.condition!),
            ExpansionTile(
              tilePadding: EdgeInsets.zero,
              title: const Text('How this preview was detected'),
              children: [
                Text(
                  candidate.cropBytes != null
                      ? 'Extracted via bounding-box crop. $segReason'
                      : candidate.cropError != null
                      ? 'The original photo is shown. Review the detected details. $segReason'
                      : candidate.hasCrop
                      ? 'Bounding-box crop stored privately. $segReason'
                      : 'No bounding-box crop extracted; showing full photo reference. $segReason',
                  style: theme.textTheme.bodySmall,
                ),
                _InspectRow(
                  'Confidence',
                  candidate.confidence != null
                      ? '${(candidate.confidence! * 100).toInt()}%'
                      : 'Not reported',
                ),
                _InspectRow(
                  'Segmentation Mask',
                  candidate.hasSegmentationMask
                      ? 'Supported'
                      : 'Not supported (crop only)',
                ),
              ],
            ),
            if (candidate.description != null) ...[
              const SizedBox(height: FansivibeSpacing.sm),
              Text(
                candidate.description!,
                style: theme.textTheme.bodySmall?.copyWith(
                  color: FansivibeColors.textSecondary,
                  fontStyle: FontStyle.italic,
                ),
              ),
            ],
            const SizedBox(height: FansivibeSpacing.lg),
            Row(
              children: [
                Expanded(
                  child: FansiButton.secondary(
                    label: 'Edit Details',
                    icon: Icons.edit_outlined,
                    onPressed: candidate.isSaved ? null : onEdit,
                  ),
                ),
                const SizedBox(width: FansivibeSpacing.sm),
                Expanded(
                  child: FansiButton.primary(
                    label: candidate.isSelected ? 'Deselect' : 'Select',
                    onPressed: candidate.isSaved ? null : onToggleSelected,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _InspectRow extends StatelessWidget {
  const _InspectRow(this.label, this.value);

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 130,
            child: Text(
              label,
              style: theme.textTheme.bodySmall?.copyWith(
                color: FansivibeColors.textSecondary,
              ),
            ),
          ),
          Expanded(
            child: Text(
              value,
              style: theme.textTheme.bodySmall?.copyWith(
                color: FansivibeColors.textPrimary,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _MetadataPill extends StatelessWidget {
  const _MetadataPill({required this.label, required this.icon, this.color});

  final String label;
  final IconData icon;
  final Color? color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLowest,
        borderRadius: FansivibeRadius.fullBorder,
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 12, color: color ?? FansivibeColors.textSecondary),
          const SizedBox(width: 4),
          Text(
            label,
            style: TextStyle(
              fontSize: 11,
              color: color ?? FansivibeColors.textSecondary,
            ),
          ),
        ],
      ),
    );
  }
}

class _CandidateEditSheet extends StatefulWidget {
  const _CandidateEditSheet({
    required this.candidate,
    required this.categoryConfig,
  });

  final GarmentCandidate candidate;
  final AddItemCategoryConfig categoryConfig;

  @override
  State<_CandidateEditSheet> createState() => _CandidateEditSheetState();
}

class _CandidateEditSheetState extends State<_CandidateEditSheet> {
  static const List<String> _validCategories = [
    'tops',
    'bottoms',
    'outerwear',
    'footwear',
    'accessories',
  ];

  late final TextEditingController _nameController;
  String? _category;
  String? _color;
  String? _material;
  String? _fit;
  String? _nameError;

  static String? _matchColorOption(String? raw) {
    if (raw == null) return null;
    final clean = raw.trim().toLowerCase().replaceAll('_', ' ');
    for (final c in AddItemConfig.colors) {
      if (c.name.toLowerCase() == clean) return c.name;
    }
    return null;
  }

  @override
  void initState() {
    super.initState();
    _nameController = TextEditingController(
      text: widget.candidate.subcategory ?? widget.candidate.category ?? 'Item',
    );
    final rawCat = widget.candidate.category;
    _category = _validCategories.contains(rawCat) ? rawCat : null;
    final candColor = widget.candidate.color;
    if (candColor != null && candColor.trim().isNotEmpty) {
      final cleanColor = candColor.trim().toLowerCase().replaceAll('_', ' ');
      final exact = AddItemConfig.colors.where(
        (c) => c.name.toLowerCase() == cleanColor,
      );
      _color = exact.isNotEmpty ? exact.first.name : candColor;
    } else {
      _color = null;
    }
    final candMat = widget.candidate.material;
    if (candMat != null) {
      final cleanMat = candMat.trim().toLowerCase().replaceAll('_', ' ');
      final match = AddItemConfig.textures.where(
        (t) => t.name.toLowerCase() == cleanMat,
      );
      _material = match.isNotEmpty ? match.first.name : candMat;
    }
    final candFit = widget.candidate.fit;
    if (candFit != null) {
      final match = AddItemConfig.fitOptions.where(
        (f) => f.toLowerCase() == candFit.toLowerCase(),
      );
      _fit = match.isNotEmpty ? match.first : candFit;
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Padding(
      padding: EdgeInsets.only(
        top: FansivibeSpacing.lg,
        left: FansivibeSpacing.lg,
        right: FansivibeSpacing.lg,
        bottom: MediaQuery.of(context).viewInsets.bottom + FansivibeSpacing.lg,
      ),
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Edit Candidate Details',
              style: theme.textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.bold,
                color: FansivibeColors.textPrimary,
              ),
            ),
            const SizedBox(height: FansivibeSpacing.md),
            TextField(
              controller: _nameController,
              onChanged: (_) {
                if (_nameError != null) {
                  setState(() => _nameError = null);
                }
              },
              decoration: InputDecoration(
                labelText: 'Item Name',
                errorText: _nameError,
                border: const OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: FansivibeSpacing.md),
            DropdownButtonFormField<String>(
              initialValue: _category,
              decoration: const InputDecoration(
                labelText: 'Category',
                border: OutlineInputBorder(),
              ),
              items: const [
                DropdownMenuItem(value: 'tops', child: Text('Tops')),
                DropdownMenuItem(value: 'bottoms', child: Text('Bottoms')),
                DropdownMenuItem(value: 'one_piece', child: Text('One-piece')),
                DropdownMenuItem(value: 'outerwear', child: Text('Outerwear')),
                DropdownMenuItem(value: 'footwear', child: Text('Footwear')),
                DropdownMenuItem(
                  value: 'accessories',
                  child: Text('Accessories'),
                ),
              ],
              onChanged: (val) {
                if (val != null) setState(() => _category = val);
              },
            ),
            const SizedBox(height: FansivibeSpacing.md),
            DropdownButtonFormField<String>(
              initialValue: AddItemConfig.colors.any((c) => c.name == _color)
                  ? _color
                  : _matchColorOption(_color),
              decoration: const InputDecoration(
                labelText: 'Color',
                border: OutlineInputBorder(),
              ),
              items: AddItemConfig.colors
                  .map(
                    (c) => DropdownMenuItem(value: c.name, child: Text(c.name)),
                  )
                  .toList(),
              onChanged: (val) {
                if (val != null) setState(() => _color = val);
              },
            ),
            const SizedBox(height: FansivibeSpacing.md),
            DropdownButtonFormField<String>(
              initialValue:
                  AddItemConfig.textures.any((t) => t.name == _material)
                  ? _material
                  : null,
              decoration: const InputDecoration(
                labelText: 'Material',
                border: OutlineInputBorder(),
              ),
              items: AddItemConfig.textures
                  .map(
                    (t) => DropdownMenuItem(value: t.name, child: Text(t.name)),
                  )
                  .toList(),
              onChanged: (val) {
                if (val != null) setState(() => _material = val);
              },
            ),
            const SizedBox(height: FansivibeSpacing.md),
            DropdownButtonFormField<String>(
              initialValue: AddItemConfig.fitOptions.contains(_fit)
                  ? _fit
                  : null,
              decoration: const InputDecoration(
                labelText: 'Fit',
                border: OutlineInputBorder(),
              ),
              items: AddItemConfig.fitOptions
                  .map((f) => DropdownMenuItem(value: f, child: Text(f)))
                  .toList(),
              onChanged: (val) {
                if (val != null) setState(() => _fit = val);
              },
            ),
            const SizedBox(height: FansivibeSpacing.lg),
            SizedBox(
              width: double.infinity,
              child: FansiButton.primary(
                label: 'Done',
                onPressed: () {
                  if (_category == null) {
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(
                        content: Text('Choose a category before confirming.'),
                      ),
                    );
                    return;
                  }
                  if (AddItemConfig.supportedColor(_color) == null) {
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(
                        content: Text(
                          'Choose a supported color before confirming.',
                        ),
                      ),
                    );
                    return;
                  }
                  final trimmedName = _nameController.text.trim();
                  if (trimmedName.isEmpty) {
                    setState(() => _nameError = 'Please enter an item name.');
                    return;
                  }
                  final updated = widget.candidate.copyWith(
                    needsReview: false,
                    subcategory: trimmedName,
                    category: _category,
                    color: _color,
                    material: _material,
                    fit: _fit,
                  );
                  Navigator.of(context).pop(updated);
                },
              ),
            ),
          ],
        ),
      ),
    );
  }
}
