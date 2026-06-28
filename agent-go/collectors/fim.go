package collectors

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"sync"
	"time"

	"github.com/soc-modular/agent-go/collector"
)

type fileEntry struct {
	Size    int64  `json:"size"`
	ModTime int64  `json:"mtime"`
	Mode    uint32 `json:"mode"`
	Hash    string `json:"hash,omitempty"`
}

type fimDirConfig struct {
	path      string
	recursive bool
	hash      bool
}

type FIMCollector struct {
	dirs         []fimDirConfig
	interval     time.Duration
	stopCh       chan struct{}
	snapshot     map[string]*fileEntry
	snapshotKeys []string
	maxEntries   int
	mu           sync.Mutex
	hostname     string
	ip           string
}

func init() {
	collector.Register(&FIMFactory{})
}

type FIMFactory struct{}

func (f *FIMFactory) Name() string { return "fim" }

func (f *FIMFactory) Create(options map[string]string) (collector.Collector, error) {
	dirsRaw := options["dirs"]
	if dirsRaw == "" {
		return nil, fmt.Errorf("fim: dirs required")
	}
	dirParts := strings.Split(dirsRaw, ",")
	var dirs []fimDirConfig
	for _, d := range dirParts {
		d = strings.TrimSpace(d)
		if d == "" {
			continue
		}
		dirs = append(dirs, fimDirConfig{
			path:      d,
			recursive: options["recursive"] != "false",
			hash:      options["hash"] == "true",
		})
	}
	if len(dirs) == 0 {
		return nil, fmt.Errorf("fim: empty dirs list")
	}
	interval := 30
	if v := options["interval"]; v != "" {
		fmt.Sscanf(v, "%d", &interval)
	}
	if interval < 5 {
		interval = 5
	}
	maxEntries := 100000
	if v := options["max_entries"]; v != "" {
		fmt.Sscanf(v, "%d", &maxEntries)
	}
	if maxEntries < 1000 {
		maxEntries = 1000
	}
	return &FIMCollector{
		dirs:         dirs,
		interval:     time.Duration(interval) * time.Second,
		stopCh:       make(chan struct{}),
		snapshot:     make(map[string]*fileEntry),
		snapshotKeys: make([]string, 0, maxEntries),
		maxEntries:   maxEntries,
	}, nil
}

func (c *FIMCollector) Start(ctx context.Context, out chan<- collector.Event) error {
	c.hostname, _ = os.Hostname()
	c.ip = localIP()
	go func() {
		for {
			select {
			case <-ctx.Done():
				return
			case <-c.stopCh:
				return
			default:
				for _, d := range c.dirs {
					evts := c.walkDir(d)
					for _, evt := range evts {
						select {
						case out <- evt:
						default:
						}
					}
				}
				time.Sleep(c.interval)
			}
		}
	}()
	return nil
}

func (c *FIMCollector) Stop() error {
	close(c.stopCh)
	return nil
}

func (c *FIMCollector) walkDir(cfg fimDirConfig) []collector.Event {
	var events []collector.Event
	current := make(map[string]*fileEntry)
	walkFn := func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return nil
		}
		if info.IsDir() {
			return nil
		}
		entry := statFile(path, cfg.hash)
		if entry == nil {
			return nil
		}
		current[path] = entry
		c.mu.Lock()
		old := c.snapshot[path]
		c.mu.Unlock()
		if old == nil {
			events = append(events, c.makeEvent("new", path, c.hostname, c.ip, entry, nil))
		} else if old.Size != entry.Size || old.ModTime != entry.ModTime {
			events = append(events, c.makeEvent("modified", path, c.hostname, c.ip, entry, old))
		}
		return nil
	}
	if cfg.recursive {
		filepath.Walk(cfg.path, walkFn)
	} else {
		entries, err := os.ReadDir(cfg.path)
		if err == nil {
			for _, e := range entries {
				if !e.IsDir() {
					info, err := e.Info()
					if err == nil {
						walkFn(filepath.Join(cfg.path, e.Name()), info, nil)
					}
				}
			}
		}
	}
	c.mu.Lock()
	for path, old := range c.snapshot {
		if strings.HasPrefix(path, cfg.path) {
			if _, exists := current[path]; !exists {
				events = append(events, c.makeEvent("deleted", path, c.hostname, c.ip, nil, old))
				delete(c.snapshot, path)
				c.removeKey(path)
			}
		}
	}
	for path, entry := range current {
		if _, exists := c.snapshot[path]; !exists {
			c.snapshotKeys = append(c.snapshotKeys, path)
		}
		c.snapshot[path] = entry
	}
	c.trimSnapshot()
	c.mu.Unlock()
	sort.Slice(events, func(i, j int) bool {
		return events[i].Timestamp < events[j].Timestamp
	})
	return events
}

func (c *FIMCollector) makeEvent(change, path, hostname, ip string, cur, old *fileEntry) collector.Event {
	evt := collector.Event{
		Timestamp: time.Now().UTC().Format(time.RFC3339),
		Hostname:  hostname,
		IP:        ip,
		Exe:       path,
		Msg:       change,
		Tags:      []string{"fim", "integrity", "file_monitor"},
	}
	if old != nil {
		evt.RecordID = uint64(old.ModTime)
	}
	if cur != nil {
		evt.File = collector.FileEvt{
			Path:     path,
			Name:     path,
			Size:     cur.Size,
			Hash:     cur.Hash,
			Modified: time.Unix(cur.ModTime, 0).UTC().Format(time.RFC3339),
		}
	}
	return evt
}

func (c *FIMCollector) removeKey(path string) {
	for i, k := range c.snapshotKeys {
		if k == path {
			c.snapshotKeys = append(c.snapshotKeys[:i], c.snapshotKeys[i+1:]...)
			return
		}
	}
}

func (c *FIMCollector) trimSnapshot() {
	if c.maxEntries <= 0 || len(c.snapshot) <= c.maxEntries {
		return
	}
	excess := len(c.snapshot) - c.maxEntries
	if excess > len(c.snapshotKeys) {
		excess = len(c.snapshotKeys)
	}
	for i := 0; i < excess; i++ {
		delete(c.snapshot, c.snapshotKeys[i])
	}
	c.snapshotKeys = c.snapshotKeys[excess:]
}

func statFile(path string, withHash bool) *fileEntry {
	info, err := os.Stat(path)
	if err != nil {
		return nil
	}
	if info.IsDir() {
		return nil
	}
	entry := &fileEntry{
		Size:    info.Size(),
		ModTime: info.ModTime().Unix(),
		Mode:    uint32(info.Mode()),
	}
	if withHash {
		h, err := hashFile(path)
		if err == nil {
			entry.Hash = h
		}
	}
	return entry
}

func hashFile(path string) (string, error) {
	f, err := os.Open(path)
	if err != nil {
		return "", err
	}
	defer f.Close()
	h := sha256.New()
	if _, err := io.Copy(h, f); err != nil {
		return "", err
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

func localIP() string {
	return getLocalIP()
}
