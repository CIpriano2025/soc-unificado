# Runbook de Operação — SOC V2.0

> Para o cliente: o que fazer quando algo acontecer.
> Mantenha este documento acessível (impresso + digital).

---

## 1. Serviços

### 1.1 Status

```bash
ssh cipriano@192.168.2.30

# Todos os servicos devem estar "active (running)"
systemctl status soc-core-api soc-agent vector soc-detection soc-playbook loki

# Healthcheck da API
curl http://localhost:8090/api/v1/health

# UFW
sudo ufw status verbose
```

### 1.2 Se um serviço parou

```bash
# Ver logs
sudo journalctl -u soc-<nome> --no-pager -n 50

# Reiniciar
sudo systemctl restart soc-<nome>

# Se nao voltar, verificar:
sudo journalctl -u soc-<nome> -f  (acompanhar log em tempo real)
```

### 1.3 Se tudo parou (queda geral)

```bash
# 1. Verificar disco
df -h

# 2. Verificar RAM
free -h

# 3. Verificar Loki
curl localhost:3100/ready

# 4. Subir tudo
sudo systemctl start soc-core-api soc-agent vector soc-detection soc-playbook loki
```

---

## 2. Alertas

### 2.1 Visualizar alertas

```bash
# Todos os novos
curl -H "Authorization: Bearer $SOC_API_KEY" \
     http://localhost:8090/api/v1/alerts?status=new | python -m json.tool

# Pendentes de aprovacao
curl -H "Authorization: Bearer $SOC_API_KEY" \
     http://localhost:8090/api/v1/alerts?status=pending_approval | python -m json.tool

# Contagem total
curl -H "Authorization: Bearer $SOC_API_KEY" \
     http://localhost:8090/api/v1/alerts | python -c "import sys,json; print(len(json.load(sys.stdin)))"
```

### 2.2 Aprovar bloqueio

```bash
curl -X POST -H "Authorization: Bearer $SOC_API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"action":"approve_block","approved_by":"analista"}' \
     http://localhost:8090/api/v1/alerts/<alert_id>/action
```

### 2.3 Reconhecer (sem bloquear)

```bash
curl -X POST -H "Authorization: Bearer $SOC_API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"action":"acknowledge","approved_by":"analista"}' \
     http://localhost:8090/api/v1/alerts/<alert_id>/action
```

---

## 3. Pipeline

### 3.1 Fluxo normal

```
Log (syslog) → Agent → POST :8080 → Vector → Loki
                                                ↓
                                         Detection Engine (Loki reader + Sigma rules)
                                                ↓
                                         Core API (:8090) → alerta
                                                ↓
                                         Playbook (approval gate → iptables)
```

### 3.2 Verificar se o pipeline está funcionando

```bash
# 1. Agent esta enviando?
sudo journalctl -u soc-agent --no-pager -n 10 | grep "enviado"

# 2. Vector esta recebendo?
curl -s http://localhost:8686/health 2>/dev/null || echo "Vector healthcheck nao configurado"

# 3. Engine esta processando?
sudo journalctl -u soc-detection --no-pager -n 10 | grep "ALERTA"

# 4. API tem alertas?
curl -H "Authorization: Bearer $SOC_API_KEY" \
     http://localhost:8090/api/v1/alerts | python -c "import sys,json; a=json.load(sys.stdin); print(f'{len(a)} alertas')"
```

---

## 4. Backup

### Automático (diário às 2AM)

```bash
# Verificar ultimo backup
ls -la /var/backups/soc/soc-backup-*.tar.gz

# Log do backup
sudo journalctl -u soc-backup --no-pager -n 20
```

### Manual

```bash
cd /opt/soc/scripts && python backup.py
```

### Restaurar

```bash
cd /opt/soc/scripts && python backup.py --restore
sudo systemctl restart soc-core-api soc-agent vector soc-detection soc-playbook
```

---

## 5. Emergências

### 5.1 Servidor ficou sem acesso SSH

**Causas possíveis:** UFW bloqueou seu IP, serviço de rede caiu.

**Solução:**
1. Use o console do hypervisor (Proxmox/VMware/VirtualBox)
2. Faça login como root
3. `ufw disable` (se UFW bloqueou)
4. Verificar IP: `ip a`

### 5.2 Disco cheio

```bash
# Identificar
df -h
du -sh /var/log/
du -sh /var/lib/loki/
du -sh /var/backups/

# Liberar
sudo journalctl --vacuum-size=200M
sudo rm /var/backups/soc/soc-backup-*.tar.gz 2>/dev/null
```

### 5.3 Loki não responde

```bash
# Verificar status
sudo systemctl status loki --no-pager

# Logs do Loki
sudo journalctl -u loki --no-pager -n 50

# Se não responder, reiniciar
sudo systemctl restart loki
sleep 3
curl localhost:3100/ready
```

---

## 6. Manutenção Preventiva

| Tarefa | Frequência | Como |
|--------|-----------|------|
| Verificar alertas não tratados | Diário | `GET /api/v1/alerts?status=new` |
| Verificar espaço em disco | Semanal | `df -h` |
| Verificar logs de erro | Semanal | `journalctl -p err --since "7 days ago"` |
| Backup | Diário | Automático (cron 2AM) |
| Atualizar pacotes de segurança | Mensal | `apt update && apt upgrade -y` |
| Testar recovery de backup | Mensal | `python backup.py --restore` em ambiente de teste |
| Revisar regras Sigma | Mensal | Verificar falsos positivos |

---

## 7. Contatos

| Papel | Nome | Contato |
|-------|------|---------|
| Analista SOC | — | — |
| Administrador do servidor | — | — |
| Suporte técnico | — | — |

---

## 8. Checklist Semanal

- [ ] `systemctl status soc-*` — todos ativos?
- [ ] `df -h` — espaço OK?
- [ ] `curl localhost:8090/api/v1/health` — healthy?
- [ ] Alertas novos foram tratados?
- [ ] Backup mais recente < 48h?
- [ ] IPs bloqueados condizem com ataques reais?
