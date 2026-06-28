# AGENT.md — automation-python

## Responsabilidade
Motor de detecção, correlação e playbooks. Processa eventos, aplica regras Sigma, correlaciona alertas em janela temporal, e executa ações de resposta (bloqueio de IP, isolamento).

## Limites
- NUNCA usar IA para matching de regras — 100% determinístico
- NUNCA enviar alertas direto ao OpenSearch — sempre via Core API
- NUNCA executar ação destrutiva sem approval gate

## Dependências
- Python stdlib + `pyyaml` (única dependência externa, para parsing de regras Sigma)
- Testes: `python -m pytest`
- Lint: `python -m ruff check .`

## Arquivos-chave
| Arquivo | Função |
|---------|--------|
| `detection/engine.py` | Engine principal — processa eventos, aplica regras, SIGHUP reload |
| `detection/rules_loader.py` | Carrega regras Sigma YAML do diretório `rules/` |
| `detection/alert.py` | Modelos Alert e Host (schema ECS) |
| `correlation/correlator.py` | Correlação temporal in-memory (janela + threshold) |
| `playbooks/runner.py` | Runner de playbooks — poll alertas critical |
| `playbooks/ssh_blocker.py` | Bloqueio de IP via SSH remoto (iptables) |
| `playbooks/winrm_blocker.py` | Bloqueio de IP via WinRM |
| `playbooks/inventory.py` | Inventory — lê hosts.yml |
| `scripts/skill-auditor.py` | Scanner de segurança de skills MCP |
| `scripts/audit-report.py` | Relatório consolidado de linters |

## Regras Sigma
- Diretório: `detection/rules/`
- Formato: Sigma 1.0
- Meta: >10 regras para produção
