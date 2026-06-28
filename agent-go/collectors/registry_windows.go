//go:build windows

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

type RegistryCollector struct {
	keyPath        string
	monitorSubkeys bool
	stopCh         chan struct{}
}

func init() {
	collector.Register(&RegistryFactory{})
}

type RegistryFactory struct{}

func (f *RegistryFactory) Name() string { return "registry" }

func (f *RegistryFactory) Create(options map[string]string) (collector.Collector, error) {
	keyPath := options["key_path"]
	if keyPath == "" {
		return nil, fmt.Errorf("registry: key_path required")
	}
	return &RegistryCollector{
		keyPath:        keyPath,
		monitorSubkeys: options["subkeys"] == "true",
		stopCh:         make(chan struct{}),
	}, nil
}

func (c *RegistryCollector) Start(ctx context.Context, out chan<- collector.Event) error {
	hostname, _ := os.Hostname()

	go func() {
		prevValues := c.snapshot(hostname)
		for {
			select {
			case <-ctx.Done():
				return
			case <-c.stopCh:
				return
			case <-time.After(10 * time.Second):
				current := c.snapshot(hostname)
				for k, v := range current {
					if old, ok := prevValues[k]; !ok {
						evt := collector.NewEvent("0.0.0.0", hostname, "SYSTEM", "reg.exe", "unknown",
							fmt.Sprintf("Registry key created: %s = %s", k, v))
						evt.Tags = []string{"registry", "creation"}
						select {
						case out <- evt:
						default:
						}
					} else if v != old {
						evt := collector.NewEvent("0.0.0.0", hostname, "SYSTEM", "reg.exe", "unknown",
							fmt.Sprintf("Registry key changed: %s = %s (was %s)", k, v, old))
						evt.Tags = []string{"registry", "modification"}
						select {
						case out <- evt:
						default:
						}
					}
				}
				for k := range prevValues {
					if _, ok := current[k]; !ok {
						evt := collector.NewEvent("0.0.0.0", hostname, "SYSTEM", "reg.exe", "unknown",
							fmt.Sprintf("Registry key deleted: %s", k))
						evt.Tags = []string{"registry", "deletion"}
						select {
						case out <- evt:
						default:
						}
					}
				}
				prevValues = current
			}
		}
	}()
	return nil
}

func (c *RegistryCollector) Stop() error {
	close(c.stopCh)
	return nil
}

func (c *RegistryCollector) snapshot(hostname string) map[string]string {
	values := make(map[string]string)
	for _, hive := range []string{"HKLM", "HKCU"} {
		output := c.regQuery(hive, c.keyPath)
		lines := strings.Split(output, "\n")
		for _, line := range lines {
			line = strings.TrimSpace(line)
			if line == "" || strings.HasPrefix(line, "HKEY_") {
				continue
			}
			if idx := strings.Index(line, "    "); idx > 0 {
				name := strings.TrimSpace(line[:idx])
				val := strings.TrimSpace(line[idx:])
				values[hive+"\\"+c.keyPath+"\\"+name] = val
			}
		}
	}
	return values
}

func (c *RegistryCollector) regQuery(hive, key string) string {
	path := hive + "\\" + key
	if c.monitorSubkeys {
		cmd := exec.Command("reg", "query", path, "/s")
		var out bytes.Buffer
		cmd.Stdout = &out
		cmd.Run()
		return out.String()
	}
	cmd := exec.Command("reg", "query", path)
	var out bytes.Buffer
	cmd.Stdout = &out
	cmd.Run()
	return out.String()
}
