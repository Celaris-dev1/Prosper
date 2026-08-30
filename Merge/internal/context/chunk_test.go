package contextengine

import (
	"strings"
	"testing"
	"time"
)

func TestExtractChunks_Go(t *testing.T) {
	src := `package x

// greet says hi.
func Greet(name string) string {
	return "hi " + name
}

type Server struct {
	Addr string
}

func (s *Server) Listen() error {
	return nil
}
`
	chunks := extractChunks(src, "x.go", "go", time.Now())
	if len(chunks) < 3 {
		t.Fatalf("expected ≥3 chunks (func, struct, method), got %d: %+v", len(chunks), chunks)
	}
	names := map[string]string{}
	for _, c := range chunks {
		names[c.Symbol] = c.Kind
	}
	if names["Greet"] != "function" {
		t.Errorf("Greet should be function, got %q", names["Greet"])
	}
	if names["Server"] != "struct" {
		t.Errorf("Server should be struct, got %q", names["Server"])
	}
	if names["Listen"] != "method" {
		t.Errorf("Listen should be method, got %q", names["Listen"])
	}
}

func TestExtractChunks_BraceBalanced(t *testing.T) {
	// a function with a nested struct literal — body should not close at the inner `}`
	src := `package x
func Outer() int {
	m := map[string]int{
		"a": 1,
		"b": 2,
	}
	return len(m)
}
`
	chunks := extractChunks(src, "x.go", "go", time.Now())
	if len(chunks) != 1 {
		t.Fatalf("expected 1 chunk, got %d", len(chunks))
	}
	if !strings.Contains(chunks[0].Content, "return len(m)") {
		t.Errorf("chunk should include full body, got:\n%s", chunks[0].Content)
	}
}

func TestExtractChunks_TypeScript(t *testing.T) {
	src := `export function hello(name: string): string { return "hi " + name; }
export class Greeter { greet() { return "hello"; } }
`
	chunks := extractChunks(src, "x.ts", "typescript", time.Now())
	if len(chunks) < 2 {
		t.Fatalf("expected ≥2 chunks, got %d", len(chunks))
	}
}

func TestExtractChunks_Python(t *testing.T) {
	src := `def foo(x):
    return x + 1

class Bar:
    def baz(self):
        return 42
`
	chunks := extractChunks(src, "x.py", "python", time.Now())
	if len(chunks) < 2 {
		t.Fatalf("expected ≥2 chunks, got %d", len(chunks))
	}
}
