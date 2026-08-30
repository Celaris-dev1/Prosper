package audit

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestLog_AppendAndVerify(t *testing.T) {
	dir := t.TempDir()
	key := []byte("test-key-deterministic")
	l, err := NewLogWithKey(filepath.Join(dir, "audit.jsonl"), key)
	if err != nil {
		t.Fatal(err)
	}
	for i := 0; i < 5; i++ {
		if err := l.Append(Entry{User: "alice", Action: "chat", TaskID: "t1"}); err != nil {
			t.Fatal(err)
		}
	}
	n, err := l.VerifyChain()
	if err != nil {
		t.Fatalf("chain verify: %v", err)
	}
	if n != 5 {
		t.Errorf("expected 5 entries, got %d", n)
	}
}

func TestLog_TamperDetected(t *testing.T) {
	dir := t.TempDir()
	key := []byte("test-key")
	l, _ := NewLogWithKey(filepath.Join(dir, "audit.jsonl"), key)
	l.Append(Entry{User: "alice", Action: "chat"})
	l.Append(Entry{User: "bob", Action: "task_run"})

	// tamper with the file
	b, _ := os.ReadFile(l.Path())
	b = []byte(strings.Replace(string(b), `"action":"chat"`, `"action":"HACKED"`, 1))
	os.WriteFile(l.Path(), b, 0o600)

	_, err := l.VerifyChain()
	if err == nil {
		t.Fatal("expected verify to fail on tampered log")
	}
	if !strings.Contains(err.Error(), "HMAC") {
		t.Errorf("expected HMAC error, got %v", err)
	}
}

func TestLog_Export(t *testing.T) {
	dir := t.TempDir()
	key := []byte("k")
	l, _ := NewLogWithKey(filepath.Join(dir, "audit.jsonl"), key)
	l.Append(Entry{Action: "x"})
	l.Append(Entry{Action: "y"})
	n, err := l.Export(filepath.Join(dir, "export.jsonl"))
	if err != nil {
		t.Fatal(err)
	}
	if n == 0 {
		t.Error("expected non-empty export")
	}
	// verify the exported file independently
	l2, _ := NewLogWithKey(filepath.Join(dir, "export.jsonl"), key)
	if _, err := l2.VerifyChain(); err != nil {
		t.Errorf("exported chain failed verify: %v", err)
	}
}
