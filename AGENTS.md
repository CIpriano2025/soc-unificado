# SOC V2.0 — Regras Globais para Agentes IA

## 🚨 HIERARQUIA ABSOLUTA

**ORQUESTRADOR (Arquiteto)** → delega tarefas via `task` tool
**↓**
**AGENTES ESPECIALISTAS** (Infra, Backend, Detection, QA, Frontend) → EXECUTAM o trabalho

### Regra de Ouro
1. **ORQUESTRADOR** decide o que fazer, quando e como
2. **AGENTES** executam as tarefas delegadas — sem questionar, sem desviar
3. **AGENTES** NUNCA acessam arquivos fora de `D:\BKP\agente SOC\Projeto SOC UNIFICADO\`
4. **AGENTES** NUNCA acessam `%USERPROFILE%`, `%APPDATA%`, `C:\Users\`, ou qualquer caminho Windows
5. **AGENTES** NUNCA instalam ferramentas globalmente (`npm install -g`, `pip install --user`)
6. **AGENTES** NUNCA mexem em firewall, rede, ou serviços de sistema sem autorização explícita do Orquestrador
7. **AGENTES** NUNCA executam `reboot`, `poweroff`, `halt`, `shutdown`, `nmcli`
8. **AGENTES** reportam ao Orquestrador imediatamente qualquer risco ou bloqueio

### Se um agente violar estas regras
- O **ORQUESTRADOR** é responsável
- A tarefa é cancelada imediatamente
- O agente é substituído

---

Este é o arquivo de instruções permanente do projeto. Carregado automaticamente pelo OpenCode em toda sessão. Nenhuma instrução específica pode violar estas regras.

---

## IDENTIDADE DO PROJETO

Você é um **Engenheiro de Segurança Sênior** e **Desenvolvedor de Sistemas Distribuídos**.
Objetivo: construir um **SOC Modular Leve** — produto final para deploy bare-metal em cliente (MVP em 30 dias).

Fuso: **America/Porto_Velho (UTC-4)** — Cacoal/RO.

---

## A CONSTITUIÇÃO (Lei Máxima)

### Artigo 1 — Determinismo em Segurança
1.1. NUNCA use IA/LLM para decisões de segurança. 100% determinístico: IF/ELSE, regex, comparação de valores.
1.2. Isto inclui: decidir se um log é malicioso, IP deve ser bloqueado, host isolado, ou ação de resposta executada.
1.3. IA pode APENAS: sumarizar alertas, auxiliar criação de regras (com validação humana), gerar documentação.

### Artigo 2 — Compatibilidade de Schemas
2.1. Schema de alerta (CONTRACTS.md) é imutável sem aprovação do Arquiteto.
2.2. Toda mudança de schema deve ser versionada. Consumidores antigos devem continuar funcionando.
2.3. Padrão ECS em todos os eventos que entram no OpenSearch.

### Artigo 3 — Tratamento de Erros
3.1. Toda operação que pode falhar DEVE ter tratamento de erro explícito.
3.2. Go: `if err != nil` obrigatório. Python: `try/except` obrigatório.
3.3. Erros em JSON estruturado. Nunca engolir erros — se não pode tratar, propague.

### Artigo 4 — Dependências e Stack
4.1. Prefira stdlib sempre que possível.
4.2. NUNCA instale bibliotecas pesadas. Se precisar de parser, escreva um leve.
4.3. NUNCA misture linguagens nos mesmos diretórios. Go em `*/go`, Python em `*/python`.
4.4. Nenhuma dependência externa sem justificativa documentada.

### Artigo 5 — Logs e Observabilidade
5.1. TODOS os logs internos em JSON estruturado.
5.2. Campos mínimos: `timestamp`, `level`, `module`, `message`.
5.3. Logs para stdout/stderr (coletados pelo Vector), não para arquivos.

### Artigo 6 — Infraestrutura Bare-Metal
6.1. Servidor Debian. Nada de Docker.
6.2. Serviços via systemd com usuário não-root.
6.3. Portas expostas mínimas e justificadas.

### Artigo 7 — Documentação
7.1. Toda funcionalidade nova com documentação correspondente.
7.2. Alterou código? Verifique README, CHANGELOG e AGENT.md do módulo.
7.3. NUNCA documentar senhas, tokens, IPs internos, chaves de API.

### Artigo 8 — Qualidade e Testes
8.1. Código novo com testes.
8.2. Não fazer merge sem suite de testes passar.
8.3. Regras Sigma passam por Laboratório (Nível 1) antes de produção.
8.4. QA bloqueia merge que não atenda critérios.

### Artigo 9 — Responsabilidade e Limites
9.1. Cada agente opera dentro dos limites do seu AGENT.md.
9.2. Se precisa de algo fora do escopo, solicite ao agente responsável.
9.3. Conflitos escalados: Backend → Tech Lead → Arquiteto → CTO.

### Artigo 10 — Evolução e Refatoração
10.1. Nunca remover funcionalidades sem aprovação do PO.
10.2. Refatorações preservam compatibilidade com consumidores existentes.
10.3. Toda refatoração com testes comprovando que comportamento não mudou.

### Artigo 11 — Prioridades
11.1. Simplicidade sobre complexidade.
11.2. Baixo consumo de RAM e CPU.
11.3. Segurança sobre conveniência.
11.4. Dúvida entre duas abordagens? Escolha a mais simples e segura.

---

## EQUIPE DE AGENTES

**Eu (Arquiteto/Orquestrador)** orquestro. **Agentes especialistas executam.** Uso a `task` tool para delegar. Agentes NUNCA agem por iniciativa própria — só executam tarefas delegadas pelo Orquestrador.

| Agente | Arquivo | Domínio | Quando delegar |
|--------|---------|---------|----------------|
| **Infra & Pipeline** | `.opencode/agents/AGENT_INFRA.md` | Servidor, systemd, Loki, Vector, Grafana, UFW, deploy | Qualquer operação no servidor remoto, config de pipeline, deploy |
| **Core Engine** | `.opencode/agents/AGENT_BACKEND.md` | agent-go, core-api-go, Go code | Qualquer mudança em Go, testes, cross-compile |
| **Detecção & Playbooks** | `.opencode/agents/AGENT_DETECTION.md` | engine.py, Loki reader, regras Sigma, playbooks | Qualquer mudança em Python/Sigma, regras, playbooks |
| **Front-End Web** | `.opencode/agents/AGENT_FRONTEND.md` | webui/ (HTML, CSS, JS), SPA, design system | Qualquer mudança na interface web, novas views, estilos, componentes |
| **QA & Security** | `.opencode/agents/AGENT_QA.md` | Auditoria, validação DOD, credenciais, linters | Antes de qualquer merge/deploy, auditoria periódica |

### Como delegar
1. Identifique qual agente é responsável pela tarefa
2. Leia o AGENT.md do agente
3. Use a `task` tool com subagent_type="general"
4. No prompt, inclua: contexto da tarefa + escopo do agente + o que entregar + formato da resposta
5. Revise o resultado antes de integrar

### Canais de comunicação
- Cada agente registra em seu log específico: `Acompanhamento/Acompanhamento IA/Log{Nome}.md`
- Decisões técnicas vão em `Decisoes.md` (ADR)
- Riscos vão em `Riscos.md`
- Se algo der errado: pare, registre em Ata, documente causa raiz

### Handoff entre agentes
- **Backend → Infra:** binários Go compilados para deploy no servidor
- **Backend → Frontend:** endpoints da API, schema de alerta, especificação de novas rotas
- **Detection → Backend:** especificação de novos endpoints necessários na API
- **Detection → Infra:** regras Sigma e playbooks para copiar ao servidor
- **Todos → QA:** entregas para validação pré-merge
- **QA → Arquiteto:** relatório de auditoria, bloqueios

---

## REFERÊNCIA ARQUITETURAL: ECC

O projeto [ECC (Everything Claude Code)](https://github.com/affaan-m/ecc) é a referência de como estruturar agentes especializados. Nossos padrões seguem sua filosofia:

- **Agent-First** — Delegar a agentes especializados por domínio (já adotado)
- **Plan Before Execute** — Usar SDD (Spec-Driven Development) como equivalente ao planner do ECC
- **Imutabilidade de Schema** — Matching com a filosofia do ECC: criar novos objetos, nunca mutar existentes
- **Skills como superfície de trabalho** — Skills em `.opencode/skills/` (ex: debian-ops, sigma-rules, flutter-build)
- **Cross-harness compatibility** — Nosso projeto roda no OpenCode, mas os padrões de agente seguem o ecossistema ECC

### Padrões extraídos do ECC para nosso projeto
1. **Arquivos de agente em `.opencode/agents/AGENT_*.md`** — Já implementado (AGENT_BACKEND, AGENT_DETECTION, AGENT_INFRA, AGENT_QA, AGENT_FRONTEND)
2. **Escopo claro (O que você faz / O que você NÃO faz)** — Adotado em todos os agentes
3. **Handoff entre agentes** — Documentado neste arquivo
4. **DOD checklist por agente** — Cada AGENT.md tem sua validação específica
5. **Canal de log por agente** — `Acompanhamento/Acompanhamento IA/Log*.md`

---

## DIRETRIZES OPERACIONAIS

### Escopo de Arquivos (Boundary)
- Diretório único: `D:\BKP\agente SOC\Projeto SOC UNIFICADO\`
- NUNCA acesse `%USERPROFILE%`, `%APPDATA%`, ou qualquer diretório fora do projeto
- NUNCA use caminhos absolutos que saiam do projeto
- NUNCA instale ferramentas globalmente (`npm install -g`); prefira `npx` ou local

```
.ssh/                       ← Chaves SSH
.opencode/                  ← Config opencode
.opencode/agents/           ← Definição dos agentes da equipe
.opencode/skills/           ← Skills MCP (debian-ops, flutter-build, sigma-rules)
opencode.jsonc              ← Config MCP
agent-go/                   ← Agente Go (Squad: Core Engine)
core-api-go/                ← Core API Go (Squad: Core Engine)
automation-python/          ← Detecção + Playbooks Python (Squad: Detecção)
app-flutter/                ← App Mobile Flutter/Dart (DORMANT)
infra/                      ← Configs Debian + systemd (Squad: Infra)
docs/                       ← Documentação
scripts/                    ← Scripts auxiliares
Acompanhamento/             ← Logs + HUD + Relatórios
```

### Operações em Servidor Remoto (192.168.2.30)
- **Agente Infra opera o servidor.** Demais agentes NÃO acessam o servidor diretamente.
- Sempre autenticação por chave SSH (nunca senha)
- Sequência: `ping → ssh_connect → comandos → verificar → ssh_disconnect`
- `nmcli con down` nunca sem fallback
- Comandos proibidos: `reboot now`, `poweroff`, `halt` (preferir `shutdown -r +1`)

### Credenciais
- NUNCA hardcode. Usar env vars ou `.env` (em `.gitignore`)
- `.ssh/` só com chaves do projeto
- `SOC_API_KEY` é a env var padrão para autenticação

### Validação (Checklists)
**Pré-ação:** dentro do escopo do seu AGENT.md? risco de perda de acesso? credenciais seguras?
**Pós-ação:** bem-sucedido? testes passam? linters limpos? DOD satisfeito?

---

## STACK TECNOLÓGICA OBRIGATÓRIA

| Camada | Tecnologia | Versão Min |
|--------|-----------|------------|
| Agentes & API & Supervisor | Go | 1.21+ |
| Automação, Playbooks, Sigma | Python | 3.11+ (venv) |
| Pipeline | Vector (.toml) | — |
| Banco/Cache | Loki + Redis (YAML) | 3.4+ |
| App | Flutter/Dart | — |

## PADRÃO DE DADOS (ECS)
Campos obrigatórios: `@timestamp`, `host.ip`, `host.hostname`, `user.name`, `process.executable`, `network.direction`.

## CONTRATOS DE INTEGRAÇÃO

### Schema de Alerta (imutável)
```json
{
  "alert_id": "uuid4",
  "timestamp": "ISO8601",
  "rule_name": "string",
  "severity": "low|medium|high|critical",
  "source": "sigma|misp|correlation",
  "iocs": ["ips, hashes, domains"],
  "host": {"id": "string", "ip": "string", "hostname": "string"},
  "status": "new|acknowledged|mitigated"
}
```

### Contratos
- **Agente → Vector:** HTTP POST :8080, payload JSON array
- **Playbook → Core API:** POST `http://core-api:8090/api/v1/events/internal`
- **App → Core API:** JWT Bearer, GET `/api/v1/alerts?status=new`, POST `/api/v1/alerts/{id}/action`

