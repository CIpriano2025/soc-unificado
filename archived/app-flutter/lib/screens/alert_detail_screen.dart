import 'package:flutter/material.dart';
import '../models/alert.dart';
import '../services/api_service.dart';

class AlertDetailScreen extends StatefulWidget {
  final Alert alert;
  final ApiService api;
  final VoidCallback onAction;

  const AlertDetailScreen({
    super.key,
    required this.alert,
    required this.api,
    required this.onAction,
  });

  @override
  State<AlertDetailScreen> createState() => _AlertDetailScreenState();
}

class _AlertDetailScreenState extends State<AlertDetailScreen> {
  final _analystCtrl = TextEditingController();
  bool _sending = false;

  Color _sevColor(String s) {
    switch (s) {
      case 'critical': return Colors.red;
      case 'high': return Colors.orange;
      case 'medium': return Colors.amber;
      default: return Colors.grey;
    }
  }

  Future<void> _takeAction(String action) async {
    final analyst = _analystCtrl.text.trim();
    if (analyst.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Informe o nome do analista')),
      );
      return;
    }
    setState(() => _sending = true);
    final ok = await widget.api.takeAction(widget.alert.alertId, action, analyst);
    if (!mounted) return;
    setState(() => _sending = false);
    if (ok) {
      widget.onAction();
      Navigator.pop(context);
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Erro ao executar acao')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final a = widget.alert;
    return Scaffold(
      appBar: AppBar(title: Text(a.ruleName)),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _row('Alerta ID', a.alertId),
            _row('Severidade', a.severity, color: _sevColor(a.severity)),
            _row('Status', a.status),
            _row('Fonte', a.source),
            _row('Timestamp', a.timestamp),
            const Divider(),
            _row('Hostname', a.host.hostname),
            _row('IP', a.host.ip),
            _row('Host ID', a.host.id),
            const Divider(),
            if (a.iocs.isNotEmpty) ...[
              const Text('IOCs:', style: TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(height: 4),
              ...a.iocs.map((ioc) => Text('  - $ioc')),
              const Divider(),
            ],
            if (a.status == 'new' || a.status == 'pending_approval') ...[
              TextField(
                controller: _analystCtrl,
                decoration: const InputDecoration(
                  labelText: 'Nome do analista',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 16),
              if (_sending)
                const Center(child: CircularProgressIndicator())
              else ...[
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    onPressed: () => _takeAction('acknowledge'),
                    icon: const Icon(Icons.visibility),
                    label: const Text('Reconhecer'),
                    style: ElevatedButton.styleFrom(backgroundColor: Colors.blue),
                  ),
                ),
                const SizedBox(height: 8),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    onPressed: () => _takeAction('approve_block'),
                    icon: const Icon(Icons.block),
                    label: const Text('Aprovar Bloqueio'),
                    style: ElevatedButton.styleFrom(backgroundColor: Colors.red),
                  ),
                ),
                const SizedBox(height: 8),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton.icon(
                    onPressed: () => _takeAction('mitigate'),
                    icon: const Icon(Icons.check_circle),
                    label: const Text('Mitigar (sem bloqueio)'),
                  ),
                ),
              ],
            ],
          ],
        ),
      ),
    );
  }

  Widget _row(String label, String value, {Color? color}) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 100,
            child: Text(label, style: const TextStyle(fontWeight: FontWeight.bold)),
          ),
          Expanded(
            child: Text(value, style: color != null ? TextStyle(color: color) : null),
          ),
        ],
      ),
    );
  }
}
