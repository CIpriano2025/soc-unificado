//go:build windows

package collector

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

type channelBookmark struct {
	LastRecordID uint64 `json:"last_record_id"`
	LastTime     string `json:"last_time"`
}

type WindowsEventLogCollector struct {
	channels  []string
	stopCh    chan struct{}
	bookmarks map[string]*channelBookmark
	bookPath  string
	mu        sync.Mutex
}

func NewWindowsEventLogCollector(channels []string) *WindowsEventLogCollector {
	if len(channels) == 0 {
		channels = []string{"Security", "System", "Application"}
	}
	bookPath := filepath.Join(os.TempDir(), "soc-agent-win-bookmarks.json")
	bm := loadBookmarks(bookPath)
	if bm == nil {
		bm = make(map[string]*channelBookmark)
	}
	return &WindowsEventLogCollector{
		channels:  channels,
		stopCh:    make(chan struct{}),
		bookmarks: bm,
		bookPath:  bookPath,
	}
}

func (c *WindowsEventLogCollector) Start(ctx context.Context, out chan<- Event) error {
	hostname, _ := os.Hostname()
	ip := getWindowsIP()

	go func() {
		for {
			select {
			case <-ctx.Done():
				return
			case <-c.stopCh:
				return
			default:
				for _, ch := range c.channels {
					evts, err := queryWinEvent(ch, c.getBookmark(ch))
					if err != nil {
						continue
					}
					for _, evt := range evts {
						evt.Hostname = hostname
						evt.IP = ip
						select {
						case out <- evt:
						default:
						}
					}
					if len(evts) > 0 {
						c.saveBookmark(ch, evts[len(evts)-1])
					}
				}
				time.Sleep(10 * time.Second)
			}
		}
	}()
	return nil
}

func (c *WindowsEventLogCollector) getBookmark(channel string) *channelBookmark {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.bookmarks[channel]
}

func (c *WindowsEventLogCollector) saveBookmark(channel string, evt Event) {
	c.mu.Lock()
	defer c.mu.Unlock()
	bm := &channelBookmark{
		LastRecordID: evt.RecordID,
		LastTime:     evt.Timestamp,
	}
	c.bookmarks[channel] = bm
	data, _ := json.Marshal(c.bookmarks)
	os.WriteFile(c.bookPath, data, 0644)
}

func loadBookmarks(path string) map[string]*channelBookmark {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil
	}
	var bm map[string]*channelBookmark
	if err := json.Unmarshal(data, &bm); err != nil {
		return nil
	}
	return bm
}

func (c *WindowsEventLogCollector) Stop() error {
	close(c.stopCh)
	return nil
}

type winEventRaw struct {
	TimeCreated string `json:"TimeCreated"`
	ID          int    `json:"Id"`
	Level       int    `json:"Level"`
	Provider    string `json:"ProviderName"`
	Message     string `json:"Message"`
	ProcessID   int    `json:"ProcessId"`
	UserID      string `json:"UserId"`
	RecordID    uint64 `json:"RecordId"`
}

func queryWinEvent(channel string, bm *channelBookmark) ([]Event, error) {
	var psScript string
	if bm != nil && bm.LastRecordID > 0 {
		psScript = fmt.Sprintf(
			`$xml = @'<QueryList><Query Id="0"><Select Path="%s">*[System[EventRecordID > %d]]</Select></Query></QueryList>'@; Get-WinEvent -FilterXml $xml -MaxEvents 50 | Select-Object TimeCreated, Id, Level, ProviderName, Message, ProcessId, UserId, RecordId | ConvertTo-Json -Compress`,
			channel, bm.LastRecordID,
		)
	} else {
		psScript = fmt.Sprintf(
			`Get-WinEvent -LogName '%s' -MaxEvents 50 | Select-Object TimeCreated, Id, Level, ProviderName, Message, ProcessId, UserId, RecordId | ConvertTo-Json -Compress`,
			channel,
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

	var raws []winEventRaw
	if strings.HasPrefix(text, "[") {
		if err := json.Unmarshal([]byte(text), &raws); err != nil {
			return nil, err
		}
	} else {
		var single winEventRaw
		if err := json.Unmarshal([]byte(text), &single); err != nil {
			return nil, err
		}
		raws = []winEventRaw{single}
	}

	var events []Event
	for _, r := range raws {
		evt := mapWinEvent(r, channel)
		events = append(events, evt)
	}
	return events, nil
}

func mapWinEvent(r winEventRaw, channel string) Event {
	user := r.UserID
	if idx := strings.LastIndex(user, "\\"); idx >= 0 {
		user = user[idx+1:]
	}

	direction := "unknown"
	msgLower := strings.ToLower(r.Message)
	if strings.Contains(msgLower, "network") || strings.Contains(msgLower, "connection") || strings.Contains(msgLower, "port") {
		direction = "inbound"
	}
	if strings.Contains(msgLower, "dns") || strings.Contains(msgLower, "outbound") {
		direction = "outbound"
	}

	exe := fmt.Sprintf("%s (PID:%d)", r.Provider, r.ProcessID)

	return Event{
		Timestamp: r.TimeCreated,
		Exe:       exe,
		User:      user,
		Direction: direction,
		Msg:       fmt.Sprintf("[%s] %s", channel, truncate(r.Message, 500)),
		RecordID:  r.RecordID,
	}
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

func truncate(s string, max int) string {
	if len(s) <= max {
		return s
	}
	return s[:max] + "..."
}
