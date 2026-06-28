package sender

import (
	"bytes"
	"context"
	"crypto/tls"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"time"

	"github.com/soc-modular/agent-go/buffer"
	"github.com/soc-modular/agent-go/collector"
	"github.com/soc-modular/agent-go/logutil"
)

type Sender struct {
	url       string
	apiKey    string
	client    *http.Client
	buffer    buffer.Buffer
	stopCh    chan struct{}
	retryWait time.Duration
	batchSize int
}

func NewSender(url, apiKey string, buf buffer.Buffer, batchSize int) *Sender {
	tr := &http.Transport{
		TLSClientConfig: &tls.Config{InsecureSkipVerify: true},
		MaxIdleConns:    10,
		IdleConnTimeout: 30 * time.Second,
	}

	return &Sender{
		url:    url,
		apiKey: apiKey,
		client: &http.Client{
			Transport: tr,
			Timeout:   30 * time.Second,
		},
		buffer:    buf,
		stopCh:    make(chan struct{}),
		retryWait: 5 * time.Second,
		batchSize: batchSize,
	}
}

func (s *Sender) Start(ctx context.Context, incoming <-chan collector.Event) error {
	go func() {
		var batch []collector.Event
		flushTick := time.NewTicker(5 * time.Second)
		defer flushTick.Stop()

		for {
			select {
			case evt := <-incoming:
				batch = append(batch, evt)
				if len(batch) >= s.batchSize {
					s.sendBatch(batch)
					batch = nil
				}
			case <-flushTick.C:
				if len(batch) > 0 {
					s.sendBatch(batch)
					batch = nil
				}
			case <-ctx.Done():
				if len(batch) > 0 {
					s.sendBatch(batch)
				}
				return
			case <-s.stopCh:
				if len(batch) > 0 {
					s.sendBatch(batch)
				}
				return
			}
		}
	}()

	go func() {
		ticker := time.NewTicker(s.retryWait)
		defer ticker.Stop()
		for {
			select {
			case <-ticker.C:
				s.drainBuffer()
			case <-ctx.Done():
				return
			case <-s.stopCh:
				return
			}
		}
	}()

	return nil
}

func (s *Sender) Stop() error {
	close(s.stopCh)
	return nil
}

func (s *Sender) drainBuffer() {
	for i := 0; i < 100 && s.buffer.Len() > 0; i++ {
		evt, err := s.buffer.Pop()
		if err != nil || evt == nil {
			break
		}
		if err := s.sendOne(*evt); err != nil {
			logutil.Errorf("reenvio bufferizado falhou (evento descartado): %v", err)
		}
	}
}

func (s *Sender) sendBatch(events []collector.Event) {
	if len(events) == 0 {
		return
	}
	body, err := json.Marshal(events)
	if err != nil {
		logutil.Errorf("batch serializacao: %v, descartando %d eventos", err, len(events))
		return
	}

	req, err := http.NewRequest("POST", s.url, bytes.NewReader(body))
	if err != nil {
		logutil.Errorf("batch request: %v, descartando %d eventos", err, len(events))
		return
	}
	req.Header.Set("Content-Type", "application/json")
	if s.apiKey != "" {
		req.Header.Set("Authorization", "Bearer "+s.apiKey)
	}

	resp, err := s.client.Do(req)
	if err != nil {
		logutil.Errorf("batch envio: %v, descartando %d eventos", err, len(events))
		return
	}
	defer resp.Body.Close()
	io.Copy(io.Discard, resp.Body)

	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		logutil.Warnf("batch status %d, descartando %d eventos", resp.StatusCode, len(events))
		return
	}
	logutil.Infof("batch enviado: %d eventos (status %d)", len(events), resp.StatusCode)
}

func (s *Sender) sendOne(event collector.Event) error {
	body, err := json.Marshal(event)
	if err != nil {
		return fmt.Errorf("serializacao: %w", err)
	}

	req, err := http.NewRequest("POST", s.url, bytes.NewReader(body))
	if err != nil {
		return fmt.Errorf("request: %w", err)
	}
	req.Header.Set("Content-Type", "application/json")
	if s.apiKey != "" {
		req.Header.Set("Authorization", "Bearer "+s.apiKey)
	}

	resp, err := s.client.Do(req)
	if err != nil {
		return fmt.Errorf("conexao: %w", err)
	}
	defer resp.Body.Close()
	io.Copy(io.Discard, resp.Body)

	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		return fmt.Errorf("status %d", resp.StatusCode)
	}
	return nil
}

func GetEnvURL() string {
	url := os.Getenv("CORE_API_URL")
	if url == "" {
		url = os.Getenv("VECTOR_URL")
	}
	if url == "" {
		url = "http://localhost:8090"
	}
	return url
}

func GetEnvAPIKey() string {
	return os.Getenv("SOC_API_KEY")
}
