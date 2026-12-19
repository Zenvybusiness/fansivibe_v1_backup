import 'package:fansivibe/app/router/route_names.dart';

/// Maps assistant route requests to the app's own route names.
///
/// The AI never navigates by itself — it returns a route identifier and the
/// client executes it through the existing go_router.
///
/// Explicit unsupported-action policy (Phase 24): known actions resolve to
/// their route; unknown, malformed, null, or empty actions resolve to null
/// so callers show an honest "unavailable" state instead of silently landing
/// on an unrelated screen. The user must never ask for Action X and
/// unexpectedly receive Action Y.
abstract final class AssistantRoutes {
  static String? routeFor(String? action) {
    return switch (action) {
      'open_outfit' => RouteNames.buildOutfit,
      'open_hairstyle' => RouteNames.hairstyle,
      'open_beard' => RouteNames.beardAdvisor,
      'open_grooming' => RouteNames.groomingAdvisor,
      'open_try_on' => RouteNames.tryOn,
      'open_events' => RouteNames.events,
      'open_scan' => RouteNames.scanOutfit,
      'open_wardrobe' => RouteNames.wardrobe,
      'open_stylist' => RouteNames.stylist,
      'open_daily' => RouteNames.dailyOutfit,
      'open_discover' => RouteNames.discover,
      'wardrobe' => RouteNames.wardrobe,
      'stylist' => RouteNames.stylist,
      'discover' => RouteNames.discover,
      'home' => RouteNames.home,
      'profile' => RouteNames.profile,
      'daily-outfit' => RouteNames.dailyOutfit,
      'hairstyle' => RouteNames.hairstyle,
      'beard' => RouteNames.beardAdvisor,
      'beard-advisor' => RouteNames.beardAdvisor,
      'grooming' => RouteNames.groomingAdvisor,
      'grooming-advisor' => RouteNames.groomingAdvisor,
      'try_on' => RouteNames.tryOn,
      'try-on' => RouteNames.tryOn,
      'events' => RouteNames.events,
      'scan' => RouteNames.scanOutfit,
      'scan-outfit' => RouteNames.scanOutfit,
      'build-outfit' => RouteNames.buildOutfit,
      'open_reasoning' => RouteNames.fashionReasoning,
      'reasoning' => RouteNames.fashionReasoning,
      'knowledge' => RouteNames.fashionReasoning,
      'open_knowledge' => RouteNames.fashionReasoning,
      _ => null,
    };
  }

  /// Whether [action] names a supported assistant destination.
  static bool isSupported(String? action) => routeFor(action) != null;
}
