class Host {
  final String id;
  final String ip;
  final String hostname;

  Host({required this.id, required this.ip, required this.hostname});

  factory Host.fromJson(Map<String, dynamic> json) {
    return Host(
      id: json['id'] as String? ?? '',
      ip: json['ip'] as String? ?? '',
      hostname: json['hostname'] as String? ?? '',
    );
  }

  Map<String, dynamic> toJson() => {
    'id': id,
    'ip': ip,
    'hostname': hostname,
  };
}
