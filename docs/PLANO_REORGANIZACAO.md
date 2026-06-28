# PLANO DE REORGANIZAÇÃO — SOC V2.0

> Documento oficial do Arquiteto. Substitui roadmaps concorrentes e define a nova estrutura.

## 1. DIAGNÓSTICO — O QUE ESTÁ QUEBRADO

### 1.1 Conflito Estrutural Grave
Existem **DOIS roadmaps ativos** que se contradizem:

| Roadmap | Visão | Status |
|---------|-------|--------|
| `PHASE_1_PLAN.md` | MVP simples: só pipeline de dados | Diz "NÃO construa API, App ou Playbooks" |
| `docs/MASTER_PLAN.md` | SOC enterprise: Suricata, Velociraptor, TheHive, Shuffle | Diz "substitui qualquer plano anterior" |

**Problema:** Ambos estão no repositório. Nenhum foi removido. O código já construiu API, playbooks e detecção — o que PHASE_1_PLAN proibia. O HUD mostra 100% em tudo, mas a realidade é diferente.

### 1.2 Disfunções de Equipe

| Sintoma | Causa Raiz |
|---------|-----------|
| Agentes não se comunicam | Cada AGENT.md define escopo, mas não define CANAIS de comunicação |
| Sem cadência de entregas | Não há sprint, milestone tracking, ou revisões periódicas |
| Sem QA gate | DOD.md existe, mas ninguém está validando antes de "entregar" |
| Sem priorização unificada | Dois roadmaps concorrentes dividem atenção |
| Sem cerimônia de handoff | Squads não sabem quando começar ou o que esperar do squad anterior |

### 1.3 Problemas Técnicos Críticos

| # | Problema | Severidade | Localização |
|---|----------|------------|-------------|
| 1 | Senha sudo hardcoded (`echo 986532`) | **CRÍTICO** | `scripts/deploy.ps1:337,344-346` |
| 2 | API Key default (`soc-v2-default-key`) | **CRÍTICO** | `core-api-go/auth.go:14`, `opencode.jsonc` |
| 3 | Dockerfiles não copiam subdiretórios | **BLOQUEANTE** | `agent-go/Dockerfile`, `core-api-go/Dockerfile` |
| 4 | App Flutter: 0% iniciado | **ALTO** | `app-flutter/` |
| 5 | Nenhum teste em todo o projeto | **ALTO** | Todo o código |
| 6 | Sem CHANGELOG, sem README raiz | **MÉDIO** | Raiz do projeto |
| 7 | 43 arquivos binários lixando core-api-go | **MÉDIO** | `core-api-go/b64chunk_*`, `chunk_*` |
| 8 | Container roda como root | **MÉDIO** | `agent-go/Dockerfile`, `core-api-go/Dockerfile` |

### 1.4 Oportunidades Identificadas (Pesquisa)

**MCP Tools que agregam valor:**

| Ferramenta | Para quê | Como integrar |
|-----------|----------|---------------|
| **Security-Detections-MCP** (MHaggis) | 8.200+ regras Sigma, Splunk, Elastic, KQL | Hosted API + search tools. Fonte de regras para nosso detection engine |
| **Elastic-Security-MCP** (mdfranz) | Busca ECS em OpenSearch com cache Redis | Nosso OpenSearch já está configurado. Usar em vez de raw DSL |
| **Sentinel-MCP** (zach-abraham) | Anomaly detection, MITRE mapping, correlation | Substitui/corrobora nosso correlator Python |
| **Google SecOps MCP** | Threat intelligence, SOAR | Fonte de CTI enriquecida |
| **MCP-Security-Ops-Suit** (Parthasarathi) | 20+ tools integradas, playbooks prebuilt | Referência de arquitetura multi-MCP |

**RAG para SOC:**

| Abordagem | Aplicação no Projeto |
|-----------|---------------------|
| Hybrid retrieval (FAISS + BM25) | Knowledge base de regras, playbooks, runbooks |
| Metadata tagging (security_level, doc_type) | Documentação do projeto com controle de acesso |
| RAGAS framework | Avaliação de qualidade das respostas do sistema |
| Source enrichment before embedding | Melhorar precisão da busca semântica nas regras |

**Melhores Práticas 2026 (CISA, NIST, OWASP, Five Eyes):**

| Prática | Como Aplicar |
|---------|-------------|
| Least-agency: cada agente com identidade criptográfica curta | Substituir API key fixa por JWT com expiração |
| Human-in-the-loop para ações destrutivas | Playbooks de bloqueio exigirem approval gate |
| Continuous monitoring de tool calls, reasoning, privilege changes | Log estruturado de todas as ações dos agentes |
| Progressive deployment: começar com escopo limitado | Fases com critérios de promoção explícitos |
| Agent inventory + SBOM | Registrar todos os agentes e suas permissões |

