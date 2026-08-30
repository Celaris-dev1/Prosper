package api

import (
	"encoding/json"
	"fmt"
	"net/http"
	"sort"
	"strings"
	"sync"
	"time"

	"merge/internal/a2a"
	"merge/internal/audit"
	"merge/internal/auth"
	contextengine "merge/internal/context"
	"merge/internal/orchestrator"
	"merge/internal/providers"
	"merge/internal/qualitygate"
	"merge/internal/router"
	"merge/internal/sandbox"
)

// Server is the MERGE API gateway.
type Server struct {
	Chain      *providers.Chain
	Registry   *router.Registry
	Budget     *router.Budget
	Context    *contextengine.Engine
	AuditLog   *audit.Log
	Engine     *orchestrator.Engine
	Metrics    RoutingMetrics
	Sandbox    sandbox.Tier
	Store      TaskStoreBackend
	Auth       *auth.Authenticator
	MCPRegistry *orchestrator.MCPRegistry
	Addr       string

	tasksMu    sync.Mutex
	subs       map[string]map[chan orchestrator.Event]struct{}
	mux        *http.ServeMux
	handoffMu  sync.RWMutex
	handoffs   map[string]*a2a.Handoff
	a2aClientV *a2a.Client
}

// RoutingMetrics is the subset of counters the API layer needs to expose.
type RoutingMetrics interface {
	Snapshot() (total, local, cloud, forced uint64)
}

// TaskStoreBackend is the subset of *store.Store the API layer uses.
type TaskStoreBackend interface {
	Stats() (keys, segs int, bytes int64)
}

func NewServer(chain *providers.Chain, reg *router.Registry, budget *router.Budget, eng *contextengine.Engine, auditLog *audit.Log, metrics RoutingMetrics, addr string, sandboxTier sandbox.Tier, st TaskStoreBackend, authr *auth.Authenticator, mcpReg *orchestrator.MCPRegistry) *Server {
	s := &Server{
		Chain: chain, Registry: reg, Budget: budget, Context: eng, AuditLog: auditLog,
		Metrics: metrics,
		Addr:    addr,
		Sandbox: sandboxTier,
		Store:   st,
		Auth:    authr,
		MCPRegistry: mcpReg,
		subs:     map[string]map[chan orchestrator.Event]struct{}{},
		handoffs: map[string]*a2a.Handoff{},
		mux:      http.NewServeMux(),
	}
	s.Engine = orchestrator.NewEngine(chain, reg, budget, eng, auditLog)
	s.Engine.SandboxTier = sandboxTier
	// If a separate mcpReg was supplied, override the default empty one
	// the engine just created.
	if mcpReg != nil {
		s.Engine.MCPRegistry = mcpReg
	}
	s.routes()
	return s
}

func (s *Server) a2aClient() *a2a.Client {
	if s.a2aClientV == nil {
		s.a2aClientV = a2a.NewClient()
	}
	return s.a2aClientV
}

func (s *Server) routes() {
	s.mux.HandleFunc("/health", s.handleHealth)
	s.mux.HandleFunc("/api/v1/router/route", s.handleRoute)
	s.mux.HandleFunc("/api/v1/chat", s.handleChat)
	s.mux.HandleFunc("/api/v1/context/index", s.handleIndex)
	s.mux.HandleFunc("/api/v1/context/query", s.handleContextQuery)
	s.mux.HandleFunc("/api/v1/context/status", s.handleContextStatus)
	s.mux.HandleFunc("/api/v1/quality/run", s.handleQualityRun)
	s.mux.HandleFunc("/api/v1/tasks", s.handleTaskOrList)
	s.mux.HandleFunc("/api/v1/tasks/", s.handleTask)
	s.mux.HandleFunc("/api/v1/metrics", s.handleMetrics)
	s.mux.HandleFunc("/api/v1/benchmarks", s.handleBenchmarks)
	s.mux.HandleFunc("/api/v1/store/stats", s.handleStoreStats)
	s.mux.HandleFunc("/api/v1/audit/logs", s.handleAudit)
	s.mux.HandleFunc("/api/v1/audit/verify", s.handleAuditVerify)
	s.mux.HandleFunc("/api/v1/audit/export", s.handleAuditExport)
	s.mux.HandleFunc("/api/v1/providers", s.handleProviders)
	s.mux.HandleFunc("/api/v1/budget", s.handleBudget)
	s.mux.HandleFunc("/api/v1/a2a/inbox", s.handleA2AInbox)
	s.mux.HandleFunc("/api/v1/a2a/handoffs", s.handleA2AList)
	s.mux.HandleFunc("/api/v1/mcp/tools", s.handleMCPTools)
	s.mux.HandleFunc("/api/v1/users", s.handleUsers)
	s.mux.HandleFunc("/", s.handleDashboard)
}

