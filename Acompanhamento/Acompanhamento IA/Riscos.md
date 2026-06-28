---
tags: [soc-v2, acompanhamento, riscos]
atualizado: 2026-06-27 21:30
---

# ⚠️ Matriz de Riscos — SOC V2.0

> Registro de riscos identificados, com probabilidade, impacto e plano de mitigação.

---

## Legenda

| Probabilidade | Impacto |
|---|---|
| 🟢 Baixa | 🟢 Baixo |
| 🟡 Média | 🟡 Médio |
| 🔴 Alta | 🔴 Alto |

---

## 📋 Riscos Ativos

| # | Risco | Prob. | Impacto | Severidade | Mitigação | Dono | Status |
|---|---|---|---|---|---|---|---|---|
| R01 | Vector pode ser ponto único de falha | 🟡 Média | 🔴 Alto | 🟠 **Alta** | Buffer no agente + retry; monitorar healthcheck | DevOps | 🟢 Gerenciável |
| R02 | Windows Event Log parsing incompleto | 🟡 Média | 🟡 Médio | 🟡 **Média** | Implementação atual é placeholder; precisa ETW | Backend Go | ⏳ Em análise |
| R03 | Regras Sigma com falso positivo excessivo | 🔴 Alta | 🟡 Médio | 🟠 **Alta** | Ciclo de vida em 3 níveis (Lab → Obs → Ativo) | QA + SOC | 🟢 Mitigado |
| R04 | ~~Dependência de OpenSearch~~ | 🟢 Baixa | 🟢 Baixo | 🟢 **Resolvido** | **Migrado para Loki** — consumo 200MB vs 1.5GB | DevOps | ✅ Resolvido |
| R05 | Falta de testes automatizados | 🟢 Baixa | 🟡 Médio | 🟢 **Baixa** | 81 testes passando (30 Go + 51 Python) | QA | ✅ Gerenciável |
| R06 | Schema de alerta incompleto na API | 🟢 Baixa | 🟡 Médio | 🟢 **Baixa** | Compact mode implementado (`?compact=true`) | Backend Go | ✅ Resolvido |
| R07 | App Flutter sem desenvolvedor | 🔴 Alta | 🟡 Médio | 🟠 **Alta** | **DORMANT** — código preservado, fora do processo ativo | PO | 🟡 Monitorado |
| R08 | Credenciais hardcoded em scripts | 🟢 Baixa | 🔴 Alto | 🟡 **Média** | Scripts com senha removidos; auth via env var `SOC_API_KEY` | DevOps | ✅ Resolvido |
| R09 | Perda de eventos se buffer encher | 🟢 Baixa | 🔴 Alto | 🟡 **Média** | Buffer com rotação; alerta quando > 90% | Backend Go | ⏳ Em análise |
| R10 | Acesso a arquivos fora do escopo do projeto | 🟢 Baixa | 🟡 Médio | 🟢 **Baixa** | DIRETRIZES.md + revisão cruzada entre agentes | Arquiteto | 🟢 Gerenciável |
| R11 | Perda de acesso SSH por alteração de rede remota | 🔴 Alta | 🔴 Alto | 🔴 **Crítica** | Protocolo em DIRETRIZES.md; proibido nmcli con down sem fallback | Arquiteto | 🟡 Monitorado |
| R12 | MCP SSH timeout para downloads grandes (>50MB) | 🔴 Alta | 🟡 Médio | 🟠 **Alta** | Usar PuTTY diretamente para downloads grandes | DevOps | ⏳ Em análise |
| R13 | RAM insuficiente (3GB) para VM Debian | 🔴 Alta | 🔴 Alto | 🔴 **Crítica** | OpenSearch removido (2.0GB livre agora); orçamento previa 8GB | Arquiteto | 🟢 Gerenciável |

---

## 🔮 Riscos Futuros (Pós-MVP)

| # | Risco | Prob. | Impacto |
|---|---|---|---|
| R10 | Integração Velociraptor complexa | 🟡 Média | 🟡 Médio |
| R11 | MikroTik API pode ter rate limit | 🟢 Baixa | 🟡 Médio |
| R12 | Expansão de armazenamento OpenSearch | 🟡 Média | 🟡 Médio |

---

## ✅ Riscos Resolvidos

| # | Risco | Resolução | Data |
|---|---|---|---|
| — | Nenhum | — | — |
