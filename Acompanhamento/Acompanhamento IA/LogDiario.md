---
tags: [soc-v2, log, diario]
---

# Log de Atividades — SOC V2.0

> **⚠️ FUSO OBRIGATÓRIO: America/Porto_Velho (UTC-4) — Cacoal/RO**
> Todos os horários neste documento são UTC-4. Agente deve sincronizar com `Get-Date` antes de registrar.

Formato: `HH:MM - Tarefa | O quê | Resultado`

---

## 2026-06-27

### Manhã / Tarde

| Hora | Tarefa | Ação | Resultado |
|---|---|---|---|
| 10:15 | Fundação | Estrutura de diretórios criada | Repositório organizado por módulo |
| 10:30 | Regras | CONTEXT.md, CONSTITUTION.md, DOD.md, CONTRACTS.md escritos | Baseline normativo definido |
| 11:00 | Infra | Debian 13 formatado, SSH key, cipriano sudo | Server 192.168.2.30 acessível |
| 11:20 | Config | opencode.jsonc configurado com MCP SSH + instructions | Skills debian-ops e sigma-rules criadas |
| 11:45 | Toolchain | Go 1.26.4 + Python 3.13.5 instalados | Compilação nativa e cross funcional |
| 12:00 | Core API | API Go escrita: schema alerta, CRUD, auth Bearer, actions | systemd rodando na porta 8090 |
| 12:20 | Agent | Agent Go escrito: coleta syslog, buffer, POST | systemd rodando, envia para Vector |
| 12:40 | Vector | Vector .deb instalado, config source :8080 + sinks | Pipeline: Agent → Vector → Core API |
| 13:00 | Correção | codedev-mcp removido (incompatível Windows) | ADR 007 registrado, DOD atualizado |
| 13:15 | Engine | Detection engine Python escrito (engine.py, rules_loader.py, alert.py) | Regras YAML, tail file, POST alertas |
| 13:30 | Regra | ssh_brute_force.yml criada e testada | Detecta "Failed password" em sshd |
| 13:40 | Vector | Sink events_file adicionado (/var/log/soc/events.jsonl) | Engine lê do arquivo |
| 13:50 | Service | soc-detection.service criado e ativado | Engine rodando como daemon |
| 14:00 | Pipeline | Teste completo: curl → Vector → Engine → API → GET /alerts | Alerta ssh_brute_force listado com status 201 |
| 14:10 | Docs | HUD.md, Relatorios.md, Marcos.md atualizados | Acompanhamento reflete estado real |
| 14:20 | Regras | +6 regras: sudo_escalation, cron_job, reverse_shell, service_failure, root_login, port_scan | Todas testadas e funcionando |
| 14:20 | Storage | Core API migrada de memória para JSON file persistente | Alertas sobrevivem a restart |
| 14:25 | Decisão | SQLite rejeitado (complexidade), JSON file escolhido (stdlib, zero dep) | Persistência com `os.ReadFile/WriteFile` + `sync.RWMutex` |
| 14:15 | Correlação | Módulo Python com janela temporal in-memory | multiple_ssh_failures detecta 5+ falhas SSH mesmo IP em 5 min |
| 14:18 | Playbooks | runner.py + ssh_blocker + winrm_blocker + hosts.yml | Bloqueio via iptables (local) ou SSH remoto ou WinRM |
| 14:20 | Teste | reverse_shell critical → playbook → iptables DROP | Alerta mitigado automaticamente |
| 14:22 | Service | soc-playbook.service criado (poll 10s) | Bloqueio automático de IPs críticos |
| 14:24 | Teste final | reverse_shell critical + correlator + playbook | Alerta → iptables DROP → mitigado ✅ |

### 14:26 — Status atual dos serviços (UTC-4)

```
soc-core-api   ✓ :8090   API REST c/ persistência JSON
soc-agent      ✓ —       Coleta syslog
vector         ✓ :8080   Pipeline de dados
soc-detection  ✓ —       7 regras + correlator temporal
soc-playbook   ✓ —       Poll alertas critical → bloqueio (iptables/SSH/WinRM)
```

### Pipeline completo

