package qualitygate

import (
	"os"
	"path/filepath"
	"testing"
)

func TestStageSecrets_DetectsAWSKey(t *testing.T) {
	dir := t.TempDir()
	p := filepath.Join(dir, "x.go")
	if err := os.WriteFile(p, []byte("package x\nconst k = \"AKIAIOSFODNN7EXAMPLE\"\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	_, n, err := stageSecrets(dir, []string{"x.go"})
	if err != nil {
		t.Fatalf("stageSecrets returned err: %v", err)
	}
	if n == 0 {
		t.Fatal("expected ≥1 secret finding, got 0")
	}
}

func TestStageSecrets_CleanFile(t *testing.T) {
	dir := t.TempDir()
	p := filepath.Join(dir, "x.go")
	if err := os.WriteFile(p, []byte("package x\nfunc Hello() string { return \"hi\" }\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	_, n, _ := stageSecrets(dir, []string{"x.go"})
	if n != 0 {
		t.Fatalf("expected 0 findings, got %d", n)
	}
}

func TestRun_RejectsSecretInRepo(t *testing.T) {
	dir := t.TempDir()
	p := filepath.Join(dir, "y.go")
	_ = os.WriteFile(p, []byte("package y\nconst g = \"ghp_abcdefghijklmnopqrstuvwxyz0123456789AB\"\n"), 0o644)
	r := Run(Options{WorkDir: dir, ChangedFiles: []string{"y.go"}})
	if r.Pass {
		t.Fatalf("expected gate to reject, got pass=true (action=%s)", r.Action)
	}
	if r.Action != "reject" {
		t.Errorf("expected action=reject, got %q", r.Action)
	}
}
