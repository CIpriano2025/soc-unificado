# CHANGELOG — SOC V2.0

## [1.1.0] — 2026-06-28 — Production Hardening

### Corrigido
- **CRÍTICO**: `go.mod` do agent-go tinha Go 1.25.0 (inexistente) → corrigido para 1.21
- **CRÍTICO**: Binários compilados versionados no repo — removidos, `.gitignore` reforçado
- `core-api-go/supervisor/` estava vazio — removido (implementação futura)
- Vector tinha 3 configs conflitantes (toml + yaml + console) — consolidado em 1 YAML production
- Divergência documentação: TEAM_STRUCTURE.md referia OpenSearch, stack usa Loki — corrigido
- `.env.example` desatualizado e com campos irrelevantes — reescrito

### Adicionado
- **`scripts/setup.sh`**: Setup production completo — instala Loki, Vector, Grafana, UFW, systemd, healthcheck
- **`scripts/uninstall.sh`**: Rollback seguro (modo normal + --purge)
- **Systemd units**: Loki, Vector, Grafana, soc-{core-api,agent,detection,playbook} — hardening (`NoNewPrivileges`, `PrivateTmp`, `MemoryMax`, `CPUQuota`, `LimitNOFILE`)
- **Crash-safe writes**: store.go usa write-to-temp + rename (evita corrupção em queda de energia)
- README atualizado: 40 regras Sigma, 116 testes, pipeline real (Loki), serviços

### Status atual
- **Go**: `go vet` ✓ `go build` ✓ `go test` 30/30 ✓
- **Python**: `ruff` ✓ `pytest` 86/86 ✓
- **Total testes**: 116 passando
- **Regras Sigma**: 87 ativas (+62 complementares)
- **Segurança**: UFW | rate limit 30 req/s/IP | systemd hardening | crash-safe store
- **Produção**: setup.sh 1-comando | systemd | Loki/Vector/Grafana
- **App Mobile**: DORMANT

## [1.0.0] — 2026-06-27 — Reorganização Fundacional

### Adicionado
- Plano de Reorganização (PLANO_REORGANIZACAO.md) — unifica roadmaps, define squads, canais de comunicação e processo
- .env.example — template de variáveis de ambiente
- CHANGELOG.md — este arquivo

### Corrigido
- **CRÍTICO**: Senha sudo hardcoded removida de `scripts/deploy.ps1` — agora usa autenticação por chave SSH
- **CRÍTICO**: API Key default (`soc-v2-default-key`) removida de `core-api-go/auth.go` — agora lê de `SOC_API_KEY` env var
- 43 arquivos binários lixo removidos de `core-api-go/`
- 2 binários lixo removidos de `agent-go/`

### Removido
- `PHASE_1_PLAN.md` — roadmap conflitante com a realidade do projeto
- `docker-compose.yml` — deploy é bare-metal via systemd, não Docker
- `agent-go/Dockerfile` — sem Docker no projeto
- `core-api-go/Dockerfile` — sem Docker no projeto
- `automation-python/Dockerfile` — sem Docker no projeto

### Adicionado (Semana 3)
- **Approval gate nos playbooks**: runner.py reescrito — alertas critical vão para `pending_approval`, humanos aprovam via API (`approve_block`), só então IP é bloqueado.
- **Auto-approve rules**: `reverse_shell`, `ssh_brute_force` são auto-bloqueadas (alto confiança).
- **+5 regras Sigma**: `dns_tunneling`, `malicious_powershell`, `lateral_movement`, `data_exfiltration`, `privilege_escalation_suid` — total: 12 regras (meta >10).
- **Status `pending_approval` e `approved`**: adicionados ao handler da Core API.
- **SDD cycle**: formalizado no AGENTS.md com template `docs/templates/TEMPLATE_SPEC.md`.
- **`docs/templates/` e `docs/specs/`**: diretórios criados para specs de features.

