"""
routes/builder_ui.py — Game Builder HTML UI + SSE Progress Stream
==================================================================
  GET  /builder            — drag-drop HTML game builder form
  POST /builder/start      — start a build, return job_id
  GET  /builder/stream/{id} — SSE stream of live build events
  GET  /builder/preview/{id} — iframe of the built game

No external JS frameworks. Pure HTML + Fetch + EventSource.
"""
from __future__ import annotations
import asyncio, json, os
from typing import AsyncGenerator
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, StreamingResponse

router = APIRouter()

_BUILDER_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Prosper Game Builder</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',system-ui,sans-serif;background:#0f0f13;color:#e2e8f0;min-height:100vh;display:flex;align-items:center;justify-content:center}
.card{background:#1a1a24;border:1px solid #2d2d40;border-radius:16px;padding:40px;width:100%;max-width:560px;box-shadow:0 20px 60px #00000088}
h1{font-size:1.6rem;font-weight:700;margin-bottom:6px;background:linear-gradient(90deg,#7c3aed,#3b82f6);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
p.sub{color:#94a3b8;font-size:.9rem;margin-bottom:28px}
label{display:block;font-size:.82rem;font-weight:600;color:#94a3b8;margin-bottom:6px;margin-top:18px;text-transform:uppercase;letter-spacing:.05em}
select,textarea,input[type=text]{width:100%;background:#0f0f18;border:1px solid #2d2d40;border-radius:8px;color:#e2e8f0;padding:10px 14px;font-size:.95rem;outline:none;transition:border .15s}
select:focus,textarea:focus,input:focus{border-color:#7c3aed}
textarea{resize:vertical;min-height:100px;font-family:inherit}
.radio-group{display:flex;flex-wrap:wrap;gap:8px;margin-top:4px}
.radio-group label{margin:0;cursor:pointer;background:#0f0f18;border:1px solid #2d2d40;border-radius:6px;padding:6px 14px;font-size:.85rem;font-weight:500;color:#94a3b8;text-transform:none;letter-spacing:0;transition:all .15s}
.radio-group input{display:none}
.radio-group input:checked+span{color:#fff}
.radio-group label:has(input:checked){border-color:#7c3aed;background:#1e1240;color:#fff}
button{width:100%;margin-top:28px;padding:14px;background:linear-gradient(90deg,#7c3aed,#3b82f6);color:#fff;border:none;border-radius:10px;font-size:1rem;font-weight:700;cursor:pointer;letter-spacing:.03em;transition:opacity .15s}
button:hover{opacity:.88}
button:disabled{opacity:.4;cursor:not-allowed}
#log{margin-top:24px;background:#0a0a10;border:1px solid #1d1d2e;border-radius:10px;padding:16px;height:200px;overflow-y:auto;display:none;font-family:'Courier New',monospace;font-size:.8rem;line-height:1.6}
.ev{padding:2px 0}.ev.info{color:#60a5fa}.ev.success{color:#34d399}.ev.error{color:#f87171}.ev.warn{color:#fbbf24}
#result{margin-top:18px;display:none}
#result iframe{width:100%;height:420px;border:1px solid #2d2d40;border-radius:10px;background:#000}
</style>
</head>
<body>
<div class="card">
  <h1>Prosper Game Builder</h1>
  <p class="sub">Describe your game — Prosper builds, tests, and fixes it automatically.</p>
  <form id="form">
    <label>Genre</label>
    <select name="genre">
      <option value="platformer">Platformer</option>
      <option value="shooter">Shooter / FPS</option>
      <option value="rpg">RPG</option>
      <option value="puzzle">Puzzle</option>
      <option value="survival">Survival</option>
      <option value="tower_defense">Tower Defense</option>
      <option value="racing">Racing</option>
      <option value="horror">Horror</option>
      <option value="card">Card / Deck Builder</option>
      <option value="battle_royale">Battle Royale</option>
    </select>

    <label>Platform</label>
    <div class="radio-group">
      <label><input type="radio" name="platform" value="godot" checked><span>Godot 4</span></label>
      <label><input type="radio" name="platform" value="phaser"><span>Phaser 3</span></label>
      <label><input type="radio" name="platform" value="roblox"><span>Roblox</span></label>
      <label><input type="radio" name="platform" value="pygame"><span>Pygame</span></label>
    </div>

    <label>Game Description</label>
    <textarea name="description" placeholder="A side-scrolling platformer where a robot collects energy cells while avoiding enemy drones..."></textarea>

    <label>Title (optional)</label>
    <input type="text" name="title" placeholder="My Awesome Game">

    <button type="submit" id="btn">⚡ Build Game</button>
  </form>

  <div id="log"></div>
  <div id="result">
    <label style="margin-top:0">Game Preview</label>
    <iframe id="preview" allow="autoplay"></iframe>
  </div>
</div>
<script>
const form=document.getElementById('form'),btn=document.getElementById('btn'),
      logEl=document.getElementById('log'),resultEl=document.getElementById('result'),
      previewEl=document.getElementById('preview');

function addLog(msg,cls='info'){
  const d=document.createElement('div');
  d.className='ev '+(cls||'info');
  d.textContent=new Date().toLocaleTimeString()+' › '+msg;
  logEl.appendChild(d);logEl.scrollTop=logEl.scrollHeight;
}

form.addEventListener('submit',async e=>{
  e.preventDefault();
  btn.disabled=true;btn.textContent='Building…';
  logEl.style.display='block';logEl.innerHTML='';resultEl.style.display='none';
  const fd=new FormData(form);
  const body={
    genre:fd.get('genre'), platform:fd.get('platform'),
    description:fd.get('description'), title:fd.get('title')||fd.get('genre')+' game',
  };
  addLog('Starting build…','info');
  try{
    const r=await fetch('/builder/start',{method:'POST',
      headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    const {job_id,error}=await r.json();
    if(error){addLog('Error: '+error,'error');btn.disabled=false;btn.textContent='⚡ Build Game';return;}
    addLog('Job started: '+job_id,'success');
    const es=new EventSource('/builder/stream/'+job_id);
    es.onmessage=ev=>{
      try{const d=JSON.parse(ev.data);
        const cls=d.type==='error'?'error':d.type==='success'?'success':
                  d.type==='warning'?'warn':'info';
        addLog(d.message||JSON.stringify(d),cls);
        if(d.type==='complete'&&d.preview_url){
          es.close();previewEl.src=d.preview_url;
          resultEl.style.display='block';btn.disabled=false;btn.textContent='⚡ Build Game';
        }
        if(d.type==='failed'){es.close();btn.disabled=false;btn.textContent='⚡ Build Game';}
      }catch{}
    };
    es.onerror=()=>{addLog('Stream disconnected','warn');es.close();btn.disabled=false;btn.textContent='⚡ Build Game';};
  }catch(err){addLog('Request failed: '+err,'error');btn.disabled=false;btn.textContent='⚡ Build Game';}
});
</script>
</body>
</html>"""


@router.get("", response_class=HTMLResponse, summary="Game Builder HTML UI")
async def builder_ui():
    return HTMLResponse(_BUILDER_HTML)


from pydantic import BaseModel

class BuildRequest(BaseModel):
    genre: str = "platformer"
    platform: str = "godot"
    description: str = ""
    title: str = ""
    multiplayer: bool = False
    max_patch_rounds: int = 5


@router.post("/start", summary="Start a game build, return job_id")
async def start_build(req: BuildRequest, request: Request):
    import httpx, asyncio
    body = {
        "genre": req.genre, "platform": req.platform,
        "description": req.description, "title": req.title or f"{req.genre} game",
        "multiplayer": req.multiplayer,
    }
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.post("http://localhost:8000/game/build", json=body)
        data = r.json()
        return {"job_id": data.get("job_id", ""), "status": data.get("status", "queued")}
    except Exception as e:
        return {"error": str(e)}


async def _sse_game_events(job_id: str) -> AsyncGenerator[str, None]:
    """Poll the game build job and emit SSE events."""
    import httpx, asyncio
    for _ in range(300):  # max ~5 min
        await asyncio.sleep(2)
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.get(f"http://localhost:8000/game/status/{job_id}")
            data = r.json()
            status = data.get("status", "")
            msg    = data.get("message", "") or data.get("current_step", status)
            ev_type = ("complete" if status in ("done","complete","success") else
                       "failed"   if status in ("failed","error") else "info")
            payload = {"type": ev_type, "message": msg, "status": status,
                       "job_id": job_id}
            if ev_type == "complete":
                payload["preview_url"] = f"/game/preview/{job_id}"
            yield f"data: {json.dumps(payload)}\n\n"
            if ev_type in ("complete", "failed"): return
        except Exception as e:
            yield f"data: {json.dumps({'type':'warning','message':f'Polling error: {e}'})}\n\n"
    yield f"data: {json.dumps({'type':'failed','message':'Build timed out after 10 minutes'})}\n\n"


@router.get("/stream/{job_id}", summary="SSE stream of live build progress")
async def build_stream(job_id: str):
    return StreamingResponse(
        _sse_game_events(job_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/preview/{job_id}", response_class=HTMLResponse,
            summary="Iframe wrapper for built game")
async def game_preview(job_id: str):
    html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>Game Preview</title>
<style>*{{margin:0;padding:0}}body{{background:#000;display:flex;align-items:center;justify-content:center;height:100vh}}
iframe{{width:960px;height:640px;border:none}}</style></head>
<body><iframe src="/game/play/{job_id}" allow="autoplay;fullscreen"></iframe></body></html>"""
    return HTMLResponse(html)
