// MCPRegistry is the orchestrator's view of connected MCP servers.
// Spec §3.2 v0.3+.
//
// MCPRegistry holds a set of *mcp.Server, each with a unique name. It
// exposes the union of all tools (named "<server>.<tool>" to avoid
// collisions) and routes tool calls to the right server.

package orchestrator

import (
	"context"
	"fmt"
	"sort"
	"strings"
	"sync"
	"time"

	"merge/internal/mcp"
)

type MCPRegistry struct {
	mu      sync.RWMutex
	servers map[string]*mcp.Server
	tools   map[string]mcp.Tool // "<server>.<tool>" → spec
}

func NewMCPRegistry() *MCPRegistry {
	return &MCPRegistry{servers: map[string]*mcp.Server{}, tools: map[string]mcp.Tool{}}
}

// Dial starts a new MCP server subprocess and registers it.
func (r *MCPRegistry) Dial(ctx context.Context, name, command string, args, env []string) error {
	srv, err := mcp.Dial(ctx, name, command, args, env)
	if err != nil {
		return err
	}
	tools, err := srv.ListTools(ctx)
	if err != nil {
		_ = srv.Close()
		return err
	}
	r.mu.Lock()
	r.servers[name] = srv
	for _, t := range tools {
		r.tools[name+"."+t.Name] = t
	}
	r.mu.Unlock()
	return nil
}

// Close shuts down all connected servers.
func (r *MCPRegistry) Close() {
	r.mu.Lock()
	defer r.mu.Unlock()
	for _, s := range r.servers {
		_ = s.Close()
	}
}

// Names returns the connected server names (sorted).
func (r *MCPRegistry) Names() []string {
	r.mu.RLock()
	defer r.mu.RUnlock()
	out := make([]string, 0, len(r.servers))
	for n := range r.servers {
		out = append(out, n)
	}
	sort.Strings(out)
	return out
}

// ToolNames returns the registered tool names (sorted), in "<server>.<tool>" form.
func (r *MCPRegistry) ToolNames() []string {
	r.mu.RLock()
	defer r.mu.RUnlock()
	out := make([]string, 0, len(r.tools))
	for n := range r.tools {
		out = append(out, n)
	}
	sort.Strings(out)
	return out
}

// ToolSpec returns the schema for a tool.
func (r *MCPRegistry) ToolSpec(name string) (mcp.Tool, bool) {
	r.mu.RLock()
	defer r.mu.RUnlock()
	t, ok := r.tools[name]
	return t, ok
}

// Call invokes a tool by "<server>.<tool>". args is passed as the
// arguments object per the MCP spec. Returns the textual content of
// the first content block, or an error.
func (r *MCPRegistry) Call(ctx context.Context, name string, args map[string]any) (string, error) {
	r.mu.RLock()
	srvName, toolName, ok := splitToolName(name)
	if !ok {
		r.mu.RUnlock()
		return "", fmt.Errorf("mcp: invalid tool name %q (want <server>.<tool>)", name)
	}
	srv, hasSrv := r.servers[srvName]
	r.mu.RUnlock()
	if !hasSrv {
		return "", fmt.Errorf("mcp: no server named %q", srvName)
	}
	cctx, cancel := context.WithTimeout(ctx, 30*time.Second)
	defer cancel()
	res, err := srv.CallTool(cctx, toolName, args)
	if err != nil {
		return "", err
	}
	if res.IsError {
		return "", fmt.Errorf("mcp: tool reported error")
	}
	for _, c := range res.Content {
		if c.Text != "" {
			return c.Text, nil
		}
	}
	return "", nil
}

func splitToolName(name string) (server, tool string, ok bool) {
	parts := strings.SplitN(name, ".", 2)
	if len(parts) != 2 || parts[0] == "" || parts[1] == "" {
		return "", "", false
	}
	return parts[0], parts[1], true
}
