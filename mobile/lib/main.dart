// Keep the Flutter SDK Material 3 import compatible across stable SDK versions.
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'providers/session.dart';
import 'screens/auth.dart';
import 'screens/home.dart';
import 'services/records_api.dart';
import 'widgets/common.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(
    ChangeNotifierProvider(
      create: (_) => Session(RecordsApi())..restore(),
      child: const RecordsApp(),
    ),
  );
}

class RecordsApp extends StatelessWidget {
  const RecordsApp({super.key});

  @override
  Widget build(BuildContext context) {
    final session = context.watch<Session>();
    return MaterialApp(
      title: 'Student Records',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xff2563eb)),
        scaffoldBackgroundColor: const Color(0xfff8fafc),
        appBarTheme: const AppBarTheme(
          backgroundColor: Color(0xff1e3a5f),
          foregroundColor: Colors.white,
        ),
        cardTheme: const CardThemeData(
          color: Colors.white,
          margin: EdgeInsets.only(bottom: 10),
        ),
        inputDecorationTheme: const InputDecorationTheme(
          border: OutlineInputBorder(),
          filled: true,
          fillColor: Colors.white,
        ),
      ),
      home: session.loading
          ? const Scaffold(
              body: Center(
                child: CircularProgressIndicator(
                  semanticsLabel: 'Loading Student Records',
                ),
              ),
            )
          : session.startupError != null
          ? Scaffold(
              body: Center(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    EmptyState(session.startupError!),
                    FilledButton(
                      onPressed: session.restore,
                      child: const Text('Retry'),
                    ),
                    const ServerSettingsButton(),
                  ],
                ),
              ),
            )
          : session.user == null
          ? const LoginScreen()
          : const HomeScreen(),
    );
  }
}
