package identity

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"os"
	"path/filepath"
	"time"

	"github.com/soc-modular/agent-go/logutil"
)

type AgentIdentity struct {
	AgentID  string `json:"agent_id"`
	AgentKey string `json:"agent_key"`
	Hostname string `json:"hostname"`
	Server   string `json:"server"`
}

type registerResponse struct {
	AgentID  string `json:"agent_id"`
	AgentKey string `json:"agent_key"`
	Status   string `json:"status"`
}

type registerRequest struct {
	Hostname string `json:"hostname"`
	IP       string `json:"ip"`
	Version  string `json:"version"`
}

func LoadOrRegister(serverURL, identityPath string) (*AgentIdentity, error) {
	if data, err := os.ReadFile(identityPath); err == nil {
		var id AgentIdentity
		if err := json.Unmarshal(data, &id); err == nil && id.AgentID != "" && id.AgentKey != "" {
			logutil.Infof("Identidade carregada: %s (%s)", id.AgentID, id.Hostname)
			return &id, nil
		}
	}

	dir := filepath.Dir(identityPath)
	if err := os.MkdirAll(dir, 0755); err != nil {
		return nil, fmt.Errorf("criar diretorio: %w", err)
	}

	hostname, _ := os.Hostname()
	if hostname == "" {
		hostname = "unknown"
	}

	req := registerRequest{
		Hostname: hostname,
		IP:       getLocalIP(),
		Version:  "2.0.0",
	}

	body, _ := json.Marshal(req)
	resp, err := http.Post(serverURL+"/api/v1/agents/register", "application/json", bytes.NewReader(body))
	if err != nil {
		return nil, fmt.Errorf("registro: %w", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode != 201 {
		return nil, fmt.Errorf("registro status %d", resp.StatusCode)
	}

	var reg registerResponse
	if err := json.NewDecoder(resp.Body).Decode(&reg); err != nil {
		return nil, fmt.Errorf("decode resposta: %w", err)
	}

	ident := &AgentIdentity{
		AgentID:  reg.AgentID,
		AgentKey: reg.AgentKey,
		Hostname: hostname,
		Server:   serverURL,
	}

	data, _ := json.Marshal(ident)
	os.WriteFile(identityPath, data, 0600)

	logutil.Infof("Agente registrado: %s (status: %s) — chave salva em %s", ident.AgentID, reg.Status, identityPath)
	return ident, nil
}

func getLocalIP() string {
	addrs, _ := os.Hostname()
	return addrs
}

func (id *AgentIdentity) WaitApproval(ctx context.Context, serverURL string, timeout time.Duration) error {
	ctx, cancel := context.WithTimeout(ctx, timeout)
	defer cancel()

	client := &http.Client{Timeout: 10 * time.Second}

	for {
		select {
		case <-ctx.Done():
			return fmt.Errorf("timeout aguardando aprovacao (%v)", timeout)
		default:
		}

		req, _ := http.NewRequestWithContext(ctx, "GET", serverURL+"/api/v1/agents?status=approved", nil)

		resp, err := client.Do(req)
		if err == nil {
			var agents []map[string]interface{}
			if json.NewDecoder(resp.Body).Decode(&agents) == nil {
				for _, a := range agents {
					if a["agent_id"] == id.AgentID && a["status"] == "approved" {
						resp.Body.Close()
						logutil.Info("Agente aprovado pelo administrador!")
						return nil
					}
				}
			}
			resp.Body.Close()
		}
		logutil.Infof("Aguardando aprovacao do administrador... (verifique o painel SOC)")
		time.Sleep(10 * time.Second)
	}
}
