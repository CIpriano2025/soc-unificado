# Riscos e Oportunidades

> **Papéis envolvidos:** CISO, CTO, Consultor Enterprise B2B

---

## 1. Matriz de Riscos

### Risco 1: OpenSearch sem segurança (CRÍTICO)

| Campo | Valor |
|-------|-------|
| Descrição | OpenSearch exposto sem auth em `plugins.security.disabled: true` |
| Probabilidade | Alta (qualquer processo na rede pode acessar) |
| Impacto | **Crítico** (exfiltração de logs, injeção de alertas falsos) |
| Mitigação | Habilitar security OU restringir por UFW |
| Prazo | **Imediato** |

### Risco 2: Perda de Acesso ao Servidor (ALTO)

| Campo | Valor |
|-------|-------|
| Descrição | `nmcli con down` ou restart de rede sem fallback |
| Probabilidade | Baixa (protocolo já existe) |
| Impacto | **Crítico** (servidor inacessível) |
| Mitigação | Protocolo já documentado em DIRETRIZES.md |
| Prazo | Monitorado continuamente |

### Risco 3: Sem CI/CD (ALTO)

| Campo | Valor |
|-------|-------|
| Descrição | Build, teste, deploy são manuais |
| Probabilidade | Alta (já está acontecendo) |
| Impacto | **Alto** (erro humano em deploy, sem rastreabilidade) |
| Mitigação | GitHub Actions na semana 2 do roadmap |
| Prazo | **Curto prazo** |

### Risco 4: Dependência de uma Pessoa (ALTO)

| Campo | Valor |
|-------|-------|
| Descrição | Projeto tem 1 desenvolvedor (Arquiteto) |
| Probabilidade | Alta (já é a realidade) |
| Impacto | Bus factor = 1. Se o Arquiteto parar, projeto morre |
| Mitigação | Documentação completa + código legível + comunidade |
| Prazo | **Contínuo** |

### Risco 5: Falsos Positivos em Regras Sigma (MÉDIO)

| Campo | Valor |
|-------|-------|
| Descrição | Regras muito genéricas disparam alertas demais |
| Probabilidade | Média (regras são simples, sem contexto) |
| Impacto | **Médio** (analista ignorando alertas) |
| Mitigação | Lifecycle de 3 níveis (Experimental → Test → Stable) |
| Prazo | **Contínuo** |

### Risco 6: Vector como SPOF (MÉDIO)

| Campo | Valor |
|-------|-------|
| Descrição | Se Vector cai, pipeline inteiro para |
| Probabilidade | Baixa (Vector é estável) |
| Impacto | **Alto** (logs não chegam ao OpenSearch) |
| Mitigação | Buffer no Agent tolera falhas temporárias |
| Prazo | **Já mitigado** |

### Risco 7: App Mobile sem Build (MÉDIO)

| Campo | Valor |
|-------|-------|
| Descrição | Código Flutter criado, mas SDK não disponível |
| Probabilidade | Alta (SDK não instalado, sem previsão) |
| Impacto | **Médio** (sem mobile para MVP) |
| Mitigação | Migrar para Kotlin/Compose (stack já instalado) |
| Prazo | Semana 4 |

### Risco 8: Compliance LGPD (MÉDIO)

| Campo | Valor |
|-------|-------|
| Descrição | Logs podem conter dados pessoais sem anonimização |
| Probabilidade | Alta (logs de SSH contêm IPs, usuários) |
| Impacto | **Médio** (multas, exposição) |
| Mitigação | Política de retenção (ILM: 7 dias) + anonimização em produção |
| Prazo | **Mês 3** |

---

## 2. Oportunidades de Inovação

### Oportunidade 1: "SOC sem IA" como Diferencial

**Tese:** Em 2026, o mercado está saturado de "SOC com IA". CrowdStrike, Microsoft, Google, todos usam IA para decisões de segurança. O caso Falcon 2024 (atualização defeituosa que derrubou 8,5M de Windows) gerou desconfiança.

**SOC V2.0 pode ser o "SOC que você pode confiar"** — 100% determinístico, código auditável, sem black boxes.

**Ação:** Fazer deste o posicionamento central de marketing.

### Oportunidade 2: MSP/MSSP White-Label

**Tese:** MSPs brasileiros (500+) precisam oferecer SOC para seus clientes, mas não podem pagar Splunk/CrowdStrike. Um SOC white-label, leve, que roda na própria estrutura do MSP, é um mercado enorme.

**Ação:** Priorizar multi-tenancy e API first no roadmap.

### Oportunidade 3: Compliance Automatizado (LGPD)

**Tese:** LGPD exige que empresas mantenham logs de acesso por 6 meses, com rastreabilidade de quem acessou o quê. A maioria das PMEs não faz isso porque é caro/complexo.

**SOC V2.0 pode oferecer "LGPD Compliance Pack"** — relatórios prontos, retenção configurável, trilha de auditoria.

**Ação:** Incluir no roadmap de meses 2-3.

### Oportunidade 4: Integração com Sistemas Brasileiros

**Tese:** Nenhum SOC internacional integra com sistemas brasileiros (SEFAZ, e-Social, DCTFWeb). Um SOC que monitora tentativas de acesso a estes sistemas é um nicho forte.

**Ação:** Criar regras Sigma específicas para sistemas brasileiros.

### Oportunidade 5: CLI-first + API-first

**Tese:** O público-alvo (devs, MSPs, sysadmins) prefere CLI a GUI. Um SOC que se configura via `socctl` (CLI) é mais apreciado que um com dashboard complexo.

**Ação:** Manter CLI como interface primária. Dashboard web é bônus.

---

## 3. Riscos do Roadmap

| Risco | Impacto no Roadmap | Mitigação |
|-------|-------------------|-----------|
| Flutter SDK nunca instalado | App mobile não sai | Migrar para Kotlin/Compose |
| Wazuh ou similar fica mais leve | Perdemos diferencial de leveza | Manter determinismo como diferencial |
| Cliente enterprise exige EDR | Precisamos de Velociraptor | Integração já no roadmap |
| Desenvolvedor único adoece | Projeto para | Documentar + recrutar contribuidores |
| Surge concorrente similar no GitHub | Corrida por features | Focar em qualidade, não velocidade |
