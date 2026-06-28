# Diagnóstico de Produto

> **Papéis envolvidos:** Product Manager, Consultor Enterprise B2B, Consultor de Produto Open Source

---

## 1. O Problema

Pequenas e médias empresas (PMEs) não têm acesso a SOC (Security Operations Center) por três motivos:

1. **Custo:** Splunk (~$2.000/GB/dia), Sentinel (~$5/GB/mês), CrowdStrike (~$8/endpoint/mês).
2. **Complexidade:** Security Onion, Wazuh, Elastic Security exigem equipe dedicada.
3. **Overhead:** Soluções enterprise vêm com 50+ funcionalidades que PMEs não usam.

**SOC V2.0 resolve:** Um SOC que cabe numa VM de 4 vCPU, 8GB RAM, 50GB SSD. ~R$100/mês.

---

## 2. Quem Compra

| Persona | Quem | O que compra | Quanto paga |
|---------|------|-------------|-------------|
| **João, Dono de PME** (50-200 funcionários) | Não entende de segurança | Solução "liga e esquece" | R$500-2.000/mês |
| **Maria, CTO de Startup** (10-50 devs) | Precisa de compliance (LGPD) | Platforma auditável | R$1.000-3.000/mês |
| **Carlos, MSSP** (gerencia 20+ clientes) | Precisa escalar sem aumentar equipe | Multi-tenant | R$5.000-15.000/mês |
| **Ana, MSP** (revende TI) | Quer agregar valor | White-label | R$2.000-8.000/mês |

---

## 3. Diferenciais Competitivos

| Diferencial | SOC V2.0 | Concorrentes |
|------------|----------|-------------|
| Custo operacional | ~R$100/mês (VM) | ~$2.000-10.000/mês |
| Dependências | 5 libs | 50-200+ dependências |
| Decisões de segurança | **100% determinísticas** | IA black-box |
| Stack | Go + Python stdlib | Java (Elastic), Rust (Wazuh) |
| Deploy | `systemd` (Debian) | Docker/K8s obrigatório |
| Approval gate | Nativo | Inexistente ou add-on |
| Tempo de instalação | ~1 hora (script) | ~1-3 dias |

---

## 4. Modelo de Negócio Recomendado

### Open Core (Híbrido)

```
┌─────────────────────────────────────────────┐
│               SOC V2.0                      │
├──────────────────────┬──────────────────────┤
│  COMMUNITY EDITION   │  ENTERPRISE EDITION  │
│  (GitHub, grátis)    │  (licenciado)        │
├──────────────────────┼──────────────────────┤
│ Agent Go             │ + Multi-tenant       │
│ Core API             │ + RBAC avançado      │
│ Engine Python        │ + Compliance reports │
│ 12 regras Sigma      │ + 100+ regras        │
│ OpenSearch local     │ + Managed Cloud      │
│ Playbooks básicos    │ + SOAR avançado      │
│ CLI apenas           │ + Dashboard web      │
│                      │ + Suporte 24/7       │
│                      │ + Treinamento        │
│                      │ + Certificação       │
└──────────────────────┴──────────────────────┘
```

### Fontes de Receita

| Fonte | Estimativa |
|-------|-----------|
| Suporte Enterprise | R$500-2.000/mês |
| Treinamento | R$2.000-5.000/treinamento |
| Consultoria de implantação | R$5.000-15.000/projeto |
| Marketplace de regras | R$50-200/regra |
| Marketplace de agentes IA | R$100-500/mês |
| Certificação | R$500-1.000/prova |

---

## 5. Estratégia Go-to-Market

### Fase 1: Open Source (Primeiros 6 meses)
- GitHub público com README forte
- `demo.sh` que sobe tudo em 5 min
- 3 casos de uso documentados
- Post no LinkedIn / Twitter / Reddit (r/netsec, r/blueteamsec)

### Fase 2: Comunidade (6-12 meses)
- Discord/Slack para community
- Contribuições via PRs
- Bug bounty simbólico
- 2-3 empresas piloto (grátis em troca de feedback)

### Fase 3: Monetização (12-18 meses)
- Enterprise Edition com suporte
- Primeiros 5 clientes pagantes
- Partner program (MSPs/MSSPs)

---

## 6. Concorrência Direta

| Concorrente | Força | Fraqueza | Nossa vantagem |
|-------------|-------|----------|---------------|
| **Wazuh** | Maduro, 10k+ estrelas | Pesado (4GB RAM+), depende de Elastic | Leve, deploy simples |
| **Security Onion** | Completo (Suricata+Zeek+Wazuh) | Complexo, 16GB RAM+ | Minimalista |
| **LimaCharlie** | SaaS, EDR+NDR | $5/endpoint/mês | Self-hosted, sem custo recorrente |
| **Prelude Operator** | Open source, Sigma | Imaturo, 500 estrelas | Determinístico, approval gate |
| **UTMStack** | All-in-one | Caro (~$2.000/mês), complexo | Leve, acessível |

---

## 7. KPIs de Produto

| KPI | Meta 6 meses | Meta 12 meses |
|-----|-------------|--------------|
| GitHub stars | 100 | 1.000 |
| Downloads | 500 | 5.000 |
| Clientes Enterprise | 0 | 5 |
| Receita recorrente | R$0 | R$10k/mês |
| Regras Sigma | 50 | 200+ |
| Agentes deployados | 10 | 500 |
| Tempo de instalação | <30 min | <15 min |
