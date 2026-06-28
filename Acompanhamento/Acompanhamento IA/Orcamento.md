---
tags: [soc-v2, acompanhamento, orcamento]
atualizado: 2026-06-27
---

# 💰 Orçamento e Recursos — SOC V2.0

> Acompanhamento de custos, infraestrutura e recursos necessários.

---

## 💻 Infraestrutura (MVP)

| Recurso | Especificação | Custo Estimado | Status |
|---|---|---|---|
| Servidor SOC (Dev) | VM Debian 13, 4 vCPU, 8GB RAM, 50GB SSD | ~R$ 100/mês | 🟢 Em uso |
| OpenSearch | Single-node (dentro do servidor) | Incluso | 🟢 Rodando |
| Redis | In-memory (dentro do servidor) | Incluso | 🟢 Rodando |
| Vector | Pipeline (dentro do servidor) | Incluso | 🟢 Rodando |
| Domínio / DNS | soc.local (ou equivalente) | ~R$ 50/ano | ⏳ Pendente |
| Certificado TLS | Let's Encrypt | Gratuito | ⏳ Pendente |

---

## 💵 Custos de Desenvolvimento

| Recurso | Tipo | Custo |
|---|---|---|
| Desenvolvimento (IA/Agentes) | Automação | Incluso no projeto |
| Infraestrutura Cloud (futuro) | AWS/GCP/Azure | A definir |
| Firebase (notificações push) | Google | Gratuito (até 10k usuários) |

---

## 🧰 Recursos Humanos (Equipe de Agentes)

| Papel | Carga | Cobertura |
|---|---|---|
| Arquiteto | Projeto + revisões | Agente IA |
| Backend Go | Desenvolvimento + manutenção | Agente IA |
| Backend Python | Desenvolvimento + manutenção | Agente IA |
| Frontend Flutter | Desenvolvimento | Agente IA / Terceirizado |
| DevOps | Setup + manutenção | Agente IA |
| QA | Testes + validação | Agente IA |
| Especialista SOC | Regras + playbooks | Humano (domínio) |

---

## 📦 Licenças e Ferramentas

| Ferramenta | Licença | Custo |
|---|---|---|
| OpenSearch | Apache 2.0 | ✅ Gratuito |
| Redis | BSD | ✅ Gratuito |
| Vector | MPL 2.0 | ✅ Gratuito |
| Go | BSD | ✅ Gratuito |
| Python | PSF | ✅ Gratuito |
| Flutter | BSD | ✅ Gratuito |
| Docker | Apache 2.0 | ✅ Gratuito |
| Wazuh (futuro) | GPL 2.0 | ✅ Gratuito |
| Suricata (futuro) | GPL 2.0 | ✅ Gratuito |
| Velociraptor (futuro) | Apache 2.0 | ✅ Gratuito |

---

## 📊 Histórico de Gastos

| Data | Categoria | Descrição | Valor |
|---|---|---|---|
| — | — | Nenhum gasto registrado | — |

---

> [!warning] Custos de produção serão diferentes
> O MVP roda em um único servidor com Docker Compose. Produção exigirá cluster OpenSearch, balanceadores, e possivelmente nuvem.
