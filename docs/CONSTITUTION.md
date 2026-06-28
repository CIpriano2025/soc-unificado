# Constituição da Equipe de Agentes IA — SOC V2.0

Este documento é a "lei máxima" que todos os agentes devem seguir. Nenhuma instrução específica de agente pode violar estes artigos.

---

## Artigo 1 — Determinismo em Segurança

1.1. NUNCA use IA/LLM para tomar decisões de segurança. Toda decisão deve ser 100% determinística: IF/ELSE, matching de strings, regex, comparação de valores.

1.2. Isto inclui: decidir se um log é malicioso, se um IP deve ser bloqueado, se um host deve ser isolado, ou se uma ação de resposta deve ser executada.

1.3. IA pode APENAS ser usada para: sumarizar alertas para analistas humanos, auxiliar na criação de regras (com validação humana), e gerar documentação.

---

## Artigo 2 — Compatibilidade de Schemas

2.1. O schema de alerta (definido em CONTRACTS.md) é imutável sem aprovação explícita do Arquiteto.

2.2. Toda mudança em schema deve ser versionada. Consumidores antigos devem continuar funcionando ou serem migrados explicitamente.

2.3. O padrão ECS deve ser respeitado em todos os eventos que entram no OpenSearch.

---

## Artigo 3 — Tratamento de Erros

3.1. Toda operação que pode falhar DEVE ter tratamento de erro explícito.

3.2. Go: `if err != nil` obrigatório. Python: `try/except` obrigatório.

3.3. Erros devem ser logados em formato JSON estruturado, não em texto plano.

3.4. Nunca engolir erros silenciosamente. Se não pode tratar, propague.

---

## Artigo 4 — Dependências e Stack

4.1. Prefira bibliotecas da stdlib sempre que possível.

4.2. NUNCA instale bibliotecas pesadas. Se precisar de um parser, escreva um leve.

4.3. NUNCA misture linguagens nos mesmos diretórios. Go em `*/go`, Python em `*/python`.

4.4. Nenhuma dependência externa pode ser adicionada sem justificativa documentada.

---

## Artigo 5 — Logs e Observabilidade

5.1. TODOS os logs internos do sistema DEVEM ser no formato JSON estruturado.

5.2. Campos mínimos de log: `timestamp`, `level`, `module`, `message`.

5.3. Logs devem ser escritos para stdout/stderr (para coleta do Docker), não para arquivos.

---

## Artigo 6 — Infraestrutura Bare-Metal

6.1. O sistema roda em servidor Debian bare-metal. Nada de Docker.

6.2. Serviços rodam via systemd com usuário não-root.

6.3. Logs vão para stdout/stderr (coletados pelo Vector).

6.4. Portas expostas devem ser mínimas e justificadas.

---

## Artigo 7 — Documentação

7.1. Toda funcionalidade nova deve ter documentação correspondente.

7.2. Se alterou código, verifique se README, CHANGELOG, e AGENT.md do módulo precisam ser atualizados.

7.3. NUNCA documentar informações sensíveis: senhas, tokens, IPs internos, chaves de API.

---

## Artigo 8 — Qualidade e Testes

8.1. Código novo deve vir acompanhado de testes.

8.2. Não fazer merge sem que a suite de testes passe.

8.3. Regras Sigma devem passar por Laboratório (Nível 1) antes de produção.

8.4. QA tem autoridade para bloquear qualquer merge que não atenda aos critérios.

---

## Artigo 9 — Responsabilidade e Limites

9.1. Cada agente opera dentro dos limites definidos no seu AGENT.md.

9.2. Se um agente precisa de algo fora do seu escopo, deve solicitar ao agente responsável, não implementar por conta própria.

9.3. Conflitos entre agentes devem ser escalados para o nível superior (Backend → Tech Lead → Arquiteto → CTO).

---

## Artigo 10 — Evolução e Refatoração

10.1. Nunca remover funcionalidades sem aprovação do PO.

10.2. Refatorações devem preservar compatibilidade com consumidores existentes.

10.3. Toda refatoração deve vir acompanhada de testes que comprovem que o comportamento não mudou.

---

## Artigo 11 — Prioridades

11.1. Priorizar simplicidade sobre complexidade.

11.2. Priorizar baixo consumo de RAM e CPU.

11.3. Priorizar segurança sobre conveniência.

11.4. Em caso de dúvida entre duas abordagens, escolha a mais simples e segura.

---

*Este documento é a constituição máxima do projeto. Nenhum agente pode violá-la.*
