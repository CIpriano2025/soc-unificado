#!/bin/bash
# SOC V2.0 — Production Setup (Debian 12+)
# Usage: bash scripts/setup.sh [--server <url>]
set -euo pipefail

SOC_DIR="/opt/soc"
SOC_USER="soc"
API_KEY="${API_KEY:-$(openssl rand -hex 32)}"
SERVER="${1:-}"  # --server http://localhost:8090 (optional, for multi-server)
DEBIAN_FRONTEND=noninteractive

log()  { echo "[$(date '+%H:%M:%S')] $*"; }
die()  { echo "FATAL: $*" >&2; exit 1; }

# Root check
[ "$(id -u)" -eq 0 ] || die "Execute como root"

log "=== SOC V2.0 — PRODUCTION SETUP ==="
log "API Key gerada: $API_KEY"
log ""

# ============================================================
# Phase 1: System prerequisites
# ============================================================
log "--- Phase 1: System packages ---"
apt-get update -qq
apt-get install -y -qq curl wget gnupg2 ca-certificates unzip \
  python3 python3-venv python3-pip openssl ufw

# Create soc user (non-root)
if ! id -u "$SOC_USER" &>/dev/null; then
  useradd -r -s /usr/sbin/nologin -d "$SOC_DIR" -m "$SOC_USER"
fi

# ============================================================
# Phase 2: Loki
# ============================================================
log "--- Phase 2: Loki ---"
LOKI_VER="3.4.2"
if ! command -v loki &>/dev/null; then
  wget -q "https://github.com/grafana/loki/releases/download/v${LOKI_VER}/loki-linux-amd64.zip" -O /tmp/loki.zip
  unzip -qo /tmp/loki.zip -d /usr/local/bin/
  chmod +x /usr/local/bin/loki
fi
mkdir -p /etc/loki /var/lib/loki /var/lib/loki/{index,cache,chunks}

cat > /etc/loki/loki-config.yaml << 'LOKICFG'
auth_enabled: false
server:
  http_listen_port: 3100
  grpc_listen_port: 9095
  grpc_server_max_recv_msg_size: 8388608
  http_server_read_timeout: 30s
  http_server_write_timeout: 30s
common:
  path_prefix: /var/lib/loki
  replication_factor: 1
schema_config:
  configs:
    - from: 2024-01-01
      store: boltdb-shipper
      object_store: filesystem
      schema: v11
      index:
        prefix: index_
        period: 24h
storage_config:
  boltdb_shipper:
    active_index_directory: /var/lib/loki/index
    cache_location: /var/lib/loki/cache
    shared_store: filesystem
  filesystem:
    directory: /var/lib/loki/chunks
limits_config:
  ingestion_rate_mb: 10
  ingestion_burst_size_mb: 20
  reject_old_samples: true
  reject_old_samples_max_age: 168h
  max_query_series: 500
compactor:
  working_directory: /var/lib/loki/compactor
  shared_store: filesystem
  retention_enabled: true
  retention_delete_delay: 2h
  retention_delete_worker_count: 150
LOKICFG
chown -R "$SOC_USER":"$SOC_USER" /var/lib/loki

# ============================================================
# Phase 3: Vector
# ============================================================
log "--- Phase 3: Vector ---"
if ! command -v vector &>/dev/null; then
  curl -fsSL https://repositories.timber.io/public/vector/gpg.asc | \
    gpg --dearmor -o /usr/share/keyrings/vector.gpg
  echo "deb [signed-by=/usr/share/keyrings/vector.gpg] https://repositories.timber.io/public/vector/deb/ ubuntu main" \
    > /etc/apt/sources.list.d/vector.list
  apt-get update -qq && apt-get install -y -qq vector
fi

cat > /etc/vector/vector.yaml << 'VECTORCFG'
sources:
  agent_http:
    type: http_server
    address: 0.0.0.0:8080
    encoding: json
transforms:
  ecs_normalizer:
    type: remap
    inputs: ["agent_http"]
    source: |
      if exists(.ts)        { ."@timestamp" = .ts; del(.ts) }
      if exists(.ip)        { ."host.ip" = .ip; del(.ip) }
      if exists(.hostname)  { ."host.hostname" = .hostname; del(.hostname) }
      if exists(.user)      { ."user.name" = .user; del(.user) }
      if exists(.exe)       { ."process.executable" = .exe; del(.exe) }
      if exists(.direction) { ."network.direction" = .direction; del(.direction) }
      if exists(.msg)       { ."message" = .msg; del(.msg) }
      if !exists(."@timestamp")     { ."@timestamp" = now() }
      if !exists(."host.ip")        { ."host.ip" = "unknown" }
      if !exists(."host.hostname")  { ."host.hostname" = "unknown" }
      if !exists(."user.name")      { ."user.name" = "unknown" }
      if !exists(."process.executable") { ."process.executable" = "unknown" }
      if !exists(."network.direction")  { ."network.direction" = "unknown" }
sinks:
  loki:
    type: loki
    inputs: ["ecs_normalizer"]
    endpoint: http://localhost:3100
    encoding:
      codec: json
    labels:
      agent: soc-agent-2.0
  console:
    type: console
    inputs: ["ecs_normalizer"]
    target: stdout
    encoding:
      codec: json
