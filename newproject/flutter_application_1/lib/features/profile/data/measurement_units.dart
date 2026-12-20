/// Length-unit conversion for body measurements.
///
/// Canonical storage is always centimetres; inches are a display/entry unit.
const double cmPerInch = 2.54;

double cmToInches(double cm) => cm / cmPerInch;

double inchesToCm(double inches) => inches * cmPerInch;

/// Parses a displayed measurement into canonical centimetres.
double? parseMeasurementToCm(String raw, {required bool useInches}) {
  final value = double.tryParse(raw.trim());
  if (value == null || !value.isFinite || value <= 0) return null;
  final cm = useInches ? inchesToCm(value) : value;
  return double.parse(cm.toStringAsFixed(2));
}
