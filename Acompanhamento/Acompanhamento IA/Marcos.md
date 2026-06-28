---
tags: [soc-v2, acompanhamento, roadmap]
atualizado: 2026-06-27
---

# Roadmap e Marcos — SOC V2.0

## Marcos Concluídos

| Marco | Data | Entrega |
|---|---|---|
| Debian 13 formatado | 2026-06-27 | IP 192.168.2.30, SSH key, sudo |
| Toolchain instalada | 2026-06-27 | Go 1.26.4, Python 3.13.5, pip/venv |
| Core API Go | 2026-06-27 | CRUD alertas, auth Bearer, actions, systemd |
| Agent Go | 2026-06-27 | Coleta syslog, POST para Vector, systemd |
| Vector pipeline | 2026-06-27 | HTTP source :8080, sinks: console + file + API |
| Pipeline completo | 2026-06-27 | syslog → Agent → Vector → Engine → API |
| Detection Engine Python | 2026-06-27 | Regras YAML determinísticas, tail file, systemd |
| Regra ssh_brute_force | 2026-06-27 | Detecta "Failed password" em sshd |
| ADR 007 | 2026-06-27 | Validação prévia de dependências no DOD |
| codedev-mcp removido | 2026-06-27 | Incompatível com Windows |

## Próximos Marcos

### Fase 2 — Motor de Detecção (em progresso)

| Item | Esforço | Prioridade |
|---|---|---|
| Mais regras Sigma (sudo, cron, auth) | Pequeno | 🔴 Alta |
| OpenSearch para armazenamento histórico | Médio | 🟡 Média |
| Correlação com Redis | Médio | 🟡 Média |
| Playbooks (bloqueio IP, isolamento) | Grande | 🟢 Baixa |

### Fase 3 — App Mobile

| Item | Esforço |
|---|---|
| Projeto Flutter base | Pequeno |
| Login + listagem de alertas | Médio |
| Detalhe + ações | Médio |
| Notificações push | Grande |

## Timeline Visual

```
2026-06                      2026-07
├────────────────────────────┼────────────────────────────┤
▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
↑                            ↑
Fase 1 completa              Fase 2 (detecção + correlação)
Pipeline MVP entregue        Playbooks + App início
