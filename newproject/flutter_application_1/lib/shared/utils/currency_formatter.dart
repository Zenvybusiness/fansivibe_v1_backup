/// Shared price presentation for actual backend currency values.
///
/// Rules: INR uses ₹; USD/EUR/GBP/JPY use their real symbols; other supported
/// currencies keep their code. Unknown currency never receives an invented
/// symbol (bare amount only). Unknown price returns null so callers show a
/// fallback instead of a fabricated zero/free amount. Explicit zero stays
/// zero.
String? formatPrice(num? price, {String? currency}) {
  if (price == null) return null;
  if (price.isNaN || price.isInfinite) return null;
  final amount = price.toInt() == price
      ? price.toInt().toString()
      : price.toStringAsFixed(2);
  final code = currency?.trim().toUpperCase() ?? '';
  return switch (code) {
    'INR' => '₹$amount',
    'USD' => '\$$amount',
    'EUR' => '€$amount',
    'GBP' => '£$amount',
    'JPY' => '¥$amount',
    '' => amount,
    _ => '$code $amount',
  };
}

/// Price or a caller-chosen fallback for unknown amounts.
String formatPriceOr(num? price, String fallback, {String? currency}) =>
    formatPrice(price, currency: currency) ?? fallback;

/// True when [code] is an explicit currency code (non-empty, ≥3 chars).
bool hasCurrencyCode(String? code) => code != null && code.trim().length >= 3;
