"""
Dashboard — Phase 8: Developer Ergonomics
==========================================
GET /dashboard — Unified runtime dashboard (HTML, vanilla JS + SSE)
GET /dashboard/summary — Flat JSON snapshot for the dashboard
"""
from __future__ import annotations
import time
from typing import Any

import psutil
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

router = APIRouter()

_DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Prosper V28 — Runtime Dashboard</title>
<style>
:root{--bg:#0d1117;--card:#161b22;--border:#30363d;--accent:#58a6ff;--green:#3fb950;
      --yellow:#d29922;--red:#f85149;--text:#c9d1d9;--dim:#8b949e}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--text);font-family:"SF Mono",Consolas,monospace;font-size:13px;padding:16px}
h1{color:var(--accent);font-size:18px;margin-bottom:16px}
h2{color:var(--text);font-size:14px;margin-bottom:10px;padding-bottom:4px;border-bottom:1px solid var(--border)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px;margin-bottom:16px}
.card{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:14px}
.row{display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid var(--border)}
.row:last-child{border-bottom:none}
.val{color:var(--accent)}
.ok{color:var(--green)}.warn{color:var(--yellow)}.err{color:var(--red)}
.bar-outer{background:#21262d;border-radius:4px;height:8px;overflow:hidden;margin-top:4px}
.bar-inner{height:100%;border-radius:4px;transition:width .5s}
.evt-list{max-height:240px;overflow-y:auto;font-size:11px}
.evt{padding:3px 0;border-bottom:1px solid var(--border);word-break:break-all}
.badge{display:inline-block;padding:1px 6px;border-radius:4px;font-size:10px;background:var(--border)}
#status-dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--green);margin-right:6px}
</style>
</head>
<body>
<h1><span id="status-dot"></span>Prosper V28 — Runtime Dashboard</h1>
<div id="last-update" style="color:var(--dim);margin-bottom:12px;font-size:11px">Loading...</div>

<div class="grid" id="panels">
  <div class="card" id="system-panel"><h2>System</h2><div id="system-body">—</div></div>
  <div class="card" id="cost-panel"><h2>Budget &amp; Cost</h2><div id="cost-body">—</div></div>
  <div class="card" id="memory-panel"><h2>Memory Layers</h2><div id="memory-body">—</div></div>
  <div class="card" id="tasks-panel"><h2>Active Tasks</h2><div id="tasks-body">—</div></div>
  <div class="card" id="tracer-panel"><h2>Observability</h2><div id="tracer-body">—</div></div>
</div>

<div class="card" style="margin-bottom:12px">
  <h2>Live Events</h2>
  <div class="evt-list" id="events">Connecting to event stream...</div>
</div>

<script>
const $ = id => document.getElementById(id);
const fmt = v => v == null ? '—' : v;
const pct = v => {
  const c = v > 85 ? 'err' : v > 65 ? 'warn' : 'ok';
  return `<div class="bar-outer"><div class="bar-inner" style="width:${v}%;background:var(--${c})"></div></div>`;
};
const row = (k,v,cls='') => `<div class="row"><span>${k}</span><span class="val ${cls}">${fmt(v)}</span></div>`;

async function refresh() {
  try {
    const r = await fetch('/dashboard/summary', {headers: {'X-Prosper-Secret': ''}});
    if (!r.ok) return;
    const d = await r.json();
    $('last-update').textContent = 'Last updated: ' + new Date().toLocaleTimeString();

    // System
    const hw = d.hardware || {};
    $('system-body').innerHTML =
      row('Uptime', d.uptime_formatted) +
      row('CPU', hw.cpu_percent + '%') + pct(hw.cpu_percent||0) +
      row('RAM', `${hw.ram_used_gb}/${hw.ram_total_gb} GB`) + pct(hw.ram_percent||0) +
      row('Disk', `${hw.disk_used_gb}/${hw.disk_total_gb} GB`) + pct(hw.disk_percent||0);

    // Cost
    const cost = d.cost || {};
    $('cost-body').innerHTML =
      row('Calls today', cost.total_calls) +
      row('Tokens today', cost.total_tokens) +
      row('Est. cost today', cost.cost_usd_estimate ? '$'+cost.cost_usd_estimate : '—') +
      row('Cache hit rate', cost.cache_hit_rate ? (cost.cache_hit_rate*100).toFixed(1)+'%' : '—') +
      row('Active jobs', cost.active_jobs);

    // Memory
    const ml = d.memory_layers || {};
    const l1 = ml.layer1_sensory || {};
    const l2 = ml.layer2_working || {};
    const l3 = ml.layer3_deep || {};
    const fm = d.forget_stats || {};
    $('memory-body').innerHTML =
      row('L1 messages', l1.message_count) +
      row('L2 keys', l2.crystal_hooks) +
      row('L3 crystals (live)', fm.live) +
      row('Archived crystals', fm.archived) +
      row('Contradictions', d.contradictions_pending);

    // Tasks
    const tasks = d.active_tasks || [];
    if (!tasks.length) {
      $('tasks-body').innerHTML = '<div style="color:var(--dim);padding:8px 0">No active tasks</div>';
    } else {
      $('tasks-body').innerHTML = tasks.map(t =>
        `<div class="row"><span>${t.goal_short}</span><span class="badge">${t.status}</span></div>`
      ).join('');
    }

    // Tracer
    const tr = d.tracer || {};
    const eb = d.event_bus || {};
    $('tracer-body').innerHTML =
      row('Spans in buffer', tr.total_in_buffer) +
      row('Running spans', tr.running_spans) +
      row('Event history', eb.history_size) +
      row('Subscribers', eb.active_subscribers);

  } catch(e) { console.error(e); }
}

// SSE events feed
const es = new EventSource('/telemetry/events');
const evtList = $('events');
evtList.innerHTML = '';
es.onmessage = e => {
  try {
    const d = JSON.parse(e.data);
    if (d.kind === 'ping') return;
    const div = document.createElement('div');
    div.className = 'evt';
    div.textContent = `[${new Date(d.ts*1000).toLocaleTimeString()}] ${d.kind} — ${JSON.stringify(d.payload||{}).slice(0,120)}`;
    evtList.prepend(div);
    if (evtList.children.length > 50) evtList.lastChild.remove();
  } catch(e) {}
};
es.onerror = () => { evtList.innerHTML = '<div class="evt err">Event stream disconnected</div>'; };

refresh();
setInterval(refresh, 5000);
</script>
</body>
</html>"""


@router.get("", response_class=HTMLResponse, summary="Unified runtime dashboard")
async def dashboard():
    return HTMLResponse(_DASHBOARD_HTML)


@router.get("/summary", summary="Flat JSON snapshot for dashboard polling")
async def dashboard_summary(request: Request):
    app = request.app
    uptime = round(time.time() - app.state.start_ts) if hasattr(app.state, "start_ts") else 0

    def _fmt_uptime(s: int) -> str:
        h, rem = divmod(s, 3600); m, sec = divmod(rem, 60)
        return f"{h}h {m}m {sec}s"

    cpu  = psutil.cpu_percent(interval=0.1)
    mem  = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    # Memory layer stats
    ml: dict[str, Any] = {}
    for attr in ("sensory", "working", "deep"):
        try:
            ml[f"layer{'1' if attr=='sensory' else '2' if attr=='working' else '3'}_{attr}"] = getattr(app.state, attr).stats()
        except Exception:
            pass

    # Active tasks
    active_tasks = []
    try:
        tasks = await app.state.autonomous_runner.list_tasks()
        active_tasks = [
            {"goal_short": t["goal"], "status": t["status"]}
            for t in tasks if t["status"] in ("running", "planning")
        ]
    except Exception:
        pass

    # Cost / cache stats
    cost: dict = {}
    try:
        from core import response_cache, budget as bmod
        cache_stats = response_cache.stats()
        cost = {
            "cache_hit_rate": cache_stats["hit_rate"],
            "total_calls":    bmod._global_calls if hasattr(bmod, "_global_calls") else None,
        }
    except Exception:
        pass

    # Forget / contradiction stats
    forget_stats: dict = {}
    contradictions_pending = 0
    try:
        from memory import forget
        forget_stats = forget.stats()
    except Exception:
        pass
    try:
        from memory import contradiction_resolver
        contradictions_pending = len(contradiction_resolver.list_unresolved())
    except Exception:
        pass

    # Tracer + event bus
    tracer_stats: dict = {}
    bus_stats: dict = {}
    try:
        from core import tracer, event_bus
        tracer_stats = tracer.stats()
        bus_stats = event_bus.stats()
    except Exception:
        pass

    return {
        "uptime_seconds":       uptime,
        "uptime_formatted":     _fmt_uptime(uptime),
        "hardware": {
            "cpu_percent":  cpu,
            "ram_used_gb":  round(mem.used / 1e9, 2),
            "ram_total_gb": round(mem.total / 1e9, 2),
            "ram_percent":  mem.percent,
            "disk_used_gb": round(disk.used / 1e9, 2),
            "disk_total_gb": round(disk.total / 1e9, 2),
            "disk_percent": disk.percent,
        },
        "memory_layers":           ml,
        "active_tasks":            active_tasks,
        "cost":                    cost,
        "forget_stats":            forget_stats,
        "contradictions_pending":  contradictions_pending,
        "tracer":                  tracer_stats,
        "event_bus":               bus_stats,
        "ts":                      time.time(),
    }