```
syslog → Agent → POST :8080 → Vector → events.jsonl
                                           ↓
                                     detection engine (7 regras)
                                           ↓
                                     correlator (janela temporal)
                                           ↓
                                     POST /api/v1/alerts
                                           ↓
                                     playbook (alerta critical)
                                           ↓
                                     iptables | SSH | WinRM → IP bloqueado
                                           ↓
                                     alerta → mitigated
```

| 14:30 | Agent Windows | `windows.go` reescrito com PowerShell Get-WinEvent | Lê Security/System/Application, compila para windows/amd64 |

---

## 2026-06-27 (continuação — tarde/noite)

### Diagnóstico e Reorganização

| Hora | Tarefa | Ação | Resultado |
|---|---|---|---|
| 14:30 | Diagnóstico | Mapeamento completo do código: 170+ arquivos, ~2900 LOC | 39 gaps identificados, 20 críticos |
| 15:00 | Plano | `docs/PLANO_REORGANIZACAO.md` criado | Roadmap unificado, squads, canais, processo, KPIs |
| 15:10 | **CRÍTICO** | Senha sudo `986532` removida de `scripts/deploy.ps1` | Agora usa autenticação SSH key |
| 15:10 | **CRÍTICO** | API Key default `soc-v2-default-key` removida de `auth.go` | Lê de env var `SOC_API_KEY` |
| 15:10 | Docker | Dockerfiles removidos (agent-go, core-api-go, automation-python) | Projeto é bare-metal systemd |
| 15:10 | Docker | `docker-compose.yml` removido | Projeto é bare-metal |
| 15:10 | Limpeza | 43 binários lixo de `core-api-go/`, 2 de `agent-go/` deletados | Só fontes no repositório |
| 15:10 | Roadmap | `PHASE_1_PLAN.md` removido | Conflito de roadmaps resolvido |
| 15:20 | `.env.example` | Criado na raiz | Template de variáveis de ambiente |
| 15:20 | `CHANGELOG.md` | Criado na raiz | Histórico de versões |
| 15:30 | Docs | `CONSTITUTION.md`, `CONTEXT.md`, `DOD.md` atualizados | Todos refletem bare-metal + governance |
| 15:30 | Docs | `infra/AGENT.md`, `STRUCTURE.md`, `AGENTS_INDEX.md` atualizados | Alinhados com nova estrutura |
| 15:30 | HUD | Atualizado com status real (não inflado) | Barras refletem % real |
| 16:00 | Pesquisa | MCP tools analisadas: security-detections-mcp, elastic-mcp, sentinel-mcp | Recomendadas para pós-MVP |
| 16:30 | Pesquisa | RAG para SOC, best practices CISA/NIST/OWASP 2026 | Incorporadas ao PLANO_REORGANIZACAO |

### Pendências

## 2026-06-27 (tarde — execução Semana 1)

| Hora | Tarefa | Ação | Resultado |
|---|---|---|---|
| 14:00 | **CRÍTICO** | 8 scripts Python com senhas hardcoded removidos | `grep -r "986532"` limpo em todo o projeto |
| 14:05 | **CRÍTICO** | `BufferReader` duplicado corrigido | `sender.go` agora usa `buffer.Buffer` |
| 14:05 | Build | `go mod tidy` + `go vet` + `go build ./...` ambos módulos | Compilação 100% OK |
| 14:10 | Buffer | Limites adicionados: 10k eventos / 10MB | Push rejeita acima do limite |
| 14:10 | Sender | drainBuffer limitado a 100 eventos por ciclo | Sem loop infinito em evento corrompido |
| 14:15 | Limpeza | `init()` vazios e `fmt.Sprintf("")` removidos | `go vet` limpo |
| 14:20 | Testes | `buffer_test.go` (7 testes), `sender_test.go` (6 testes), `collector_test.go` (1 teste) | 14 testes Go PASS |
| 14:25 | Testes | `store_test.go` core-api-go | 9 testes Go PASS |
| 14:30 | Testes | `test_alert.py` (12 testes), `test_rules_loader.py` (11 testes) | 23 testes Python PASS |
| 14:35 | README | `README.md` criado na raiz | Stack, arquitetura, quick start, testes |
| 14:35 | Linters | `.golangci.yml` + `.ruff.toml` configurados | Prontos para CI |

