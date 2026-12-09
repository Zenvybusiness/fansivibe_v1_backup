import 'dart:io';

Future<String> loadGarmentFixture(String name) =>
    File('test/fixtures/garment_guidance/$name').readAsString();
