# AGENT.md — agent-go

## Responsabilidade
Coletor de logs do sistema. Roda como daemon systemd no servidor Debian (Linux) ou como serviço Windows. Coleta eventos do syslog (Linux) ou Event Log (Windows), bufferiza e envia para o Vector via HTTP POST.

## Limites
- NUNCA escrever logs em arquivo — sempre stdout/stderr (JSON)
- NUNCA enviar eventos diretamente ao OpenSearch — sempre via Vector
- NUNCA usar IA para decisões de coleta ou filtro

## Dependências
- Go stdlib apenas. Nenhuma dependência externa.
- Testes: `go test ./...`

## Arquivos-chave
| Arquivo | Função |
|---------|--------|
| `collector/collector.go` | Interface Collector, struct Event |
| `collector/linux.go` | SyslogCollector — tail com inode tracking (log rotation) |
| `collector/windows.go` | WindowsEventLogCollector — Get-WinEvent com bookmark |
| `buffer/buffer.go` | FileBuffer — buffer persistente (10k evts / 10MB) |
| `sender/sender.go` | Sender — HTTP POST para Vector, drain 100 evts/ciclo |