// handleTaskOrList dispatches /api/v1/tasks:
//   - GET → list (handleListTasks)
//   - POST → create (handleTaskCreate)
func (s *Server) handleTaskOrList(w http.ResponseWriter, r *http.Request) {
	if r.Method == http.MethodGet {
		s.handleListTasks(w, r)
		return
	}
	s.handleTaskCreate(w, r)
}

func (s *Server) handleDashboard(w http.ResponseWriter, r *http.Request) {
	if r.URL.Path != "/" {
		writeJSON(w, 404, map[string]string{"error": "not found"})
		return
	}
	w.Header().Set("Content-Type", "text/html")
	_, _ = w.Write([]byte(dashboardHTML))
}

func (s *Server) Handler() http.Handler {
	var h http.Handler = s.mux
	if s.Auth != nil {
		// Auth middleware: extracts bearer token, attaches user to ctx.
		// Per-action RBAC is enforced by RequireAction (called from the
		// task routes inline).
		h = s.Auth.Middleware(h)
	}
	return logMiddleware(h)
}

func (s *Server) ListenAndServe() error {
	return http.ListenAndServe(s.Addr, s.Handler())
}

// ---- handlers -----------------------------------------------------------------

// requireAction writes a 403 and returns false if the authenticated user
// is not permitted to perform act. Use at the top of each handler.
func (s *Server) requireAction(w http.ResponseWriter, r *http.Request, act auth.Action) bool {
	if s.Auth == nil {
		return true // no auth configured
	}
	u := auth.ContextUser(r)
	if !s.Auth.Authorize(u, act) {
		writeJSON(w, 403, map[string]string{"error": "forbidden: " + string(act)})
		return false
	}
	return true
}

func (s *Server) handleHealth(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, 200, map[string]any{
		"ok":         true,
		"service":    "merge",
		"time":       time.Now().UTC(),
		"sandbox":    string(s.Sandbox),
		"seccomp":    sandbox.SeccompSupported(),
		"version":    "0.2.0",
	})
}

func (s *Server) handleProviders(w http.ResponseWriter, _ *http.Request) {
	var out []map[string]any
	for _, p := range s.Chain.Providers() {
		out = append(out, map[string]any{"name": p.Name, "base_url": p.BaseURL, "models": p.Models})
	}
	writeJSON(w, 200, out)
}

func (s *Server) handleRoute(w http.ResponseWriter, r *http.Request) {
	var req router.RouteRequest
	if !decodeBody(w, r, &req) {
		return
	}
	if req.TaskType == "" {
		req.TaskType = router.Classify(req.Prompt)
	}
	entry := s.Registry.Entry(req.TaskType)
	decision, err := router.Route(req, entry)
	if err != nil {
		writeJSON(w, 400, map[string]string{"error": err.Error()})
		return
	}
	if rm, ok := s.Metrics.(interface{ Record(string, bool) }); ok {
		rm.Record(decision.Tier, decision.Forced)
	}
	writeJSON(w, 200, decision)
}

