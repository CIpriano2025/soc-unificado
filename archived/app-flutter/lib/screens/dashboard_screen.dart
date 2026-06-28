import 'package:flutter/material.dart';
import '../models/alert.dart';
import '../services/api_service.dart';
import '../widgets/alert_card.dart';
import 'alert_detail_screen.dart';

class DashboardScreen extends StatefulWidget {
  final ApiService api;

  const DashboardScreen({super.key, required this.api});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  List<Alert> _alerts = [];
  bool _loading = true;
  String _filter = 'new';
  int _statsNew = 0;
  int _statsPending = 0;
  int _statsTotal = 0;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    final all = await widget.api.getAlerts('');
    final newAlerts = await widget.api.getAlerts('new');
    final pending = await widget.api.getAlerts('pending_approval');
    final filtered = await widget.api.getAlerts(_filter);

    if (!mounted) return;
    setState(() {
      _statsTotal = all?.length ?? 0;
      _statsNew = newAlerts?.length ?? 0;
      _statsPending = pending?.length ?? 0;
      _alerts = (filtered ?? []).map((j) => Alert.fromJson(j)).toList();
      _loading = false;
    });
  }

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
    return Scaffold(
      appBar: AppBar(
        title: const Text('SOC V2.0'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                _badge(Colors.red, '$_statsNew'),
                const SizedBox(width: 4),
                _badge(Colors.orange, '$_statsPending'),
              ],
            ),
          ),
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: _load,
          ),
        ],
      ),
      body: Column(
        children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            child: Row(
              children: [
                _filterChip('Novos', 'new', Colors.red),
                const SizedBox(width: 4),
                _filterChip('Pendentes', 'pending_approval', Colors.orange),
                const SizedBox(width: 4),
                _filterChip('Aprovados', 'approved', Colors.green),
                const SizedBox(width: 4),
                _filterChip('Todos', '', Colors.blueGrey),
              ],
            ),
          ),
          if (_loading)
            const Expanded(child: Center(child: CircularProgressIndicator()))
          else if (_alerts.isEmpty)
            const Expanded(child: Center(child: Text('Nenhum alerta')))
          else
            Expanded(
              child: RefreshIndicator(
                onRefresh: _load,
                child: ListView.builder(
                  itemCount: _alerts.length,
                  itemBuilder: (_, i) => AlertCard(
                    alert: _alerts[i],
                    onTap: () => Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (_) => AlertDetailScreen(
                          alert: _alerts[i],
                          api: widget.api,
                          onAction: _load,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
      bottomNavigationBar: BottomAppBar(
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12),
          child: Text('Total: $_statsTotal | Novos: $_statsNew | Pendentes: $_statsPending'),
        ),
      ),
    );
  }

  Widget _badge(Color color, String text) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
      decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(12)),
      child: Text(text, style: const TextStyle(color: Colors.white, fontSize: 12)),
    );
  }

  Widget _filterChip(String label, String value, Color color) {
    final active = _filter == value;
    return ChoiceChip(
      label: Text(label, style: TextStyle(fontSize: 12, color: active ? Colors.white : null)),
      selected: active,
      selectedColor: color,
      onSelected: (_) {
        setState(() => _filter = value);
        _load();
      },
    );
  }
}
