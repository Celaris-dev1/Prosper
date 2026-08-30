package orchestrator

import (
	"context"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"

	"merge/internal/sandbox"
)

// ToolResult is what a tool returns.
type ToolResult struct {
	Output string
	Err    error
}

// Tools available to the agent (MCP-shaped, native v0.1).
type Tools struct {
	WorkDir    string
	Sandboxer  SandboxRunner
	MCP        *MCPRegistry
	Emitter    func(Event)
}

// SandboxRunner is the subset of *sandbox.Runner the tools need. Decoupling
// keeps the orchestrator package free of platform-specific imports.
type SandboxRunner interface {
	Run(ctx context.Context, opt sandbox.Options) sandbox.Result
}

func (t *Tools) Exec(tool, action string, args map[string]string) ToolResult {
	switch tool {
	case "filesystem":
		return t.filesystem(action, args)
	case "terminal":
		return t.terminal(args)
	case "git":
		return t.git(action, args)
	case "test":
		return t.terminal(map[string]string{"command": testCommand(t.WorkDir)})
	case "lint":
		return t.terminal(map[string]string{"command": lintCommand(t.WorkDir)})
	case "mcp":
		return t.mcpCall(action, args)
	default:
		return ToolResult{Err: fmt.Errorf("unknown tool %q", tool)}
	}
}

// mcpCall invokes an external MCP tool. `action` is the full "<server>.<tool>"
// name; `args` is the argument map (parsed from the agent's TOOL line).
func (t *Tools) mcpCall(action string, args map[string]string) ToolResult {
	if t.MCP == nil {
		return ToolResult{Err: fmt.Errorf("mcp: no registry configured")}
	}
	parsed := map[string]any{}
	for k, v := range args {
		parsed[k] = v
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	out, err := t.MCP.Call(ctx, action, parsed)
	if err != nil {
		return ToolResult{Err: err}
	}
	return ToolResult{Output: out}
}

func (t *Tools) git(action string, args map[string]string) ToolResult {
	switch action {
	case "pr":
		return t.gitPR(args)
	}
	// Allow only a curated subset of git operations (spec §3.2 v0.1: git tool).
	allowed := map[string]bool{
		"status": true, "diff": true, "log": true, "add": true, "commit": true,
		"branch": true, "show": true, "blame": true, "checkout": true, "switch": true,
	}
	if !allowed[action] {
		return ToolResult{Err: fmt.Errorf("git action %q not permitted", action)}
	}
	if !commandExists("git") {
		return ToolResult{Err: fmt.Errorf("git not installed")}
	}
	args2 := []string{action}
	if rest, ok := args["args"]; ok && rest != "" {
		for _, f := range strings.Fields(rest) {
			args2 = append(args2, f)
		}
	}
	ctx, cancel := context.WithTimeout(context.Background(), 60e9)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", args2...)
	cmd.Dir = t.WorkDir
	out, err := cmd.CombinedOutput()
	res := ToolResult{Output: string(out), Err: err}
	if len(res.Output) > 20000 {
		res.Output = res.Output[:20000] + "\n…truncated"
	}
	return res
}

// gitPR creates a branch, commits the working tree, and pushes it. The push
// step is best-effort: if no remote is configured or push is rejected, the
// branch is still created locally so the user can finish manually.
func (t *Tools) gitPR(args map[string]string) ToolResult {
	if !commandExists("git") {
		return ToolResult{Err: fmt.Errorf("git not installed")}
	}
	branch := strings.TrimSpace(args["branch"])
	message := strings.TrimSpace(args["message"])
	if branch == "" {
		branch = fmt.Sprintf("merge/agent-%d", time.Now().Unix())
	}
	if message == "" {
		message = "merge: agent changes"
	}
	steps := [][]string{
		{"checkout", "-b", branch},
		{"add", "-A"},
		{"commit", "-m", message},
		{"push", "-u", "origin", branch},
	}
	var out strings.Builder
	for _, step := range steps {
		ctx, cancel := context.WithTimeout(context.Background(), 60e9)
		cmd := exec.CommandContext(ctx, "git", step...)
		cmd.Dir = t.WorkDir
		b, err := cmd.CombinedOutput()
		out.Write(b)
		if err != nil {
			// push may legitimately fail (no remote) — record and stop
			out.WriteString("\n(stopped at: git " + strings.Join(step, " ") + ")\n")
			cancel()
			return ToolResult{Output: out.String(), Err: err}
		}
		cancel()
	}
	return ToolResult{Output: out.String()}
}

func (t *Tools) filesystem(action string, args map[string]string) ToolResult {
	switch action {
	case "read":
		p := t.resolve(args["path"])
		data, err := os.ReadFile(p)
		if err != nil {
			return ToolResult{Err: err}
		}
		content := string(data)
		if len(content) > 20000 {
			content = content[:20000] + "\n…truncated"
		}
		return ToolResult{Output: content}
	case "write":
		p := t.resolve(args["path"])
		if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
			return ToolResult{Err: err}
		}
		if err := os.WriteFile(p, []byte(args["content"]), 0o644); err != nil {
			return ToolResult{Err: err}
		}
		return ToolResult{Output: "wrote " + args["path"]}
	case "list":
		p := t.resolve(args["path"])
		entries, err := os.ReadDir(p)
		if err != nil {
			return ToolResult{Err: err}
		}
		var names []string
		for _, e := range entries {
			suffix := ""
			if e.IsDir() {
				suffix = "/"
			}
			names = append(names, e.Name()+suffix)
		}
		return ToolResult{Output: strings.Join(names, "\n")}
	default:
		return ToolResult{Err: fmt.Errorf("unknown filesystem action %q", action)}
	}
}

