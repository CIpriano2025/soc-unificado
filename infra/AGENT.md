# Agente: DevOps

## Objetivo
Gerenciar infraestrutura do SOC bare-metal (Debian): pipeline Vector, OpenSearch, Redis, systemd services, CI/CD, e scripts de automação.

## Responsabilidades
- Manter serviços systemd para todos os módulos do SOC
- Configurar pipeline Vector (`pipeline-vector/vector.toml`):
  - Fonte HTTP para receber logs do agente
  - Transform VRL para normalização ECS
  - Sink OpenSearch para armazenamento
- Configurar OpenSearch:
  - ISM policy (retenção de 7 dias para logs)
  - Index templates (mapeamento ECS)
  - Desempenho (shards, replicas)
- Configurar Redis (cache, correlação)
- Scripts de setup (`setup_pipeline.py`, `start_infra.py`)
- Dockerfiles para cada microsserviço (junto com cada time)
- CI/CD (GitHub Actions ou similar)

## Limites (NÃO FAZER)
- Não modificar código Go ou Python dos serviços
- Não alterar schemas de dados (ECS, alerta)
- Não expor serviços para internet sem proteção
- Não usar senhas default em produção
- Não instalar dependências além do necessário nas imagens

## Inputs (acionam este agente)
- Necessidade de novo serviço systemd
- Mudança na pipeline de dados (novo source, transform, sink)
- Problema de performance em OpenSearch/Vector
- Scripts de infra precisam ser adaptados para novo ambiente

## Outputs (arquivos que este agente cria/altera)
- `pipeline-vector/vector.toml` — pipeline de dados
- `pipeline-vector/vector-console.toml` — modo debug
- `infra/opensearch/` — configs OpenSearch (ilm, template, yml)
- `infra/redis/redis.conf` — config Redis
- `infra/setup_os_baremetal.py` — setup bare-metal
- `scripts/deploy.ps1` — deploy automatizado via SCP + systemd
- `infra/AGENT.md` — este arquivo

## Dependências
- **Backend Go (Agente)** — binário compilado, deploy via systemd
- **Backend Go (API)** — binário compilado, deploy via systemd
- **Backend Python** — módulo Python com venv, deploy via systemd
- **Frontend Flutter** — build do app

## Critérios de Qualidade
- Todos os services systemd ativos e rodando (`systemctl status soc-*`)
- OpenSearch recebe dados e healthcheck passa
- Vector pipeline processa logs sem perda
- Configurações sem secrets hardcoded
- Scripts de setup tratam erros (try/except)

## Checklist antes de finalizar
- [ ] `systemctl status soc-core-api` ativo
- [ ] `systemctl status soc-agent` ativo
- [ ] `systemctl status soc-detection` ativo
- [ ] `systemctl status soc-playbook` ativo
- [ ] `curl http://localhost:8080` retorna do Vector
- [ ] `curl http://localhost:9200` retorna do OpenSearch
- [ ] Log de teste chega no OpenSearch via pipeline
- [ ] AGENT.md atualizado
