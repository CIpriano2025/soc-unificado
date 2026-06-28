package api

import (
	"encoding/json"
	"net/http"
	"strings"
)

type EventInternal struct {
	Action  string `json:"action"`
	AlertID string `json:"alert_id"`
	Message string `json:"message"`
}

type ActionRequest struct {
	Action     string `json:"action"`
	ApprovedBy string `json:"approved_by"`
}

type ErrorResponse struct {
	Error string `json:"error"`
}

type Handler struct {
	store *Store
}

func NewHandler(store *Store) *Handler {
	return &Handler{store: store}
}

func (h *Handler) HealthCheck(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "application/json")
	alerts := h.store.List("")
	json.NewEncoder(w).Encode(map[string]interface{}{
		"status":     "healthy",
		"alerts":     len(alerts),
		"version":    "2.0.0",
		"module":     "core-api",
	})
}

func (h *Handler) ReadinessCheck(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "application/json")
	alerts := h.store.List("")
	ready := true
	msg := "ready"
	if alerts == nil {
		ready = false
		msg = "store not initialized"
	}
	json.NewEncoder(w).Encode(map[string]interface{}{
		"status":  msg,
		"ready":   ready,
		"alerts":  len(alerts),
		"version": "2.0.0",
	})
}

func (h *Handler) ListAlerts(w http.ResponseWriter, r *http.Request) {
	switch r.Method {
	case http.MethodGet:
		status := r.URL.Query().Get("status")
		alerts := h.store.List(status)
		w.Header().Set("Content-Type", "application/json")
		if r.URL.Query().Get("compact") == "true" {
			json.NewEncoder(w).Encode(h.store.CompactList(alerts))
			return
		}
		json.NewEncoder(w).Encode(alerts)
	case http.MethodPost:
		var alert Alert
		if err := json.NewDecoder(r.Body).Decode(&alert); err != nil {
			writeError(w, http.StatusBadRequest, "invalid json: "+err.Error())
			return
		}
		if alert.AlertID == "" {
			alert = NewAlert(alert.RuleName, alert.Severity, alert.Source, alert.IOCs, alert.Host)
		}
		if alert.Status == "" {
			alert.Status = "new"
		}
		h.store.Add(alert)
		logJSON("info", "core-api", "Alerta recebido: %s (%s) - %s", alert.RuleName, alert.Severity, alert.AlertID)
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(http.StatusCreated)
		json.NewEncoder(w).Encode(alert)
	default:
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
	}
}

func (h *Handler) EventInternal(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}
	var evt EventInternal
	if err := json.NewDecoder(r.Body).Decode(&evt); err != nil {
		writeError(w, http.StatusBadRequest, "invalid json: "+err.Error())
		return
	}
	logJSON("info", "core-api", "Evento interno: action=%s alert_id=%s msg=%s", evt.Action, evt.AlertID, evt.Message)
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(http.StatusAccepted)
	json.NewEncoder(w).Encode(map[string]string{"status": "received"})
}

func (h *Handler) AlertAction(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}
	parts := strings.Split(r.URL.Path, "/")
	if len(parts) < 5 {
		writeError(w, http.StatusBadRequest, "invalid path")
		return
	}
	alertID := parts[4]

	var req ActionRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid json: "+err.Error())
		return
	}
	if req.Action == "" {
		writeError(w, http.StatusBadRequest, "action is required")
		return
	}
	if req.ApprovedBy == "" {
		writeError(w, http.StatusBadRequest, "approved_by is required")
		return
	}

	alert, ok := h.store.Get(alertID)
	if !ok {
		writeError(w, http.StatusNotFound, "alert not found")
		return
	}

	logJSON("info", "core-api", "Acao no alerta %s: %s (aprovado por: %s)", alertID, req.Action, req.ApprovedBy)

	switch req.Action {
	case "acknowledge":
		h.store.UpdateStatus(alertID, "acknowledged")
	case "approve_block":
		h.store.UpdateStatus(alertID, "approved")
	case "pending":
		h.store.UpdateStatus(alertID, "pending_approval")
	case "mitigate":
		h.store.UpdateStatus(alertID, "mitigated")
	case "isolate_host":
		h.store.UpdateStatus(alertID, "mitigated")
		logJSON("warn", "core-api", "ISOLAR host: %s (%s)", alert.Host.Hostname, alert.Host.IP)
	default:
		writeError(w, http.StatusBadRequest, "unknown action: "+req.Action)
		return
	}

	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(map[string]string{"status": "ok", "alert_id": alertID})
}

func writeError(w http.ResponseWriter, code int, msg string) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	json.NewEncoder(w).Encode(ErrorResponse{Error: msg})
}
