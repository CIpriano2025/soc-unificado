package collector

import (
	"context"
	"sync"
)

type Collector interface {
	Start(ctx context.Context, out chan<- Event) error
	Stop() error
}

type Plugin interface {
	Name() string
	Create(options map[string]string) (Collector, error)
}

var (
	plugins   = make(map[string]Plugin)
	pluginsMu sync.RWMutex
)

func Register(p Plugin) {
	pluginsMu.Lock()
	defer pluginsMu.Unlock()
	plugins[p.Name()] = p
}

func GetPlugin(name string) (Plugin, bool) {
	pluginsMu.RLock()
	defer pluginsMu.RUnlock()
	p, ok := plugins[name]
	return p, ok
}

func ListPlugins() []string {
	pluginsMu.RLock()
	defer pluginsMu.RUnlock()
	names := make([]string, 0, len(plugins))
	for n := range plugins {
		names = append(names, n)
	}
	return names
}
