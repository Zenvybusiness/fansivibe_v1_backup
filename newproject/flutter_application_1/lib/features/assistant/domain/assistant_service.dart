import 'dart:async';
import '../../../shared/stylist_request.dart';
import 'dart:math';

import 'package:flutter/foundation.dart';

import 'package:fansivibe/features/assistant/data/assistant_client.dart';
import 'package:fansivibe/features/assistant/data/models.dart';
import 'package:fansivibe/features/assistant/data/offline_assistant.dart';
import 'package:fansivibe/features/learning/data/models.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/learning/learning_repository.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// Conversation state + orchestration for the assistant.
///
/// Sends the message history and a snapshot of the user model to the backend,
/// falling back to [OfflineAssistant] when the server is unreachable. Every
/// exchange records learning signals so the app adapts over time.
class AssistantService extends ChangeNotifier {
  AssistantService({
    AssistantClient? client,
    OfflineAssistant? offline,
    LearningRepository? learning,
  }) : _client = client ?? AssistantClient(),
       _offline = offline ?? OfflineAssistant(),
       _learning = learning {
    AuthSession.authVersion.addListener(_resetAccountContext);
  }

  LearningRepository? _learning;

  final AssistantClient _client;
  final OfflineAssistant _offline;

  final List<AssistantMessage> _messages = [];
  List<AssistantMessage> get messages => List.unmodifiable(_messages);

  bool _isSending = false;
  bool get isSending => _isSending;

  bool _disposed = false;
  int _generation = 0;
  String? _catalogueReferenceCode;

  /// Retry chip value for a failed image analysis (see [sendWithImage]).
  /// Intercepted in [selectClarification] — never sent to the backend.
  static const String retryImageValue = '__retry_image_analysis__';

  Uint8List? _lastImageBytes;
  String _lastImageText = '';
  String _lastImageName = 'outfit.jpg';
  bool _imageFailed = false;

  /// Read-only snapshot of the already-loaded learning wardrobe.
  ///
  /// Presentation uses this to resolve outfit selections into displayable
  /// items without new network requests. Empty when no learning repository
  /// is attached. The returned list is a copy; mutating it never affects
  /// the underlying user model.
  List<WardrobeEntry> get wardrobe =>
      List.unmodifiable(_learning?.wardrobe ?? const []);

  /// Wire the learning repository so assistant answers are grounded in the
  /// user's own data (wardrobe, face analysis, saved looks).
  void attachLearning(LearningRepository learning) {
    _learning = learning;
  }

  AssistantUserContext _buildContext({bool forServer = false}) {
    final learning = _learning;
    final stored = LocalStorage.userProfile;
    final storedHairType = stored['hairType'] as String?;
    final storedHairDensity = stored['hairDensity'] as String?;
    FaceProfile? face = learning?.face;
    if (storedHairType != null || storedHairDensity != null) {
      face = (face ?? const FaceProfile()).copyWith(
        hairType: storedHairType,
        hairDensity: storedHairDensity,
      );
    }
    final preferences = stored['profilePreferences'] is Map
        ? Map<String, dynamic>.from(stored['profilePreferences'] as Map)
        : <String, dynamic>{};
    final ownerServer = forServer && AuthSession.isAuthenticated;
    final allowLocalBehavior =
        !AuthSession.isAuthenticated ||
        LearningService.instance.allowsLocalBehavior;
    return AssistantUserContext(
      wardrobe: allowLocalBehavior
          ? learning?.wardrobe ?? const []
          : [
              for (final item in learning?.wardrobe ?? const <WardrobeEntry>[])
                item.copyWith(isFavorite: false),
            ],
      face: face,
      savedLooks: allowLocalBehavior
          ? learning?.savedLooks ?? const []
          : const [],
      preferredOccasions: ownerServer
          ? const []
          : learning?.preferredOccasions ?? const [],
      profilePreferences: ownerServer ? const {} : preferences,
    );
  }

  StylistRequest? _failed;
  StylistRequest? _activeHomeRequest;
  StylistRequest? get failedRequest => _failed;

  void discardFailed() {
    if (_failed == null) return;
    _failed = null;
    _messages.removeRange(_messages.length - 2, _messages.length);
    _safeNotify();
  }

  void retryRequested() {
    final request = _failed;
    if (request == null || _isSending) return;
    discardFailed();
    sendRequested(request);
  }

  Future<void> sendRequested(StylistRequest request) async {
    if (_disposed ||
        _isSending ||
        !AuthSession.isAuthenticated ||
        request.epoch != AuthSession.authVersion.value ||
        request.text.trim().isEmpty) {
      return;
    }
    _activeHomeRequest = request;
    await _sendText(request.text, request);
  }

