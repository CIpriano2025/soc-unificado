# CONTRATOS DE INTEGRAÇÃO (APIs e Schemas)

## 1. SCHEMA DE ALERTA (O Ponto Cego do SOC)
Quando o motor de Detecção (Python) ou Correlação (Python) achar algo, ele DEVE emitir este JSON exato.
A API (Go) só entende este formato. O App só entende este formato.

```json
{
  "alert_id": "string (uuid4)",
  "timestamp": "string (ISO8601)",
  "rule_name": "string",
  "severity": "string (low, medium, high, critical)",
  "source": "string (sigma, misp, correlation)",
  "iocs": ["array de strings (ips, hashes, domains)"],
  "host": {
    "id": "string",
    "ip": "string",
    "hostname": "string"
  },
  "status": "string (new, acknowledged, mitigated)"
}
```

## 2. CONTRATO DO AGENTE -> VECTOR
- Protocolo: HTTP POST sobre TLS
- Payload: Array de JSON (newline delimited ou array padrão)
- O Vector escuta na porta 8080 (interno).
- O Agente NÃO envia para o Loki direto.

## 3. CONTRATO DO PLAYBOOK (PYTHON) -> CORE API (GO)
- Quando um playbook isola um host, ele faz um POST para `http://core-api:8090/api/v1/events/internal`
- Isso garante que o App seja notificado de que uma ação automática ocorreu.

## 4. CONTRATO DO APP FLUTTER -> CORE API (GO)
- Autenticação: Bearer Token (SOC_API_KEY)
- GET `/api/v1/alerts?status=new` (Busca alertas abertos)
- POST `/api/v1/alerts/{id}/action` (Body: `{"action": "isolate_host", "approved_by": "analista"}`)

## 5. FLUXO DE DADOS (Pipeline)
```
Log (syslog/journald) → Agent Go → POST :8080 → Vector (ECS) → Loki
                                                               ↓
                                                        Detection Engine (Loki reader + 87 Sigma rules)
                                                               ↓
                                                        Core API Go (:8090) → alert store (JSON file)
                                                               ↓
                                                        Playbook (approval gate → iptables/WinRM)
```
