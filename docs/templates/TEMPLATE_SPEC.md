# TEMPLATE DE SPEC — SOC V2.0

> Toda feature nova deve seguir o ciclo SDD do AGENTS.md.
> Copie este template para `docs/specs/<feature>.md` e preencha.

---

## 1. IDENTIFICAÇÃO

| Campo | Valor |
|-------|-------|
| **Nome** | Nome curto da feature |
| **Solicitante** | Quem pediu |
| **Prioridade** | critical / high / medium / low |
| **Depende de** | Outras specs ou módulos |
| **Status** | draft / spec / plan / tasks / implement / validate / done |

---

## 2. ESPECIFICAÇÃO (Specify)

### 2.1 Objetivo
O que esta feature faz. Para quem é. Qual problema resolve.

### 2.2 Requisitos Funcionais
- RF1. ...
- RF2. ...

### 2.3 Requisitos Não-Funcionais
- RNF1. Performance: ...
- RNF2. Segurança: ...
- RNF3. Compatibilidade: ...

### 2.4 Cenários de Uso
- **Cenário 1 (feliz):** ...
- **Cenário 2 (erro):** ...
- **Cenário 3 (edge case):** ...

### 2.5 Critérios de Aceitação
- [ ] CA1. ...
- [ ] CA2. ...

### 2.6 Fora de Escopo
O que NÃO será implementado nesta versão.

---

## 3. ESCLARECIMENTOS (Clarify)

Ambiguidades removidas, decisões tomadas durante a especificação.

- Dúvida: ... → Decisão: ...
- Dúvida: ... → Decisão: ...

---

## 4. PLANO TÉCNICO (Plan)

### 4.1 Arquitetura
- Módulos afetados
- Fluxo de dados (entrada → processo → saída)
- Contratos de API alterados

### 4.2 Schema
Campos novos ou alterados em JSON/structs.

### 4.3 Constraints Técnicas
- Linguagem obrigatória (Go/Python conforme stack)
- Dependências permitidas (stdlib preferencialmente)
- Tratamento de erros obrigatório

---

## 5. TAREFAS (Tasks)

| # | Tarefa | Esforço | Depende | Status |
|---|--------|---------|---------|--------|
| 1 | ... | small/med/large | — | pending |
| 2 | ... | small/med/large | #1 | pending |

---

## 6. VALIDAÇÃO (Validate)

- [ ] Compila/build sem erros
- [ ] Lint sem warnings
- [ ] Testes unitários passando
- [ ] Logs em JSON estruturado
- [ ] Erros tratados explicitamente
- [ ] Nenhuma credencial exposta
- [ ] CHANGELOG atualizado
- [ ] AGENT.md do módulo atualizado (se necessário)
