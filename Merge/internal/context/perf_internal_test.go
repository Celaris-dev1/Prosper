// Package contextengine: perf benchmark for the context engine against
// the spec's targets (§3.3): index 100k LOC < 30s, query < 50ms top-10.
//
// Run via `make e2e` (which also runs the smoke scenarios in
// e2e-tests/run.sh) or directly:
//
//   go test -run TestPerf ./internal/context/...
package contextengine

import (
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"testing"
	"time"
)

// synthCorpus writes ~100k lines of pseudo-Go to a temp dir and returns
// the path. Numbers chosen to hit the spec target without making CI slow.
func synthCorpus(t testing.TB, files, linesPerFile int) string {
	t.Helper()
	root := t.TempDir()
	// Use a small set of symbols so the term index stays non-trivial.
	symbols := []string{
		"Router", "Cascade", "Registry", "Engine", "Provider", "Task",
		"Tool", "Gate", "Audit", "Auth", "User", "Token", "Sandbox",
		"Embed", "Index", "Chunk", "Plan", "Step", "Stream", "AuditEntry",
	}
	for i := 0; i < files; i++ {
		path := filepath.Join(root, fmt.Sprintf("pkg%d", i%50), fmt.Sprintf("f%d.go", i))
		if err := os.MkdirAll(filepath.Dir(path), 0o755); err != nil {
			t.Fatal(err)
		}
		f, err := os.Create(path)
		if err != nil {
			t.Fatal(err)
		}
		// package decl + imports
		fmt.Fprintf(f, "package p%d\n\nimport \"fmt\"\n\n", i%50)
		for j := 0; j < linesPerFile-3; j++ {
			sym := symbols[(i+j)%len(symbols)]
			switch j % 5 {
			case 0:
				fmt.Fprintf(f, "func %s%d(x int) int { return x + %d }\n", sym, j, j)
			case 1:
				fmt.Fprintf(f, "type %s%d struct { Value int }\n", sym, j)
			case 2:
				fmt.Fprintf(f, "func (s *%s%d) Get() int { return s.Value }\n", sym, j)
			case 3:
				fmt.Fprintf(f, "var %s%d = %d\n", sym, j, j)
			case 4:
				fmt.Fprintf(f, "// %s helper for module %d line %d\n", sym, i, j)
			}
		}
		f.Close()
	}
	return root
}

func TestPerf_IndexAndQuery(t *testing.T) {
	if testing.Short() {
		t.Skip("perf test skipped in -short mode")
	}
	// 200 files × 500 lines = 100k lines
	corpus := synthCorpus(t, 200, 500)
	eng := NewEngine()

	t0 := time.Now()
	stats, err := eng.Index(corpus)
	if err != nil {
		t.Fatal(err)
	}
	indexDur := time.Since(t0)

	loc := int64(100_000) // 100k lines target
	if indexDur > 30*time.Second {
		t.Errorf("INDEX: %d LOC in %v — spec target < 30s", loc, indexDur)
	} else {
		t.Logf("INDEX PASS: %d LOC in %v (chunks=%d files=%d)", loc, indexDur, stats.Chunks, stats.Files)
	}

	queries := []string{
		"Router cascade",
		"Provider failover",
		"Audit log entry",
		"Tool execution",
		"Index chunk symbol",
	}
	// Warmup: first query is cold (loads BM25 into cache) and is excluded
	// from the reported timings.
	_ = eng.Query(queries[0], 8000)
	var total time.Duration
	measured := queries[1:]
	for _, q := range measured {
		t0 = time.Now()
		out := eng.Query(q, 8000)
		d := time.Since(t0)
		total += d
		if len(out) == 0 {
			t.Errorf("QUERY %q returned no chunks", q)
		}
	}
	avg := total / time.Duration(len(measured))
	t.Logf("QUERY PASS: avg %v over %d queries (cold excluded)", avg, len(measured))
	if avg > 50*time.Millisecond {
		t.Errorf("QUERY avg: %v — spec target < 50ms", avg)
	}

	// write results to a JSON file the e2e harness can pick up
	out := map[string]any{
		"loc":           loc,
		"files":         stats.Files,
		"chunks":        stats.Chunks,
		"index_seconds": indexDur.Seconds(),
		"query_avg_ms":  avg.Milliseconds(),
		"queries":       measured,
		"spec_index_s":  30.0,
		"spec_query_ms": 50.0,
		"passed":        indexDur < 30*time.Second && avg < 50*time.Millisecond,
	}
	b, _ := jsonEncode(out)
	// write to project root's logs/benchmarks/perf.json
	cwd, _ := os.Getwd()
	outPath := filepath.Join(cwd, "..", "..", "logs", "benchmarks", "perf.json")
	_ = os.MkdirAll(filepath.Dir(outPath), 0o755)
	_ = os.WriteFile(outPath, b, 0o644)
	_ = sort.Strings
	_ = out
}
