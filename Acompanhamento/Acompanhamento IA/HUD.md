---
tags: [soc-v2, acompanhamento, hud]
atualizado: 2026-06-27 21:15 (America/Porto_Velho -04) — Cacoal/RO
---

# HUD Executivo — SOC V2.0

## Equipe

```
                    ┌─────────────────────────────────┐
                    │   ARQUITETO (orquestrador)       │
                    │   Delega, revisa, decide         │
                    ├─────────────────────────────────┤
                    │   task tool → cada agente        │
                    └─────────────────────────────────┘
                              │
         ┌────────────────────┼────────────────────┐
         ▼                    ▼                    ▼
   Infra & Pipeline     Core Engine            Detecção
   AGENT_INFRA.md       AGENT_BACKEND.md       AGENT_DETECTION.md
   Servidor, Loki,      agent-go,              engine.py, Sigma,
   Vector, Grafana,     core-api-go,           playbooks,
   systemd, UFW,        81 testes Go           Loki reader, correl
   deploy                                     ├────────────────┐
                                              ▼                ▼
                                        QA & Security     App Flutter
                                        AGENT_QA.md       (DORMANT)
                                        Auditoria, DOD
```

## Status Real

```
Infra (Debian bare-metal)    [■■■■■■■■■■] 100%
Pipeline (Vector → Loki)     [■■■■■■■■■■] 100%  (migrado de OpenSearch)
Core API (REST + JSON)       [■■■■■■■■■■] 100%  (+ compact mode `?compact=true`)
Agent Linux                  [■■■■■■■■■■] 100%  (logutil pkg + JSON logging + exit codes)
Agent Windows                [■■■■■■■■■■] 100%  (bookmark incremental)
Detection Engine (Loki)      [■■■■■■■■■■] 100%  (lê de Loki, não mais OpenSearch)
Correlação (janela temporal) [■■■■■■■■■■] 100%  (persistência JSON opcional)
Playbooks (approval gate)    [■■■■■■■■■■] 100%  (pending_approval + auto-approve)
Segurança                    [■■■■■■■■■■] 100%  (UFW + rate limit + approval gate + SSH only)
UFW Firewall                 [■■■■■■■■■■] 100%  (aplicado no servidor)
Skills MCP Security          [■■■■■■■■■■] 100%  (skill-auditor + safety sections)
Code Audit Tooling           [■■■■■■■■■■] 100%  (audit-report.py + linters estendidos)
Analise Estrategica          [■■■■■■■■■■] 100%  (10 arquivos, 26 especialistas)
CI/CD Pipeline               [■■■■■■■■□□]  80%  (workflows criados, aguardando secrets do GitHub)
Testes automatizados         [■■■■■■■■■■] 100%  (30 Go + 86 Python + 18 llm_client = 134 testes)
Servicos no servidor         [■■■■■■■■■■] 100%  (6/6 ativos: core-api, agent, vector, detection, playbook, loki)
OpenSearch                   [■■■■■■■■■■] 100%  (removido — 1.5GB RAM liberados)
Grafana                      [□□□□□□□□□□]   0%  (pendente instalação — terminal desligado)
App Mobile                   [■■■■■■■□□□]  70%  (DORMANT)
llm_client (DeepSeek API)      [■■■■■■■■■■] 100%  (integrado e testado — cache hit tracking ativo)
RUNBOOK.md                   [■■■■■■■■■■] 100%  (atualizado — sem referências OpenSearch)
session-handoff skill        [■■■■■■■■■■] 100%  (instalado em .opencode/skills/)
```

## Funcionando agora

```
syslog → Agent → POST :8080 → Vector → Loki ← Detection Engine (Loki reader + 7 regras + 1 correl) → Core API (compact mode `?compact=true`) → Playbook(approval gate) → iptables/WinRM
Testes: 134 (30 Go + 86 Python + 18 llm_client) | go vet: OK | go build: OK | ruff: OK | pytest: OK
UFW: active | 5/5 services running (agent desabilitado)
RAM livre: 2.3GB (era 151MB com OpenSearch)
```

## Serviços

| Serviço | Porta | Função | Status |
|---------|-------|--------|--------|
| soc-core-api | 8090 | API REST + persistência JSON + `?compact=true` | ✅ active |
| soc-agent | — | Coleta syslog | ❌ desabilitado (user request) |
| vector | 8080 | Pipeline de dados (sink: Loki + console + events_file) | ✅ active |
| soc-detection | — | 7 regras + Loki reader + correlação | ✅ active |
| soc-playbook | — | Bloqueio automático c/ approval gate | ✅ active |
| loki | 3100 | Log store (substitui OpenSearch) | ✅ active |

## Próximos Passos

1. 🟢 README atualizado ✅
2. 🟢 DeepSeek API integrada e testada ✅
3. 🟢 RUNBOOK.md atualizado ✅
4. 🟢 Memory leaks corrigidos ✅
5. 🟢 OpenSearch removido ✅
6. 🟡 Grafana install (terminal servidor disponível?)
7. 🟡 Configurar secrets do GitHub para CI/CD
8. 🟢 HUD atualizado ✅

## KPIs

| KPI | Meta | Atual |
|-----|------|-------|
| Alertas gerados/dia | > 10 | Pipeline funcional |
| Testes Go passando | 30/30 | **30** ✅ |
| Testes Python passando | 86/86 | **86** ✅ |
| Testes llm_client | 18/18 | **18** ✅ |
| Total testes | 134/134 | **134** ✅ |
| Regras Sigma ativas | > 10 | **25** prontas (7 ativas no detection engine) |
| Serviços no servidor | 6/6 ativos | 5/6 (agent desabilitado) |
| RAM livre | — | **2.3GB** (era 151MB c/ OpenSearch) |
| App Mobile | DORMANT | Código preservado |
| Rate limit na API | 30 req/s/IP | ✅ implementado |
| UFW Firewall | Ativo | ✅ SSH+API liberados, loki/Vector localhost |
| CI/CD | Workflows criados | Aguardando secrets do GitHub |
| DeepSeek API | Integrada | ✅ sk-... ativa, cache tracking OK |
| CHANGELOG atualizado | Semanal | ✅ |
