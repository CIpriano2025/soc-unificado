# SOC V2.0 — Modular Lightweight Security Operations Center

Modular, lightweight and **100% deterministic** for bare-metal environments. No AI in security decisions.

```
Tests: Go 30/30 ✅ | Python 86/86 ✅ | Total 116 ✅
Server: 7 services ✅ | Loki + Vector ativo ✅
Sigma rules: 87 ✅ | Rate limit: 30 req/s/IP ✅
```

## Stack

| Layer | Technology | Dependencies |
|-------|-----------|-------------|
| **Collection** | Go 1.21+ (stdlib) | **0** |
| **Pipeline** | Vector + VRL | — |
| **Storage** | Loki + Redis | — |
| **API** | Go 1.21+ (stdlib + google/uuid) | **1** |
| **Detection** | Python 3.11+ (stdlib + PyYAML) | **1** |
| **Visualization** | Grafana | — |
| **Total external dependencies** | | **2** (~250KB) |

## Pipeline

```
syslog → Agent Go → POST :8080 → Vector (Loki)
                                                ↓
                                         Detection Engine (87 Sigma rules + correlator)
                                                ↓
                                         Core API Go (:8090) → Playbooks (approval gate) → iptables/WinRM
```

## Why SOC V2.0

| Feature | SOC V2.0 | Competitors (Wazuh, Splunk, Elastic) |
|---------|----------|--------------------------------------|
| **Security decisions** | 100% IF/ELSE, no AI | AI black-box |
| **Dependencies** | 2 libs (~250KB) | 50-500+ |
| **RAM usage** | ~200MB | ~2-8GB |
| **Deploy** | systemd (1 command) | Docker/K8s |
| **Approval gate** | Built-in | Custom or none |
| **Cost** | ~$20/month (VM) | ~$2k-10k/month |
| **Storage** | Loki (open source) | OpenSearch/ES (paid tiers) |
| **Registries** | Local SQLite + JSON file | ELK stack |

## Services (systemd)

| Service | Port | Function | Status |
|---------|------|----------|--------|
| `soc-core-api` | 8090 | REST API + rate limit + healthcheck | ✅ |
| `soc-agent` | — | Log collection (Linux/Win) | ✅ |
| `vector` | 8080 | ECS pipeline → Loki | ✅ |
| `soc-detection` | — | 87 Sigma rules + Loki reader + correlator | ✅ |
| `soc-playbook` | — | Auto-block with approval gate | ✅ |
| `loki` | 3100 | Log storage | ✅ |
| `grafana-server` | 3000 | Dashboards (optional) | ✅ |

## Security

- **UFW active**: SSH(22) and API(8090) exposed. Vector, Loki, Redis on localhost
- **Rate limit**: 30 req/s/IP on Core API
- **Approval gate**: critical alerts go to `pending_approval`
- **Auto-approve**: `reverse_shell`, `ssh_brute_force` (high confidence)
- **No AI**: no security decisions use AI/LLM
- **Auth**: Bearer token (`SOC_API_KEY`)
- **Memory limits**: all services capped at 200MB via systemd MemoryMax

## Quick Start

```bash
# 1. Deploy on Debian server
./scripts/setup.sh --server http://localhost:8090

# 2. Check services
ssh user@host "systemctl status soc-*"

# 3. Healthcheck
curl http://host:8090/api/v1/health

# 4. List alertas
curl -H "Authorization: Bearer $SOC_API_KEY" \
     http://host:8090/api/v1/alerts?status=new
```

## Tests

```bash
# Go — 30 tests
cd agent-go && go test ./... -v
cd core-api-go && go test ./... -v

# Python — 86 tests
cd automation-python && python -m pytest -v

# Security audit
python scripts/skill-auditor.py .opencode/skills/
python scripts/audit-report.py
```

## CI/CD

Two GitHub Actions workflows in `.github/workflows/`:

| Workflow | Trigger | Action |
|----------|---------|--------|
| `ci.yml` | Push/PR to main | Go vet/build/test, Python ruff/pytest, golangci-lint, audit |
| `deploy.yml` | Manual (workflow_dispatch) | Cross-compile Go → SCP → systemd restart |

*Requires GitHub secrets: `DEPLOY_SSH_HOST`, `DEPLOY_SSH_USER`, `DEPLOY_SSH_KEY`, `SOC_API_KEY`*

## Sigma Rules (87 ativos + 1 correlacao)

| Rule | Severity | Auto-block |
|------|----------|------------|
| `reverse_shell` | critical | ✅ Yes |
| `ssh_brute_force` | high | ✅ Yes |
| `data_exfiltration` | critical | ❌ Approval |
| `dns_tunneling` | high | ❌ Approval |
| `lateral_movement` | high | ❌ Approval |
| `malicious_powershell` | high | ❌ Approval |
| `privilege_escalation_suid` | high | ❌ Approval |
| `root_login` | high | ❌ Approval |
| `sudo_escalation` | medium | ❌ Approval |
| `service_failure` | medium | ❌ Approval |
| `cron_job_modification` | high | ❌ Approval |
| `port_scan` | medium | ❌ Approval |
| `firewall_change` | medium | ❌ Approval |
| `malware_download` | critical | ❌ Approval |
| `web_sqli` | critical | ❌ Approval |
| `log4shell_attempt` | critical | ❌ Approval |
| `ssh_key_backdoor` | high | ❌ Approval |
| `credential_dump` | critical | ❌ Approval |
| `network_scan` | medium | ❌ Approval |
| `windows_group_change` | high | ❌ Approval |
| `windows_new_user` | medium | ❌ Approval |
| `scheduled_task_create` | high | ❌ Approval |
| `registry_persistence` | high | ❌ Approval |
| `clear_traces` | high | ❌ Approval |
| `web_path_traversal` | medium | ❌ Approval |
| **Correlation**: `multiple_ssh_failures` | critical | ✅ Yes (5+ in 300s) |
| *+62 regras complementares (sysmon, auditd, registry, etc)* | — | — |

## Documentation

- `docs/CONSTITUTION.md` — Project rules
- `docs/DOD.md` — Definition of Done
- `docs/PLANO_REORGANIZACAO.md` — Development plan
- `CONTRACTS.md` — Module schemas and contracts
- `AGENTS.md` — AI agent rules (auto-load OpenCode)
- `infra/RUNBOOK.md` — Operations runbook
- `Acompanhamento/Acompanhamento IA/HUD.md` — Executive status

## License

MIT — Open Source from the first commit.
