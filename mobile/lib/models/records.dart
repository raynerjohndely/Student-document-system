typedef Json = Map<String, dynamic>;

const statusNames = {
  'submitted': 'Submitted',
  'under_verification': 'Under Verification',
  'for_processing': 'For Processing',
  'ready_for_release': 'Ready for Release',
  'released': 'Released',
  'rejected': 'Rejected',
};

List<Json> rows(dynamic data) =>
    ((data is Map ? data['results'] : data) as List? ?? []).cast<Json>();

String prettyDate(dynamic value) {
  final date = DateTime.tryParse('${value ?? ''}')?.toLocal();
  if (date == null) return '';
  final iso = date.toIso8601String();
  return '${iso.substring(0, 10)} · ${iso.substring(11, 16)}';
}
