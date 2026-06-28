package collectors

import (
	"context"
	"fmt"
	"math/rand"
	"time"

	"github.com/soc-modular/agent-go/collector"
)

type FakeCollectorPlugin struct {
	interval time.Duration
	stopCh   chan struct{}
}

func init() {
	collector.Register(&FakeFactory{})
}

type FakeFactory struct{}

func (f *FakeFactory) Name() string { return "fake" }

func (f *FakeFactory) Create(options map[string]string) (collector.Collector, error) {
	interval := 5 * time.Second
	return &FakeCollectorPlugin{
		interval: interval,
		stopCh:   make(chan struct{}),
	}, nil
}

func (c *FakeCollectorPlugin) Start(ctx context.Context, out chan<- collector.Event) error {
	hostname := "workstation-01"
	ip := "192.168.1.100"

	templates := []collector.Event{
		collector.NewEvent(ip, hostname, "joao.silva", "C:\\Windows\\System32\\cmd.exe", "outbound", "Processo cmd.exe iniciou conexao de rede"),
		collector.NewEvent(ip, hostname, "maria.santos", "C:\\Program Files\\Google\\Chrome\\chrome.exe", "outbound", "Navegador acessou https://example.com"),
		collector.NewEvent(ip, hostname, "SISTEMA", "C:\\Windows\\System32\\svchost.exe", "inbound", "Conexao de rede recebida na porta 445"),
		collector.NewEvent(ip, hostname, "joao.silva", "C:\\Windows\\System32\\powershell.exe", "outbound", "Script PowerShell executado"),
		collector.NewEvent(ip, hostname, "root", "/usr/bin/sshd", "inbound", "Conexao SSH recebida de 10.0.0.50"),
	}

	go func() {
		for {
			evt := templates[rand.Intn(len(templates))]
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

func (c *FakeCollectorPlugin) Stop() error {
	close(c.stopCh)
	return nil
}
