package orchestrator

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"time"

	"merge/internal/audit"
	contextengine "merge/internal/context"
	"merge/internal/providers"
	"merge/internal/qualitygate"
	"merge/internal/router"
	"merge/internal/sandbox"
)

// Engine coordinates plan-then-execute with verify-repair.
type Engine struct {
	Chain       *providers.Chain
	Registry    *router.Registry
	Budget      *router.Budget
	Context     *contextengine.Engine
	AuditLog    *audit.Log
	Store       TaskStore
	Sandboxer   SandboxRunner
	SandboxTier sandbox.Tier
	MCPRegistry *MCPRegistry
	MaxRepairs  int
	Tasks       map[string]*Task
}

// TaskStore is the subset of *store.Store the engine needs. Defining it
// here avoids an import cycle (orchestrator → store would be fine, but
// keeps the API explicit).
type TaskStore interface {
	Put(key string, value any) error
	Get(key string) (json.RawMessage, bool, error)
	Delete(key string)
	Keys() []string
}

func NewEngine(chain *providers.Chain, reg *router.Registry, budget *router.Budget, ctx *contextengine.Engine, auditLog *audit.Log) *Engine {
	return &Engine{
		Chain: chain, Registry: reg, Budget: budget, Context: ctx, AuditLog: auditLog,
		Sandboxer:   &defaultSandbox{},
		SandboxTier: sandbox.TierProcess,
		MCPRegistry: NewMCPRegistry(),
		MaxRepairs:  3, Tasks: map[string]*Task{},
	}
}

// persist writes the current task state to the store. Errors are best-effort
// and only logged (audit pipeline already has its own durability story).
func (e *Engine) persist(task *Task) {
	if e.Store == nil || task == nil || task.ID == "" {
		return
	}
	_ = e.Store.Put("task:"+task.ID, task)
}

// LoadTask retrieves a task from the store, populating the in-memory map.
// Used after a restart.
func (e *Engine) LoadTask(id string) (*Task, bool) {
	if e.Store == nil {
		return nil, false
	}
	raw, ok, err := e.Store.Get("task:" + id)
	if err != nil || !ok {
		return nil, false
	}
	var t Task
	if err := json.Unmarshal(raw, &t); err != nil {
		return nil, false
	}
	e.Tasks[t.ID] = &t
	return &t, true
}

// ListStoredTasks returns all task IDs known to the store. Used by the
// /api/v1/tasks listing endpoint.
func (e *Engine) ListStoredTasks() []string {
	if e.Store == nil {
		return nil
	}
	all := e.Store.Keys()
	out := make([]string, 0, len(all))
	for _, k := range all {
		if len(k) > 5 && k[:5] == "task:" {
			out = append(out, k[5:])
		}
	}
	return out
}

// defaultSandbox wires the production sandbox package.
type defaultSandbox struct{}

func (d *defaultSandbox) Run(ctx context.Context, opt sandbox.Options) sandbox.Result {
	return sandbox.Run(ctx, opt)
}

// EmitFunc receives orchestrator events (SSE fan-out).
type EmitFunc func(Event)

// RunTask executes the full pipeline synchronously, emitting events via emit.
func (e *Engine) RunTask(ctx context.Context, task *Task, approved bool, emit EmitFunc) *Task {
	e.Tasks[task.ID] = task
	e.persist(task)
	task.Status = "planning"

	entry := e.Registry.Entry(taskTypeFor(task.Prompt))
	decision, err := router.Route(router.RouteRequest{
		TaskType:      taskTypeFor(task.Prompt),
		ContextTokens: 8000,
		Complexity:    "multi_file",
		BudgetLeftUSD: e.Budget.Spend("default") * -1, // v0.1: unlimited default budget
	}, entry)
	if err != nil {
		task.Status = "failed"
		task.Error = err.Error()
		emit(Event{Type: "error", Content: task.Error})
		return task
	}
	task.Model = decision.Model
	task.Tier = decision.Tier

	// 1. context package
	pkg := e.buildContext(task.Prompt)

	// 2. plan
	plan, err := e.generatePlan(ctx, decision.Model, task.Prompt, pkg)
	if err != nil {
		task.Status = "failed"
		task.Error = "plan: " + err.Error()
		emit(Event{Type: "error", Content: task.Error})
		return task
	}
	task.Plan = plan
	if !approved {
		task.Status = "awaiting_approval"
		emit(Event{Type: "plan", Content: planJSON(plan)})
		return task
	}

	return e.Execute(ctx, task, emit)
}

