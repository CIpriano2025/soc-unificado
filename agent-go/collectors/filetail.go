package collectors

import (
	"bufio"
	"context"
	"fmt"
	"os"
	"strings"
	"time"

	"github.com/soc-modular/agent-go/collector"
)

type fileState struct {
	size    int64
	modTime time.Time
}

type FileTailCollector struct {
	path   string
	raw    bool
	stopCh chan struct{}
}

func init() {
	collector.Register(&FileTailFactory{})
}

type FileTailFactory struct{}

func (f *FileTailFactory) Name() string { return "file_tail" }

func (f *FileTailFactory) Create(options map[string]string) (collector.Collector, error) {
	path := options["path"]
	if path == "" {
		return nil, fmt.Errorf("file_tail: path required")
	}
	return &FileTailCollector{
		path:   path,
		raw:    options["raw"] == "true",
		stopCh: make(chan struct{}),
	}, nil
}

func (c *FileTailCollector) Start(ctx context.Context, out chan<- collector.Event) error {
	hostname, _ := os.Hostname()
	ip := getLocalIP()

	go func() {
		var state fileState
		for {
			select {
			case <-ctx.Done():
				return
			case <-c.stopCh:
				return
			default:
				evts := c.tailFile(hostname, ip, &state)
				for _, evt := range evts {
					select {
					case out <- evt:
					default:
					}
				}
				time.Sleep(3 * time.Second)
			}
		}
	}()
	return nil
}

func (c *FileTailCollector) Stop() error {
	close(c.stopCh)
	return nil
}

func (c *FileTailCollector) tailFile(hostname, ip string, state *fileState) []collector.Event {
	f, err := os.Open(c.path)
	if err != nil {
		return nil
	}
	defer f.Close()

	info, _ := f.Stat()
	if info == nil {
		return nil
	}

	if !info.ModTime().After(state.modTime) && info.Size() == state.size {
		return nil
	}

	if info.Size() < state.size {
		state.size = 0
	}

	f.Seek(state.size, 0)
	state.size = info.Size()
	state.modTime = info.ModTime()

	var events []collector.Event
	scanner := bufio.NewScanner(f)
	for scanner.Scan() {
		line := scanner.Text()
		if c.raw {
			events = append(events, collector.NewEvent(ip, hostname, "", "", "", line))
		} else {
			evt := parseLine(line, hostname, ip)
			if evt != nil {
				events = append(events, *evt)
			}
		}
	}
	return events
}

func parseLine(line, hostname, ip string) *collector.Event {
	if len(line) < 15 || strings.HasPrefix(line, "#") {
		return nil
	}

	if fields := strings.Fields(line); len(fields) >= 5 {
		// Detect ISO 8601 rsyslog format (Debian 13+):
		// "2026-06-28T08:40:27.324345-04:00 SERVIDOR17 wireplumber[1135]: mensagem"
		isISO := len(fields[0]) >= 10 && fields[0][4] == '-' && fields[0][7] == '-'

		var processField, msg string
		if isISO {
			processField = fields[2]
			msg = strings.Join(fields[3:], " ")
		} else {
			processField = fields[4]
			msg = strings.Join(fields[5:], " ")
		}

		exe := processField
		if idx := strings.Index(processField, "["); idx > 0 {
			exe = processField[:idx]
		}

		direction := "unknown"
		ml := strings.ToLower(msg)
		if strings.Contains(ml, "sshd") || strings.Contains(ml, "login") {
			direction = "inbound"
		} else if strings.Contains(ml, "connect") || strings.Contains(ml, "outbound") {
			direction = "outbound"
		}

		evt := collector.NewEvent(ip, hostname, "", exe, direction, msg)
		return &evt
	}

	evt := collector.NewEvent(ip, hostname, "", "", "unknown", line)
	return &evt
}

func getLocalIP() string {
	data, err := os.ReadFile("/proc/net/fib_trie")
	if err == nil {
		lines := strings.Split(string(data), "\n")
		for _, line := range lines {
			line = strings.TrimSpace(line)
			if strings.Contains(line, "LOCAL") || strings.Contains(line, "local") {
				continue
			}
			if strings.Count(line, ".") == 3 && !strings.HasPrefix(line, "127.") {
				return line
			}
		}
	}
	return "0.0.0.0"
}
