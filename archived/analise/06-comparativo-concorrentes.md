# Comparativo com Concorrentes

> **Papéis envolvidos:** CTO, Consultor Enterprise B2B, Analista Blue Team

---

## 1. Matriz Comparativa

| Critério | SOC V2.0 | Wazuh | Security Onion | Splunk | Elastic Security | CrowdStrike Falcon |
|----------|----------|-------|---------------|--------|-----------------|-------------------|
| **RAM mínima** | 4GB | 8GB | 16GB | 16GB+ | 8GB | SaaS |
| **RAM em uso** | ~150MB | ~2-4GB | ~4-8GB | ~4-8GB | ~2-4GB | — |
| **CPU** | 1-2 cores | 4 cores | 8 cores | 8+ cores | 4 cores | — |
| **Disco** | 50GB | 100GB+ | 200GB+ | 500GB+ | 200GB+ | — |
| **Dependências** | 5 libs | 50+ | 100+ | 500+ | 100+ | Proprietário |
| **Deploy** | `systemd` | Docker/K8s | Docker | Enterprise | Docker/K8s | SaaS |
| **IA para decisões** | ❌ **NUNCA** | ❌ Não | ❌ Não | ✅ Sim | ✅ Sim | ✅ Sim |
| **Approval gate** | ✅ **Nativo** | ❌ Custom | ❌ Custom | ❌ Premium | ❌ Custom | ✅ Built-in |
| **Sigma rules** | ✅ 12 | ✅ 3.000+ | ✅ 3.000+ | ❌ Proprietário | ✅ 1.000+ | ❌ Proprietário |
| **EDR** | ❌ Não | ✅ Sim (via agent) | ✅ Sim | ❌ Não | ✅ Sim | ✅ Sim (melhor) |
| **NDR** | ❌ Não | ❌ Não | ✅ Sim (Suricata/Zeek) | ❌ Não | ❌ Não | ✅ Sim |
| **Threat intel** | ❌ Não | ✅ Sim (MISP/OpenCTI) | ✅ Sim | ✅ Sim | ✅ Sim | ✅ Sim (melhor) |
| **Custo** | ~R$100/mês | Grátis (infra ~R$500/mês) | Grátis (infra ~R$1.000/mês) | ~$2.000/GB/mês | ~$50/endpoint/mês | ~$8/endpoint/mês |
| **Suporte** | Community (início) | Community + Enterprise | Community | Enterprise | Enterprise | Enterprise |
| **Open source** | ✅ Sim | ✅ Sim | ✅ Sim | ❌ Não | ❌ Não (partes) | ❌ Não |
| **Idade** | 1 dia | 10 anos | 8 anos | 20 anos | 10 anos | 12 anos |
| **Maturidade** | MVP | Maduro | Maduro | Maduro | Maduro | Maduro |

---

## 2. Onde Somos Melhores

### 2.1 Leveza
SOC V2.0 roda em 150MB (sem OpenSearch) / 2GB (com OpenSearch).
- Wazuh: 2-4GB (só o manager).
- Security Onion: 4-8GB (mínimo recomendado: 16GB).
- Splunk: 4-8GB (mínimo: 16GB para produção).

### 2.2 Simplicidade de Deploy
```
# SOC V2.0
curl -sSL https://install.keensoc.io | bash
# Pronto em 5 minutos.

# Wazuh
docker-compose up -d  # ~500MB de imagens, 10+ containers.

# Security Onion
# Baixar ISO de 4GB, instalar, configurar interfaces de rede.
```

### 2.3 Determinismo
- SOC V2.0: **NUNCA** usa IA para decisões de segurança.
- CrowdStrike: usa IA para blocking. Caso recente (2024): atualização defeituosa do Falcon derrubou 8,5 milhões de Windows.
- Splunk/Elastic: IA é opcional, mas padrão é "AI-assisted".

### 2.4 Approval Gate Nativo
- SOC V2.0: approve/deny para ações destrutivas é arquitetura, não feature.
- Wazuh/Security Onion: exigem custom scripting ou Shuffle/n8n.

---

