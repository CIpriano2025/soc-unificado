# Rule Lifecycle Manager - Ciclo de Vida de Regras de Detecção

## Os 3 Níveis de Validação

### Nível 1 — Laboratório (Validação Técnica)
Antes de qualquer regra ir para produção:
- [ ] A regra compila/sem erro de sintaxe
- [ ] O playbook associado funciona
- [ ] Não quebra o pipeline de dados
- **Se falhar aqui, não avança.**

### Nível 2 — Produção (Modo Observação)
Regra processa eventos normalmente mas:
- Registra internamente se teria disparado
- **Não gera alertas**
- **Não executa playbooks**
- Métricas coletadas após período:
  - Quantas vezes teria disparado
  - Verdadeiros positivos estimados
  - Falsos positivos estimados
  - Impacto no desempenho

### Nível 3 — Produção (Modo Ativo)
- Gera alertas reais
- Pode acionar playbooks (conforme política)
- Monitoramento contínuo obrigatório

## Ciclo de Vida da Regra
```
Nova → Laboratório → Produção (Observação) → Produção (Ativa) → Monitoramento → Aposentadoria/Revisão
```

## Attack Simulation Engine (Testes Sintéticos)
Injetar eventos controlados em produção para verificar o pipeline:
- Evento Sysmon de teste
- IOC fictício reservado para testes
- Alerta marcado como "TEST"
- Verifica: agente → coleta → correlação → notificação
- Non-intrusivo (não simula malware, apenas exercita o fluxo)

## Combinação Ideal
1. **Laboratório** → valida a regra tecnicamente
2. **Produção (Observação)** → mede comportamento real
3. **Testes sintéticos em produção** → confirma pipeline contínuo

---

*Este documento descreve melhorias planejadas para implementação futura no módulo detection/.*
