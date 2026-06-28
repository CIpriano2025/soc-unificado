# Log Detecção & Playbooks

> Registro de atividades do Squad Detecção. Fuso: America/Porto_Velho (UTC-4).
> Formato: `YYYY-MM-DD HH:MM - Tarefa | Resultado`

---

## 2026-06-27

| Hora | Tarefa | Resultado |
|------|--------|-----------|
| 18:22 | Criar detection/lokireader.py — Loki reader com polling query_range | stdlib only, bookmark em nanossegundos |
| 18:28 | engine.py: --source loki adicionado (substitui --source opensearch) | 51 testes Python passando |
| 18:30 | Pipeline testado: 7 regras + 1 correlação via Loki | Detection rodando com 12.6MB RAM |