func (s *Server) handleChat(w http.ResponseWriter, r *http.Request) {
	var req struct {
		Messages []providers.ChatMessage `json:"messages"`
		Model    string                  `json:"model,omitempty"`
		MaxTokens int                    `json:"max_tokens,omitempty"`
	}
	if !decodeBody(w, r, &req) {
		return
	}
	if len(req.Messages) == 0 {
		writeJSON(w, 400, map[string]string{"error": "messages required"})
		return
	}
	model := req.Model
	if model == "" {
		model = s.Registry.Entry(router.TaskChat).Primary
	}
	start := time.Now()
	content, usage, provider, usedModel, err := s.Chain.Chat(r.Context(), model, req.Messages, req.MaxTokens, 0.3)
	if err != nil {
		writeJSON(w, 502, map[string]string{"error": err.Error()})
		return
	}
	if usage != nil && s.AuditLog != nil {
		_ = s.AuditLog.Append(audit.Entry{User: "local", Action: "chat", Model: usedModel, Tier: provider, TokensIn: usage.PromptTokens, TokensOut: usage.CompletionTokens})
	}
	writeJSON(w, 200, map[string]any{
		"content": content, "model": usedModel, "provider": provider,
		"latency_ms": time.Since(start).Milliseconds(), "usage": usage,
	})
}

func (s *Server) handleIndex(w http.ResponseWriter, r *http.Request) {
	if !s.requireAction(w, r, auth.ActionWriteContext) {
		return
	}
	var req struct {
		Path string `json:"path"`
	}
	if !decodeBody(w, r, &req) || req.Path == "" {
		writeJSON(w, 400, map[string]string{"error": "path required"})
		return
	}
	stats, err := s.Context.Index(req.Path)
	if err != nil {
		writeJSON(w, 500, map[string]string{"error": err.Error()})
		return
	}
	writeJSON(w, 200, stats)
}

func (s *Server) handleContextQuery(w http.ResponseWriter, r *http.Request) {
	if !s.requireAction(w, r, auth.ActionReadContext) {
		return
	}
	var req struct {
		Query    string `json:"query"`
		MaxChars int    `json:"max_chars,omitempty"`
	}
	if !decodeBody(w, r, &req) || req.Query == "" {
		writeJSON(w, 400, map[string]string{"error": "query required"})
		return
	}
	if req.MaxChars <= 0 {
		req.MaxChars = 8000
	}
	chunks := s.Context.Query(req.Query, req.MaxChars)
	writeJSON(w, 200, chunks)
}

func (s *Server) handleContextStatus(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, 200, s.Context.StatsSnapshot())
}

func (s *Server) handleQualityRun(w http.ResponseWriter, r *http.Request) {
	if !s.requireAction(w, r, auth.ActionRunQuality) {
		return
	}
	var req struct {
		WorkDir      string   `json:"work_dir"`
		ChangedFiles []string `json:"changed_files"`
	}
	if !decodeBody(w, r, &req) || req.WorkDir == "" {
		writeJSON(w, 400, map[string]string{"error": "work_dir required"})
		return
	}
	res := qualitygate.Run(qualitygate.Options{WorkDir: req.WorkDir, ChangedFiles: req.ChangedFiles})
	writeJSON(w, 200, res)
}

func (s *Server) handleTaskCreate(w http.ResponseWriter, r *http.Request) {
	if !s.requireAction(w, r, auth.ActionRunTask) {
		return
	}
	var req struct {
		Prompt  string `json:"prompt"`
		WorkDir string `json:"work_dir"`
		Approve bool   `json:"approve"`
	}
	if !decodeBody(w, r, &req) || req.Prompt == "" {
		writeJSON(w, 400, map[string]string{"error": "prompt required"})
		return
	}
	if req.WorkDir == "" {
		req.WorkDir = "."
	}
	abs, _ := filepathAbs(req.WorkDir)
	task := &orchestrator.Task{
		ID: fmt.Sprintf("task_%d", time.Now().UnixNano()), Prompt: req.Prompt,
		WorkDir: abs, CreatedAt: time.Now().UTC().Format(time.RFC3339),
	}

	// SSE subscription before running so no events are lost
	ch := s.subscribe(task.ID)
	defer s.unsubscribe(task.ID, ch)

	go func() {
		s.Engine.RunTask(r.Context(), task, req.Approve, func(ev orchestrator.Event) {
			s.broadcast(task.ID, ev)
		})
	}()

	// wait for either plan-approval pause or completion (max 5 min)
	deadline := time.After(5 * time.Minute)
	for {
		select {
		case ev := <-ch:
			if ev.Type == "plan" && taskStatus(task.ID) == "awaiting_approval" {
				writeJSON(w, 202, map[string]any{"task": s.getTask(task.ID), "needs_approval": true, "stream": "/api/v1/tasks/" + task.ID + "/stream"})
				return
			}
			if ev.Type == "complete" || ev.Type == "error" {
				writeJSON(w, 200, map[string]any{"task": s.getTask(task.ID), "needs_approval": false})
				return
			}
		case <-deadline:
			writeJSON(w, 202, map[string]any{"task": s.getTask(task.ID), "needs_approval": false, "note": "still running — poll or stream"})
			return
		}
	}
}

