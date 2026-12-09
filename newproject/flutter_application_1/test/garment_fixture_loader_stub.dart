import 'package:http/http.dart' as http;

Future<String> loadGarmentFixture(String name) async {
  final uri = Uri.base.resolve('fixtures/garment_guidance/$name');
  final response = await http.get(uri);
  if (response.statusCode != 200) {
    throw StateError('fixture $name: HTTP ${response.statusCode}');
  }
  return response.body;
}
