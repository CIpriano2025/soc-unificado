---
name: sigma-rules
description: Use when creating, validating, or deploying Sigma detection rules for the SOC V2.0 detection engine. Covers rule format, testing, and deployment to the Debian server.
---

# Sigma Rules — SOC V2.0

## Rule Format
All rules follow Sigma specification 1.0. Rules go in `automation-python/rules/`.

```yaml
title: Rule Name
id: uuid-v4
status: experimental | test | stable
description: What this rule detects
author: SOC V2.0
date: YYYY-MM-DD
tags:
  - attack.txxxx
  - attack.tactic_name
logsource:
  product: linux
  service: syslog
detection:
  selection:
    field|contains|re: value
  condition: selection
falsepositives:
  - Legitimate activity
level: low | medium | high | critical
```

## Rule Lifecycle
1. **Experimental**: New rule, unproven. Monitor for FPs.
2. **Test**: Rule passes synthetic tests. Document known FPs.
3. **Stable**: Rule active in production. Low FP rate.

## Deployment
```
sftp_write(connectionId, "/opt/soc/rules/my_rule.yml", "<rule content>")
ssh_exec(connectionId, "systemctl restart soc-detection")
```

## Safety Rules
1. NUNCA use IA/LLM para decidir se um alerta deve ser gerado — matching 100% determinístico
2. NUNCA modifique regras em produção sem passar pelo laboratório (Nível 1)
3. NUNCA execute deploy sem approval do Arquiteto
4. NUNCA delete logs ou evidências de alertas
5. Toda regra nova deve ter `falsepositives` documentado antes de ir para produção
6. Toda regra destrutiva (ex: bloquear IP) requer approval gate explícito

## Proibições
- NUNCA usar `eval`, `exec`, `__import__` inline nos playbooks
- NUNCA hardcodar credenciais em regras Sigma ou playbooks
- NUNCA usar LLM para tomar decisões de bloqueio/isolamento

## Validation Checklist
- [ ] Uses ECS field names (process.executable, not Image)
- [ ] Has unique UUID
- [ ] Has `level` field
- [ ] Has `falsepositives`
- [ ] Detection logic is deterministic (no AI/ML)
- [ ] `condition` is explicit
