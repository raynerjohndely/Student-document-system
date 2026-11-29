import 'package:dio/dio.dart';
import 'package:file_picker/file_picker.dart';
// Keep the Flutter SDK Material 3 import compatible across stable SDK versions.
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';
import '../models/records.dart';
import '../providers/session.dart';
import '../services/records_api.dart';
import '../widgets/common.dart';

class CatalogScreen extends StatefulWidget {
  const CatalogScreen({super.key});
  @override
  State<CatalogScreen> createState() => _CatalogScreenState();
}

class _CatalogScreenState extends State<CatalogScreen> {
  late Future<List<Json>> documents;

  @override
  void initState() {
    super.initState();
    documents = context.read<Session>().api.list('documents/');
  }

  Future<void> reload() async {
    setState(() => documents = context.read<Session>().api.list('documents/'));
    try {
      await documents;
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) => RemoteList(
    future: documents,
    refresh: reload,
    content: (docs) => [
      if (docs.isEmpty) const EmptyState('There are no available documents.'),
      for (final doc in docs)
        Card(
          child: ListTile(
            leading: const Icon(Icons.description_outlined),
            title: Text(doc['name']),
            subtitle: Text(
              '${doc['code']} · About ${doc['processing_days']} day(s)',
            ),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => Navigator.push<void>(
              context,
              MaterialPageRoute(builder: (_) => DocumentScreen(id: doc['id'])),
            ),
          ),
        ),
    ],
  );
}

class DocumentScreen extends StatefulWidget {
  const DocumentScreen({super.key, required this.id});
  final int id;

  @override
  State<DocumentScreen> createState() => _DocumentScreenState();
}

class _DocumentScreenState extends State<DocumentScreen> {
  late Future<Json> document;

  @override
  void initState() {
    super.initState();
    document = context.read<Session>().api.get('documents/${widget.id}/');
  }

  Future<void> reload() async {
    setState(
      () =>
          document = context.read<Session>().api.get('documents/${widget.id}/'),
    );
    try {
      await document;
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Document details')),
    body: RemoteList(
      future: document,
      refresh: reload,
      content: (doc) {
        final requirements = rows(doc['requirements']);
        return [
          Text(doc['name'], style: Theme.of(context).textTheme.headlineSmall),
          const SizedBox(height: 8),
          Text(doc['description']),
          if ('${doc['guidelines']}'.isNotEmpty)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 10),
              child: Text(doc['guidelines']),
            ),
          Text('Estimated processing: ${doc['processing_days']} day(s)'),
          const SizedBox(height: 16),
          Text(
            'Supporting requirements',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          if (requirements.isEmpty) const Text('No supporting files required.'),
          for (final req in requirements)
            Card(
              child: ListTile(
                title: Text(
                  '${req['name']} · ${req['mandatory'] == true ? 'Required' : 'Optional'}',
                ),
                subtitle: Text(req['instructions']),
              ),
            ),
          FilledButton(
            onPressed: () => Navigator.push<void>(
              context,
              MaterialPageRoute(builder: (_) => SubmitScreen(document: doc)),
            ),
            child: const Text('Request this document'),
          ),
        ];
      },
    ),
  );
}

class SubmitScreen extends StatefulWidget {
  const SubmitScreen({super.key, required this.document});
  final Json document;
  @override
  State<SubmitScreen> createState() => _SubmitScreenState();
}

class _SubmitScreenState extends State<SubmitScreen> {
  final form = GlobalKey<FormState>();
  final copies = TextEditingController(text: '1');
  final purpose = TextEditingController();
  final remarks = TextEditingController();
  Map<int, List<XFile>> attachments = {};
  bool busy = false;

  @override
  void dispose() {
    copies.dispose();
    purpose.dispose();
    remarks.dispose();
    super.dispose();
  }

