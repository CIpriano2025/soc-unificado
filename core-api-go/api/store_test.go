package api

import (
	"path/filepath"
	"testing"
)

func TestNewStore(t *testing.T) {
	path := filepath.Join(t.TempDir(), "alerts.json")
	s := NewStore(path)

	if s == nil {
		t.Fatal("NewStore retornou nil")
	}

	alerts := s.List("")
	if len(alerts) != 0 {
		t.Errorf("esperado 0 alertas, got %d", len(alerts))
	}
}

func TestAddAndGet(t *testing.T) {
	path := filepath.Join(t.TempDir(), "alerts.json")
	s := NewStore(path)

	host := Host{ID: "host-01", IP: "192.168.1.1", Hostname: "server01"}
	a := NewAlert("test-rule", "high", "sigma", nil, host)
	s.Add(a)

	got, ok := s.Get(a.AlertID)
	if !ok {
		t.Fatal("Get retornou false")
	}
	if got.RuleName != "test-rule" {
		t.Errorf("esperado 'test-rule', got '%s'", got.RuleName)
	}
	if got.Severity != "high" {
		t.Errorf("esperado 'high', got '%s'", got.Severity)
	}
	if got.Status != "new" {
		t.Errorf("esperado status 'new', got '%s'", got.Status)
	}
	if got.Host.ID != "host-01" {
		t.Errorf("esperado host-01, got '%s'", got.Host.ID)
	}
}

func TestGetNotFound(t *testing.T) {
	path := filepath.Join(t.TempDir(), "alerts.json")
	s := NewStore(path)

	_, ok := s.Get("non-existent")
	if ok {
		t.Error("esperado false para alerta inexistente")
	}
}

func TestListFilterByStatus(t *testing.T) {
	path := filepath.Join(t.TempDir(), "alerts.json")
	s := NewStore(path)

	h := Host{ID: "h1", IP: "10.0.0.1", Hostname: "host1"}
	a1 := NewAlert("rule-1", "low", "sigma", nil, h)
	a2 := NewAlert("rule-2", "high", "sigma", nil, h)
	s.Add(a1)
	s.Add(a2)

	s.UpdateStatus(a1.AlertID, "mitigated")

	all := s.List("")
	if len(all) != 2 {
		t.Errorf("esperado 2 alertas, got %d", len(all))
	}

	mitigated := s.List("mitigated")
	if len(mitigated) != 1 {
		t.Errorf("esperado 1 mitigated, got %d", len(mitigated))
	}

	newAlerts := s.List("new")
	if len(newAlerts) != 1 {
		t.Errorf("esperado 1 new, got %d", len(newAlerts))
	}
}

func TestUpdateStatus(t *testing.T) {
	path := filepath.Join(t.TempDir(), "alerts.json")
	s := NewStore(path)

	a := NewAlert("rule", "critical", "sigma", nil, Host{})
	s.Add(a)

	if ok := s.UpdateStatus(a.AlertID, "acknowledged"); !ok {
		t.Fatal("UpdateStatus retornou false")
	}

	updated, _ := s.Get(a.AlertID)
	if updated.Status != "acknowledged" {
		t.Errorf("esperado 'acknowledged', got '%s'", updated.Status)
	}
}

func TestUpdateStatusNotFound(t *testing.T) {
	path := filepath.Join(t.TempDir(), "alerts.json")
	s := NewStore(path)

	if ok := s.UpdateStatus("non-existent", "mitigated"); ok {
		t.Error("esperado false para alerta inexistente")
	}
}

func TestPersistence(t *testing.T) {
	path := filepath.Join(t.TempDir(), "alerts.json")
	s := NewStore(path)

	a := NewAlert("persist-rule", "medium", "sigma", nil, Host{})
	s.Add(a)

	s2 := NewStore(path)
	alerts := s2.List("")
	if len(alerts) != 1 {
		t.Errorf("esperado 1 alerta apos reload, got %d", len(alerts))
	}
}

func TestNewAlertFields(t *testing.T) {
	host := Host{ID: "h1", IP: "10.0.0.1", Hostname: "web01"}
	a := NewAlert("test-rule", "high", "sigma", []string{"10.0.0.1", "evil.com"}, host)

	if a.AlertID == "" {
		t.Error("AlertID nao deveria ser vazio")
	}
	if a.Timestamp == "" {
		t.Error("Timestamp nao deveria ser vazio")
	}
	if a.RuleName != "test-rule" {
		t.Errorf("esperado 'test-rule', got '%s'", a.RuleName)
	}
	if a.Severity != "high" {
		t.Errorf("esperado 'high', got '%s'", a.Severity)
	}
	if a.Source != "sigma" {
		t.Errorf("esperado 'sigma', got '%s'", a.Source)
	}
	if a.Status != "new" {
		t.Errorf("esperado 'new', got '%s'", a.Status)
	}
	if len(a.IOCs) != 2 {
		t.Errorf("esperado 2 iocs, got %d", len(a.IOCs))
	}
	if a.Host.Hostname != "web01" {
		t.Errorf("esperado web01, got '%s'", a.Host.Hostname)
	}
}

func TestStoreConcurrency(t *testing.T) {
	path := filepath.Join(t.TempDir(), "concurrent.json")
	s := NewStore(path)

	done := make(chan bool)
	for i := 0; i < 10; i++ {
		go func() {
			a := NewAlert("concurrent", "low", "test", nil, Host{})
			s.Add(a)
			s.Get(a.AlertID)
			s.List("")
			done <- true
		}()
	}

	for i := 0; i < 10; i++ {
		<-done
	}

	if len(s.List("")) != 10 {
		t.Errorf("esperado 10 alertas concorrentes, got %d", len(s.List("")))
	}
}
