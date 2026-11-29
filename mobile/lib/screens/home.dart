import 'dart:async';

// Keep the Flutter SDK Material 3 import compatible across stable SDK versions.
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../models/records.dart';
import '../providers/session.dart';
import '../services/records_api.dart';
import '../widgets/common.dart';
import 'catalog.dart';
import 'requests.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> with WidgetsBindingObserver {
  int index = 0;
  int unread = 0;
  int version = 0;
  final List<NavigationDestination> student = const [
    NavigationDestination(icon: Icon(Icons.home_outlined), label: 'Home'),
    NavigationDestination(
      icon: Icon(Icons.description_outlined),
      label: 'Documents',
    ),
    NavigationDestination(icon: Icon(Icons.list_alt), label: 'My Requests'),
    NavigationDestination(
      icon: Icon(Icons.notifications_outlined),
      label: 'Notifications',
    ),
    NavigationDestination(icon: Icon(Icons.person_outline), label: 'Profile'),
  ];
  final List<NavigationDestination> staff = const [
    NavigationDestination(icon: Icon(Icons.home_outlined), label: 'Home'),
    NavigationDestination(
      icon: Icon(Icons.assignment_outlined),
      label: 'Assigned',
    ),
    NavigationDestination(icon: Icon(Icons.task_alt), label: 'Completed'),
    NavigationDestination(
      icon: Icon(Icons.notifications_outlined),
      label: 'Notifications',
    ),
    NavigationDestination(icon: Icon(Icons.person_outline), label: 'Profile'),
  ];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    unawaited(count());
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      unawaited(count());
      if (mounted && index == 3) setState(() => version++);
    }
  }

  Future<void> count() async {
    try {
      final response = await context.read<Session>().api.get(
        'notifications/unread-count/',
      );
      if (mounted) setState(() => unread = response['count'] as int);
    } catch (_) {}
  }

  void select(int value) {
    setState(() => index = value);
    unawaited(count());
  }

  @override
  Widget build(BuildContext context) {
    final isStaff = context.watch<Session>().staff;
    final destinations = [...(isStaff ? staff : student)];
    destinations[3] = NavigationDestination(
      icon: Badge(
        label: Text('$unread'),
        isLabelVisible: unread > 0,
        child: const Icon(Icons.notifications_outlined),
      ),
      label: 'Notifications',
    );
    return Scaffold(
      appBar: AppBar(
        title: Text(index == 0 ? 'Student Records' : destinations[index].label),
      ),
      body: switch (index) {
        0 => RequestsScreen(summary: true, openDocuments: () => select(1)),
        1 when isStaff => const RequestsScreen(key: ValueKey('assigned')),
        1 => const CatalogScreen(),
        2 => RequestsScreen(
          key: const ValueKey('requests'),
          completed: isStaff,
        ),
        3 => NotificationsScreen(key: ValueKey(version), onChange: count),
        _ => const ProfileScreen(),
      },
      bottomNavigationBar: NavigationBar(
        selectedIndex: index,
        onDestinationSelected: select,
        destinations: destinations,
      ),
    );
  }
}

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key, required this.onChange});
  final Future<void> Function() onChange;
  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  late Future<List<Json>> items;
  bool busy = false;
  RecordsApi get api => context.read<Session>().api;

  @override
  void initState() {
    super.initState();
    items = api.list('notifications/');
  }

  Future<void> reload() async {
    setState(() => items = api.list('notifications/'));
    await widget.onChange();
    try {
      await items;
    } catch (_) {}
  }

  Future<void> read([int? id]) async {
    if (busy) return;
    final navigator = Navigator.of(context);
    setState(() => busy = true);
    try {
      if (id == null) {
        await api.post('notifications/read-all/');
      } else {
        await api.patch('notifications/$id/read/');
      }
      if (mounted) await reload();
    } catch (error) {
      if (navigator.mounted && mounted) feedback(context, errorText(error));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> open(Json notification) async {
    if (notification['read'] != true) await read(notification['id']);
    if (!mounted) return;
    await Navigator.push<void>(
      context,
      MaterialPageRoute(
        builder: (_) => RequestDetail(id: notification['request']),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => RemoteList(
    future: items,
    refresh: reload,
    content: (records) => [
      if (records.isEmpty) const EmptyState('You have no notifications.'),
      if (records.any((record) => record['read'] == false))
        Align(
          alignment: Alignment.centerRight,
          child: TextButton(
            onPressed: busy ? null : () => read(),
            child: const Text('Mark all as read'),
          ),
        ),
      for (final note in records)
        Card(
          child: ListTile(
            leading: Icon(
              note['read'] == true
                  ? Icons.notifications_none
                  : Icons.notifications_active,
            ),
            title: Text(note['title']),
            subtitle: Text(
              '${note['message']}\n${prettyDate(note['created_at'])}',
            ),
            onTap: busy ? null : () => open(note),
          ),
        ),
    ],
  );
}

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});
  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final form = GlobalKey<FormState>();
  final fields = <String, TextEditingController>{};
  bool busy = false;

  @override
  void initState() {
    super.initState();
    final user = context.read<Session>().user!;
    final profile = user['student_profile'] as Json? ?? {};
    for (final entry in {...user, ...profile}.entries) {
      fields[entry.key] = TextEditingController(text: '${entry.value ?? ''}');
    }
  }

  @override
  void dispose() {
    for (final controller in fields.values) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> save() async {
    if (!form.currentState!.validate()) return;
    final session = context.read<Session>();
    setState(() => busy = true);
    try {
      final keys = [
        'first_name',
        'last_name',
        'email',
        'contact_number',
        if (!session.staff) 'program',
      ];
      await session.update({
        for (final key in keys)
          if (fields.containsKey(key)) key: fields[key]!.text.trim(),
        if (fields.containsKey('year_level'))
          'year_level': int.parse(fields['year_level']!.text),
      });
      if (mounted) feedback(context, 'Profile updated.');
    } catch (error) {
      if (mounted) feedback(context, errorText(error));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> logout() async {
    final session = context.read<Session>();
    try {
      await session.logout();
    } catch (error) {
      if (mounted) feedback(context, errorText(error));
    }
  }

  @override
  Widget build(BuildContext context) {
    const labels = {
      'first_name': 'First name',
      'last_name': 'Last name',
      'email': 'Email',
      'contact_number': 'Contact number',
      'program': 'Program',
      'year_level': 'Year level',
    };
    return Form(
      key: form,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          ListTile(
            leading: const Icon(Icons.person_outline),
            title: Text(fields['username']!.text),
            subtitle: fields.containsKey('student_id')
                ? Text('Student ID: ${fields['student_id']!.text}')
                : const Text('Records personnel'),
          ),
          for (final entry in labels.entries)
            if (fields.containsKey(entry.key))
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: field(
                  entry.value,
                  fields[entry.key]!,
                  required: entry.key != 'contact_number',
                  email: entry.key == 'email',
                  number: entry.key == 'year_level',
                ),
              ),
          FilledButton(
            onPressed: busy ? null : save,
            child: const Text('Save profile'),
          ),
          OutlinedButton(
            onPressed: busy ? null : logout,
            child: const Text('Sign out'),
          ),
        ],
      ),
    );
  }
}
