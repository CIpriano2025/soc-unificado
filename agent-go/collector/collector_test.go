package collector

import (
	"context"
	"testing"
	"time"
)

func TestNewEvent(t *testing.T) {
	evt := NewEvent("192.168.1.1", "server01", "root", "sshd", "inbound", "Failed password")
	if evt.Msg != "Failed password" {
		t.Errorf("esperado 'Failed password', got '%s'", evt.Msg)
	}
	if evt.IP != "192.168.1.1" {
		t.Errorf("esperado 192.168.1.1, got %s", evt.IP)
	}
	if evt.Hostname != "server01" {
		t.Errorf("esperado server01, got %s", evt.Hostname)
	}
	if evt.User != "root" {
		t.Errorf("esperado root, got %s", evt.User)
	}
	if evt.Exe != "sshd" {
		t.Errorf("esperado sshd, got %s", evt.Exe)
	}
	if evt.Direction != "inbound" {
		t.Errorf("esperado inbound, got %s", evt.Direction)
	}
	if evt.Timestamp == "" {
		t.Error("Timestamp nao deveria ser vazio")
	}
}

func TestNewEventTimestamp(t *testing.T) {
	before := time.Now().UTC().Format(time.RFC3339)
	evt := NewEvent("", "", "", "", "", "")
	after := time.Now().UTC().Format(time.RFC3339)

	if evt.Timestamp < before || evt.Timestamp > after {
		t.Errorf("timestamp fora do intervalo esperado: %s", evt.Timestamp)
	}
}

func TestFakeCollector(t *testing.T) {
	c := NewFakeCollector(1 * time.Millisecond)
	if c == nil {
		t.Fatal("NewFakeCollector retornou nil")
	}

	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	ch := make(chan Event, 10)
	if err := c.Start(ctx, ch); err != nil {
		t.Fatalf("Start falhou: %v", err)
	}

	select {
	case evt := <-ch:
		if evt.Msg == "" {
			t.Error("evento nao deveria ter msg vazia")
		}
	case <-time.After(100 * time.Millisecond):
		t.Fatal("timeout esperando evento")
	}

	c.Stop()
}
