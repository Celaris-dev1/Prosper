package providers

import (
	"context"
	"fmt"
	"net/http"
	"strings"
	"sync"
	"time"
)

// Provider is an OpenAI-compatible chat-completions endpoint.
type Provider struct {
	Name    string `yaml:"name"`
	BaseURL string `yaml:"base_url"`
	APIKey  string `yaml:"api_key"`
	Models  []string `yaml:"models"`
	Priority int   `yaml:"priority"` // lower = tried first
}

// ChatMessage mirrors the OpenAI chat format.
type ChatMessage struct {
	Role    string `json:"role"`
	Content string `json:"content"`
}

type chatRequest struct {
	Model       string        `json:"model"`
	Messages    []ChatMessage `json:"messages"`
	MaxTokens   int           `json:"max_tokens,omitempty"`
	Temperature float64       `json:"temperature,omitempty"`
}

type chatResponse struct {
	Choices []struct {
		Message struct {
			Content string `json:"content"`
		} `json:"message"`
	} `json:"choices"`
	Usage *Usage `json:"usage,omitempty"`
	Error *struct {
		Message string `json:"message"`
	} `json:"error,omitempty"`
}

// Usage reports token consumption.
type Usage struct {
	PromptTokens     int `json:"prompt_tokens"`
	CompletionTokens int `json:"completion_tokens"`
	TotalTokens      int `json:"total_tokens"`
}

// Chain routes chat requests across providers with failover.
type Chain struct {
	mu        sync.RWMutex
	providers []Provider
	client    *http.Client
}

func NewChain(providers []Provider) *Chain {
	// stable order: priority asc
	for i := 1; i < len(providers); i++ {
		for j := i; j > 0 && providers[j].Priority < providers[j-1].Priority; j-- {
			providers[j], providers[j-1] = providers[j-1], providers[j]
		}
	}
	return &Chain{
		providers: providers,
		client:    &http.Client{Timeout: 120 * time.Second},
	}
}

func (c *Chain) Providers() []Provider {
	c.mu.RLock()
	defer c.mu.RUnlock()
	out := make([]Provider, len(c.providers))
	copy(out, c.providers)
	return out
}

// Chat sends a completion request, trying each provider in priority order.
// Returns (content, usage, providerName, model, error).
func (c *Chain) Chat(ctx context.Context, model string, msgs []ChatMessage, maxTokens int, temperature float64) (string, *Usage, string, string, error) {
	var errs []string
	for pass := 0; pass < 2; pass++ {
		for _, p := range c.Providers() {
			if pass == 0 && len(p.Models) > 0 && !containsModel(p.Models, model) && model != "auto" {
				continue // first pass: only providers serving this model
			}
			if pass == 1 && containsModel(p.Models, model) {
				continue // retry pass: everyone else
			}
			for attempt := 0; attempt < 2; attempt++ {
				content, usage, err := c.call(ctx, p, model, msgs, maxTokens, temperature)
				if err == nil {
					return content, usage, p.Name, model, nil
				}
				// rate-limited: back off and retry once on the same provider
				if isRateLimit(err) && attempt == 0 {
					select {
					case <-time.After(35 * time.Second):
						continue
					case <-ctx.Done():
						return "", nil, "", "", ctx.Err()
					}
				}
				errs = append(errs, fmt.Sprintf("%s: %v", p.Name, err))
				break
			}
		}
	}
	return "", nil, "", "", fmt.Errorf("all providers failed: %s", strings.Join(errs, " | "))
}

func isRateLimit(err error) bool {
	return err != nil && strings.Contains(err.Error(), "429")
}

func containsModel(models []string, m string) bool {
	for _, x := range models {
		if x == m {
			return true
		}
	}
	return false
}

func (c *Chain) call(ctx context.Context, p Provider, model string, msgs []ChatMessage, maxTokens int, temperature float64) (string, *Usage, error) {
	if maxTokens <= 0 {
		maxTokens = 2048
	}
	body := chatRequest{Model: model, Messages: msgs, MaxTokens: maxTokens, Temperature: temperature}
	url := strings.TrimRight(p.BaseURL, "/") + "/chat/completions"

	req, err := http.NewRequestWithContext(ctx, "POST", url, jsonBody(body))
	if err != nil {
		return "", nil, err
	}
	req.Header.Set("Content-Type", "application/json")
	if p.APIKey != "" {
		req.Header.Set("Authorization", "Bearer "+p.APIKey)
	}
	resp, err := c.client.Do(req)
	if err != nil {
		return "", nil, err
	}
	defer resp.Body.Close()

	var cr chatResponse
	if err := decodeJSON(resp.Body, &cr); err != nil {
		return "", nil, fmt.Errorf("bad response (%d)", resp.StatusCode)
	}
	if resp.StatusCode != 200 {
		msg := "unknown error"
		if cr.Error != nil {
			msg = cr.Error.Message
		}
		return "", nil, fmt.Errorf("HTTP %d: %s", resp.StatusCode, truncate(msg, 160))
	}
	if len(cr.Choices) == 0 {
		return "", nil, fmt.Errorf("empty choices")
	}
	return cr.Choices[0].Message.Content, cr.Usage, nil
}
