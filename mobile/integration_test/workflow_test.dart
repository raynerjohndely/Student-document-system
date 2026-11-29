import 'package:dio/dio.dart';
// Keep the Flutter SDK Material 3 import compatible across stable SDK versions.
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:provider/provider.dart';
import 'package:student_records/main.dart';
import 'package:student_records/models/records.dart';
import 'package:student_records/providers/session.dart';
import 'package:student_records/services/records_api.dart';
import 'package:student_records/utils/config.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  const password = String.fromEnvironment('DEMO_PASSWORD');
  const image = [
    137,
    80,
    78,
    71,
    13,
    10,
    26,
    10,
    0,
    0,
    0,
    13,
    73,
    72,
    68,
    82,
    0,
    0,
    0,
    1,
    0,
    0,
    0,
    1,
    8,
    4,
    0,
    0,
    0,
    181,
    28,
    12,
    2,
    0,
    0,
    0,
    11,
    73,
    68,
    65,
    84,
    120,
    218,
    99,
    100,
    248,
    15,
    0,
    1,
    5,
    1,
    1,
    39,
    24,
    227,
    102,
    0,
    0,
    0,
    0,
    73,
    69,
    78,
    68,
    174,
    66,
    96,
    130,
  ];

  Future<RecordsApi> authenticate(String username) async {
    final api = RecordsApi();
    final direct = Dio(
      BaseOptions(
        baseUrl: apiBase,
        connectTimeout: const Duration(seconds: 10),
      ),
    );
    final tokens = await direct.post<Json>(
      'auth/login/',
      data: {'username': username, 'password': password},
    );
    api.access = tokens.data!['access'] as String;
    return api;
  }

  testWidgets(
    'Android client submits and reads released and rejected requests',
    (tester) async {
      final student = Session(RecordsApi())..loading = false;
      await tester.pumpWidget(
        ChangeNotifierProvider.value(value: student, child: const RecordsApp()),
      );
      await tester.enterText(find.byType(TextFormField).at(0), 'demo_student');
      await tester.enterText(find.byType(TextFormField).at(1), password);
      await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
      final deadline = DateTime.now().add(const Duration(seconds: 30));
      while (find.text('Student dashboard').evaluate().isEmpty &&
          DateTime.now().isBefore(deadline)) {
        await tester.pump(const Duration(milliseconds: 100));
        await Future<void>.delayed(const Duration(milliseconds: 150));
      }
      expect(find.text('Student dashboard'), findsOneWidget);

      final admin = await authenticate('demo_admin');
      final staff = await authenticate('demo_staff');
      final catalog = await student.api.list('documents/');
      final document = catalog.firstWhere((row) => row['code'] == 'COE');
      final requirement = rows(document['requirements']).single['id'];
      final personnel = await staff.get('auth/profile/');

      Future<Json> submit(String purpose) {
        final data = FormData.fromMap({
          'document': document['id'],
          'copies': 1,
          'purpose': purpose,
        });
        data.files.add(
          MapEntry(
            'requirement_$requirement',
            MultipartFile.fromBytes(image, filename: 'sample.png'),
          ),
        );
        return student.api.post('requests/', data);
      }

      final item = await submit('Android release integration');
      final route = 'requests/${item['id']}/';
      await admin.post('${route}assign/', {'personnel': personnel['id']});
      await staff.post('${route}start-verification/');
      final file = rows((await staff.get(route))['attachments']).single;
      expect(
        (await staff.download(file['id'], file['original_name'])).lengthSync(),
        image.length,
      );
      await staff.post('${route}verify/', {
        'requirement': requirement,
        'verified': true,
      });
      await staff.post('${route}approve/');
      await staff.post('${route}ready/', {
        'instructions': 'Bring your sample ID.',
      });
      expect(
        (await student.api.get(route))['release_instructions'],
        'Bring your sample ID.',
      );
      await staff.post('${route}release/', {
        'recipient': 'Demo Student',
        'method': 'pickup',
      });
      final completed = await student.api.get(route);
      expect(completed['status'], 'released');
      expect(
        (await student.api.list('${route}history/')).last['status'],
        'released',
      );
      expect(
        (await student.api.list('notifications/')).any(
          (note) =>
              note['request'] == item['id'] && note['title'] == 'Released',
        ),
        isTrue,
      );
      expect(
        (await admin.get(
          'reports/dashboard/?status=released',
        ))['completion_rate'],
        100,
      );

      final denied = await submit('Android rejection integration');
      final deniedRoute = 'requests/${denied['id']}/';
      await admin.post('${deniedRoute}assign/', {'personnel': personnel['id']});
      await staff.post('${deniedRoute}start-verification/');
      await staff.post('${deniedRoute}verify/', {
        'requirement': requirement,
        'verified': false,
      });
      await staff.post('${deniedRoute}reject/', {
        'reason': 'Image is unreadable.',
      });
      expect(
        (await student.api.get(deniedRoute))['rejection_reason'],
        'Image is unreadable.',
      );
      await student.logout();
      await tester.pumpAndSettle();
    },
    skip: password.isEmpty,
  );
}
