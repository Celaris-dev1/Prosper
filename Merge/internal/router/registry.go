package router

import (
	"fmt"
	"os"
	"sync"

	"gopkg.in/yaml.v3"
)

// TaskType classifies incoming requests.
type TaskType string

const (
	TaskAutocomplete TaskType = "autocomplete"
	TaskInlineEdit   TaskType = "inline_edit"
	TaskChat         TaskType = "chat"
	TaskFeature      TaskType = "feature"
	TaskArchitect    TaskType = "architect"
	TaskDebug        TaskType = "debug"
)

// ModelEntry describes model slots for a task type.
type ModelEntry struct {
	Primary       string `yaml:"primary"`
	Fallback      string `yaml:"fallback"`
	CloudFallback string `yaml:"cloud_fallback"`
}

// ProviderSpec is a declarative provider entry loaded from models.yaml.
type ProviderSpec struct {
	Name       string   `yaml:"name"`
	BaseURL    string   `yaml:"base_url"`
	APIKeyEnv  string   `yaml:"api_key_env"`
	Models     []string `yaml:"models"`
	Priority   int      `yaml:"priority"`
}

// Registry is the hot-reloadable model + provider registry.
type Registry struct {
	mu        sync.RWMutex
	Path      string
	Models    map[TaskType]*ModelEntry `yaml:"models"`
	Providers []ProviderSpec           `yaml:"providers"`

	// Per-task .merge-rules (YAML at repo root) — enforced via prompt injection.
	MergeRules string
}

func NewRegistry(path string) (*Registry, error) {
	r := &Registry{Path: path}
	if err := r.Reload(); err != nil {
		return nil, err
	}
	return r, nil
}

func (r *Registry) Reload() error {
	b, err := os.ReadFile(r.Path)
	if err != nil {
		return fmt.Errorf("registry read: %w", err)
	}
	var parsed struct {
		Models    map[TaskType]*ModelEntry `yaml:"models"`
		Providers []ProviderSpec           `yaml:"providers"`
	}
	if err := yaml.Unmarshal(b, &parsed); err != nil {
		return fmt.Errorf("registry parse: %w", err)
	}
	if len(parsed.Models) == 0 {
		return fmt.Errorf("registry empty")
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	r.Models = parsed.Models
	r.Providers = parsed.Providers
	return nil
}

func (r *Registry) LoadMergeRules(repoRoot string) {
	candidates := []string{".merge-rules", ".merge-rules.yaml", ".merge-rules.yml"}
	for _, c := range candidates {
		p := repoRoot + "/" + c
		if b, err := os.ReadFile(p); err == nil {
			r.mu.Lock()
			r.MergeRules = string(b)
			r.mu.Unlock()
			return
		}
	}
}

// BuildProviders converts ProviderSpecs to providers.Provider, resolving API keys
// from the environment. Providers with no API key (or unset api_key_env) are
// included with an empty key; the HTTP layer will simply not set Authorization
// (correct for local Ollama).
func (r *Registry) BuildProviders() []providerSpec {
	r.mu.RLock()
	defer r.mu.RUnlock()
	out := make([]providerSpec, 0, len(r.Providers))
	for _, p := range r.Providers {
		key := ""
		if p.APIKeyEnv != "" {
			key = os.Getenv(p.APIKeyEnv)
		}
		out = append(out, providerSpec{
			Name: p.Name, BaseURL: p.BaseURL, APIKey: key,
			Models: p.Models, Priority: p.Priority,
		})
	}
	return out
}

// providerSpec is the resolved form of ProviderSpec (api_key_env → real key).
// We keep it as a local alias to avoid circular imports on the providers pkg.
type providerSpec struct {
	Name     string
	BaseURL  string
	APIKey   string
	Models   []string
	Priority int
}

func (r *Registry) Entry(t TaskType) *ModelEntry {
	r.mu.RLock()
	defer r.mu.RUnlock()
	return r.Models[t]
}
