// Package embed provides pluggable text embedding for the context engine
// (spec §3.3). The default implementation calls Ollama's /api/embed HTTP
// endpoint, which serves models like nomic-embed-text (768-dim) and
// all-minilm (384-dim) — the same family of models Qdrant users embed
// with. The vector dimension is reported by the model and recorded
// in IndexStats.Dim.
//
// We deliberately avoid ONNX here: the gateway binary stays pure Go
// and the embedding is delegated to Ollama (which already has its own
// C++ runtime). For air-gapped or non-Ollama setups, swap Embedder
// for an in-process one.
package embed

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"strings"
	"time"
)

// Embedder produces a dense vector for a text.
type Embedder interface {
	Embed(ctx context.Context, text string) ([]float32, error)
	Dim() int
	Name() string
}

// OllamaEmbedder calls http://host/api/embed with the given model.
type OllamaEmbedder struct {
	BaseURL string
	Model   string
	HTTP    *http.Client
}

func NewOllama(baseURL, model string) *OllamaEmbedder {
	if baseURL == "" {
		baseURL = envOr("OLLAMA_BASE_URL", "http://localhost:11434")
	}
	if model == "" {
		model = envOr("MERGE_EMBED_MODEL", "nomic-embed-text")
	}
	return &OllamaEmbedder{
		BaseURL: strings.TrimRight(baseURL, "/"),
		Model:   model,
		HTTP:    &http.Client{Timeout: 60 * time.Second},
	}
}

func envOr(k, d string) string {
	if v := os.Getenv(k); v != "" {
		return v
	}
	return d
}

type ollamaEmbedReq struct {
	Model string `json:"model"`
	Input string `json:"input"`
}

type ollamaEmbedResp struct {
	Embeddings [][]float32 `json:"embeddings"`
	Model      string      `json:"model"`
}

// Embed returns the embedding vector for the given text.
func (o *OllamaEmbedder) Embed(ctx context.Context, text string) ([]float32, error) {
	body, _ := json.Marshal(ollamaEmbedReq{Model: o.Model, Input: text})
	req, err := http.NewRequestWithContext(ctx, "POST", o.BaseURL+"/api/embed", bytes.NewReader(body))
	if err != nil {
		return nil, err
	}
	req.Header.Set("Content-Type", "application/json")
	resp, err := o.HTTP.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 {
		b, _ := io.ReadAll(resp.Body)
		return nil, fmt.Errorf("ollama embed: HTTP %d: %s", resp.StatusCode, truncate(string(b), 200))
	}
	var out ollamaEmbedResp
	if err := json.NewDecoder(resp.Body).Decode(&out); err != nil {
		return nil, err
	}
	if len(out.Embeddings) == 0 {
		return nil, fmt.Errorf("ollama embed: no vectors returned")
	}
	return out.Embeddings[0], nil
}

func (o *OllamaEmbedder) Dim() int    { return -1 } // unknown until first call
func (o *OllamaEmbedder) Name() string { return "ollama:" + o.Model }

// NullEmbedder returns a zero vector. Used as a fallback when no embedder
// is configured (and in tests).
type NullEmbedder struct{}

func (NullEmbedder) Embed(_ context.Context, _ string) ([]float32, error) {
	return nil, nil
}
func (NullEmbedder) Dim() int     { return 0 }
func (NullEmbedder) Name() string { return "null" }

func truncate(s string, n int) string {
	if len(s) <= n {
		return s
	}
	return s[:n] + "…"
}