  Future<void> send(String text, {String? catalogueReferenceCode}) {
    if (catalogueReferenceCode != null) {
      _catalogueReferenceCode = catalogueReferenceCode;
    }
    return _sendText(
      text,
      null,
      catalogueReferenceCode: _catalogueReferenceCode,
    );
  }

  Future<void> _sendText(
    String text,
    StylistRequest? request, {
    String? catalogueReferenceCode,
  }) async {
    final trimmed = text.trim();
    if (trimmed.isEmpty || _isSending) return;
    final sentWithSession = AuthSession.isAuthenticated;
    final generation = ++_generation;

    discardFailed();
    if (request == null) {
      _learning?.recordSignal('assistant_message', 'text_prompt');
    }

    _messages.add(
      AssistantMessage(role: 'user', text: request?.text ?? trimmed),
    );
    _messages.add(
      const AssistantMessage(role: 'assistant', text: '', pending: true),
    );
    _isSending = true;
    _safeNotify();

    final reply = await _client.chat(
      history: _messages.where((m) => !m.pending).toList(),
      catalogueReferenceCode: catalogueReferenceCode,
      context: request == null
          ? _buildContext(forServer: true)
          : AssistantUserContext(
              homeTask: request.task.name,
              homeOccasion: request.occasion,
            ),
    );

    if (_disposed) return;
    if (catalogueReferenceCode != null && reply == null) {
      _messages.last = const AssistantMessage(
        role: 'assistant',
        text: 'This reference is unavailable or could not be verified. Please reopen it from Discover.',
      );
      _isSending = false;
      _safeNotify();
      return;
    }
    if (request != null) {
      if (generation != _generation ||
          request.epoch != AuthSession.authVersion.value) {
        return;
      }
      if (reply == null || reply.text.trim().isEmpty) {
        _failed = request;
        _messages.last = const AssistantMessage(
          role: 'assistant',
          text:
              'Stylist could not complete this request. Check your connection and try again.',
        );
        _isSending = false;
        _safeNotify();
        return;
      }
    }
    final expired =
        sentWithSession &&
        reply == null &&
        generation + 1 == _generation &&
        AuthSession.sessionExpired &&
        _messages.isEmpty;
    if (generation != _generation && !expired) return;

    final isOffline = reply == null;
    final result =
        reply ??
        _offline.replyFor(
          trimmed,
          expired ? const AssistantUserContext() : _buildContext(),
        );
    if (expired) {
      _messages.add(AssistantMessage(role: 'user', text: trimmed));
      _messages.add(
        const AssistantMessage(role: 'assistant', text: '', pending: true),
      );
    }

    final index = _messages.length - 1;
    _messages[index] = AssistantMessage(
      role: 'assistant',
      text: result.text,
      cards: result.cards,
      clarifications: result.clarifications,
      navigation: result.navigation,
      outfitIntelligence: result.outfitIntelligence,
      llmProvenance: isOffline
          ? const LlmProvenance(status: 'fallback', reason: 'offline')
          : reply.llmProvenance,
      isOffline: isOffline,
    );
    _isSending = false;
    _safeNotify();
    if (!isOffline &&
        AuthSession.isAuthenticated &&
        _activeHomeRequest != null &&
        _activeHomeRequest!.epoch == AuthSession.authVersion.value) {
      final firstCard = result.cards.isNotEmpty ? result.cards.first : null;
      _activeHomeRequest!.onOutcome?.call(
        StylistOutcome(
          intent: result.intent,
          epoch: _activeHomeRequest!.epoch,
          hasClarifications: result.clarifications.isNotEmpty,
          hasCards: result.cards.isNotEmpty,
          occasion: result.outfitIntelligence?.occasion,
          primaryCardTitle: firstCard?.title,
          primaryCardSubtitle: firstCard?.subtitle,
          primaryCardReferenceId: firstCard?.referenceId,
          outfitStatus: result.outfitIntelligence?.status,
          sequence: _activeHomeRequest!.sequence,
        ),
      );
    }
  }

  /// Send a clarification option (e.g. tapping an occasion chip).
  ///
  /// The image-retry chip ([retryImageValue]) re-sends the kept photo
  /// instead of posting a text turn.
  Future<void> selectClarification(ClarificationOption option) {
    if (option.value == retryImageValue) return retryLastImage();
    return send(option.value);
  }

