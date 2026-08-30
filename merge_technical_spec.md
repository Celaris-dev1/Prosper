# MERGE — Technical Specification v1.1
## Self-Hosted Vibe Coding Platform

> **v1.1 revision notes** — stack collapsed to Go + TypeScript (Rust/Kotlin/Python deferred),
> Quality Gate decoupled from Firecracker (isolation is a deployment property),
> autocomplete hot path bypasses the gateway, verify-repair loops elevated to a core
> mechanism, public benchmark harness required from Phase 1, JetBrains moved to Phase 4.

---

## 1. Philosophy & Design Principles

1. **Sovereignty First**: All code, models, and data stay on infrastructure you control. No telemetry without explicit opt-in.
2. **Cloud-Like UX**: Installation and daily use must feel as frictionless as signing up for Cursor.
3. **Model Agnostic**: No vendor lock-in. Route intelligently across local and cloud models. BYO-endpoint for everything.
4. **Prove Before Present**: Code is not shown to the user until it passes the Quality Gate pipeline.
5. **Verify-Repair Loops**: The Quality Gate is not just safety — it is the model-quality equalizer. A local 32B that generates → fails the gate → reads the failure → regenerates outperforms a one-shot frontier model on most repo-typical tasks. Escalation rate to cloud is a north-star metric.
6. **Enterprise Ready**: SSO, audit logs, RBAC, and compliance are core features, not upsells.

---

## 2. System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        FRONTEND LAYER (TypeScript)                │
│   VS Code Ext · CLI (single binary) · Web Dashboard · CI Hooks    │
│   (hot path: ext ⇄ local inference directly, control plane only   │
│    for model selection — re-evaluated every N requests)           │
└───────────────────────────┬──────────────────────────────────────┘
                            │ REST / SSE / WebSocket
