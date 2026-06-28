# Orquestrador — Machine States do SOC V2.0

Especificação para implementação no LangGraph (ou orquestrador similar).

---

## Estados do Pipeline

```
                    ┌──────────────────────────────────────────────┐
                    │           PIPELINE DE DADOS                  │
                    └──────────────────────────────────────────────┘
                                                                     
  INGEST ──► PARSE ──► ENRICH ──► DETECT ──► CORRELATE ──► ALERT ──► RESPOND ──► CLOSE
    │          │          │           │            │            │         │           │
    ▼          ▼          ▼           ▼            ▼            ▼         ▼           ▼
 AgentGo    Vector     Vector      OpenSearch   Redis/Python  CoreAPI  Automation   OpenSearch
 (coleta)   (raw)      (VRL→ECS)   (indexado)   (corr.)       (JSON)   (playbook)   (fechado)
```

---

## Definição dos Estados

| Estado | Descrição | Dono | Gatilho | Saída |
|---|---|---|---|---|
| `INGEST` | Log bruto coletado do endpoint | Backend Go Agent | Timer/Evento | JSON cru → HTTP POST |
| `PARSE` | Log recebido no Vector, cru | DevOps (Vector) | HTTP source | Evento em memória |
| `ENRICH` | Transform VRL aplicado → ECS | DevOps (Vector) | Transform hook | Evento ECS → OpenSearch |
| `DETECT` | Query Sigma executada no OS | Backend Python | Timer (ex: 30s) | Match ou não |
| `CORRELATE` | Correlação com Redis (janela) | Backend Python | Evento de detecção | Alerta correlacionado |
| `ALERT` | Alerta gerado e persistido | Core API Go | POST de alerta | JSON schema → App |
| `RESPOND` | Playbook de resposta executado | Backend Python | Alerta high/critical | Ação + POST /events |
| `CLOSE` | Alerta resolvido/arquivado | Core API Go | Ação do analista | Estado final |

---

## Transições e Condições

### INGEST → PARSE
- **Sempre** ocorre quando agent-go faz POST para porta 8080
- **Falha**: agent-go bufferiza e retry a cada 5s
- **Timeout**: 30s sem resposta do Vector

### PARSE → ENRICH
- **Sempre** ocorre (todo evento cru é normalizado para ECS)
- **Falha**: Vector loga erro, evento descartado (com contador de falhas)

### ENRICH → DETECT
- **Sempre** ocorre (evento ECS indexado no OpenSearch)
- **Falha**: OpenSearch retorna erro → Vector retry (bulk)

### DETECT → ALERT
- **Condição**: Regra Sigma match (query retorna > 0 resultados)
- **Se não match**: estado permanece DETECT (aguarda próximo ciclo)
- **Falha**: OpenSearch query falha → log erro, retry no próximo ciclo

### DETECT → CORRELATE
- **Condição**: Evento marcado para correlação (configurável por regra)
- **Se não precisa correlação**: vai direto para ALERT

### CORRELATE → ALERT
- **Condição**: Padrão de correlação detectado (ex: 3 falhas em 5min)
- **Se não detectado**: aguarda na janela de correlação
- **Timeout de janela**: eventos expirados são descartados

### ALERT → RESPOND
- **Condição**: Severidade high/critical E playbook automático configurado
- **Se low/medium**: aguarda analista
- **Se requer aprovação**: transição para `PENDING_APPROVAL` (sub-estado)

### RESPOND → CLOSE
- **Condição**: Playbook executado com sucesso
- **Se falha**: transição para `RESPOND_FAILED` (sub-estado) → retry ou notificação

### ALERT → CLOSE (direto)
- **Condição**: Analista marca como falso positivo ou ignorado

---

## Sub-estados de Alerta

```
ALERT
  ├── new (acabou de ser gerado)
  ├── acknowledged (analista viu, mas não agiu)
  ├── in_progress (playbook executando ou analista agindo)
  ├── mitigated (ação tomada)
  └── closed (resolvido, falso positivo, ou ignorado)
```

Mapeamento para campo `status` no schema de alerta (CONTRACTS.md).

---

## Prioridades e Filas

| Prioridade | Estado | SLA |
|---|---|---|
| **CRITICAL** | ALERT → RESPOND | 1 min para iniciar resposta |
| **HIGH** | ALERT → RESPOND | 5 min para notificar |
| **MEDIUM** | ALERT | 30 min para acknowledged |
| **LOW** | ALERT | 24h para revisão |

---

## Retry e Rollback

### Retry Policy (padrão para todos os estados)
- Tentativas: 3
- Intervalo: 5s, 30s, 120s (exponential backoff)
- Após 3 tentativas: estado → `FAILED`, notificação enviada

### Rollback (estado RESPOND)
- Playbook deve ter passo de rollback definido
- Se ação = isolar host e falha → log + alarme (não desfaz parcial)
- Se ação = bloquear IP → pode remover regra de firewall no rollback

---

## Aprovação Humana

```
ALERT (severidade high/critical)
  │
  ├── Playbook configurado como auto?
  │   ├── Sim → RESPOND (automático)
  │   └── Não → PENDING_APPROVAL
  │               │
  │               ├── Analista aprovou → RESPOND
  │               ├── Analista rejeitou → CLOSE (com motivo)
  │               └── Timeout (30min) → notificação de escalation
```

---

## Diagrama de Estados (Mermaid)

```mermaid
stateDiagram-v2
    [*] --> INGEST: Log gerado
    INGEST --> PARSE: HTTP POST
    PARSE --> ENRICH: VRL transform
    ENRICH --> DETECT: Indexado no OS
    
    DETECT --> CORRELATE: Precisa correlacao?
    DETECT --> ALERT: Match direto
    CORRELATE --> ALERT: Correlacao detectada
    
    ALERT --> PENDING_APPROVAL: Requer aprovacao
    ALERT --> RESPOND: Auto-playbook
    
    PENDING_APPROVAL --> RESPOND: Aprovado
    PENDING_APPROVAL --> CLOSE: Rejeitado
    
    RESPOND --> CLOSE: Concluido
    RESPOND --> RESPOND: Retry (falha)
    
    CLOSE --> [*]
```

---

## Implementação no LangGraph

Cada estado mapeia para um nó do grafo:

```python
# Exemplo conceitual
nodes = {
    "ingest": AgentGoNode,
    "parse": VectorParseNode,    # Webhook/simulado
    "enrich": VectorEnrichNode,  # Webhook/simulado
    "detect": SigmaEngineNode,
    "correlate": CorrelationNode,
    "alert": CoreAPINode,
    "respond": PlaybookNode,
    "close": CloseNode,
}

edges = [
    ("ingest", "parse", always),
    ("parse", "enrich", always),
    ("enrich", "detect", always),
    ("detect", "correlate", needs_correlation),
    ("detect", "alert", direct_match),
    ("correlate", "alert", correlation_match),
    ("alert", "respond", is_auto_playbook),
    ("alert", "close", is_false_positive),
    ("respond", "close", success),
    ("respond", "respond", retry_needed),
]
```

*Nota: Os nós `VectorParseNode` e `VectorEnrichNode` são representações lógicas — o Vector opera fora do LangGraph, mas o orquestrador deve monitorar seus healthchecks e estado.*
