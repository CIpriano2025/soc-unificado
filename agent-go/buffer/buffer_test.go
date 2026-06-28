package buffer

import (
	"os"
	"path/filepath"
	"testing"

	"github.com/soc-modular/agent-go/collector"
)

func TestNewFileBuffer(t *testing.T) {
	path := filepath.Join(t.TempDir(), "test.jsonl")
	buf, err := NewFileBuffer(path)
	if err != nil {
		t.Fatalf("NewFileBuffer falhou: %v", err)
	}
	defer buf.Close()

	if buf.Len() != 0 {
		t.Errorf("esperado 0 eventos, got %d", buf.Len())
	}
}

func TestPushAndPop(t *testing.T) {
	path := filepath.Join(t.TempDir(), "test.jsonl")
	buf, err := NewFileBuffer(path)
	if err != nil {
		t.Fatalf("NewFileBuffer falhou: %v", err)
	}
	defer buf.Close()

	evt := collector.Event{Msg: "test event", Exe: "sshd"}
	if err := buf.Push(evt); err != nil {
		t.Fatalf("Push falhou: %v", err)
	}

	if buf.Len() != 1 {
		t.Errorf("esperado 1, got %d", buf.Len())
	}

	popped, err := buf.Pop()
	if err != nil {
		t.Fatalf("Pop falhou: %v", err)
	}
	if popped == nil {
		t.Fatal("Pop retornou nil")
	}
	if popped.Msg != "test event" {
		t.Errorf("esperado 'test event', got '%s'", popped.Msg)
	}

	if buf.Len() != 0 {
		t.Errorf("esperado 0 apos pop, got %d", buf.Len())
	}
}

func TestPopEmpty(t *testing.T) {
	path := filepath.Join(t.TempDir(), "empty.jsonl")
	buf, err := NewFileBuffer(path)
	if err != nil {
		t.Fatalf("NewFileBuffer falhou: %v", err)
	}
	defer buf.Close()

	popped, err := buf.Pop()
	if err != nil {
		t.Fatalf("Pop em buffer vazio falhou: %v", err)
	}
	if popped != nil {
		t.Error("esperado nil para buffer vazio")
	}
}

func TestBufferMaxEvents(t *testing.T) {
	path := filepath.Join(t.TempDir(), "max.jsonl")
	buf, err := NewFileBuffer(path)
	if err != nil {
		t.Fatalf("NewFileBuffer falhou: %v", err)
	}
	defer buf.Close()

	for i := 0; i < MaxBufferEvents; i++ {
		evt := collector.Event{Msg: "test"}
		if err := buf.Push(evt); err != nil {
			t.Fatalf("Push %d falhou: %v", i, err)
		}
	}

	evt := collector.Event{Msg: "overflow"}
	if err := buf.Push(evt); err == nil {
		t.Error("esperado erro de buffer cheio")
	}
}

func TestBufferPersistence(t *testing.T) {
	path := filepath.Join(t.TempDir(), "persist.jsonl")
	buf, err := NewFileBuffer(path)
	if err != nil {
		t.Fatalf("NewFileBuffer falhou: %v", err)
	}

	evt := collector.Event{Msg: "persistente"}
	if err := buf.Push(evt); err != nil {
		t.Fatalf("Push falhou: %v", err)
	}
	buf.Close()

	buf2, err := NewFileBuffer(path)
	if err != nil {
		t.Fatalf("NewFileBuffer falhou: %v", err)
	}
	defer buf2.Close()

	if buf2.Len() != 1 {
		t.Errorf("esperado 1 evento apos reload, got %d", buf2.Len())
	}
}

func TestFileBufferClose(t *testing.T) {
	path := filepath.Join(t.TempDir(), "close.jsonl")
	buf, err := NewFileBuffer(path)
	if err != nil {
		t.Fatalf("NewFileBuffer falhou: %v", err)
	}

	if err := buf.Close(); err != nil {
		t.Fatalf("Close falhou: %v", err)
	}

	if _, err := os.Stat(path); os.IsNotExist(err) {
		t.Error("arquivo nao deveria ser deletado no close")
	}
}
