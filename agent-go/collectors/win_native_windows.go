//go:build windows

package collectors

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"syscall"
	"time"
	"unsafe"

	"github.com/soc-modular/agent-go/collector"
)

var (
	modwevtapi  = syscall.NewLazyDLL("wevtapi.dll")
	evtQuery    = modwevtapi.NewProc("EvtQuery")
	evtNext     = modwevtapi.NewProc("EvtNext")
	evtRender   = modwevtapi.NewProc("EvtRender")
	evtClose    = modwevtapi.NewProc("EvtClose")
)

type nativeELCollector struct {
	channels  []string
	stopCh    chan struct{}
	bookmarks map[string]uint64
	bookPath  string
	mu        sync.Mutex
}

func init() {
	collector.Register(&nativeELFactory{})
}

type nativeELFactory struct{}

func (f *nativeELFactory) Name() string { return "winevent_native" }

func (f *nativeELFactory) Create(options map[string]string) (collector.Collector, error) {
	ch := strings.Split(options["channels"], ",")
	if len(ch) == 0 || options["channels"] == "" {
		ch = []string{"Security", "System", "Application"}
	}
	for i := range ch {
		ch[i] = strings.TrimSpace(ch[i])
	}
	bp := filepath.Join(os.TempDir(), "soc-agent-native-el.json")
	return &nativeELCollector{
		channels:  ch,
		stopCh:    make(chan struct{}),
		bookmarks: loadNativeELBookmark(bp),
		bookPath:  bp,
	}, nil
}

func (n *nativeELCollector) Start(ctx context.Context, out chan<- collector.Event) error {
	hostname, _ := os.Hostname()
	go func() {
		for {
			select {
			case <-ctx.Done():
				return
			case <-n.stopCh:
				return
			default:
				for _, ch := range n.channels {
					for _, evt := range n.poll(ch, hostname) {
						select {
						case out <- evt:
						default:
						}
					}
				}
				time.Sleep(3 * time.Second)
			}
		}
	}()
	return nil
}

func (n *nativeELCollector) Stop() error {
	close(n.stopCh)
	return nil
}

func (n *nativeELCollector) poll(channel, hostname string) []collector.Event {
	lastID := func() uint64 {
		n.mu.Lock()
		defer n.mu.Unlock()
		return n.bookmarks[channel]
	}()

	var query string
	if lastID > 0 {
		query = fmt.Sprintf("*[System[EventRecordID > %d]]", lastID)
	} else {
		query = "*"
	}

	hChan := uintptr(0)
	hQuery, _, _ := evtQuery.Call(
		hChan,
		uintptr(unsafe.Pointer(syscall.StringToUTF16Ptr(channel))),
		uintptr(unsafe.Pointer(syscall.StringToUTF16Ptr(query))),
		0x101,
	)
	if hQuery == 0 {
		return nil
	}
	defer evtClose.Call(hQuery)

	buf := make([]byte, 8192)
	var events []collector.Event
	var maxID uint64

	for {
		var hEvent uintptr
		ret, _, _ := evtNext.Call(hQuery, 1, uintptr(unsafe.Pointer(&hEvent)), 1000, 0, 0)
		if ret == 0 {
			break
		}

		var bufUsed uint32
		ret, _, _ = evtRender.Call(
			0, hEvent, 1,
			uintptr(len(buf)), uintptr(unsafe.Pointer(&buf[0])),
			uintptr(unsafe.Pointer(&bufUsed)), 0,
		)
		if ret == 0 && bufUsed > uint32(len(buf)) {
			if bufUsed > 1024*1024 {
				evtClose.Call(hEvent)
				continue
			}
			buf = make([]byte, bufUsed+1024)
			ret, _, _ = evtRender.Call(
				0, hEvent, 1,
				uintptr(len(buf)), uintptr(unsafe.Pointer(&buf[0])),
				uintptr(unsafe.Pointer(&bufUsed)), 0,
			)
		}

		if ret != 0 {
			xml := ptrToString(&buf[0])
			evt := &collector.Event{
				Timestamp: time.Now().UTC().Format(time.RFC3339),
				IP:        getWindowsIP(),
				Hostname:  hostname,
				Msg:       xml,
				Tags:      []string{"windows", "eventlog"},
			}
			evt.EventCode = extractXML(xml, "EventID", "EventID")
			evt.RecordID = extractNum(xml, "EventRecordID")
			if ts := extractXMLAttr(xml, "TimeCreated", "SystemTime"); ts != "" {
				evt.Timestamp = ts
			}
			if id := evt.RecordID; id > maxID {
				maxID = id
			}
			events = append(events, *evt)
		}
		evtClose.Call(hEvent)
	}

	if maxID > 0 {
		n.mu.Lock()
		n.bookmarks[channel] = maxID
		d, _ := json.Marshal(n.bookmarks)
		os.WriteFile(n.bookPath, d, 0644)
		n.mu.Unlock()
	}

	return events
}

func extractXML(xml, openTag, closeTag string) string {
	o := "<" + openTag + ">"
	c := "</" + closeTag + ">"
	i := strings.Index(xml, o)
	if i < 0 {
		return ""
	}
	i += len(o)
	j := strings.Index(xml[i:], c)
	if j < 0 {
		return ""
	}
	return xml[i : i+j]
}

func extractXMLAttr(xml, tag, attr string) string {
	s := fmt.Sprintf(`%s %s="`, tag, attr)
	i := strings.Index(xml, s)
	if i < 0 {
		return ""
	}
	i += len(s)
	j := strings.IndexByte(xml[i:], '"')
	if j < 0 {
		return ""
	}
	return xml[i : i+j]
}

func extractNum(xml, tag string) uint64 {
	var n uint64
	fmt.Sscanf(extractXML(xml, tag, tag), "%d", &n)
	return n
}

func loadNativeELBookmark(path string) map[string]uint64 {
	d, err := os.ReadFile(path)
	if err != nil {
		return make(map[string]uint64)
	}
	var m map[string]uint64
	if json.Unmarshal(d, &m) != nil {
		return make(map[string]uint64)
	}
	return m
}

func ptrToString(p *byte) string {
	if p == nil {
		return ""
	}
	var b []byte
	for i := 0; ; i++ {
		if *(*byte)(unsafe.Pointer(uintptr(unsafe.Pointer(p)) + uintptr(i))) == 0 {
			break
		}
		b = append(b, *(*byte)(unsafe.Pointer(uintptr(unsafe.Pointer(p)) + uintptr(i))))
	}
	return string(b)
}


