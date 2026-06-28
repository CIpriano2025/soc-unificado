# Fluxos de Trabalho — SOC V2.0

## Fluxo 1: Ingestão de Log → Alerta

```
[Endpoint]                      [Servidor SOC]
                                            
 Log bruto                       
   │                             
   ▼                             
 Agente Go ──HTTP POST──► Vector (pipeline-vector)
 (agent-go)         porta 8080   │
                                  │ VRL transform → ECS
                                  │
                                  ▼
                              OpenSearch
                              (índice logs-*)
                                  │
                                  ▼
                           Motor Detecção ──► Regra Sigma match?
                           (automation-python)  │
                                                ├── Sim → Gera Alerta JSON
                                                │         │
                                                │         ▼
                                                │    Core API (core-api-go)
                                                │         │
                                                │         ▼
                                                │    App Flutter notificado
                                                │
                                                └── Não → Aguarda próximo ciclo
```

**Agentes envolvidos:** Backend Go Agent → DevOps → Backend Python → Core API Go → Flutter

---

## Fluxo 2: Alerta → Playbook de Resposta

```
Alerta Crítico no OpenSearch
        │
        ▼
Correlation Engine ──► Verifica severidade + estado
(automation-python)         │
                            ├── high/critical →
                            │    Playbook acionado
                            │    │
                            │    ├── Isolar host (Velociraptor)
                            │    ├── Bloquear IP (MikroTik)
                            │    └── Notificar Core API
                            │         │
                            │         ▼
                            │    App Flutter: "Host isolado automaticamente"
                            │
                            └── low/medium →
                                 Apenas registrar
                                 Aguardar analista
```

**Agentes envolvidos:** Backend Python → Especialista SOC → Core API Go → Flutter

---

## Fluxo 3: Nova Regra Sigma

```
Especialista SOC cria regra .yml
        │
        ▼
QA valida no Laboratório (Nível 1)
  ├── Passou → Avança
  └── Falhou → Retorna para ajuste
        │
        ▼
Produção Modo Observação (Nível 2) — Mínimo 7 dias
  ├── Coleta métricas: disparos, FP, performance
  └── Relatório gerado
        │
        ▼
Revisão: Especialista SOC + QA
  ├── Aprovada → Produção Ativa (Nível 3)
  └── Rejeitada → Ajustar ou arquivar
        │
        ▼
Documentação atualizada (CHANGELOG, regras documentadas)
```

**Agentes envolvidos:** Especialista SOC → QA → Backend Python → Documentação

---

## Fluxo 4: Bug ou Regressão

```
QA detecta falha no pipeline
  ├── Log não chega no OpenSearch
  ├── Alerta com schema inválido
  └── Playbook falha ao executar
        │
        ▼
Tech Lead analisa impacto
  ├── Define severidade
  └── Atribui ao backend responsável
        │
        ▼
Backend (Go ou Python) corrige
  ├── Teste unitário para o bug
  └── Teste de integração
        │
        ▼
QA valida correção
  ├── Passou → Merge
  └── Falhou → Retorna
        │
        ▼
Documentação atualiza CHANGELOG
```

**Agentes envolvidos:** QA → Tech Lead → Backend → Documentação

---

## Fluxo 5: Request de Nova Funcionalidade

```
PO define requisito e prioridade
        │
        ▼
Arquiteto avalia impacto:
  ├── Afeta schema ECS? → ATENÇÃO: requer aprovação
  ├── Afeta contratos? → ATENÇÃO: requer aprovação
  └── Só código novo → Segue fluxo normal
        │
        ▼
CTO aprova (se mudança arquitetural)
        │
        ▼
Tech Lead quebra em tarefas
        │
        ▼
Backend implementa → QA testa → Documentação atualiza
```

**Agentes envolvidos:** PO → Arquiteto → CTO → Tech Lead → Backend → QA → Documentação

---

## Fluxo 6: Inicialização do Sistema

```
docker compose up -d
        │
        ▼
setup-opensearch (container one-shot)
  ├── Aplica ISM policy (retenção 7 dias)
  └── Cria index template (mapeamento ECS)
        │
        ▼
Vector inicia (depende do setup-opensearch)
  ├── Escuta porta 8080
  └── Ready para receber eventos
        │
        ▼
Agent Go inicia (depende do Vector)
  ├── Coleta logs locais
  └── Envia HTTP para Vector
        │
        ▼
Core API Go inicia
  ├── Porta 8090
  └── Healthcheck: OK
        │
        ▼
Automation Python inicia
  ├── Conecta OpenSearch
  ├── Conecta Redis
  └── Inicia motor de detecção
```

**Agentes envolvidos:** DevOps → Backend Go Agent → Backend Go API → Backend Python

---

## Fluxo 7: Falha de Serviço

```
Serviço cai (ex: OpenSearch)
        │
        ▼
Supervisor (core-api-go) detecta
  ├── Log de falha
  └── Expõe no /health
        │
        ▼
Vector tenta enviar → falha
  ├── Agenda retry
  └── Buffer no disco do Vector (?)
        │
        ▼
Agent Go não consegue enviar
  ├── Bufferiza em disco (agent-buffer.jsonl)
  └── Retry a cada 5s
        │
        ▼
Serviço volta
  ├── Vector drena buffer interno
  └── Agent Go drena buffer local
        │
        ▼
Pipeline normalizado
```

**Agentes envolvidos:** Core API Go → DevOps → Backend Go Agent

---

## Fluxo 8: Aprovação de Ação Destrutiva

```
Alerta Crítico → Playbook acionado
        │
        ▼
Ação com bloqueio de IP ou isolamento
  ├── Requer aprovação humana?
  │   ├── Sim → App Flutter: "Analista, aprova?"
  │   │         ├── Aprovou → Executa
  │   │         └── Rejeitou → Cancela + log
  │   └── Não (auto) → Executa imediatamente
  │
  ▼
Resultado registrado no OpenSearch
Notificação enviada ao App
```

**Agentes envolvidos:** Backend Python → Core API Go → Flutter → Especialista SOC