┌───────────────────────────▼──────────────────────────────────────┐
│                     CORE SERVICES (Go 1.23)                       │
│  ┌────────────┐ ┌─────────────┐ ┌──────────────┐ ┌────────────┐  │
│  │   Model    │ │   Agent     │ │   Context    │ │  Quality   │  │
│  │   Router   │ │ Orchestrator│ │   Engine     │ │  Gate      │  │
│  └─────┬──────┘ └──────┬──────┘ └──────┬───────┘ └─────┬──────┘  │
│        │               │               │               │          │
│  ┌─────▼───────────────▼───────────────▼───────────────▼───────┐ │
│  │        Provider Chain (OpenAI-compatible, failover)          │ │
│  │   Ollama/vLLM (local) → NVIDIA → Groq → Gemini → Cerebras    │ │
│  └──────────────────────────────────────────────────────────────┘ │
└───────────────────────────┬──────────────────────────────────────┘
┌───────────────────────────▼──────────────────────────────────────┐
│                INFRASTRUCTURE (deployment property)               │
│  PostgreSQL · Redis · Qdrant · MinIO                              │
│  Isolation: in-process hardened (personal) → containers (team)    │
│            → Firecracker µVMs (enterprise, Linux/KVM)             │
└──────────────────────────────────────────────────────────────────┘
```

**Language rule**: Go for all core services (Tree-sitter via go-tree-sitter, ONNX via
golang-onnx, official Firecracker Go SDK). TypeScript for all user-facing surfaces
(VS Code SDK, web, CLI). No Python, no Rust, no Kotlin in the core.

---

## 3. Exact Feature Specifications

### 3.1 Model Router (Cascade Router, Go)

- **Task classification**: `autocomplete | inline_edit | chat | feature | architect | debug`
  (heuristic classifier v0.1 → fine-tuned classifier later).
- **Model registry** (YAML, hot-reloadable):
  ```yaml
  models:
    autocomplete: { primary: "qwen2.5-coder-7b", fallback: "deepseek-coder-v2-lite" }
    feature:      { primary: "qwen2.5-coder-32b", cloud_fallback: "groq:gpt-oss-120b" }
    architect:    { primary: "qwen2.5-coder-32b", cloud_fallback: "groq:gpt-oss-120b" }
  providers:            # OpenAI-compatible, tried in order per request
    - { name: ollama,  base_url: "http://localhost:11434/v1", models: ["qwen2.5-coder-7b","qwen2.5-coder-32b"] }
    - { name: nvidia,  base_url: "https://integrate.api.nvidia.com/v1" }
    - { name: groq,    base_url: "https://api.groq.com/openai/v1" }
    - { name: cerebras,base_url: "https://api.cerebras.ai/v1" }
  ```
- **Cost preview** before any cloud fallback: `{estimated_tokens_in, estimated_tokens_out, estimated_cost_usd, model, reason}`.
- **Budget circuit breakers**: per-user/project caps; 80% warn, 100% forces local-only.
- **Escalation metric**: `local_escape_rate = cloud_routed / total` tracked per task type; reported in dashboard and benchmarks.

**API**: `POST /api/v1/router/route` (unchanged from v1.0).

### 3.2 Agent Orchestrator (Go)

- **Plan-Then-Execute**: LLM generates JSON plan → user approves (API/UI) → stepwise execution with SSE events (`plan`, `tool_call`, `tool_result`, `progress`, `gate_result`, `complete`).
- **Tools (MCP-shaped, native Go v0.1; external MCP servers Phase 3+)**:
  `filesystem` (git-aware read/write) · `terminal` (sandboxed exec) · `test` · `lint` · `git`.
- **Verify-Repair**: on gate failure, the orchestrator feeds the failure report back to the
  model and regenerates (max N repair cycles, configurable, default 3).
- **A2A delegation**: Phase 3.

### 3.3 Context Engine (Go)

- v0.1: language-aware symbol extraction (regex/Heuristic per language: Go, TS/JS, Python),
  chunk indexing, in-memory BM25 (bleve) + symbol index + recency bias, greedy token-budget packing.
- v0.2+: go-tree-sitter AST indexing, Qdrant dense vectors (BGE-small ONNX 384-dim), call-graph traversal.
- `.merge-rules` YAML at repo root enforced via prompt injection at the router level.
- Targets: index 100k LOC < 30s; query < 50ms top-10 (achievable: bleve in-memory + Qdrant HNSW).

### 3.4 Quality Gate Pipeline (Go)

> Isolation is a **deployment property**, not a pipeline property. Stages are plain
> subprocesses runnable on any OS. Hardening profile: personal = hardened subprocess
> (no-network, non-root, read-only FS, seccomp where available); team = containers;
> enterprise = Firecracker µVMs.

| Stage | What | Fail condition |
|---|---|---|
| 1. Static Analysis | eslint/tsc/ruff/golangci-lint auto-detected; `.merge-rules` | any error-level finding |
| 2. Tests | run existing suite + agent-written tests | any failure or coverage delta < 0 |
| 3. Semantic Review | embedding similarity vs project patterns (v0.2+) | score < 0.45 |
| 4. Security | secret scan (gitleaks-style regex), injection heuristics | any high-severity finding |
| 5. Build | compile / docker build if changed | build failure |
| 6. Risk Scoring | weighted score → `auto_commit | pull_request | reject` | risk ≥ 0.7 → reject |

Risk formula unchanged from v1.0 (complexity .15 / coverage .20 / security .25 / pattern .20 / blast .20).

### 3.5 Sandbox Manager

- v0.1: hardened subprocess execution (personal tier).
- v0.2: container isolation (team tier).
- v1.0: Firecracker µVM pool with pre-warmed snapshots (enterprise, Linux/KVM only).

### 3.6 Identity, Access & Audit

- v0.1: local users + scoped API keys; append-only JSONL audit log.
- Phase 3: OIDC/SAML SSO, SCIM, RBAC (OPA), PostgreSQL audit with checksums, SOC 2 controls.

### 3.7 Frontends

- **VS Code Extension (TS)**: ghost-text autocomplete (direct-to-local hot path), chat panel, agent mode with per-hunk accept/reject, status bar (model, spend, budget).
- **CLI (TS, single binary via Bun)**: `merge chat|edit|agent|review|cost`.
- **Web Dashboard (TS/React-lite v0.1: server-rendered + vanilla)**: tasks, live SSE feed, cost/budget, router decisions, escalation rate, benchmark results.
- JetBrains plugin: Phase 4.

---

## 4. Tech Stack (revised)

| Layer | Technology | Rationale |
|---|---|---|
| Core services | Go 1.23 | single language, fast, official Firecracker SDK, tree-sitter/ONNX bindings |
| Frontends | TypeScript (+Bun for CLI) | VS Code SDK native, single binary CLI |
| Message bus | in-proc pub/sub v0.1 → NATS (team+) | don't buy infra before users |
| Database | SQLite v0.1 → PostgreSQL 16 (team+) | zero-dep personal install |
| Vector DB | in-memory v0.1 → Qdrant (v0.2) | same interface, swap by config |
| Cache | in-memory v0.1 → Redis (team+) | same |
| Models | Ollama/vLLM + OpenAI-compatible cloud chain | BYO-endpoint everywhere |
| Monitoring | Prometheus /metrics from day 1 | cost + escalation tracking |
| Benchmarks | harness in `e2e-tests/` from Phase 1 | publish numbers or be invisible |

---

## 5. Data Flow

### 5.1 Autocomplete (hot path — no gateway hop)
```
1. keystroke in VS Code
2. ext → cached model decision (router consulted async every N reqs)
3. ext → local vLLM/Ollama /v1/completions (FIM format)
4. stream ghost text   — target P50 < 120ms, P90 < 200ms
5. usage event posted async to gateway for cost/budget
```

### 5.2 Agent task (full pipeline)
```
1. task → gateway → budget check → task record
2. context engine builds package (symbols + rules + budget)
3. router classifies + selects model (cost preview if cloud)
4. orchestrator: plan → (approve) → execute steps with tools
5. changed files → Quality Gate → (fail? → verify-repair loop, max 3)
6. risk score → auto_commit | pull_request | reject
7. audit log + SSE stream to all frontends
```

---

## 6. API Design

Unchanged from v1.0 (§6.1 REST, §6.2 WS) with additions:
```
GET  /api/v1/metrics                 # Prometheus
GET  /api/v1/benchmarks              # latest benchmark results (JSON)
POST /api/v1/tasks/{id}/repair       # manual verify-repair trigger
```

---

## 7. File Structure (revised)

```
merge/
├── cmd/merge-server/main.go         # gateway + all services (single binary v0.1)
├── internal/
│   ├── router/                      # classifier, registry, cascade, budgets
│   ├── providers/                   # OpenAI-compatible chain w/ failover
│   ├── context/                     # indexer, BM25, rules engine
│   ├── qualitygate/                 # stages, risk scoring
│   ├── orchestrator/                # planner, tools, SSE, verify-repair
│   ├── audit/                       # JSONL audit v0.1
│   └── api/                         # HTTP handlers, SSE
├── frontend/
│   ├── cli/                         # TypeScript merge CLI
│   └── dashboard/                   # web UI (served by gateway)
├── infrastructure/
│   ├── models.yaml                  # model registry
│   ├── docker-compose.yml           # team tier deps
│   └── migrations/
├── scripts/
│   ├── install.sh
│   └── setup-models.sh
├── e2e-tests/                       # benchmark harness + E2E suite
├── Makefile
└── README.md
```

---

## 8. Implementation Roadmap (revised)

### Phase 1: Foundation (Weeks 1–6) — **single binary, two languages**
- [x] Go gateway + router + provider chain (failover, cost preview, budgets)
- [x] Context engine v0.1 (symbol index + BM25 + rules)
- [x] Quality Gate v0.1 (static, tests, secrets, build, risk) — hardened subprocess
- [x] Orchestrator v0.1 (plan-then-execute, fs/terminal/test tools, verify-repair)
- [x] Web dashboard + CLI + audit log + /metrics
- [ ] VS Code extension (chat + inline)
- Deliverable: `./merge-server` → working assistant + agent + gate; benchmarks published

### Phase 2: Hardening (Weeks 7–12)
- Qdrant vectors, tree-sitter AST, semantic review stage, container isolation,
  PostgreSQL/Redis swap-in, git tool + PR flow

### Phase 3: Team & Enterprise (Months 4–6)
- SSO/SCIM/RBAC/OPA, audit exports, Helm, NATS, A2A delegation, external MCP servers

### Phase 4: Ecosystem (Months 7–12)
- JetBrains, mobile, CI hooks, MCP marketplace, LoRA fine-tuning on accepted diffs, SOC 2

---

## 9. Key Algorithms

Unchanged from v1.0 (§9.1 cascade routing, §9.2 context pruning, §9.3 risk scoring)
with one addition:

### 9.4 Verify-Repair Loop
```
for attempt in 1..MAX_REPAIRS:
    result = quality_gate.run(diff)
    if result.pass: break
    diff = model.regenerate(original_task, diff, failure_report=result.report)
final_risk = risk_score(result)
action = auto_commit | pull_request | reject
```

---

## 10–13. Deployment, Performance, Security, Risks

- Deployment tiers unchanged (personal `install.sh` → team compose → enterprise Helm).
- Performance targets (revised, honest):
  | Metric | Target |
  |---|---|
  | Autocomplete (hot path) | P50 < 120ms, P90 < 200ms |
  | Agent plan generation | < 5s (local 32B) |
  | Quality Gate simple task | < 30s in-proc |
  | Context query | < 50ms |
  | Local escape rate | < 25% by Phase 2 |
- Security model unchanged (§12), with isolation levels per tier (§3.5).
- Risks (updated): 70B-vs-frontier gap mitigated by verify-repair + repo RAG +
  fine-tuning; Firecracker limited to enterprise tier; funding via open-core
  (Apache core + paid SSO/audit/Helm).

---

*Document Version: 1.1*
*Date: 2026-08-24*
*Status: Revised / Implementation-ready*
