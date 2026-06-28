package logutil

import (
	"encoding/json"
	"fmt"
	"os"
	"time"
)

type LogLevel string

const (
	LevelDebug LogLevel = "debug"
	LevelInfo  LogLevel = "info"
	LevelWarn  LogLevel = "warn"
	LevelError LogLevel = "error"
	LevelFatal LogLevel = "fatal"
)

type LogEntry struct {
	Timestamp string   `json:"timestamp"`
	Level     LogLevel `json:"level"`
	Module    string   `json:"module"`
	Message   string   `json:"message"`
	ExitCode  int      `json:"exit_code,omitempty"`
}

var (
	Module  = "agent"
	JSONLog = false
	Compact = false
)

func log(level LogLevel, msg string) {
	entry := LogEntry{
		Timestamp: time.Now().UTC().Format(time.RFC3339),
		Level:     level,
		Module:    Module,
		Message:   msg,
	}
	if JSONLog {
		enc := json.NewEncoder(os.Stderr)
		if Compact {
			enc.SetIndent("", "")
		}
		enc.Encode(entry)
	} else {
		if Compact {
			fmt.Fprintf(os.Stderr, "[%s] %s: %s\n", level, Module, msg)
		} else {
			fmt.Fprintf(os.Stderr, "%s [%s] [%s] %s\n", entry.Timestamp, level, Module, msg)
		}
	}
}

func Debug(msg string)                            { log(LevelDebug, msg) }
func Info(msg string)                             { log(LevelInfo, msg) }
func Warn(msg string)                             { log(LevelWarn, msg) }
func Error(msg string)                            { log(LevelError, msg) }
func Infof(format string, args ...interface{})    { log(LevelInfo, fmt.Sprintf(format, args...)) }
func Warnf(format string, args ...interface{})    { log(LevelWarn, fmt.Sprintf(format, args...)) }
func Errorf(format string, args ...interface{})   { log(LevelError, fmt.Sprintf(format, args...)) }

func Fatalf(format string, args ...interface{}) {
	msg := fmt.Sprintf(format, args...)
	entry := LogEntry{
		Timestamp: time.Now().UTC().Format(time.RFC3339),
		Level:     LevelFatal,
		Module:    Module,
		Message:   msg,
		ExitCode:  1,
	}
	if JSONLog {
		json.NewEncoder(os.Stderr).Encode(entry)
	} else {
		fmt.Fprintf(os.Stderr, "%s [%s] [%s] %s\n", entry.Timestamp, LevelFatal, Module, msg)
	}
	os.Exit(1)
}

func ExitCode(code int) {
	os.Exit(code)
}
