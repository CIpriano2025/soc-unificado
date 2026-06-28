# Recomendações Finais do Conselho

> **Consenso dos 26 especialistas após análise completa do projeto SOC V2.0**

---

## 1. As 5 Decisões Mais Importantes

### 1.1 ✅ Manter o determinismo em segurança
**Decisão:** Continuar proibindo IA para decisões de segurança (Art. 1 da CONSTITUTION).
**Por quê:** É seu maior diferencial competitivo. Mercado está saturado de "SOC com IA" que ninguém audita.
**Impacto:** Nenhuma mudança necessária.

### 1.2 ✅ Manter stdlib-first
**Decisão:** Continuar evitando dependências externas pesadas.
**Por quê:** 5 dependências em ~8.000 LOC é impressionante e reduz superfície de ataque.
**Impacto:** Nenhuma mudança necessária.

### 1.3 🔄 Migrar App para Kotlin/Compose
**Decisão:** Substituir Flutter/Dart por Kotlin + Jetpack Compose + Material3.
**Por quê:** Stack já instalado no ambiente de desenvolvimento. Android SDK 34, Java 17, Gradle KTS funcionais. Flutter exigiria ~1GB de download + configuração. Kotlin/Compose permite aproveitar UI nativa, Material You, Room, Hilt — tudo com ferramentas já disponíveis.

**Riscos:** 
- Perde suporte a iOS (não crítico para MVP brasileiro)
- Código Flutter existente (~644 LOC) precisa ser reescrito

**Benefícios:**
- APK compila hoje, sem instalar nada
- Performance nativa (sem engine Flutter)
- Acesso direto a APIs Android (biometria, notificações, temas dinâmicos)
- Compose Multiplatform abre porta para desktop

### 1.4 🔴 Priorizar Segurança (semana 1 do roadmap)
**Decisão:** Antes de qualquer nova feature, corrigir:
1. OpenSearch sem autenticação (CRÍTICO)
2. Rate limiting na API (30 req/s)
3. Serviços systemd como non-root
4. UFW firewall rules
5. Rate limit no Vector

### 1.5 🔴 Implementar CI/CD (semana 2 do roadmap)
**Decisão:** GitHub Actions com:
- `go build ./... && go vet ./... && go test ./...`
- `ruff check . && pytest`
- `python scripts/skill-auditor.py .opencode/skills/`
- `python scripts/audit-report.py`
- Deploy automático via SCP + systemctl

---

## 2. O Que NÃO Mudar

| Decisão | Por quê |
|---------|---------|
| Bare-metal (sem Docker) | Reduz complexidade, recursos, superfície de ataque |
| JSON file store (sem SQLite/Redis) | Zero dependências, funcional para MVP |
| Dois módulos Go separados | Agent e Core API têm ciclos de vida diferentes |
| Python para detecção | Ecossistema Sigma + YARA + MISP é Python |
| VRL para transformação | Vector é standard da indústria, VRL é poderoso |
| Acompanhamento/ como vault | Obsidian é excelente para documentação técnica |
| Skills MCP com safety rules | Segurança por design em automação |

---

## 3. Rebranding Recomendado

**Nome:** Keen Security (ou "Keen SOC")

**Justificativa:**
- "SOC V2.0" é genérico e não-searchável
- "Keen" = esperto, afiado, entusiasmado — transmite leveza + eficiência
- Curto, fácil de lembrar, pronunciável em português e inglês
- Domínio `keensoc.io` ou `keen.security` disponível

**Nomes dos módulos:**
| Atual | Proposto |
|-------|----------|
| SOC V2.0 → | **Keen** |
| Agent Go → | **Keen Agent** |
| Core API → | **Keen Core** |
| Detection Engine → | **Keen Engine** |
| Playbook → | **Keen Playbook** |
| App Mobile → | **Keen Lens** |
| Pipeline (Vector) → | **Keen Pipeline** |

---

## 4. Estratégia de Lançamento

```
Mês 1: MVP estável + segurança + CI/CD (fundação)
Mês 2: Integrações (Suricata, Velociraptor) + mais regras
Mês 3: Enterprise features (multi-tenancy, RBAC, reports)
Mês 4: Open Source launch (GitHub público + landing page)
Mês 5-6: Comunidade + primeiros clientes pagantes
```

---

## 5. Veredito Final

| Critério | Nota (0-10) |
|----------|-------------|
| Arquitetura | 8/10 |
| Código | 7/10 |
| Segurança | 7/10 (potencial 9/10) |
| Testes | 5/10 |
| Documentação | 9/10 |
| Produto | 7/10 (potencial 9/10) |
| Branding | 3/10 |
| Marketing | 2/10 |
| **Média** | **6,1/10** |

**O projeto tem potencial para ser um produto real e relevante.** A base arquitetural e de governança é sólida — comparável a projetos com anos de maturidade. O que falta é:

1. Acabamento de segurança (semana 1)
2. Automação de qualidade (semana 2)
3. Pipeline robusto (semana 3)
4. App funcional (semana 4)
5. Identidade de marca e presença pública (mês 2-4)

**Recomendação final:** Focar 80% do esforço nas semanas 1-4 do roadmap (estabilizar o MVP) e 20% em preparação para o lançamento open source (branding, landing page, README). Só depois disso adicionar features complexas como EDR, NDR, multi-tenancy.
