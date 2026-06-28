---
name: debian-ops
description: Use when managing the Debian 13 SOC server. Includes SSH connection, package management, service control, firewall rules, and system monitoring via MCP SSH.
---

# Debian Operations

Use the MCP SSH server (configurado como "debian" no opencode.jsonc) for all remote operations.

## Connection
```
ssh_connect(host: "{SERVER_IP}")
```
Returns a `connectionId`. Use it for all subsequent calls.

## Common Operations

### Package Management
```
ssh_exec(connectionId, "apt update && apt install -y <package>")
```
Always use `-y` for non-interactive mode.

### Service Control
```
ssh_exec(connectionId, "systemctl status <service>")
ssh_exec(connectionId, "systemctl restart <service>")
ssh_exec(connectionId, "systemctl enable --now <service>")
```

### File Management (SFTP)
```
sftp_write(connectionId, "/remote/path", "content")
sftp_read(connectionId, "/remote/path")
sftp_ls(connectionId, "/remote/dir")
```

### Firewall (UFW)
```
ssh_exec(connectionId, "ufw allow 22/tcp")
ssh_exec(connectionId, "ufw --force enable")
```

### System Info
```
ssh_system_info(connectionId)
```

### Disconnect
```
ssh_disconnect(connectionId)
```

## Safety Rules
1. NEVER run `nmcli con down` — risks losing SSH access
2. NEVER run interactive commands (vim, nano, passwd)
3. For apt, always append `-y`
4. For long commands, set `timeout` parameter (default 30s)
5. Verify connectivity before making network changes
6. Document all changes in Acompanhamento/

## Approval Gate
- Operações destrutivas (firewall, reboot, shutdown) requerem **aprovação explícita** do Arquiteto
- `ufw --force enable` deve ser precedido de verificação de conectividade SSH alternativa
- Nunca execute `nmcli con down` sem plano de fallback
