const apiBase = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://10.0.2.2:8000/api/',
);

String normalizeApiBase(String address) {
  final uri = Uri.tryParse(address.trim());
  if (uri == null ||
      !const {'http', 'https'}.contains(uri.scheme) ||
      uri.host.isEmpty ||
      uri.userInfo.isNotEmpty ||
      uri.hasQuery ||
      uri.hasFragment ||
      !const {'', '/', '/api', '/api/'}.contains(uri.path)) {
    throw const FormatException(
      'Enter a server URL such as http://192.168.1.20:8001.',
    );
  }
  return uri.replace(path: '/api/').toString();
}
