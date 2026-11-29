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
      if (api.refreshToken != null) user = await api.get('auth/profile/');
    } catch (error) {
      if (api.refreshToken != null) startupError = errorText(error);
    } finally {
      loading = false;
      notifyListeners();
    }
  }

  Future<void> login(String username, String password) async {
    await api.login(username, password);
    final found = await api.get('auth/profile/');
    if (found['role'] == 'admin') {
      await api.logout();
      throw StateError('Administrators sign in through the web dashboard.');
    }
    user = found;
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
