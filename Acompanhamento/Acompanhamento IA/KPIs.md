---
tags: [soc-v2, acompanhamento, kpis]
atualizado: 2026-06-27
---

# KPIs — Indicadores do SOC V2.0

> Métricas para acompanhar a saúde e evolução do sistema.

---

## KPIs de Progresso do Projeto

| KPI | Meta | Atual | Medição |
|---|---|---|---|
| Módulos implementados | 6/6 | 6/6 | agent-go, core-api-go, automation-python, vector, loki, docs |
| Testes passando | 81/81 | **81** (30 Go + 51 Python) | `go test ./...` + `pytest` |
| Regras Sigma disponíveis | > 10 | **25** prontas (7 ativas) | Contagem em `automation-python/detection/rules/` |
| Playbooks operacionais | 2 | **2** | Bloqueio iptables + approval gate |
| Documentação criada | 100% | ~90% | AGENT.md, CHANGELOG, README, CONSTITUTION, CONTRACTS, DOD |
| Serviços no servidor | 6/6 ativos | **6/6** | core-api, agent, vector, detection, playbook, loki |

---

## KPIs Técnicos (Sistema em Runtime)

| KPI | Meta | Atual/Medição |
|---|---|---|
| Latência agente → Core API | < 2s | Pipeline end-to-end funcional (testado) |
| Taxa de perda de eventos | < 0.1% | Buffer com retry no agente |
| RAM do agente | < 50MB | Servidor: ~85MB (agent + vector + detection + playbook) |
| RAM do Loki | < 500MB | **~200MB** (vs 1.5GB do OpenSearch) |
| RAM livre no servidor | > 1GB | **2.0GB** (era 151MB com OpenSearch) |
| Compact mode API | Funcional | `GET /api/v1/alerts?compact=true` ✅ |
| Rate limit API | 30 req/s/IP | Implementado via token bucket stdlib |
| UFW Firewall | Ativo | SSH+API liberados, demais serviços localhost |
| Healthcheck OK | 100% | `/api/v1/health` e `/api/v1/health/ready` ✅ |

---

## KPIs de Detecção (Futuro)

| KPI | Meta | Medição |
|---|---|---|
| Tempo médio para detecção (MTTD) | < 5 min | Timestamp do log → timestamp do alerta |
| Taxa de falsos positivos | < 10% | Alertas gerados vs. confirmados |
| Precisão das regras | > 90% | Alertas verdadeiros / total |
| Cobertura MITRE ATT&CK | > 50 técnicas | Técnicas mapeadas em regras |
