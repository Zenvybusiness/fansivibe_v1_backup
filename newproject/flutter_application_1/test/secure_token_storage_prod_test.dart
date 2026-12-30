import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/secure_token_storage.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class _FailingSecureStorage extends FlutterSecureStorage {
  const _FailingSecureStorage();

  @override
  Future<String?> read({
    required String key,
    AppleOptions? iOptions,
    AndroidOptions? aOptions,
    LinuxOptions? lOptions,
    WebOptions? webOptions,
    AppleOptions? mOptions,
    WindowsOptions? wOptions,
  }) async {
    throw Exception('simulated keystore read failure');
  }

  @override
  Future<void> write({
    required String key,
    required String? value,
    AppleOptions? iOptions,
    AndroidOptions? aOptions,
    LinuxOptions? lOptions,
    WebOptions? webOptions,
    AppleOptions? mOptions,
    WindowsOptions? wOptions,
  }) async {
    throw Exception('simulated keystore write failure');
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    LocalStorage.init(prefs: await SharedPreferences.getInstance());
    SecureTokenStorage.resetForTest();
  });

  tearDown(() {
    SecureTokenStorage.resetForTest();
    LocalStorage.resetForTest();
  });

  test(
    'production mode never persists or reads plaintext authToken on secure-storage failure',
    () async {
      // Run with: flutter test --dart-define=FANSIVIBE_ENV=production test/secure_token_storage_prod_test.dart
      if (!AppConfig.isProduction) {
        return;
      }
      LocalStorage.authToken = 'stale-plaintext-token';
      await SecureTokenStorage.init(secure: const _FailingSecureStorage());

      expect(LocalStorage.authToken, isNull);
      expect(SecureTokenStorage.currentToken, isNull);

      await SecureTokenStorage.writeToken('session-memory-only');
      expect(SecureTokenStorage.currentToken, 'session-memory-only');
      expect(LocalStorage.authToken, isNull);

      await SecureTokenStorage.deleteToken();
      expect(SecureTokenStorage.currentToken, isNull);
      expect(LocalStorage.authToken, isNull);
    },
  );
}