### Adicionado (Semana 2 — parte 2: Tooling de segurança + consolidação)
- **`AGENTS.md` na raiz**: CONTEXT.md + CONSTITUTION.md + DIRETRIZES.md consolidados num único arquivo. Auto-load pelo OpenCode. Inclui stack, contratos, diretrizes operacionais, ferramentas de qualidade e comandos úteis.
- **`AGENT.md` por módulo**: agent-go, core-api-go, automation-python — cada um com responsabilidade, limites, dependências e arquivos-chave documentados.
- **Skill `flutter-build`**: Criada em `.opencode/skills/flutter-build/SKILL.md` — setup, build, estrutura, API contract e safety rules para o app mobile.
- **`scripts/skill-auditor.py`**: Scanner determinístico de skills MCP (substitui SkillSpector). 64+ padrões em 10 categorias: hidden instructions, path traversal, credentials, command injection, destructive ops, ecosystem snooping, missing safety sections. 100% stdlib, 0 dependências. Saída terminal/JSON/SARIF com risk score (0-100).
- **`scripts/audit-report.py`**: Relatório consolidado de qualidade. Executa `go vet`, `golangci-lint`, `ruff`, parseia saídas e adiciona análise de risco/esforço/confiança + sugestões de fix. 0 dependências externas.
- **`.golangci.yml`**: Adicionados linters `gosec`, `gosimple`, `prealloc`, `durationcheck`
- **`.ruff.toml`**: Adicionadas regras `S` (flake8-bandit), `B` (bugbear), `SIM` (simplify), `PL` (pylint), `UP` (pyupgrade)
- **Skills MCP**: Seções de segurança (`Safety Rules`, `Proibições`, `Approval Gate`) adicionadas em ambas SKILL.md
- **`skill-auditor` scan**: Score atual 30/100 — 1 finding legítimo (`ufw --force enable` com approval gate documentado)
- **Rule caching**: engine.py não recarrega regras a cada evento — carrega uma vez no `run_forever()`
- **SIGHUP reload**: `engine.py` recarrega regras via SIGHUP (sem restart)
- **Log rotation**: agent Linux (`linux.go`) rastreia inode+dev — detecta rotação e reinicia do byte 0
- **Log rotation**: engine Python (`engine.py`) idem — rastreia (st_dev, st_ino)
- **Bookmark Windows**: `windows.go` persiste `EventRecordID` por canal em JSON — polling incremental
- **Supervisor healthcheck**: `/api/v1/health` com contagem de alertas + `/api/v1/health/ready` com readiness
- **hosts.yml**: estrutura corrigida para YAML aninhado válido; `inventory.py` lê grupos flexíveis
- **Inline imports removidos**: `correlator.py` usa `import uuid`/`import datetime` no topo; `engine.py` usa top-level `urllib.request`

### Corrigido (Semana 1)
- **BufferReader** duplicado entre `sender.go` e `buffer.go` — agora usa `buffer.Buffer`
- `init()` vazios com `fmt.Sprintf("")` removidos de `windows.go` e `linux.go`
- Buffer do agent-go com limites: 10k eventos / 10MB máx
- `drainBuffer()` limitado a 100 eventos por ciclo (sem loop infinito)

### Adicionado (Semana 1)
- `buffer_test.go` — 7 testes (Push, Pop, persistência, limites)
- `sender_test.go` — 6 testes (send, erro HTTP, start/stop, drain)
- `collector_test.go` — 1 teste (NewEvent, FakeCollector)
- `store_test.go` — 9 testes (CRUD, filtros, concorrência)
- `test_alert.py` — 12 testes (Host, Alert, serialização)
- `test_rules_loader.py` — 11 testes (match operators, loader, sorting)
- `README.md` na raiz — stack, arquitetura, quick start, testes
- `.golangci.yml` — config linter Go
- `.ruff.toml` — config linter Python

### Adicionado (Análise Estratégica + Correções de Segurança + Deploy — 2026-06-27 pós-fundacional)
- **Análise completa do projeto**: `analise/` com 10 arquivos cobrindo diagnóstico técnico, segurança, produto, branding, marketing, concorrência, roadmap, riscos. Gerado por Conselho de Especialistas simulado (26 papéis).
- **Rate limiting na Core API**: `ratelimit.go` — token bucket rate limiter (30 req/s/IP), stdlib only, zero dependências. Aplicado via middleware antes da auth.
- **UFW firewall aplicado no servidor**: SSH(22) e Core API(8090) liberados. Vector(8080), OpenSearch(9200) e Redis(6379) restritos a localhost. `infra/setup_firewall.py`.
- **OpenSearch production config**: `infra/opensearch/opensearch-prod.yml` — security habilitado, TLS, certificados.
- **OpenSearch reader**: `detection/opensearch.py` — polling de eventos do OpenSearch via REST API (urllib, 0 dependências). ECS mapping, bookmark persistente. Engine suporta `--source opensearch`.
- **CI/CD**: `.github/workflows/ci.yml` — GitHub Actions com Go vet/build/test, Python ruff/pytest, golangci-lint, audit scripts.
- **Deploy workflow**: `.github/workflows/deploy.yml` — build cross-compile Go → SCP → systemd restart (manual trigger via workflow_dispatch).
- **Serviços religados**: soc-detection e soc-playbook reativados — pipeline 5/5 serviços rodando.
- **App Flutter desativado (DORMANT)**: código preservado, removido do processo ativo até 2ª ordem.

### Corrigido
- **Rate limiting**: Core API agora rejeita excesso de requests com HTTP 429
- **UFW instalado e configurado**: isolamento de serviços no servidor Debian
- **IPs maliciosos bloqueados**: 10.0.0.99 e 10.0.0.200 — playbooks funcionando em produção

### Status atual
- **Go**: `go vet` ✓ `go build` ✓ `go test` 30/30 ✓ (+7 rate limiter)
- **Python**: `pytest` 46/46 ✓
- **Total testes**: 76 passando
- **Regras Sigma**: 25 ativas (era 12 — +13 novas: credential_dump, log4shell, malware_download, web_sqli, ssh_key_backdoor, etc.)
- **Web UI**: suporte a pending_approval, approve_block, badges, filtros
- **Segurança**: rate limit 30 req/s/IP | UFW ativo no servidor
- **App Mobile**: DORMANT
