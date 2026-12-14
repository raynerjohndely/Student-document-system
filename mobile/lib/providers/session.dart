import 'package:flutter/foundation.dart';
import '../models/records.dart';
import '../services/records_api.dart';

class Session extends ChangeNotifier {
  Session(this.api) {
    api.onExpired = () {
      user = null;
      notifyListeners();
    };
  }

  final RecordsApi api;
  Json? user;
  bool loading = true;
  String? startupError;
  bool get staff => user?['role'] == 'staff';

  Future<void> restore() async {
    loading = true;
    startupError = null;
    notifyListeners();
    try {
      await api.restore();
      if (api.refreshToken != null) user = await _mobileProfile();
    } catch (error) {
      if (api.refreshToken != null) startupError = errorText(error);
    } finally {
      loading = false;
      notifyListeners();
    }
  }

  Future<void> login(String username, String password) async {
    await api.login(username, password);
    try {
      user = await _mobileProfile();
    } catch (_) {
      if (api.refreshToken != null) await api.clear();
      rethrow;
    }
    startupError = null;
    notifyListeners();
  }

  Future<Json> _mobileProfile() async {
    final found = await api.get('auth/profile/');
    if (found['role'] == 'admin') {
      await api.logout();
      throw StateError('Administrators sign in through the web dashboard.');
    }
    return found;
  }

  Future<void> configureServer(String address) async {
    final previous = api.baseUrl;
    await api.configureServer(address);
    if (api.baseUrl == previous) return;
    user = null;
    startupError = null;
    notifyListeners();
  }

  Future<void> update(Json values) async {
    user = await api.patch('auth/profile/', values);
    notifyListeners();
  }

  Future<void> logout() async {
    try {
      await api.logout();
    } finally {
      user = null;
      startupError = null;
      notifyListeners();
    }
  }
}
