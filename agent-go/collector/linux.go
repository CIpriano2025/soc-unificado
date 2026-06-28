//go:build linux

package collector

import (
	"bufio"
	"context"
	"os"
	"strings"
	"syscall"
	"time"
)

type fileState struct {
	size  int64
	inode uint64
	dev   uint64
}

type SyslogCollector struct {
	path   string
	stopCh chan struct{}
}

func NewSyslogCollector(path string) *SyslogCollector {
	if path == "" {
		path = "/var/log/syslog"
	}
	return &SyslogCollector{
		path:   path,
		stopCh: make(chan struct{}),
	}
}

func (c *SyslogCollector) Start(ctx context.Context, out chan<- Event) error {
	hostname, _ := os.Hostname()
	ip := getLocalIPLinux()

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
					out <- evt
				}
				time.Sleep(3 * time.Second)
			}
		}
	}()
	return nil
}

func (c *SyslogCollector) Stop() error {
	close(c.stopCh)
	return nil
}

func (c *SyslogCollector) tailFile(hostname, ip string, state *fileState) []Event {
	f, err := os.Open(c.path)
	if err != nil {
		return nil
	}
	defer f.Close()

	info, _ := f.Stat()
	stat, ok := info.Sys().(*syscall.Stat_t)
	if ok {
		if stat.Ino != state.inode || stat.Dev != state.dev {
			state.size = 0
			state.inode = stat.Ino
			state.dev = stat.Dev
		}
	}

	if info.Size() <= state.size {
		state.size = info.Size()
		return nil
	}

	f.Seek(state.size, 0)
	state.size = info.Size()

	var events []Event
	scanner := bufio.NewScanner(f)
	for scanner.Scan() {
		line := scanner.Text()
		evt := parseSyslogLine(line, hostname, ip)
		if evt != nil {
			events = append(events, *evt)
		}
	}
	return events
}

func parseSyslogLine(line, hostname, ip string) *Event {
	if len(line) < 15 || strings.HasPrefix(line, "#") {
		return nil
	}

	var user, exe, msg string
	if fields := strings.Fields(line); len(fields) >= 5 {
		// Typical syslog: "Jun 26 12:34:56 hostname service[pid]: message"
		processField := fields[4]
		if idx := strings.Index(processField, "["); idx > 0 {
			exe = processField[:idx]
		} else {
			exe = processField
		}
		msg = strings.Join(fields[5:], " ")
	}

	if msg == "" {
		return nil
	}

	direction := "unknown"
	msgLower := strings.ToLower(msg)
	if strings.Contains(msgLower, "sshd") || strings.Contains(msgLower, "login") {
		direction = "inbound"
	} else if strings.Contains(msgLower, "connect") || strings.Contains(msgLower, "outbound") {
		direction = "outbound"
	}

	evt := NewEvent(ip, hostname, user, exe, direction, msg)
	return &evt
}

func getLocalIPLinux() string {
	data, err := os.ReadFile("/proc/net/fib_trie")
	if err != nil {
		return "0.0.0.0"
	}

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
	return "0.0.0.0"
}


