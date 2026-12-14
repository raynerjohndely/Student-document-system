// Keep the Flutter SDK Material 3 import compatible across stable SDK versions.
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:open_filex/open_filex.dart';
import 'package:provider/provider.dart';
import '../models/records.dart';
import '../providers/session.dart';
import '../services/records_api.dart';
import '../widgets/common.dart';

class RequestsScreen extends StatefulWidget {
  const RequestsScreen({
    super.key,
    this.summary = false,
    this.completed = false,
    this.openDocuments,
  });
  final bool summary;
  final bool completed;
  final VoidCallback? openDocuments;

  @override
  State<RequestsScreen> createState() => _RequestsScreenState();
}

class _RequestsScreenState extends State<RequestsScreen> {
  late Future<List<Json>> records;
  String status = '';
  bool get staff => context.read<Session>().staff;

  Future<List<Json>> fetch() {
    final route = staff ? 'staff/assigned-requests/' : 'requests/';
    return context.read<Session>().api.list(
      status.isEmpty ? route : '$route?status=$status',
    );
  }

  @override
  void initState() {
    super.initState();
    records = fetch();
  }

  Future<void> reload() async {
    setState(() => records = fetch());
    try {
      await records;
    } catch (_) {}
  }

  Future<void> open(int id) async {
    await Navigator.push<void>(
      context,
      MaterialPageRoute(builder: (_) => RequestDetail(id: id)),
    );
    if (mounted) await reload();
  }

  @override
  Widget build(BuildContext context) => RemoteList(
    future: records,
    refresh: reload,
    content: (items) {
      final visible = widget.completed
          ? items.where(
              (row) => ['released', 'rejected'].contains(row['status']),
            )
          : items;
      return [
        if (widget.summary) ...[
          Text(
            staff ? 'Records office dashboard' : 'Student dashboard',
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              Chip(label: Text('${items.length} total')),
              for (final entry in statusNames.entries)
                Chip(
                  label: Text(
                    '${items.where((row) => row['status'] == entry.key).length} ${entry.value}',
                  ),
                ),
            ],
          ),
          FilledButton.icon(
            onPressed: widget.openDocuments,
            icon: Icon(staff ? Icons.assignment_outlined : Icons.add),
            label: Text(
              staff ? 'View assigned requests' : 'Request a document',
            ),
          ),
          const SizedBox(height: 12),
          Text(
            'Recent requests',
            style: Theme.of(context).textTheme.titleLarge,
          ),
        ] else if (!widget.completed)
          DropdownButtonFormField<String>(
            initialValue: status,
            decoration: const InputDecoration(labelText: 'Filter by status'),
            items: [
              const DropdownMenuItem(value: '', child: Text('All statuses')),
              for (final entry in statusNames.entries)
                DropdownMenuItem(value: entry.key, child: Text(entry.value)),
            ],
            onChanged: (value) {
              status = value ?? '';
              reload();
            },
          ),
        const SizedBox(height: 8),
        if (visible.isEmpty) const EmptyState('No requests to display.'),
        for (final item in widget.summary ? visible.take(5) : visible)
          Card(
            child: ListTile(
              title: Text(item['number']),
              subtitle: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(item['document_name']),
                  Text(prettyDate(item['submitted_at'])),
                  StatusChip(item['status']),
                ],
              ),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => open(item['id']),
            ),
          ),
      ];
    },
  );
}

class RequestDetail extends StatefulWidget {
  const RequestDetail({super.key, required this.id});
  final int id;
  @override
  State<RequestDetail> createState() => _RequestDetailState();
}

class _RequestDetailState extends State<RequestDetail> {
  late Future<(Json, List<Json>)> details;
  bool opening = false;
  RecordsApi get api => context.read<Session>().api;
  String get route => 'requests/${widget.id}/';

  Future<(Json, List<Json>)> load() async {
    final result = await Future.wait([
      api.get(route),
      api.list('${route}history/'),
    ]);
    return (result[0] as Json, result[1] as List<Json>);
  }

  @override
  void initState() {
    super.initState();
    details = load();
  }

  Future<void> reload() async {
    setState(() => details = load());
    try {
      await details;
    } catch (_) {}
  }

  Future<void> attachment(Json row) async {
    setState(() => opening = true);
    try {
      final file = await api.download(row['id'], row['original_name']);
      final result = await OpenFilex.open(file.path);
      if (mounted && result.type != ResultType.done) {
        feedback(context, result.message);
      }
    } catch (error) {
      if (mounted) feedback(context, errorText(error));
    } finally {
      if (mounted) setState(() => opening = false);
    }
  }