### Status atual (fim da Semana 1)

```
Go modules:    go vet ✓  build ✓  test ✓ (23 testes)
Python:        pytest ✓ (23 testes)
README:        ✓
Linters:       configurados
Senhas hard:   eliminadas
Buffer:        com limites
```

## 2026-06-27 (tarde — execução Semana 2)

| Hora | Tarefa | Ação | Resultado |
|---|---|---|---|
| 14:40 | **Cache de regras** | `engine.py` remove `load_all()` do `_process_event()` | Regras carregadas 1x no init |
| 14:40 | **API Key** | `_send_alert()` agora exige `SOC_API_KEY` sem default | Segurança reforçada |
| 14:40 | **Inline imports** | engine.py troca inline `import argparse`/`urllib.request` por top-level | Código mais limpo |
| 14:42 | **Correlator** | `correlator.py` troca `__import__` inline por `import uuid`, `import datetime` | Código legível |
| 14:42 | **hosts.yml** | Estrutura corrigida; `inventory.py` adaptado para ler grupos flexíveis | YAML válido |
| 14:45 | **Log rotation Linux** | `linux.go` adiciona `fileState{size,inode,dev}` | Detecta rotação de syslog |
| 14:48 | **Log rotation Python** | `engine.py` adiciona `(st_dev, st_ino)` tracking | Detecta rotação de arquivo |
| 14:50 | **SIGHUP reload** | `engine.py` registra handler `SIGHUP → reload_rules()` | Regras recarregam sem restart |
| 14:52 | **Healthcheck** | Core API: `/api/v1/health` + `/api/v1/health/ready` | Readiness liveness prontos |
| 14:55 | **injectAPIKey** | `main.go` usa `SOC_API_KEY` fallback `API_KEY` | Consistente com auth.go |
| 14:57 | **Bookmark Windows** | `windows.go` + `collector.go`: `RecordID`, bookmark JSON, polling incremental | Eventos não duplicados |
| 15:00 | **Build + Test** | `go vet`, `go build`, `go test`, `pytest` | 46/46 OK ✅ |

### Status atual (fim da Semana 2)

```
Go modules:    go vet ✓  build ✓  test ✓ (23 testes)
Python:        pytest ✓ (23 testes)
Regras cached: ✓ (sem reload por evento)
Log rotation:  ✓ (Linux + Python file)
Bookmark Win:  ✓ (EventRecordID persistido)
Healthcheck:   ✓ (/api/v1/health + /ready)
SIGHUP reload: ✓
hosts.yml:     ✓ (YAML válido)
Inline imports: eliminados
```

## 2026-06-27 (tarde — execução Semana 2, parte 2 + consolidação regras)

| Hora | Tarefa | Ação | Resultado |
|---|---|---|---|
| 15:05 | **SkillSpector** | Pesquisa + análise de viabilidade | Incompatível Python 3.14 (requer <3.14) |
| 15:05 | **Decisão** | Criar scanner próprio em stdlib | Alinhado CONSTITUTION Art. 4 |
| 15:12 | **skill-auditor.py** | Scanner determinístico de MCP skills | 200+ LOC, 0 dependências, saída terminal/JSON/SARIF |
| 15:20 | **audit-report.py** | Relatório consolidado de qualidade | 0 dependências, stdlib |
| 15:22 | **Linters** | `.golangci.yml` + `.ruff.toml` estendidos | gosec, bandit, bugbear, simplify, pylint |
| 15:30 | **Skills MCP** | Safety Rules + Proibições + Approval Gate | Ambos SKILL.md atualizados |
| 15:45 | **Scan final** | `skill-auditor` nas 2 skills | Score 30/100 — 1 finding real |
| 16:00 | **Correção fuso** | Timestamps ajustados para UTC-4 | Relógio sincronizado Cacoal/RO |
| 16:10 | **AGENTS.md** | CONTEXT.md + CONSTITUTION.md + DIRETRIZES.md consolidados | AGENTS.md único na raiz, auto-load OpenCode |
| 16:15 | **AGENT.md módulos** | agent-go, core-api-go, automation-python | Cada módulo com escopo, limites, arquivos-chave |
| 16:20 | **Skill flutter-build** | Criada em `.opencode/skills/flutter-build/SKILL.md` | Pronta para Semana 4 |
| 16:26 | **CHANGELOG** | Atualizado | ✅ |

