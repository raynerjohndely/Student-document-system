// Keep the Flutter SDK Material 3 import compatible across stable SDK versions.
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/session.dart';
import '../services/records_api.dart';
import '../widgets/common.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final form = GlobalKey<FormState>();
  final username = TextEditingController();
  final password = TextEditingController();
  bool busy = false;
  bool obscure = true;

  @override
  void dispose() {
    username.dispose();
    password.dispose();
    super.dispose();
  }

  Future<void> submit() async {
    if (!form.currentState!.validate()) return;
    setState(() => busy = true);
    try {
      await context.read<Session>().login(username.text.trim(), password.text);
    } catch (error) {
      if (mounted) feedback(context, errorText(error));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 430),
            child: Form(
              key: form,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Icon(
                    Icons.school_outlined,
                    size: 54,
                    color: Color(0xff1e3a5f),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'Student Records',
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.headlineMedium,
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'Sign in to your student or records office account.',
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 24),
                  field('Username', username),
                  const SizedBox(height: 12),
                  field(
                    'Password',
                    password,
                    obscure: obscure,
                    suffix: IconButton(
                      tooltip: obscure ? 'Show password' : 'Hide password',
                      onPressed: () => setState(() => obscure = !obscure),
                      icon: Icon(
                        obscure ? Icons.visibility : Icons.visibility_off,
                      ),
                    ),
                  ),
                  const SizedBox(height: 16),
                  FilledButton(
                    onPressed: busy ? null : submit,
                    child: Text(busy ? 'Signing in…' : 'Sign in'),
                  ),
                  TextButton(
                    onPressed: busy
                        ? null
                        : () => Navigator.of(context).push(
                            MaterialPageRoute<void>(
                              builder: (_) => const RegisterScreen(),
                            ),
                          ),
                    child: const Text('Create a student account'),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});
  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final form = GlobalKey<FormState>();
  final inputs = List.generate(9, (_) => TextEditingController());
  bool busy = false;
  bool obscure = true;

  @override
  void dispose() {
    for (final input in inputs) {
      input.dispose();
    }
    super.dispose();
  }

  Future<void> submit() async {
    if (!form.currentState!.validate()) return;
    setState(() => busy = true);
    final values = inputs.map((input) => input.text.trim()).toList();
    try {
      await context.read<Session>().api.post('auth/register/', {
        'first_name': values[0],
        'last_name': values[1],
        'username': values[2],
        'email': values[3],
        'password': inputs[4].text,
        'contact_number': values[5],
        'student_profile': {
          'student_id': values[6],
          'program': values[7],
          'year_level': int.parse(values[8]),
        },
      });
      if (mounted) {
        feedback(context, 'Account created. Sign in to get started.');
        Navigator.pop(context);
      }
    } catch (error) {
      if (mounted) feedback(context, errorText(error));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    const labels = [
      'First name',
      'Last name',
      'Username',
      'Email',
      'Password',
      'Contact number',
      'Student ID',
      'Program',
      'Year level',
    ];
    return Scaffold(
      appBar: AppBar(title: const Text('Student registration')),
      body: Form(
        key: form,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            for (var i = 0; i < labels.length; i++)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: field(
                  labels[i],
                  inputs[i],
                  email: i == 3,
                  number: i == 8,
                  required: i != 5,
                  obscure: i == 4 && obscure,
                  suffix: i == 4
                      ? IconButton(
                          tooltip: obscure ? 'Show password' : 'Hide password',
                          onPressed: () => setState(() => obscure = !obscure),
                          icon: Icon(
                            obscure ? Icons.visibility : Icons.visibility_off,
                          ),
                        )
                      : null,
                ),
              ),
            FilledButton(
              onPressed: busy ? null : submit,
              child: Text(busy ? 'Creating account…' : 'Register'),
            ),
          ],
        ),
      ),
    );
  }
}
