// Keep the Flutter SDK Material 3 import compatible across stable SDK versions.
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import '../models/records.dart';
import '../services/records_api.dart';

class WorkflowConfirmation extends StatelessWidget {
  const WorkflowConfirmation({
    super.key,
    required this.action,
    required this.requestNumber,
    required this.message,
    this.destructive = false,
  });

  final String action;
  final String requestNumber;
  final String message;
  final bool destructive;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;
    final accent = destructive ? colors.error : colors.primary;
    return AlertDialog(
      scrollable: true,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
      icon: Align(
        alignment: AlignmentDirectional.centerStart,
        child: DecoratedBox(
          decoration: BoxDecoration(
            color: destructive
                ? colors.errorContainer
                : colors.primaryContainer,
            borderRadius: BorderRadius.circular(12),
          ),
          child: Padding(
            padding: const EdgeInsets.all(10),
            child: Icon(Icons.priority_high_rounded, color: accent),
          ),
        ),
      ),
      title: Text('$action?', textAlign: TextAlign.start),
      content: Text.rich(
        TextSpan(
          children: [
            TextSpan(
              text: 'Request $requestNumber. ',
              style: const TextStyle(fontWeight: FontWeight.w600),
            ),
            TextSpan(text: message),
          ],
        ),
      ),
      actions: [
        TextButton(
          autofocus: true,
          onPressed: () => Navigator.pop(context, false),
          child: const Text('Cancel'),
        ),
        FilledButton(
          style: FilledButton.styleFrom(
            backgroundColor: accent,
            foregroundColor: destructive ? colors.onError : colors.onPrimary,
          ),
          onPressed: () => Navigator.pop(context, true),
          child: Text(action),
        ),
      ],
    );
  }
}

class StatusChip extends StatelessWidget {
  const StatusChip(this.status, {super.key});
  final String status;

  @override
  Widget build(BuildContext context) {
    final color = switch (status) {
      'under_verification' => Colors.deepOrange.shade900,
      'for_processing' => Colors.blue.shade900,
      'ready_for_release' => Colors.deepPurple.shade900,
      'released' => Colors.green.shade900,
      'rejected' => Colors.red.shade900,
      _ => Colors.blueGrey.shade900,
    };
    return Chip(
      label: Text(
        statusNames[status] ?? status,
        style: TextStyle(color: color),
      ),
      backgroundColor: color.withValues(alpha: .09),
      side: BorderSide.none,
      visualDensity: VisualDensity.compact,
    );
  }
}

class EmptyState extends StatelessWidget {
  const EmptyState(this.message, {super.key, this.icon = Icons.inbox_outlined});
  final String message;
  final IconData icon;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.all(28),
    child: Column(
      children: [
        Icon(icon, size: 32),
        const SizedBox(height: 10),
        Text(message),
      ],
    ),
  );
}

class RemoteList<T> extends StatelessWidget {
  const RemoteList({
    super.key,
    required this.future,
    required this.refresh,
    required this.content,
  });
  final Future<T> future;
  final Future<void> Function() refresh;
  final List<Widget> Function(T) content;

  @override
  Widget build(BuildContext context) => FutureBuilder<T>(
    future: future,
    builder: (context, snapshot) {
      if (snapshot.connectionState == ConnectionState.waiting &&
          snapshot.data == null) {
        return const Center(child: CircularProgressIndicator());
      }
      return RefreshIndicator(
        onRefresh: refresh,
        child: ListView(
          padding: const EdgeInsets.all(16),
          physics: const AlwaysScrollableScrollPhysics(),
          children: snapshot.hasError
              ? [
                  Text(errorText(snapshot.error!)),
                  TextButton(onPressed: refresh, child: const Text('Retry')),
                ]
              : content(snapshot.data as T),
        ),
      );
    },
  );
}

TextFormField field(
  String label,
  TextEditingController controller, {
  bool required = true,
  bool number = false,
  bool email = false,
  bool obscure = false,
  Widget? suffix,
  int lines = 1,
}) => TextFormField(
  controller: controller,
  keyboardType: number
      ? TextInputType.number
      : email
      ? TextInputType.emailAddress
      : null,
  obscureText: obscure,
  maxLines: lines,
  decoration: InputDecoration(labelText: label, suffixIcon: suffix),
  validator: (value) {
    if (required && (value ?? '').trim().isEmpty) return 'Enter $label';
    if (number && int.tryParse(value ?? '') == null) {
      return 'Enter a whole number';
    }
    if (email && !RegExp(r'^\S+@\S+\.\S+$').hasMatch(value ?? '')) {
      return 'Enter a valid email';
    }
    return null;
  },
);

void feedback(BuildContext context, String message) {
  ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
}
