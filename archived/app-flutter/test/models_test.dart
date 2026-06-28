import 'package:flutter_test/flutter_test.dart';
import 'package:soc_app/models/alert.dart';
import 'package:soc_app/models/host.dart';

void main() {
  group('Host', () {
    test('fromJson parses correctly', () {
      final h = Host.fromJson({'id': 'srv-01', 'ip': '10.0.0.1', 'hostname': 'srv01'});
      expect(h.id, 'srv-01');
      expect(h.ip, '10.0.0.1');
      expect(h.hostname, 'srv01');
    });

    test('fromJson handles empty map', () {
      final h = Host.fromJson({});
      expect(h.id, '');
      expect(h.ip, '');
      expect(h.hostname, '');
    });
  });

  group('Alert', () {
    test('fromJson parses correctly', () {
      final a = Alert.fromJson({
        'alert_id': 'abc-123',
        'timestamp': '2026-06-27T16:00:00Z',
        'rule_name': 'test_rule',
        'severity': 'high',
        'source': 'sigma',
        'iocs': ['10.0.0.5'],
        'host': {'id': 'h1', 'ip': '10.0.0.1', 'hostname': 'srv01'},
        'status': 'new',
      });
      expect(a.alertId, 'abc-123');
      expect(a.ruleName, 'test_rule');
      expect(a.severity, 'high');
      expect(a.host.ip, '10.0.0.1');
    });

    test('severityColor maps correctly', () {
      expect(Alert.fromJson({'alert_id': 'a', 'host': {}, 'iocs': [], 'status': '', 'timestamp': '', 'rule_name': '', 'source': '', 'severity': 'critical'}).severityColor, 'red');
      expect(Alert.fromJson({'alert_id': 'a', 'host': {}, 'iocs': [], 'status': '', 'timestamp': '', 'rule_name': '', 'source': '', 'severity': 'low'}).severityColor, 'grey');
    });
  });
}
