import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:student_records/services/records_api.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('API attaches JWT and retrieves all result pages', () async {
    FlutterSecureStorage.setMockInitialValues({
      'access': 'test-access',
      'refresh': 'test-refresh',
      'tokenApiBase': RecordsApi().baseUrl,
    });
    final api = RecordsApi();
    await api.restore();
    api.dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (request, handler) {
          expect(request.headers['Authorization'], 'Bearer test-access');
          final second = request.uri.queryParameters['page'] == '2';
          handler.resolve(
            Response(
              requestOptions: request,
              statusCode: 200,
              data: {
                'next': second
                    ? null
                    : 'http://10.0.2.2:8000/api/requests/?page=2',
                'results': [
                  {'id': second ? 2 : 1},
                ],
              },
            ),
          );
        },
      ),
    );
    expect((await api.list('requests/')).map((item) => item['id']), [1, 2]);
    await api.clear();
    expect(api.access, isNull);
  });

  test('Changing servers clears tokens and persists the new URL', () async {
    final api = RecordsApi(allowServerOverride: true);
    FlutterSecureStorage.setMockInitialValues({
      'access': 'old-access',
      'refresh': 'old-refresh',
      'tokenApiBase': api.baseUrl,
    });
    await api.restore();
    expect(api.access, 'old-access');
    await expectLater(
      api.configureServer('ftp://192.168.1.20'),
      throwsFormatException,
    );
    expect(api.access, 'old-access');

    await api.configureServer('http://192.168.1.20:8001');
    final reopened = RecordsApi(allowServerOverride: true);
    await reopened.restore();
    expect(reopened.baseUrl, 'http://192.168.1.20:8001/api/');
    expect(reopened.access, isNull);
    expect(reopened.refreshToken, isNull);
  });

  test(
    'Legacy tokens without a recorded server require a new sign-in',
    () async {
      FlutterSecureStorage.setMockInitialValues({'refresh': 'old-refresh'});
      final api = RecordsApi();
      await api.restore();
      expect(api.refreshToken, isNull);
    },
  );
}
