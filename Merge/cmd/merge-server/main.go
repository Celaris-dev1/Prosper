package main

import (
	"context"
	"flag"
	"fmt"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync/atomic"
	"time"

	"merge/internal/api"
	"merge/internal/audit"
	"merge/internal/auth"
	contextengine "merge/internal/context"
	"merge/internal/orchestrator"
	"merge/internal/providers"
	"merge/internal/qualitygate"
	"merge/internal/router"
	"merge/internal/sandbox"
	"merge/internal/store"
	"gopkg.in/yaml.v3"
)

func contextWithTimeout(ms int64) (context.Context, context.CancelFunc) {
	return context.WithTimeout(context.Background(), time.Duration(ms))
}

func yamlV3Unmarshal(b []byte, v any) error { return yaml.Unmarshal(b, v) }

func envOr(key, def string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return def
}

// RoutingMetrics counters exposed via /metrics. The router records each
// cascade decision so the dashboard can chart local escape rate.
type RoutingMetrics struct {
	TotalDecisions uint64
	LocalDecisions uint64
	CloudDecisions uint64
	ForcedLocal    uint64 // budget exhausted or no cloud fallback
}

func (m *RoutingMetrics) Record(tier string, forced bool) {
	atomic.AddUint64(&m.TotalDecisions, 1)
	switch tier {
	case "local":
		atomic.AddUint64(&m.LocalDecisions, 1)
	case "cloud":
		atomic.AddUint64(&m.CloudDecisions, 1)
	}
	if forced {
		atomic.AddUint64(&m.ForcedLocal, 1)
	}
}

func (m *RoutingMetrics) Snapshot() (uint64, uint64, uint64, uint64) {
	return atomic.LoadUint64(&m.TotalDecisions),
		atomic.LoadUint64(&m.LocalDecisions),
		atomic.LoadUint64(&m.CloudDecisions),
		atomic.LoadUint64(&m.ForcedLocal)
}

