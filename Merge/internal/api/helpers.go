package api

import (
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"time"

	"merge/internal/orchestrator"
)

func writeJSON(w http.ResponseWriter, code int, v interface{}) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	_ = json.NewEncoder(w).Encode(v)
}

func decodeBody(w http.ResponseWriter, r *http.Request, v interface{}) bool {
	if r.Method == "GET" {
		return true
	}
	if err := json.NewDecoder(r.Body).Decode(v); err != nil {
		writeJSON(w, 400, map[string]string{"error": "bad json: " + err.Error()})
		return false
	}
	return true
}

func filepathAbs(p string) (string, error) {
	abs, err := filepath.Abs(p)
	if err != nil {
		return "", err
	}
	if _, err := os.Stat(abs); err != nil {
		if mkErr := os.MkdirAll(abs, 0o755); mkErr != nil {
			return "", mkErr
		}
	}
	return abs, nil
}

func osReadFile(p string) ([]byte, error) { return os.ReadFile(p) }

func envOr(key, def string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return def
}

func taskIDFromPath(p string) string {
	parts := strings.Split(strings.Trim(p, "/"), "/")
	if len(parts) >= 3 && parts[1] == "tasks" {
		return parts[2]
	}
	return ""
}

// currentTaskStatus reads the in-memory task status (set by engine goroutines).
func currentTaskStatus(id string) string {
	if t := globalServer.getTask(id); t != nil {
		return t.Status
	}
	return ""
}

var globalServer *Server

// SetGlobal wires the server for helper lookups (called once at boot).
func SetGlobal(s *Server) { globalServer = s }

func logMiddleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()
		next.ServeHTTP(w, r)
		if r.URL.Path != "/health" {
			log.Printf("%s %s (%s)", r.Method, r.URL.Path, time.Since(start).Round(time.Millisecond))
		}
	})
}

var _ = fmt.Sprintf
var _ = orchestrator.Event{}
