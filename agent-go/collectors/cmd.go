package collectors

import (
	"bytes"
	"context"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"time"

	"github.com/soc-modular/agent-go/collector"
)

var cmdCounter int

type CmdCollector struct {
	id      string
	command string
	args    []string
	timeout time.Duration
	stopCh  chan struct{}
}

func init() {
	collector.Register(&CmdFactory{})
}

type CmdFactory struct{}

func (f *CmdFactory) Name() string { return "command" }

func (f *CmdFactory) Create(options map[string]string) (collector.Collector, error) {
	cmd := options["command"]
	if cmd == "" {
		return nil, fmt.Errorf("command: 'command' option required")
	}
	timeoutSec := 30
	if t := options["timeout"]; t != "" {
		fmt.Sscanf(t, "%d", &timeoutSec)
	}

	shell := options["shell"]
	shellArgs := options["shell_args"]

	c := &CmdCollector{
		command: cmd,
		timeout: time.Duration(timeoutSec) * time.Second,
		stopCh:  make(chan struct{}),
	}
	c.args = strings.Fields(shellArgs)
	if shell != "" && c.args == nil {
		c.args = []string{"-c"}
		c.command = shell + " " + strings.Join([]string{cmd}, " ")
	}
	cmdCounter++
	c.id = fmt.Sprintf("cmd-%d", cmdCounter)
	return c, nil
}

func (c *CmdCollector) Start(ctx context.Context, out chan<- collector.Event) error {
	hostname, _ := os.Hostname()
	ip := getLocalIP()
	interval := 60 * time.Second

	go func() {
		for {
			select {
			case <-ctx.Done():
				return
			case <-c.stopCh:
				return
			case <-time.After(interval):
				evt := c.run(hostname, ip)
				select {
				case out <- evt:
				default:
				}
			}
		}
	}()
	return nil
}

func (c *CmdCollector) Stop() error {
	close(c.stopCh)
	return nil
}

func (c *CmdCollector) run(hostname, ip string) collector.Event {
	ctx, cancel := context.WithTimeout(context.Background(), c.timeout)
	defer cancel()

	var cmd *exec.Cmd
	if len(c.args) > 0 {
		cmd = exec.CommandContext(ctx, c.args[0], append(c.args[1:], c.command)...)
	} else {
		parts := strings.Fields(c.command)
		if len(parts) == 0 {
			return collector.NewEvent(ip, hostname, "", "cmd", "unknown", "empty command")
		}
		cmd = exec.CommandContext(ctx, parts[0], parts[1:]...)
	}

	var stdout, stderr bytes.Buffer
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr

	err := cmd.Run()
	msg := strings.TrimSpace(stdout.String())
	if msg == "" {
		msg = strings.TrimSpace(stderr.String())
	}
	if err != nil && msg == "" {
		msg = err.Error()
	}

	return collector.NewEvent(ip, hostname, "", c.command, "unknown", msg)
}