VECTORCFG

# ============================================================
# Phase 4: Grafana (optional)
# ============================================================
log "--- Phase 4: Grafana ---"
if ! dpkg -l grafana &>/dev/null; then
  curl -fsSL https://apt.grafana.com/gpg.key | gpg --dearmor -o /usr/share/keyrings/grafana.gpg
  echo "deb [signed-by=/usr/share/keyrings/grafana.gpg] https://apt.grafana.com stable main" \
    > /etc/apt/sources.list.d/grafana.list
  apt-get update -qq && apt-get install -y -qq grafana
fi

# ============================================================
# Phase 5: SOC directories and binaries
# ============================================================
log "--- Phase 5: SOC directories ---"
mkdir -p "$SOC_DIR"/{agent,core-api,detection/rules,detection/rules/correlation,playbooks,scripts}
mkdir -p /var/log/soc

# Copy files from current directory (run from repo root)
SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
if [ -f "$SCRIPT_DIR/agent-go/soc-agent-linux" ]; then
  cp "$SCRIPT_DIR/agent-go/soc-agent-linux" "$SOC_DIR/agent/soc-agent"
  chmod +x "$SOC_DIR/agent/soc-agent"
fi
if [ -f "$SCRIPT_DIR/core-api-go/core-api-linux" ]; then
  cp "$SCRIPT_DIR/core-api-go/core-api-linux" "$SOC_DIR/core-api/soc-core-api"
  chmod +x "$SOC_DIR/core-api/soc-core-api"
fi

# Copy detection engine
rsync -a --exclude='__pycache__' --exclude='.venv' \
  "$SCRIPT_DIR/automation-python/detection/" "$SOC_DIR/detection/"
rsync -a --exclude='__pycache__' \
  "$SCRIPT_DIR/automation-python/correlation/" "$SOC_DIR/detection/correlation/"
rsync -a --exclude='__pycache__' \
  "$SCRIPT_DIR/automation-python/threat_intel/" "$SOC_DIR/detection/threat_intel/"
cp "$SCRIPT_DIR/automation-python/playbooks/"*.py "$SOC_DIR/playbooks/"
cp "$SCRIPT_DIR/automation-python/playbooks/hosts.yml" "$SOC_DIR/playbooks/"

# Python venv
python3 -m venv "$SOC_DIR/detection/venv"
"$SOC_DIR/detection/venv/bin/pip" install -q pyyaml 2>/dev/null || true

# Scripts
cp "$SCRIPT_DIR/scripts/deploy-rules.sh" "$SOC_DIR/scripts/" 2>/dev/null || true

chown -R "$SOC_USER":"$SOC_USER" "$SOC_DIR" /var/log/soc

# ============================================================
# Phase 6: UFW firewall
# ============================================================
log "--- Phase 6: Firewall ---"
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw allow ssh
ufw allow 8090/tcp comment 'SOC Core API'
ufw --force enable

# ============================================================
# Phase 7: systemd units
# ============================================================
log "--- Phase 7: Systemd units ---"

# Loki
cat > /etc/systemd/system/loki.service << 'UNIT'
[Unit]
Description=Grafana Loki - Log Aggregator
Documentation=https://grafana.com/docs/loki/
After=network.target
Wants=network-online.target

[Service]
Type=simple
User=soc
Group=soc
ExecStart=/usr/local/bin/loki -config.file=/etc/loki/loki-config.yaml
Restart=on-failure
RestartSec=5
MemoryMax=500M
MemoryHigh=400M
CPUQuota=50%
LimitNOFILE=65536
LimitNPROC=16384
PrivateTmp=true
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
UNIT

# Vector
cat > /etc/systemd/system/vector.service << 'UNIT'
[Unit]
Description=Vector - Observability Pipeline
Documentation=https://vector.dev
After=network.target loki.service
Wants=network-online.target
Requires=loki.service

[Service]
Type=simple
User=soc
Group=soc
ExecStart=/usr/bin/vector --config /etc/vector/vector.yaml
Restart=on-failure
RestartSec=5
MemoryMax=300M
MemoryHigh=200M
CPUQuota=30%
LimitNOFILE=65536
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
UNIT

# Grafana
cat > /etc/systemd/system/grafana-server.service << 'UNIT'
[Unit]
Description=Grafana - Dashboard
Documentation=https://grafana.com/docs/
After=network.target loki.service

[Service]
Type=simple
User=soc
Group=soc
ExecStart=/usr/sbin/grafana-server --config=/etc/grafana/grafana.ini
Restart=on-failure
RestartSec=5
MemoryMax=300M
MemoryHigh=200M
LimitNOFILE=65536
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
UNIT

# Core API
cat > /etc/systemd/system/soc-core-api.service << 'UNIT'
[Unit]
Description=SOC V2.0 Core API
Documentation=https://github.com/soc-modular/core-api-go
After=network.target
Wants=network-online.target

