#!/usr/bin/env python3
"""Backup dos dados do SOC: OpenSearch snapshot + configs + alertas.
Uso: python backup.py [--restore]

Agende via cron:
  0 2 * * * /opt/soc/scripts/backup.py
"""
import argparse, json, os, subprocess, sys, time
from datetime import datetime

BACKUP_DIR = "/var/backups/soc"
RETENTION_DAYS = 30
SNAP_REPO = "/var/backups/soc/opensearch-snapshots"

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f'{{"timestamp":"{ts}","level":"INFO","module":"backup","message":"{msg}"}}')

def run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.returncode != 0:
        log(f"ERRO: {cmd} — {r.stderr.strip()}")
        return False
    return True

def backup():
    date_str = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(BACKUP_DIR, f"soc-backup-{date_str}")
    os.makedirs(dest, exist_ok=True)

    log(f"Iniciando backup em {dest}")

    # 1. Dados do OpenSearch (snapshot)
    os.makedirs(SNAP_REPO, exist_ok=True)
    repo_body = json.dumps({
        "type": "fs",
        "settings": {"location": SNAP_REPO}
    }).encode()
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")

    # Register snapshot repo
    req = f"curl -sf -X PUT http://localhost:9200/_snapshot/soc_backup -H 'Content-Type: application/json' -d '{repo_body.decode()}'"
    run(req)

    # Create snapshot
    snap_name = f"soc-snap-{ts}"
    snap_cmd = f"curl -sf -X PUT http://localhost:9200/_snapshot/soc_backup/{snap_name}?wait_for_completion=true -H 'Content-Type: application/json' -d '{{\"indices\": \"logs-*\", \"ignore_unavailable\": true}}'"
    run(snap_cmd)
    log(f"Snapshot OpenSearch: {snap_name}")

    # 2. Config files
    configs = [
        "/etc/vector/vector.toml",
        "/etc/systemd/system/soc-core-api.service",
        "/etc/systemd/system/soc-agent.service",
        "/etc/systemd/system/soc-vector.service",
        "/etc/systemd/system/soc-detection.service",
        "/etc/systemd/system/soc-playbook.service",
    ]
    for cfg in configs:
        if os.path.exists(cfg):
            run(f"cp {cfg} {dest}/")

    # 3. Core API data
    if os.path.exists("/opt/soc/core-api/alerts.json"):
        run(f"cp /opt/soc/core-api/alerts.json {dest}/")

    # 4. Detection rules
    run(f"cp -r /opt/soc/detection/rules {dest}/ 2>/dev/null")

    # 5. Playbook inventory
    if os.path.exists("/opt/soc/playbooks/hosts.yml"):
        run(f"cp /opt/soc/playbooks/hosts.yml {dest}/")

    # 6. Compress
    run(f"tar czf {dest}.tar.gz -C {BACKUP_DIR} soc-backup-{date_str}")
    run(f"rm -rf {dest}")

    log(f"Backup concluido: {dest}.tar.gz")

    # 7. Cleanup old backups
    cutoff = time.time() - RETENTION_DAYS * 86400
    for fname in os.listdir(BACKUP_DIR):
        fpath = os.path.join(BACKUP_DIR, fname)
        if fname.startswith("soc-backup-") and fname.endswith(".tar.gz"):
            if os.path.getmtime(fpath) < cutoff:
                os.remove(fpath)
                log(f"Backup antigo removido: {fname}")

    # Limpar snapshots antigos (manter 7 dias)
    cut_snap = (datetime.now().timestamp() - 7 * 86400) * 1000
    try:
        r = subprocess.run(
            "curl -sf http://localhost:9200/_snapshot/soc_backup/_all",
            shell=True, capture_output=True, text=True)
        if r.returncode == 0:
            snaps = json.loads(r.stdout).get("snapshots", [])
            for s in snaps:
                if s["start_time_in_millis"] < cut_snap:
                    run(f"curl -sf -X DELETE http://localhost:9200/_snapshot/soc_backup/{s['snapshot']}")
                    log(f"Snapshot antigo removido: {s['snapshot']}")
    except Exception as e:
        log(f"Erro limpando snapshots: {e}")

def restore():
    backups = sorted([f for f in os.listdir(BACKUP_DIR) if f.endswith(".tar.gz")])
    if not backups:
        log("Nenhum backup encontrado")
        return
    latest = os.path.join(BACKUP_DIR, backups[-1])
    log(f"Restaurando de {latest}")

    dest = "/tmp/soc-restore"
    run(f"rm -rf {dest} && mkdir -p {dest}")
    run(f"tar xzf {latest} -C {dest}")

    for fname in os.listdir(dest):
        fpath = os.path.join(dest, fname)
        if fname.endswith(".service"):
            run(f"cp {fpath} /etc/systemd/system/")
        elif fname == "vector.toml":
            run(f"cp {fpath} /etc/vector/vector.toml")
        elif fname == "alerts.json":
            run(f"cp {fpath} /opt/soc/core-api/alerts.json")
        elif fname == "hosts.yml":
            run(f"cp {fpath} /opt/soc/playbooks/hosts.yml")
        elif fname == "rules":
            run(f"cp -r {fpath}/* /opt/soc/detection/rules/")

    run("systemctl daemon-reload")
    log("Restauracao concluida. Reinicie os servicos com: systemctl restart soc-*")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Backup/Restore do SOC")
    p.add_argument("--restore", action="store_true")
    args = p.parse_args()
    os.makedirs(BACKUP_DIR, exist_ok=True)

    if args.restore:
        restore()
    else:
        backup()