// Execute runs an approved plan.
func (e *Engine) Execute(ctx context.Context, task *Task, emit EmitFunc) *Task {
	if task.Plan == nil {
		task.Status = "failed"
		task.Error = "no plan"
		return task
	}
	task.Status = "executing"
	pkg := e.buildContext(task.Prompt)
	tools := &Tools{WorkDir: task.WorkDir, Sandboxer: e.Sandboxer, MCP: e.MCPRegistry}
	emit(Event{Type: "plan", Content: planJSON(task.Plan)})

	var fileSummaries []string
	total := len(task.Plan.Steps)
	for i, step := range task.Plan.Steps {
		emit(Event{Type: "progress", Step: i + 1, Total: total, Content: step.Title})

		prompt := fmt.Sprintf(
			"You are MERGE, a coding agent executing step %d/%d of plan %q.\nFull task: %s\n\nContext (repo symbols):\n%s\n\nStep: %s\n%s\n\n"+
				"Use tools to complete this step. Respond with ONLY tool calls in this exact format, one per line:\n"+
				"TOOL filesystem write <path>\n<content between FILE markers>\n"+
				"or TOOL terminal run\n<shell command>\n"+
				"When the step is done, respond with DONE: <one-line summary>.",
			i+1, total, task.Plan.Title, task.Prompt, pkg, step.Title, step.Description)

		out, _, _, _, err := e.Chain.Chat(ctx, task.Model, []providers.ChatMessage{
			{Role: "system", Content: "You are a precise coding agent. Use the exact TOOL format. Write complete files, never placeholders."},
			{Role: "user", Content: prompt},
		}, 2200, 0.2)
		if err != nil {
			task.Status = "failed"
			task.Error = fmt.Sprintf("step %d: %v", i+1, err)
			emit(Event{Type: "error", Content: task.Error})
			return task
		}

		files, summary := applyToolCalls(tools, out, func(ev Event) { emit(ev) })
		task.Files = append(task.Files, files...)
		fileSummaries = append(fileSummaries, summary)
	}

	// 3. quality gate with verify-repair
	task.Status = "gating"
	e.persist(task)
	var gate *qualitygate.Result
	for attempt := 0; attempt <= e.MaxRepairs; attempt++ {
		gate = qualitygate.Run(qualitygate.Options{WorkDir: task.WorkDir, ChangedFiles: task.Files})
		emit(Event{Type: "gate_result", Status: passFail(gate.Pass), Content: gate.Report})
		if gate.Pass || attempt == e.MaxRepairs {
			break
		}
		// verify-repair: feed failure back
		emit(Event{Type: "progress", Content: fmt.Sprintf("gate failed — repair attempt %d/%d", attempt+1, e.MaxRepairs)})
		repairPrompt := fmt.Sprintf(
			"The quality gate rejected your changes.\nTask was: %s\nGate report:\n%s\n\nFix ALL issues. Respond with TOOL calls exactly as before, rewriting complete files.",
			task.Prompt, gate.Report)
		out, _, _, _, err := e.Chain.Chat(ctx, task.Model, []providers.ChatMessage{
			{Role: "system", Content: "You are a precise coding agent fixing gate failures. Rewrite complete files using the TOOL format."},
			{Role: "user", Content: repairPrompt},
		}, 2200, 0.1)
		if err != nil {
			break
		}
		files, _ := applyToolCalls(tools, out, func(ev Event) { emit(ev) })
		task.Files = appendUnique(task.Files, files...)
	}

	task.RiskScore = gate.RiskScore
	task.OutputAction = gate.Action
	task.GateSummary = gate.Report

	if gate.Action == "reject" {
		task.Status = "rejected"
	} else {
		task.Status = "completed"
	}
	task.SummaryField = strings.Join(fileSummaries, "; ")
	e.persist(task)

	emit(Event{Type: "complete", Summary: task.SummaryField, Status: task.Status})

	if e.AuditLog != nil {
		_ = e.AuditLog.Append(audit.Entry{
			User: "local", Action: "agent_execute", TaskID: task.ID,
			Model: task.Model, Tier: task.Tier,
			FilesTouched: task.Files, GateResult: passFail(gate.Pass),
			RiskScore: task.RiskScore, OutputAction: task.OutputAction,
		})
	}
	return task
}

