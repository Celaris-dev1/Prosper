package router

import "testing"

func TestClassify(t *testing.T) {
	cases := []struct {
		in   string
		want TaskType
	}{
		{"refactor the auth module", TaskArchitect},
		{"design the data model", TaskArchitect},
		{"fix the broken login", TaskDebug},
		{"why is this broken?", TaskDebug},
		{"implement a reverse function", TaskFeature},
		{"add a button", TaskFeature},
		{"what does this do?", TaskChat},
		{"explain the difference", TaskChat},
		{"", TaskChat},
	}
	for _, c := range cases {
		got := Classify(c.in)
		if got != c.want {
			t.Errorf("Classify(%q) = %q, want %q", c.in, got, c.want)
		}
	}
}

func TestRoute_ConfidentLocal(t *testing.T) {
	entry := &ModelEntry{Primary: "qwen2.5-coder-7b", CloudFallback: "openai/gpt-oss-120b"}
	d, err := Route(RouteRequest{
		TaskType:      TaskAutocomplete,
		ContextTokens: 1000,
		BudgetLeftUSD: 10,
	}, entry)
	if err != nil {
		t.Fatal(err)
	}
	if d.Tier != "local" {
		t.Errorf("expected local tier, got %q", d.Tier)
	}
}

func TestRoute_EscalatesOnLargeContext(t *testing.T) {
	entry := &ModelEntry{Primary: "qwen2.5-coder-32b", CloudFallback: "openai/gpt-oss-120b"}
	d, err := Route(RouteRequest{
		TaskType:      TaskArchitect,
		ContextTokens: 80000,
		BudgetLeftUSD: 10,
	}, entry)
	if err != nil {
		t.Fatal(err)
	}
	if d.Tier != "cloud" {
		t.Errorf("expected cloud tier for low-confidence architect task, got %q (conf=%.2f)", d.Tier, d.Confidence)
	}
}

func TestRoute_BudgetForcesLocal(t *testing.T) {
	entry := &ModelEntry{Primary: "qwen2.5-coder-32b", CloudFallback: "openai/gpt-oss-120b"}
	d, err := Route(RouteRequest{
		TaskType:      TaskArchitect,
		ContextTokens: 80000,
		BudgetLeftUSD: 0.0001,
	}, entry)
	if err != nil {
		t.Fatal(err)
	}
	if d.Tier != "local" {
		t.Errorf("expected local when budget is exhausted, got %q", d.Tier)
	}
	if !d.Forced {
		t.Error("expected Forced=true when budget forces local")
	}
}

func TestBudget_WarnAndHalt(t *testing.T) {
	b := NewBudget()
	b.SetCap("u1", 1.0)
	if warn, halt := b.Record("u1", 0.5); warn || halt {
		t.Errorf("50%% should not warn/halt: warn=%v halt=%v", warn, halt)
	}
	if warn, halt := b.Record("u1", 0.35); !warn || halt {
		t.Errorf("85%% should warn: warn=%v halt=%v", warn, halt)
	}
	if warn, halt := b.Record("u1", 0.20); !warn || !halt {
		t.Errorf("105%% should halt: warn=%v halt=%v", warn, halt)
	}
}
