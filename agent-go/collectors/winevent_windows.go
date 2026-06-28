//go:build windows

package collectors

import (
	"strings"

	"github.com/soc-modular/agent-go/collector"
)

func init() {
	collector.Register(&WinEventLogFactory{})
}

type WinEventLogFactory struct{}

func (f *WinEventLogFactory) Name() string { return "winevent" }

func (f *WinEventLogFactory) Create(options map[string]string) (collector.Collector, error) {
	channelsStr := options["channels"]
	channels := strings.Split(channelsStr, ",")
	if len(channels) == 0 || channelsStr == "" {
		channels = []string{"Security", "System", "Application"}
	}
	for i := range channels {
		channels[i] = strings.TrimSpace(channels[i])
	}
	return collector.NewWindowsEventLogCollector(channels), nil
}