func (s *Server) handleTask(w http.ResponseWriter, r *http.Request) {
	if strings.HasSuffix(r.URL.Path, "/stream") {
		s.handleTaskStream(w, r)
		return
	}
	id := taskIDFromPath(r.URL.Path)
	if id == "" {
		writeJSON(w, 400, map[string]string{"error": "task id required"})
		return
	}
	switch {
	case r.URL.Path == "/api/v1/tasks/"+id+"/approve":
		s.handleTaskApprove(w, r, id)
	case r.URL.Path == "/api/v1/tasks/"+id+"/repair":
		s.handleTaskRepair(w, r, id)
	case r.URL.Path == "/api/v1/tasks/"+id+"/pr":
		s.handleTaskPR(w, r, id)
	default:
		t := s.getTask(id)
		if t == nil {
			writeJSON(w, 404, map[string]string{"error": "not found"})
			return
		}
		writeJSON(w, 200, t)
	}
}

func (s *Server) handleTaskRepair(w http.ResponseWriter, r *http.Request, id string) {
	if !s.requireAction(w, r, auth.ActionRepairTask) {
		return
	}
	t := s.getTask(id)
	if t == nil {
		writeJSON(w, 404, map[string]string{"error": "not found"})
		return
	}
	if t.Status != "completed" && t.Status != "rejected" && t.Status != "failed" {
		writeJSON(w, 400, map[string]string{"error": "task not in terminal state (status=" + t.Status + ")"})
		return
	}
	ch := s.subscribe(id)
	defer s.unsubscribe(id, ch)
	go s.Engine.Repair(r.Context(), t, func(ev orchestrator.Event) { s.broadcast(id, ev) })
	deadline := time.After(10 * time.Minute)
	for {
		select {
		case ev := <-ch:
			if ev.Type == "complete" || ev.Type == "error" {
				writeJSON(w, 200, s.getTask(id))
				return
			}
		case <-deadline:
			writeJSON(w, 202, s.getTask(id))
			return
		}
	}
}

func (s *Server) handleTaskPR(w http.ResponseWriter, r *http.Request, id string) {
	if !s.requireAction(w, r, auth.ActionRunTask) {
		return
	}
	t := s.getTask(id)
	if t == nil {
		writeJSON(w, 404, map[string]string{"error": "not found"})
		return
	}
	if t.Status != "completed" {
		writeJSON(w, 400, map[string]string{"error": "task not completed (status=" + t.Status + ")"})
		return
	}
	var req struct {
		Branch  string `json:"branch,omitempty"`
		Message string `json:"message,omitempty"`
	}
	_ = decodeBody(w, r, &req)
	tools := &orchestrator.Tools{WorkDir: t.WorkDir, Sandboxer: s.Engine.Sandboxer}
	res := tools.Exec("git", "pr", map[string]string{
		"branch":  req.Branch,
		"message": req.Message,
	})
	body := map[string]any{
		"output": res.Output,
	}
	if res.Err != nil {
		body["warning"] = res.Err.Error()
	}
	if s.AuditLog != nil {
		_ = s.AuditLog.Append(audit.Entry{
			User: "local", Action: "pr_create", TaskID: t.ID, Model: t.Model, Tier: t.Tier,
		})
	}
	writeJSON(w, 200, body)
}