  Future<void> submit() async {
    if (!form.currentState!.validate()) return;
    final count = int.parse(copies.text);
    if (count < 1 || count > 30) {
      feedback(context, 'Enter between 1 and 30 copies.');
      return;
    }
    final api = context.read<Session>().api;
    final requirements = rows(widget.document['requirements']);
    if (requirements.any(
      (req) =>
          req['mandatory'] == true && (attachments[req['id']]?.isEmpty ?? true),
    )) {
      feedback(context, 'Add an attachment for each required item.');
      return;
    }
    setState(() => busy = true);
    try {
      final body = FormData.fromMap({
        'document': widget.document['id'],
        'copies': count,
        'purpose': purpose.text.trim(),
        'remarks': remarks.text.trim(),
      });
      for (final entry in attachments.entries) {
        for (final file in entry.value) {
          body.files.add(
            MapEntry(
              'requirement_${entry.key}',
              await MultipartFile.fromFile(file.path, filename: file.name),
            ),
          );
        }
      }
      final item = await api.post('requests/', body);
      if (mounted) {
        await Navigator.pushReplacement<void, void>(
          context,
          MaterialPageRoute(
            builder: (_) => Scaffold(
              appBar: AppBar(title: const Text('Request submitted')),
              body: Center(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(
                        Icons.check_circle_outline,
                        size: 64,
                        color: Colors.green,
                      ),
                      const SizedBox(height: 12),
                      Text(
                        item['number'],
                        style: Theme.of(context).textTheme.headlineSmall,
                      ),
                      const Text('Track your submission in My Requests.'),
                      TextButton(
                        onPressed: () => Navigator.popUntil(
                          context,
                          (route) => route.isFirst,
                        ),
                        child: const Text('Return to dashboard'),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        );
      }
    } catch (error) {
      if (mounted) feedback(context, errorText(error));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final count = attachments.values.fold(
      0,
      (sum, files) => sum + files.length,
    );
    return Scaffold(
      appBar: AppBar(title: const Text('New request')),
      body: Form(
        key: form,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(
              widget.document['name'],
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 16),
            field('Number of copies', copies, number: true),
            const SizedBox(height: 12),
            field('Purpose', purpose, lines: 2),
            const SizedBox(height: 12),
            field('Additional remarks', remarks, required: false, lines: 2),
            OutlinedButton.icon(
              icon: const Icon(Icons.attach_file),
              label: Text('Supporting files ($count)'),
              onPressed: busy
                  ? null
                  : () async {
                      final result =
                          await Navigator.push<Map<int, List<XFile>>>(
                            context,
                            MaterialPageRoute(
                              builder: (_) => AttachmentsScreen(
                                requirements: rows(
                                  widget.document['requirements'],
                                ),
                                previous: attachments,
                              ),
                            ),
                          );
                      if (mounted && result != null) {
                        setState(() => attachments = result);
                      }
                    },
            ),
            FilledButton(
              onPressed: busy ? null : submit,
              child: Text(busy ? 'Submitting…' : 'Submit request'),
            ),
          ],
        ),
      ),
    );
  }
}

class AttachmentsScreen extends StatefulWidget {
  const AttachmentsScreen({
    super.key,
    required this.requirements,
    required this.previous,
  });
  final List<Json> requirements;
  final Map<int, List<XFile>> previous;
  @override
  State<AttachmentsScreen> createState() => _AttachmentsScreenState();
}

class _AttachmentsScreenState extends State<AttachmentsScreen> {
  late final selection = widget.previous.map(
    (key, value) => MapEntry(key, [...value]),
  );

  Future<void> pick(int requirement, {bool image = false}) async {
    try {
      final List<XFile> files;
      if (image) {
        files = await ImagePicker().pickMultiImage();
      } else {
        final result = await FilePicker.platform.pickFiles(
          allowMultiple: true,
          type: FileType.custom,
          allowedExtensions: ['pdf', 'jpeg', 'jpg', 'png'],
        );
        files = result?.xFiles ?? [];
      }
      if (mounted) {
        setState(
          () => selection.putIfAbsent(requirement, () => []).addAll(files),
        );
      }
    } catch (error) {
      if (mounted) feedback(context, errorText(error));
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Supporting attachments')),
    body: ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text('Accepted file formats are PDF, JPEG and PNG.'),
        for (final req in widget.requirements)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    req['name'],
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  Text(
                    '${req['mandatory'] == true ? 'Required' : 'Optional'} · ${req['instructions']}',
                  ),
                  for (final file in selection[req['id']] ?? <XFile>[])
                    ListTile(
                      title: Text(file.name),
                      trailing: IconButton(
                        tooltip: 'Remove file',
                        icon: const Icon(Icons.close),
                        onPressed: () =>
                            setState(() => selection[req['id']]!.remove(file)),
                      ),
                    ),
                  Wrap(
                    spacing: 8,
                    children: [
                      TextButton(
                        onPressed: () => pick(req['id']),
                        child: const Text('Choose files'),
                      ),
                      TextButton(
                        onPressed: () => pick(req['id'], image: true),
                        child: const Text('Choose photos'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        if (widget.requirements.isEmpty)
          const EmptyState('This document has no supporting requirements.'),
        FilledButton(
          onPressed: () => Navigator.pop(context, selection),
          child: const Text('Done'),
        ),
      ],
    ),
  );
}
