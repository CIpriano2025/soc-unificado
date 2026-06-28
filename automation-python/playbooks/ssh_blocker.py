import logging
import subprocess

log = logging.getLogger("ssh_blocker")


def block_ip(host_entry, target_ip, whitelist=None):
    ip = host_entry.ip
    if ip in ("127.0.0.1", "localhost", "LOCAL"):
        return _block_local(target_ip, whitelist)
    return _block_remote(host_entry, target_ip, whitelist)


def _block_local(target_ip, whitelist=None):
    if whitelist and target_ip in whitelist:
        log.warning(f"IP {target_ip} esta na whitelist. Ignorando.")
        return {"status": "skipped", "reason": "whitelisted"}

    cmd = [
        "sudo", "iptables", "-C", "INPUT", "-s", target_ip, "-j", "DROP",
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=5)
        if r.returncode == 0:
            log.info(f"IP {target_ip} ja estava bloqueado localmente")
            return {"status": "blocked", "host": "localhost", "ip": target_ip}
    except Exception:
        pass

    cmd = ["sudo", "iptables", "-A", "INPUT", "-s", target_ip, "-j", "DROP"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            log.info(f"IP {target_ip} bloqueado localmente")
            return {"status": "blocked", "host": "localhost", "ip": target_ip}
        else:
            log.error(f"Falha ao bloquear local: {result.stderr}")
            return {"status": "error", "message": result.stderr}
    except subprocess.TimeoutExpired:
        return {"status": "error", "message": "timeout"}
    except Exception as e:
        log.error(f"Erro iptables local: {e}")
        return {"status": "error", "message": str(e)}


def _block_remote(host_entry, target_ip, whitelist=None):
    if whitelist and target_ip in whitelist:
        log.warning(f"IP {target_ip} esta na whitelist. Ignorando.")
        return {"status": "skipped", "reason": "whitelisted"}

    cmd = [
        "ssh",
        "-o", "StrictHostKeyChecking=no",
        "-o", "ConnectTimeout=10",
        "-p", str(host_entry.port),
        f"{host_entry.user}@{host_entry.ip}",
        f"sudo iptables -C INPUT -s {target_ip} -j DROP 2>/dev/null || sudo iptables -A INPUT -s {target_ip} -j DROP && echo BLOCKED"
    ]

    if host_entry.key_file:
        cmd.insert(2, "-i")
        cmd.insert(3, host_entry.key_file)

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=15,
        )
        if "BLOCKED" in result.stdout:
            log.info(f"IP {target_ip} bloqueado em {host_entry.ip}")
            return {"status": "blocked", "host": host_entry.ip, "ip": target_ip}
        else:
            log.error(f"Falha ao bloquear {target_ip} em {host_entry.ip}: {result.stderr}")
            return {"status": "error", "message": result.stderr}
    except subprocess.TimeoutExpired:
        log.error(f"Timeout ao conectar em {host_entry.ip}")
        return {"status": "error", "message": "timeout"}
    except Exception as e:
        log.error(f"Erro SSH: {e}")
        return {"status": "error", "message": str(e)}