## 3. Onde Somos Piores

### 3.1 EDR (Endpoint Detection)
- CrowdStrike, Wazuh, Elastic têm agentes EDR completos (coleta de processos, conexões, registry, memória).
- SOC V2.0 coleta syslog e Event Log — não faz EDR.

**Impacto:** Não detecta ataques sem log (fileless, process injection, kernel exploits).

**Mitigação:** Integrar com Velociraptor (open source, GRR-based, IR) ou Wazuh agent (coleta + FIM + inventory).

### 3.2 NDR (Network Detection)
- Security Onion, Suricata, Zeek analisam tráfego de rede em tempo real.
- SOC V2.0 não captura pacotes.

**Mitigação:** Adicionar Suricata + Zeek como fontes de dados (enviam logs para o pipeline).

### 3.3 Maturidade
- Concorrentes têm 8-20 anos de existência.
- SOC V2.0 tem 1 dia de código.

**Impacto:** Falta confiança para enterprise.

**Mitigação:** Documentação excelente + casos de uso + demonstração ao vivo.

### 3.4 Threat Intelligence
- MISP, OpenCTI, AlienVault OTX — integrações padrão em SOCs maduros.
- SOC V2.0 não consome threat intel externa.

**Mitigação:** Próximo roadmap. MCP `security-detections-mcp` pode ser fonte de regras e IOCs.

---

## 4. O que Copiar (e Por Quê)

| Concorrente | O que copiar | Por quê |
|-------------|-------------|---------|
| **Wazuh** | SCA (Security Configuration Assessment) | Checklist de hardening automatizado |
| **Wazuh** | FIM (File Integrity Monitoring) | Detecta alterações em arquivos críticos |
| **CrowdStrike** | Dashboard UX | Interface limpa, acionável, não-técnica |
| **Elastic** | Canvas de correlação visual | Útil para threat hunters |
| **Velociraptor** | Live hunting via coletores remotos | Resposta a incidentes |
| **Suricata** | Assinaturas de tráfego de rede | Detecção de ataques na rede |

---

## 5. O que Evitar (e Por Quê)

| Concorrente | O que evitar | Por quê |
|-------------|-------------|---------|
| **Splunk** | Modelo de precificação por GB/dia | Inviável para PMEs |
| **Wazur** | Agente pesado (Java) | Contradiz filosofia "leve" |
| **Security Onion** | Tudo-em-um monolithic | Difícil de atualizar/depurar |
| **Elastic** | Stack completo (Elastic + Kibana + Fleet) | Complexidade desnecessária |
| **CrowdStrike** | IA para blocking automático | Risco de falsos positivos em larga escala |

---

## 6. Nosso Nicho

```
"Um SOC que cabe numa VM, não precisa de Docker,
 não usa IA para decisões críticas, e instala em 5 minutos."

Público-alvo:
- PMEs sem equipe de segurança dedicada
- MSPs que querem oferecer SOC white-label
- Startups que precisam de compliance (LGPD)
- Desenvolvedores que querem um SIEM pessoal
```

**Ninguém atende este nicho hoje.** Wazuh é o mais próximo, mas é pesado. Security Onion é completo demais. Splunk/Elastic são caros demais. CrowdStrike é SaaS.

---

## 7. Análise SWOT

| Forças (Strengths) | Fraquezas (Weaknesses) |
|--------------------|----------------------|
| Leve (150MB pico) | Sem EDR |
| 5 dependências | Sem NDR |
| Determinístico | Sem threat intel |
| Approval gate nativo | 1 dia de maturidade |
| Deploy simples | Sem CI/CD |
| Custo baixo | Equipe de 1 pessoa |

| Oportunidades (Opportunities) | Ameaças (Threats) |
|------------------------------|-------------------|
| LGPD exige logs auditáveis | Wazuh pode ficar mais leve |
| PMEs descobrindo cibersegurança | Elastic Free Tier é competitivo |
| Mercado de MSP em crescimento | CrowdStrike baixa preço |
| Open source em alta | Security Onion simplifica deploy |
| IA gerando desconfiança | Surge um concorrente similar |
