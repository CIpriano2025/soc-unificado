package sender

import (
	"context"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"testing"

	"github.com/soc-modular/agent-go/buffer"
	"github.com/soc-modular/agent-go/collector"
)

func TestNewSender(t *testing.T) {
	path := filepath.Join(t.TempDir(), "sender.jsonl")
	buf, err := buffer.NewFileBuffer(path)
	if err != nil {
		t.Fatalf("NewFileBuffer falhou: %v", err)
	}
	defer buf.Close()

	s := NewSender("http://localhost:9999", "", buf, 50)
	if s == nil {
		t.Fatal("NewSender retornou nil")
	}
	if s.url != "http://localhost:9999" {
		t.Errorf("esperado url http://localhost:9999, got %s", s.url)
	}
}

func TestSendOneEvent(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusOK)
	}))
	defer server.Close()

	path := filepath.Join(t.TempDir(), "send.jsonl")
	buf, err := buffer.NewFileBuffer(path)
	if err != nil {
		t.Fatalf("NewFileBuffer falhou: %v", err)
	}
	defer buf.Close()

	s := NewSender(server.URL, "", buf, 50)
	evt := collector.Event{Msg: "test", Exe: "sshd"}

	if err := s.sendOne(evt); err != nil {
		t.Fatalf("sendOne falhou: %v", err)
	}
}

func TestSendOneServerError(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusInternalServerError)
	}))
	defer server.Close()

	path := filepath.Join(t.TempDir(), "error.jsonl")
	buf, err := buffer.NewFileBuffer(path)
	if err != nil {
		t.Fatalf("NewFileBuffer falhou: %v", err)
	}
	defer buf.Close()

	s := NewSender(server.URL, "", buf, 50)
	evt := collector.Event{Msg: "test"}

	if err := s.sendOne(evt); err == nil {
		t.Error("esperado erro para status 500")
	}
}

func TestStartStop(t *testing.T) {
	path := filepath.Join(t.TempDir(), "startstop.jsonl")
	buf, err := buffer.NewFileBuffer(path)
	if err != nil {
		t.Fatalf("NewFileBuffer falhou: %v", err)
	}
	defer buf.Close()

	s := NewSender("http://localhost:9999", "", buf, 50)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	ch := make(chan collector.Event, 10)
	if err := s.Start(ctx, ch); err != nil {
		t.Fatalf("Start falhou: %v", err)
	}

	ch <- collector.Event{Msg: "test"}
	s.Stop()
}

func TestDrainBuffer(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusOK)
	}))
	defer server.Close()

	path := filepath.Join(t.TempDir(), "drain.jsonl")
	buf, err := buffer.NewFileBuffer(path)
	if err != nil {
		t.Fatalf("NewFileBuffer falhou: %v", err)
	}

	for i := 0; i < 5; i++ {
		evt := collector.Event{Msg: "drain"}
		buf.Push(evt)
	}

	s := NewSender(server.URL, "", buf, 50)
	s.drainBuffer()
	buf.Close()

	if buf.Len() != 0 {
		t.Errorf("esperado buffer vazio apos drain, got %d", buf.Len())
	}
}