[Service]
Type=simple
User=soc
Group=soc
ExecStart=/opt/soc/core-api/soc-core-api
WorkingDirectory=/opt/soc/core-api
Restart=on-failure
RestartSec=5
MemoryMax=200M
MemoryHigh=150M
CPUQuota=30%
Environment=PORT=8090
Environment=SOC_API_KEY=${API_KEY}
Environment=DB_PATH=/opt/soc/core-api/alerts.json
Environment=AGENTS_DB_PATH=/opt/soc/core-api/agents.json
LimitNOFILE=65536
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
UNIT

# Agent
cat > /etc/systemd/system/soc-agent.service << 'UNIT'
[Unit]
Description=SOC V2.0 Log Agent
Documentation=https://github.com/soc-modular/agent-go
After=network.target vector.service
Wants=network-online.target
Requires=vector.service

[Service]
Type=simple
User=soc
Group=soc
ExecStart=/opt/soc/agent/soc-agent
WorkingDirectory=/opt/soc/agent
Restart=on-failure
RestartSec=5
MemoryMax=200M
MemoryHigh=150M
CPUQuota=20%
Environment=VECTOR_URL=http://localhost:8080
Environment=CORE_API_URL=http://localhost:8090
Environment=SOC_API_KEY=${API_KEY}
Environment=HOME=/opt/soc/agent
LimitNOFILE=65536
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
UNIT

# Detection
cat > /etc/systemd/system/soc-detection.service << 'UNIT'
[Unit]
Description=SOC V2.0 Detection Engine
Documentation=https://github.com/soc-modular/automation-python
After=loki.service soc-core-api.service
Wants=network-online.target
Requires=loki.service

[Service]
Type=simple
User=soc
Group=soc
ExecStart=/opt/soc/detection/venv/bin/python -m detection.engine --source loki --api http://localhost:8090
WorkingDirectory=/opt/soc/detection
Restart=on-failure
RestartSec=5
MemoryMax=300M
MemoryHigh=200M
CPUQuota=30%
Environment=SOC_API_KEY=${API_KEY}
Environment=CORE_API_URL=http://localhost:8090
Environment=LOKI_URL=http://localhost:3100
Environment=LOKI_QUERY={agent="soc-agent-2.0"}
Environment=LOKI_BOOKMARK=/opt/soc/detection/loki_bookmark.json
LimitNOFILE=65536
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
UNIT

# Playbook
cat > /etc/systemd/system/soc-playbook.service << 'UNIT'
[Unit]
Description=SOC V2.0 Playbook Runner
Documentation=https://github.com/soc-modular/automation-python
After=soc-core-api.service

[Service]
Type=simple
User=soc
Group=soc
ExecStart=/opt/soc/detection/venv/bin/python /opt/soc/playbooks/runner.py
WorkingDirectory=/opt/soc/playbooks
Restart=on-failure
RestartSec=5
MemoryMax=200M
MemoryHigh=150M
CPUQuota=20%
Environment=SOC_API_KEY=${API_KEY}
Environment=CORE_API_URL=http://localhost:8090
Environment=BLOCK_WHITELIST=127.0.0.1,::1
LimitNOFILE=65536
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
UNIT

# ============================================================
# Phase 8: Enable and start
# ============================================================
log "--- Phase 8: Starting services ---"
systemctl daemon-reload

systemctl enable loki vector grafana-server
systemctl enable soc-core-api soc-agent soc-detection soc-playbook

systemctl start loki
sleep 3
systemctl start vector
sleep 2
systemctl start soc-core-api
sleep 1
systemctl start grafana-server || log "Grafana pode levar mais tempo"

# ============================================================
# Phase 9: Post-start healthcheck
# ============================================================
log "--- Phase 9: Healthcheck ---"
sleep 3

echo ""
echo "=== HEALTHCHECK ==="
for svc in loki vector grafana-server soc-core-api soc-detection soc-playbook; do
  status="$(systemctl is-active "$svc" 2>/dev/null || echo 'not_found')"
  echo "  $svc: $status"
done
echo ""

echo "Loki:     $(curl -sf http://localhost:3100/ready && echo OK || echo FAIL)"
echo "API:      $(curl -sf http://localhost:8090/api/v1/health && echo OK || echo FAIL)"
echo "Grafana:  $(curl -sf http://localhost:3000/api/health && echo OK || echo FAIL 2>/dev/null)"

# ============================================================
# Phase 10: Summary
# ============================================================
echo ""
echo "============================================"
echo "  SOC V2.0 — PRODUCTION READY"
echo "============================================"
echo ""
echo "  API:          http://$(hostname -I | cut -d' ' -f1):8090"
echo "  Grafana:      http://$(hostname -I | cut -d' ' -f1):3000"
echo "  Loki:         http://localhost:3100"
echo "  Vector:       http://localhost:8080 (ingest)"
echo ""
echo "  API Key:      $API_KEY"
echo ""
echo "  Commands:"
echo "    systemctl status soc-*           # Status all SOC services"
echo "    journalctl -u soc-detection -f   # Follow detection logs"
echo "    curl http://localhost:8090/api/v1/health  # Check API"
echo ""
echo "  Save esta API Key em local seguro!"
echo "============================================"
