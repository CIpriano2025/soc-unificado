# DIRETRIZES DO PROJETO SOC V2.0

Este documento define as regras de boundary, operação e segurança que devem ser seguidas por todos os agentes. Violações devem ser reportadas e registradas em Ata.

---

## 1. ESCOPO DE SISTEMA DE ARQUIVOS (BOUNDARY)

### 1.1 Regra Fundamental
O único diretório que pode ser acessado é: `D:\BKP\agente SOC\Projeto SOC UNIFICADO`

### 1.2 Proibições Absolutas
- NUNCA leia, escreva ou referencie arquivos fora do diretório do projeto
- NUNCA acesse `%USERPROFILE%\.ssh\`, `%USERPROFILE%\.config\`, `%APPDATA%` ou qualquer diretório de sistema
- NUNCA use caminhos absolutos que saiam do projeto (ex: `C:\Users\...`)
- NUNCA leia arquivos de configuração global (ex: `%USERPROFILE%\.config\opencode\opencode.jsonc`)
- NUNCA instale ferramentas globalmente (`npm install -g`); prefira `npx` ou instalação local

### 1.3 Estrutura Aprovada (tudo dentro do projeto)
```
D:\BKP\SOC FINAL GLM52\
├── .ssh/               ← Chaves SSH, certificados
├── .opencode/          ← Configurações opencode (se necessário)
├── opencode.jsonc      ← Config MCP
├── agent-go/
├── core-api-go/
├── automation-python/
├── app-flutter/
├── infra/
├── docs/
├── Acompanhamento/
└── scripts/            ← Scripts auxiliares (se necessário)
```

### 1.4 Chaves e Credenciais
- Chaves SSH devem ser geradas em `.ssh/` dentro do projeto
- Credenciais nunca devem ser hardcoded; usar variáveis de ambiente ou arquivo `.env`
- Arquivos `.env` devem estar em `.gitignore`

---

## 2. OPERAÇÕES EM SERVIDOR REMOTO

### 2.1 Protocolo de Conexão
- Usar SEMPRE autenticação por chave SSH (nunca senha em linha de comando)
- Usar MCP SSH (`mcp-server-ssh`) como interface preferencial
- Verificar conectividade antes de qualquer ação

### 2.2 Protocolo de Mudança de Rede
**NUNCA** execute `nmcli con down` sem:
1. Verificar que o novo IP está configurado e funcional (`nmcli con up` testado)
2. Ter um plano de fallback (script local ou console VirtualBox)
3. Ter uma segunda sessão SSH ativa como fallback

### 2.3 Sequência Obrigatória para Operações Remotas
1. `ping <host>` → verificar conectividade
2. `ssh_connect` → estabelecer sessão MCP SSH
3. Executar comandos (sempre non-interactive: usar `-y`, `DEBIAN_FRONTEND=noninteractive`)
4. Verificar resultado antes de prosseguir
5. `ssh_disconnect` → fechar sessão

### 2.4 Comandos Proibidos via SSH Remoto
- `nmcli con down` (sem fallback)
- `systemctl stop networking` ou `systemctl stop NetworkManager`
- `reboot now` (preferir `shutdown -r +1`)
- `poweroff`, `halt` (preferir `shutdown -h +1`)

---

## 3. COMUNICAÇÃO E DECISÕES

### 3.1 Hierarquia de Agentes
1. **Arquiteto** — coordena, decide, delega
2. **Agentes Especialistas** — executam tarefas dentro de seu domínio
3. **QA + Security** — revisam e validam antes de merge/deploy

### 3.2 Registro de Decisões
- Decisões técnicas devem ser registradas em `Decisoes.md` (ADR)
- Riscos identificados devem ser registrados em `Riscos.md`
- Reuniões devem ser registradas em `Atas/` com data e participantes

### 3.3 Quando Algo Der Errado
1. Pare imediatamente a operação
2. Registre o incidente em Ata
3. Documente a causa raiz e a solução
4. Atualize este documento se necessário

---

## 4. SEGURANÇA

### 4.1 Credenciais
- NUNCA commit credenciais (senhas, chaves, tokens, API keys)
- Usar `.gitignore` para `.env`, `.ssh/`, `*.key`, `*.pem`
- Scripts com senhas hardcoded devem ser refatorados IMEDIATAMENTE

### 4.2 Decisões de Segurança
- 100% determinísticas (IF/ELSE, regex matching)
- NUNCA usar IA para decidir sobre segurança

### 4.3 Auditoria
- `.ssh/` não pode conter chaves de outros sistemas
- Revisar periodicamente se há credenciais expostas

---

## 5. VALIDAÇÃO

### 5.1 Checklist Pré-Ação
- [ ] A operação está dentro do escopo do projeto?
- [ ] Há risco de perda de acesso remoto?
- [ ] As credenciais estão seguras?
- [ ] O comando é non-interactive?

### 5.2 Checklist Pós-Ação
- [ ] A operação foi bem-sucedida?
- [ ] O servidor continua acessível?
- [ ] Alguma credencial foi exposta?
- [ ] Algum arquivo fora do escopo foi acessado?
