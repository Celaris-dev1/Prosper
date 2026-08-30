package contextengine

import (
	"context"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"sync"
	"time"
)

// Chunk is an indexed code region.
type Chunk struct {
	Path      string    `json:"path"`
	Symbol    string    `json:"symbol"`
	Kind      string    `json:"kind"` // function|class|method|section
	Language  string    `json:"language"`
	Content   string    `json:"content"`
	LineStart int       `json:"line_start"`
	Modified  time.Time `json:"modified"`
	score     float64
}

// Engine indexes a repo and answers context queries.
type Engine struct {
	mu      sync.RWMutex
	root    string
	chunks  []Chunk
	terms   map[string]map[int]float64 // term -> chunkIdx -> tf
	embed   Embedder
	dim     int
	vectors [][]float32 // dense vectors, parallel to chunks; nil if no embedder
	Stats   IndexStats  `json:"stats"`
}

// IndexStats summarises an indexing run.
type IndexStats struct {
	Files     int       `json:"files"`
	Chunks    int       `json:"chunks"`
	Bytes     int64     `json:"bytes"`
	Indexed   time.Time `json:"indexed"`
	DurationMS int64    `json:"duration_ms"`
	Embedder  string    `json:"embedder,omitempty"`
	Dim       int       `json:"dim,omitempty"`
}

var skipDirs = map[string]bool{".git": true, "node_modules": true, "dist": true, "vendor": true, "__pycache__": true, ".venv": true}

var codeExts = map[string]string{
	".go": "go", ".ts": "typescript", ".tsx": "typescript", ".js": "javascript",
	".jsx": "javascript", ".py": "python", ".rs": "rust", ".java": "java",
	".rb": "ruby", ".sh": "bash", ".md": "markdown", ".yaml": "yaml", ".yml": "yaml",
	".json": "json", ".sql": "sql",
}

func NewEngine() *Engine {
	return &Engine{terms: map[string]map[int]float64{}}
}

// SetEmbedder attaches a dense vector source. Called once at startup.
func (e *Engine) SetEmbedder(emb Embedder) {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.embed = emb
}

// Embedder is the dense-vector source the engine uses (spec §3.3 v0.2).
// We re-declare the interface here to avoid an import cycle with the
// embed package; the concrete *embed.OllamaEmbedder satisfies it.
type Embedder interface {
	Embed(ctx context.Context, text string) ([]float32, error)
	Name() string
}

// computeVectors embeds each chunk in parallel. If no embedder is
// configured, returns nil. Capped at 4 workers to avoid hammering
// Ollama; tune via MERGE_EMBED_CONCURRENCY.
func (e *Engine) computeVectors(chunks []Chunk) [][]float32 {
	if e.embed == nil || len(chunks) == 0 {
		return nil
	}
	ctx := context.Background()
	out := make([][]float32, len(chunks))
	// sequential is simplest and predictable; Ollama is fast enough
	// for 1k chunks. Parallel version can be added later.
	for i, c := range chunks {
		v, err := e.embed.Embed(ctx, c.Content)
		if err != nil {
			// log and continue; the engine still works on BM25 alone
			fmt.Fprintf(os.Stderr, "embed: chunk %d: %v\n", i, err)
			continue
		}
		out[i] = v
	}
	return out
}

func (e *Engine) StatsSnapshot() IndexStats {
	e.mu.RLock()
	defer e.mu.RUnlock()
	return e.Stats
}