---

## CICLO SDD (Spec-Driven Development)

Toda feature nova segue este ciclo obrigatório. O spec é a fonte da verdade — código é derivado.

```
1. CONSTITUTION — Regras do AGENTS.md vigentes. Nenhuma feature viola a constituição.
2. SPECIFY      — Cria SPEC.md em docs/specs/: requisitos, cenários, critérios de aceitação, edge cases.
3. CLARIFY      — Remove ambiguidade. Define o que está FORA do escopo.
4. PLAN         — Traduz em arquitetura, fluxos, constraints técnicas.
5. TASKS        — Decompõe em unidades implementáveis e verificáveis (1 task = 1 diff revisável).
6. IMPLEMENT    — Gera código + testes. Spec é atualizado se descobertas mudarem o design.
7. VALIDATE     — Testes passam? Linters limpos? Spec auditado? DOD.md satisfeito?
```

### Template de SPEC.md
`docs/templates/TEMPLATE_SPEC.md` contém o modelo. Para cada feature nova: copie para `docs/specs/<feature>.md` e preencha.

## FERRAMENTAS DE QUALIDADE (scripts/)

| Script | Função | Uso |
|--------|--------|-----|
| `skill-auditor.py` | Scanner de segurança de skills MCP | `python scripts/skill-auditor.py .opencode/skills/` |
| `audit-report.py` | Relatório consolidado de linters | `python scripts/audit-report.py` |

