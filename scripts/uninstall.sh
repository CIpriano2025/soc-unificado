#!/bin/bash
# SOC V2.0 — Uninstall / Rollback
# Usage: bash scripts/uninstall.sh [--purge]
set -euo pipefail

PURGE="${1:-}"  # --purge removes data too
SOC_DIR="/opt/soc"

log() { echo "[$(date '+%H:%M:%S')] $*"; }
die() { echo "FATAL: $*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || die "Execute como root"

log "=== SOC V2.0 — UNINSTALL ==="
log ""

# Stop services
log "--- Stopping services ---"
for svc in soc-playbook soc-detection soc-agent soc-core-api vector loki grafana-server; do
  systemctl stop "$svc" 2>/dev/null || true
done

# Disable services
log "--- Disabling services ---"
for svc in soc-playbook soc-detection soc-agent soc-core-api; do
  systemctl disable "$svc" 2>/dev/null || true
done

# Remove systemd units
log "--- Removing systemd units ---"
for unit in /etc/systemd/system/soc-*.service; do
  rm -f "$unit"
done
systemctl daemon-reload

# Remove binaries and code
log "--- Removing SOC files ---"
if [ -d "$SOC_DIR" ]; then
  if [ "${PURGE}" = "--purge" ]; then
    rm -rf "$SOC_DIR"
    log "Dados removidos: $SOC_DIR"
  else
    rm -f "$SOC_DIR"/agent/soc-agent
    rm -f "$SOC_DIR"/core-api/soc-core-api
    rm -rf "$SOC_DIR"/detection
    rm -rf "$SOC_DIR"/playbooks
    log "Binarios removidos. Dados preservados em $SOC_DIR (re-run with --purge to remove)"
  fi
fi

# Remove soc user (only with --purge)
if [ "${PURGE}" = "--purge" ]; then
  userdel -r soc 2>/dev/null || true
  groupdel soc 2>/dev/null || true
fi

# Remove config files
rm -f /etc/vector/vector.yaml
rm -f /etc/loki/loki-config.yaml

# Restore UFW (optional)
log "--- Firewall ---"
echo "UFW nao foi modificado. Remova regras manualmente se necessario:"
echo "  ufw delete allow 8090/tcp"

echo ""
log "=== SOC V2.0 removido ==="
echo "Execute 'systemctl daemon-reload' se necessario"
