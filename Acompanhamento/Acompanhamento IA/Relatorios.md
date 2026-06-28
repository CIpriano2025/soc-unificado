---
tags: [soc-v2, acompanhamento, relatorios]
---

# Relatórios de Progresso

## Relatórios Anteriores

| Data | Hora | Resumo |
|---|---|---|
| 2026-06-27 | 10:00 | Fundação: estrutura, regras, contratos, stack definida |
| 2026-06-27 | 14:00 | Pipeline MVP completo: syslog → Agent → Vector → Engine → API |

---

## Relatório — 2026-06-27 14:20

### Concluído
- 10:15 Estrutura do projeto criada + documentos normativos
- 11:00 Debian 13 formatado, SSH key, toolchain Go/Python
- 12:00 Core API Go: CRUD alertas, auth Bearer, systemd
- 12:20 Agent Go: coleta syslog, buffer, POST
- 12:40 Vector pipeline: source :8080 → sinks (console + file + API)
- 13:00 codedev-mcp removido, ADR 007, DOD atualizado
- 13:15 Detection engine Python: regras YAML, tail file, POST alertas
- 13:30 Regra ssh_brute_force funcional
- 14:00 Pipeline completo testado: alerta → API → listagem

### Rodando no Debian (192.168.2.30)
```
soc-core-api  ✓ :8090    Core API
soc-agent     ✓ —        Coletor syslog
vector        ✓ :8080    Pipeline dados
soc-detection ✓ —        Motor detecção
```

### Pipeline
```
syslog → Agent → Vector → events.jsonl → Engine → POST → API → GET /alerts
```

### Próximo
- Mais regras de detecção
- OpenSearch
- Correlação + Playbooks

---

## Relatório — 2026-06-27 16:30 (America/Porto_Velho -04) — Cacoal/RO

### Concluído (Correções Críticas)
- Diagnóstico completo do código (170+ arquivos, ~2900 LOC, 39 gaps)
- `docs/PLANO_REORGANIZACAO.md` — roadmap unificado, squads, processo, KPIs
- **CRÍTICO**: Senha sudo hardcoded removida de `scripts/deploy.ps1`
- **CRÍTICO**: API Key default `soc-v2-default-key` removida de `core-api-go/auth.go`
- Dockerfiles e `docker-compose.yml` removidos (stack bare-metal systemd)
- 45 arquivos binários/lixo removidos de `agent-go/` e `core-api-go/`
- `PHASE_1_PLAN.md` removido (conflito de roadmap)
- `.env.example` e `CHANGELOG.md` criados na raiz
- `CONSTITUTION.md`, `CONTEXT.md`, `DOD.md`, `infra/AGENT.md`, `STRUCTURE.md`, `AGENTS_INDEX.md` alinhados
- HUD atualizado com status real (não inflado)
- Pesquisa de MCP tools e best practices CISA/NIST/OWASP 2026 incorporadas

### Pendente (início da Semana 1)
- 9 scripts Python com senhas hardcoded na raiz → remover
- `BufferReader` duplicado entre `sender.go` e `buffer.go` → corrigir
- `go.sum` ausente em ambos módulos Go → `go mod tidy`
- `go test`: 0% cobertura → Semana 1-2
- README.md raiz: não existe → criar
- App Flutter: 0% → Semana 4
