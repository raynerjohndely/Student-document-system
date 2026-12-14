// Keep the Flutter SDK Material 3 import compatible across stable SDK versions.
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:student_records/models/records.dart';
import 'package:student_records/providers/session.dart';
import 'package:student_records/screens/auth.dart';
import 'package:student_records/services/records_api.dart';
import 'package:student_records/widgets/common.dart';

void main() {
  testWidgets(
    'Sign in validates blank fields and toggles password visibility',
    (tester) async {
      await tester.pumpWidget(
        ChangeNotifierProvider(
          create: (_) => Session(RecordsApi()),
          child: const MaterialApp(home: LoginScreen()),
        ),
      );
      await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
      await tester.pump();
      expect(find.text('Enter Username'), findsOneWidget);
      expect(find.text('Enter Password'), findsOneWidget);
      await tester.tap(find.byTooltip('Show password'));
      await tester.pump();
      expect(find.byTooltip('Hide password'), findsOneWidget);
    },
  );

  testWidgets('Status chip renders the student-facing label', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(home: Scaffold(body: StatusChip('ready_for_release'))),
    );
    expect(find.text('Ready for Release'), findsOneWidget);
  });

  testWidgets('Demo sign-in lets users update the server URL', (tester) async {
    FlutterSecureStorage.setMockInitialValues({});
    final api = RecordsApi(allowServerOverride: true);
    await tester.pumpWidget(
      ChangeNotifierProvider(
        create: (_) => Session(api),
        child: const MaterialApp(home: LoginScreen()),
      ),
    );
    await tester.tap(find.text('Server settings'));
    await tester.pumpAndSettle();
    final serverField = find.widgetWithText(TextFormField, 'Server URL');
    await tester.enterText(serverField, 'invalid');
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Enter a server URL'), findsOneWidget);
    await tester.enterText(serverField, 'http://192.168.1.20:8001');
    await tester.tap(find.text('Save'));
    await tester.pumpAndSettle();
    expect(api.baseUrl, 'http://192.168.1.20:8001/api/');
    expect(find.text('Server URL'), findsNothing);
  });

  test('List parser understands paginated and plain API responses', () {
    expect(
      rows({
        'results': [
          {'id': 42},
        ],
      }).single['id'],
      42,
    );
    expect(
      rows([
        {'id': 9},
      ]).single['id'],
      9,
    );
    expect(rows(null), isEmpty);
    expect(prettyDate('invalid'), isEmpty);
  });
}
