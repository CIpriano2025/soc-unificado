# TEAM STRUCTURE — SOC V2.0 (Execution-Focused)

Modelo de squads organizados por fase de execução. Cada squad tem dono claro, entregáveis definidos, e critérios de saída.

```
                    ┌─────────────────────────┐
                    │      ARQUITETO          │
                    │  Orquestrador do projeto │
                    │  Aprova schemas, fluxos  │
                    ├─────────────────────────┤
                    │   QA + SECURITY         │
                    │  Validam toda entrega   │
                    └─────────────────────────┘
                              │
         ┌────────────────────┼────────────────────┐
         ▼                    ▼                    ▼
   Squad 1              Squad 2              Squad 3
   Infra & Pipeline     Core Engine           Detection
   (Fase 0)             (Fase 1)              (Fase 2)
         │                    │                    │
         └────────────────────┼────────────────────┘
          ▼
    Squad 4
    Front-End Web
    (Fase 3)
```

---

## SQUAD 1 — Infraestrutura & Pipeline (Fase 0)

**Líder:** DevOps
**MCP Referência:** `debian` (MCP SSH configurado)

### Responsabilidades
- Servidor Debian 13: configurar IP estático, sudo, firewall, Docker
- Instalar e configurar OpenSearch + Redis + Vector
- Pipeline de dados: Vector com transform VRL → ECS → OpenSearch
- Dockerfiles para cada microsserviço
- Healthchecks e monitoramento básico

### Entregáveis
- Debian operacional com autenticação por chave SSH
- `docker-compose.yml` com Loki/Redis/Vector
- Pipeline ingerindo logs de teste
- Scripts de backup e restore

### Critério de Saída
- `curl -X GET "http://localhost:3100/ready"` retorna ready
- Pipeline Vector aceita log via HTTP e indexa no Loki
- Redis responde a `PING`

---

## SQUAD 2 — Core Engine (Fase 1)

**Líder:** Backend Go Lead
**MCP Referência:** `debian` + Vector pipeline

### Responsabilidades
- Agente Go: coletar logs do SO, formatar ECS, enviar ao Vector
- Core API Go: receber alertas, expor REST, gerenciar estado
- Schema ECS: garantir todos os campos obrigatórios
- Contratos: validar contra CONTRACTS.md

### Entregáveis
- `agent-go/`: binário funcional rodando no Debian
- `core-api-go/`: API REST com CRUD de alertas
- Logs de sistema sendo ingeridos no OpenSearch via agente

### Critério de Saída
- Agente enviando logs e visível no OpenSearch (`logs-*`)
- API respondendo em `:8080/api/v1/alerts`
- Testes unitários passando (`go test ./...`)

---

## SQUAD 3 — Detecção & Automação (Fase 2)

**Líder:** Python Lead
**MCP Referência:** `debian` + Core API

### Responsabilidades
- Motor de detecção: ler logs do OpenSearch, aplicar regras Sigma
- Gerar alertas ECS e enviar à Core API
- Playbooks de resposta automatizada (isolamento, block, notify)
- Regras de correlação entre eventos

### Entregáveis
- `automation-python/`: motor rodando, regras sendo avaliadas
- Alertas sendo gerados a partir de logs de teste
- Playbooks para top 3 cenários (malware, brute-force, data-exfil)

### Critério de Saída
- Regra Sigma de teste detecta log malicioso e gera alerta na API
- Playbook consegue executar ação de resposta (ex: bloquear IP via iptables)
- Testes Python passando

---

## SQUAD 4 — Front-End Web (Fase 3)

**Líder:** Web UI Lead
**MCP Referência:** Core API (REST), AGENT_FRONTEND.md

### Responsabilidades
- Interface web SPA (Single Page Application) em HTML/CSS/JS vanilla
- Dashboards: visão geral, lista de alertas, linha do tempo, hosts, regras, health
- Modal de detalhamento de alerta com IOCs, ações e timeline
- Filtros por severidade, status, IP
- Ações de resposta: acknowledge, approve_block, mitigate, dismiss
- Design system baseado em CSS custom properties (dark mode SOC)
- Badges de severidade e status, painéis, botões de ação
- Buildless — servido como assets estáticos embutidos na Core API
- Responsivo: desktop-first com suporte mobile mínimo (768px+)

