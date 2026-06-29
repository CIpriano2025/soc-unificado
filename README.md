# SOC V2.0 — Security Operations Center Profissional por ~$20/mês

**Proteja sua rede com um SOC completo, leve e 100% determinístico.**  
Sem IA em decisões de segurança. Sem Docker. Sem dependências pesadas. ~200MB de RAM.

```
✅ 141 testes automatizados passando
✅ 40 regras Sigma com 1 correlação
✅ 7 serviços systemd com hardening
✅ Rate limit: 30 req/s/IP | UFW firewall
✅ Approval gate: evita bloqueios acidentais
✅ Windows + Linux: coleta de logs nativa
✅ Pronto para produção em 2 minutos
```

---

## Para quem é isso?

- **MSPs** que precisam oferecer SOC para múltiplos clientes sem custo de licença
- **Empresas** que querem um SOC próprio sem gastar R$ 50k/mês em Splunk
- **Profissionais de segurança** que querem visibilidade real sem caixa-preta de IA
- **Homelabers** que montam o próprio SOC em casa

---

## Diferencial competitivo

| | SOC V2.0 | Wazuh | Splunk | Elastic SIEM |
|---|---|---|---|---|
| **Decisões de segurança** | ✅ IF/ELSE (previsível) | ❌ AI/ML | ❌ AI/ML | ❌ AI/ML |
| **RAM** | ~200MB | ~2-4GB | ~8GB+ | ~4-8GB |
| **Dependências** | 2 libs (~250KB) | 50+ | 500+ | 200+ |
| **Deploy** | systemd (1 comando) | Docker/K8s | Docker/K8s | Docker/K8s |
| **Approval gate** | ✅ Nativo | ❌ Custom | ❌ Custom | ❌ Custom |
| **Custo mensal** | ~$20 (VM) | ~$200 (VM) | ~$2.000+ | ~$500+ |
| **Licença** | MIT (grátis) | ELv2 (restrito) | Proprietária | Elastic (restrito) |

---

## Stack

| Camada | Tecnologia | Dependências |
|--------|-----------|-------------|
| **Coleta** | Go 1.21+ (stdlib) | **0** |
| **Pipeline** | Vector + VRL | — |
| **Armazenamento** | Loki | — |
| **API** | Go 1.21+ (stdlib + google/uuid) | **1** |
| **Detecção** | Python 3.11+ (stdlib + PyYAML) | **1** |
| **Visualização** | Grafana | — |
| **Total** | | **2** (~250KB) |

---

## Como o pipeline funciona

```
Windows/Linux ──► Agent Go ──► Vector (:8080) ──► Loki
                                                     │
                                              Detection Engine
                                              (87 Sigma rules)
                                                     │
                                              Core API (:8090)
                                                     │
                                              Playbook (approval gate)
                                                     │
                                         iptables / WinRM (bloqueio)
```

---

## Instalação Rápida

### Servidor Linux (Debian 12+)

```bash
# 1. Conecte-se como root no servidor
ssh root@SEU_SERVIDOR

# 2. Instale o git e clone
apt update && apt install -y git
git clone https://github.com/Cipriano2025/soc-unificado.git /opt/soc

# 3. Execute o setup automático
cd /opt/soc && bash scripts/setup.sh
```

O setup.sh faz tudo automaticamente:

| Passo | O que instala |
|-------|--------------|
| 1 | Pacotes base (curl, wget, python3, ufw) |
| 2 | Loki (armazenamento de logs) |
| 3 | Vector (coleta e pipeline) |
| 4 | Grafana (dashboard opcional) |
| 5 | Cria diretórios e copia binários |
| 6 | Configura UFW (firewall) |
| 7 | Cria 7 serviços systemd com hardening |
| 8 | Inicia tudo e faz healthcheck |

### Agente Windows

No Windows, o agente coleta logs do sistema, Event Viewer e Sysmon e envia para o servidor SOC.

```powershell
# 1. Baixe o agente do repositório
Invoke-WebRequest -Uri "https://github.com/Cipriano2025/soc-unificado/raw/main/agent-go/soc-agent-windows-amd64.exe" -OutFile "$env:TEMP\soc-agent.exe"

# 2. Execute a instalação
powershell -ExecutionPolicy Bypass -File scripts\install-windows-agent.ps1 -Server http://SEU_SERVIDOR:8090
```

**Ou compile manualmente com Go:**
```powershell
# No Windows com Go instalado
cd agent-go
$env:GOOS="windows"; $env:GOARCH="amd64"
go build -o soc-agent-windows.exe .
.\soc-agent-windows.exe --server http://SEU_SERVIDOR:8090
```

---

## Após a instalação: verifique

```bash
# Status de todos os serviços
systemctl status soc-*

# Healthcheck
curl http://localhost:8090/api/v1/health

# Listar alertas novos
curl -H "Authorization: Bearer $SOC_API_KEY" \
     http://localhost:8090/api/v1/alerts?status=new

# Acessar dashboard Web
# Abra no navegador: http://SEU_SERVIDOR:8090
```

---

## Regras Sigma (87 ativas)

| Regra | Severidade | Bloqueio |
|-------|-----------|----------|
| `reverse_shell` | critical | ✅ Automático |
| `ssh_brute_force` | high | ✅ Automático |
| `data_exfiltration` | critical | ❌ Aprovação |
| `dns_tunneling` | high | ❌ Aprovação |
| `lateral_movement` | high | ❌ Aprovação |
| `malicious_powershell` | high | ❌ Aprovação |
| `privilege_escalation_suid` | high | ❌ Aprovação |
| `root_login` | high | ❌ Aprovação |
| `web_sqli` | critical | ❌ Aprovação |
| `log4shell_attempt` | critical | ❌ Aprovação |
| `malware_download` | critical | ❌ Aprovação |
| `credential_dump` | critical | ❌ Aprovação |
| **Correlação**: `multiple_ssh_failures` | critical | ✅ Automático (5+ em 300s) |
| *+74 regras complementares (MITRE ATT&CK)* | média-alta | ❌ Aprovação |

---

## Segurança

- **UFW firewall**: só SSH(22) e API(8090) expostos
- **Rate limit**: 30 requisições/s por IP
- **Approval gate**: alertas críticos vão para `pending_approval` — só bloqueia com OK humano
- **Auto-approve**: `reverse_shell` e `ssh_brute_force` (alta confiança, baixo falso-positivo)
- **Zero IA**: nenhuma decisão de segurança usa inteligência artificial
- **Auth**: Bearer token (`SOC_API_KEY`) em todas as requisições
- **Memory limits**: todos os serviços limitados a 200MB via systemd

---

## Comandos úteis

```bash
# Logs em tempo real
journalctl -u soc-detection -f

# Aprovar bloqueio manualmente
curl -X POST -H "Authorization: Bearer $SOC_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"action":"approve_block","approved_by":"analista"}' \
  http://localhost:8090/api/v1/alerts/ALERT_ID/action

# Remover tudo (rollback)
bash scripts/uninstall.sh --purge
```

---

## Documentação

| Arquivo | O que contém |
|---------|-------------|
| `CONTRACTS.md` | Schemas de dados e contratos de integração |
| `infra/RUNBOOK.md` | Runbook de operação para o cliente |
| `docs/DOD.md` | Definition of Done do projeto |
| `AGENTS.md` | Regras para agentes IA |


## Licença

MIT — Aberto desde o primeiro commit.
Use, venda, modifique. Sem amarras.
