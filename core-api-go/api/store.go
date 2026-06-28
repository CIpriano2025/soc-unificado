package api

import (
	"encoding/json"
	"os"
	"sync"
	"time"

	"github.com/google/uuid"
)

type Host struct {
	ID       string `json:"id"`
	IP       string `json:"ip"`
	Hostname string `json:"hostname"`
}

type Alert struct {
	AlertID   string   `json:"alert_id"`
	Timestamp string   `json:"timestamp"`
	RuleName  string   `json:"rule_name"`
	Severity  string   `json:"severity"`
	Source    string   `json:"source"`
	IOCs      []string `json:"iocs"`
	Host      Host     `json:"host"`
	Status    string   `json:"status"`
}

type Store struct {
	mu      sync.RWMutex
	alerts  map[string]Alert
	history []Alert
	dbPath  string
}

func NewStore(dbPath string) *Store {
	s := &Store{
		alerts:  make(map[string]Alert),
		history: make([]Alert, 0),
		dbPath:  dbPath,
	}
	s.load()
	return s
}

func (s *Store) load() {
	if s.dbPath == "" {
		return
	}
	data, err := os.ReadFile(s.dbPath)
	if err != nil {
		return
	}
	var alerts []Alert
	if err := json.Unmarshal(data, &alerts); err != nil {
		return
	}
	s.history = alerts
	s.alerts = make(map[string]Alert, len(alerts))
	for _, a := range alerts {
		s.alerts[a.AlertID] = a
	}
}

func (s *Store) save() {
	if s.dbPath == "" {
		return
	}
	data, err := json.Marshal(s.history)
	if err != nil {
		return
	}
	tmpPath := s.dbPath + ".tmp"
	os.WriteFile(tmpPath, data, 0644)
	os.Rename(tmpPath, s.dbPath)
}

func (s *Store) Add(a Alert) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.alerts[a.AlertID] = a
	s.history = append(s.history, a)
	s.save()
}

func (s *Store) Get(id string) (Alert, bool) {
	s.mu.RLock()
	defer s.mu.RUnlock()
	a, ok := s.alerts[id]
	return a, ok
}

func (s *Store) List(status string) []Alert {
	s.mu.RLock()
	defer s.mu.RUnlock()
	if status == "" {
		result := make([]Alert, 0, len(s.history))
		result = append(result, s.history...)
		return result
	}
	result := make([]Alert, 0)
	for _, a := range s.history {
		if a.Status == status {
			result = append(result, a)
		}
	}
	return result
}

func (s *Store) UpdateStatus(id, status string) bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	a, ok := s.alerts[id]
	if !ok {
		return false
	}
	a.Status = status
	s.alerts[id] = a
	for i := range s.history {
		if s.history[i].AlertID == id {
			s.history[i] = a
			break
		}
	}
	s.save()
	return true
}

type CompactAlert struct {
	AlertID   string `json:"alert_id"`
	Timestamp string `json:"timestamp"`
	RuleName  string `json:"rule_name"`
	Severity  string `json:"severity"`
	Status    string `json:"status"`
	Source    string `json:"source"`
	HostIP    string `json:"host_ip"`
}

func (s *Store) CompactList(alerts []Alert) []CompactAlert {
	result := make([]CompactAlert, 0, len(alerts))
	for _, a := range alerts {
		result = append(result, CompactAlert{
			AlertID:   a.AlertID,
			Timestamp: a.Timestamp,
			RuleName:  a.RuleName,
			Severity:  a.Severity,
			Status:    a.Status,
			Source:    a.Source,
			HostIP:    a.Host.IP,
		})
	}
	return result
}

func NewAlert(ruleName, severity, source string, iocs []string, host Host) Alert {
	return Alert{
		AlertID:   uuid.New().String(),
		Timestamp: time.Now().UTC().Format(time.RFC3339),
		RuleName:  ruleName,
		Severity:  severity,
		Source:    source,
		IOCs:      iocs,
		Host:      host,
		Status:    "new",
	}
}
