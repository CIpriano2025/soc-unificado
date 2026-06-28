---
tags: [soc-v2, acompanhamento, ata]
data: 2026-06-27
tipo: extraordinaria
participantes: [Arquiteto, DevOps, Backend Go, Backend API, Automation Python, App Flutter, QA, SOC, Security, Docs]
---

# Ata de Reunião — 27/06/2026

---

## Pauta
1. Retorno do servidor Debian após desconexão acidental
2. Regras de escopo: IA não pode acessar arquivos fora do diretório do projeto
3. Definição do workflow de operações no servidor remoto
4. Estrutura da equipe e responsabilidades
5. Plano de ação para evitar perda de acesso SSH

---

## Discussão

### 1. Incidente de desconexão do servidor (27/06)
- O comando `nmcli con down` foi executado via SSH sem verificar se o novo IP já estava ativo, derrubando a interface de rede remota.
- O servidor ficou inacessível por horas; recuperado apenas via console VirtualBox.
- **Causa raiz:** falta de verificação prévia do estado da conexão antes de alterar configurações de rede.
- **Decisão:** A partir de agora, toda operação de rede remota deve seguir o protocolo definido nas DIRETRIZES.md.

### 2. Regras de Escopo do Projeto
- O diretório `D:\BKP\SOC FINAL GLM52` é o único escopo de trabalho permitido.
- Nenhum arquivo fora deste diretório pode ser lido, escrito, ou referenciado.
- Configurações globais do sistema (ex: `%USERPROFILE%\.config\opencode`) não podem ser acessadas.
- Chaves SSH, certificados e credenciais DEVEM ser gerados dentro do diretório `.ssh/` do projeto.
- **Decisão:** Criar DIRETRIZES.md com regras explícitas de boundary.

### 3. Workflow de Operações Remotas
- Toda operação no servidor Debian deve seguir:
  1. Verificar conectividade (ping/SSH) antes de qualquer alteração
  2. Usar autenticação por chave SSH (já configurada em `.ssh/debian_key`)
  3. Nunca usar `nmcli con down` sem ter um plano de fallback
  4. Para mudanças de rede: criar um script local que pode ser executado em último caso via console
- **Decisão:** Adotar MCP SSH (`mcp-server-ssh`) como única interface para operações remotas.

### 4. Estrutura da Equipe
- A equipe de Agentes é uma **equipe de documentação e planejamento**, não de execução autônoma.
- O Arquiteto (agente principal) coordena e delega tarefas para os demais agentes.
- Nenhum agente tem permissão para executar ações destrutivas sem revisão do Arquiteto.
- Reuniões de equipe devem ser registradas em Atas para rastreabilidade.
- **Decisão:** Reforçar a hierarquia: Arquiteto -> Agentes Especialistas -> Execução.

### 5. Plano de Ação para SSH
- Chave SSH gerada em `.ssh/debian_key` (ed25519)
- Chave pública já instalada no servidor em `~/.ssh/authorized_keys`
- MCP SSH configurado via `opencode.jsonc` no projeto
- Scripts com senha hardcoded devem ser convertidos para usar chave SSH

---

## Ações

| Responsável | Tarefa | Prazo |
|---|---|---|
| @Arquiteto | Criar DIRETRIZES.md com regras de boundary e operação | 2026-06-27 |
| @Arquiteto | Configurar opencode.jsonc com MCP SSH | 2026-06-27 |
| @DevOps | Converter scripts Python para usar chave SSH ao invés de senha | 2026-06-28 |
| @DevOps | Remover senhas hardcoded de setup_pipeline.py e start_infra.py | 2026-06-28 |
| @Todos | Revisar DIRETRIZES.md e confirmar entendimento | 2026-06-28 |
| @Security | Validar que nenhuma credencial está exposta no repositório | 2026-06-28 |

---

## Próxima Reunião

- **Data:** 2026-06-30
- **Pauta sugerida:**
  - Revisão do progresso da Fase 1 (Core API Go)
  - Status da migração dos scripts Python
  - Validação do MCP SSH
