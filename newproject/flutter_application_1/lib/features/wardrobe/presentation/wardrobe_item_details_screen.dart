import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:image_picker/image_picker.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/media/data/media_client.dart';
import 'package:fansivibe/features/media/domain/image_pipeline.dart';
import 'package:fansivibe/features/media/domain/original_file_manager.dart';
import 'package:fansivibe/features/media/presentation/wardrobe_cache_manager.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_api_models.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_item_notes.dart';
import 'package:fansivibe/features/wardrobe/presentation/wardrobe_item_coach.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_client.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_item_photo.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_repository.dart';
import 'package:fansivibe/features/wardrobe/domain/wardrobe_styling_context.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/data/local_wardrobe_repository.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/features/wardrobe/presentation/widgets/wardrobe_widgets.dart';
import 'package:fansivibe/shared/components/fansi_image_well.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_models.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_panel.dart';
import 'package:fansivibe/shared/aesthetic_guidance/aesthetic_guidance_service.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_models.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_panel.dart';
import 'package:fansivibe/shared/color_guidance/color_guidance_service.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_models.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_panel.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_models.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_panel.dart';
import 'package:fansivibe/shared/trend_intelligence/trend_intelligence_service.dart';
import 'package:fansivibe/shared/garment_guidance/garment_guidance_service.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_models.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_panel.dart';
import 'package:fansivibe/shared/outfit_guidance/outfit_guidance_service.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_models.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_panel.dart';
import 'package:fansivibe/shared/occasion_guidance/occasion_guidance_service.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

/// Strict backend-UUID gate for wear capture (DEC-012, §10.2).
///
/// Backend wardrobe IDs are server-generated UUIDs; local/mock catalog
/// IDs ("1"–"24") never match. Only a strict match enables capture — no
/// heuristic mapping, no invented UUIDs, no local-ID translation. A UUID
/// the backend no longer owns (deleted/unknown item) still passes this
/// client-side gate and resolves server-side (404 → safe retry message);
/// the server stays authoritative for everything else (422/409).
final RegExp _backendUuidPattern = RegExp(
  r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-'
  r'[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$',
);

bool _isBackendUuid(String id) => _backendUuidPattern.hasMatch(id);

/// The Wardrobe Item Details screen (WARDROBE-004).
class WardrobeItemDetailsScreen extends StatefulWidget {
  const WardrobeItemDetailsScreen({
    required this.itemId,
    this.item,
    this.repository,
    this.profileRepository,
    this.mediaClient,
    this.photoGalleryPick,
    this.cacheManager,
    this.colorGuidanceServiceFactory,
    this.garmentGuidanceServiceFactory,
    this.outfitGuidanceServiceFactory,
    this.aestheticGuidanceServiceFactory,
    this.occasionGuidanceServiceFactory,
    this.trendIntelligenceServiceFactory,
    super.key,
  });

  final String itemId;
  final WardrobeItemData? item;
  final WardrobeRepository? repository;
  final UserProfileRepository? profileRepository;
  final MediaClient? mediaClient;
  final Future<XFile?> Function(ImageSource source)? photoGalleryPick;
  final WardrobeCacheManager? cacheManager;

  /// Optional color-guidance service factory. Production supplies none; the
  /// K9.3 synthetic contract stays hidden until it is customer-eligible.
  final ColorGuidanceService Function()? colorGuidanceServiceFactory;
  final GarmentGuidanceService Function()? garmentGuidanceServiceFactory;
  final OutfitGuidanceService Function()? outfitGuidanceServiceFactory;
  final AestheticGuidanceService Function()? aestheticGuidanceServiceFactory;

  /// Optional K13 occasion-guidance service factory. Production supplies none.
  final OccasionGuidanceService Function()? occasionGuidanceServiceFactory;

  /// Optional K14.3 trend-intelligence service factory. Production supplies none.
  final TrendIntelligenceService Function()? trendIntelligenceServiceFactory;

  @override
  State<WardrobeItemDetailsScreen> createState() =>
      _WardrobeItemDetailsScreenState();
}

class _WardrobeItemDetailsScreenState extends State<WardrobeItemDetailsScreen> {
  late WardrobeRepository _repository;
  late final MediaClient _mediaClient;
  late final WardrobeCacheManager _cacheManager;
  ColorGuidanceService? _colorGuidanceService;
  GarmentGuidanceService? _garmentGuidanceService;
  OutfitGuidanceService? _outfitGuidanceService;
  AestheticGuidanceService? _aestheticGuidanceService;
  OccasionGuidanceService? _occasionGuidanceService;
  TrendIntelligenceService? _trendIntelligenceService;
  OccasionAvailabilityState? _occasionAvailability;
  WardrobeItemData? _item;
  bool _isLoading = true;
  int _itemGeneration = 0;
  bool _itemLoadFailed = false;
  bool _isEditing = false;
  bool _isSaving = false;
  bool _isDeleting = false;
  bool _isLoggingWear = false;
  // Idempotency key for the current logical wear action (STEP 17.5).
  // Created on the first tap, retained across explicit user retries of
  // the SAME action so a lost response replays instead of duplicating,
  // cleared on success so the next tap starts a fresh logical action.
  String? _wearIdempotencyKey;
  final _formKey = GlobalKey<FormState>();
  String? _newName;
  String? _newCategory;
  String? _newColor;
  String? _newMaterial;
  String? _newFit;
  String? _newFitConfidenceText;
  bool? _newFavorite;
  Uint8List? _pendingPhotoBytes;
  bool _pendingPhotoRemoved = false;

  @override
  void initState() {
    super.initState();
    _mediaClient =
        widget.mediaClient ?? MediaClient(client: WardrobeSessionHttpClient());
    _cacheManager = widget.cacheManager ?? WardrobeCacheManager.instance;
    _colorGuidanceService = widget.colorGuidanceServiceFactory?.call();
    _garmentGuidanceService = widget.garmentGuidanceServiceFactory?.call();
    _outfitGuidanceService = widget.outfitGuidanceServiceFactory?.call();
    _aestheticGuidanceService = widget.aestheticGuidanceServiceFactory?.call();
    _occasionGuidanceService = widget.occasionGuidanceServiceFactory?.call();
    _trendIntelligenceService = widget.trendIntelligenceServiceFactory?.call();
    // Signed-out screens read/edit/delete through the local repository —
    // same screen, zero API calls. Injected fakes without savedLocally keep
    // exercising the authenticated backend path (per guest_mode.dart contract).
    if (isGuestUser ||
        (!AuthSession.isAuthenticated && widget.repository == null)) {
      _repository = LocalWardrobeRepository();
    } else {
      _repository = widget.repository ?? WardrobeRepositoryImpl();
    }
    _loadItem();
    // The data source is session-derived: re-resolve it when the
    // session flips under this mounted route.
    AuthSession.authVersion.addListener(_onAuthChanged);
  }

