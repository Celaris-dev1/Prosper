package router

import (
	"fmt"
	"strings"
)

// RouteRequest is the cascade router input.
type RouteRequest struct {
	TaskType      TaskType `json:"task_type"`
	ContextTokens int      `json:"context_tokens"`
	Complexity    string   `json:"complexity_hint"`
	BudgetLeftUSD float64  `json:"budget_remaining_usd"`
	Prompt        string   `json:"prompt,omitempty"`
}

// RouteDecision is the cascade router output.
type RouteDecision struct {
	Model        string  `json:"selected_model"`
	Tier         string  `json:"tier"` // local | cloud
	Provider     string  `json:"provider_hint"`
	EstLatencyMS int     `json:"estimated_latency_ms"`
	EstCostUSD   float64 `json:"estimated_cost_usd"`
	Reason       string  `json:"reason"`
	Confidence   float64 `json:"confidence"`
	Forced       bool    `json:"forced,omitempty"` // true when local was chosen because cloud was blocked (budget or no fallback)
}

// capability scores for the LOCAL primary model per task type (v0.1 heuristic).
var localCapability = map[TaskType]float64{
	TaskAutocomplete: 0.90,
	TaskInlineEdit:   0.82,
	TaskChat:         0.78,
	TaskDebug:        0.70,
	TaskFeature:      0.62,
	TaskArchitect:    0.50,
}

// confidence thresholds: below this, consider cloud fallback.
var confidenceThreshold = map[TaskType]float64{
	TaskAutocomplete: 0.85,
	TaskInlineEdit:   0.75,
	TaskChat:         0.70,
	TaskDebug:        0.65,
	TaskFeature:      0.55,
	TaskArchitect:    0.45,
}

// estCost per 1k tokens (local ~free, cloud estimate).
const cloudCostPer1k = 0.002

// Classify heuristically infers the task type from a prompt (v0.1).
func Classify(prompt string) TaskType {
	p := strings.ToLower(prompt)
	switch {
	case strings.Contains(p, "refactor"), strings.Contains(p, "architecture"), strings.Contains(p, "design "):
		return TaskArchitect
	case strings.Contains(p, "fix"), strings.Contains(p, "error"), strings.Contains(p, "bug"), strings.Contains(p, "broken"):
		return TaskDebug
	case strings.Contains(p, "implement"), strings.Contains(p, "add "), strings.Contains(p, "create "), strings.Contains(p, "build "):
		return TaskFeature
	case strings.HasPrefix(p, "what "), strings.HasPrefix(p, "how "), strings.Contains(p, "explain"), strings.Contains(p, "?"):
		return TaskChat
	default:
		return TaskChat
	}
}

// Route applies the cascade: local primary → (confidence check) → cloud fallback → local anyway.
func Route(req RouteRequest, entry *ModelEntry) (*RouteDecision, error) {
	if entry == nil {
		return nil, fmt.Errorf("no registry entry for task %s", req.TaskType)
	}
	cap := localCapability[req.TaskType]
	// complexity penalty
	if req.Complexity == "multi_file" || req.ContextTokens > 20000 {
		cap -= 0.12
	}
	if req.ContextTokens > 60000 {
		cap -= 0.10
	}
	threshold := confidenceThreshold[req.TaskType]

	primary := &RouteDecision{
		Model:        entry.Primary,
		Tier:         "local",
		EstLatencyMS: 420,
		EstCostUSD:   0.0,
		Confidence:   cap,
		Reason:       fmt.Sprintf("local capability %.2f vs threshold %.2f", cap, threshold),
	}

	if cap >= threshold {
		primary.Reason = "local model confidence above threshold"
		return primary, nil
	}

	// cloud fallback path — check budget
	estTokensIn := req.ContextTokens
	if estTokensIn < 1000 {
		estTokensIn = 4000
	}
	estCost := (float64(estTokensIn)/1000.0 + 0.5) * cloudCostPer1k
	if req.BudgetLeftUSD > 0 && req.BudgetLeftUSD < estCost {
		primary.Reason = fmt.Sprintf("budget exhausted ($%.2f left) — forcing local despite low confidence", req.BudgetLeftUSD)
		primary.Forced = true
		return primary, nil
	}
	if entry.CloudFallback == "" {
		primary.Reason = "no cloud fallback configured — local only"
		primary.Forced = true
		return primary, nil
	}

	return &RouteDecision{
		Model:        entry.CloudFallback,
		Tier:         "cloud",
		EstLatencyMS: 1800,
		EstCostUSD:   estCost,
		Confidence:   0.9,
		Reason: fmt.Sprintf("local capability %.2f below threshold %.2f — escalating to cloud",
			cap, threshold),
	}, nil
}