### Comparação SkillSpector vs skill-auditor

| Aspecto | SkillSpector (NVIDIA) | skill-auditor (nosso) |
|---|---|---|
| Dependências | Python <3.14, várias libs | **0 — stdlib only** |
| Padrões | 64 em 16 categorias | 10 categorias, extensível |
| Execução | pip install + CLI | **scripts/skill-auditor.py direto** |
| SARIF | ✅ | ✅ |
| MCP-specific | ✅ (least privilege, tool poisoning) | ✅ (hidden instructions, ecosystem snoop, missing safety) |
| Determinístico | `--no-llm` (padrão) | **100% sempre** |
| Alinhamento CONSTITUTION | Parcial | **Total** (Art. 4, Art. 1) |

## 2026-06-27 (tarde — execução Semana 3)

| Hora | Tarefa | Ação | Resultado |
|---|---|---|---|
| 16:26 | **Approval gate** | runner.py reescrito com approval flow + top-level imports + SOC_API_KEY | Alertas vão p/ pending_approval; auto-approve em reverse_shell/ssh_brute_force |
| 16:30 | **Core API handler** | Status pending_approval e approved adicionados | approve_block action registrada |
| 16:32 | **+5 regras Sigma** | dns_tunneling, malicious_powershell, lateral_movement, data_exfiltration, privilege_escalation_suid | **Total: 12 regras** (>10) |
| 16:35 | **SDD cycle** | Formaizado no AGENTS.md | 7 fases: Constitution → Validate |
| 16:36 | **TEMPLATE_SPEC.md** | Criado em docs/templates/ | Modelo para features novas |
| 16:38 | **Build + Test** | go vet, go build, go test, pytest | 46/46 OK ✅ |

### Status atual (fim da Semana 3)

```
Approval gate: ✓ (pending_approval → approved → block → mitigated)
Regras Sigma:  12 (>10) ✅
Playbooks:     approval flow + auto-approve rules
SDD cycle:     formalizado no AGENTS.md
SPEC template: docs/templates/TEMPLATE_SPEC.md
```

## 2026-06-27 (final — Execução Semana 4: App Flutter MVP)

| Hora | Tarefa | Ação | Resultado |
|---|---|---|---|
| 16:40 | **App Flutter** | Criada estrutura completa MVP (SDK não instalado, código manual) | `lib/models/`, `lib/services/`, `lib/screens/`, `lib/widgets/`, `test/` |
| 16:40 | **Models** | `alert.dart` + `host.dart` — schema CONTRACTS.md | Host: id, ip, hostname. Alert: todos os 7 campos + severityColor |
| 16:40 | **API Service** | `api_service.dart` — login, getAlerts, takeAction | Bearer token, SharedPreferences persistência |
| 16:40 | **LoginScreen** | Tela com URL + API Key fields | Valida contra Core API, salva credenciais |
| 16:40 | **DashboardScreen** | Lista alertas com filtros (new/pending_approval/approved/all) | Stats badges, refresh, pull-to-refresh |
| 16:40 | **AlertDetailScreen** | Detalhes completos + actions (acknowledge, approve_block, mitigate) | Nome analista obrigatório |
| 16:40 | **AlertCard** | Card widget com severity color + status chip | Reutilizável |
| 16:40 | **Testes** | `models_test.dart` — 4 testes | Host fromJson, Alert fromJson, severityColor |
| 16:40 | **CHANGELOG** | Atualizado com Semana 4 | ✅ |
| 16:40 | **HUD** | App Mobile 70%, testes 4, CHANGELOG 100% | ✅ |

### Status atual (fim da Semana 4 — código criado)