func (e *Engine) buildContext(prompt string) string {
	chunks := e.Context.Query(prompt, 6000)
	var b strings.Builder
	if e.Registry != nil && e.Registry.MergeRules != "" {
		fmt.Fprintf(&b, "// MERGE RULES (from .merge-rules):\n%s\n\n", e.Registry.MergeRules)
	}
	for _, c := range chunks {
		fmt.Fprintf(&b, "// %s :: %s (from %s:%d)\n%s\n\n", c.Kind, c.Symbol, c.Path, c.LineStart, c.Content)
	}
	return b.String()
}

// Repair triggers a manual verify-repair cycle against the latest files
// produced by the task. Used by the POST /api/v1/tasks/{id}/repair endpoint
// (spec §6) when a user wants to re-run the gate without changing the prompt.
func (e *Engine) Repair(ctx context.Context, task *Task, emit EmitFunc) *Task {
	if task.Files == nil {
		task.Status = "failed"
		task.Error = "nothing to repair (no files recorded)"
		emit(Event{Type: "error", Content: task.Error})
		return task
	}
	task.Status = "gating"
	var gate *qualitygate.Result
	for attempt := 0; attempt <= e.MaxRepairs; attempt++ {
		gate = qualitygate.Run(qualitygate.Options{WorkDir: task.WorkDir, ChangedFiles: task.Files})
		emit(Event{Type: "gate_result", Status: passFail(gate.Pass), Content: gate.Report})
		if gate.Pass || attempt == e.MaxRepairs {
			break
		}
		emit(Event{Type: "progress", Content: fmt.Sprintf("manual repair attempt %d/%d", attempt+1, e.MaxRepairs)})
		repairPrompt := fmt.Sprintf(
			"Manual repair: the user invoked /repair. Task was: %s\nGate report:\n%s\n\nFix ALL issues. Respond with TOOL calls exactly as before, rewriting complete files.",
			task.Prompt, gate.Report)
	tools := &Tools{WorkDir: task.WorkDir, Sandboxer: e.Sandboxer, MCP: e.MCPRegistry}
	out, _, _, _, err := e.Chain.Chat(ctx, task.Model, []providers.ChatMessage{
			{Role: "system", Content: "You are a precise coding agent fixing gate failures. Rewrite complete files using the TOOL format."},
			{Role: "user", Content: repairPrompt},
		}, 2200, 0.1)
		if err != nil {
			break
		}
		files, _ := applyToolCalls(tools, out, func(ev Event) { emit(ev) })
		task.Files = appendUnique(task.Files, files...)
	}
	task.RiskScore = gate.RiskScore
	task.OutputAction = gate.Action
	task.GateSummary = gate.Report
	if gate.Action == "reject" {
		task.Status = "rejected"
	} else {
		task.Status = "completed"
	}
	e.persist(task)
	emit(Event{Type: "complete", Summary: task.SummaryField, Status: task.Status})
	if e.AuditLog != nil {
		_ = e.AuditLog.Append(audit.Entry{
			User: "local", Action: "manual_repair", TaskID: task.ID,
			Model: task.Model, Tier: task.Tier,
			FilesTouched: task.Files, GateResult: passFail(gate.Pass),
			RiskScore: task.RiskScore, OutputAction: task.OutputAction,
		})
	}
	return task
}

func (e *Engine) generatePlan(ctx context.Context, model, prompt, pkg string) (*Plan, error) {
	out, _, _, _, err := e.Chain.Chat(ctx, model, []providers.ChatMessage{
		{Role: "system", Content: "You are MERGE's planner. Output ONLY a JSON plan: {\"title\": str, \"steps\": [{\"title\": str, \"description\": str}]}. 2-6 steps. No markdown fences."},
		{Role: "user", Content: fmt.Sprintf("Task: %s\n\nRepo context:\n%s", prompt, pkg)},
	}, 1500, 0.2)
	if err != nil {
		return nil, err
	}
	return parsePlan(out)
}

func parsePlan(out string) (*Plan, error) {
	s := strings.TrimSpace(out)
	s = strings.TrimPrefix(s, "```json")
	s = strings.TrimPrefix(s, "```")
	s = strings.TrimSuffix(s, "```")
	start := strings.Index(s, "{")
	end := strings.LastIndex(s, "}")
	if start < 0 || end < 0 {
		return nil, fmt.Errorf("plan not JSON: %.100s", s)
	}
	var plan Plan
	if err := json.Unmarshal([]byte(s[start:end+1]), &plan); err != nil {
		return nil, fmt.Errorf("plan parse: %w", err)
	}
	if len(plan.Steps) == 0 {
		return nil, fmt.Errorf("plan has no steps")
	}
	return &plan, nil
}

