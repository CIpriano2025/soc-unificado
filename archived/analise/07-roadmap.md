# Roadmap Recomendado

> **Papéis envolvidos:** Product Manager, CTO, CISO

---

## 1. Filosofia do Roadmap

**Slow is smooth, smooth is fast.**

O roadmap prioriza:
1. **Estabilidade** sobre novas features
2. **Testes** sobre código novo
3. **Segurança** sobre conveniência
4. **Documentação** sobre pressa

Cada milestone tem critérios de promoção claros. Não se avança sem cumprir o DOD do milestone anterior.

---

## 2. Curto Prazo (Semanas 1-4) — MVP Estável

### Semana 1: Correções de Segurança

| Tarefa | Prioridade | Esforço | Risco | Dependência |
|--------|-----------|---------|-------|------------|
| 🔴 OpenSearch security habilitado | **Crítica** | 2h | Alto | — |
| 🔴 Rate limiting na Core API (30 req/s) | **Crítica** | 1h | Médio | — |
| 🟡 Serviços systemd como non-root | Alta | 1h | Baixo | — |
| 🟡 UFW regras de firewall básicas | Alta | 30min | Baixo | — |
| 🟢 Rate limit no Vector | Média | 15min | Baixo | — |

**Critério de promoção:** `skill-auditor` score > 80 (atual: 30)

### Semana 2: Qualidade & Testes

| Tarefa | Prioridade | Esforço | Risco | Dependência |
|--------|-----------|---------|-------|------------|
| 🔴 CI/CD GitHub Actions | **Crítica** | 4h | Médio | — |
| 🟡 Testes de integração (engine → API → playbook) | Alta | 8h | Baixo | — |
| 🟡 Cobertura de testes > 60% | Alta | 4h | Baixo | Semana 2 |
| 🟢 Liveness endpoint no Agent | Média | 30min | Baixo | — |
| 🟢 Benchmark de performance | Média | 2h | Baixo | — |

**Critério de promoção:** Cobertura > 60%, CI/CD verde

### Semana 3: Pipeline & Integração

| Tarefa | Prioridade | Esforço | Risco | Dependência |
|--------|-----------|---------|-------|------------|
| 🟡 OpenSearch reader testado em produção | Alta | 2h | Médio | — |
| 🟡 Dashboard web embutido (HTML/JS) | Alta | 4h | Baixo | Core API |
| 🟢 TLS entre Vector e OpenSearch | Média | 2h | Baixo | Certificados |
| 🟢 Playbooks para mais cenários | Média | 4h | Baixo | Semana 2 |

**Critério de promoção:** Pipeline end-to-end rodando 24h sem falha

### Semana 4: App Mobile

| Tarefa | Prioridade | Esforço | Risco | Dependência |
|--------|-----------|---------|-------|------------|
| 🟡 Build APK com Flutter | Alta | 2h | Médio | SDK instalado |
| 🟡 Testes no dispositivo real | Alta | 4h | Médio | APK |
| 🟢 Publicar no GitHub Releases | Média | 1h | Baixo | APK |

**Alternativa (recomendada):** Se Flutter SDK não disponível, migrar para Kotlin/Compose (stack já instalado).

**Critério de promoção:** APK compilando + 3 telas navegáveis

---

## 3. Médio Prazo (Meses 2-4) — Produto

### Mês 2: Integrações

| Tarefa | Esforço | Impacto | Risco |
|--------|---------|---------|-------|
| Integração Suricata (+) | 16h | **Alto** (NDR) | Médio |
| Integração Velociraptor (+) | 20h | **Alto** (EDR + IR) | Médio |
| Mais 20 regras Sigma | 8h | Alto | Baixo |
| MISP feed de threat intel | 8h | Alto | Médio |
| Redis para correlação | 4h | Médio | Baixo |

### Mês 3: Enterprise Features

| Tarefa | Esforço | Impacto | Risco |
|--------|---------|---------|-------|
| Multi-tenancy | 40h | **Crítico** (MSSPs) | Alto |
| Role-based access control | 20h | **Alto** | Médio |
| Compliance reports (LGPD) | 16h | **Alto** | Médio |
| API versioning | 8h | Médio | Baixo |

### Mês 4: Lançamento Open Source

| Tarefa | Esforço | Impacto |
|--------|---------|---------|
| GitHub público + README | 8h | **Crítico** |
| Landing page | 16h | **Alto** |
| 3 casos de uso documentados | 8h | Alto |
| Demo em vídeo (5 min) | 8h | Médio |
| Post no Reddit/HN | 2h | Médio |

---

## 4. Longo Prazo (Meses 5-12) — Escala

### Mês 5-6: Comunidade

- Bug bounty program
- 10 primeiros contribuidores externos
- 2-3 empresas piloto pagantes (Enterprise)
- Canal no YouTube com tutoriais

### Mês 7-8: Marketplace

- Marketplace de regras Sigma
- Marketplace de playbooks
- Primeiros 5 parceiros MSSP

### Mês 9-12: Maturidade

- Cluster OpenSearch multi-nó
- Alta disponibilidade (HA) no Core API
- Disaster recovery (DR) documentado
- 100+ regras Sigma
- 1.000+ estrelas no GitHub
- R$10k/mês em receita recorrente

---

## 5. O Que NÃO Fazer (Agora)

| Feature | Motivo | Quando |
|---------|--------|--------|
| Kubernetes | Overhead desnecessário para MVP | Mês 6+ |
| Próprio EDR | Complexidade altíssima (usar Velociraptor) | Mês 3+ |
| App iOS | Mercado Android-first no Brasil | Mês 6+ |
| Próprio dashboard web (React) | HTML/JS mínimo resolve | Semana 3 |
| IA para detecção | Violaria CONSTITUTION Art. 1 | Nunca |
| Blockchain | Sem sentido para SOC | Nunca |

---

## 6. Matriz de Decisão

Use esta matriz para priorizar qualquer nova feature:

```
Impacto (1-5) x Urgência (1-5) x Alinhamento (1-5) = Score (1-125)

Onde:
- Impacto: quantos usuários beneficia? Quanto dinheiro gera?
- Urgência: precisa agora? Pode esperar 3 meses?
- Alinhamento: alinhado com filosofia do projeto?

Score > 60: Fazer agora
Score 30-60: Agendar para próximo ciclo
Score < 30: Congelar
```
