import logging

log = logging.getLogger("winrm_blocker")

try:
    import winrm
    HAS_WINRM = True
except ImportError:
    HAS_WINRM = False
    log.warning("pywinrm nao instalado. Instale com: pip install pywinrm")


def block_ip(host_entry, target_ip, whitelist=None):
    if not HAS_WINRM:
        return {"status": "error", "message": "pywinrm not installed"}

    if whitelist and target_ip in whitelist:
        log.warning(f"IP {target_ip} esta na whitelist. Ignorando.")
        return {"status": "skipped", "reason": "whitelisted"}

    rule_name = f"SOC_BLOCK_{target_ip.replace('.', '_')}"
    cmd = (
        f'netsh advfirewall firewall add rule '
        f'name="{rule_name}" dir=in remoteip={target_ip} action=block'
    )

    try:
        session = winrm.Session(
            host_entry.ip,
            auth=(host_entry.user, host_entry.key_file or ""),
            transport="ntlm",
        )
        result = session.run_cmd("netsh", [
            "advfirewall", "firewall", "add", "rule",
            f"name={rule_name}", "dir=in", f"remoteip={target_ip}", "action=block"
        ])
        if result.status_code == 0:
            log.info(f"IP {target_ip} bloqueado no Windows {host_entry.ip}")
            return {"status": "blocked", "host": host_entry.ip, "ip": target_ip}
        else:
            log.error(f"Erro WinRM: {result.std_err}")
            return {"status": "error", "message": result.std_err}
    except Exception as e:
        log.error(f"Erro WinRM: {e}")
        return {"status": "error", "message": str(e)}
