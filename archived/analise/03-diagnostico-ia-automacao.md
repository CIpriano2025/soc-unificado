# Diagnóstico de IA e Automação

> **Papéis envolvidos:** Especialista em IA Local, Especialista em LLMs, Especialista em Sistemas Multiagentes, Especialista em MCP

---

## 1. Filosofia Atual

O projeto adota uma posição clara: **IA NUNCA para decisões de segurança**.

```
Art. 1 da CONSTITUTION:
1.1. NUNCA use IA/LLM para tomar decisões de segurança.
1.2. 100% determinístico: IF/ELSE, regex, comparação de valores.
1.3. IA pode APENAS: sumarizar alertas, auxiliar criação de regras (com validação humana), documentação.
```

**Avaliação do Conselho:** Correta e alinhada com CISA 2026, OWASP e NIST.

---

## 2. Papéis dos Agentes IA (OpenCode)

| Agente | Escopo | Ferramentas |
|--------|--------|-------------|
| Agente Go (agent-go) | Coleta de logs, buffer, envio | `AGENT.md` específico |
| Core API (core-api-go) | API REST, persistência, auth | `AGENT.md` específico |
| Python (automation) | Detecção, correlação, playbooks | `AGENT.md` específico |
| DevOps (infra) | Deploy, config, manutenção | Skill `debian-ops` |
| Flutter (app) | Mobile app | Skill `flutter-build` |

### Pontos Fortes
- Cada agente tem escopo bem definido (`AGENT.md` por módulo).
- Skills MCP com Safety Rules, Proibições e Approval Gate.
- `scripts/skill-auditor.py` — scanner de segurança para skills MCP (0 dependências).

### Pontos Fracos
- **Comunicação entre agentes não automatizada** — dependem do Arquiteto (humano) para coordenação.
- **Sem orquestrador multiagente** — cada agente executa tarefas isoladas.
- **Sem memória compartilhada** — o Acompanhamento/ (Obsidian) é o único "banco de dados" compartilhado.

---

## 3. Oportunidades de IA (Dentro dos Limites)

### 3.1 Sumarização de Alertas (Permitido)
- IA pode gerar resumo legível para analista humano.
- Ex: "10 alertas de SSH brute force do IP 10.0.0.5 nas últimas 2h. Padrão: tentativas a cada 30s com usuários diferentes."

**Implementação:** `POST /api/v1/alerts/summarize` → LLM local (Ollama) → resposta em linguagem natural.

### 3.2 Auxílio à Criação de Regras (Permitido)
- IA pode gerar rascunhos de regras Sigma a partir de descrição em linguagem natural.
- Humano valida antes de deploy (Art. 1.3).

### 3.3 Geração de Documentação (Permitido)
- IA responsável por manter CHANGELOG, README, AGENT.md.
- Já é o caso atual — o Arquiteto IA gerencia docs.

### 3.4 Correlação Aprimorada (NÃO Permitido)
- IA para correlação de alertas seria mais eficaz que janela temporal fixa.
- **Porém:** Art. 1 proíbe. Manter determinístico.

---

## 4. Stack de IA Atual

| Componente | Uso |
|-----------|-----|
| OpenAI/Claude | Não usado |
| Ollama | Não instalado |
| Modelo local | Nenhum |
| MCP tools | 3 skills (debian-ops, sigma-rules, flutter-build) |

**Nota:** IA é usada apenas para desenvolvimento do projeto (via OpenCode/agentes), não para operação do SOC.

---

## 5. Recomendações de Automação

### 5.1 CI/CD (Prioridade Máxima)
- **Falta:** Pipeline automatizado de build → test → deploy.
- **Solução:** GitHub Actions ou GitLab CI.
  - `go build ./... && go vet ./... && go test ./...` em agent-go e core-api-go
  - `ruff check . && pytest` em automation-python
  - `python scripts/skill-auditor.py .opencode/skills/`
  - `python scripts/audit-report.py`
  - SCP + systemd reload no servidor Debian

### 5.2 Orquestrador Multiagente
- **Falta:** Coordenação automatizada entre squads.
- **Solução (simples):** Script Python que lê `LogDiario.md`, verifica tarefas pendentes, e aloca para o agente correto.
- **Solução (complexa):** OpenCode com agentes especializados com MCP tools compartilhadas.

### 5.3 Auto-Remediation Playbooks
- **Falta:** Playbooks para outros cenários além de blocking IP.
- **Sugestões:**
  - Isolar host da rede (via ARP poisoning ou switch VLAN)
  - Matar processo malicioso (via SSH `kill -9`)
  - Coletar dump de memória para forense

---

## 6. Riscos de Automação

| Risco | Probabilidade | Impacto | Mitigação |
|-------|--------------|---------|-----------|
| Agente faz ação destrutiva sem aprovação | Baixa | **Crítico** | Approval gate + role-based access |
| Loop infinito de playbooks | Média | Alto | Máximo de N execuções por alerta |
| Agente acessa arquivos fora do boundary | Média | Alto | DIRETRIZES.md + monitoramento |
| Dependência excessiva de IA para docs | Baixa | Baixo | Docs revisados por humano |

---

## 7. MCP Ecosystem

### Skills Atuais (3)

| Skill | Qualidade | Safety |
|-------|-----------|--------|
| `debian-ops` | ✅ Completa | ✅ Approval gate + proibições |
| `sigma-rules` | ✅ Completa | ✅ Lab validation + approval |
| `flutter-build` | ✅ Completa | ✅ Sem hardcoded keys |

### Skills Recomendadas

| Skill | Prioridade | Benefício |
|-------|-----------|-----------|
| `os-monitor` | Alta | Monitorar OpenSearch health, disk, CPU |
| `playbook-manager` | Média | Gerenciar playbooks remote |
| `backup-restore` | Alta | Backup automatizado de configs + dados |
| `agent-deploy` | Alta | Deploy remoto de agentes em novos hosts |