  void _onAuthChanged() {
    if (!mounted) return;
    if (isGuestUser ||
        (!AuthSession.isAuthenticated && widget.repository == null)) {
      _repository = LocalWardrobeRepository();
    } else {
      _repository = widget.repository ?? WardrobeRepositoryImpl();
    }
    setState(() {
      _item = null;
      _isLoading = true;
      _isEditing = false;
      _isSaving = false;
      _isDeleting = false;
      _isLoggingWear = false;
      _wearIdempotencyKey = null;
      _pendingPhotoBytes = null;
      _pendingPhotoRemoved = false;
    });
    _loadItem();
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_onAuthChanged);
    if (widget.mediaClient == null) {
      _mediaClient.dispose();
    }
    _colorGuidanceService?.dispose();
    _garmentGuidanceService?.dispose();
    _outfitGuidanceService?.dispose();
    _aestheticGuidanceService?.dispose();
    _occasionGuidanceService?.dispose();
    _trendIntelligenceService?.dispose();
    super.dispose();
  }

  bool _hasPhoto(WardrobeItemData item) =>
      (item.imageBytes != null && item.imageBytes!.isNotEmpty) ||
      (item.imageUrl != null && item.imageUrl!.isNotEmpty) ||
      item.imageRef != null ||
      (item.localOriginalPath != null && item.localOriginalPath!.isNotEmpty);

  void _syncDraftFields(WardrobeItemData item) {
    _newName = item.name;
    _newCategory = item.category;
    _newColor = item.color;
    _newMaterial = item.material;
    _newFit = item.fit;
    _newFitConfidenceText = item.fitConfidence?.toString();
    _newFavorite = item.isFavorite;
    _pendingPhotoBytes = null;
    _pendingPhotoRemoved = false;
  }

  Future<void> _loadItem() async {
    final account = WardrobeAccountScope.capture();
    final generation = ++_itemGeneration;
    WardrobeItemData? item;
    try {
      item = await _repository.getItem(itemId: widget.itemId);
    } catch (_) {
      item = null;
    }
    if (!mounted || !account.isCurrent || generation != _itemGeneration) return;
    setState(() {
      // A null result can also represent an unavailable backend.
      final resolved = item == null ? null : attachLocalPhoto(item);
      _itemLoadFailed = resolved == null;
      _item = resolved;
      _isLoading = false;
      _isLoggingWear = false;
      _wearIdempotencyKey = null;
      if (resolved != null) {
        _syncDraftFields(resolved);
      }
    });
  }

  void _toggleEdit() {
    if (_isSaving) return;
    if (!_isEditing) {
      final current = _item;
      if (current != null) {
        _syncDraftFields(current);
      }
      setState(() {
        _isEditing = true;
      });
    } else {
      _saveChanges();
    }
  }

  Future<void> _toggleFavoriteFromDetails() async {
    final account = WardrobeAccountScope.capture();
    final current = _item;
    if (current == null || _isSaving) return;
    setState(() => _isSaving = true);
    try {
      final updated = await _repository.updateItemDetails(
        itemId: current.id,
        isFavorite: !current.isFavorite,
      );
      if (!mounted || !account.isCurrent) return;
      if (updated == null) {
        _showErrorSnackBar('Failed to update favorite. Please retry.');
        return;
      }
      final effective = current.copyWith(isFavorite: updated.isFavorite);
      setState(() {
        _item = effective;
        _syncDraftFields(effective);
      });
      if (!effective.id.startsWith('local-')) {
        LearningService.instance.updateItem(
          effective.id,
          wardrobeEntryFromItem(effective),
        );
      }
    } catch (_) {
      if (mounted && account.isCurrent) {
        _showErrorSnackBar('Failed to update favorite. Please retry.');
      }
    } finally {
      if (mounted && account.isCurrent) setState(() => _isSaving = false);
    }
  }

  Future<void> _toggleRecommendationExclusion() async {
    final item = _item;
    if (item == null ||
        !AuthSession.isAuthenticated ||
        isGuestUser ||
        !_isBackendUuid(item.id)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Sign in to manage this saved item exclusion.')),
      );
      return;
    }
    final profileRepository =
        widget.profileRepository ?? UserProfileRepositoryImpl();
    final profile = await profileRepository.fetchProfile(forceRefresh: true);
    if (profile == null || !profile.hasServerVersion) return;
    final exclusions = profile.preferences['recommendationExclusions'];
    final values = exclusions is Map ? exclusions['wardrobeItemIds'] : null;
    final ids = values is List ? values.whereType<String>().toSet() : <String>{};
    final wasExcluded = ids.remove(item.id);
    if (!wasExcluded) ids.add(item.id);
    final updated = await profileRepository.updatePreferenceFields({
      'expectedVersion': profile.version,
      'recommendationExclusions': {
        'wardrobeItemIds': ids.toList()..sort(),
        if (exclusions is Map && exclusions['catalogItemIds'] is List)
          'catalogItemIds': exclusions['catalogItemIds'],
      },
    });
    if (updated != null && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(
        content: Text(
          wasExcluded
              ? 'Item can appear in recommendations again.'
              : 'Item excluded from recommendations.',
        ),
      ));
    }
  }

  void _showErrorSnackBar(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8.0)),
      ),
    );
  }

  void _invalidateItemCache(WardrobeItemData item) {
    final keys = <String?>{
      item.imageRef?.contentHash,
      item.imageRef?.objectKey,
      item.id,
    };
    for (final key in keys) {
      if (key != null && key.isNotEmpty) {
        _cacheManager.invalidate(key);
      }
    }
  }

  Future<void> _pickReplacementPhoto() async {
    final account = WardrobeAccountScope.capture();
    if (_isSaving) return;
    final picker =
        widget.photoGalleryPick ??
        (source) => ImagePicker().pickImage(source: source);
    try {
      final picked = await picker(ImageSource.gallery);
      if (!mounted || !account.isCurrent) return;
      if (picked == null || !mounted) return;
      final bytes = await picked.readAsBytes();
      if (!mounted || !account.isCurrent) return;
      if (!mounted) return;
      if (bytes.isEmpty) {
        _showErrorSnackBar('Selected image is empty. Please choose another.');
        return;
      }
      setState(() {
        _pendingPhotoBytes = bytes;
        _pendingPhotoRemoved = false;
      });
    } catch (_) {
      _showErrorSnackBar('Could not load selected image. Please try again.');
    }
  }

  void _removePhotoDraft() {
    if (_isSaving) return;
    setState(() {
      _pendingPhotoBytes = null;
      _pendingPhotoRemoved = true;
    });
  }

  Future<void> _saveChanges() async {
    final account = WardrobeAccountScope.capture();
    if (_isSaving) return;
    if (!(_formKey.currentState?.validate() ?? false)) {
      return;
    }

    final current = _item;
    if (current == null) return;

    final nameChanged = _newName != current.name;
    final categoryChanged = _newCategory != current.category;
    final colorChanged = _newColor != current.color;
    final materialChanged = _newMaterial != current.material;
    final clearMaterial = materialChanged && _newMaterial == null;
    final fitChanged = _newFit != current.fit;
    final clearFit = fitChanged && _newFit == null;
    final rawFitConfidence = _newFitConfidenceText?.trim();
    final parsedFitConfidence =
        (rawFitConfidence == null || rawFitConfidence.isEmpty)
        ? null
        : double.tryParse(rawFitConfidence);
    final fitConfidenceChanged = parsedFitConfidence != current.fitConfidence;
    final favoriteChanged = _newFavorite != current.isFavorite;
    final photoReplaced =
        _pendingPhotoBytes != null && _pendingPhotoBytes!.isNotEmpty;
    final photoRemoved = _pendingPhotoRemoved && !photoReplaced;

    if (!nameChanged &&
        !categoryChanged &&
        !colorChanged &&
        !materialChanged &&
        !fitChanged &&
        !fitConfidenceChanged &&
        !favoriteChanged &&
        !photoReplaced &&
        !photoRemoved) {
      setState(() {
        _isEditing = false;
      });
      return;
    }

    setState(() {
      _isSaving = true;
    });

    Uint8List? preparedPhotoBytes;
    String? newLocalOriginalPath;
    MediaRef? newImageRef;

    try {
      if (photoReplaced) {
        preparedPhotoBytes = await prepareWardrobePhoto(_pendingPhotoBytes);
        if (!mounted || !account.isCurrent) return;
        if (!mounted) return;

        final uploadBytes = _pendingPhotoBytes!;
        if (AuthSession.isAuthenticated && !isGuestUser) {
          final detectedMime = detectImageMimeType(uploadBytes);
          if (uploadBytes.length > 2 * 1024 * 1024 ||
              (detectedMime != 'image/jpeg' && detectedMime != 'image/webp')) {
            setState(() {
              _isSaving = false;
            });
            _showErrorSnackBar(
              'Please choose a JPEG or WebP image under 2 MB.',
            );
            return;
          }

          final clientSha = sha256Hex(uploadBytes);
          final dims = await getImageDimensions(uploadBytes);
          if (!mounted || !account.isCurrent) return;
          final idempotencyKey =
              'edit_${widget.itemId}_${clientSha.substring(0, 16)}_${DateTime.now().millisecondsSinceEpoch}';

          final authRes = await _mediaClient.authorizeUpload(
            clientSizeBytes: uploadBytes.length,
            clientSha256: clientSha,
            idempotencyKey: idempotencyKey,
            mimeType: detectedMime!,
            clientDeclaredWidth: dims?.$1,
            clientDeclaredHeight: dims?.$2,
          );
          if (!mounted || !account.isCurrent) return;
          if (authRes == null) {
            if (!mounted) return;
            setState(() {
              _isSaving = false;
            });
            _showErrorSnackBar(
              'Failed to upload replacement photo. Please try again.',
            );
            return;
          }

          final uploaded = await _mediaClient.uploadBytesDirect(
            presignedPutUrl: authRes.presignedPutUrl,
            bytes: uploadBytes,
            contentType: detectedMime,
          );
          if (!mounted || !account.isCurrent) return;
          if (!uploaded) {
            if (!mounted) return;
            setState(() {
              _isSaving = false;
            });
            _showErrorSnackBar(
              'Failed to upload replacement photo. Please try again.',
            );
            return;
          }

          final pubRes = await _mediaClient.completeUpload(
            uploadId: authRes.uploadId,
          );
          if (!mounted || !account.isCurrent) return;
          if (pubRes == null || !pubRes.isReady) {
            if (!mounted) return;
            setState(() {
              _isSaving = false;
            });
            _showErrorSnackBar(
              'Failed to publish replacement photo. Please try again.',
            );
            return;
          }

          newImageRef = MediaRef(
            objectKey: pubRes.canonicalKey,
            mediaType: pubRes.mediaType,
            uploadId: pubRes.uploadId,
            width: pubRes.width,
            height: pubRes.height,
            sizeBytes: pubRes.sizeBytes,
            contentHash: pubRes.sha256,
            sourceRunId: current.sourceRunId ?? current.imageRef?.sourceRunId,
            candidateId: current.candidateId ?? current.imageRef?.candidateId,
            extractionConfidence:
                current.extractionConfidence ??
                current.imageRef?.extractionConfidence,
          );
        }

        if (preparedPhotoBytes != null && preparedPhotoBytes.isNotEmpty) {
          newLocalOriginalPath = await OriginalFileManager.instance
              .saveOriginal(idOrHash: '', bytes: preparedPhotoBytes);
          if (!mounted || !account.isCurrent) return;
        }
      }

      final updatedItem = await _repository.updateItemDetails(
        itemId: widget.itemId,
        name: nameChanged ? _newName : null,
        category: categoryChanged ? _newCategory : null,
        color: colorChanged ? _newColor : null,
        material: (materialChanged && !clearMaterial) ? _newMaterial : null,
        clearMaterial: clearMaterial,
        isFavorite: favoriteChanged ? _newFavorite : null,
        fit: (fitChanged && !clearFit) ? _newFit : null,
        clearFit: clearFit,
        fitConfidence: fitConfidenceChanged ? parsedFitConfidence : null,
        imageRef: newImageRef,
        clearImageRef: photoRemoved,
        imageBytes: preparedPhotoBytes,
      );
      if (!mounted || !account.isCurrent) return;

      if (!mounted) return;

      if (updatedItem != null) {
        _itemGeneration++;
        if (photoReplaced || photoRemoved) {
          _invalidateItemCache(current);
        }

        final effectiveUpdated = updatedItem.copyWith(
          imageBytes: photoRemoved
              ? null
              : (preparedPhotoBytes ??
                    updatedItem.imageBytes ??
                    current.imageBytes),
          clearImageBytes: photoRemoved,
          localOriginalPath: photoRemoved
              ? null
              : (newLocalOriginalPath ??
                    updatedItem.localOriginalPath ??
                    current.localOriginalPath),
          clearLocalOriginalPath: photoRemoved,
          imageRef: photoRemoved
              ? null
              : (updatedItem.imageRef ?? newImageRef ?? current.imageRef),
          clearImageRef: photoRemoved,
          imageUrl: photoRemoved
              ? null
              : (photoReplaced
                    ? (updatedItem.imageUrl ??
                          updatedItem.imageRef?.downloadUrl ??
                          updatedItem.imageRef?.url)
                    : (updatedItem.imageUrl ?? current.imageUrl)),
          clearImageUrl: photoRemoved,
          fitConfidence: fitConfidenceChanged
              ? (updatedItem.fitConfidence ??
                    parsedFitConfidence ??
                    current.fitConfidence)
              : (updatedItem.fitConfidence ?? current.fitConfidence),
          sourceRunId: updatedItem.sourceRunId ?? current.sourceRunId,
          candidateId: updatedItem.candidateId ?? current.candidateId,
          extractionConfidence:
              updatedItem.extractionConfidence ?? current.extractionConfidence,
          createdAt: updatedItem.createdAt ?? current.createdAt,
          updatedAt: updatedItem.updatedAt ?? current.updatedAt,
        );

        setState(() {
          _item = effectiveUpdated;
          _syncDraftFields(effectiveUpdated);
          _isEditing = false;
          _isSaving = false;
        });

        if (!effectiveUpdated.id.startsWith('local-')) {
          LearningService.instance.updateItem(
            effectiveUpdated.id,
            wardrobeEntryFromItem(effectiveUpdated, clearImage: photoRemoved),
          );
        }
      } else {
        setState(() {
          _isSaving = false;
        });
        _showErrorSnackBar('Failed to save changes. Please try again.');
      }
    } catch (e) {
      if (!mounted || !account.isCurrent) return;
      setState(() {
        _isSaving = false;
      });
      _showErrorSnackBar(
        'Failed to save changes. Please check your connection and try again.',
      );
    }
  }

  static const _attributeLabels = {
    'pattern': 'Pattern',
    'sleeve': 'Sleeve',
    'neckline': 'Neckline',
    'length': 'Length',
    'condition': 'Condition',
    'secondaryColors': 'Secondary colors',
  };

  bool _hasRecordedDetails(WardrobeItemData item) =>
      _attributeEntries(item).isNotEmpty ||
      (item.secondaryCategories?.isNotEmpty ?? false);

  List<MapEntry<String, dynamic>> _attributeEntries(WardrobeItemData item) =>
      (item.attributes ?? const {}).entries
          .where((entry) => entry.key != 'version')
          .toList();

  String _attributeDisplay(dynamic entry) {
    final value = entry is Map ? entry['value'] : null;
    if (value is List) return value.join(', ');
    return value?.toString() ?? 'Unknown';
  }

  String _attributeSource(dynamic entry) {
    final source = entry is Map ? entry['source'] : null;
    switch (source) {
      case 'ai_estimated':
        return 'AI estimate';
      case 'customer_provided':
        return 'you provided';
      case 'customer_confirmed':
        return 'you confirmed';
      default:
        return 'unknown';
    }
  }

  String? _attributeRawValue(dynamic entry) {
    final value = entry is Map ? entry['value'] : null;
    if (value is List) return value.join(', ');
    return value?.toString();
  }

  Future<void> _editAttribute(String key, String? current) async {
    final controller = TextEditingController(text: current ?? '');
    final action = await showDialog<String>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: Text('Correct ${_attributeLabels[key] ?? key}'),
        content: TextField(
          controller: controller,
          decoration: const InputDecoration(
            labelText: 'Value',
            hintText: 'Leave empty to clear',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop('clear'),
            child: const Text('Clear'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop('save'),
            child: const Text('Save'),
          ),
        ],
      ),
    );
    if (!mounted || action == null) return;
    final value = controller.text.trim();
    if (action == 'save' && value.isEmpty) return;
    final store = _repository;
    if (store is! WardrobeAttributeStore) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Attributes are unavailable for this item.')),
      );
      return;
    }
    final Object? entryValue;
    if (action == 'clear') {
      entryValue = null;
    } else if (key == 'secondaryColors') {
      entryValue = value
          .split(',')
          .map((part) => part.trim())
          .where((part) => part.isNotEmpty)
          .toList();
    } else {
      entryValue = value;
    }
    final updated = await (store as WardrobeAttributeStore).updateGarmentMetadata(
      itemId: widget.itemId,
      attributes: {
        'version': 1,
        key: {
          'value': entryValue,
          'source': action == 'clear' ? 'unknown' : 'customer_confirmed',
          'confidence': null,
        },
      },
    );
    if (!mounted) return;
    if (updated != null) setState(() => _item = updated);
  }

  Future<void> _editClassifications(WardrobeItemData item) async {
    final store = _repository;
    if (store is! WardrobeAttributeStore) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Classifications are unavailable for this item.'),
        ),
      );
      return;
    }
    final selected = {...?item.secondaryCategories};
    final result = await showDialog<List<String>>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: const Text('Classifications'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                for (final config in AddItemConfig.categories)
                  if (config.wardrobeCategoryId != item.category)
                    CheckboxListTile(
                      value: selected.contains(config.wardrobeCategoryId),
                      title: Text(config.name),
                      onChanged: (checked) => setDialogState(() {
                        if (checked == true) {
                          if (selected.length < 5) {
                            selected.add(config.wardrobeCategoryId);
                          }
                        } else {
                          selected.remove(config.wardrobeCategoryId);
                        }
                      }),
                    ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () =>
                  Navigator.of(dialogContext).pop(selected.toList()),
              child: const Text('Save'),
            ),
          ],
        ),
      ),
    );
    if (!mounted || result == null) return;
    final updated = await (store as WardrobeAttributeStore).updateGarmentMetadata(
      itemId: widget.itemId,
      secondaryCategories: result,
    );
    if (!mounted) return;
    if (updated != null) setState(() => _item = updated);
  }

  Future<void> _deleteItem() async {
    final account = WardrobeAccountScope.capture();
    // Phase 2.1 guests delete on-device through the local repository —
    // no prompt, no backend call.
    if (_isDeleting) return;

    final itemId = widget.itemId;
    final impact = _repository is WardrobeDeletionImpactSource
        ? await (_repository as WardrobeDeletionImpactSource).getDeletionImpact(
            itemId: itemId,
          )
        : null;
    if (!mounted || !account.isCurrent) return;
    final savedCount = impact?['savedOutfitCount'];
    final wearCount = impact?['wearRecordCount'];
    final savedAvailable = impact?['savedOutfitsAvailable'] == true;
    final wearAvailable = impact?['wearHistoryAvailable'] == true;
    final shouldConfirm = await showDialog<bool?>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Delete Item'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Are you sure you want to remove "${_item?.name}"?'),
            const SizedBox(height: 8),
            if (impact == null)
              const Text(
                'Saved outfit and wear history impact is unavailable.',
              )
            else ...[
              Text(
                savedAvailable
                    ? '$savedCount saved outfit${savedCount == 1 ? '' : 's'} reference this item.'
                    : 'Saved outfit impact is unavailable.',
              ),
              Text(
                wearAvailable
                    ? '$wearCount recorded wear${wearCount == 1 ? '' : 's'} reference this item.'
                    : 'Wear history impact is unavailable.',
              ),
              const SizedBox(height: 8),
              const Text(
                'Previously saved outfits and wear history retain their historical information.',
              ),
            ],
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            style: TextButton.styleFrom(foregroundColor: FansivibeColors.error),
            child: const Text('Delete'),
          ),
        ],
      ),
    );
    if (!mounted || !account.isCurrent) return;

    if (shouldConfirm != true) return;

    setState(() {
      _isDeleting = true;
    });

    try {
      final result = await _repository.deleteItem(itemId: itemId);
      if (!mounted || !account.isCurrent) return;
      if (result == true) {
        await WardrobeItemNotes.write(itemId, 'fit', null);
        if (!mounted || !account.isCurrent) return;
        await WardrobeItemNotes.write(itemId, 'keep', null);
        if (!mounted || !account.isCurrent) return;
      }

      if (!mounted) return;

      if (result == true) {
        _itemGeneration++;
        // Success: remove from LearningService and close screen
        if (!itemId.startsWith('local-')) {
          LearningService.instance.removeItem(itemId);
        }
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Item removed from wardrobe'),
            behavior: SnackBarBehavior.floating,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(8.0),
            ),
          ),
        );
        if (!mounted) return;
        Navigator.of(context).pop();
      } else {
        // API failure or item already deleted
        setState(() {
          _isDeleting = false;
        });
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Failed to delete item. Please try again.'),
            behavior: SnackBarBehavior.floating,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(8.0),
            ),
          ),
        );
      }
    } catch (e) {
      // Network/error failure
      if (!mounted || !account.isCurrent) return;
      setState(() {
        _isDeleting = false;
      });
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Failed to delete item. Please check your connection.'),
          behavior: SnackBarBehavior.floating,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(8.0),
          ),
        ),
      );
    }
  }

  /// Logs a single wear for the displayed item ("I wore this", STEP 17.5).
  ///
  /// One tap is one logical wear action: exactly one backend UUID is
  /// submitted via the existing `logWear` seam (`wornAt` omitted — server
  /// now stays authoritative; no date picker in this step). The UUID gate
  /// in the actions row guarantees only backend UUIDs reach this point;
  /// local mock IDs never arrive here. Re-taps while pending are ignored
  /// (button disabled + guard); explicit retries after failure reuse the
  /// same idempotency key so a lost response replays instead of
  /// duplicating. Success and failure surface as lightweight snackbars in
  /// the file's existing style — failure never fabricates success and is
  /// never interpreted as "not worn". No auto-logging: callers invoke
  /// this only from the explicit capture action.
  Future<void> _logWear() async {
    final account = WardrobeAccountScope.capture();
    // Phase 2 guests: wear logging is account-only — prompt at the
    // button instead of posting into a 401.
    if (isGuestUser) {
      promptGuestSignIn(
        context,
        action: 'Sign in to log wears. Browsing stays free.',
      );
      return;
    }
    final item = _item;
    if (_isLoggingWear || item == null || !_isBackendUuid(item.id)) return;

    setState(() {
      _isLoggingWear = true;
    });

    final key = _wearIdempotencyKey ??= newWearIdempotencyKey();
    WearEventLogResponse? result;
    try {
      result = await _repository.logWear(
        itemIds: [item.id],
        idempotencyKey: key,
      );
      if (!mounted || !account.isCurrent) return;
    } catch (_) {
      result = null;
    }

    if (!mounted || !account.isCurrent) return;
    setState(() {
      _isLoggingWear = false;
      if (result != null) {
        // Action complete — the next tap starts a fresh logical action.
        _wearIdempotencyKey = null;
      }
    });
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          result == null
              ? "Couldn't log wear. Check your connection and try again."
              : (result.created ? 'Wear logged' : 'Already logged'),
        ),
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8.0)),
      ),
    );
  }

  Widget _buildLoadingScreen(BuildContext context) {
    return const Center(child: CircularProgressIndicator());
  }

  Widget _buildMissingItemScreen(BuildContext context) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Text('Item unavailable'),
          if (_itemLoadFailed)
            TextButton(
              onPressed: () {
                setState(() => _isLoading = true);
                _loadItem();
              },
              child: const Text('Retry'),
            ),
        ],
      ),
    );
  }

  Widget _buildPhotoEditorPreview(WardrobeItemData item) {
    if (_pendingPhotoRemoved) {
      return FansiImageWell(
        icon: wardrobeIconFor(item.category),
        color: wardrobeSwatchFor(item.color),
        iconSize: 40,
        showLabel: false,
      );
    }
    if (_pendingPhotoBytes != null && _pendingPhotoBytes!.isNotEmpty) {
      return Image.memory(
        _pendingPhotoBytes!,
        fit: BoxFit.cover,
        gaplessPlayback: true,
        errorBuilder: (_, __, ___) => FansiImageWell(
          icon: wardrobeIconFor(item.category),
          color: wardrobeSwatchFor(item.color),
          iconSize: 40,
          showLabel: false,
        ),
      );
    }
    if (_hasPhoto(item)) {
      return WardrobeItemImage(item: item, iconSize: 48);
    }
    return FansiImageWell(
      icon: wardrobeIconFor(item.category),
      color: wardrobeSwatchFor(item.color),
      iconSize: 40,
      showLabel: false,
    );
  }

  Widget _buildEditingForm(BuildContext context, WardrobeItemData item) {
    final theme = Theme.of(context);
    final hasActivePhoto =
        !_pendingPhotoRemoved &&
        (_pendingPhotoBytes != null || _hasPhoto(item));
    final fitOptions = <String>[
      ...AddItemConfig.fitOptions,
      if (_newFit != null &&
          _newFit!.isNotEmpty &&
          !AddItemConfig.fitOptions.contains(_newFit))
        _newFit!,
    ];

    return Form(
      key: _formKey,
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Edit ${item.name}',
              style: theme.textTheme.titleLarge?.copyWith(
                fontWeight: FontWeight.w600,
                color: FansivibeColors.textPrimary,
              ),
            ),
            const SizedBox(height: 16),

            // Photo management section
            ClipRRect(
              borderRadius: BorderRadius.circular(12),
              child: SizedBox(
                height: 180,
                width: double.infinity,
                child: _buildPhotoEditorPreview(item),
              ),
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                OutlinedButton.icon(
                  onPressed: _isSaving ? null : _pickReplacementPhoto,
                  icon: const Icon(Icons.photo_camera_outlined, size: 16),
                  label: Text(hasActivePhoto ? 'Replace Photo' : 'Add Photo'),
                ),
                if (hasActivePhoto)
                  OutlinedButton.icon(
                    onPressed: _isSaving ? null : _removePhotoDraft,
                    icon: const Icon(Icons.delete_outline_rounded, size: 16),
                    label: const Text('Remove Photo'),
                  ),
              ],
            ),
            const SizedBox(height: 20),

            // Name field
            TextFormField(
              initialValue: _newName,
              decoration: InputDecoration(
                labelText: 'Name',
                border: OutlineInputBorder(
                  borderRadius: FansivibeRadius.baseBorder,
                ),
                errorBorder: OutlineInputBorder(
                  borderRadius: FansivibeRadius.baseBorder,
                  borderSide: const BorderSide(color: FansivibeColors.error),
                ),
                focusedErrorBorder: OutlineInputBorder(
                  borderRadius: FansivibeRadius.baseBorder,
                  borderSide: const BorderSide(color: FansivibeColors.error),
                ),
              ),
              validator: (value) {
                if (value == null || value.isEmpty) {
                  return 'Please enter a name';
                }
                return null;
              },
              onChanged: (value) {
                setState(() {
                  _newName = value;
                });
              },
            ),
            const SizedBox(height: 16),

            // Category field
            DropdownButtonFormField<String>(
              initialValue: _newCategory,
              decoration: InputDecoration(
                labelText: 'Category',
                border: OutlineInputBorder(
                  borderRadius: FansivibeRadius.baseBorder,
                ),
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
              onChanged: (value) {
                setState(() {
                  _newCategory = value;
                });
              },
              validator: (value) {
                if (value == null) {
                  return 'Please select a category';
                }
                return null;
              },
            ),
            const SizedBox(height: 16),

            // Color field
            TextFormField(
              initialValue: _newColor,
              decoration: InputDecoration(
                labelText: 'Color',
                border: OutlineInputBorder(
                  borderRadius: FansivibeRadius.baseBorder,
                ),
              ),
              onChanged: (value) {
                setState(() {
                  _newColor = value;
                });
              },
            ),
            const SizedBox(height: 16),

            // Material field
            TextFormField(
              initialValue: _newMaterial ?? (item.material ?? ''),
              decoration: InputDecoration(
                labelText: 'Material (optional)',
                border: OutlineInputBorder(
                  borderRadius: FansivibeRadius.baseBorder,
                ),
                hintText: 'Leave empty to clear',
              ),
              onChanged: (value) {
                setState(() {
                  _newMaterial = value.isEmpty ? null : value;
                });
              },
            ),
            const SizedBox(height: 16),

            // Fit field
            DropdownButtonFormField<String?>(
              initialValue: _newFit,
              decoration: InputDecoration(
                labelText: 'Fit (optional)',
                border: OutlineInputBorder(
                  borderRadius: FansivibeRadius.baseBorder,
                ),
              ),
              items: [
                const DropdownMenuItem<String?>(
                  value: null,
                  child: Text('Not specified'),
                ),
                ...fitOptions.map(
                  (f) => DropdownMenuItem<String?>(value: f, child: Text(f)),
                ),
              ],
              onChanged: (value) {
                setState(() {
                  _newFit = value;
                });
              },
            ),
            if (_newFit != null && _newFit!.isNotEmpty) ...[
              const SizedBox(height: 16),
              TextFormField(
                initialValue: _newFitConfidenceText ?? '',
                keyboardType: const TextInputType.numberWithOptions(
                  decimal: true,
                ),
                decoration: InputDecoration(
                  labelText: 'Fit confidence (0-1)',
                  border: OutlineInputBorder(
                    borderRadius: FansivibeRadius.baseBorder,
                  ),
                  hintText: 'Optional, e.g. 0.8',
                ),
                validator: (value) {
                  final raw = value?.trim();
                  if (raw == null || raw.isEmpty) return null;
                  final parsed = double.tryParse(raw);
                  if (parsed == null || parsed < 0 || parsed > 1) {
                    return 'Enter a value between 0 and 1';
                  }
                  return null;
                },
                onChanged: (value) {
                  setState(() {
                    _newFitConfidenceText = value;
                  });
                },
              ),
            ],
            const SizedBox(height: 16),

            // Favorite toggle
            ListTile(
              title: const Text('Favorite'),
              leading: Icon(
                _newFavorite ?? item.isFavorite
                    ? Icons.favorite_rounded
                    : Icons.favorite_border_rounded,
                color: FansivibeColors.accentGold,
              ),
              onTap: () {
                setState(() {
                  _newFavorite = !(_newFavorite ?? item.isFavorite);
                });
              },
            ),
            const SizedBox(height: 24),

            // Buttons row
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton(
                  onPressed: _isSaving
                      ? null
                      : () {
                          setState(() {
                            _syncDraftFields(item);
                            _isEditing = false;
                          });
                        },
                  child: const Text('Cancel'),
                ),
                const SizedBox(width: 8),
                ElevatedButton(
                  onPressed: _isSaving ? null : _saveChanges,
                  child: _isSaving
                      ? const SizedBox(
                          height: 16,
                          width: 16,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            valueColor: AlwaysStoppedAnimation<Color>(
                              FansivibeColors.background,
                            ),
                          ),
                        )
                      : const Text('Save'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildViewMode(BuildContext context, WardrobeItemData item) {
    final theme = Theme.of(context);

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            item.name,
            style: theme.textTheme.headlineMedium?.copyWith(
              color: FansivibeColors.textPrimary,
            ),
          ),
          // Item photo (bounded hero, same slot as the wardrobe card) —
          // only when the item has a photo, so manual entries keep their
          // exact existing layout. Undecodable bytes fall back safely.
          ...[
            const SizedBox(height: 16),
            ClipRRect(
              borderRadius: BorderRadius.circular(12),
              child: SizedBox(
                height: 300,
                width: double.infinity,
                child: ColoredBox(
                  color: FansivibeColors.surfaceContainerLow,
                  child: WardrobeItemImage(
                    item: item,
                    iconSize: 48,
                    fit: BoxFit.contain,
                  ),
                ),
              ),
            ),
          ],
          const SizedBox(height: 24),

          SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              onPressed: () {
                if (!AuthSession.isAuthenticated ||
                    item.id.startsWith('local-')) {
                  showModalBottomSheet<void>(
                    context: context,
                    useSafeArea: true,
                    builder: (_) => WardrobeItemCoach(
                      item: item,
                      repository: _repository,
                      occasionGuidanceServiceFactory:
                          widget.occasionGuidanceServiceFactory,
                    ),
                  );
                  return;
                }
                context.pushNamed(
                  RouteNames.buildOutfit,
                  extra: WardrobeStylingContext(requiredItemIds: [item.id])
                      .toRouteExtra(),
                );
              },
              label: const Text('Style this piece'),
              icon: const Icon(Icons.checkroom_outlined),
            ),
          ),
          const SizedBox(height: 12),

          // Category
          _metadataRow(
            theme,
            icon: Icons.folder_rounded,
            label: 'Category',
            value: item.category,
          ),
          const SizedBox(height: 12),

          // Color with swatch
          _metadataRow(
            theme,
            icon: Icons.palette_rounded,
            label: 'Color',
            value: item.color,
            trailing: Container(
              width: 20,
              height: 20,
              decoration: BoxDecoration(
                color: _colorFromName(item.color),
                shape: BoxShape.circle,
                border: Border.all(
                  color: FansivibeColors.accentGold.withValues(alpha: 0.3),
                  width: 1,
                ),
              ),
            ),
          ),
          const SizedBox(height: 12),

          // Material
          _metadataRow(
            theme,
            icon: Icons.texture_rounded,
            label: 'Material',
            value: item.material ?? 'Not specified',
          ),
          const SizedBox(height: 12),

          if (item.fit != null && item.fit!.isNotEmpty) ...[
            _metadataRow(
              theme,
              icon: Icons.straighten_rounded,
              label: 'Fit',
              value: item.fit!,
            ),
            const SizedBox(height: 12),
            if (item.fitConfidence != null)
              _metadataRow(
                theme,
                icon: Icons.verified_rounded,
                label: 'Fit Confidence',
                value: item.fitConfidence!.toStringAsFixed(2),
              ),
            if (item.fitConfidence != null) const SizedBox(height: 12),
          ],

          // Recorded garment attributes and overlapping classifications.
          if (_hasRecordedDetails(item)) ...[
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Garment details',
                    style: theme.textTheme.titleMedium,
                  ),
                ),
                TextButton(
                  onPressed: () => _editClassifications(item),
                  child: const Text('Classifications'),
                ),
              ],
            ),
            for (final entry in _attributeEntries(item))
              _metadataRow(
                theme,
                icon: Icons.auto_awesome_outlined,
                label: _attributeLabels[entry.key] ?? entry.key,
                value:
                    '${_attributeDisplay(entry.value)} · ${_attributeSource(entry.value)}',
                trailing: IconButton(
                  tooltip: 'Correct or clear',
                  onPressed: () => _editAttribute(
                    entry.key,
                    _attributeRawValue(entry.value),
                  ),
                  icon: const Icon(Icons.edit_outlined, size: 18),
                ),
              ),
            if ((item.secondaryCategories ?? const []).isNotEmpty)
              _metadataRow(
                theme,
                icon: Icons.layers_outlined,
                label: 'Also classified as',
                value: item.secondaryCategories!.join(', '),
              ),
            const SizedBox(height: 12),
          ],

          // Favorite
          _metadataRow(
            theme,
            icon: item.isFavorite
                ? Icons.favorite_rounded
                : Icons.favorite_border_rounded,
            label: 'Status',
            value: item.isFavorite ? 'Favorite' : 'Not favorite',
            valueColor: item.isFavorite ? FansivibeColors.accentGold : null,
          ),
          if (_colorGuidanceService != null && item.color.isNotEmpty) ...[
            const SizedBox(height: 24),
            ColorGuidancePanel(
              service: _colorGuidanceService!,
              request: ColorGuidanceRequest(
                items: [
                  ColorGuidanceItem(
                    color: item.color,
                    itemId: _isBackendUuid(item.id) ? item.id : null,
                    name: item.name,
                    category: item.category,
                    material: item.material,
                    owned:
                        _isBackendUuid(item.id) && AuthSession.isAuthenticated
                        ? true
                        : null,
                  ),
                ],
                wantsAlternatives: AuthSession.isAuthenticated,
              ),
            ),
          ],
          if (_garmentGuidanceService != null) ...[
            const SizedBox(height: 24),
            GarmentGuidancePanel(
              service: _garmentGuidanceService!,
              request: GarmentGuidanceRequest(
                items: [
                  GarmentGuidanceItem(
                    itemId: _isBackendUuid(item.id) ? item.id : null,
                    name: item.name,
                    category: item.category,
                    color: item.color,
                    material: item.material,
                    fit: item.fit,
                    fitConfidence: item.fitConfidence,
                    owned:
                        _isBackendUuid(item.id) && AuthSession.isAuthenticated,
                    source: 'wardrobe',
                  ),
                ],
                purpose: 'alternatives',
                wantsAlternatives: AuthSession.isAuthenticated,
                ownedOnly: AuthSession.isAuthenticated,
                noPurchase: true,
              ),
            ),
          ],
          if (_outfitGuidanceService != null) ...[
            const SizedBox(height: 24),
            OutfitGuidancePanel(
              service: _outfitGuidanceService!,
              request: OutfitGuidanceRequest(
                sourceContext: 'wardrobe_item',
                featureContext: 'wardrobe_details',
                currentItems: [
                  if (!(_isBackendUuid(item.id) && AuthSession.isAuthenticated))
                    OutfitItemInput(
                      itemId: _isBackendUuid(item.id) ? item.id : null,
                      name: item.name,
                      category: item.category,
                      color: item.color,
                      material: item.material,
                      fit: item.fit,
                      fitConfidence: item.fitConfidence,
                      owned:
                          _isBackendUuid(item.id) && AuthSession.isAuthenticated
                          ? true
                          : null,
                      source: 'request',
                    ),
                ],
                references: [
                  if (_isBackendUuid(item.id) && AuthSession.isAuthenticated)
                    OutfitRecordReference(kind: 'wardrobe', id: item.id),
                ],
                pinnedItemIds: [if (_isBackendUuid(item.id)) item.id],
                ownedOnly: AuthSession.isAuthenticated,
                noPurchase: true,
              ),
            ),
          ],
          if (_aestheticGuidanceService != null) ...[
            const SizedBox(height: 24),
            AestheticGuidancePanel(
              service: _aestheticGuidanceService!,
              title: 'Aesthetic Styling Guidance',
              subtitle: 'VERSATILITY / DIRECTIONS',
              allowOwnedOnlyToggle: false,
              extraLimitations: const [
                'Owning this item does not imply a permanent style preference.',
              ],
              request: AestheticGuidanceRequest(
                purpose: AestheticPurpose.garmentEvaluation,
                sourceContext: 'wardrobe_item',
                items: [
                  if (!(_isBackendUuid(item.id) && AuthSession.isAuthenticated))
                    AestheticItemInput(
                      itemId: _isBackendUuid(item.id) ? item.id : null,
                      name: item.name,
                      category: item.category,
                      color: item.color,
                      material: item.material,
                      fit: item.fit,
                      owned:
                          _isBackendUuid(item.id) && AuthSession.isAuthenticated
                          ? true
                          : null,
                      source: 'request',
                    ),
                ],
                recordReferences: [
                  if (_isBackendUuid(item.id) && AuthSession.isAuthenticated)
                    AestheticRecordReference(
                      kind: 'wardrobe',
                      recordId: item.id,
                    ),
                ],
                pinnedItemIds: [if (_isBackendUuid(item.id)) item.id],
              ),
            ),
          ],
          if (_occasionGuidanceService != null) ...[
            const SizedBox(height: 24),
            Row(
              children: [
                const Text('Available right now?'),
                const SizedBox(width: 12),
                DropdownButton<OccasionAvailabilityState?>(
                  value: _occasionAvailability,
                  hint: const Text('Not specified'),
                  items: const [
                    DropdownMenuItem<OccasionAvailabilityState?>(
                      value: null,
                      child: Text('Not specified'),
                    ),
                    DropdownMenuItem<OccasionAvailabilityState?>(
                      value: OccasionAvailabilityState.available,
                      child: Text('Available now'),
                    ),
                    DropdownMenuItem<OccasionAvailabilityState?>(
                      value: OccasionAvailabilityState.inLaundry,
                      child: Text('In laundry'),
                    ),
                    DropdownMenuItem<OccasionAvailabilityState?>(
                      value: OccasionAvailabilityState.needsRepair,
                      child: Text('Needs repair'),
                    ),
                    DropdownMenuItem<OccasionAvailabilityState?>(
                      value: OccasionAvailabilityState.unavailable,
                      child: Text('Currently unavailable'),
                    ),
                  ],
                  onChanged: (state) =>
                      setState(() => _occasionAvailability = state),
                ),
              ],
            ),
            const SizedBox(height: 12),
            OccasionGuidancePanel(
              service: _occasionGuidanceService!,
              request: OccasionGuidanceRequest(
                purpose: OccasionPurpose.garmentEvaluation,
                sourceContext: 'wardrobe_item',
                items: [
                  if (!(_isBackendUuid(item.id) && AuthSession.isAuthenticated))
                    OccasionTemporaryItem(
                      itemId: _isBackendUuid(item.id) ? item.id : item.id,
                      name: item.name,
                      category: item.category,
                      material: item.material,
                      fit: item.fit,
                      colors: [if (item.color.isNotEmpty) item.color],
                      owned:
                          _isBackendUuid(item.id) && AuthSession.isAuthenticated
                          ? true
                          : null,
                      source: 'request',
                    ),
                ],
                recordReferences: [
                  if (_isBackendUuid(item.id) && AuthSession.isAuthenticated)
                    OccasionRecordReference(
                      kind: 'wardrobe',
                      recordId: item.id,
                    ),
                ],
                availabilityOverrides: [
                  if (_occasionAvailability != null)
                    OccasionAvailabilityOverride(
                      itemId: item.id,
                      availabilityState: _occasionAvailability!,
                    ),
                ],
                selectedItemIds: [if (_isBackendUuid(item.id)) item.id],
                preservedItemIds: [if (_isBackendUuid(item.id)) item.id],
              ),
            ),
          ],
          if (_trendIntelligenceService != null &&
              item.name.trim().isNotEmpty) ...[
            const SizedBox(height: 24),
            TrendIntelligencePanel(
              service: _trendIntelligenceService!,
              request: TrendEvaluationRequest(conceptQuery: item.name.trim()),
            ),
          ],
          const SizedBox(height: 12),

          // Actions (Wrap, not Row: the capture button below makes three
          // actions, which would overflow narrow screens in a fixed Row.
          // Identical end-aligned layout whenever everything fits.)
          Wrap(
            alignment: WrapAlignment.end,
            spacing: 8,
            runSpacing: 8,
            children: [
              // Wear capture (STEP 17.5, DEC-012 §10.2): rendered only for
              // authoritative backend UUIDs. Local/mock IDs ("1"–"24") hide
              // the action instead of erroring — nothing non-backend is
              // ever submitted, mapped, or invented. The label stays
              // visible while pending (spinner replaces the icon) so the
              // in-flight action remains identifiable; the button is
              // disabled and re-taps are guarded.
              if (_isBackendUuid(item.id))
                OutlinedButton.icon(
                  onPressed: _isLoggingWear ? null : _logWear,
                  icon: _isLoggingWear
                      ? const SizedBox(
                          height: 16,
                          width: 16,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.checkroom_rounded, size: 16),
                  label: const Text('I wore this'),
                ),
              OutlinedButton.icon(
                onPressed: _isDeleting ? null : _deleteItem,
                style: OutlinedButton.styleFrom(
                  foregroundColor: FansivibeColors.error,
                  side: const BorderSide(color: FansivibeColors.error),
                ),
                icon: const Icon(Icons.delete_rounded, size: 16),
                label: _isDeleting
                    ? const SizedBox(
                        height: 16,
                        width: 16,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          valueColor: AlwaysStoppedAnimation<Color>(
                            FansivibeColors.background,
                          ),
                        ),
                      )
                    : const Text('Delete'),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildContent(BuildContext context) {
    if (_isLoading) {
      return _buildLoadingScreen(context);
    }

    if (_item == null) {
      return _buildMissingItemScreen(context);
    }

    if (_isEditing) {
      return _buildEditingForm(context, _item!);
    }

    return _buildViewMode(context, _item!);
  }

  Widget _metadataRow(
    ThemeData theme, {
    required IconData icon,
    required String label,
    required String value,
    Color? valueColor,
    Widget? trailing,
  }) {
    return Row(
      children: [
        Icon(icon, size: 18, color: FansivibeColors.accentGold),
        const SizedBox(width: 12),
        SizedBox(
          width: 80,
          child: Text(
            label,
            style: theme.textTheme.bodyMedium?.copyWith(
              color: FansivibeColors.textSecondary,
              fontWeight: FontWeight.w500,
            ),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Row(
            children: [
              if (trailing != null) ...[trailing, const SizedBox(width: 8)],
              Flexible(
                child: Text(
                  value,
                  style: theme.textTheme.bodyMedium?.copyWith(
                    color: valueColor ?? FansivibeColors.textPrimary,
                    fontWeight: FontWeight.w500,
                  ),
                  overflow: TextOverflow.ellipsis,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Color _colorFromName(String colorName) {
    switch (colorName.toLowerCase()) {
      case 'charcoal':
      case 'black':
        return Colors.black;
      case 'white':
      case 'cream':
      case 'off-white':
        return const Color(0xFFE5E5E5);
      case 'navy':
      case 'indigo':
        return const Color(0xFF1A237E);
      case 'blush':
      case 'beige':
      case 'khaki':
      case 'stone':
      case 'tan':
      case 'light wash':
        return const Color(0xFFD7CCC8);
      case 'light blue':
        return const Color(0xFF81D4FA);
      case 'burgundy':
        return const Color(0xFF880E4F);
      case 'brown':
        return const Color(0xFF795548);
      case 'silver':
        return const Color(0xFFBDBDBD);
      default:
        return FansivibeColors.textSecondary;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: _isEditing
            ? const Text('Edit Item')
            : Text(
                'Garment details',
                style: Theme.of(context).textTheme.titleLarge,
              ),
        actions: _isEditing
            ? [
                IconButton(
                  icon: const Icon(Icons.save_rounded),
                  onPressed: _isSaving ? null : _saveChanges,
                ),
              ]
            : [
                if (_item != null)
                  IconButton(
                    tooltip: _item!.isFavorite
                        ? 'Remove favorite'
                        : 'Add favorite',
                    onPressed: _isSaving ? null : _toggleFavoriteFromDetails,
                    icon: Icon(
                      _item!.isFavorite
                          ? Icons.favorite
                          : Icons.favorite_border,
                    ),
                  ),
                if (_item != null && _isBackendUuid(_item!.id))
                  IconButton(
                    tooltip: 'Toggle item recommendation exclusion',
                    onPressed: _isSaving ? null : _toggleRecommendationExclusion,
                    icon: const Icon(Icons.block_rounded),
                  ),
                TextButton.icon(
                  onPressed: _toggleEdit,
                  icon: const Icon(Icons.edit_rounded),
                  label: const Text('Edit'),
                ),
              ],
      ),
      body: SafeArea(child: _buildContent(context)),
    );
  }
}
