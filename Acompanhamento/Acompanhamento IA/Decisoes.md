---
tags: [soc-v2, acompanhamento, decisoes]
---

# 📝 Registro de Decisões (ADR)

> **Architecture Decision Records** — decisões importantes com contexto, opções consideradas e justificativa.

---

## ✅ ADR 001 — Stack Tecnológica

| Campo | Valor |
|---|---|
| **Data** | 2026-06 |
| **Status** | ✅ Aprovada |
| **Solicitante** | CTO |

**Decisão:** Adotar Go para agentes/API, Python para automação/detecção, Vector para pipeline, OpenSearch/Redis para dados, Flutter para app.

**Alternativas consideradas:**
- ❌ Python para tudo — rejeitado: desempenho do agente
- ❌ Node.js para API — rejeitado: tipagem fraca para sistema crítico
- ❌ Elasticsearch — rejeitado: OpenSearch é open-source sem licenciamento

**Consequências:**
- ✅ Cada tecnologia no seu nicho ideal
- ⚠️ Complexidade de integração entre Go e Python

---

## ✅ ADR 002 — ECS como Schema Único

| Campo | Valor |
|---|---|
| **Data** | 2026-06 |
| **Status** | ✅ Aprovada |
| **Solicitante** | Arquiteto |

**Decisão:** Todos os eventos no OpenSearch devem seguir o Elastic Common Schema.

**Alternativas:**
- ❌ Schema próprio — rejeitado: incompatível com ferramentas SOC
- ❌ Sem schema — rejeitado: impossível correlacionar

---

## ✅ ADR 003 — Determinismo em Segurança

| Campo | Valor |
|---|---|
| **Data** | 2026-06 |
| **Status** | ✅ Aprovada |
| **Solicitante** | Arquiteto |

**Decisão:** Nenhuma decisão de segurança pode ser tomada por IA. 100% IF/ELSE.

---

## ✅ ADR 004 — Agente → Vector → OpenSearch

| Campo | Valor |
|---|---|
| **Data** | 2026-06 |
| **Status** | ✅ Aprovada |
| **Solicitante** | Arquiteto |

**Decisão:** Agente nunca acessa OpenSearch diretamente. Sempre via Vector.

---

---
---

## ADR 005 — Escopo de Sistema de Arquivos (Boundary)

| Campo | Valor |
|---|---|
| **Data** | 2026-06-27 |
| **Status** | ✅ Aprovada |
| **Solicitante** | Arquiteto |

**Decisão:** Toda operação de leitura/escrita de arquivos deve ser restrita a `D:\BKP\SOC FINAL GLM52`. Nenhum arquivo fora deste diretório pode ser acessado. Chaves SSH e certificados devem ser gerados dentro de `.ssh/` no projeto.

**Contexto:** Múltiplas tentativas de acesso a `%USERPROFILE%` e diretórios de sistema violaram o escopo do projeto, causando retrabalho e risco de segurança.

**Alternativas consideradas:**
- ❌ Sem restrição — rejeitado: risco de vazar dados do sistema host

**Consequências:**
- ✅ Toda configuração está contida no projeto (portável)
- ⚠️ Chaves SSH precisam ser gerenciadas dentro do projeto

---

## ADR 006 — MCP SSH como Interface Única para Operações Remotas

| Campo | Valor |
|---|---|
| **Data** | 2026-06-27 |
| **Status** | ✅ Aprovada |
| **Solicitante** | DevOps |

**Decisão:** Toda operação no servidor Debian deve usar MCP SSH (`mcp-server-ssh`) via opencode.jsonc. Scripts Python com paramiko são proibidos para operações diretas.

**Contexto:** O uso de scripts Python com senha hardcoded (setup_pipeline.py, start_infra.py) expôs credenciais e não tinha gerenciamento de sessão.

**Alternativas:**
- ❌ Paramiko via scripts Python — rejeitado: senha hardcoded, sem sessão persistente
- ❌ Fabric/Ansible — rejeitado: dependências pesadas

**Consequências:**
- ✅ Sessões SSH gerenciadas pelo MCP (pool, auto-reconnect, timeout)
- ✅ Sem exposição de senhas após setup inicial de chave
- ⚠️ Dependência de Node.js/npx para operações remotas

---

## ADR 007 — codedev-mcp Rejeitado (Incompatível com Windows)

| Campo | Valor |
|---|---|
| **Data** | 2026-06-27 |
| **Status** | ❌ Rejeitado |
| **Solicitante** | Arquiteto |

**Decisão:** Não usar `codedev-mcp`. Removido do `opencode.jsonc`.

**Contexto:** `codedev-mcp` (29 ferramentas de análise de código) depende do comando Unix `find` no seu core, que não existe no Windows PowerShell. Recomendado sem validação prévia no ambiente-alvo, causando ferramentas quebradas.

