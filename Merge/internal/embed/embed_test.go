package embed

import (
	"context"
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestOllamaEmbedder_Success(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"embeddings":[[0.1,0.2,0.3,0.4]],"model":"nomic-embed-text"}`))
	}))
	defer srv.Close()
	e := NewOllama(srv.URL, "nomic-embed-text")
	v, err := e.Embed(context.Background(), "hello")
	if err != nil {
		t.Fatal(err)
	}
	if len(v) != 4 {
		t.Errorf("expected 4 dims, got %d", len(v))
	}
}

func TestOllamaEmbedder_HTTPError(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		http.Error(w, "boom", 500)
	}))
	defer srv.Close()
	e := NewOllama(srv.URL, "x")
	if _, err := e.Embed(context.Background(), "x"); err == nil {
		t.Error("expected error on 500")
	}
}

func TestNullEmbedder(t *testing.T) {
	v, err := NullEmbedder{}.Embed(context.Background(), "x")
	if err != nil || v != nil {
		t.Errorf("expected nil/nil, got %v/%v", v, err)
	}
}
