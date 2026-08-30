# Thrive ↔ Hermes wiring

Thrive's rule (from the architecture assessment): **Hermes is a
replaceable comms transport, never a peer brain.** The Thrive loop,
approvals, budgets, memory live here; Hermes just carries messages.

Two one-way seams connect them:

```
you ⇄ Hermes (Telegram/Discord/WhatsApp/…)      Thrive control plane
        │  pull: relay_cli.py polls                    │
        └──────────────────────────────────────────────▶ /approvals/queue
            push: THRIVE_NOTIFY_WEBHOOK_URL  ◀─────────┘ (events)
        ▲
        └──── POST /gateway/inbound {"text": "..."} ── commands/goals
```

## Option A — relay script (works today, zero Hermes config)

```bash
cd artifacts/prosper-backend/Thrive
python thrive/relay_cli.py --token <THRIVE_BOOTSTRAP_ADMIN_TOKEN>
```

- Desktop notifications pop for new approvals / finished goals
- Type `research about trucks`, `build me a snake game in the
  sandbox`, `status`, `approve <apr_id>` straight into stdin

To put Hermes in the middle instead of a terminal: run this same
script under a Hermes cron/skill with its stdout/stdin piped to your
chat surface. No Thrive changes needed.

## Option B — webhook push into Hermes

Set on Thrive side (`.env`):

```
THRIVE_NOTIFY_WEBHOOK_URL=https://<your-hermes-endpoint>/thrive-events
```

Payloads: `{"event": "approval_requested"|"goal_completed"|…, …}`.
Point that endpoint at a Hermes webhook/cron handler which forwards to
Telegram etc. Replies back use `POST /gateway/inbound` with header
`X-Gateway-Token: $THRIVE_GATEWAY_TOKEN`.

## What must NEVER happen

- Do not run goal loops inside Hermes or mirror state there.
- Do not give Hermes direct DB access; only the two HTTP seams above.
- Hermes schema/endpoint changes don't touch Thrive's kernel — that's
  the point of keeping it an adapter.
