package api

import (
	"encoding/json"
	"fmt"
	"os"
	"time"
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
