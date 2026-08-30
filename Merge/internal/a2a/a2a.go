// Package a2a implements the Agent-to-Agent delegation scaffold (spec §3.2,
// Phase 3). It allows one MERGE instance to delegate a sub-task to another
// and to be delegated to. The handoff record is plain JSON so any agent —
// not just MERGE — can speak the protocol.
//
// Wire format (version 1):
//
//	{
//	  "protocol":    "merge-a2a/1",
//	  "id":          "hnd_...",
//	  "parent_id":   "task_...",     // optional, the calling task
//	  "from":        "merge://host1", // agent URI
//	  "to":          "merge://host2",
//	  "task":        {                // spec-compliant task request
//	    "prompt":     "...",
//	    "work_dir":   "...",
//	    "approve":    true,
//	    "deadline":   "RFC3339"
//	  },
//	  "callback":    "https://host1/a2a/result", // optional
//	  "result":      { ... }            // populated on completion
//	}
//
// Implementation note: the spec lists A2A as "Phase 3". This package
// implements only the wire format and the local engine wiring; actual
// cross-process delivery uses stdlib http.Client. Replace with the official
// A2A spec when it lands.
package a2a

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"net/http"
	"time"
)

const ProtocolVersion = "merge-a2a/1"

type Handoff struct {
	Protocol  string          `json:"protocol"`
	ID        string          `json:"id"`
	ParentID  string          `json:"parent_id,omitempty"`
	From      string          `json:"from"`
	To        string          `json:"to"`
	Task      Task            `json:"task"`
	Callback  string          `json:"callback,omitempty"`
	Result    json.RawMessage `json:"result,omitempty"`
	Status    string          `json:"status"` // pending | running | done | failed
	CreatedAt time.Time       `json:"created_at"`
}

type Task struct {
	Prompt   string `json:"prompt"`
	WorkDir  string `json:"work_dir,omitempty"`
	Approve  bool   `json:"approve,omitempty"`
	Deadline string `json:"deadline,omitempty"`
}

type Result struct {
	TaskID    string  `json:"task_id"`
	Status    string  `json:"status"`
	Summary   string  `json:"summary,omitempty"`
	RiskScore float64 `json:"risk_score,omitempty"`
	Action    string  `json:"action,omitempty"`
}

// NewID returns a unique handoff id.
func NewID() string {
	var b [8]byte
	_, _ = rand.Read(b[:])
	return "hnd_" + hex.EncodeToString(b[:])
}

// Validate returns an error if the handoff is malformed.
func (h *Handoff) Validate() error {
	if h.Protocol != ProtocolVersion {
		return fmt.Errorf("a2a: protocol must be %q, got %q", ProtocolVersion, h.Protocol)
	}
	if h.Task.Prompt == "" {
		return fmt.Errorf("a2a: task.prompt is required")
	}
	if h.From == "" || h.To == "" {
		return fmt.Errorf("a2a: from and to are required")
	}
	return nil
}

// Client sends a handoff to a remote MERGE instance.
type Client struct {
	HTTP *http.Client
}

func NewClient() *Client {
	return &Client{HTTP: &http.Client{Timeout: 30 * time.Second}}
}

// Deliver POSTs the handoff to remoteURL (e.g. http://host:port/a2a/inbox).
// The remote server should accept and queue the handoff, then POST back to
// the callback URL (if set) when the task completes.
func (c *Client) Deliver(ctx context.Context, remoteURL string, h *Handoff) error {
	body, err := json.Marshal(h)
	if err != nil {
		return err
	}
	req, err := http.NewRequestWithContext(ctx, "POST", remoteURL, bytes.NewReader(body))
	if err != nil {
		return err
	}
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-Merge-A2A-Protocol", ProtocolVersion)
	resp, err := c.HTTP.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if resp.StatusCode/100 != 2 {
		return fmt.Errorf("a2a: remote %s returned HTTP %d", remoteURL, resp.StatusCode)
	}
	return nil
}
