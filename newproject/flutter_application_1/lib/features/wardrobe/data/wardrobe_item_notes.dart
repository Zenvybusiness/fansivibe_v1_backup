import 'package:shared_preferences/shared_preferences.dart';

/// Device-only, per-item notes independent of observed fit and profile preferences.
/// Callers expose them only after resolving the item through the current wardrobe.
class WardrobeItemNotes {
  static Future<String?> read(String itemId, String field) async =>
      (await SharedPreferences.getInstance()).getString(_key(itemId, field));

  static Future<bool> write(String itemId, String field, String? value) async {
    final prefs = await SharedPreferences.getInstance();
    final key = _key(itemId, field);
    return value == null ? prefs.remove(key) : prefs.setString(key, value);
  }

  static String _key(String itemId, String field) =>
      'wardrobe_note.$itemId.$field';
}
