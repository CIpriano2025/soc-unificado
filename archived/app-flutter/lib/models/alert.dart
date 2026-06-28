import 'host.dart';

class Alert {
  final String alertId;
  final String timestamp;
  final String ruleName;
  final String severity;
  final String source;
  final List<String> iocs;
  final Host host;
  final String status;

  Alert({
    required this.alertId,
    required this.timestamp,
    required this.ruleName,
    required this.severity,
    required this.source,
    required this.iocs,
    required this.host,
    required this.status,
  });

  factory Alert.fromJson(Map<String, dynamic> json) {
    return Alert(
      alertId: json['alert_id'] as String? ?? '',
      timestamp: json['timestamp'] as String? ?? '',
      ruleName: json['rule_name'] as String? ?? '',
      severity: json['severity'] as String? ?? 'low',
      source: json['source'] as String? ?? '',
      iocs: (json['iocs'] as List<dynamic>?)?.cast<String>() ?? [],
      host: Host.fromJson(json['host'] as Map<String, dynamic>? ?? {}),
      status: json['status'] as String? ?? 'new',
    );
  }

  String get severityColor {
    switch (severity) {
      case 'critical': return 'red';
      case 'high': return 'orange';
      case 'medium': return 'yellow';
      default: return 'grey';
    }
  }
}