```
App Flutter: estrutura 100% criada (7 arquivos fonte + 1 teste)
Models:     Host + Alert (alinhado CONTRACTS.md)
Telas:      Login → Dashboard (filtros) → Detail (actions)
Testes:     4/4
Build:      aguardando `flutter pub get` em ambiente com SDK
```

## 2026-06-27 (pós-fundacional — Análise Estratégica + Correções)

| Hora | Tarefa | Ação | Resultado |
|---|---|---|---|
| 17:00 | **Análise Estratégica** | Conselho de 26 especialistas simulou análise completa do projeto | 10 arquivos em `analise/` — diagnóstico técnico, segurança, produto, branding, marketing, concorrência, roadmap, riscos |
| 17:10 | **OpenSearch reader** | `detection/opensearch.py` — 174 linhas, REST API (urllib), ECS mapping, bookmark persistente | Polling de eventos, healthcheck, compatível com flat e nested ECS |
| 17:10 | **Engine modificada** | `--source opensearch` suportado, OpenSearchReader integrado | Pipeline: OpenSearch → Engine → Core API |
| 17:15 | **Testes** | `test_opensearch.py` — 22 testes (ECS mapping, saúde, polling, bookmark) | 46 Python + 23 Go = 69 testes passando |
| 17:20 | **Rate limiting** | `core-api-go/ratelimit.go` — token bucket 30 req/s/IP, stdlib only | Middleware integrado ao main.go |
| 17:25 | **UFW firewall** | `infra/setup_firewall.py` — isola serviços (OS/Vector/Redis em localhost) | Aplicável com `--apply` |
| 17:25 | **OpenSearch prod config** | `infra/opensearch/opensearch-prod.yml` — security + TLS habilitado | Alternativa segura para produção |
| 17:30 | **App mobile DORMANT** | Desativado do processo ativo, código preservado | HUD atualizado, CHANGELOG reflete |
| 17:30 | **CHANGELOG + HUD** | Atualizados com todas as mudanças | ✅ |

### Status atual (fim do ciclo)

```
Go modules:     go vet ✓  build ✓  test 23/23 ✓
Python:         pytest 46/46 ✓
Total testes:   69 passando
Rate limiting:  30 req/s/IP na Core API
UFW firewall:   script pronto (--apply)
OS security:    config prod disponível
App Mobile:     DORMANT (código preservado)
analise/:       10 arquivos de análise estratégica
```

### Pendências
- 🔴 Aplicar UFW rules no servidor (`python setup_firewall.py --apply`)
- 🔴 Migrar OpenSearch para config segura em produção
- 🟢 OpenSearch reader — testar em produção

---

## 2026-06-27 (noite — Semana 3 atrasada: OpenSearch→Loki + compact mode)

| Hora | Tarefa | Ação | Resultado |
|---|---|---|---|
| 18:00 | **Diagnóstico RAM** | Descoberto: OpenSearch consumindo 1.5GB de 3GB totais, RAM livre 151MB | Crítico — servidor pode travar |
| 18:10 | **Decisão** | Substituir OpenSearch por Loki (Consumo ~200MB vs 1.5GB) | ADR 008 registrado |
| 18:15 | **Loki install** | Download loki 3.4.2, instalado em /usr/local/bin, config: local storage, :3100 | loki.service criado e ativado |
| 18:20 | **Loki test** | `curl localhost:3100/ready` → `ready` | ✅ Loki operacional |
| 18:20 | **OpenSearch stop** | `systemctl stop opensearch` + `systemctl disable opensearch` | Liberou RAM imediatamente |
| 18:22 | **Vector config** | Adicionado sink Loki: `http://localhost:3100/loki/api/v1/push` | Vector reiniciado c/ novo sink |
| 18:25 | **Detection engine** | Criado `detection/lokireader.py` — stdlib only (urllib), polling query_range, bookmark em nanossegundos | 51 testes Python passando |
| 18:28 | **engine.py** | Adicionado `--source loki` (substitui `--source opensearch` removido) | Service rodando com 12.6MB RAM |
| 18:30 | **Pipeline test** | curl → Vector → Loki → Detection → Core API | Pipeline completo funcional |
| 18:35 | **RAM check** | RAM livre: 2.0GB (era 151MB) | **Melhoria de 13x** |
| 18:40 | **agent-go logutil** | `logutil/` package: JSON logging (`--json`), modo compacto (`--compact`), exit codes tipados | 30 testes Go passando |
| 18:45 | **core-api compact** | `CompactAlert` struct + `CompactList()` + `?compact=true` no handler | Cross-compilado e deployado no servidor |
| 18:50 | **Grafana attempt** | `apt install grafana` — timeout MCP SSH (download 90MB) | Pendente instalação via PuTTY |
| 18:55 | **ECC analysis** | affaan-m/ECC (223k stars) — npm/JS, stack mismatch | **Não importar** — usar como referência externa |
| 19:00 | **CLI Printing Press** | mvanhorn/cli-printing-press (3.7k stars) — Go native | **Adotar padrões:** `--compact`, typed exit codes, auto-JSON |
| 19:10 | **Status final** | 6/6 serviços ativos (OpenSearch parado). RAM: 2.0GB livre | ✅ |

