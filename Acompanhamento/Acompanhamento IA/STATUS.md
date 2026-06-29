---
tags: [soc-v2, acompanhamento, status]
atualizado: 2026-06-28 (pos-PonyTail audit + CI/Grafana)
---

# STATUS — SOC V2.0

## Progresso

| Modulo | Status |
|--------|--------|
| Infra (Debian bare-metal) | 100% |
| Pipeline (Vector → Loki) | 100% |
| Core API (REST + JSON) | 100% |
| Agent Linux | 100% |
| Agent Windows | 100% |
| Detection Engine (Loki) | 100% |
| Correlacao | 100% |
| Playbooks (approval gate) | 100% |
| UFW Firewall | 100% |
| Testes automatizados | 134 (30 Go + 86 Py + 18 llm) |
| CI/CD | Workflow criado (.github/workflows/ci.yml) |
| Grafana | Dashboard criada (infra/grafana/soc-dashboard.json) |
| App Mobile | DORMANT (70%) |

## Servicos (servidor)

| Servico | Porta | Status |
|---------|-------|--------|
| soc-core-api | 8090 | ✅ |
| vector | 8080 | ✅ |
| soc-detection | — | ✅ |
| soc-playbook | — | ✅ |
| loki | 3100 | ✅ |

RAM livre: **2.3GB** (era 151MB com OpenSearch)

## Indicadores

| KPI | Meta | Atual |
|-----|------|-------|
| Alertas/dia | > 10 | Pipeline funcional |
| Testes Go | 30/30 | 30 |
| Testes Python | 86/86 | 86 |
| Regras Sigma ativas | > 10 | 40 prontas (7 ativas) |
| RAM Loki | < 500MB | ~200MB |
| Rate limit API | 30 req/s/IP | implementado |

## Riscos Ativos (top 3)

| Risco | Prob | Impacto | Status |
|------|------|---------|--------|
| Perda de acesso SSH por alteracao de rede | Alta | Alto | Monitorado |
| RAM insuficiente (3GB VM) | Alta | Alto | Gerenviavel (2GB livre) |
| App Flutter sem dev | Alta | Medio | DORMANT |

## Gastos

| Item | Custo |
|------|-------|
| Servidor Debian 13 VM | ~R$ 100/mes |
| Dominio/DNS | ~R$ 50/ano |
| Certificado TLS | Gratuito (Let's Encrypt) |