func (s *Server) handleTaskApprove(w http.ResponseWriter, r *http.Request, id string) {
	if !s.requireAction(w, r, auth.ActionRunTask) {
		return
	}
	task := s.getTask(id)
	if task == nil {
		writeJSON(w, 404, map[string]string{"error": "not found"})
		return
	}
	if task.Status != "awaiting_approval" {
		writeJSON(w, 400, map[string]string{"error": "task not awaiting approval (status=" + task.Status + ")"})
		return
	}
	ch := s.subscribe(id)
	defer s.unsubscribe(id, ch)
	go func() {
		s.Engine.Execute(r.Context(), task, func(ev orchestrator.Event) { s.broadcast(id, ev) })
	}()
	deadline := time.After(10 * time.Minute)
	for {
		select {
		case ev := <-ch:
			if ev.Type == "complete" || ev.Type == "error" {
				writeJSON(w, 200, s.getTask(id))
				return
			}
		case <-deadline:
			writeJSON(w, 202, s.getTask(id))
			return
		}
	}
}

func (s *Server) handleTaskStream(w http.ResponseWriter, r *http.Request) {
	id := taskIDFromPath(r.URL.Path)
	if id == "" {
		writeJSON(w, 400, map[string]string{"error": "task id required"})
		return
	}
	flusher, ok := w.(http.Flusher)
	if !ok {
		writeJSON(w, 500, map[string]string{"error": "no flusher"})
		return
	}
	w.Header().Set("Content-Type", "text/event-stream")
	w.Header().Set("Cache-Control", "no-cache")

	ch := s.subscribe(id)
	defer s.unsubscribe(id, ch)
	for {
		select {
		case ev := <-ch:
			b, _ := json.Marshal(ev)
			fmt.Fprintf(w, "data: %s\n\n", b)
			flusher.Flush()
		case <-r.Context().Done():
			return
		case <-time.After(5 * time.Minute):
			return
		}
	}
}

func (s *Server) handleMetrics(w http.ResponseWriter, _ *http.Request) {
	stats := s.Context.StatsSnapshot()
	fmt.Fprintf(w, "# HELP merge_context_chunks indexed chunks\n# TYPE merge_context_chunks gauge\nmerge_context_chunks %d\n", stats.Chunks)
	fmt.Fprintf(w, "# HELP merge_tasks_total tasks by status\n# TYPE merge_tasks_total counter\n")
	counts := map[string]int{}
	for _, t := range s.Engine.Tasks {
		counts[t.Status]++
	}
	for status, n := range counts {
		fmt.Fprintf(w, "merge_tasks_total{status=\"%s\"} %d\n", status, n)
	}
	if s.Metrics != nil {
		total, localN, cloudN, forced := s.Metrics.Snapshot()
		var esc float64
		if total > 0 {
			esc = float64(cloudN) / float64(total)
		}
		fmt.Fprintf(w, "# HELP merge_routing_decisions_total total cascade decisions\n# TYPE merge_routing_decisions_total counter\n")
		fmt.Fprintf(w, "merge_routing_decisions_total %d\n", total)
		fmt.Fprintf(w, "# HELP merge_local_escape_rate fraction of requests escalated to cloud\n# TYPE merge_local_escape_rate gauge\n")
		fmt.Fprintf(w, "merge_local_escape_rate %.4f\n", esc)
		fmt.Fprintf(w, "# HELP merge_routing_forced_local_total decisions forced to local (budget/no fallback)\n# TYPE merge_routing_forced_local_total counter\n")
		fmt.Fprintf(w, "merge_routing_forced_local_total %d\n", forced)
		_ = localN
	}
}

func (s *Server) handleBenchmarks(w http.ResponseWriter, _ *http.Request) {
	// Public benchmark results (spec §6). v0.1: returns the latest run on disk.
	path := envOr("MERGE_BENCHMARK_PATH", "logs/benchmarks/latest.json")
	if b, err := osReadFile(path); err == nil {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write(b)
		return
	}
	writeJSON(w, 200, map[string]any{
		"status": "no benchmark run yet",
		"hint":   "run `make e2e` to publish numbers",
	})
}

