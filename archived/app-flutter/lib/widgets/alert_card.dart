import 'package:flutter/material.dart';
import '../models/alert.dart';

class AlertCard extends StatelessWidget {
  final Alert alert;
  final VoidCallback onTap;

  const AlertCard({super.key, required this.alert, required this.onTap});

  Color _sevColor(String s) {
    switch (s) {
      case 'critical': return Colors.red;
      case 'high': return Colors.orange;
      case 'medium': return Colors.amber;
      default: return Colors.grey;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
      child: ListTile(
        leading: Container(
          width: 8,
          height: 48,
          decoration: BoxDecoration(
            color: _sevColor(alert.severity),
            borderRadius: BorderRadius.circular(4),
          ),
        ),
        title: Text(alert.ruleName, style: const TextStyle(fontWeight: FontWeight.w600)),
        subtitle: Text('${alert.host.hostname}  |  ${alert.timestamp.substring(0, 19)}'),
        trailing: _statusChip(alert.status),
        onTap: onTap,
      ),
    );
  }

  Widget _statusChip(String status) {
    Color color;
    switch (status) {
      case 'new':
        color = Colors.red;
      case 'pending_approval':
        color = Colors.orange;
      case 'approved':
        color = Colors.green;
      case 'acknowledged':
        color = Colors.blue;
      case 'mitigated':
        color = Colors.grey;
      default:
        color = Colors.grey;
    }
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: color.withOpacity(0.2),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color),
      ),
      child: Text(status, style: TextStyle(fontSize: 10, color: color)),
    );
  }
}
