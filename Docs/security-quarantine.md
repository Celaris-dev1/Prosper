# Security Quarantine & the `no_hardcoded_secrets` Self-Flag

A build-diagnosis reference for the Prosper conductor. First seen and documented 2026-08-10.

## Symptom

A build stalls part-way through. Units sit **`awaiting_review`** and never auto-approve. Downstream units that depend on them stay `pending`, so the whole remaining graph hangs.

Example (project `01a5bd1c` / mmo_v10): `auth_server` and `combat` parked at 50%; all 7 remaining units were dependencies of those two.

## What's actually happening: quarantine, not a normal park

When a unit's build notes contain `SECURITY_FAILS:...`, the queue **quarantines** the unit instead of sending it to the normal gate. This is a **hard park** — `unit.security_fail` then `unit.quarantined` are emitted, the unit is set to `AWAITING_REVIEW`, and the gate's soft auto-approve path never runs.

Logic: `conductor/queue.py:262-274`
```python
if "SECURITY_FAILS:" in notes:
    failed_checks = ...
    hard = ["no_hardcoded_secrets", "no_raw_sql_interpolation"]
    is_hard = any(h in ",".join(failed_checks) for h in hard)
    if is_hard or strict:      # → quarantine
        ...
        emit("unit.quarantined", ...)
```

## Root cause: the flag is the model's self-report

This is the important part. **No deterministic source scan produces these flags.** `builder.py:921` derives `failed_checks` from the **LLM's own `security_checklist`** in its JSON header:

```python
sec = parsed.get("security_checklist") or {}
failed_checks = [k for k, v in sec.items() if k != "notes" and v is False]
```

So the same model that writes the code also reports `no_hardcoded_secrets: false`, and the pipeline treats that as a hard security failure.

## The false positive to watch for

The flagged values are typically **safe dev fallbacks**, not shipped credentials:

```python
# auth_server/config.py:4
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'dev-secret-change-me')
# combat_service.py:18
expected_key = os.getenv("COMBAT_API_KEY", "dev-key")
```

`os.getenv(..., "<fallback>")` is a legitimate, conventional pattern. The heuristic can't distinguish it from a real hardcoded secret.

**Consistency warning:** gold build `5ef524cd` shipped the identical `os.getenv("SECRET_KEY","change-me-in-prod")` pattern the **same day with zero security flags** — the self-flag is not stable run-to-run.

## How to diagnose a parked unit

From the backend dir:

```bash
cd artifacts/prosper-backend
# confirm the unit is quarantined vs softly parked
./venv/bin/python - <<'PYEOF'
import sqlite3
con = sqlite3.connect("data/conductor/conductor/state.db")
for row in con.execute(
  "SELECT unit_id, kind, payload, created_at FROM events "
  "WHERE project_id=? AND unit_id=? AND kind IN "
  "('unit.security_fail','unit.quarantined')", ("<pid>","<uid>")):
    print(row)
PYEOF
```

What to look for:
- `SECURITY_FAILS:no_hardcoded_secrets` → self-flag, likely false positive (check the config files).
- `L1_FAIL:reference_integrity` → a **separate, real** cross-file import issue; don't conflate with the security flag.
- `L2_PASS` vs `L2 <fail>` → whether the sandboxed tests actually failed.

## Options to resolve

1. **Operator approve** the dev-placeholder cleanups (legit decision — the code is clean).
2. **Rebuild** the unit without a falsy `security_checklist` self-flag.
3. **Change the heuristic** so dev-only fallback defaults are a *soft* warning (SECURITY_SOFT_WARN) instead of a hard block — or treat the model's empty/placeholder checklist as advisory.

## Critical path reference

- Parking logic: `conductor/queue.py:262-274`
- Self-report parsing: `conductor/builder.py:916-923, 1019-1023`
- Gate soft/hard tiers: `conductor/gate.py:87,139`
- API secret (all requests): header `X-Prosper-Secret: prospernwo`
- Live workspace DB: `data/conductor/conductor/state.db` (backend-relative)

Related: [[prosper-day-2026-08-10]], [[prosper-backend-layout]]
