package collectors

import (
	"os"
	"testing"
	"time"
)

func TestFIMStatFile(t *testing.T) {
	f, err := os.CreateTemp("", "fim-test-*")
	if err != nil {
		t.Fatal(err)
	}
	defer os.Remove(f.Name())
	f.WriteString("test data")
	f.Close()

	entry := statFile(f.Name(), false)
	if entry == nil {
		t.Fatal("statFile returned nil")
	}
	if entry.Size != 9 {
		t.Errorf("expected size 9, got %d", entry.Size)
	}
	if entry.ModTime == 0 {
		t.Error("expected non-zero mtime")
	}
}

func TestFIMStatFileWithHash(t *testing.T) {
	f, err := os.CreateTemp("", "fim-hash-*")
	if err != nil {
		t.Fatal(err)
	}
	defer os.Remove(f.Name())
	f.WriteString("test data")
	f.Close()

	entry := statFile(f.Name(), true)
	if entry == nil {
		t.Fatal("statFile returned nil")
	}
	if entry.Hash == "" {
		t.Fatal("expected non-empty hash")
	}
	if len(entry.Hash) != 64 {
		t.Errorf("expected 64 hex chars, got %d: %s", len(entry.Hash), entry.Hash)
	}
}

func TestFIMSnapshotNewFile(t *testing.T) {
	dir, err := os.MkdirTemp("", "fim-snap-*")
	if err != nil {
		t.Fatal(err)
	}
	defer os.RemoveAll(dir)

	cfg := fimDirConfig{path: dir, recursive: false, hash: false}
	c := &FIMCollector{
		snapshot: make(map[string]*fileEntry),
	}

	events := c.walkDir(cfg)
	if len(events) != 0 {
		t.Errorf("expected 0 for empty dir, got %d", len(events))
	}

	f, _ := os.CreateTemp(dir, "new-*")
	f.WriteString("hello")
	f.Close()

	events = c.walkDir(cfg)
	if len(events) != 1 {
		t.Fatalf("expected 1 (new), got %d", len(events))
	}
	if events[0].Msg != "new" {
		t.Errorf("expected 'new', got '%s'", events[0].Msg)
	}

	events = c.walkDir(cfg)
	if len(events) != 0 {
		t.Errorf("expected 0 (no changes), got %d", len(events))
	}
}

func TestFIMSnapshotModified(t *testing.T) {
	dir, err := os.MkdirTemp("", "fim-mod-*")
	if err != nil {
		t.Fatal(err)
	}
	defer os.RemoveAll(dir)

	cfg := fimDirConfig{path: dir, recursive: false, hash: false}
	c := &FIMCollector{
		snapshot: make(map[string]*fileEntry),
	}

	f, _ := os.CreateTemp(dir, "mod-*")
	f.WriteString("v1")
	f.Close()

	c.walkDir(cfg)

	time.Sleep(100 * time.Millisecond)
	os.WriteFile(f.Name(), []byte("v2 is longer content"), 0644)

	events := c.walkDir(cfg)
	if len(events) != 1 {
		t.Fatalf("expected 1 (modified), got %d", len(events))
	}
	if events[0].Msg != "modified" {
		t.Errorf("expected 'modified', got '%s'", events[0].Msg)
	}
}

func TestFIMSnapshotDeleted(t *testing.T) {
	dir, err := os.MkdirTemp("", "fim-del-*")
	if err != nil {
		t.Fatal(err)
	}
	defer os.RemoveAll(dir)

	cfg := fimDirConfig{path: dir, recursive: false, hash: false}
	c := &FIMCollector{
		snapshot: make(map[string]*fileEntry),
	}

	f, _ := os.CreateTemp(dir, "del-*")
	f.WriteString("bye")
	f.Close()

	c.walkDir(cfg)
	os.Remove(f.Name())

	events := c.walkDir(cfg)
	if len(events) != 1 {
		t.Fatalf("expected 1 (deleted), got %d", len(events))
	}
	if events[0].Msg != "deleted" {
		t.Errorf("expected 'deleted', got '%s'", events[0].Msg)
	}
}

func TestFIMEventStruct(t *testing.T) {
	c := &FIMCollector{}
	evt := c.makeEvent("modified", "/etc/shadow", "srv01", "10.0.0.1",
		&fileEntry{Size: 200, ModTime: 1234, Hash: "def", Mode: 0644},
		&fileEntry{Size: 100, ModTime: 1000, Hash: "abc", Mode: 0644})
	if evt.Exe != "/etc/shadow" {
		t.Errorf("Exe: expected /etc/shadow, got %s", evt.Exe)
	}
	if evt.Msg != "modified" {
		t.Errorf("Msg: expected modified, got %s", evt.Msg)
	}
	if evt.File.Size != 200 {
		t.Errorf("File.Size: expected 200, got %d", evt.File.Size)
	}
	if evt.File.Hash != "def" {
		t.Errorf("File.Hash: expected def, got %s", evt.File.Hash)
	}
	if len(evt.Tags) != 3 || evt.Tags[0] != "fim" {
		t.Errorf("Tags: expected [fim ...], got %v", evt.Tags)
	}
}