func (s *Server) handleStoreStats(w http.ResponseWriter, _ *http.Request) {
	if s.Store == nil {
		writeJSON(w, 200, map[string]any{"enabled": false})
		return
	}
	keys, segs, bytes := s.Store.Stats()
	writeJSON(w, 200, map[string]any{
		"enabled": true,
		"keys":    keys,
		"segments": segs,
		"bytes":   bytes,
	})
}

func (s *Server) handleMCPTools(w http.ResponseWriter, r *http.Request) {
	if !s.requireAction(w, r, auth.ActionReadContext) {
		return
	}
	if s.MCPRegistry == nil {
		writeJSON(w, 200, map[string]any{"servers": []string{}, "tools": []string{}})
		return
	}
	writeJSON(w, 200, map[string]any{
		"servers": s.MCPRegistry.Names(),
		"tools":   s.MCPRegistry.ToolNames(),
	})
}

func (s *Server) handleListTasks(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		writeJSON(w, 405, map[string]string{"error": "GET only"})
		return
	}
	// Combine in-memory and persisted IDs.
	all := map[string]bool{}
	for id := range s.Engine.Tasks {
		all[id] = true
	}
	for _, id := range s.Engine.ListStoredTasks() {
		all[id] = true
	}
	out := make([]string, 0, len(all))
	for id := range all {
		out = append(out, id)
	}
	sort.Strings(out)
	writeJSON(w, 200, map[string]any{"tasks": out, "count": len(out)})
}

// ---- A2A delegation (spec §3.2 Phase 3) ----------------------------------

func (s *Server) handleA2AInbox(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeJSON(w, 405, map[string]string{"error": "POST only"})
		return
	}
	if !s.requireAction(w, r, auth.ActionReceiveA2A) {
		return
	}
	var h a2a.Handoff
	if !decodeBody(w, r, &h) {
		return
	}
	if err := h.Validate(); err != nil {
		writeJSON(w, 400, map[string]string{"error": err.Error()})
		return
	}
	if h.ID == "" {
		h.ID = a2a.NewID()
	}
	h.Status = "running"
	s.handoffs[h.ID] = &h

	// Spawn the task in the background. The result will be reported via
	// the callback URL (if any) and persisted in the handoff record.
	go func() {
		abs, _ := filepathAbs(h.Task.WorkDir)
		task := &orchestrator.Task{
			ID: h.ID, Prompt: h.Task.Prompt, WorkDir: abs,
			CreatedAt: time.Now().UTC().Format(time.RFC3339),
		}
		emitter := func(ev orchestrator.Event) {
			s.broadcast(task.ID, ev)
		}
		result := s.Engine.RunTask(r.Context(), task, h.Task.Approve, emitter)
		// serialize result
		res := a2a.Result{
			TaskID: result.ID, Status: result.Status, Summary: result.SummaryField,
			RiskScore: result.RiskScore, Action: result.OutputAction,
		}
		body, _ := json.Marshal(res)
		s.handoffMu.Lock()
		if hh, ok := s.handoffs[h.ID]; ok {
			hh.Result = body
			if result.Status == "failed" || result.Status == "rejected" {
				hh.Status = "failed"
			} else {
				hh.Status = "done"
			}
		}
		s.handoffMu.Unlock()
		if h.Callback != "" {
			s.a2aClient().Deliver(r.Context(), h.Callback, &h)
		}
	}()
	writeJSON(w, 202, map[string]any{"id": h.ID, "status": "queued", "protocol": h.Protocol})
}

func (s *Server) handleA2AList(w http.ResponseWriter, _ *http.Request) {
	s.handoffMu.RLock()
	defer s.handoffMu.RUnlock()
	out := make([]*a2a.Handoff, 0, len(s.handoffs))
	for _, h := range s.handoffs {
		out = append(out, h)
	}
	sort.Slice(out, func(i, j int) bool { return out[i].CreatedAt.Before(out[j].CreatedAt) })
	writeJSON(w, 200, map[string]any{"handoffs": out, "count": len(out)})
}

// ---- user management (admin only) ----------------------------------------