---

## 2. NOVA ESTRUTURA ORGANIZACIONAL

### 2.1 Roadmap Unificado

**FASE ÚNICA ATUAL: "MVP Funcional"** — Manter o que já funciona e entregar o que falta.

Não existem mais dois roadmaps. O MASTER_PLAN.md é o plano de longo prazo; a implementação imediata segue UM plano:

### 2.2 Squads e Canais de Comunicação

```
                    ┌─────────────────────────────┐
                    │      ARQUITETO              │
                    │  Decisões de schema/escopo  │
                    │  Revisões semanais (Ter 10h)│
                    ├─────────────────────────────┤
                    │   REUNIÃO GERAL (Sex 14h)   │
                    │   Status, blockers, próximo │
                    └─────────────────────────────┘
                              │
         ┌────────────────────┼────────────────────┐
         ▼                    ▼                    ▼
   Squad 1               Squad 2               Squad 3
   Infra & Pipeline      Core Engine           Detecção
   [DevOps]              [Backend Go]           [Python Lead]
   Infra E               Core API              SOC Esp
         │                    │                    │
         └────────────────────┼────────────────────┘
                              ▼
                         Squad 4
                         App & Interface
                         [Flutter Lead]
```

### 2.3 Canais Obrigatórios

| Canal | Frequência | Participantes | Formato |
|-------|-----------|---------------|---------|
| **Daily (Standup)** | Diária, 5 min | Squad próprio | 3 perguntas: o que fez, o que vai fazer, blockers |
| **Revisão Semanal** | Terça 10h | Todos os squads + QA + Security | Demo de entregas, revisão de schemas, ADRs |
| **Planejamento** | Primeira segunda do mês | Arquiteto + Líderes | Definir sprints, alocar tarefas |
| **Handoff** | Sob demanda (fim de fase) | Squad saindo + Squad entrando + QA | Validar DOD, transferir docs |

### 2.4 Ferramenta de Gestão

Adotar o próprio `Acompanhamento/` (Obsidian vault) como fonte única da verdade:
- `HUD.md` → Atualizado SEMPRE que uma tarefa é concluída
- `LogDiario.md` → Cada agente registra o que fez no dia
- `Decisoes.md` → ADRs registrados em até 24h da decisão
- `Riscos.md` → Revisado semanalmente

---

## 3. PROCESSO DE TRABALHO

### 3.1 Ciclo de Vida de Uma Tarefa

```
1. [Planejamento] Tarefa entra no backlog (priorizada pelo Arquiteto)
2. [Design] Se impacta schema → ADR antes de codar
3. [Implementação] Squad desenvolve seguindo DOD.md
4. [QA Gate] QA valida: testes, lint, segurança, documentação
5. [Security Review] Security valida: sem credenciais expostas, hardening
6. [Arquiteto] Aprova handoff ou merge
7. [Documentação] Docs atualiza CHANGELOG, README, AGENT.md
```

### 3.2 Regras de Ouro

| Regra | Descrição |
|-------|-----------|
| **1** | NUNCA pule o QA Gate. Sem validação = sem merge. |
| **2** | Toda credencial em `.env`. Se achar hardcoded, pare e refatore. |
| **3** | Toda reunião registrada em Ata. Sem ata = não aconteceu. |
| **4** | Decisão de segurança? IF/ELSE. IA só para sumarizar. |
| **5** | Roadmap é UM. O Arquiteto resolve conflitos de prioridade. |

---

## 4. PLANO DE AÇÃO IMEDIATO (30 DIAS)

### Semana 1 — Correções Críticas

| Tarefa | Dono | Critério de Sucesso |
|--------|------|-------------------|
| Remover senha hardcoded de `deploy.ps1` | DevOps | `grep -r "986532"` retorna vazio |
| Substituir API key fixa por env var (`SOC_API_KEY`) | Backend Go | `auth.go` lê de env var sem fallback inseguro |
| Limpar binários lixo de `core-api-go/` | Backend Go | Só fontes + go.mod |
| Adicionar `.env.example` na raiz | Docs | Template de todas as env vars |
| Remover Dockerfiles e docker-compose.yml | DevOps | Projeto é bare-metal, sem Docker |
| Revisar DOD.md (remover checklist Docker) | Arquiteto | DOD reflete stack real |

### Semana 2 — Qualidade & Testes

| Tarefa | Dono | Critério de Sucesso |
|--------|------|-------------------|
| `go test ./...` no agent-go | Backend Go | Min 1 teste por pacote |
| `go test ./...` no core-api-go | Core API | Testes de handler + store |
| `pytest` no automation-python | Python Lead | Testes do engine + rules loader |
| Configurar `golangci-lint` + `ruff` | DevOps | CI local executando linters |
| Criar `CHANGELOG.md` na raiz | Docs | Histórico de versões |