func main() {
	addr := flag.String("addr", envOr("MERGE_ADDR", ":8080"), "listen address")
	registryPath := flag.String("registry", envOr("MERGE_REGISTRY", "infrastructure/models.yaml"), "model registry path")
	repoPath := flag.String("repo", envOr("MERGE_REPO", "."), "repo to index for context")
	flag.Parse()

	// ---- registry ----
	if _, err := os.Stat(*registryPath); err != nil {
		*registryPath = "infrastructure/models.yaml"
	}
	reg, err := router.NewRegistry(*registryPath)
	if err != nil {
		log.Fatalf("registry: %v", err)
	}

	// ---- provider chain (loaded from registry) ----
	specs := reg.BuildProviders()
	chainProviders := make([]providers.Provider, 0, len(specs))
	for _, s := range specs {
		chainProviders = append(chainProviders, providers.Provider{
			Name: s.Name, BaseURL: s.BaseURL, APIKey: s.APIKey,
			Models: s.Models, Priority: s.Priority,
		})
		log.Printf("provider: %s (priority=%d, models=%v, key=%s)",
			s.Name, s.Priority, s.Models, maskKey(s.APIKey))
	}
	if len(chainProviders) == 0 {
		log.Fatal("no providers configured in registry")
	}
	chain := providers.NewChain(chainProviders)

	budget := router.NewBudget()
	if cap := os.Getenv("MERGE_BUDGET_USD"); cap != "" {
		var usd float64
		fmt.Sscan(cap, &usd)
		budget.SetCap("default", usd)
	}

	// ---- context engine: index the repo at boot ----
	eng := contextengine.NewEngine()
	absRepo, _ := filepath.Abs(*repoPath)
	if stats, err := eng.Index(absRepo); err == nil {
		log.Printf("context engine indexed %d files → %d chunks in %dms", stats.Files, stats.Chunks, stats.DurationMS)
	} else {
		log.Printf("context index skipped: %v", err)
	}

	// ---- .merge-rules ----
	reg.LoadMergeRules(absRepo)
	if reg.MergeRules != "" {
		log.Printf(".merge-rules loaded (%d bytes)", len(reg.MergeRules))
	}

	// ---- audit ----
	if err := os.MkdirAll(filepath.Dir(envOr("MERGE_AUDIT", "logs/audit.jsonl")), 0o755); err != nil {
		log.Fatalf("mkdir audit: %v", err)
	}
	auditLog, err := audit.NewLog(envOr("MERGE_AUDIT", "logs/audit.jsonl"))
	if err != nil {
		log.Fatalf("audit log: %v", err)
	}

	// ---- durable task store (Phase 3 prep) ----
	dataDir := envOr("MERGE_DATA", "data")
	st, err := store.Open(dataDir)
	if err != nil {
		log.Fatalf("store: %v", err)
	}
	defer st.Close()

	// ---- auth (spec §3.6 v0.1: local users + API keys) ----
	var authr *auth.Authenticator
	if os.Getenv("MERGE_AUTH_DISABLED") == "1" {
		log.Printf("auth: disabled via MERGE_AUTH_DISABLED=1")
	} else {
		authr, err = auth.Open(dataDir)
		if err != nil {
			log.Fatalf("auth: %v", err)
		}
	}

	// ---- MCP servers (spec §3.2 v0.3+) ----
	mcpReg := orchestrator.NewMCPRegistry()
	defer mcpReg.Close()
	if err := loadMCPServers(mcpReg, envOr("MERGE_MCP_CONFIG", "infrastructure/mcp.yaml")); err != nil {
		log.Printf("mcp: %v (continuing without external tools)", err)
	}

	// ---- sandbox tier (spec §3.5) ----
	tier := sandbox.Tier(envOr("MERGE_SANDBOX", string(sandbox.TierProcess)))
	switch tier {
	case sandbox.TierProcess, sandbox.TierDocker:
		// ok
	default:
		log.Fatalf("invalid MERGE_SANDBOX %q (want 'process' or 'docker')", tier)
	}
	if tier == sandbox.TierDocker {
		log.Printf("sandbox: docker tier (team) — requires Docker on PATH")
		if _, err := exec.LookPath("docker"); err != nil {
			log.Printf("warning: MERGE_SANDBOX=docker but docker binary not found, falling back to process")
			tier = sandbox.TierProcess
		}
	} else {
		log.Printf("sandbox: process tier (personal) — hardened subprocess")
	}
	qualitygate.SetSandboxTier(tier)

	metrics := &RoutingMetrics{}
	srv := api.NewServer(chain, reg, budget, eng, auditLog, metrics, *addr, tier, st, authr, mcpReg)
	api.SetGlobal(srv)

	log.Printf("MERGE gateway listening on %s (dashboard: http://localhost%s/)", *addr, displayPort(*addr))
	if err := srv.ListenAndServe(); err != nil {
		log.Fatalf("server: %v", err)
	}
}

func displayPort(addr string) string {
	if len(addr) > 0 && addr[0] == ':' {
		return addr
	}
	return ""
}

func maskKey(k string) string {
	if k == "" {
		return "none"
	}
	if len(k) <= 8 {
		return "****"
	}
	return k[:4] + "…" + k[len(k)-4:]
}

// loadMCPServers reads the mcp.yaml config and dials each server. Failures
// are logged but do not abort startup — the gateway must still serve even
// if no MCP tools are connected.
func loadMCPServers(reg *orchestrator.MCPRegistry, path string) error {
	if path == "" {
		return nil
	}
	if _, err := os.Stat(path); err != nil {
		return nil // optional
	}
	b, err := os.ReadFile(path)
	if err != nil {
		return err
	}
	var cfg struct {
		Servers []struct {
			Name    string   `yaml:"name"`
			Command string   `yaml:"command"`
			Args    []string `yaml:"args"`
			Env     []string `yaml:"env"`
		} `yaml:"servers"`
	}
	if err := yamlV3Unmarshal(b, &cfg); err != nil {
		return err
	}
	for _, s := range cfg.Servers {
		ctx, cancel := contextWithTimeout(10_000_000_000) // 10s
		err := reg.Dial(ctx, s.Name, s.Command, s.Args, s.Env)
		cancel()
		if err != nil {
			log.Printf("mcp: server %q: %v (skipping)", s.Name, err)
			continue
		}
		log.Printf("mcp: connected %q (%s %s)", s.Name, s.Command, strings.Join(s.Args, " "))
	}
	return nil
}

// yamlUnmarshal decodes YAML without dragging in a full libyaml
// dependency. We only need the mcp.yaml shape; for now use the
// existing yaml.v3 dep (gopkg.in/yaml.v3) which go.mod already requires.
func yamlUnmarshal(b []byte, v any) error {
	return yamlV3Unmarshal(b, v)
}
