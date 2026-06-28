//go:build windows

package collectors

import (
	"context"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"sync"
	"time"

	"github.com/soc-modular/agent-go/collector"
	"encoding/json"
	"path/filepath"
)

type sysmonBookmark struct {
	LastRecordID uint64 `json:"last_record_id"`
	LastTime     string `json:"last_time"`
}

type SysmonCollector struct {
	eventIDs  []int
	stopCh    chan struct{}
	bookmark  *sysmonBookmark
	bookPath  string
	mu        sync.Mutex
}

type sysmonEventRaw struct {
	TimeCreated string `json:"TimeCreated"`
	ID          int    `json:"Id"`
	Provider    string `json:"ProviderName"`
	Message     string `json:"Message"`
	ProcessID   int    `json:"ProcessId"`
	RecordID    uint64 `json:"RecordId"`
}

func init() {
	collector.Register(&SysmonFactory{})
}

type SysmonFactory struct{}

func (f *SysmonFactory) Name() string { return "sysmon" }

func (f *SysmonFactory) Create(options map[string]string) (collector.Collector, error) {
	evtIDs := []int{1, 3, 7, 8, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27}
	if ids := options["event_ids"]; ids != "" {
		var parsed []int
		for _, s := range strings.Split(ids, ",") {
			var id int
			n, _ := fmt.Sscanf(strings.TrimSpace(s), "%d", &id)
			if n == 1 {
				parsed = append(parsed, id)
			}
		}
		if len(parsed) > 0 {
			evtIDs = parsed
		}
	}
	bookPath := filepath.Join(os.TempDir(), "soc-agent-sysmon-bookmark.json")
	bm := loadSysmonBookmark(bookPath)
	return &SysmonCollector{
		eventIDs: evtIDs,
		stopCh:   make(chan struct{}),
		bookmark: bm,
		bookPath: bookPath,
	}, nil
}

func (c *SysmonCollector) Start(ctx context.Context, out chan<- collector.Event) error {
	hostname, _ := os.Hostname()

	go func() {
		ip := getWindowsIP()
		for {
			select {
			case <-ctx.Done():
				return
			case <-c.stopCh:
				return
			default:
				evts, err := c.querySysmon(hostname, ip)
				if err == nil {
					for _, evt := range evts {
						select {
						case out <- evt:
						default:
						}
					}
				}
				time.Sleep(5 * time.Second)
			}
		}
	}()
	return nil
}

func (c *SysmonCollector) Stop() error {
	close(c.stopCh)
	return nil
}

func (c *SysmonCollector) querySysmon(hostname, ip string) ([]collector.Event, error) {
	var psScript string
	c.mu.Lock()
	lastID := c.bookmark.LastRecordID
	c.mu.Unlock()

	if lastID > 0 {
		psScript = fmt.Sprintf(
			`$xml = @'<QueryList><Query Id="0"><Select Path="Microsoft-Windows-Sysmon/Operational">*[System[EventRecordID > %d]]</Select></Query></QueryList>'@;
			Get-WinEvent -FilterXml $xml -MaxEvents 100 | Select-Object TimeCreated, Id, ProviderName, Message, ProcessId, RecordId | ConvertTo-Json -Compress`,
			lastID,
		)
	} else {
		psScript = fmt.Sprintf(
			`Get-WinEvent -LogName 'Microsoft-Windows-Sysmon/Operational' -MaxEvents 100 | Select-Object TimeCreated, Id, ProviderName, Message, ProcessId, RecordId | ConvertTo-Json -Compress`,
		)
	}

	cmd := exec.Command("powershell", "-NoProfile", "-Command", psScript)
	output, err := cmd.Output()
	if err != nil {
		return nil, err
	}

	text := strings.TrimSpace(string(output))
	if text == "" || text == "null" {
		return nil, nil
	}

	var raws []sysmonEventRaw
	if strings.HasPrefix(text, "[") {
		if err := json.Unmarshal([]byte(text), &raws); err != nil {
			return nil, err
		}
	} else {
		var single sysmonEventRaw
		if err := json.Unmarshal([]byte(text), &single); err != nil {
			return nil, err
		}
		raws = []sysmonEventRaw{single}
	}

	var events []collector.Event
	var maxID uint64
	for _, r := range raws {
		if !c.isWatchedEvent(r.ID) {
			continue
		}
		evt := c.mapSysmonEvent(r, hostname, ip)
		events = append(events, evt)
		if r.RecordID > maxID {
			maxID = r.RecordID
		}
	}

	if maxID > 0 {
		c.mu.Lock()
		c.bookmark.LastRecordID = maxID
		c.bookmark.LastTime = time.Now().UTC().Format(time.RFC3339)
		data, _ := json.Marshal(c.bookmark)
		os.WriteFile(c.bookPath, data, 0644)
		c.mu.Unlock()
	}

	return events, nil
}

