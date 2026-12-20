import 'package:fansivibe/features/outfit_builder/data/outfit_client.dart';
import 'package:fansivibe/features/outfit_builder/data/outfit_models.dart';

/// Abstract contract for M13 outfit builder data operations (PHASE 2).
///
/// The [OutfitBuilderRepository] is the single source consumed by the
/// builder screens: the backend `/v1/outfits` collection is
/// authoritative. There is deliberately no local-service merge and no
/// mock fallback — a fabricated outfit would corrupt the UUID-addressed
/// save surface. 204 means truthfully none available; any
/// [OutfitFailure] means the request failed and is safe to retry.
abstract class OutfitBuilderRepository {
  /// Derives one outfit (#41 `POST /v1/outfits/generate`).
  ///
  /// [seed] is the opaque UC-29 variety selector passed through verbatim
  /// (absent → the winner). Never randomized in this layer.
  Future<OutfitResult> generateOutfit({
    required String occasion,
    required String mood,
    required String fit,
    required String colorPalette,
    String? seed,
    List<String>? preferredItemIds,
  });

  /// Freezes one derived outfit (#42 `POST /v1/outfits/saved`).
  ///
  /// `sourceContext` is always `"outfit"` (enforced by the client, never
  /// a parameter); [snapshot] is the outfit response body verbatim.
  /// [idempotencyKey] is required — one fresh key per save attempt.
  /// Returns the saved record, or null when the save did not land (safe
  /// to retry with the same key). Never logs a wear event.
  Future<SavedOutfit?> saveOutfit({
    String? lookId,
    required String title,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  });

  /// Fetches eligible wardrobe replacement candidates for an outfit slot (P1-1).
  Future<List<OutfitCandidateItem>> getCandidates({
    required String slot,
    List<String>? currentGarmentIds,
    int limit = 20,
  }) async => const [];

  /// Swaps one outfit slot and recalculates complete compatibility (P1-1).
  Future<OutfitSlotSwapResponse?> swapSlot({
    required OutfitSlotSwapRequest request,
  }) async => null;

  /// Composes multiple complete outfit combinations from user's digital wardrobe (Phase 3).
  Future<OutfitCompositionResult> composeOutfits({
    String? occasion,
    String? mood,
    String? fit,
    String? colorPalette,
    String? query,
    List<String>? preferredItemIds,
    int limit = 3,
    String? seed,
    String? weatherContext,
  }) async => const OutfitCompositionResult.noneAvailable();
}

/// Backend implementation of [OutfitBuilderRepository].
class OutfitBuilderRepositoryImpl implements OutfitBuilderRepository {
  /// Creates an [OutfitBuilderRepositoryImpl] with an optional client for
  /// testing. Without a client, uses the default [OutfitBuilderClient].
  OutfitBuilderRepositoryImpl({OutfitBuilderClient? client})
    : _client = client ?? OutfitBuilderClient();

  final OutfitBuilderClient _client;

  /// Wardrobe anchors are mandatory; ordinary preferences remain advisory.
  Future<OutfitCompositionResult> composeAnchored({
    required List<String> requiredItemIds,
    String? occasion,
    String? mood,
    String? fit,
    String? colorPalette,
    String? query,
    List<String>? preferredItemIds,
    String? seed,
    String? weatherContext,
  }) => _client.composeOutfits(
    requiredItemIds: requiredItemIds,
    occasion: occasion,
    mood: mood,
    fit: fit,
    colorPalette: colorPalette,
    query: query,
    preferredItemIds: preferredItemIds,
    seed: seed,
    weatherContext: weatherContext,
  );

  @override
  Future<OutfitCompositionResult> composeOutfits({
    String? occasion,
    String? mood,
    String? fit,
    String? colorPalette,
    String? query,
    List<String>? preferredItemIds,
    int limit = 3,
    String? seed,
    String? weatherContext,
  }) {
    return _client.composeOutfits(
      occasion: occasion,
      mood: mood,
      fit: fit,
      colorPalette: colorPalette,
      query: query,
      preferredItemIds: preferredItemIds,
      limit: limit,
      seed: seed,
      weatherContext: weatherContext,
    );
  }

  @override
  Future<OutfitResult> generateOutfit({
    required String occasion,
    required String mood,
    required String fit,
    required String colorPalette,
    String? seed,
    List<String>? preferredItemIds,
  }) {
    // Verbatim passthrough: derivation, determinism, and envelope
    // semantics stay server-authoritative. Null is never fabricated —
    // failures travel as typed [OutfitResult.failure].
    return _client.generateOutfit(
      occasion: occasion,
      mood: mood,
      fit: fit,
      colorPalette: colorPalette,
      seed: seed,
      preferredItemIds: preferredItemIds,
    );
  }

  @override
  Future<SavedOutfit?> saveOutfit({
    String? lookId,
    required String title,
    required Map<String, dynamic> snapshot,
    required String idempotencyKey,
  }) {
    // Verbatim passthrough: the snapshot (with its backend-UUID
    // component IDs) is sent as-is under `sourceContext: "outfit"`.
    // Null means unsaved — safe to retry with the same key.
    return _client.saveOutfit(
      lookId: lookId,
      title: title,
      snapshot: snapshot,
      idempotencyKey: idempotencyKey,
    );
  }

  @override
  Future<List<OutfitCandidateItem>> getCandidates({
    required String slot,
    List<String>? currentGarmentIds,
    int limit = 20,
  }) {
    return _client.getCandidates(
      slot: slot,
      currentGarmentIds: currentGarmentIds,
      limit: limit,
    );
  }

  @override
  Future<OutfitSlotSwapResponse?> swapSlot({
    required OutfitSlotSwapRequest request,
  }) {
    return _client.swapSlot(request: request);
  }
}
