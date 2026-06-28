# MASTER PLAN — GuardianSOC V2.0

## 1. VISÃO GERAL

Substituir toda a camada caseira (detection engine Python, playbooks manuais, JSON persistence) por um **SOC real** baseado em ferramentas maduras de mercado, integradas por um **orquestrador central**.

### Stack Definitiva

| Camada | Ferramenta | Função |
|--------|-----------|--------|
| **SIEM** | OpenSearch + Dashboards (Kibana) | Armazenamento, busca, visualização |
| **IDS/IPS** | Suricata | Detecção e prevenção em rede |
| **EDR** | Velociraptor | Coleta forense, hunting, resposta em endpoints |
| **Malware Scan** | YARA + YARA rules | Scan de arquivos e memória |
| **SOAR** | Shuffle + TheHive | Orquestração, playbooks, case management |
| **Agente Legado** | GuardiãoSOC Agent (Go) | Coleta Windows Event Log (bridge temporário) |
| **Pipeline** | Vector + Logstash (opcional) | Normalização ECS e transporte |
| **Orquestrador Central** | Core API (Go) + RabbitMQ/NATS | Integração entre todas as ferramentas |

---

## 2. ARQUITETURA DEFINITIVA

```
┌─────────────────────────────────────────────────────────────┐
│                    DMZ / External                           │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                   │
│  │ Suricata │  │  Nginx   │  │  Firewall │                   │
│  │ (IDS/IPS)│  │ (reverse │  │  (pfSense)│                   │
│  └────┬─────┘  │  proxy)  │  └──────────┘                   │
│       │        └────┬─────┘                                  │
└───────┼─────────────┼────────────────────────────────────────┘
        │             │
┌───────┼─────────────┼────────────────────────────────────────┐
│       │     Internal Network (192.168.2.0/24)                │
│       │                                                     │
│  ┌────▼──────────────────────────┐                          │
│  │       OpenSearch Cluster      │                          │
│  │  (3 nós: master, data, dash)  │                          │
│  └──────────┬───────────────────┘                          │
│             │                                              │
│  ┌──────────▼───────────────────┐                          │
│  │     Shuffle SOAR             │                          │
│  │  + TheHive (Case Mgmt)       │◄──── Orquestrador        │
│  └──────────┬───────────────────┘       (Core API)         │
│             │                                              │
│  ┌──────────▼───────────────────┐                          │
│  │     Velociraptor Server      │                          │
│  │  (Gerencia clientes endpoint)│                          │
│  └──────────┬───────────────────┘                          │
│             │                                              │
│  ┌──────────▼───────────────────┐  ┌───────────────────┐   │
│  │  Vector Pipeline             │  │  GuardiãoSOC Agent│   │
│  │  (syslog → ECS → OpenSearch) │  │  (Windows legacy) │   │
│  └──────────────────────────────┘  └───────────────────┘   │
│                                                             │
│  Endpoints: Velociraptor Client, YARA scans, Wazuh Agent    │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. FASES DE IMPLEMENTAÇÃO

### FASE 0 — FUNDAÇÃO (Semanas 1-2) ← VOCÊ ESTÁ AQUI

**Objetivo:** Ter um piso mínimo funcionando enquanto constrói o resto.

- [x] Core API (Go) rodando com persistência JSON
- [x] Vector pipeline coletando logs
- [x] Detection engine (Python) — 7 regras funcionando
- [x] Web dashboard embutido
- [x] Playbooks com bloqueio iptables
- [ ] **Instalar OpenSearch + Dashboards** (substituir Kibana por Dashboards)
- [ ] **Migrar persistência de JSON para OpenSearch**
- [ ] **Remover detection engine Python** (substituir por Suricata + OpenSearch regras)

**Critério de saída:** OpenSearch recebendo eventos do pipeline. Dashboard do OpenSearch funcional.

---

### FASE 1 — DETECÇÃO DE REDE (Semanas 3-4)

**Responsável:** Especialista Suricata + YARA

**Tarefas:**
1. **Suricata IDS** no servidor Debian
   - Instalar suricata 7.x do OISF repo
   - Configurar `/etc/suricata/suricata.yaml`
   - `HOME_NET: [192.168.2.0/24, 10.0.0.0/8]`
   - Interface: `eth0` em modo IDS (passivo)
   - Output eve.json → Vector → OpenSearch
   - Regras: ET Open + custom rules
2. **YARA** para scan de arquivos
   - Instalar yara + yara-python
   - Rules: valhalla, thor, custom
   - Integrar com Velociraptor (coleta → scan)
3. **Pipeline Suricata→Vector→OpenSearch**
   - Vector lê `/var/log/suricata/eve.json`
   - Normaliza para ECS (campos: `source.ip`, `destination.port`, `rule.name`, etc.)
4. **Validação**
   - Testar com exploits simulados (metasploit)
   - Verificar alertas no OpenSearch Dashboards

**Milestones:**
- [ ] Suricata processando tráfego ao vivo
- [ ] Alertas Suricata no OpenSearch
- [ ] YARA scan via Velociraptor

---

### FASE 2 — EDR E FORENSE (Semanas 5-6)

**Responsável:** Especialista Velociraptor

**Tarefas:**
1. **Velociraptor Server** no Debian
   - `velociraptor config generate -i` (configuração interativa)
   - Frontend: porta 8000 (GUI) + 8089 (gRPC clientes)
   - Datastore: `/opt/velociraptor` (file based)
   - TLS auto-assinado ou Let's Encrypt
2. **Clientes Windows**
   - Gerar MSI com `velociraptor pack client --msi`
   - Instalar em máquinas Windows (WinRM + deploy script)
3. **Artifacts de coleta**
   - Event Logs (Security, System, Sysmon)
   - Prefetch, AmCache, ShimCache
   - Registry (RunMRU, Services, Autoruns)
   - Process list, network connections
   - YARA scan (coleta arquivos suspeitos → scan remoto)
4. **Hunts programados**
   - Diário: coleta de eventos, processos, conexões
   - Semanal: YARA scan completo
   - Sob demanda: coleta forense completa

**Milestones:**
- [ ] Velociraptor server rodando
- [ ] 1+ cliente Windows conectado
- [ ] Hunt de coleta entregando resultados no OpenSearch

---

### FASE 3 — SOAR E ORQUESTRAÇÃO (Semanas 7-8)

**Responsável:** Especialista Shuffle + TheHive + Arquiteto

**Tarefas:**
1. **TheHive** (Docker ou bare-metal)
   - Caso de uso: todo alerta critical vira um case
   - Campos: título, severidade, fonte, IOCs, status
   - Integração com OpenSearch (buscar enriquecimento)
2. **Shuffle SOAR**
   - Workflows:
     - **Alerta Critical → TheHive case + notificação**
     - **Alerta Critical → Playbook de bloqueio (iptables/WinRM)**
     - **Novo IOC → Atualizar regras Suricata/YARA**
     - **Hunt semanal → Relatório automático**
   - Triggers: Webhook da Core API, schedule, TheHive webhook
3. **Core API como Orquestrador Central**
   - Webhook receiver para Shuffle
   - Endpoint de healthcheck combinado (Suricata + Velociraptor + OpenSearch)
   - Registro de todos os eventos no OpenSearch (ECS)

**Milestones:**
- [ ] TheHive recebendo alertas críticos automaticamente
- [ ] Workflow Shuffle de bloqueio funcional
- [ ] Dashboards combinados (Suricata + Velociraptor + logs)

---

### FASE 4 — MATURIDADE (Semanas 9-12)

**Objetivo:** Relatórios executivos, refinamento, documentação.

**Tarefas:**
1. **Grafana** dashboards executivos
   - CEO: alertas ao longo do tempo, tempo médio de resposta
   - SOC: taxa de detecção, falsos positivos, top IOCs
   - Infra: latência pipeline, drop rate Suricata, disco Velociraptor
2. **Relatórios automáticos**
   - Semanal: PDF com estatísticas de segurança
   - Mensal: tendências, ataques bloqueados, recomendações
3. **Documentação**
   - Playbooks de resposta a incidentes
   - Runbook operacional
   - Manual de deploy do zero
4. **Treinamento**
   - Como usar Velociraptor (hunts, artifacts, VQL)
   - Como analisar alertas OpenSearch
   - Como criar workflows Shuffle

**Milestones:**
- [ ] Grafana rodando com dashboards executivos
- [ ] Relatórios automáticos sendo gerados
- [ ] Documentação completa

---

## 4. EQUIPE DE ESPECIALISTAS

| Perfil | Responsabilidade | Ferramentas |
|--------|-----------------|-------------|
| **Arquiteto** | Visão geral, integração, decisões de schema | Core API, contratos |
| **Engineer de Rede** | Suricata, pipeline, performance | Suricata, Vector, tcpdump |
| **Engineer de Endpoint** | Velociraptor, YARA, forense | Velociraptor, VQL, YARA |
| **Engineer SOAR** | TheHive, Shuffle, playbooks | Shuffle, TheHive API |
| **Analista SOC** | Regras, validação, QA | OpenSearch, TheHive |
| **QA + Security** | Testes, validação de regras, non-regression | MITRE ATT&CK, Atomic Red Team |

Cada especialista opera DENTRO do seu domínio. Nenhum especialista cruza para fora da sua área sem aprovação do Arquiteto.

---

## 5. PARÂMETROS DE QUALIDADE

### Para cada ferramenta integrada:

- [ ] **Instalação reproduzível:** Dockerfile ou playbook Ansible
- [ ] **Healthcheck:** endpoint HTTP ou comando de verificação
- [ ] **Logs JSON:** toda ferramenta deve logar em JSON para o pipeline
- [ ] **ECS mapping:** campos mapeados antes de ir ao OpenSearch
- [ ] **Teste de integração:** script que valida a comunicação
- [ ] **Rollback:** procedimento documentado para voltar versão

### Pipeline Completo:

```
Ferramenta → Output (JSON) → Vector → OpenSearch → Dashboards
                              ↓
                          Core API (alerta)
                              ↓
                          TheHive (case)
                              ↓
                          Shuffle (workflow)
                              ↓
                          Ação (bloqueio, notificação)