  Future<void> action(
    String requestNumber,
    String code,
    String label, [
    Json? requirement,
  ]) async {
    final changed = await Navigator.push<bool>(
      context,
      MaterialPageRoute(
        builder: (_) => StaffAction(
          route: '$route$code/',
          requestNumber: requestNumber,
          code: code,
          label: label,
          requirement: requirement,
        ),
      ),
    );
    if (mounted && changed == true) await reload();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Request details')),
    body: RemoteList(
      future: details,
      refresh: reload,
      content: (result) {
        final (item, timeline) = result;
        final status = item['status'] as String;
        final staff = context.read<Session>().staff;
        final release = item['release'] as Json?;
        return [
          Text(
            item['number'],
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          Align(alignment: Alignment.centerLeft, child: StatusChip(status)),
          Text(
            item['document_name'],
            style: Theme.of(context).textTheme.titleLarge,
          ),
          Text(
            '${item['copies']} copies · ${prettyDate(item['submitted_at'])}',
          ),
          if (staff) Text('Student: ${item['student_name']}'),
          ListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text('Purpose'),
            subtitle: Text(item['purpose']),
          ),
          if ('${item['remarks']}'.isNotEmpty)
            ListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Student remarks'),
              subtitle: Text(item['remarks']),
            ),
          if ('${item['rejection_reason']}'.isNotEmpty)
            Card(
              child: ListTile(
                leading: const Icon(Icons.error_outline),
                title: const Text('Rejection reason'),
                subtitle: Text(item['rejection_reason']),
              ),
            ),
          if ('${item['release_instructions']}'.isNotEmpty)
            Card(
              child: ListTile(
                leading: const Icon(Icons.info_outline),
                title: const Text('Release instructions'),
                subtitle: Text(item['release_instructions']),
              ),
            ),
          if (release != null)
            ListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Release record'),
              subtitle: Text(
                '${release['recipient']} · ${prettyDate(release['released_at'])}',
              ),
            ),
          Text(
            'Supporting files',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          if (rows(item['attachments']).isEmpty)
            const Text('No supporting files.'),
          for (final file in rows(item['attachments']))
            ListTile(
              leading: const Icon(Icons.attachment),
              title: Text(file['original_name']),
              trailing: const Icon(Icons.open_in_new),
              onTap: opening ? null : () => attachment(file),
            ),
          if (staff && rows(item['verifications']).isNotEmpty) ...[
            Text(
              'Requirement verification',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            for (final requirement in rows(item['verifications']))
              Card(
                child: ListTile(
                  title: Text(
                    '${requirement['name']}${requirement['mandatory'] == true ? ' · Required' : ''}',
                  ),
                  subtitle: Text(
                    '${requirement['instructions']}\n${switch (requirement['verified']) {
                      true => 'Verified',
                      false => 'Deficient',
                      _ => 'Awaiting review',
                    }}',
                  ),
                  trailing: status == 'under_verification'
                      ? const Icon(Icons.edit_outlined)
                      : null,
                  onTap: status == 'under_verification'
                      ? () => action(
                          item['number'],
                          'verify',
                          'Review requirement',
                          requirement,
                        )
                      : null,
                ),
              ),
          ],
          if (staff) ...[
            if (status == 'submitted')
              FilledButton(
                onPressed: () => action(
                  item['number'],
                  'start-verification',
                  'Start verification',
                ),
                child: const Text('Start verification'),
              ),
            if (status == 'under_verification') ...[
              FilledButton(
                onPressed: () =>
                    action(item['number'], 'approve', 'Approve for processing'),
                child: const Text('Approve for processing'),
              ),
              OutlinedButton(
                onPressed: () =>
                    action(item['number'], 'reject', 'Reject request'),
                child: const Text('Reject request'),
              ),
            ],
            if (status == 'for_processing')
              FilledButton(
                onPressed: () =>
                    action(item['number'], 'ready', 'Mark ready for release'),
                child: const Text('Mark ready for release'),
              ),
            if (status == 'ready_for_release')
              FilledButton(
                onPressed: () =>
                    action(item['number'], 'release', 'Record release'),
                child: const Text('Record release'),
              ),
          ],
          const SizedBox(height: 16),
          Text(
            'Tracking timeline',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          for (final step in timeline)
            ListTile(
              leading: const Icon(Icons.radio_button_checked),
              title: Text(statusNames[step['status']] ?? step['status']),
              subtitle: Text(
                '${prettyDate(step['created_at'])}\n${step['remarks']}',
              ),
            ),
        ];
      },
    ),
  );
}

class StaffAction extends StatefulWidget {
  const StaffAction({
    super.key,
    required this.route,
    required this.requestNumber,
    required this.code,
    required this.label,
    this.requirement,
  });
  final String route;
  final String requestNumber;
  final String code;
  final String label;
  final Json? requirement;
  @override
  State<StaffAction> createState() => _StaffActionState();
}

class _StaffActionState extends State<StaffAction> {
  final form = GlobalKey<FormState>();
  final remarks = TextEditingController();
  final internal = TextEditingController();
  final detail = TextEditingController();
  final releaseRemarks = TextEditingController();
  String method = 'pickup';
  late bool verified = widget.requirement?['verified'] == true;
  bool busy = false;
  DateTime? releasedAt;