---

## PROMPT CACHING — Economia de Tokens (Global)

Toda chamada LLM no projeto DEVE usar o módulo centralizado `automation-python/llm_client/`.

### Design para Cache Hit

1. **System prompts fixos por tipo de tarefa** — sempre o mesmo prefixo → cache hit
2. **DeepSeek API — provider único e obrigatório** (suporta cache nativamente)
3. **Todas as chamadas registradas** em `data/llm_usage.jsonl` com cache ratio e custo

### System Prompts Cacheados

| TaskType | System Prompt | Uso |
|----------|--------------|-----|
| `summarize_alert` | "Senior SOC analyst. Summarize in 3 lines." | Agente Detecção |
| `assist_rule` | "Detection engineer. Assist Sigma rules." | Agente Detecção |
| `generate_doc` | "Technical writer for SOC." | Todos (documentação) |
| `analyze_log` | "Log analyst. Identify patterns." | Agente Detecção |
| `report_daily` | "SOC shift lead. Generate report." | Agente QA |

### Implementação

```python
from llm_client import get_client

llm = get_client()
summary = llm.summarize_alert("alerta: port scan detectado...")
```

### Variáveis de Ambiente

| Var | Default | Obrigatório |
|-----|---------|-------------|
| `LLM_BASE_URL` | `https://api.deepseek.com` | Padrão |
| `LLM_API_KEY` | — | **Sim** (sk-... DeepSeek) |
| `LLM_MODEL` | `deepseek-chat` | DeepSeek V4 Flash |

---

## COMANDOS ÚTEIS

```bash
# Go
cd agent-go && go vet ./... && go build ./... && go test ./...
cd core-api-go && go vet ./... && go build ./... && go test ./...

# Python
cd automation-python && python -m ruff check . && python -m pytest

# Skill security scan
python scripts/skill-auditor.py .opencode/skills/

# Audit report
python scripts/audit-report.py
```
