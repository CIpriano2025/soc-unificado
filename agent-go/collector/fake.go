package collector

import (
	"context"
	"fmt"
	"math/rand"
	"time"
)

type FakeCollector struct {
	interval time.Duration
	stopCh   chan struct{}
}

func NewFakeCollector(interval time.Duration) *FakeCollector {
	return &FakeCollector{
		interval: interval,
		stopCh:   make(chan struct{}),
	}
}

func (c *FakeCollector) Start(ctx context.Context, out chan<- Event) error {
	hostname := "workstation-01"
	ip := "192.168.1.100"

	events := []Event{
		NewEvent(ip, hostname, "joao.silva", "C:\\Windows\\System32\\cmd.exe", "outbound", "Processo cmd.exe iniciou conexao de rede"),
		NewEvent(ip, hostname, "maria.santos", "C:\\Program Files\\Google\\Chrome\\chrome.exe", "outbound", "Navegador acessou https://example.com"),
		NewEvent(ip, hostname, "SISTEMA", "C:\\Windows\\System32\\svchost.exe", "inbound", "Conexao de rede recebida na porta 445"),
		NewEvent(ip, hostname, "joao.silva", "C:\\Windows\\System32\\powershell.exe", "outbound", "Script PowerShell executado"),
		NewEvent(ip, hostname, "root", "/usr/bin/sshd", "inbound", "Conexao SSH recebida de 10.0.0.50"),
	}

	go func() {
		for {
			evt := events[rand.Intn(len(events))]
			evt.Timestamp = time.Now().UTC().Format(time.RFC3339)
			evt.IP = fmt.Sprintf("192.168.1.%d", rand.Intn(254)+1)

			select {
			case out <- evt:
			case <-ctx.Done():
				return
			case <-c.stopCh:
				return
			}
			time.Sleep(c.interval)
		}
	}()
	return nil
}

func (c *FakeCollector) Stop() error {
	close(c.stopCh)
	return nil
}
