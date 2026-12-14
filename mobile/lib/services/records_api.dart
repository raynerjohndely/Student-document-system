import 'dart:io';

import 'package:dio/dio.dart';
import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:path_provider/path_provider.dart';
import '../models/records.dart';
import '../utils/config.dart';

class RecordsApi {
  RecordsApi({
    this.storage = const FlutterSecureStorage(),
    this.allowServerOverride = appFlavor == 'demo',
  }) {
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) {
          if (access != null) {
            options.headers['Authorization'] = 'Bearer $access';
          }
          handler.next(options);
        },
        onError: (error, handler) async {
          final request = error.requestOptions;
          if (error.response?.statusCode != 401 ||
              request.extra['retried'] == true ||
              request.path.startsWith('auth/login') ||
              refreshToken == null) {
            return handler.next(error);
          }
          try {
            final used = request.headers['Authorization'];
            if (used == 'Bearer $access') {
              _renewal ??= _renew().whenComplete(() => _renewal = null);
              await _renewal;
            }
            request.headers['Authorization'] = 'Bearer $access';
            request.extra['retried'] = true;
            if (request.data is FormData) {
              request.data = (request.data as FormData).clone();
            }
            handler.resolve(await dio.fetch<dynamic>(request));
          } catch (_) {
            handler.next(error);
          }
        },
      ),
    );
  }

  final FlutterSecureStorage storage;
  final bool allowServerOverride;
  final Dio dio = Dio(_options());
  final Dio _public = Dio(_options());
  String? access;
  String? refreshToken;
  Future<void>? _renewal;
  void Function()? onExpired;
  String get baseUrl => dio.options.baseUrl;

  static BaseOptions _options() => BaseOptions(
    baseUrl: apiBase.endsWith('/') ? apiBase : '$apiBase/',
    connectTimeout: const Duration(seconds: 12),
    receiveTimeout: const Duration(seconds: 30),
    sendTimeout: const Duration(seconds: 30),
  );

  Future<void> _renew() async {
    try {
      final response = await _public.post<Json>(
        'auth/token/refresh/',
        data: {'refresh': refreshToken},
      );
      await _saveTokens(response.data!);
    } on DioException catch (error) {
      if (error.response?.statusCode == 401 ||
          error.response?.statusCode == 400) {
        await clear();
        onExpired?.call();
      }
      rethrow;
    }
  }

  Future<void> _saveTokens(Json tokens) async {
    access = tokens['access'] as String;
    refreshToken = tokens['refresh'] as String? ?? refreshToken;
    await storage.write(key: 'tokenApiBase', value: baseUrl);
    await storage.write(key: 'access', value: access);
    await storage.write(key: 'refresh', value: refreshToken);
  }

  Future<void> restore() async {
    if (allowServerOverride) {
      final savedBase = await storage.read(key: 'demoApiBase');
      if (savedBase != null) _setBaseUrl(normalizeApiBase(savedBase));
    }
    access = await storage.read(key: 'access');
    refreshToken = await storage.read(key: 'refresh');
    if ((access != null || refreshToken != null) &&
        await storage.read(key: 'tokenApiBase') != baseUrl) {
      await clear();
    }
  }

  void _setBaseUrl(String url) {
    dio.options.baseUrl = _public.options.baseUrl = url;
  }

  Future<void> configureServer(String address) async {
    if (!allowServerOverride) throw StateError('The server address is fixed.');
    final url = normalizeApiBase(address);
    if (url == baseUrl) return;
    await clear();
    await storage.write(key: 'demoApiBase', value: url);
    _setBaseUrl(url);
  }

  Future<void> clear() async {
    access = refreshToken = null;
    await storage.delete(key: 'access');
    await storage.delete(key: 'refresh');
    await storage.delete(key: 'tokenApiBase');
  }

  Future<void> login(String username, String password) async {
    final response = await _public.post<Json>(
      'auth/login/',
      data: {'username': username, 'password': password},
    );
    await _saveTokens(response.data!);
  }

  Future<void> logout() async {
    try {
      if (refreshToken != null) {
        // Ensure a stale access token does not rotate the refresh token mid-logout.
        await _renew();
        await dio.post<void>('auth/logout/', data: {'refresh': refreshToken});
      }
    } finally {
      await clear();
    }
  }

  Future<Json> get(String route) async => (await dio.get<Json>(route)).data!;

  Future<List<Json>> list(String route) async {
    final result = <Json>[];
    String? next = route;
    while (next != null) {
      final response = await dio.get<dynamic>(next);
      final data = response.data;
      result.addAll(rows(data));
      final uri = data is Map ? Uri.tryParse('${data['next'] ?? ''}') : null;
      // Keep pagination on the configured API origin.
      next = uri == null || uri.path.isEmpty
          ? null
          : '${uri.path.replaceFirst(RegExp(r'^.*?/api/'), '')}?${uri.query}';
    }
    return result;
  }

  Future<Json> post(String route, [Object? data]) async =>
      (await dio.post<Json>(route, data: data)).data!;

  Future<Json> patch(String route, [Object? data]) async =>
      (await dio.patch<Json>(route, data: data)).data!;

  Future<File> download(int id, String filename) async {
    final folder = await (await getTemporaryDirectory()).createTemp('records-');
    final safeName = filename.replaceAll(RegExp(r'[^a-zA-Z0-9_.-]'), '_');
    final file = File('${folder.path}/attachment-$id-$safeName');
    final response = await dio.get<List<int>>(
      'attachments/$id/download/',
      options: Options(responseType: ResponseType.bytes),
    );
    return file.writeAsBytes(response.data!);
  }
}

String errorText(Object error) {
  if (error is! DioException) return error.toString();
  final data = error.response?.data;
  if (data is Map) {
    return data.entries
        .map(
          (entry) =>
              '${entry.key == 'detail' ? '' : '${entry.key}: '}${entry.value}',
        )
        .join('\n');
  }
  return switch (error.response?.statusCode) {
    401 => 'Sign in again to continue.',
    403 => 'You do not have permission for this action.',
    413 => 'The upload is too large.',
    429 => 'Too many attempts. Try again shortly.',
    500 || 502 || 503 => 'The records service is unavailable.',
    _ =>
      'Could not reach the records service. Check your connection and API address.',
  };
}