  /// Send an outfit photo with an optional question for genuine vision
  /// analysis (`POST /v1/assistant/chat-with-image`).
  ///
  /// The ACTUAL bytes travel to the vision-capable endpoint; follow-ups
  /// reuse the plain text path because the observation text stays in
  /// history (no re-upload). A null reply is an honest error with a retry
  /// chip — never the offline fallback, which has no vision and would
  /// fabricate an analysis. Duplicate sends are ignored via [_isSending].
  Future<void> sendWithImage({
    required String text,
    required Uint8List imageBytes,
    String? filename,
  }) async {
    final trimmed = text.trim();
    if (imageBytes.isEmpty || _isSending) return;
    discardFailed();
    final account = AuthSession.authVersion.value;
    final generation = ++_generation;

    _lastImageBytes = imageBytes;
    _lastImageText = text;
    _lastImageName = (filename != null && filename.isNotEmpty)
        ? filename
        : 'outfit.jpg';
    _imageFailed = false;

    _learning?.recordSignal('assistant_message', 'image_prompt');

    _messages.add(
      AssistantMessage(role: 'user', text: trimmed, imageBytes: imageBytes),
    );
    _messages.add(
      const AssistantMessage(role: 'assistant', text: '', pending: true),
    );
    _isSending = true;
    _safeNotify();

    final reply = await _client.chatWithImage(
      bytes: imageBytes,
      filename: _lastImageName,
      message: trimmed,
      history: _messages.where((m) => !m.pending).toList(),
      context: _buildImageContext(),
    );

    if (_disposed ||
        generation != _generation ||
        account != AuthSession.authVersion.value) {
      return;
    }

    final index = _messages.length - 1;
    if (reply == null) {
      _imageFailed = true;
      _messages[index] = const AssistantMessage(
        role: 'assistant',
        text:
            "I couldn't analyze that photo — the service didn't respond. "
            'Your photo is still in the chat; retry when you have a connection.',
        clarifications: [
          ClarificationOption(label: 'Retry analysis', value: retryImageValue),
        ],
        llmProvenance: LlmProvenance(
          status: 'fallback',
          reason: 'service_unavailable',
        ),
      );
    } else {
      _messages[index] = AssistantMessage(
        role: 'assistant',
        text: reply.text,
        cards: reply.cards,
        clarifications: reply.clarifications,
        navigation: reply.navigation,
        outfitIntelligence: reply.outfitIntelligence,
        llmProvenance: reply.llmProvenance,
      );
    }
    _isSending = false;
    _safeNotify();
  }

  /// Re-send the kept photo after a failed analysis (retry chip).
  ///
  /// Drops the trailing error message so history stays clean; the original
  /// user photo turn is reused, never duplicated. No-op unless the last
  /// image turn actually failed.
  Future<void> retryLastImage() async {
    final bytes = _lastImageBytes;
    if (_isSending || bytes == null || !_imageFailed) return;
    final account = AuthSession.authVersion.value;
    final generation = ++_generation;
    if (_messages.isNotEmpty &&
        !_messages.last.pending &&
        _messages.last.role == 'assistant' &&
        _messages.last.clarifications.any((c) => c.value == retryImageValue)) {
      _messages.removeLast();
    }
    _messages.add(
      const AssistantMessage(role: 'assistant', text: '', pending: true),
    );
    _isSending = true;
    _safeNotify();

    final reply = await _client.chatWithImage(
      bytes: bytes,
      filename: _lastImageName,
      message: _lastImageText.trim(),
      history: _messages.where((m) => !m.pending).toList(),
      context: _buildImageContext(),
    );

    if (_disposed ||
        generation != _generation ||
        account != AuthSession.authVersion.value) {
      return;
    }

    final index = _messages.length - 1;
    if (reply == null) {
      _messages[index] = const AssistantMessage(
        role: 'assistant',
        text:
            "Still couldn't analyze that photo. Check your connection and retry — "
            'text chat keeps working meanwhile.',
        clarifications: [
          ClarificationOption(label: 'Retry analysis', value: retryImageValue),
        ],
        llmProvenance: LlmProvenance(
          status: 'fallback',
          reason: 'service_unavailable',
        ),
      );
    } else {
      _imageFailed = false;
      _messages[index] = AssistantMessage(
        role: 'assistant',
        text: reply.text,
        cards: reply.cards,
        clarifications: reply.clarifications,
        navigation: reply.navigation,
        outfitIntelligence: reply.outfitIntelligence,
        llmProvenance: reply.llmProvenance,
      );
    }
    _isSending = false;
    _safeNotify();
  }

