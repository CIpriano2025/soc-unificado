# Diagnóstico de Branding e Marketing

> **Papéis envolvidos:** Consultor de Branding, Consultor de Marketing para Produtos de Cibersegurança, Consultor de Go-to-Market

---

## 1. Análise de Nome: "SOC V2.0"

### Problemas

| Problema | Impacto |
|----------|---------|
| **Genérico** — "SOC V2.0" é descritivo, não memorável | Difícil de searchar, SEO baixo |
| **"V2.0"** — soa como update, não como produto novo | Transmite "versão", não "solução" |
| **Nomes iguais** — dezenas de projetos se chamam "SOC" | Zero diferenciação |
| **Sem identidade** — não conta uma história | Marca sem personalidade |

### Sugestões de Rebranding

| Nome | Vantagem | Desvantagem | SEO |
|------|----------|-------------|-----|
| **Sentinela** | Memorável, português, remete a vigilância | Pode conflitar com Sentinel (Microsoft) | Médio |
| **Vigia** | Curto (4 letras!), fácil de lembrar | Muito genérico | Baixo |
| **Watchtower** | Inglês, internacional, forte | Já usado (Watchtower docker) | Médio |
| **Lynx SOC** | Animal felino = visão aguçada, curto | "Lynx" é nome de browser? | Bom |
| **Aegis** | Mitologia grega = escudo de proteção | Já usado em vários produtos | Ruim |
| **Keen** | Esperto, afiado, curto (4 letras) | Muito genérico | Bom |
| **Kernel SOC** | "Kernel" = núcleo, essencial | Técnico demais para PMEs | Bom |
| **Minimal SOC** | Descritivo + diferencial | Não é muito sexy | Médio |

### Recomendação do Conselho

**Opção 1 — "Keen Security":**
- Curto, fácil de lembrar, domínio disponível (keen.security ou keensoc.io)
- "Keen" = esperto, afiado, entusiasmado
- Alinhado com o diferencial: leve, rápido, determinístico
- Nome do CLI: `keen` (ex: `keen deploy`, `keen alerts`)

**Opção 2 — "Lynx":**
- Felino conhecido por visão aguçada — perfeito para SIEM
- Nome curto, fácil de lembrar, pronunciável em qualquer idioma
- Logo facilmente desenhável (cabeça de lince)
- Domínios: lynx.soc, lynxsecurity.io

---

## 2. Arquitetura de Marca

```
KEEN
├── Keen Agent       (coletor Go)
├── Keen Core        (API Go)
├── Keen Engine      (detecção Python)
├── Keen Playbook    (automação Python)
├── Keen Lens        (dashboard/mobile)
└── Keen Pipeline    (Vector)
```

---

## 3. Identidade Visual

### Paleta de Cores (Sugerida)

| Cor | Hex | Uso |
|-----|-----|-----|
| Preto | `#0D0D0D` | Background (dark theme) |
| Verde limão | `#39FF14` | Alertas, destaques, "ligado" |
| Laranja | `#FF6B35` | Avisos, pending |
| Vermelho | `#E63946` | Critical, bloqueios |
| Cinza | `#6C757D` | Texto secundário |

### Logo
- Símbolo: Olho de lince (estilizado, geométrico, linhas finas)
- Tipografia: JetBrains Mono (técnica, monoespaçada, grátis)

---

## 4. Estratégia de Marketing

### 4.1 Conteúdo Técnico (Topo do Funil)

| Conteúdo | Canal | Frequência |
|----------|-------|-----------|
| "Como montar um SOC por R$100/mês" | Blog, LinkedIn, YouTube | 1x/semana (mês 1-3) |
| "SOC V2.0 vs Wazuh: Comparativo real" | Blog, Reddit r/netsec | 1x (mês 2) |
| "Por que IA não deveria decidir bloqueios" | LinkedIn (artigo), Twitter | 1x (mês 2) |
| Demo: "Instale um SOC em 5 minutos" | YouTube (3 min) | 1x (mês 1) |
| "12 regras Sigma para proteger sua PME" | Blog, dev.to | 1x (mês 1) |

### 4.2 Canais

| Canal | Prioridade | Estratégia |
|-------|-----------|-----------|
| **GitHub** | 🔴 Crítico | README impecável, demo.sh, docs, issues bem cuidadas |
| **LinkedIn** | 🟡 Médio | Artigos técnicos do arquiteto, posts de release |
| **Reddit** | 🟡 Médio | r/netsec, r/blueteamsec, r/selfhosted |
| **YouTube** | 🟢 Baixo | Demos curtas (2-3 min), sem edição complexa |
| **DEF CON / BSides** | 🟢 Baixo | Após produto estável, palestra de 30 min |

### 4.3 Eventos

| Evento | Quando | Formato |
|--------|--------|---------|
| BSides Brasília | Q3 2026 | Lightning talk (15 min) |
| DEF CON Demo Labs | Q3 2026 | Demo ao vivo |
| OWASP Chapter local | Q3-Q4 2026 | Meetup técnico |
| H2HC (Hackers to Hackers) | Q4 2026 | Palestra técnica |

---

## 5. GitHub Presence

### README Checklist

- [ ] Shields.io badges (build, tests, license, stars)
- [ ] Screenshot do dashboard (OU animação ASCII)
- [ ] `curl -sSL https://keensoc.io/install.sh | bash` — instalação em 1 comando
- [ ] 3 casos de uso: PME, MSSP, DevSecOps
- [ ] Comparação honesta com concorrentes
- [ ] Roadmap público
- [ ] CONTRIBUTING.md
- [ ] CODE_OF_CONDUCT.md
- [ ] SECURITY.md (como reportar vulnerabilidades)

---

## 6. Landing Page (keensoc.io)

```
Header:
  Logo | Product | Docs | Blog | GitHub | Download

Hero:
  "Seu SOC em 5 minutos. Sem Docker. Sem IA. Sem desculpas."
  [Download] [View on GitHub]

Features (3 cards):
  ⚡ Leve: 150MB em pico
  🔒 Determinístico: IA nunca decide bloqueios
  🚀 Simples: systemd install em 1 comando

Tech Stack:
  Go | Python | Vector | OpenSearch

Pricing:
  Community: Free (GitHub)
  Enterprise: Contact us

Footer:
  GitHub | Twitter | LinkedIn | Docs
```