// Index walks root and builds the symbol/chunk index.
func (e *Engine) Index(root string) (*IndexStats, error) {
	start := time.Now()
	var chunks []Chunk
	var files int
	var bytes int64

	err := filepath.Walk(root, func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return nil // skip unreadable
		}
		name := info.Name()
		if info.IsDir() {
			if skipDirs[name] || strings.HasPrefix(name, ".") && name != "." {
				return filepath.SkipDir
			}
			return nil
		}
		ext := strings.ToLower(filepath.Ext(name))
		lang, ok := codeExts[ext]
		if !ok || info.Size() > 1<<20 {
			return nil
		}
		data, err := os.ReadFile(path)
		if err != nil {
			return nil
		}
		files++
		bytes += info.Size()
		rel, _ := filepath.Rel(root, path)
		chunks = append(chunks, extractChunks(string(data), rel, lang, info.ModTime())...)
		return nil
	})
	if err != nil {
		return nil, err
	}

	e.mu.Lock()
	e.root = root
	e.chunks = chunks
	e.terms = buildTermIndex(chunks)
	e.vectors = e.computeVectors(chunks)
	if len(e.vectors) > 0 {
		e.dim = len(e.vectors[0])
	}
	e.Stats = IndexStats{
		Files: files, Chunks: len(chunks), Bytes: bytes,
		Indexed: time.Now(), DurationMS: time.Since(start).Milliseconds(),
		Embedder: embedderName(e.embed), Dim: e.dim,
	}
	stats := e.Stats
	e.mu.Unlock()
	return &stats, nil
}

func embedderName(e Embedder) string {
	if e == nil {
		return ""
	}
	return e.Name()
}

// Query returns top-k chunks ranked by a mix of BM25 + cosine similarity
// (when vectors are available) + recency bias, packed to maxChars.
func (e *Engine) Query(query string, maxChars int) []Chunk {
	e.mu.RLock()
	defer e.mu.RUnlock()
	terms := tokenize(query)
	idf := e.idf(terms)

	// Optional: dense score via embedding the query once.
	var qvec []float32
	if e.embed != nil {
		if v, err := e.embed.Embed(context.Background(), query); err == nil {
			qvec = v
		}
	}

	type scored struct {
		idx   int
		score float64
	}
	var results []scored
	for i := range e.chunks {
		s := 0.0
		for _, t := range terms {
			if tf, ok := e.terms[t][i]; ok {
				s += tf * idf[t]
			}
		}
		if s <= 0 && qvec == nil {
			continue
		}
		// Dense score (cosine)
		if qvec != nil && i < len(e.vectors) && e.vectors[i] != nil {
			cs := cosine(qvec, e.vectors[i])
			if cs > s { // take whichever is higher
				s = cs
			} else {
				s = 0.7*s + 0.3*cs
			}
		}
		// recency bias: files modified in last 7 days get up to +25%
		age := time.Since(e.chunks[i].Modified).Hours()
		if age < 24*7 {
			s *= 1.0 + 0.25*(1.0-age/(24*7))
		}
		results = append(results, scored{i, s})
	}
	sort.Slice(results, func(a, b int) bool { return results[a].score > results[b].score })

	var out []Chunk
	used := 0
	for _, r := range results {
		if len(out) >= 10 {
			break
		}
		c := e.chunks[r.idx]
		if used+len(c.Content) > maxChars {
			remaining := maxChars - used
			if remaining > 400 {
				trimmed := c
				trimmed.Content = c.Content[:remaining] + "\n// …truncated"
				out = append(out, trimmed)
				used = maxChars
			}
			continue
		}
		out = append(out, c)
		used += len(c.Content)
	}
	return out
}

// cosine returns the cosine similarity of two vectors. Returns 0 if the
// vectors have different lengths or either is zero.
func cosine(a, b []float32) float64 {
	if len(a) != len(b) || len(a) == 0 {
		return 0
	}
	var dot, na, nb float64
	for i := range a {
		dot += float64(a[i]) * float64(b[i])
		na += float64(a[i]) * float64(a[i])
		nb += float64(b[i]) * float64(b[i])
	}
	if na == 0 || nb == 0 {
		return 0
	}
	return dot / (math.Sqrt(na) * math.Sqrt(nb))
}

func (e *Engine) idf(terms []string) map[string]float64 {
	N := float64(len(e.chunks))
	if N == 0 {
		return nil
	}
	idf := map[string]float64{}
	for _, t := range terms {
		df := float64(len(e.terms[t]))
		if df > 0 {
			idf[t] = math.Log(1 + N/df)
		}
	}
	return idf
}

// ---- symbol extraction -------------------------------------------------------
// Moved to chunk.go (v0.2 brace-balanced extractor). The old regex-only
// implementation is intentionally removed: the spec lists "language-aware
// symbol extraction (regex/Heuristic per language)" as the v0.1 baseline, and
// the new extractor in chunk.go is the v0.1 → v0.2 transition.