func (s *Server) handleUsers(w http.ResponseWriter, r *http.Request) {
	if s.Auth == nil {
		writeJSON(w, 503, map[string]string{"error": "auth not configured"})
		return
	}
	if !s.requireAction(w, r, auth.ActionManageUsers) {
		return
	}
	switch r.Method {
	case http.MethodGet:
		writeJSON(w, 200, map[string]any{"users": s.Auth.ListUsers()})
	case http.MethodPost:
		var req struct {
			Name  string `json:"name"`
			Role  string `json:"role"`
			Label string `json:"label"`
		}
		if !decodeBody(w, r, &req) || req.Name == "" || req.Role == "" {
			writeJSON(w, 400, map[string]string{"error": "name and role required"})
			return
		}
		key, err := s.Auth.AddUser(req.Name, auth.Role(req.Role), req.Label)
		if err != nil {
			writeJSON(w, 500, map[string]string{"error": err.Error()})
			return
		}
		writeJSON(w, 201, map[string]any{"api_key": key, "warning": "store this — it cannot be recovered"})
	default:
		writeJSON(w, 405, map[string]string{"error": "GET or POST"})
	}
}

var _ = a2a.ProtocolVersion


func (s *Server) handleAudit(w http.ResponseWriter, r *http.Request) {
	if !s.requireAction(w, r, auth.ActionReadAudit) {
		return
	}
	data, err := osReadFile(s.AuditLog.Path())
	if err != nil {
		writeJSON(w, 200, []string{})
		return
	}
	w.Header().Set("Content-Type", "application/json")
	_, _ = w.Write(data)
}

func (s *Server) handleAuditVerify(w http.ResponseWriter, r *http.Request) {
	if !s.requireAction(w, r, auth.ActionReadAudit) {
		return
	}
	n, err := s.AuditLog.VerifyChain()
	if err != nil {
		writeJSON(w, 200, map[string]any{
			"verified": false,
			"entries":  n,
			"error":    err.Error(),
		})
		return
	}
	writeJSON(w, 200, map[string]any{"verified": true, "entries": n})
}

func (s *Server) handleAuditExport(w http.ResponseWriter, r *http.Request) {
	if !s.requireAction(w, r, auth.ActionReadAudit) {
		return
	}
	out := envOr("MERGE_AUDIT_EXPORT", "logs/audit-export.jsonl")
	if n, err := s.AuditLog.Export(out); err != nil {
		writeJSON(w, 500, map[string]string{"error": err.Error()})
		return
	} else {
		writeJSON(w, 200, map[string]any{"exported_bytes": n, "path": out})
	}
}

func (s *Server) handleBudget(w http.ResponseWriter, r *http.Request) {
	if r.Method == "PUT" {
		var req struct {
			Key string  `json:"key"`
			Cap float64 `json:"cap_usd"`
		}
		if !decodeBody(w, r, &req) || req.Key == "" {
			writeJSON(w, 400, map[string]string{"error": "key required"})
			return
		}
		s.Budget.SetCap(req.Key, req.Cap)
	}
	writeJSON(w, 200, map[string]any{"spend": s.Budget.Spend("default"), "cap": s.Budget.Cap("default")})
}

// ---- pub/sub + task registry helpers -------------------------------------------

func (s *Server) subscribe(taskID string) chan orchestrator.Event {
	s.tasksMu.Lock()
	defer s.tasksMu.Unlock()
	ch := make(chan orchestrator.Event, 128)
	if s.subs[taskID] == nil {
		s.subs[taskID] = map[chan orchestrator.Event]struct{}{}
	}
	s.subs[taskID][ch] = struct{}{}
	return ch
}

func (s *Server) unsubscribe(taskID string, ch chan orchestrator.Event) {
	s.tasksMu.Lock()
	defer s.tasksMu.Unlock()
	if m := s.subs[taskID]; m != nil {
		delete(m, ch)
	}
}

func (s *Server) broadcast(taskID string, ev orchestrator.Event) {
	s.tasksMu.Lock()
	defer s.tasksMu.Unlock()
	for ch := range s.subs[taskID] {
		select {
		case ch <- ev:
		default: // drop if slow
		}
	}
}

func (s *Server) getTask(id string) *orchestrator.Task {
	return s.Engine.Tasks[id]
}

func taskStatus(id string) string { return currentTaskStatus(id) }
