"""
Status V28 — /status
=====================
V28 additions:
  - "cost" block: total spend, cache hit rate, model distribution
  - "event_bus" block: queue depth, active subscribers
  - "tracer" block: span buffer stats
  - GET /status/summary — flat JSON for dashboard polling (no psutil wait)
"""
import asyncio
import hmac
import json
import os
import time

import psutil
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

router = APIRouter()


@router.get("", summary="Full system status — memory layers, hardware, tasks, cost")
async def status(request: Request):
    app     = request.app
    sensory = app.state.sensory
    working = app.state.working
    deep    = app.state.deep

    uptime = round(time.time() - app.state.start_ts) if hasattr(app.state, "start_ts") else 0
    cpu    = psutil.cpu_percent(interval=0.5)
    mem    = psutil.virtual_memory()
    disk   = psutil.disk_usage("/")
    net    = psutil.net_io_counters()

    # ── V28: Cost + cache stats ────────────────────────────
    cost_block: dict = {}
    try:
        from core import response_cache, budget as bmod
        cs = response_cache.stats()
        cost_block = {
            "cache": cs,
            "total_calls":  bmod._global_calls,
            "total_tokens": bmod._global_tokens,
            "active_jobs":  len(bmod._trackers),
            "cost_usd_estimate_today": round(
                bmod._global_tokens / 1000 * bmod.COST_PER_1K_TOKENS, 4
            ),
        }
    except Exception:
        pass

    # ── V28: Event bus + tracer stats ──────────────────────
    bus_stats: dict = {}
    tracer_stats: dict = {}
    try:
        from core import event_bus, tracer
        bus_stats    = event_bus.stats()
        tracer_stats = tracer.stats()
    except Exception:
        pass

    # ── V28: Memory forget stats ───────────────────────────
    forget_stats: dict = {}
    try:
        from memory import forget
        forget_stats = forget.stats()
    except Exception:
        pass

    return {
        "system":           "Prosper v2.8",
        "status":           "OPERATIONAL",
        "uptime_seconds":   uptime,
        "uptime_formatted": _format_uptime(uptime),
        "hardware": {
            "cpu_percent":  cpu,
            "cpu_cores":    psutil.cpu_count(),
            "ram_used_gb":  round(mem.used / 1e9, 2),
            "ram_total_gb": round(mem.total / 1e9, 2),
            "ram_percent":  mem.percent,
            "disk_used_gb": round(disk.used / 1e9, 2),
            "disk_total_gb": round(disk.total / 1e9, 2),
            "disk_percent": disk.percent,
            "net_sent_mb":  round(net.bytes_sent / 1e6, 2),
            "net_recv_mb":  round(net.bytes_recv / 1e6, 2),
        },
        "memory_layers": {
            "layer1_sensory":   sensory.stats(),
            "layer2_working":   working.stats(),
            "layer2.5_semantic": app.state.semantic.stats() if hasattr(app.state.semantic, "stats") else {"note": "stats unavailable"},
            "layer2.7_graph":   app.state.graph.stats() if hasattr(app.state.graph, "stats") else {"note": "stats unavailable"},
            "layer3_deep":      deep.stats(),
            "forget":           forget_stats,
        },
        "active_plan":  _plan_summary(sensory.get_plan()),
        "cost":         cost_block,
        "event_bus":    bus_stats,
        "tracer":       tracer_stats,
        "alerts":       _check_alerts(cpu, mem.percent, disk.percent),
    }


@router.get("/summary", summary="Flat status snapshot for dashboard polling")
async def status_summary(request: Request):
    """Lightweight single-call snapshot — no psutil interval wait."""
    app = request.app
    uptime = round(time.time() - app.state.start_ts) if hasattr(app.state, "start_ts") else 0
    cpu  = psutil.cpu_percent()
    mem  = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    cost_block: dict = {}
    try:
        from core import response_cache, budget as bmod
        cs = response_cache.stats()
        cost_block = {
            "total_calls":  bmod._global_calls,
            "total_tokens": bmod._global_tokens,
            "cache_hit_rate": cs["hit_rate"],
            "active_jobs":  len(bmod._trackers),
        }
    except Exception:
        pass

    return {
        "system": "Prosper v2.8",
        "uptime_seconds": uptime,
        "uptime_formatted": _format_uptime(uptime),
        "hardware": {
            "cpu_percent":  cpu,
            "ram_percent":  mem.percent,
            "disk_percent": disk.percent,
        },
        "cost": cost_block,
        "ts": time.time(),
    }


@router.get("/stream", summary="Live streaming status updates (SSE)")
async def stream_status(request: Request, secret: str = ""):
    """SSE feed. Auth via query param or middleware exemption."""
    import os
    expected = os.getenv("PROSPER_SECRET_KEY", "")
    # Require valid secret - reject if no secret provided or secret doesn't match
    if not expected or not secret or not hmac.compare_digest(secret, expected):
        raise HTTPException(status_code=401, detail="Invalid secret")

    async def event_generator():
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    cpu  = psutil.cpu_percent(interval=0.3)
                    mem  = psutil.virtual_memory()
                    cost_today = 0.0
                    try:
                        from core import budget as bmod
                        cost_today = round(bmod._global_tokens / 1000 * bmod.COST_PER_1K_TOKENS, 4)
                    except Exception:
                        pass
                    data = json.dumps({
                        "cpu_percent":  cpu,
                        "ram_percent":  mem.percent,
                        "cost_today_usd": cost_today,
                        "ts": time.time(),
                    })
                    yield f"data: {data}\n\n"
                except Exception:
                    pass
                await asyncio.sleep(3)
        except asyncio.CancelledError:
            pass

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ── Helpers ─────────────────────────────────────────────────────

def _format_uptime(seconds: int) -> str:
    h, r = divmod(seconds, 3600)
    m, s = divmod(r, 60)
    return f"{h}h {m}m {s}s"


def _plan_summary(plan: dict | None) -> dict | None:
    if not plan:
        return None
    return {
        "title":      plan.get("title", "Untitled"),
        "step_count": len(plan.get("steps", [])),
        "status":     plan.get("status", "unknown"),
    }


def _check_alerts(cpu: float, ram: float, disk: float) -> list[str]:
    alerts = []
    if cpu > 90:
        alerts.append(f"HIGH CPU: {cpu}%")
    if ram > 90:
        alerts.append(f"HIGH RAM: {ram}%")
    if disk > 90:
        alerts.append(f"HIGH DISK: {disk}%")
    return alerts