  /// Image-chat context: the standard snapshot minus wardrobe photo bytes.
  ///
  /// Matching needs category/color — never the base64 photo library, which
  /// would bloat every image request and leak private bytes on the wire.
  AssistantUserContext _buildImageContext() {
    final base = _buildContext();
    return AssistantUserContext(
      wardrobe: [
        for (final entry in base.wardrobe)
          WardrobeEntry(
            id: entry.id,
            name: entry.name,
            category: entry.category,
            color: entry.color,
            material: entry.material,
            isFavorite: entry.isFavorite,
          ),
      ],
      face: base.face,
      savedLooks: base.savedLooks,
      preferredOccasions: base.preferredOccasions,
      profilePreferences: base.profilePreferences,
    );
  }

  /// Save the current [OutfitIntelligence] via `POST /v1/looks/saved`.
  ///
  /// Builds the request (lookId = null, sourceContext = "outfit",
  /// snapshot from the intelligence), generates a fresh Idempotency-Key
  /// for each new save attempt (pass [idempotencyKey] to keep the key
  /// stable across retries of the SAME attempt), and returns true only
  /// when the backend confirms the save.
  ///
  /// Never emits local learning signals: `look_saved` / `outfit_selected`
  /// are backend-owned and committed atomically with the saved look.
  Future<bool> saveOutfit(
    OutfitIntelligence intelligence, {
    String? idempotencyKey,
  }) async {
    final request = OutfitSaveRequest.fromOutfitIntelligence(intelligence);
    final key = idempotencyKey ?? newOutfitIdempotencyKey();
    final saved = await _client.saveOutfitLook(
      request: request,
      idempotencyKey: key,
    );
    return saved != null;
  }

  /// Record that the user opened a suggestion so the model can learn from it.
  ///
  /// Reports `interactionType: "opened"` to the backend first. A confirmed
  /// backend write is authoritative, so no local signal is recorded then
  /// (never double-count — same convention as [saveOutfit]). Only when the
  /// backend write fails does the existing local recording run, preserving
  /// offline behavior without ever faking a synced success. Never blocks
  /// the interaction. No card ids exist on [SuggestionCard], so only the
  /// title travels — ids are never fabricated.
  void onCardOpened(SuggestionCard card) {
    _reportCardInteraction(
      cardTitle: card.title,
      interactionType: 'opened',
      localType: 'suggestion_opened',
      localLabel: card.title,
    );
  }

  /// Record that the user navigated from a suggestion card.
  ///
  /// Same backend-first convention as [onCardOpened]. Cards carry no id and
  /// navigation carries no title, so the route string travels as the card
  /// reference — identical to the local label convention, keeping online
  /// and offline labels equivalent.
  void onNavigated(NavigationRequest request) {
    _reportCardInteraction(
      cardTitle: request.route,
      interactionType: 'navigated',
      localType: 'assistant_navigation',
      localLabel: request.route,
    );
  }

  void _reportCardInteraction({
    required String cardTitle,
    required String interactionType,
    required String localType,
    required String localLabel,
  }) {
    final learning = _learning;
    final account = AuthSession.authVersion.value;
    final token = AuthSession.token;
    unawaited(
      _client
          .submitCardFeedback(
            cardTitle: cardTitle,
            interactionType: interactionType,
          )
          .then((confirmed) {
            if (!confirmed &&
                !_disposed &&
                account == AuthSession.authVersion.value &&
                token == AuthSession.token) {
              learning?.recordSignal(localType, localLabel);
            }
          }),
    );
  }

  void clear() {
    if (_disposed) return;
    _resetAccountContext();
  }

  void _resetAccountContext() {
    _generation++;
    _catalogueReferenceCode = null;
    _failed = null;
    _activeHomeRequest = null;
    _messages.clear();
    _lastImageBytes = null;
    _lastImageText = '';
    _lastImageName = 'outfit.jpg';
    _imageFailed = false;
    _isSending = false;
    _safeNotify();
  }

  void _safeNotify() {
    if (_disposed) return;
    notifyListeners();
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_resetAccountContext);
    _disposed = true;
    _client.dispose();
    super.dispose();
  }
}

/// Generates a fresh v4-style client idempotency key for one save attempt.
///
/// No new dependency: 122 random bits formatted as UUID text. The backend
/// remains authoritative for idempotency; Flutter only guarantees a fresh
/// key per new attempt.
@visibleForTesting
String newOutfitIdempotencyKey() {
  final random = Random.secure();
  final bytes = List<int>.generate(16, (_) => random.nextInt(256));
  bytes[6] = (bytes[6] & 0x0F) | 0x40;
  bytes[8] = (bytes[8] & 0x3F) | 0x80;
  String hex(int v) => v.toRadixString(16).padLeft(2, '0');
  final h = bytes.map(hex).join();
  return '${h.substring(0, 8)}-${h.substring(8, 12)}-'
      '${h.substring(12, 16)}-${h.substring(16, 20)}-${h.substring(20)}';
}
