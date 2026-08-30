# MERGE — Sovereign Vibe Coding Platform

Self-hosted, model-agnostic coding platform. Local-first, plan-then-execute agents,
cascade routing with verify-repair quality gate, all in a single Go binary.

See [`merge_technical_spec.md`](../merge_technical_spec.md) for the full v1.1 spec.

## Quick start

```bash
# 1. build the single binary
make build

# 2. (optional) configure API keys
cp .env.example .env
# edit .env with your NVIDIA / Groq / Gemini / Cerebras keys

# 3. run it
./bin/merge-server --addr :8080 --repo .

# 4. open the dashboard
open http://localhost:8080/
```

The server indexes the current directory, starts the cascade router and provider
chain, and exposes a vanilla HTML dashboard + JSON API at `:8080`.

## Endpoints

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | liveness |
| GET | `/api/v1/providers` | chain configuration |
| POST | `/api/v1/router/route` | cascade decision + cost preview |
| POST | `/api/v1/chat` | direct chat w/ failover |
| POST | `/api/v1/context/index` | re-index a path |
| POST | `/api/v1/context/query` | BM25 query, packed to `max_chars` |
| GET | `/api/v1/context/status` | index stats |
| POST | `/api/v1/quality/run` | run gate on a workdir |
| POST | `/api/v1/tasks` | create agent task, streams SSE |
| POST | `/api/v1/tasks/{id}/approve` | approve a pending plan |
| POST | `/api/v1/tasks/{id}/repair` | manual verify-repair trigger |
| POST | `/api/v1/tasks/{id}/pr` | create branch + commit + push (Phase 2) |
| GET | `/api/v1/tasks/{id}/stream` | SSE event stream |
| GET | `/api/v1/metrics` | Prometheus exposition |
| GET | `/api/v1/benchmarks` | latest benchmark run (JSON) |
| GET | `/api/v1/audit/logs` | JSONL audit log |
| GET | `/api/v1/budget` | spend / cap |
| PUT | `/api/v1/budget` | set `cap_usd` per key |

## Architecture

```
┌──────────────────┐  REST/SSE   ┌────────────────────────┐
│  Frontends (TS)  │ ──────────► │  Go gateway (single    │
│  ext · CLI · web │ ◄────────── │  binary: 8 packages)   │
└──────────────────┘             └────────┬───────────────┘
                                          │
              ┌───────────────────────────┼───────────────────────────┐
              ▼                           ▼                           ▼
        ┌───────────┐               ┌───────────┐               ┌───────────┐
        │  Router   │               │  Context  │               │  Quality  │
        │  cascade  │               │  engine   │               │   Gate    │
        └─────┬─────┘               └─────┬─────┘               └─────┬─────┘
              │                           │                           │
              └──────────┬────────────────┴────────────┬──────────────┘
                         ▼                             ▼
                  ┌─────────────┐               ┌─────────────┐
                  │  Providers  │               │ Orchestrator│
                  │  (failover) │               │ (plan+exec) │
                  └─────────────┘               └─────────────┘
```

## Development

```bash
make vet       # static analysis
make test      # unit tests
make fmt       # gofmt
make e2e       # end-to-end benchmark harness
```

## Security

- API keys via `.env` (mode 0600). Never commit `.env`.
- Audit log at `logs/audit.jsonl` (append-only).
- No telemetry; everything is local unless you opt-in via cloud provider keys.

### Hardened subprocess (spec §3.5 personal tier)

When `MERGE_SANDBOX=process` (default), every command the agent or the
quality gate runs is wrapped with `setpriv` + `unshare` when running as
root, providing:

- **Privilege drop** — reuid/regid to `nobody`, supplementary groups cleared
- **No new privileges** — `setpriv --no-new-privs` blocks suid re-elevation
- **Network isolation** — `unshare -n` puts the child in a new network
  namespace; combined with the seccomp filter, the agent cannot make
  outbound connections even if unshare fails
- **Read-only FS** — via `unshare -r` (mount namespace); effective when
  the parent has CAP_SYS_ADMIN. In containers without it, falls back to
  Docker tier.

Additionally, `merge-server` exposes a **seccomp BPF filter**
(`internal/sandbox/seccomp/`) that can be installed in any child process
to deny all network/ptrace/mount syscalls. The filter is wired in for the
`docker` tier (Docker applies it as the default profile). For the `process`
tier it activates when running as root; the `/health` endpoint reports
kernel support.

**Resource limits** (apply to every subprocess in the `process` tier):
- CPU: 30s soft, 60s hard
- Address space: 1 GiB
- File size: 64 MiB
- Open files: 256

### Sandbox tiers

| Tier | When | Mechanism |
|---|---|---|
| `process` (default) | Personal | setpriv + unshare wrapper; rlimits; seccomp if available |
| `docker` | Team | `docker run --rm --network=none --read-only --tmpfs /tmp` with memory/CPU caps |
| Firecracker | Enterprise | Spec §3.5 v1.0; Linux/KVM only; not implemented here |

Switch with `MERGE_SANDBOX=process|docker`. The default for development is
`process`; for any shared/untrusted workload, use `docker`.
