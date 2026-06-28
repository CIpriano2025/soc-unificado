package config

import (
	"encoding/json"
	"fmt"
	"net/http"
	"os"
	"time"
)

type CollectorConfig struct {
	Type     string            `json:"type"`
	ID       string            `json:"id"`
	Enabled  bool              `json:"enabled"`
	Options  map[string]string `json:"options"`
}

type AgentConfig struct {
	Collectors  []CollectorConfig `json:"collectors"`
	ServerURL   string            `json:"server_url"`
	VectorURL   string            `json:"vector_url"`
	APIKey      string            `json:"api_key"`
	BatchSize   int               `json:"batch_size"`
	Interval    int               `json:"interval"`
	LogJSON     bool              `json:"log_json"`
	LogCompact  bool              `json:"log_compact"`
}

func DefaultConfig() AgentConfig {
	return AgentConfig{
		Collectors: []CollectorConfig{
			{Type: "file_tail", ID: "syslog-default", Enabled: true, Options: map[string]string{"path": "/var/log/syslog"}},
		},
		ServerURL:  envOr("CORE_API_URL", "http://localhost:8090"),
		VectorURL:  envOr("VECTOR_URL", ""),
		APIKey:     envOr("SOC_API_KEY", ""),
		BatchSize:  50,
		Interval:   10,
		LogJSON:    true,
		LogCompact: false,
	}
}

func FetchConfig(serverURL, apiKey string, retries int) (*AgentConfig, error) {
	url := serverURL + "/api/v1/agents/config"
	client := &http.Client{Timeout: 10 * time.Second}

	for i := 0; i < retries; i++ {
		req, err := http.NewRequest("GET", url, nil)
		if err != nil {
			return nil, err
		}
		if apiKey != "" {
			req.Header.Set("Authorization", "Bearer "+apiKey)
		}

		resp, err := client.Do(req)
		if err != nil {
			if i < retries-1 {
				time.Sleep(2 * time.Second)
				continue
			}
			return nil, fmt.Errorf("fetch config after %d retries: %w", retries, err)
		}

		if resp.StatusCode == 404 {
			if resp.Body != nil {
				resp.Body.Close()
			}
			return nil, nil
		}
		if resp.StatusCode != 200 {
			if resp.Body != nil {
				resp.Body.Close()
			}
			return nil, fmt.Errorf("config server status %d", resp.StatusCode)
		}

		var cfg AgentConfig
		if err := json.NewDecoder(resp.Body).Decode(&cfg); err != nil {
			resp.Body.Close()
			return nil, fmt.Errorf("decode config: %w", err)
		}
		resp.Body.Close()
		return &cfg, nil
	}
	return nil, fmt.Errorf("fetch config failed after %d retries", retries)
}

func envOr(key, def string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return def
}
