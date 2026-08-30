// Package mcp implements the Model Context Protocol client (spec §3.2 v0.3+).
// We support the stdio transport: spawn a subprocess, speak JSON-RPC 2.0
// over stdin/stdout. This lets the agent call tools exposed by external
// servers (e.g. the official GitHub MCP server, Postgres MCP, etc.) in
// addition to the native tools in internal/orchestrator/tools.go.
//
// Wire format (one JSON object per line on stdout):
//
//	{"jsonrpc":"2.0","id":1,"method":"tools/list"}
//	{"jsonrpc":"2.0","id":1,"result":{"tools":[{"name":"...", ...}]}}
//
// Errors use {"code":-32601,"message":"method not found"} etc.
//
// We deliberately do NOT implement the HTTP+SSE transport here: the spec
// marks stdio as the default and our deployment model (single binary,
// local-first) is best served by subprocess communication.
package mcp

import (
	"bufio"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"os/exec"
	"sync"
	"sync/atomic"
	"time"
)

const (
	ProtocolVersion = "2024-11-05"
	ClientName      = "merge-gateway"
	ClientVersion   = "0.2.0"
)

// Tool is an MCP tool description (subset of the full schema).
type Tool struct {
	Name        string                 `json:"name"`
	Description string                 `json:"description,omitempty"`
	InputSchema map[string]interface{} `json:"inputSchema,omitempty"`
}

// CallResult is the result of a tool/call.
type CallResult struct {
	Content []Content `json:"content"`
	IsError bool      `json:"isError,omitempty"`
}

type Content struct {
	Type string `json:"type"`
	Text string `json:"text,omitempty"`
	Data string `json:"data,omitempty"`
}

// Server is one running MCP subprocess.
type Server struct {
	Name    string
	Command string
	Args    []string
	Env     []string

	cmd     *exec.Cmd
	stdin   io.WriteCloser
	stdout  *bufio.Reader
	stderr  io.ReadCloser
	nextID  atomic.Int64
	pending map[int64]chan *json.RawMessage
	mu      sync.Mutex
	closed  bool
}

// Dial spawns the server subprocess and performs the initialize handshake.
func Dial(ctx context.Context, name, command string, args, env []string) (*Server, error) {
	cmd := exec.CommandContext(ctx, command, args...)
	cmd.Env = append(os.Environ(), env...)
	stdin, err := cmd.StdinPipe()
	if err != nil {
		return nil, err
	}
	stdout, err := cmd.StdoutPipe()
	if err != nil {
		return nil, err
	}
	stderr, err := cmd.StderrPipe()
	if err != nil {
		return nil, err
	}
	if err := cmd.Start(); err != nil {
		return nil, err
	}
	s := &Server{
		Name:    name,
		Command: command,
		Args:    args,
		Env:     env,
		cmd:     cmd,
		stdin:   stdin,
		stdout:  bufio.NewReader(stdout),
		stderr:  stderr,
		pending: map[int64]chan *json.RawMessage{},
	}
	go s.readLoop()
	go s.drainStderr()
	if err := s.initialize(ctx); err != nil {
		_ = s.Close()
		return nil, err
	}
	return s, nil
}

// Close terminates the subprocess.
func (s *Server) Close() error {
	s.mu.Lock()
	if s.closed {
		s.mu.Unlock()
		return nil
	}
	s.closed = true
	s.mu.Unlock()
	_ = s.stdin.Close()
	_ = s.cmd.Process.Kill()
	return s.cmd.Wait()
}

// initialize sends the initialize request and the initialized notification.
func (s *Server) initialize(ctx context.Context) error {
	params := map[string]any{
		"protocolVersion": ProtocolVersion,
		"clientInfo": map[string]string{
			"name":    ClientName,
			"version": ClientVersion,
		},
		"capabilities": map[string]any{},
	}
	var out struct {
		Result struct {
			ProtocolVersion string                 `json:"protocolVersion"`
			ServerInfo      map[string]string      `json:"serverInfo"`
			Capabilities    map[string]interface{} `json:"capabilities"`
		} `json:"result"`
	}
	if err := s.call(ctx, "initialize", params, &out); err != nil {
		return err
	}
	// send initialized notification (no response expected)
	return s.notify("notifications/initialized", nil)
}

// ListTools returns the tools advertised by the server.
func (s *Server) ListTools(ctx context.Context) ([]Tool, error) {
	var out struct {
		Result struct {
			Tools []Tool `json:"tools"`
		} `json:"result"`
	}
	if err := s.call(ctx, "tools/list", nil, &out); err != nil {
		return nil, err
	}
	return out.Result.Tools, nil
}

