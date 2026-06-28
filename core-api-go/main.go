package main

import (
	"encoding/json"
	"fmt"
	"net/http"
	"os"
	"time"

	"github.com/soc-modular/core-api-go/api"
)

type logEntry struct {
	Timestamp string `json:"timestamp"`
	Level     string `json:"level"`
	Module    string `json:"module"`
	Message   string `json:"message"`
}

func logJSON(level, module, msg string, fields ...interface{}) {
	entry := logEntry{
		Timestamp: time.Now().UTC().Format(time.RFC3339),
		Level:     level,
		Module:    module,
		Message:   fmt.Sprintf(msg, fields...),
	}
	json.NewEncoder(os.Stdout).Encode(entry)
}

func getEnv(key, fallback string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return fallback
}

func main() {
	dbPath := getEnv("DB_PATH", "/opt/soc/core-api/alerts.json")
	agentsPath := getEnv("AGENTS_DB_PATH", "/opt/soc/core-api/agents.json")

	store := api.NewStore(dbPath)
	handler := api.NewHandler(store)
	agentStore := api.NewAgentStore(agentsPath)
	agentHandler := api.NewAgentHandler(agentStore)

	mux := http.NewServeMux()

	mux.HandleFunc("/api/v1/health", handler.HealthCheck)
	mux.HandleFunc("/api/v1/health/ready", handler.ReadinessCheck)
	mux.HandleFunc("/api/v1/alerts", handler.ListAlerts)
	mux.HandleFunc("/api/v1/alerts/", handler.AlertAction)
	mux.HandleFunc("/api/v1/events/internal", handler.EventInternal)

	mux.HandleFunc("/api/v1/agents/register", agentHandler.Register)
	mux.HandleFunc("/api/v1/agents", agentHandler.ListAgents)
	mux.HandleFunc("/api/v1/agents/", agentHandler.AgentAction)

	registerWebUI(mux)

	port := getEnv("PORT", "8090")

	rl := newRateLimiter(30, time.Second)
	server := rateLimitMiddleware(authMiddleware(mux), rl)

	logJSON("info", "core-api", "Core API iniciada na porta %s (db: %s, agents: %s) | rate limit: 30 req/s/IP", port, dbPath, agentsPath)
	if err := http.ListenAndServe(":"+port, server); err != nil {
		logJSON("fatal", "core-api", "Erro ao iniciar servidor: %v", err)
		os.Exit(1)
	}
}
