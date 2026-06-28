#!/bin/bash
# SOC V2.0 — Deploy regras compatíveis com Loki + syslog
# Compatível: 25 regras .yaml (legado, usa exe+msg) + 4 regras .yml
# Incompatível: 82 regras .yml (precisam cmdline, path, port...)
set -euo pipefail

DETECTION_DIR=/opt/soc/detection/rules
CORRELATION_DIR=/opt/soc/correlation/rules
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOCAL_RULES="$SCRIPT_DIR/../automation-python/detection/rules"
LOCAL_CORR="$SCRIPT_DIR/../automation-python/correlation/rules"

echo "=== 1. Criar diretorios ==="
mkdir -p "$DETECTION_DIR" "$CORRELATION_DIR"

echo "=== 2. Regras de deteccao (25 .yaml syslog-native) ==="
RULES_LEGACY=(
    clear_traces.yaml
    credential_dump.yaml
    cron_job_modification.yaml
    data_exfiltration.yaml
    dns_tunneling.yaml
    firewall_change.yaml
    lateral_movement.yaml
    log4shell_attempt.yaml
    malicious_powershell.yaml
    malware_download.yaml
    network_scan.yaml
    port_scan.yaml
    privilege_escalation_suid.yaml
    registry_persistence.yaml
    reverse_shell.yaml
    root_login.yaml
    scheduled_task_create.yaml
    service_failure.yaml
    ssh_brute_force.yaml
    ssh_key_backdoor.yaml
    sudo_escalation.yaml
    web_path_traversal.yaml
    web_sqli.yaml
    windows_group_change.yaml
    windows_new_user.yaml
)

echo "--- Legacy (25) ---"
for rule in "${RULES_LEGACY[@]}"; do
    src="$LOCAL_RULES/$rule"
    if [ -f "$src" ]; then
        cp "$src" "$DETECTION_DIR/$rule"
        echo "  + $rule"
    else
        echo "  - $rule (nao encontrada)"
    fi
done

echo "=== 3. Regras Sigma .yml compativeis com syslog ==="
echo "--- Incondicional (1) ---"
cp "$LOCAL_RULES/abuse_elevation_control___sudo_without_p_2.yml" \
   "$DETECTION_DIR/abuse_elevation_control___sudo_without_p_2.yml" 2>/dev/null && \
   echo "  + abuse_elevation_control___sudo_without_p_2.yml"

echo "--- Condicional: FIM collector (3) ---"
for r in fim___critical_file_change_1.yml fim___deleted_critical_file_3.yml fim___new_executable_in_system_path_2.yml; do
    cp "$LOCAL_RULES/$r" "$DETECTION_DIR/$r" 2>/dev/null && echo "  + $r"
done

echo "=== 4. Regras de correlacao ==="
CORR_RULES=(
    multiple_ssh_failures.yml
)
for rule in "${CORR_RULES[@]}"; do
    src="$LOCAL_CORR/$rule"
    if [ -f "$src" ]; then
        cp "$src" "$CORRELATION_DIR/$rule"
        echo "  + $rule"
    else
        echo "  - $rule (nao encontrada)"
    fi
done

echo "=== 5. Listar regras no servidor ==="
echo "Detection ($(ls -1 "$DETECTION_DIR" 2>/dev/null | wc -l) regras):"
ls -1 "$DETECTION_DIR"
echo "Correlation ($(ls -1 "$CORRELATION_DIR" 2>/dev/null | wc -l) regras):"
ls -1 "$CORRELATION_DIR"

echo "=== 6. Restart detection engine ==="
sudo systemctl restart soc-detection
sleep 2
sudo systemctl status soc-detection --no-pager | head -10

echo ""
echo "=== DEPLOY CONCLUIDO: $(ls -1 "$DETECTION_DIR" 2>/dev/null | wc -l) regras detection, $(ls -1 "$CORRELATION_DIR" 2>/dev/null | wc -l) correlacao ==="
