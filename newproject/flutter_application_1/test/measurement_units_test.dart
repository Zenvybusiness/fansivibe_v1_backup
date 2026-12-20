import 'package:flutter_test/flutter_test.dart';

import 'package:fansivibe/features/profile/data/measurement_units.dart';

void main() {
  group('Body measurement units', () {
    test('canonical storage stays centimetres', () {
      expect(parseMeasurementToCm('70', useInches: false), 70);
      expect(parseMeasurementToCm('10', useInches: true), 25.4);
    });

    test('inch display round-trips to centimetres within rounding', () {
      final inches = cmToInches(180.34).toStringAsFixed(1);
      expect(parseMeasurementToCm(inches, useInches: true), closeTo(180.3, 0.3));
    });

    test('blank, negative and non-numeric values are rejected', () {
      expect(parseMeasurementToCm('', useInches: false), isNull);
      expect(parseMeasurementToCm('-2', useInches: false), isNull);
      expect(parseMeasurementToCm('abc', useInches: true), isNull);
    });
  });
}
