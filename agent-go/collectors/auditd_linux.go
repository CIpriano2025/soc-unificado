//go:build linux

package collectors

import (
	"bufio"
	"context"
	"os"
	"os/exec"
	"strings"
	"time"

	"github.com/soc-modular/agent-go/collector"
)

type AuditdCollector struct {
	path      string
	useAusearch bool
	stopCh    chan struct{}
}

func init() {
	collector.Register(&AuditdFactory{})
}

type AuditdFactory struct{}

func (f *AuditdFactory) Name() string { return "auditd" }

func (f *AuditdFactory) Create(options map[string]string) (collector.Collector, error) {
	path := options["path"]
	if path == "" {
		path = "/var/log/audit/audit.log"
	}
	return &AuditdCollector{
		path:      path,
		useAusearch: options["ausearch"] == "true",
		stopCh:    make(chan struct{}),
	}, nil
}

func (c *AuditdCollector) Start(ctx context.Context, out chan<- collector.Event) error {
	hostname, _ := os.Hostname()
	ip := getLocalIP()

	go func() {
		if c.useAusearch {
			c.streamAusearch(ctx, out, hostname, ip)
			return
		}
		c.tailAuditLog(ctx, out, hostname, ip)
	}()

	return nil
}

func (c *AuditdCollector) Stop() error {
	close(c.stopCh)
	return nil
}

func (c *AuditdCollector) tailAuditLog(ctx context.Context, out chan<- collector.Event, hostname, ip string) {
	var state fileState
	for {
		select {
		case <-ctx.Done():
			return
		case <-c.stopCh:
			return
		default:
			evts := c.readAuditFile(hostname, ip, &state)
			for _, evt := range evts {
				select {
				case out <- evt:
				default:
				}
			}
			time.Sleep(3 * time.Second)
		}
	}
}

func (c *AuditdCollector) readAuditFile(hostname, ip string, state *fileState) []collector.Event {
	f, err := os.Open(c.path)
	if err != nil {
		return nil
	}
	defer f.Close()

	info, _ := f.Stat()
	if info.Size() <= state.size {
		state.size = info.Size()
		return nil
	}
	f.Seek(state.size, 0)
	state.size = info.Size()

	var events []collector.Event
	scanner := bufio.NewScanner(f)
	for scanner.Scan() {
		line := scanner.Text()
		evt := parseAuditLine(line, hostname, ip)
		if evt != nil {
			events = append(events, *evt)
		}
	}
	return events
}

func (c *AuditdCollector) streamAusearch(ctx context.Context, out chan<- collector.Event, hostname, ip string) {
	cmd := exec.CommandContext(ctx, "ausearch", "--interpret", "--follow")
	stdout, err := cmd.StdoutPipe()
	if err != nil {
		return
	}
	if err := cmd.Start(); err != nil {
		return
	}
	defer cmd.Wait()

	scanner := bufio.NewScanner(stdout)
	for scanner.Scan() {
		line := scanner.Text()
		if evt := parseAuditLine(line, hostname, ip); evt != nil {
			select {
			case out <- *evt:
			case <-ctx.Done():
				return
			case <-c.stopCh:
				return
			}
		}
	}
}

func parseAuditLine(line, hostname, ip string) *collector.Event {
	if len(line) < 10 {
		return nil
	}

	evt := collector.NewEvent(ip, hostname, "", "auditd", "unknown", line)

	if strings.Contains(line, "syscall=") {
		evt.Tags = append(evt.Tags, "syscall")
	}
	if strings.Contains(line, "exe=\"") {
		parts := strings.Split(line, "exe=\"")
		if len(parts) > 1 {
			parts2 := strings.Split(parts[1], "\"")
			evt.Exe = parts2[0]
		}
	}
	if strings.Contains(line, "uid=") || strings.Contains(line, "auid=") {
		evt.Tags = append(evt.Tags, "auth")
	}
	if strings.Contains(line, "PATH") {
		evt.Tags = append(evt.Tags, "file")
	}
	if strings.Contains(line, "type=ANOM_") || strings.Contains(line, "type=CRED_") {
		evt.Tags = append(evt.Tags, "anomaly")
	}

	return &evt
}


