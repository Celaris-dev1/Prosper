package a2a

import (
	"encoding/json"
	"testing"
	"time"
)

func TestHandoff_Validate(t *testing.T) {
	good := &Handoff{
		Protocol: ProtocolVersion,
		From:     "merge://a",
		To:       "merge://b",
		Task:     Task{Prompt: "do x"},
	}
	if err := good.Validate(); err != nil {
		t.Fatalf("expected ok, got %v", err)
	}

	bad := &Handoff{
		Protocol: "wrong",
		From:     "x", To: "y",
		Task: Task{Prompt: "x"},
	}
	if err := bad.Validate(); err == nil {
		t.Error("expected error on bad protocol")
	}

	empty := &Handoff{Protocol: ProtocolVersion, From: "a", To: "b"}
	if err := empty.Validate(); err == nil {
		t.Error("expected error on empty prompt")
	}
}

func TestNewID(t *testing.T) {
	a, b := NewID(), NewID()
	if a == b {
		t.Error("ids should be unique")
	}
	if len(a) < 8 {
		t.Errorf("id too short: %q", a)
	}
}

func TestHandoff_Roundtrip(t *testing.T) {
	h := &Handoff{
		Protocol: ProtocolVersion,
		ID:       NewID(),
		From:     "merge://a",
		To:       "merge://b",
		Task:     Task{Prompt: "x", WorkDir: "/tmp", Approve: true, Deadline: time.Now().Add(time.Hour).Format(time.RFC3339)},
		Callback: "https://example.com/cb",
		CreatedAt: time.Now().UTC(),
	}
	b, err := json.Marshal(h)
	if err != nil {
		t.Fatal(err)
	}
	var back Handoff
	if err := json.Unmarshal(b, &back); err != nil {
		t.Fatal(err)
	}
	if back.Task.Prompt != h.Task.Prompt {
		t.Errorf("prompt mismatch: %q vs %q", back.Task.Prompt, h.Task.Prompt)
	}
}