### Entregáveis
- `core-api-go/webui/`: index.html + styles.css + app.js + pages/
- SPA funcional com todas as views
- Integração completa com Core API (Bearer auth)
- Documentação de padrões em `docs/webui-patterns.md`

### Critério de Saída
- Todas as views carregam sem erro no console
- CRUD de alertas via UI (listar, detalhar, filtrar, agir)
- Design system consistente em todas as páginas
- Navegação SPA sem recarregar página

---

## SUPORTE — QA + Security + Docs

### QA
- Valida DOD.md em cada entrega de squad
- Bloqueia merge se critérios não forem cumpridos
- Testes: unitários, integração, regressão
- Ferramentas: `go test`, `pytest`, `flutter test`

### Security
- Revisa regras Sigma (falso positivo, evasão)
- Hardening do Debian: firewall, fail2ban, AppArmor
- Auditoria de credenciais e permissões
- Valida DIRETRIZES.md

### Docs
- Mantém README, changelog, AGENT.md de cada módulo
- Diagramas atualizados
- Runbooks de operação

---

## MATRIZ DE RESPONSABILIDADES (RACI)

| Atividade | Squad 1 | Squad 2 | Squad 3 | Squad 4 | QA | Security | Docs |
|-----------|---------|---------|---------|---------|----|----------|------|
| Configurar servidor | R,A | C | C | - | - | C | I |
| Pipeline de dados | R,A | C | C | - | C | - | C |
| Agente Go (logs) | C | R,A | - | - | C | C | C |
| API Core | - | R,A | C | C | C | C | C |
| Motor detecção | C | C | R,A | - | C | R | C |
| Playbooks | - | C | R,A | - | C | R | C |
| Web UI (SPA) | - | C | - | R,A | C | C | C |
| App Flutter | - | C | - | - | C | C | C |
| Testes | R | R | R | R | A | - | - |
| Documentação | C | C | C | C | - | - | R,A |

**Legenda:** R=Responsável, A=Aprovador, C=Consultado, I=Informado

---

## FLUXO DE EXECUÇÃO ENTRE SQUADS

### Por Fase (Sequencial)
```
Fase 0 ──► Fase 1 ──► Fase 2 ──► Fase 3
  Squad 1    Squad 2    Squad 3    Squad 4
```

### Cerimônia de Handoff
1. Squad conclui entregáveis e valida DOD
2. QA executa bateria de testes
3. Security revisa hardening
4. Arquiteto aprova handoff
5. Squad seguinte assume (documentação transferida)

### Escalabilidade
- Squads podem rodar em paralelo se não houver dependência
- Ex: Squad 2 (Core Engine) pode começar com Docker local antes do Debian pronto
- Ex: Squad 4 (App) pode mockar API e começar antes da Fase 1

---

## INTEGRAÇÃO COM MCP SSH

### Ferramentas Disponíveis (após restart do opencode)
1. `ssh_connect(host: "192.168.2.30")` — conecta ao Debian (usa chave `.ssh/debian_key`)
2. `ssh_exec(connectionId, command, timeout?)` — executa comando
3. `sftp_write/read/ls/rm` — gerencia arquivos remotos
4. `ssh_system_info(connectionId)` — info rápida do servidor
5. `ssh_keygen(type: "ed25519")` — gera nova chave se necessário

### Runbook Básico
```python
# Pseudocódigo de uso do MCP SSH:
connection = ssh_connect(host="192.168.2.30")
result = ssh_exec(connection, "apt update && apt install -y docker.io")
print(result.stdout)
ssh_disconnect(connection)
```

### Cuidados
- Sempre usar `-y` em apt (non-interactive)
- Verificar conectividade antes de cada operação
- Documentar no Acompanhamento qualquer alteração na rede