**Lições aprendidas:** Toda recomendação de ferramenta/MCP deve ser validada no ambiente-alvo antes de configurar. Adicionado ao DOD.md.

**Alternativas consideradas:**
- ❌ `codedev-mcp` — rejeitado: incompatível com Windows
- ✅ opencode built-in (grep, glob, read) — cobre 90% das necessidades sem dependência externa

**Consequências:**
- ✅ Sem dependência externa quebrada
- ✅ Redução de complexidade no `opencode.jsonc`
- ⚠️ Perdemos análise de dead code e AST parsing automatizada

---

## ✅ ADR 008 — OpenSearch → Loki (Migração por Restrição de RAM)

| Campo | Valor |
|---|---|
| **Data** | 2026-06-27 |
| **Status** | ✅ Aprovada |
| **Solicitante** | Arquiteto |

**Decisão:** Substituir OpenSearch por Loki como armazenamento de logs. OpenSearch parado/desabilitado no servidor.

**Contexto:** VM Debian tem apenas 3GB RAM (orçamento previa 8GB). OpenSearch consumia 1.5GB, deixando apenas 151MB livres — risco iminente de OOM kill. Loki consome ~200MB, liberando 2.0GB.

**Alternativas consideradas:**
- ❌ OpenSearch com heap reduzido (512MB) — rejeitado: instável, perde performance de busca
- ❌ ClickHouse — rejeitado: complexidade de setup, sem suporte Vector nativo
- ❌ VictoriaLogs — rejeitado: menos maduro que Loki
- ✅ Loki — aceito: ~200MB RAM, sink Vector nativo (`loki` type), query language (LogQL), integração nativa Grafana

**Consequências:**
- ✅ RAM livre subiu de 151MB → 2.0GB (13x)
- ✅ Pipeline migrado sem quebrar contratos (CompactAlert para queries)
- ✅ 6/6 serviços ativos (OpenSearch parado)
- ⚠️ Perda de busca full-text estilo Elasticsearch (LogQL é menos flexível)
- ⚠️ Grafana pendente de instalação (necessário para visualização)
- ⚠️ Schema ECS perdido como padrão (Loki é schemaless)

---

## ✅ ADR 009 — CLI Printing Press Patterns Adotados

| Campo | Valor |
|---|---|
| **Data** | 2026-06-27 |
| **Status** | ✅ Aprovada |
| **Solicitante** | Backend Go |

**Decisão:** Adotar padrões do repositório `mvanhorn/cli-printing-press` (3.7k stars): flags `--compact`, typed exit codes, auto-JSON when piped.

**Contexto:** agent-go e core-api-go precisavam de formato de saída consistente e amigável para scripts. CLI Printing Press fornece patterns Go natives sem dependências externas.

**Alternativas consideradas:**
- ❌ Vendorizar cli-printing-press como dependência — rejeitado: prefere stdlib (CONSTITUTION Art. 4)
- ✅ Implementar patterns manualmente em Go stdlib — aceito: logutil pkg no agent-go, CompactAlert no core-api-go

**Consequências:**
- ✅ agent-go: JSON logging (`--json`), modo compacto (`--compact`), exit codes tipados (0/1)
- ✅ core-api-go: `CompactAlert` struct + `?compact=true` endpoint
- ✅ Zero dependências externas adicionadas

---

## ✅ ADR 010 — Prompt Caching Global via llm_client

| Campo | Valor |
|-------|-------|
| **Data** | 2026-06-28 |
| **Status** | ✅ Aprovada |
| **Solicitante** | Arquiteto |

**Decisão:** Toda chamada LLM no projeto DEVE usar o módulo centralizado `automation-python/llm_client/` com a **API oficial do DeepSeek**. System prompts fixos por tipo de tarefa maximizam cache hit (50-100x mais barato que cache miss). Uso registrado em `data/llm_usage.jsonl`.

**Alternativas consideradas:**
- ❌ Chamadas LLM diretas sem cache — rejeitado: desperdício de tokens
- ✅ DeepSeek API — provider único, cache nativo por prefixo

**Consequências:**
- ✅ Cache hit pode reduzir custo de ~$0.14/M → ~$0.003/M tokens
- ✅ Todas as chamadas registradas para auditoria de custo
- ⚠️ Dependência do módulo `openai` Python (única dependência nova)

---

## 📋 Template para Nova Decisão

```markdown
## ADR [NÚMERO] — [TÍTULO]

| Campo | Valor |
|---|---|
| **Data** | YYYY-MM-DD |
| **Status** | ⏳ Proposta / ✅ Aprovada / ❌ Rejeitada |
| **Solicitante** | [Agente] |

**Decisão:** [Descrição clara]

**Contexto:** [Por que essa decisão foi necessária?]

**Alternativas consideradas:**
- ❌ [Opção A] — [motivo da rejeição]

**Consequências:**
- ✅ [Ponto positivo]
- ⚠️ [Ponto negativo]
```
