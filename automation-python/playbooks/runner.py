import json
import logging
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from playbooks.inventory import Inventory
from playbooks.ssh_blocker import block_ip as ssh_block
from playbooks.winrm_blocker import block_ip as winrm_block

logging.basicConfig(
    level=logging.INFO,
    format='{"timestamp":"%(asctime)s","level":"%(levelname)s","module":"%(name)s","message":"%(message)s"}',
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
log = logging.getLogger("playbook")

WHITELIST = os.getenv("BLOCK_WHITELIST", "127.0.0.1,::1").split(",")
POLL_INTERVAL = 10
API_URL = os.getenv("CORE_API_URL", "http://localhost:8090")
API_KEY = os.getenv("SOC_API_KEY") or os.getenv("API_KEY")

# Regras que podem ser auto-aprovadas (alto confianca, baixo falso-positivo)
AUTO_APPROVE_RULES = [
    "reverse_shell",
    "ssh_brute_force",
]


def api_request(method, path, data=None):
    if not API_KEY:
        log.error("SOC_API_KEY nao configurada")
        return None
    url = f"{API_URL}{path}"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    try:
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        resp = urllib.request.urlopen(req, timeout=10)
        return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode() if e.fp else ""
        log.error(f"HTTP {e.code} em {path}: {body[:200]}")
        return None
    except Exception as e:
        log.error(f"Erro em {method} {path}: {e}")
        return None


def fetch_alerts(status):
    result = api_request("GET", f"/api/v1/alerts?status={status}")
    if result is None:
        return []
    return result if isinstance(result, list) else []


def update_status(alert_id, action):
    data = json.dumps({"action": action, "approved_by": "playbook"}).encode()
    api_request("POST", f"/api/v1/alerts/{alert_id}/action", data=data)


def log_action(action, alert_id, target_ip, result):
    data = json.dumps({
        "action": action,
        "alert_id": alert_id,
        "message": f"Block {target_ip}: {result.get('status', 'unknown')}",
    }).encode()
    api_request("POST", "/api/v1/events/internal", data=data)


def needs_approval(rule_name):
    return rule_name not in AUTO_APPROVE_RULES


def run():
    log.info("Playbook service iniciado (approval gate ativo)")
    inventory = Inventory()
    log.info(f"Inventario: {len(inventory.hosts)} hosts")
    if API_KEY:
        log.info(f"Auto-approve rules: {AUTO_APPROVE_RULES}")
    else:
        log.warning("SOC_API_KEY nao configurada - playbook inoperante")

    while True:
        critical_alerts = fetch_alerts("new")
        for alert in critical_alerts:
            if alert.get("severity") != "critical":
                continue
            iocs = alert.get("iocs", [])
            target_ip = iocs[0] if iocs else None
            if not target_ip:
                continue

            if target_ip in WHITELIST:
                log.info(f"IP {target_ip} whitelisted. Pulando.")
                update_status(alert["alert_id"], "mitigate")
                continue

            rule_name = alert.get("rule_name", "")
            if needs_approval(rule_name):
                log.info(f"Alerta {alert['alert_id']} ({rule_name}) -> pending_approval")
                update_status(alert["alert_id"], "pending")
            else:
                log.info(f"Alerta {alert['alert_id']} ({rule_name}) -> auto-aprovado")
                update_status(alert["alert_id"], "acknowledge")

        # Executa blocos aprovados (status=approved)
        approved_alerts = fetch_alerts("approved")
        for alert in approved_alerts:
            iocs = alert.get("iocs", [])
            target_ip = iocs[0] if iocs else None
            if not target_ip:
                continue

            blocked = False
            for host in inventory.hosts.values():
                log.info(f"Bloqueando {target_ip} em {host.name} ({host.ip}) via {host.os}")
                if host.os == "linux":
                    result = ssh_block(host, target_ip, WHITELIST)
                elif host.os == "windows":
                    result = winrm_block(host, target_ip, WHITELIST)
                else:
                    continue

                log_action("block_ip", alert["alert_id"], target_ip, result)
                if result.get("status") == "blocked":
                    blocked = True

            if blocked:
                update_status(alert["alert_id"], "mitigate")
                log.info(f"Alerta {alert['alert_id']} mitigado apos bloqueio")
            else:
                log.warning(f"Nao foi possivel bloquear {target_ip} em nenhum host")

        # Executa auto-aprovados (status=acknowledged de auto-approve)
        ack_alerts = fetch_alerts("acknowledged")
        for alert in ack_alerts:
            iocs = alert.get("iocs", [])
            target_ip = iocs[0] if iocs else None
            if not target_ip:
                continue

            if target_ip in WHITELIST:
                continue

            blocked = False
            for host in inventory.hosts.values():
                if host.os == "linux":
                    result = ssh_block(host, target_ip, WHITELIST)
                elif host.os == "windows":
                    result = winrm_block(host, target_ip, WHITELIST)
                else:
                    continue

                log_action("block_ip", alert["alert_id"], target_ip, result)
                if result.get("status") == "blocked":
                    blocked = True

            if blocked:
                update_status(alert["alert_id"], "mitigate")
                log.info(f"Alerta {alert['alert_id']} auto-bloqueado e mitigado")

        time.sleep(POLL_INTERVAL)


def main():
    try:
        run()
    except KeyboardInterrupt:
        log.info("Playbook service encerrado")


if __name__ == "__main__":
    main()