// CallTool invokes a tool by name with the given arguments.
func (s *Server) CallTool(ctx context.Context, name string, args map[string]any) (*CallResult, error) {
	var out struct {
		Result CallResult `json:"result"`
	}
	if err := s.call(ctx, "tools/call", map[string]any{
		"name":      name,
		"arguments": args,
	}, &out); err != nil {
		return nil, err
	}
	return &out.Result, nil
}

// call sends a JSON-RPC request and waits for the matching response.
// The response (when not an error) is `{"id":N,"result":<X>}`; the
// caller supplies a struct shaped as `struct{Result T}` and we populate
// out.Result. For nil out (fire-and-forget) we just discard.
func (s *Server) call(ctx context.Context, method string, params any, out any) error {
	id := int64(s.nextID.Add(1))
	ch := make(chan *json.RawMessage, 1)
	s.mu.Lock()
	s.pending[id] = ch
	s.mu.Unlock()

	req := map[string]any{"jsonrpc": "2.0", "id": id, "method": method}
	if params != nil {
		req["params"] = params
	}
	body, err := json.Marshal(req)
	if err != nil {
		return err
	}
	body = append(body, '\n')
	if _, err := s.stdin.Write(body); err != nil {
		return err
	}

	// wait for response with timeout
	timeout := 30 * time.Second
	if d, ok := ctx.Deadline(); ok {
		timeout = time.Until(d)
	}
	select {
	case <-time.After(timeout):
		s.mu.Lock()
		delete(s.pending, id)
		s.mu.Unlock()
		return fmt.Errorf("mcp: %s: timeout after %v", method, timeout)
	case raw := <-ch:
		if raw == nil {
			return fmt.Errorf("mcp: %s: no response (server closed)", method)
		}
		// full response envelope
		var env struct {
			Error *struct {
				Code    int    `json:"code"`
				Message string `json:"message"`
			} `json:"error"`
		}
		if err := json.Unmarshal(*raw, &env); err == nil && env.Error != nil {
			return fmt.Errorf("mcp: %s: [%d] %s", method, env.Error.Code, env.Error.Message)
		}
		if out != nil {
			// raw is the "result" object; unwrap via the caller's struct
			return unmarshalResult(*raw, out)
		}
		return nil
	}
}

// unmarshalResult decodes {"result": X} into the caller-supplied
// struct{Result T}. We use reflection to set the embedded field.
func unmarshalResult(raw json.RawMessage, out any) error {
	// unwrap "result"
	var env struct {
		Result json.RawMessage `json:"result"`
	}
	if err := json.Unmarshal(raw, &env); err != nil {
		return err
	}
	// use json.Unmarshal on out — since out is shaped as struct{Result T},
	// we need to set out's embedded "Result" field. Easiest path: marshal
	// result back into an envelope and unmarshal into out.
	wrapped := []byte(`{"result":`)
	wrapped = append(wrapped, env.Result...)
	wrapped = append(wrapped, '}')
	return json.Unmarshal(wrapped, out)
}

func (s *Server) notify(method string, params any) error {
	req := map[string]any{"jsonrpc": "2.0", "method": method}
	if params != nil {
		req["params"] = params
	}
	body, _ := json.Marshal(req)
	body = append(body, '\n')
	_, err := s.stdin.Write(body)
	return err
}

// readLoop reads responses from the server and dispatches to pending channels.
func (s *Server) readLoop() {
	for {
		line, err := s.stdout.ReadBytes('\n')
		if err != nil {
			s.mu.Lock()
			for id, ch := range s.pending {
				close(ch)
				delete(s.pending, id)
			}
			s.mu.Unlock()
			return
		}
		var msg struct {
			ID     int64           `json:"id"`
			Result json.RawMessage `json:"result"`
			Error  *struct {
				Code    int    `json:"code"`
				Message string `json:"message"`
			} `json:"error"`
		}
		if err := json.Unmarshal(line, &msg); err != nil {
			continue
		}
		if msg.ID == 0 {
			continue
		}
		s.mu.Lock()
		ch, ok := s.pending[msg.ID]
		if ok {
			delete(s.pending, msg.ID)
		}
		s.mu.Unlock()
		if ok {
			// send the full raw line so the caller can inspect both
			// result and error
			raw := json.RawMessage(line)
			ch <- &raw
		}
	}
}

func (s *Server) drainStderr() {
	// discard; useful when debugging if you swap for os.Stderr
	io.Copy(io.Discard, s.stderr)
}
