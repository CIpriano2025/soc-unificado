package api

import (
	"encoding/json"
	"net/http"
	"strings"
)

type RegisterRequest struct {
	Hostname string `json:"hostname"`
	IP       string `json:"ip"`
	Version  string `json:"version,omitempty"`
}

type AgentHandler struct {
	agents *AgentStore
}

func NewAgentHandler(agents *AgentStore) *AgentHandler {
	return &AgentHandler{agents: agents}
}

func (h *AgentHandler) Register(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}
	var req RegisterRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid json: "+err.Error())
		return
	}
	if req.Hostname == "" {
		writeError(w, http.StatusBadRequest, "hostname is required")
		return
	}
	agent := h.agents.Register(req.Hostname, req.IP, req.Version)
	logJSON("info", "core-api", "Agente registrado: %s (%s) - status: %s", agent.Hostname, agent.IP, agent.Status)
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(http.StatusCreated)
	json.NewEncoder(w).Encode(agent)
}

func (h *AgentHandler) ListAgents(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}
	status := r.URL.Query().Get("status")
	agents := h.agents.List(status)
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(agents)
}

func (h *AgentHandler) AgentAction(w http.ResponseWriter, r *http.Request) {
	parts := strings.Split(strings.Trim(r.URL.Path, "/"), "/")
	if len(parts) < 4 {
		writeError(w, http.StatusBadRequest, "invalid path")
		return
	}
	agentID := parts[3]
	action := ""
	if len(parts) >= 5 {
		action = parts[4]
	}

	switch {
	case r.Method == http.MethodPut && action == "approve":
		if h.agents.Approve(agentID) {
			logJSON("info", "core-api", "Agente aprovado: %s", agentID)
			w.Header().Set("Content-Type", "application/json")
			json.NewEncoder(w).Encode(map[string]string{"status": "approved", "agent_id": agentID})
		} else {
			writeError(w, http.StatusNotFound, "agent not found")
		}

	case r.Method == http.MethodPut && action == "block":
		if h.agents.Block(agentID) {
			logJSON("info", "core-api", "Agente bloqueado: %s", agentID)
			w.Header().Set("Content-Type", "application/json")
			json.NewEncoder(w).Encode(map[string]string{"status": "blocked", "agent_id": agentID})
		} else {
			writeError(w, http.StatusNotFound, "agent not found")
		}

	case r.Method == http.MethodDelete:
		if h.agents.Delete(agentID) {
			logJSON("info", "core-api", "Agente removido: %s", agentID)
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(http.StatusNoContent)
		} else {
			writeError(w, http.StatusNotFound, "agent not found")
		}

	default:
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
	}
}
