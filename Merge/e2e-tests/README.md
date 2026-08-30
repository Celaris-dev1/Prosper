# E2E tests + benchmark harness

Spec §4 / §10: benchmarks must be published from Phase 1.

## Run

```bash
make build
make e2e
```

This boots `bin/merge-server` on `$MERGE_TEST_PORT` (default 18080), runs 8
scenarios (health, providers, context index, cascade routing × 3, quality gate
× 2), captures Prometheus metrics, and writes:

- `logs/benchmarks/<UTC-timestamp>.json` — per-run report
- `logs/benchmarks/latest.json` — symlink-equivalent, served by `/api/v1/benchmarks`

## Scenarios

| # | name | what it asserts |
|---|---|---|
| 1 | health | `/health` returns ok |
| 2 | providers | at least one provider loaded from registry |
| 3 | context_index | indexer produced >0 chunks |
| 4 | route_local | small task → local tier |
| 5 | route_high_context | large context lowers confidence |
| 6 | budget_forces_local | low budget forces local (and `forced: true`) |
| 7 | quality_gate | gate on a clean Go file returns a valid action |
| 8 | secret_scan_blocks | gate rejects a file containing an AWS key pattern |

## Publishing

The dashboard reads `/api/v1/benchmarks` which returns `logs/benchmarks/latest.json`.
Point CI at `make e2e` and publish `logs/benchmarks/latest.json` as a build artifact.
