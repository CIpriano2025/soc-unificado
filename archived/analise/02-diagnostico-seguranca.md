# Diagnóstico de Segurança

> **Papéis envolvidos:** CISO, Analista Red Team, Analista Blue Team, Especialista em Infraestrutura Linux

---

## 1. Postura Geral de Segurança

**Nota: 7/10** — Acima da média para um MVP, mas com gaps críticos para produção.

---

## 2. Acertos (O que está bom)

### 2.1 Determinismo em Segurança (Art. 1 da CONSTITUTION)
- NENHUMA decisão de segurança usa IA/LLM.
- Bloqueios são 100% IF/ELSE, regex, comparação de valores.
- **Isto é raro e valioso.** A maioria dos "SOC com IA" no mercado é insegura por design.

### 2.2 Approval Gate para Ações Destrutivas
- `playbooks/runner.py` implementa approval flow:
  - Alertas `critical` vão para `pending_approval`.
  - Humanos aprovam via `POST /alerts/{id}/action` com `approved_by`.
  - `reverse_shell` e `ssh_brute_force` são auto-aprovados (alto confiança).
- **Alinhado com NIST SP 800-207 (Zero Trust) e CISA 2026.**

### 2.3 Sem Senhas Hardcoded
- Todas as credenciais foram removidas e substituídas por env vars (`SOC_API_KEY`).
- Auditoria com `grep -r "986532"` confirmou limpeza.

### 2.4 SSH Key Only
- Conexões ao servidor Debian usam chave SSH, nunca senha.
- Chave armazenada em `.ssh/debian_key` (dentro do boundary do projeto).

### 2.5 Stack Mínimo de Dependências
- 5 dependências externas em ~8.000 LOC = superfície de ataque mínima.
- Sem npm, sem Docker, sem bins externos.

### 2.6 Logs Estruturados em JSON
- Todos os módulos emitem JSON estruturado.
- Facilita auditoria e correlação forense.

---

## 3. Gaps Críticos

### 3.1 OpenSearch sem Autenticação (CRÍTICO)

```yaml
# infra/opensearch/opensearch.yml
plugins.security.disabled: true
```

**Risco:** Qualquer processo na rede pode ler/escrever no OpenSearch — inclusive exfiltrar todos os logs e alertas.

**Mitigação Imediata:**
```yaml
plugins.security.disabled: false
# + configurar users, roles, roles_mapping
```

**Mitigação Alternativa (MVP):** Restringir por firewall (UFW):
```bash
ufw allow from 127.0.0.1 to any port 9200
ufw allow from <vector-ip> to any port 9200
```

### 3.2 Vector sem TLS (ALTO)

```
[sinks.opensearch.tls]
verify_certificate = false
verify_hostname = false
```

**Risco:** Tráfego entre Vector e OpenSearch em texto plano.

**Mitigação:** Gerar certificado auto-assinado e configurar ambos os lados.

### 3.3 API sem Rate Limiting (MÉDIO)

**Risco:** Um agente malicioso ou bugado pode inundar a Core API com alertas.

**Mitigação:** Adicionar middleware de rate limiting (Go stdlib `x/time/rate` ou implementação própria com contador + mutex).

### 3.4 Sem Segregação de Rede (MÉDIO)

**Risco:** Todos os componentes no mesmo host/subrede. Um comprometimento no Agent dá acesso a OpenSearch, Core API e Redis.

**Mitigação:**
- iptables para restringir tráfego entre serviços.
- `ufw default deny incoming` e liberar apenas portas necessárias.

### 3.5 Container/Processo como Root (MÉDIO)

Embora Docker tenha sido removido, os serviços systemd podem rodar como root.

**Verificar:**
```bash
ps aux | grep soc-
# Se root: criar usuário soc e mover serviços
```

**Mitigação:**
```
User=soc
Group=soc
```
em cada `.service` file.

---

## 4. Teste de Penetração (Red Team Simulado)

### 4.1 Ataque: Injeção de Logs Falsos

Um atacante com acesso ao Vector (:8080) pode enviar logs falsos para:
- Gerar alertas falsos (exaustão do analista)
- Mascarar ataques reais (enviando logs legítimos sobre maliciosos)

**Mitigação existente:** Nenhuma.

**Recomendação:** Implementar HMAC ou assinatura nos payloads entre Agent e Vector.

### 4.2 Ataque: DoS no Vector

POST requests grandes ou em alta frequência para :8080 podem derrubar o pipeline.

**Mitigação existente:** Nenhuma (sem rate limit).

**Recomendação:** No Vector config:
```toml
[sources.http_logs]
max_payload_size_bytes = 10485760  # 10MB
```

### 4.3 Ataque: Bypass do Approval Gate

Um atacante com acesso à Core API pode:
- Chamar `POST /alerts/{id}/action` com action `approve_block` sem passar pelo gate.
- O approval gate está no playbook, não na API.

**Mitigação existente:** A API exige `Bearer SOC_API_KEY` para todas as ações.

**Recomendação:** Adicionar verificação de papel (role) na API — só admin pode aprovar bloqueios.

---

## 5. Checklist de Hardening para Produção

| Item | Status | Prioridade |
|------|--------|-----------|
| OpenSearch sem auth | ❌ Aberto | **CRÍTICA** |
| TLS entre serviços | ❌ Aberto | ALTA |
| Rate limiting na API | ❌ Aberto | MÉDIA |
| Rate limiting no Vector | ❌ Aberto | MÉDIA |
| Segregação de rede (UFW) | ❌ Aberto | MÉDIA |
| Serviços como non-root | ❌ Aberto | MÉDIA |
| HMAC Agent→Vector | ❌ Aberto | BAIXA |
| Role-based access na API | ❌ Aberto | MÉDIA |
| Backup de chaves SSH | ❌ Aberto | ALTA |
| Audit logging de ações admin | ❌ Aberto | MÉDIA |

---

## 6. Conformidade

| Framework | Status | Notas |
|-----------|--------|-------|
| **NIST SP 800-207 (Zero Trust)** | Parcial | Approval gate OK. Falta microsegmentação de rede |
| **CISA 2026 (Agent Security)** | Parcial | Least-agency: OK. Agent inventory: não |
| **OWASP Top 10 (API)** | Parcial | A2 (Broken Auth): `SOC_API_KEY` é melhor que default. A4 (Rate Limit): não |
| **LGPD (Brasil)** | Não avaliado | Logs podem conter dados pessoais |
| **ISO 27001** | Não avaliado | Falta política formal de segurança da informação |

---

## 7. Recomendações

### Imediatas (antes de produção)
1. Habilitar security no OpenSearch OU restringir por firewall
2. Adicionar rate limit na Core API (30 req/s por IP)
3. Criar usuário `soc` não-root e migrar serviços

### Curto Prazo
4. TLS entre todos os componentes
5. HMAC/signing nos payloads Agent→Vector
6. Role-based access na API (admin vs analyst)

### Médio Prazo
7. WAZUH integration para hardening de endpoints
8. Auditoria trimestral de credenciais e permissões
9. Bug bounty program (quando open source)
