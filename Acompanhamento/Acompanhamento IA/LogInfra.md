# Log Infra & Pipeline

> Registro de atividades do Squad Infra. Fuso: America/Porto_Velho (UTC-4).
> Formato: `YYYY-MM-DD HH:MM - Tarefa | Resultado`

---

## 2026-06-27

| Hora | Tarefa | Resultado |
|------|--------|-----------|
| 18:00 | Diagnóstico: OpenSearch consumindo 1.5GB de 3GB RAM | Crítico — RAM livre 151MB |
| 18:10 | Decisão: substituir OpenSearch por Loki | ADR 008 |
| 18:15 | Instalar Loki 3.4.2 + service | loki.service ativo |
| 18:18 | Parar/desabilitar OpenSearch | Liberou RAM |
| 18:20 | Vector: adicionar sink Loki (http://localhost:3100/loki/api/v1/push) | Vector reiniciado |
| 18:25 | Detection engine: criar lokireader.py com polling query_range | stdlib only, bookmark nanos |
| 18:30 | Pipeline testado: curl → Vector → Loki → Detection → API | ✅ |
| 18:50 | Tentativa instalar Grafana — timeout MCP SSH (download 90MB) | Pendente via PuTTY |
| 19:10 | Cross-compilar core-api-go com compact mode, deploy no servidor | Core API rodando com ?compact=true |