func (c *SysmonCollector) isWatchedEvent(id int) bool {
	for _, e := range c.eventIDs {
		if e == id {
			return true
		}
	}
	return false
}

func (c *SysmonCollector) mapSysmonEvent(r sysmonEventRaw, hostname, ip string) collector.Event {
	evt := collector.Event{
		Timestamp: r.TimeCreated,
		RecordID:  r.RecordID,
		Hostname:  hostname,
		IP:        ip,
		EventCode: fmt.Sprintf("Sysmon-%d", r.ID),
		Msg:       truncateSysmon(r.Message, 1000),
	}

	switch r.ID {
	case 1:
		evt.Exe = extractSysmonField(r.Message, "Image")
		evt.User = extractSysmonField(r.Message, "User")
		evt.Tags = []string{"sysmon", "process_creation"}
	case 3:
		evt.Exe = extractSysmonField(r.Message, "Image")
		evt.Direction = "outbound"
		evt.Tags = []string{"sysmon", "network_connection"}
	case 7:
		evt.Exe = extractSysmonField(r.Message, "Image")
		evt.Tags = []string{"sysmon", "module_load"}
	case 8:
		evt.Exe = extractSysmonField(r.Message, "SourceImage")
		evt.Tags = []string{"sysmon", "remote_thread", "injection"}
	case 10:
		evt.Exe = extractSysmonField(r.Message, "SourceImage")
		evt.Tags = []string{"sysmon", "process_access", "lsass"}
	case 11, 23, 26, 27:
		evt.Exe = extractSysmonField(r.Message, "Image")
		evt.Tags = []string{"sysmon", "file_event"}
	case 12, 13, 14:
		evt.Exe = extractSysmonField(r.Message, "Image")
		evt.Tags = []string{"sysmon", "registry_event"}
	case 15:
		evt.Exe = extractSysmonField(r.Message, "Image")
		evt.Tags = []string{"sysmon", "ntfs_stream"}
	case 17, 18:
		evt.Tags = []string{"sysmon", "pipe_event"}
	case 19, 20, 21:
		evt.Tags = []string{"sysmon", "wmi_persistence"}
	case 22:
		evt.Exe = extractSysmonField(r.Message, "Image")
		evt.Direction = "outbound"
		evt.Tags = []string{"sysmon", "dns_query"}
	case 24:
		evt.Tags = []string{"sysmon", "clipboard"}
	case 25:
		evt.Tags = []string{"sysmon", "process_tampering"}
	}

	return evt
}

func extractSysmonField(msg, field string) string {
	prefix := field + ": "
	idx := strings.Index(msg, prefix)
	if idx < 0 {
		return ""
	}
	start := idx + len(prefix)
	end := strings.Index(msg[start:], "\n")
	if end < 0 {
		end = len(msg[start:])
	}
	return strings.TrimSpace(msg[start : start+end])
}

func truncateSysmon(s string, max int) string {
	if len(s) <= max {
		return s
	}
	return s[:max] + "..."
}

func getWindowsIP() string {
	cmd := exec.Command("powershell", "-NoProfile", "-Command",
		"(Get-NetIPAddress -AddressFamily IPv4 | Where-Object {$_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.*'} | Select-Object -First 1).IPAddress")
	output, err := cmd.Output()
	if err != nil {
		return "0.0.0.0"
	}
	return strings.TrimSpace(string(output))
}

func loadSysmonBookmark(path string) *sysmonBookmark {
	data, err := os.ReadFile(path)
	if err != nil {
		return &sysmonBookmark{}
	}
	var bm sysmonBookmark
	if err := json.Unmarshal(data, &bm); err != nil {
		return &sysmonBookmark{}
	}
	return &bm
}