```

### Definição de Pronto (DoD) — Por Camada:

| Camada | DoD |
|--------|-----|
| Suricata | `suricata -T` passa sem erros, alertas aparecem no OpenSearch |
| Velociraptor | Mínimo 1 cliente conectado, hunt coleta dados no OpenSearch |
| TheHive | Alerta critical → case criado em <30s |
| Shuffle | Workflow executa do trigger à ação sem erro |
| YARA | Scan de EICAR detecta, resultado no OpenSearch |
| OpenSearch | `/_cluster/health` green, index template ECS aplicado |

---

## 6. MIGRAÇÃO: REMOVER CÓDIGO CASEIRO

| O que remover | Quando | Substituído por |
|--------------|--------|----------------|
| `automation-python/detection/engine.py` | Fase 1 | Suricata + OpenSearch |
| `automation-python/correlation/correlator.py` | Fase 1 | OpenSearch alerting |
| `automation-python/playbooks/runner.py` | Fase 3 | Shuffle workflows |
| `automation-python/playbooks/ssh_blocker.py` | Fase 3 | Shuffle → SSH playbook |
| `core-api-go/webui/` (dashboard) | Fase 1 | OpenSearch Dashboards |
| `core-api-go/api/store.go` (JSON) | Fase 1 | OpenSearch client |
| `agent-go/` (se Velociraptor cobrir) | Fase 2 | Velociraptor + WinLog |
| `pipeline-vector/` (simplificar) | Fase 1 | Vector padrão OISF |

**Regra:** Só remove o código caseiro depois que o substituto estiver validado em produção.

---

## 7. PRÓXIMOS PASSOS IMEDIATOS

1. **Instalar OpenSearch** no Debian (já temos a config base em `infra/opensearch/`)
2. **Migrar Core API** para usar OpenSearch como storage (manter JSON como fallback)
3. **Instalar Suricata** e configurar IDS mode
4. **Instalar Velociraptor** server + client Windows
5. **Criar dashboards OpenSearch** substituindo webui caseiro

---

*Este documento substitui qualquer plano anterior. toda decisão deve referenciar este Master Plan.*