func (t *Tools) terminal(args map[string]string) ToolResult {
	command := strings.TrimSpace(args["command"])
	if command == "" {
		return ToolResult{Err: fmt.Errorf("command required")}
	}
	tier := sandbox.TierProcess
	if v, ok := args["sandbox"]; ok && v != "" {
		tier = sandbox.Tier(v)
	}
	timeout := 120e9
	if t.Sandboxer != nil {
		res := t.Sandboxer.Run(context.Background(), sandbox.Options{
			Tier:    tier,
			WorkDir: t.WorkDir,
			Command: command,
			Timeout: time.Duration(timeout),
		})
		if res.Err != nil {
			return ToolResult{Output: res.Stdout + res.Stderr, Err: res.Err}
		}
		return ToolResult{Output: res.Stdout}
	}
	// Fallback: no sandbox runner wired (e.g. tests) — direct exec.
	ctx, cancel := context.WithTimeout(context.Background(), time.Duration(timeout))
	defer cancel()
	cmd := exec.CommandContext(ctx, "bash", "-c", command)
	cmd.Dir = t.WorkDir
	out, err := cmd.CombinedOutput()
	res := ToolResult{Output: string(out), Err: err}
	if len(res.Output) > 20000 {
		res.Output = res.Output[:20000] + "\n…truncated"
	}
	return res
}

func (t *Tools) resolve(p string) string {
	p = strings.TrimPrefix(p, "./")
	if filepath.IsAbs(p) {
		return p
	}
	return filepath.Join(t.WorkDir, p)
}

func testCommand(dir string) string {
	if _, err := os.Stat(filepath.Join(dir, "go.mod")); err == nil {
		return "go test ./... 2>&1 | tail -20"
	}
	if _, err := os.Stat(filepath.Join(dir, "package.json")); err == nil {
		return "npm test --silent 2>&1 | tail -20"
	}
	return "echo 'no test runner'"
}

func lintCommand(dir string) string {
	if _, err := os.Stat(filepath.Join(dir, "go.mod")); err == nil {
		return "go vet ./... 2>&1 | tail -20"
	}
	if _, err := os.Stat(filepath.Join(dir, "package.json")); err == nil {
		return "npx eslint . 2>&1 | tail -20"
	}
	return "echo 'no linter detected'"
}

func commandExists(name string) bool {
	_, err := exec.LookPath(name)
	return err == nil
}
