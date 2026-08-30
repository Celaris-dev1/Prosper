package mcp

import (
	"context"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// writeFakeServer writes a small python MCP server and returns its
// interpreter. Tests pass "python3" as the command and the script path
// as the only argument via the wrapper.
func writeFakeServer(t *testing.T, body string) (cmd string, args []string) {
	t.Helper()
	dir := t.TempDir()
	path := filepath.Join(dir, "fake_mcp.py")
	if err := os.WriteFile(path, []byte(body), 0o755); err != nil {
		t.Fatal(err)
	}
	return "python3", []string{path}
}

const fakeServerBody = `
import json, sys

def send(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()

for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    try:
        msg = json.loads(line)
    except Exception:
        continue
    mid = msg.get("id")
    method = msg.get("method")
    if method == "initialize":
        send({"jsonrpc":"2.0","id":mid,"result":{"protocolVersion":"2024-11-05","serverInfo":{"name":"fake","version":"0.0.1"},"capabilities":{}}})
    elif method == "tools/list":
        send({"jsonrpc":"2.0","id":mid,"result":{"tools":[{"name":"echo","description":"echoes back","inputSchema":{"type":"object","properties":{"msg":{"type":"string"}}}}]}})
    elif method == "tools/call":
        args = msg.get("params",{}).get("arguments",{})
        text = args.get("msg","")
        send({"jsonrpc":"2.0","id":mid,"result":{"content":[{"type":"text","text":text}]}})
    elif method == "notifications/initialized":
        pass
    else:
        send({"jsonrpc":"2.0","id":mid,"error":{"code":-32601,"message":"method not found"}})
`

const hangingServerBody = `
import json, sys, time
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    try:
        msg = json.loads(line)
    except Exception:
        continue
    mid = msg.get("id")
    method = msg.get("method")
    if method == "initialize":
        sys.stdout.write(json.dumps({"jsonrpc":"2.0","id":mid,"result":{"protocolVersion":"2024-11-05","serverInfo":{"name":"hang","version":"0"},"capabilities":{}}})+"\n")
        sys.stdout.flush()
    elif method == "tools/call":
        time.sleep(5)
        break
    elif method == "notifications/initialized":
        pass
`

func TestDial_Initialize(t *testing.T) {
	cmd, args := writeFakeServer(t, fakeServerBody)
	srv, err := Dial(context.Background(), "test", cmd, args, nil)
	if err != nil {
		t.Fatal(err)
	}
	defer srv.Close()
}

func TestListTools(t *testing.T) {
	cmd, args := writeFakeServer(t, fakeServerBody)
	srv, _ := Dial(context.Background(), "test", cmd, args, nil)
	defer srv.Close()
	tools, err := srv.ListTools(context.Background())
	if err != nil {
		t.Fatal(err)
	}
	if len(tools) != 1 || tools[0].Name != "echo" {
		t.Errorf("expected 1 tool 'echo', got %+v", tools)
	}
}

func TestCallTool(t *testing.T) {
	cmd, args := writeFakeServer(t, fakeServerBody)
	srv, _ := Dial(context.Background(), "test", cmd, args, nil)
	defer srv.Close()
	res, err := srv.CallTool(context.Background(), "echo", map[string]any{"msg": "hi"})
	if err != nil {
		t.Fatal(err)
	}
	if len(res.Content) == 0 || !strings.Contains(res.Content[0].Text, "hi") {
		t.Errorf("expected echo result, got %+v", res)
	}
}

func TestCallTool_Unknown(t *testing.T) {
	cmd, args := writeFakeServer(t, fakeServerBody)
	srv, _ := Dial(context.Background(), "test", cmd, args, nil)
	defer srv.Close()
	_, err := srv.CallTool(context.Background(), "no-such-tool", nil)
	if err == nil {
		t.Error("expected error for unknown tool")
	}
}

func TestTimeout(t *testing.T) {
	cmd, args := writeFakeServer(t, hangingServerBody)
	srv, _ := Dial(context.Background(), "test", cmd, args, nil)
	defer srv.Close()
	ctx, cancel := context.WithTimeout(context.Background(), 200*time.Millisecond)
	defer cancel()
	_, err := srv.CallTool(ctx, "x", nil)
	if err == nil {
		t.Error("expected timeout")
	}
}
