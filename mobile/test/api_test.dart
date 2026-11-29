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
}
