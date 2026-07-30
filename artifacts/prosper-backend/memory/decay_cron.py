"""
Memory Decay Cron — Prosper 3.25
==================================
Weekly job that identifies and optionally removes dormant (zero-access)
crystals older than PROSPER_DORMANT_DAYS (default 90 days).

Usage:
  # Standalone dry-run
  python -m memory.decay_cron --dry-run

  # One-shot purge
  python -m memory.decay_cron --purge

  # Start weekly background scheduler (call from startup)
  from memory.decay_cron import start_decay_scheduler
  start_decay_scheduler()

Environment vars:
  PROSPER_DORMANT_DAYS     — dormancy threshold in days (default 90)
  PROSPER_DECAY_AUTO_PURGE — if "true", auto-remove dormant crystals (default false)
  PROSPER_DECAY_CRON_HOURS — interval between runs in hours (default 168 = weekly)
"""
from __future__ import annotations

import asyncio
import os
import sys
from datetime import datetime, timezone

DORMANT_DAYS     = int(os.getenv("PROSPER_DORMANT_DAYS",     "90"))
AUTO_PURGE       = os.getenv("PROSPER_DECAY_AUTO_PURGE",     "false").lower() == "true"
CRON_INTERVAL_H  = float(os.getenv("PROSPER_DECAY_CRON_HOURS", "168"))  # weekly


def _log(msg: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"[decay_cron {ts}] {msg}", flush=True)


async def run_decay_pass(
    dry_run: bool = not AUTO_PURGE,
    dormant_days: int = DORMANT_DAYS,
) -> dict:
    """
    Single decay pass:
      1. Queries get_dormant_crystals(dormant_days) from the vector store
      2. Optionally removes each dormant crystal and its graph triplets
      3. Returns a summary dict

    Returns:
        {
            "dormant_found": <count>,
            "removed":       <count>,
            "dry_run":       <bool>,
            "crystals":      [{"crystal_id":..., "age_days":...}, ...]
        }
    """
    from memory.vector_store import LocalVectorStore as SemanticMemory
    from memory.graph_store import LocalGraphStore as GraphMemory

    vector_store = SemanticMemory()
    graph_store  = GraphMemory()

    dormant = vector_store.get_dormant_crystals(days=dormant_days)
    _log(f"Found {len(dormant)} dormant crystals (age > {dormant_days} days, zero accesses).")

    removed = 0
    for entry in dormant:
        cid = entry["crystal_id"]
        _log(
            f"  {'[DRY-RUN] Would remove' if dry_run else 'Removing'} "
            f"crystal {cid!r} (age={entry['age_days']}d, "
            f"namespace={entry.get('namespace') or 'global'})"
        )
        if not dry_run:
            try:
                n_vec   = await vector_store.remove_crystal(cid)
                n_graph = await graph_store.remove_by_crystal(cid)
                removed += 1
                _log(f"    Removed {n_vec} vector chunks, {n_graph} graph edges for {cid!r}.")
            except Exception as e:
                _log(f"    ERROR removing {cid!r}: {e}")

    if not dry_run and dormant:
        await vector_store.flush()
        await graph_store.flush()
        _log(f"Flushed memory stores after removing {removed} crystals.")

    summary = {
        "dormant_found": len(dormant),
        "removed":       removed,
        "dry_run":       dry_run,
        "crystals":      dormant,
        "timestamp":     datetime.now(timezone.utc).isoformat(),
    }

    _log(
        f"Decay pass complete. dormant_found={len(dormant)}, "
        f"removed={removed}, dry_run={dry_run}."
    )
    return summary


async def _scheduler_loop() -> None:
    interval_s = CRON_INTERVAL_H * 3600
    _log(
        f"Decay scheduler started. interval={CRON_INTERVAL_H}h, "
        f"dormant_threshold={DORMANT_DAYS}d, auto_purge={AUTO_PURGE}."
    )
    while True:
        try:
            await run_decay_pass(dry_run=not AUTO_PURGE)
        except Exception as e:
            _log(f"ERROR in decay pass: {e}")
        _log(f"Next decay pass in {CRON_INTERVAL_H:.0f}h.")
        await asyncio.sleep(interval_s)


def start_decay_scheduler() -> asyncio.Task:
    """
    Start the decay scheduler as an asyncio background task.
    Call from app startup after the event loop is running.
    Returns the task so it can be cancelled on shutdown.
    """
    return asyncio.create_task(_scheduler_loop())


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Prosper Memory Decay Cron")
    parser.add_argument("--dry-run", action="store_true",
                        help="Report dormant crystals without removing them (default)")
    parser.add_argument("--purge",   action="store_true",
                        help="Actually remove dormant crystals")
    parser.add_argument("--days",    type=int, default=DORMANT_DAYS,
                        help=f"Dormancy threshold in days (default {DORMANT_DAYS})")
    args = parser.parse_args()

    dry_run = not args.purge

    async def _main():
        summary = await run_decay_pass(dry_run=dry_run, dormant_days=args.days)
        print(f"\nSummary: {summary['dormant_found']} dormant, "
              f"{summary['removed']} removed, dry_run={summary['dry_run']}")

    asyncio.run(_main())
