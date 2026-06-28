# AGENT.md — core-api-go

## Responsabilidade
API REST central do SOC. Gerencia alertas (CRUD), autenticação, healthcheck, e serve web UI. Roda como daemon systemd na porta 8090.

## Limites
- NUNCA expor portas além da 8090
- NUNCA armazenar credenciais — usar `SOC_API_KEY` env var
- NUNCA usar IA para decisões de roteamento ou autorização

## Dependências
- Go stdlib apenas (net/http, encoding/json, crypto/subtle). Nenhuma dependência externa.
- Testes: `go test ./...`

## Arquivos-chave
| Arquivo | Função |
|---------|--------|
| `main.go` | Entrypoint, rotas, injectAPIKey |
| `auth.go` | Auth middleware (Bearer token, SOC_API_KEY) |
| `api/handlers.go` | Handlers REST: health, alerts, events, actions |
| `api/store.go` | Store — persistência JSON com RWMutex |
| `webui/` | Interface web estática (index.html, styles.css, app.js) |

## Endpoints
| Método | Path | Função |
|--------|------|--------|
| GET | `/api/v1/health` | Healthcheck + contagem alertas |
| GET | `/api/v1/health/ready` | Readiness check |
| GET/POST | `/api/v1/alerts` | Listar (GET) ou criar (POST) alertas |
| POST | `/api/v1/events/internal` | Evento interno de playbook |
| POST | `/api/v1/alerts/{id}/action` | Ação em alerta (acknowledge, mitigate, isolate_host) |
| GET | `/ui/` | Web UI estática |
