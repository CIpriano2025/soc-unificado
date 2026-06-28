# Diagnóstico Técnico

> **Papéis envolvidos:** Arquiteto de Software, Arquiteto de Sistemas Distribuídos, Engenheiro DevSecOps, Engenheiro de Plataforma

---

## 1. Arquitetura Geral

```
syslog/WinEvent → Agent Go → :8080 → Vector VRL → OpenSearch
                                                    ↓
                                            events.jsonl → Engine Python → Core API
                                                                              ↓
                                                                       Playbook → iptables
```

### Pontos Fortes

| Aspecto | Avaliação |
|---------|-----------|
| Acoplamento | **Baixo** — Cada componente é independente (Go, Python, Dart) |
| Resiliência | **Médio** — Buffer persistente no Agent tolera falha do Vector |
| Escalabilidade | **Médio** — Leitura de arquivo é gargalo; OpenSearch reader recém-criado |
| Observabilidade | **Alto** — Logs JSON estruturados em todos os módulos |
| Testabilidade | **Médio** — 46 testes para ~7.700 LOC (~0,6%) |

### Pontos Fracos

1. **Pipeline monolítico de leitura**
   - Engine lê de arquivo (`events.jsonl`) — ponto único de falha.
   - Recentemente adicionado OpenSearch reader, mas não testado em produção.
   - Recomendação: OpenSearch como fonte primária, fallback para arquivo.

2. **Store da Core API em JSON file**
   - `os.ReadFile/WriteFile` + `sync.RWMutex` — funcional, mas sem concorrência real.
   - Recomendação: manter como padrão (stdlib, zero dep). Redis é overkill para MVP.

3. **Sem healthcheck no Agent**
   - Agent não tem endpoint HTTP — invisível para o supervisor.
   - Recomendação: adicionar liveness endpoint no Agent.

4. **Sem rate limiting no Vector**
   - Source HTTP :8080 aceita qualquer payload sem throttling.
   - Recomendação: adicionar `max_payload_size_bytes` e rate limit.

5. **Correlator in-memory sem fallback**
   - `Correlator.windows` em RAM — perdido em restart (sem `db_path`).
   - Persistência JSON opcional já adicionada, mas ausente por padrão.
   - Recomendação: ativar persistência por padrão.

---

## 2. Análise de Dependências

| Módulo | Dependências | Tamanho |
|--------|-------------|---------|
| `agent-go` | **0** (stdlib only) | — |
| `core-api-go` | 1 (`google/uuid`) | ~50KB |
| `automation-python` | 1 (`PyYAML`) | ~200KB |
| `app-flutter` | 3 (`http`, `provider`, `shared_preferences`) | ~500KB |
| **Total externo** | **5 dependências** | **~750KB** |

**Nota:** Isto é excepcionalmente leve. Comparable com um microserviço Go médio que já começa com 10+ dependências.

---

## 3. Performance Estimada

| Componente | RAM (idle) | RAM (pico) | CPU |
|------------|-----------|------------|-----|
| Agent Go | ~5MB | ~15MB | Baixo |
| Core API Go | ~8MB | ~25MB | Baixo |
| Vector | ~15MB | ~40MB | Médio |
| Engine Python | ~20MB | ~50MB | Médio |
| Playbook Python | ~10MB | ~20MB | Baixo |
| OpenSearch | ~512MB | ~2GB | Alto |
| **Total (sem OS)** | **~58MB** | **~150MB** | **Baixo-Médio** |
| **Total (com OS)** | **~570MB** | **~2.15GB** | **Alto** |

**Conclusão:** O stack leve (Go + Python + Vector) consome ~150MB em pico. OpenSearch é o vilão — mas é inevitável para um SIEM que indexa logs. Alternativa: Loki (menos recursos, menos funcionalidades).

---

## 4. Recomendações Técnicas

### Imediatas (semana 1-2)

| # | Ação | Impacto | Esforço |
|---|------|---------|---------|
| 1 | Fazer OpenSearch reader como fonte padrão | Pipeline completo | 1h |
| 2 | Adicionar liveness endpoint no Agent | Observabilidade | 30min |
| 3 | Ativar persistência do correlator por padrão | Resiliência | 15min |
| 4 | Adicionar rate limit no Vector | Segurança | 10min |

### Curto Prazo (mês 1)

| # | Ação | Impacto | Esforço |
|---|------|---------|---------|
| 5 | CI/CD com GitHub Actions | Automação | 4h |
| 6 | Testes de integração end-to-end | Qualidade | 8h |
| 7 | Dashboard web embutido na Core API | UX | 4h |
| 8 | Benchmark de performance | Baseline | 2h |

### Médio Prazo (mês 2-3)

| # | Ação | Impacto | Esforço |
|---|------|---------|---------|
| 9 | Cluster OpenSearch multi-nó | HA | 16h |
| 10 | Redis para correlação + cache | Performance | 4h |
| 11 | TLS entre todos os componentes | Segurança | 8h |
| 12 | Plano de backup/DR | Resiliência | 4h |