// applyToolCalls parses the agent's TOOL-format output and executes tools.
func applyToolCalls(tools *Tools, out string, emit func(Event)) (files []string, summary string) {
	lines := strings.Split(out, "\n")
	mode := ""
	var path, buf string
	mcpName := ""
	mcpArgs := map[string]string{}
	flush := func() {
		if mode == "write" && path != "" {
			rel := strings.TrimPrefix(path, "./")
			res := tools.Exec("filesystem", "write", map[string]string{"path": rel, "content": buf})
			emit(Event{Type: "tool_result", Tool: "filesystem", Action: "write", Path: rel, Status: statusOf(res)})
			if res.Err == nil {
				files = append(files, rel)
				summary = joinSummary(summary, fmt.Sprintf("wrote %s (%d lines)", rel, strings.Count(buf, "\n")+1))
			}
		} else if mode == "run" {
			res := tools.Exec("terminal", "run", map[string]string{"command": buf})
			emit(Event{Type: "tool_result", Tool: "terminal", Status: statusOf(res), Content: trunc(res.Output, 500)})
		} else if mode == "mcp" {
			res := tools.Exec("mcp", mcpName, mcpArgs)
			emit(Event{Type: "tool_result", Tool: "mcp", Path: mcpName, Status: statusOf(res), Content: trunc(res.Output, 500)})
			summary = joinSummary(summary, fmt.Sprintf("mcp %s -> %s", mcpName, statusOf(res)))
		}
		mode, path, buf = "", "", ""
		mcpName = ""
		mcpArgs = map[string]string{}
	}
	for _, ln := range lines {
		switch {
		case strings.HasPrefix(ln, "TOOL filesystem write "):
			flush()
			mode = "write"
			path = strings.TrimSpace(strings.TrimPrefix(ln, "TOOL filesystem write "))
		case strings.HasPrefix(ln, "TOOL terminal run") || strings.HasPrefix(ln, "TOOL terminal"):
			flush()
			mode = "run"
		case strings.HasPrefix(ln, "TOOL mcp "):
			flush()
			mode = "mcp"
			mcpName = strings.TrimSpace(strings.TrimPrefix(ln, "TOOL mcp "))
			// subsequent lines until blank or DONE: are key=value args
			// for simplicity, treat the rest of the current line + next
			// lines as a JSON object (or "k=v" pairs). The agent is
			// expected to emit one line per arg as "k: v".
			// Here we just put the rest of the line into a single arg.
			if rest := strings.TrimPrefix(ln, "TOOL mcp "+mcpName+" "); rest != "" && rest != ln {
				// very simple k:v
				if idx := strings.Index(rest, ":"); idx > 0 {
					mcpArgs[strings.TrimSpace(rest[:idx])] = strings.TrimSpace(rest[idx+1:])
				}
			}
		case strings.HasPrefix(ln, "DONE:"):
			flush()
			summary = joinSummary(summary, strings.TrimSpace(strings.TrimPrefix(ln, "DONE:")))
		case mode != "":
			if mode == "mcp" {
				// continue collecting k: v lines
				if idx := strings.Index(ln, ":"); idx > 0 {
					mcpArgs[strings.TrimSpace(ln[:idx])] = strings.TrimSpace(ln[idx+1:])
				}
			} else {
				buf += ln + "\n"
			}
		}
	}
	flush()
	return files, summary
}

// taskTypeFor classifies a prompt (delegates to router heuristics).
func taskTypeFor(prompt string) router.TaskType { return router.Classify(prompt) }

func planJSON(p *Plan) string {
	b, _ := json.Marshal(p)
	return string(b)
}

func statusOf(r ToolResult) string {
	if r.Err != nil {
		return "error"
	}
	return "success"
}

func joinSummary(a, b string) string {
	if a == "" {
		return b
	}
	return a + "; " + b
}

func trunc(s string, n int) string {
	if len(s) <= n {
		return s
	}
	return s[:n] + "…"
}

func appendUnique(list []string, add ...string) []string {
	seen := map[string]bool{}
	for _, x := range list {
		seen[x] = true
	}
	for _, x := range add {
		if !seen[x] {
			seen[x] = true
			list = append(list, x)
		}
	}
	return list
}

func passFail(b bool) string {
	if b {
		return "pass"
	}
	return "fail"
}

// ensure workdir exists helper for API layer
func EnsureWorkDir(dir string) error {
	return os.MkdirAll(dir, 0o755)
}

var _ = filepath.Join
var _ = time.Now