  @override
  void dispose() {
    remarks.dispose();
    internal.dispose();
    detail.dispose();
    releaseRemarks.dispose();
    super.dispose();
  }

  Future<void> chooseReleaseTime() async {
    final now = DateTime.now();
    final day = await showDatePicker(
      context: context,
      firstDate: DateTime(now.year - 5),
      lastDate: now,
      initialDate: releasedAt ?? now,
    );
    if (!mounted || day == null) return;
    final time = await showTimePicker(
      context: context,
      initialTime: TimeOfDay.fromDateTime(releasedAt ?? now),
    );
    if (!mounted || time == null) return;
    setState(
      () => releasedAt = DateTime(
        day.year,
        day.month,
        day.day,
        time.hour,
        time.minute,
      ),
    );
  }

  Future<void> submit() async {
    if (!form.currentState!.validate()) return;
    final message = switch (widget.code) {
      'start-verification' => 'Move this request to Under Verification.',
      'verify' =>
        'Mark ${widget.requirement!['name']} as ${verified ? 'verified' : 'deficient'}.',
      'approve' =>
        'Move this request to For Processing and notify the student.',
      'reject' =>
        'Close this request and share the rejection reason with the student.',
      'ready' =>
        'Notify the student that the document is ready and share the release instructions.',
      'release' =>
        'Record the release to ${detail.text.trim()} and notify the student. This closes the request.',
      _ => 'Save the changes to this request.',
    };
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => WorkflowConfirmation(
        action: widget.code == 'verify' ? 'Save verification' : widget.label,
        requestNumber: widget.requestNumber,
        message: message,
        destructive: widget.code == 'reject',
      ),
    );
    if (confirmed != true || !mounted) return;
    final api = context.read<Session>().api;
    setState(() => busy = true);
    try {
      await api.post(widget.route, {
        'remarks': remarks.text.trim(),
        'internal_remarks': internal.text.trim(),
        if (widget.code == 'verify') ...{
          'requirement': widget.requirement!['requirement'],
          'verified': verified,
        },
        if (widget.code == 'reject') 'reason': detail.text.trim(),
        if (widget.code == 'ready') 'instructions': detail.text.trim(),
        if (widget.code == 'release') ...{
          'recipient': detail.text.trim(),
          'method': method,
          'release_remarks': releaseRemarks.text.trim(),
          if (releasedAt != null)
            'released_at': releasedAt!.toUtc().toIso8601String(),
        },
      });
      if (mounted) Navigator.pop(context, true);
    } catch (error) {
      if (mounted) feedback(context, errorText(error));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(widget.label)),
    body: Form(
      key: form,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (widget.code == 'verify') ...[
            Text(
              widget.requirement!['name'],
              style: Theme.of(context).textTheme.titleLarge,
            ),
            DropdownButtonFormField<bool>(
              initialValue: verified,
              decoration: const InputDecoration(
                labelText: 'Verification result',
              ),
              items: const [
                DropdownMenuItem(value: true, child: Text('Verified')),
                DropdownMenuItem(value: false, child: Text('Deficient')),
              ],
              onChanged: (value) => setState(() => verified = value ?? false),
            ),
          ],
          if (widget.code == 'reject')
            field('Rejection reason', detail, lines: 3),
          if (widget.code == 'ready')
            field('Release instructions', detail, lines: 3),
          if (widget.code == 'release') ...[
            field('Recipient name', detail),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: method,
              decoration: const InputDecoration(labelText: 'Delivery method'),
              items: const [
                DropdownMenuItem(
                  value: 'pickup',
                  child: Text('Personal pickup'),
                ),
                DropdownMenuItem(
                  value: 'representative',
                  child: Text('Authorized representative'),
                ),
                DropdownMenuItem(
                  value: 'other',
                  child: Text('Other approved method'),
                ),
              ],
              onChanged: (value) => setState(() => method = value ?? 'pickup'),
            ),
            const SizedBox(height: 12),
            field('Release remarks', releaseRemarks, required: false),
            TextButton(
              onPressed: chooseReleaseTime,
              child: Text(
                releasedAt == null
                    ? 'Release time: use current time'
                    : 'Release time: ${prettyDate(releasedAt!.toIso8601String())}',
              ),
            ),
          ],
          const SizedBox(height: 12),
          if (!['verify', 'reject', 'ready'].contains(widget.code)) ...[
            field(
              'Student-visible remarks',
              remarks,
              required: false,
              lines: 2,
            ),
            const SizedBox(height: 12),
          ],
          field('Internal remarks', internal, required: false, lines: 2),
          const SizedBox(height: 12),
          FilledButton(
            onPressed: busy ? null : submit,
            child: Text(busy ? 'Saving…' : 'Save'),
          ),
        ],
      ),
    ),
  );
}
