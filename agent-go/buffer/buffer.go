package buffer

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"
	"sync"

	"github.com/soc-modular/agent-go/collector"
)

const (
	MaxBufferEvents = 10000
	MaxBufferBytes  = 10 * 1024 * 1024
)

type Buffer interface {
	Push(event collector.Event) error
	Pop() (*collector.Event, error)
	Len() int
	Close() error
}

type FileBuffer struct {
	path   string
	mu     sync.Mutex
	events []collector.Event
	file   *os.File
}

func NewFileBuffer(path string) (*FileBuffer, error) {
	f, err := os.OpenFile(path, os.O_APPEND|os.O_CREATE|os.O_RDWR, 0644)
	if err != nil {
		return nil, fmt.Errorf("erro ao abrir buffer: %w", err)
	}

	events := make([]collector.Event, 0)
	f.Seek(0, 0)
	scanner := bufio.NewScanner(f)
	for scanner.Scan() {
		line := scanner.Bytes()
		if len(line) == 0 {
			continue
		}
		var evt collector.Event
		if err := json.Unmarshal(line, &evt); err != nil {
			continue
		}
		events = append(events, evt)
	}

	return &FileBuffer{
		path:   path,
		file:   f,
		events: events,
	}, nil
}

func (b *FileBuffer) Push(event collector.Event) error {
	b.mu.Lock()
	defer b.mu.Unlock()

	if len(b.events) >= MaxBufferEvents {
		return fmt.Errorf("buffer cheio: max %d eventos", MaxBufferEvents)
	}

	info, err := b.file.Stat()
	if err == nil && info.Size() >= MaxBufferBytes {
		return fmt.Errorf("buffer cheio: max %d bytes", MaxBufferBytes)
	}

	data, err := json.Marshal(event)
	if err != nil {
		return fmt.Errorf("erro ao serializar evento: %w", err)
	}

	if _, err := b.file.Write(append(data, '\n')); err != nil {
		return fmt.Errorf("erro ao escrever no buffer: %w", err)
	}
	b.events = append(b.events, event)
	return nil
}

func (b *FileBuffer) Pop() (*collector.Event, error) {
	b.mu.Lock()
	defer b.mu.Unlock()

	if len(b.events) == 0 {
		return nil, nil
	}

	evt := b.events[0]
	b.events = b.events[1:]

	if len(b.events) == 0 {
		b.file.Truncate(0)
		b.file.Seek(0, 0)
	}

	return &evt, nil
}

func (b *FileBuffer) Len() int {
	b.mu.Lock()
	defer b.mu.Unlock()
	return len(b.events)
}

func (b *FileBuffer) Close() error {
	return b.file.Close()
}
