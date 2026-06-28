#!/usr/bin/env bash
# migrate_loki.sh — Migration OpenSearch → Loki + Grafana
# Usage: sudo ./migrate_loki.sh
set -euo pipefail

echo "=== [1/8] Parando OpenSearch ==="
systemctl stop opensearch || true
systemctl disable opensearch || true

echo "=== [2/8] Instalando Loki ==="
if ! command -v loki &>/dev/null; then
    wget -q https://github.com/grafana/loki/releases/download/v3.4.2/loki_3.4.2_amd64.deb -O /tmp/loki.deb
    dpkg -i /tmp/loki.deb
    rm /tmp/loki.deb
fi

echo "=== [3/8] Configurando Loki ==="
mkdir -p /etc/loki /var/lib/loki /var/log/loki
cat > /etc/loki/loki.yml << 'LOKI_YAML'
server:
  http_listen_port: 3100
  grpc_listen_port: 9096

ingester:
  wal:
    dir: /var/lib/loki/wal
  lifecycler:
    ring:
      kvstore:
        store: inmemory
      replication_factor: 1

schema_config:
  configs:
    - from: 2024-01-01
      store: tsdb
      object_store: filesystem
      schema: v13
      index:
        prefix: index_
        period: 24h

storage_config:
  filesystem:
    directory: /var/lib/loki/chunks
  tsdb_shipper:
    active_index_directory: /var/lib/loki/index
    cache_location: /var/lib/loki/cache

limits_config:
  reject_old_samples: true
  reject_old_samples_max_age: 168h
  ingestion_rate_mb: 10
  ingestion_burst_size_mb: 20

compactor:
  working_directory: /var/lib/loki/compactor
  shared_store: filesystem

query_range:
  results_cache:
    cache:
      embedded_cache:
        enabled: true
        max_size_mb: 100
LOKI_YAML

chown -R loki:loki /var/lib/loki /var/log/loki

echo "=== [4/8] Instalando Grafana ==="
if ! command -v grafana-server &>/dev/null; then
    wget -q https://dl.grafana.com/oss/release/grafana_11.5.2_amd64.deb -O /tmp/grafana.deb
    dpkg -i /tmp/grafana.deb
    rm /tmp/grafana.deb
fi

echo "=== [5/8] Configurando Grafana datasource Loki ==="
mkdir -p /etc/grafana/provisioning/datasources
cat > /etc/grafana/provisioning/datasources/loki.yaml << 'DS_YAML'
apiVersion: 1
datasources:
  - name: Loki
    type: loki
    access: proxy
    url: http://localhost:3100
    isDefault: true
DS_YAML

mkdir -p /etc/grafana/provisioning/dashboards

echo "=== [6/8] Atualizando Vector config (Loki sink) ==="
cat > /etc/vector/vector.toml << 'VECTOR_TOML'
[sources.logs]
type = "http"
address = "0.0.0.0:8080"
encoding = "json"

[transforms.normalize]
type = "remap"
inputs = ["logs"]
source = '''
. = merge(., parse_json!(string!(.message))) ?? .
.hostname = .host.hostname ?? .hostname ?? ""
.host_ip = .host.ip ?? .host_ip ?? ""
.agent = "soc-agent-2.0"
.ecs_version = "8.0"
'''

[sinks.loki]
type = "loki"
inputs = ["normalize"]
endpoint = "http://localhost:3100"
path = "/loki/api/v1/push"
encoding.codec = "json"
healthcheck.enabled = false

[sinks.loki.labels]
agent = "{{ agent }}"
hostname = "{{ hostname }}"
source = "{{ source }}"
VECTOR_TOML

echo "=== [7/8] Ativando serviços ==="
systemctl daemon-reload
systemctl enable --now loki || true
systemctl enable --now grafana-server || true
systemctl restart vector
systemctl restart soc-detection || true

echo "=== [8/8] Verificando ==="
sleep 3
echo "--- Loki ---"
curl -s http://localhost:3100/ready || echo "FAIL"
echo ""
echo "--- Grafana ---"
curl -s http://localhost:3000/api/health | head -c 200
echo ""
echo "--- Vector ---"
systemctl status vector --no-pager | head -5
echo ""
echo "=== Migração concluída! ==="
echo "Grafana: http://192.168.2.30:3000 (admin/admin)"
echo "Loki:    http://192.168.2.30:3100"
echo ""
echo "Para testar pipeline:"
echo "  curl -X POST http://localhost:8080 -d '{\"message\":\"test\"}'"
echo "  curl -s 'http://localhost:3100/loki/api/v1/query_range?query=%7Bagent%3D%22soc-agent-2.0%22%7D'"
echo ""
echo "Para remover OpenSearch completamente (após validar):"
echo "  apt remove --purge opensearch -y"
echo "  rm -rf /var/lib/opensearch /etc/opensearch"
