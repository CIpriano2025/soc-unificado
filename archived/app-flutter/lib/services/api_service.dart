import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class ApiService {
  final String baseUrl;
  String? _apiKey;

  ApiService(this.baseUrl);

  Future<bool> login(String apiKey) async {
    _apiKey = apiKey;
    final result = await getAlerts('new');
    if (result != null) {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('api_key', apiKey);
      await prefs.setString('base_url', baseUrl);
      return true;
    }
    return false;
  }

  Future<void> loadSaved() async {
    final prefs = await SharedPreferences.getInstance();
    _apiKey = prefs.getString('api_key');
  }

  bool get isLoggedIn => _apiKey != null;

  Map<String, String> get _headers => {
    'Authorization': 'Bearer $_apiKey',
    'Content-Type': 'application/json',
  };

  Future<List<Map<String, dynamic>>?> getAlerts(String status) async {
    if (_apiKey == null) return null;
    try {
      final resp = await http
          .get(Uri.parse('$baseUrl/api/v1/alerts?status=$status'), headers: _headers)
          .timeout(const Duration(seconds: 10));
      if (resp.statusCode == 200) {
        final List<dynamic> data = json.decode(resp.body);
        return data.cast<Map<String, dynamic>>();
      }
    } catch (_) {}
    return null;
  }

  Future<bool> takeAction(String alertId, String action, String approvedBy) async {
    if (_apiKey == null) return false;
    try {
      final resp = await http
          .post(
            Uri.parse('$baseUrl/api/v1/alerts/$alertId/action'),
            headers: _headers,
            body: json.encode({'action': action, 'approved_by': approvedBy}),
          )
          .timeout(const Duration(seconds: 10));
      return resp.statusCode == 200;
    } catch (_) {
      return false;
    }
  }
}
