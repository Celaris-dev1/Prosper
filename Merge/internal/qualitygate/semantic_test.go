package qualitygate

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestStageSemantic_CodebaseMatch(t *testing.T) {
	dir := t.TempDir()
	// write several existing files
	for i, body := range []string{
		"package x\nfunc A() {}\n",
		"package x\nfunc B() {}\n",
		"package x\nfunc C() int { return 1 }\n",
	} {
		_ = os.WriteFile(filepath.Join(dir, names(i)), []byte(body), 0o644)
	}
	// new file uses similar style
	new := "package x\nfunc D() { return }\n"
	_ = os.WriteFile(filepath.Join(dir, "new.go"), []byte(new), 0o644)
	detail, err := stageSemantic(dir, []string{"new.go"})
	if err != nil {
		t.Fatalf("expected pass, got err=%v detail=%q", err, detail)
	}
	if !strings.Contains(detail, "score=") {
		t.Errorf("detail missing score: %q", detail)
	}
}

func TestStageSemantic_OutlierFails(t *testing.T) {
	dir := t.TempDir()
	for i, body := range []string{
		"package x\nfunc Alpha() {}\n",
		"package x\nfunc Beta() {}\n",
	} {
		_ = os.WriteFile(filepath.Join(dir, names(i)), []byte(body), 0o644)
	}
	// new file uses very different tokens
	new := "// totally unrelated nonsense xyzzy plover quux\nfunc ZZZZ() {}\n"
	_ = os.WriteFile(filepath.Join(dir, "new.go"), []byte(new), 0o644)
	_, err := stageSemantic(dir, []string{"new.go"})
	if err == nil {
		t.Fatal("expected semantic fail, got nil")
	}
	if !strings.Contains(err.Error(), "below threshold") {
		t.Errorf("err should mention threshold: %v", err)
	}
}

func TestShingles(t *testing.T) {
	s := shingles("foo bar baz qux")
	if len(s) < 1 {
		t.Fatal("expected at least one shingle")
	}
}

func names(i int) string { return []string{"a.go", "b.go", "c.go"}[i] }