### Semana 3 — Pipeline & Integração

| Tarefa | Dono | Critério de Sucesso |
|--------|------|-------------------|
| Conectar detection engine ao OpenSearch | Python Lead | Lê eventos de OpenSearch, não de arquivo |
| Supervisor healthcheck rodando | Core API | Endpoint `GET /api/v1/health` mostra status de todos os serviços |
| Service files systemd para todos os módulos | DevOps | `systemctl status soc-*` mostra todos ativos |
| Pipeline end-to-end validado | QA | Log de teste: Agent → Vector → OpenSearch → Detecção → Alerta |

### Semana 4 — App Flutter MVP

| Tarefa | Dono | Critério de Sucesso |
|--------|------|-------------------|
| `flutter create app-flutter` | Flutter Lead | Projeto compila |
| Tela de login → dashboard → alertas | Flutter Lead | Lista alerts da Core API |
| Tela de detalhes do alerta | Flutter Lead | Mostra todos os campos do schema CONTRACTS.md |
| Autenticação JWT | Flutter Lead | Login com token da Core API |

---

## 5. MCP TOOLS A INTEGRAR (PÓS-MVP)

Após o MVP funcional (semana 4), integrar:

| Prioridade | MCP Tool | Esforço | Benefício |
|-----------|----------|---------|-----------|
| P1 | `security-detections-mcp` | Baixo (API hosted) | 8.200+ regras Sigma prontas |
| P1 | `elastic-security-mcp` | Médio (Go binary) | Busca ECS nativa em OpenSearch |
| P2 | `sentinel-mcp` | Médio (Python) | Anomaly detection + MITRE mapping |
| P2 | Vector + RAG pipeline | Alto | Knowledge base de threat intelligence |
| P3 | `mcp-boss` ou `google-secops-mcp` | Alto | Threat intel enterprise |

---

## 6. MÉTRICAS DE SUCESSO (KPIs)

| KPI | Meta | Como Medir |
|-----|------|-----------|
| Alertas gerados/dia | > 10/dia (ambiente teste) | `GET /api/v1/alerts?status=new` |
| Tempo detecção → alerta | < 10 segundos | Timestamp diff no log |
| Cobertura de testes | > 60% linhas | `go test -cover`, `pytest --cov` |
| Regras Sigma ativas | > 10 regras | Contagem em `automation-python/detection/rules/` |
| App Flutter compilando | APK gerado | `flutter build apk` |
| CHANGELOG atualizado | Toda semana | `git log --oneline` reflete changelog |

---

## 7. REMOÇÃO DE ARQUIVOS LEGADOS

| Arquivo | Motivo | Quando Remover |
|---------|--------|---------------|
| `PHASE_1_PLAN.md` | Roadmap conflitante, substituído | IMEDIATO |
| `scripts/deploy.ps1` (com senha) | Senha hardcoded, refatorar antes | Semana 1 (após corrigir) |
| `setup_pipeline.py`, `start_infra.py`, `fix_sudo.py` | Scripts legados com senhas | Semana 1 |
| `fix_ip_v4.py`, `set_ip.py`, `set_ip_dbus.py`, `setup_network.py`, `verify_connection.py` | Substituídos por MCP SSH | Semana 2 |
| `core-api-go/b64chunk_*`, `chunk_*`, `bin.b64`, `soc-core-api-linux.bin` | Lixo binário | Semana 1 |
| `agent-go/agent.exe`, `agent-linux` | Binários no source | Semana 1 |
| `core-api-go/core-api-go.exe`, `core-api-linux`, `api.exe`, `soc-core-api.exe` | Binários no source | Semana 1 |

---

## 8. RESPONSABILIDADES ATUALIZADAS

### Arquiteto (EU)
- Unificar e manter o roadmap
- Resolver conflitos entre squads e prioridades
- Revisar ADRs semanalmente
- Garantir que comunicação está fluindo

### QA (NOVO: ativo desde já)
- Validar DOD em toda entrega
- Bloquear merge se critérios não cumpridos
- Manter métricas de qualidade no HUD

### Security (NOVO: ativo desde já)
- Auditar periodicamente credenciais e permissões
- Revisar regras Sigma para falsos positivos
- Validar hardening de containers e servidor

### Docs (NOVO: ativo desde já)
- Manter CHANGELOG.md na raiz
- Manter README.md na raiz
- Revisar AGENT.md de cada módulo após mudanças

---

*Este documento substitui PHASE_1_PLAN.md como guia de execução imediata. O MASTER_PLAN.md permanece como visão de longo prazo. Conflitos entre os dois são resolvidos por este plano.*