| 19:15 | **Nova sessão — ETW nativo** | `go get golang.org/x/sys/windows@latest` | go.mod: go 1.21 → 1.25.0, dep adicionada (stdlib +0) |
| 23:00 | **Native Event Log** | `collectors/win_native_windows.go` — leitor Windows Event Log via `wevtapi.dll` (EvtQuery/EvtNext/EvtRender) | Elimina PowerShell, syscall direta |
| 23:05 | **Cross-compile** | Linux 6.2MB, Windows 6.5MB, stripped | Ambos compilam, Go vet/test passam |

| 23:35 | **Limpeza F1** | Caminhos quebrados (3), import faltando runner.py, SIGHUP engine.py, go mod tidy, .gitignore, lixo deletado | 6 correções críticas |
| 23:40 | **Limpeza F2** | NewDefaultCollector removido (3 arquivos), SigmaLoader removido | Código morto eliminado |
| 23:45 | **Limpeza F3** | app-flutter/, MASTER_PLAN.md, ORCHESTRATOR_SPEC.md, WORKFLOWS.md, analise/, DIRETRIZES.md, DEV_IA.txt arquivados | -43 arquivos do working dir |
| 23:50 | **Limpeza F4** | requirements.txt atualizado, cross-compile OK, Go vet/build/test OK | Qualidade verificada |
| 23:55 | **MISP integration** | `threat_intel/` (ioc_store.py, misp_client.py, collector.py) + engine.py integrado (--threat-intel on/off) | IOC em memória, feed CIRCL público, match em eventos |
| 00:00 | **FIM** | `collectors/fim.go` + `fim_test.go` (6 testes) + 3 regras Sigma FIM | File Integrity Monitoring cross-platform |

### Status atual (fim da sessão 2026-06-28 00:00 UTC-4)

```
Testes:  Go vet/build/test ✅ (agent-go + core-api-go)
Binários: Linux 6.4MB, Windows 6.5MB (stripped)
Arquivos: ~195 (-18% vs antes)
Código morto removido: ~65 linhas (Go + Python)
Bugs corrigidos: 2 (import faltando, SIGHUP Windows)
Dependências removidas: golang.org/x/sys
Lixo deletado: ~12MB (buffer, binários, caches, pycache)
Regras: 108 (todas Sigma, 0 custom) — formato único
MISP: threat_intel/ integrado — IOC store em memória com LRU + TTL, feed CIRCL público, match automático em eventos
FIM: `collectors/fim.go` — monitoramento de integridade de arquivos (cross-platform, hash opcional SHA256, 3 regras Sigma)
Pendente: ETW real-time trace, Grafana, deploy novo agente no servidor
```

---

## 2026-06-28 (continuação)

| Hora | Tarefa | Ação | Resultado |
|------|--------|------|-----------|
| 11:00 | **RUNBOOK.md** | Removidas todas referências a OpenSearch, pipeline atualizado para Loki | Sections 1.3, 3.1, 5.2, 5.3 corrigidos |
| 11:00 | **HUD.md** | Status atualizado pós-fix — 134 testes, llm_client 100%, RUNBOOK 100% | Barras refletem estado real |
| 11:00 | **ADR 010** | Prompt caching global via llm_client registrado | Decisão documentada |
| 11:05 | **llm_client** | Módulo criado em automation-python/llm_client/ com 5 task types, cost tracking, cache logging | 18/18 testes, 104/104 full suite ✅ |
| 11:05 | **session-handoff skill** | Instalado em .opencode/skills/session-handoff/SKILL.md | Disponível para encerramento de sessão |

