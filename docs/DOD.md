# Definition of Done — SOC V2.0

Critérios objetivos que determinam quando uma tarefa está completa.

---

## Para Código Novo (Go, Python, Dart)

- [ ] Compila/build sem erros
  - Go: `go build ./...`
  - Python: `python -m py_compile`
  - Flutter: `flutter analyze`
- [ ] Lint sem warnings
  - Go: `go vet ./...` ou `golangci-lint`
  - Python: `ruff` ou `flake8`
  - Flutter: `dart analyze`
- [ ] Testes unitários passando
  - Mínimo 1 teste por função pública
- [ ] Logs em formato JSON estruturado
- [ ] Erros tratados explicitamente (Go: `if err != nil`, Python: `try/except`)
- [ ] Nenhuma dependência externa adicionada sem justificativa
- [ ] AGENT.md do módulo atualizado (se houver mudança de responsabilidade)
- [ ] CHANGELOG.md atualizado com entry descritiva

---

---



## Para Mudança em Schema / Contrato

- [ ] Aprovado pelo Arquiteto
- [ ] CONTRACTS.md atualizado
- [ ] Versão do contrato incrementada (se breaking change)
- [ ] Todos os consumidores do schema notificados/atualizados
- [ ] Testes de compatibilidade passando

---

## Para Regra Sigma

- [ ] Sintaxe validada: `sigma check rule.yml`
- [ ] MITRE ATT&CK ID mapeado
- [ ] Severidade definida com justificativa
- [ ] Falsos positivos conhecidos documentados
- [ ] Testada em Laboratório (Nível 1)
- [ ] Playbook associado (se aplicável) testado

---

## Para Playbook

- [ ] Código executável sem erros
- [ ] Passo de rollback documentado
- [ ] Ação destrutiva requer aprovação explícita (conforme política)
- [ ] Resultado registrado no OpenSearch
- [ ] Notificação enviada à Core API

---

## Para Infraestrutura / Pipeline

- [ ] Deploy bare-metal: todos os serviços instalados via systemd
- [ ] OpenSearch healthcheck: `curl localhost:9200` → 200
- [ ] Vector healthcheck: `curl localhost:8686/health` → 200 (se configurado)
- [ ] Log de teste chega no OpenSearch via pipeline completo
- [ ] Nenhum secret hardcoded no docker-compose ou configs

---

## Para Documentação

- [ ] README reflete estado atual do projeto
- [ ] CHANGELOG atualizado
- [ ] AGENT.md revisados e consistentes
- [ ] Nenhuma informação sensível exposta
- [ ] Diagramas atualizados (se houver)

---

## Para MCP / Dependência Externa

- [ ] Validado no ambiente-alvo antes de configurar (Windows/Linux)
- [ ] ADR registrado no Decisoes.md com: decisão, alternativas, riscos conhecidos
- [ ] Nenhum MCP que dependa de comandos Unix (find, grep) em ambiente Windows
- [ ] Nenhuma dependência adicionada sem justificativa documentada

---

## Regra Geral

Se QUALQUER item do checklist acima não for atendido, a tarefa **NÃO está done**. O item deve ser corrigido ou justificativa documentada antes de prosseguir.
