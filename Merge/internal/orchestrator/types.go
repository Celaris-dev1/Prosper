package orchestrator

import "fmt"

// Step is one plan step.
type Step struct {
	Title       string `json:"title"`
	Description string `json:"description,omitempty"`
}

// Plan is the agent's plan before execution.
type Plan struct {
	Title string `json:"title"`
	Steps []Step `json:"steps"`
}

// Event is an SSE-streamable orchestrator event.
type Event struct {
	Type    string `json:"type"` // plan | tool_call | tool_result | progress | gate_result | complete | error
	Content string `json:"content,omitempty"`
	Step    int    `json:"step,omitempty"`
	Total   int    `json:"total,omitempty"`
	Tool    string `json:"tool,omitempty"`
	Action  string `json:"action,omitempty"`
	Path    string `json:"path,omitempty"`
	Status  string `json:"status,omitempty"`
	Diff    string `json:"diff,omitempty"`
	Summary string `json:"summary,omitempty"`
}

// Task is a full agent task record.
type Task struct {
	ID          string   `json:"id"`
	Prompt      string   `json:"prompt"`
	WorkDir     string   `json:"work_dir"`
	Status      string   `json:"status"` // planning | awaiting_approval | executing | gating | completed | failed | rejected
	Plan        *Plan    `json:"plan,omitempty"`
	Model       string   `json:"model,omitempty"`
	Tier        string   `json:"tier,omitempty"`
	Files       []string `json:"files_touched,omitempty"`
	GateSummary string   `json:"gate_summary,omitempty"`
	SummaryField string  `json:"summary,omitempty"`
	RiskScore   float64  `json:"risk_score,omitempty"`
	OutputAction string  `json:"output_action,omitempty"`
	Error       string   `json:"error,omitempty"`
	CreatedAt   string   `json:"created_at"`
}

func (t *Task) Summary() string {
	if t.OutputAction == "auto_commit" {
		return fmt.Sprintf("completed via auto_commit (risk %.2f)", t.RiskScore)
	}
	if t.OutputAction == "pull_request" {
		return fmt.Sprintf("completed, requires review (risk %.2f)", t.RiskScore)
	}
	if t.Status == "failed" || t.OutputAction == "reject" {
		return fmt.Sprintf("rejected/failed (risk %.2f)", t.RiskScore)
	}
	return t.Status
}