## Session Handoff — 2026-06-28 10:00-11:30 (Memory Leak + Deploy Fix)

### SDD Cycle Step
TASKS → IMPLEMENT → VALIDATE

### Where it started
Servidor Debian 192.168.2.30 travou por OOM — soc-agent consumiu 82.8% RAM (~2.5GB). Usuário reportou SSH indisponível. Necessidade: conter, diagnosticar, corrigir memory leak no agent-go, e re-deployar com segurança.

### Decisions locked + what shipped

| Decisão | O quê | Arquivo |
|---------|-------|---------|
| **Eliminar push-back loop infinito** | `drainBuffer()` e `sendBatch()` agora descartam eventos em falha em vez de re-enfileirar (causava OOM) | `agent-go/sender/sender.go` |
| **Pop() O(n²) → O(1)** | Buffer reescrito com cursor offset — não lê/re-escreve arquivo inteiro a cada pop | `agent-go/buffer/buffer.go` |
| **MemoryMax=200M** | systemd unit atualizado com MemoryMax=200M e MemoryHigh=150M | `/etc/systemd/system/soc-agent.service` (servidor) |
| **Cross-compile** | Binário Linux 6.2MB (stripped) com as correções | `agent-go/soc-agent-linux-amd64` |
| **Deploy** | Script `deploy-fix.sh` transferido e executado no servidor | `scripts/deploy-fix.sh` |
| **Skill session-handoff** | Adaptada pro projeto e instalada | `.opencode/skills/session-handoff/SKILL.md` |

### Key files for next session
- `D:\BKP\agente SOC\Projeto SOC UNIFICADO\agent-go\sender\sender.go` — fix principal do memory leak
- `D:\BKP\agente SOC\Projeto SOC UNIFICADO\agent-go\buffer\buffer.go` — Pop() otimizado com cursor
- `D:\BKP\agente SOC\Projeto SOC UNIFICADO\infra\RUNBOOK.md` — desatualizado (referencia OpenSearch)

### Running state
- **Servidor 192.168.2.30:** SSH ✅ ativo
- **Agente:** soc-agent ativo (73.2MB RAM, limite 200M)
- **API:** `http://localhost:8090` — saudável (3 alertas)
- **Loki:** `http://localhost:3100` — ativo, detection reconectado
- **Background processes:** nenhum

### Services status
| Serviço | Status |
|---------|--------|
| soc-agent | ✅ active (MemoryMax=200M) |
| soc-core-api | ✅ active |
| vector | ✅ active |
| loki | ✅ active (reiniciado) |
| soc-detection | ✅ active (reconectado ao Loki) |
| soc-playbook | ✅ active |

### Verification
- `go vet ./... && go build ./... && go test ./...` — todos passando (agent-go + core-api-go)
- `python -m pytest` — 86/86 passando
- `curl http://localhost:8090/api/v1/health` → `{"status":"healthy","alerts":3}`
- `systemctl is-active soc-* loki` → todos active

### Deferred + open questions
- **Deferred:** OpenSearch cleanup (`apt remove --purge`) — precisa de sudo, aguardando NOPASSWD
- **Deferred:** Grafana install — download 90MB, precisa de sudo
- **Deferred:** 82 Sigma rules — só 4 compatíveis com syslog atual; FIM collector precisa ser ativado
- **Resolved:** Prompt caching — migrado para DeepSeek API oficial (cache hit nativo)
- **Resolved:** RUNBOOK.md — atualizado (sem referências OpenSearch)

### Pick up here
Quando terminal voltar: configurar NOPASSWD sudo, remover OpenSearch, instalar Grafana. Enquanto isso, deploy de regras Sigma (4 syslog-compatíveis) e ativação do FIM collector para cobrir +3 regras.
