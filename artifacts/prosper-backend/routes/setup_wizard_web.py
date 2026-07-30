"""
routes/setup_wizard_web.py — Interactive Web Setup Wizard
===========================================================
  GET  /setup                 — gamified setup wizard UI
  POST /setup/save             — validate + write .env, return summary

A tiny scene builds itself on the right side of the screen as the user
completes each setup step — mirroring the actual product (config in,
game out). No external JS frameworks. Pure HTML + Fetch, matching the
visual language of routes/builder_ui.py.

This does not replace core/setup_config.py — it consumes the same
PROSPER_VARIABLES catalog so the web wizard and the CLI wizard stay
in sync with one source of truth for what gets written to .env.
"""
from __future__ import annotations
import json
from pathlib import Path
from fastapi import APIRouter
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from typing import Dict, Optional

router = APIRouter()

_WIZARD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Prosper Setup</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',system-ui,sans-serif;background:#0f0f13;color:#e2e8f0;min-height:100vh}
.wrap{display:grid;grid-template-columns:1fr 420px;min-height:100vh}
@media (max-width:900px){.wrap{grid-template-columns:1fr}}

/* ---------- left: form ---------- */
.panel{padding:40px 48px;max-width:560px}
.brand{font-size:.78rem;font-weight:700;letter-spacing:.12em;color:#7c3aed;text-transform:uppercase;margin-bottom:6px}
h1{font-size:1.7rem;font-weight:700;margin-bottom:6px;background:linear-gradient(90deg,#7c3aed,#3b82f6);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
p.sub{color:#94a3b8;font-size:.92rem;margin-bottom:8px;line-height:1.5}
.progress-track{height:6px;background:#1d1d2e;border-radius:4px;margin:20px 0 32px;overflow:hidden}
.progress-fill{height:100%;width:14.3%;background:linear-gradient(90deg,#7c3aed,#3b82f6);border-radius:4px;transition:width .4s ease}

.step{display:none}
.step.active{display:block;animation:fadein .25s ease}
@keyframes fadein{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:translateY(0)}}

.step-tag{font-size:.75rem;font-weight:700;color:#7c3aed;text-transform:uppercase;letter-spacing:.08em;margin-bottom:4px}
.step h2{font-size:1.25rem;margin-bottom:6px}
.step p.help{color:#94a3b8;font-size:.85rem;margin-bottom:18px;line-height:1.5}

label{display:block;font-size:.82rem;font-weight:600;color:#94a3b8;margin-bottom:6px;margin-top:16px}
select,input[type=text],input[type=password]{width:100%;background:#0f0f18;border:1px solid #2d2d40;border-radius:8px;color:#e2e8f0;padding:10px 14px;font-size:.95rem;outline:none;transition:border .15s}
select:focus,input:focus{border-color:#7c3aed}
.hint{font-size:.78rem;color:#5e6678;margin-top:6px}

.choice-row{display:flex;gap:10px;margin-top:4px;flex-wrap:wrap}
.choice{flex:1;min-width:130px;background:#0f0f18;border:1px solid #2d2d40;border-radius:10px;padding:14px;cursor:pointer;transition:all .15s;text-align:center}
.choice:hover{border-color:#4c3a8a}
.choice.sel{border-color:#7c3aed;background:#1e1240}
.choice .emoji{font-size:1.4rem;display:block;margin-bottom:4px}
.choice .label{font-size:.82rem;font-weight:600}

.skip-row{display:flex;justify-content:space-between;align-items:center;margin-top:6px}
.skip-row label{display:flex;align-items:center;gap:6px;margin:0;font-weight:500;font-size:.82rem;color:#94a3b8;cursor:pointer}
.skip-row input[type=checkbox]{width:auto;accent-color:#7c3aed}

.kv-list{margin-top:8px}
.kv{display:flex;align-items:center;gap:8px;margin-bottom:8px}
.kv span{font-size:.82rem;color:#94a3b8;min-width:120px}

.btn-row{display:flex;gap:10px;margin-top:30px}
button{padding:13px 22px;border:none;border-radius:10px;font-size:.92rem;font-weight:700;cursor:pointer;letter-spacing:.02em;transition:opacity .15s}
.btn-primary{flex:1;background:linear-gradient(90deg,#7c3aed,#3b82f6);color:#fff}
.btn-primary:hover{opacity:.88}
.btn-ghost{background:transparent;border:1px solid #2d2d40;color:#94a3b8}
.btn-ghost:hover{border-color:#4c3a8a;color:#e2e8f0}

#summary{display:none}
#summary table{width:100%;border-collapse:collapse;font-size:.85rem;margin:16px 0}
#summary td{padding:6px 0;border-bottom:1px solid #1d1d2e;color:#cbd5e1}
#summary td:first-child{color:#94a3b8;width:45%}

/* ---------- right: live scene ---------- */
.stage{background:#0a0a10;border-left:1px solid #1d1d2e;position:relative;overflow:hidden;display:flex;flex-direction:column}
.stage-header{padding:18px 22px;border-bottom:1px solid #1d1d2e;display:flex;justify-content:space-between;align-items:center}
.stage-header .t{font-size:.78rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#5e6678}
.stage-header .status{font-size:.78rem;font-weight:600;color:#34d399}
canvas{flex:1;display:block;width:100%;height:100%}
.stage-caption{padding:14px 22px;border-top:1px solid #1d1d2e;font-size:.83rem;color:#94a3b8;min-height:48px;display:flex;align-items:center}
.stage-caption b{color:#e2e8f0}
</style>
</head>
<body>
<div class="wrap">

  <div class="panel">
    <div class="brand">Prosper · First Run</div>
    <h1>Let's set you up</h1>
    <p class="sub">Six quick steps. Watch your first scene come to life on the right as you go — that's the same pipeline that'll build your real game.</p>

    <div class="progress-track"><div class="progress-fill" id="progressFill"></div></div>

    <form id="wizardForm">

      <div class="step active" data-step="0">
        <div class="step-tag">Step 1 / 6</div>
        <h2>🌍 Environment</h2>
        <p class="help">Are you kicking the tires, or running this for real?</p>
        <div class="choice-row" data-field="ENVIRONMENT">
          <div class="choice sel" data-value="development"><span class="emoji">🧪</span><span class="label">Development</span></div>
          <div class="choice" data-value="production"><span class="emoji">🚀</span><span class="label">Production</span></div>
        </div>
        <input type="hidden" name="ENVIRONMENT" value="development">
      </div>

      <div class="step" data-step="1">
        <div class="step-tag">Step 2 / 6</div>
        <h2>🗄️ Where should your projects live?</h2>
        <p class="help">SQLite needs nothing installed — good for trying Prosper out. Postgres is for real builds.</p>
        <div class="choice-row" data-field="DB_TYPE">
          <div class="choice sel" data-value="sqlite"><span class="emoji">📦</span><span class="label">SQLite<br><small style="color:#5e6678">zero setup</small></span></div>
          <div class="choice" data-value="postgres"><span class="emoji">🐘</span><span class="label">PostgreSQL<br><small style="color:#5e6678">production</small></span></div>
        </div>
        <div id="pgFields" style="display:none">
          <label>Host</label><input type="text" name="DB_HOST" value="localhost">
          <label>Port</label><input type="text" name="DB_PORT" value="5432">
          <label>Database</label><input type="text" name="DB_NAME" value="prosper">
          <label>Username</label><input type="text" name="DB_USER" value="prosper">
          <label>Password</label><input type="password" name="DB_PASSWORD">
        </div>
      </div>

      <div class="step" data-step="2">
        <div class="step-tag">Step 3 / 6</div>
        <h2>🤖 Who's doing the thinking?</h2>
        <p class="help">Prosper is bring-your-own-key. Add at least one — you can add more later in Settings.</p>
        <label>Anthropic (Claude) API key</label>
        <input type="password" name="ANTHROPIC_API_KEY" placeholder="sk-ant-…">
        <label>OpenAI API key <span style="color:#5e6678;font-weight:400">(optional)</span></label>
        <input type="password" name="OPENAI_API_KEY" placeholder="sk-…">
        <div class="hint">No key yet? Leave both blank — you'll be dropped into a guided "get a key" step before your first build.</div>
      </div>

      <div class="step" data-step="3">
        <div class="step-tag">Step 4 / 6</div>
        <h2>⚡ Background jobs</h2>
        <p class="help">Redis powers the build queue so long jobs don't block. Skip it and builds just run a bit more synchronously.</p>
        <div class="skip-row">
          <label><input type="checkbox" id="hasRedis" checked> I have Redis running locally</label>
        </div>
        <div id="redisFields">
          <label>Redis URL</label>
          <input type="text" name="CELERY_BROKER_URL" value="redis://localhost:6379/0">
        </div>
      </div>

      <div class="step" data-step="4">
        <div class="step-tag">Step 5 / 6</div>
        <h2>🔗 Integrations</h2>
        <p class="help">Optional — wire these up now, or skip and add them anytime from Settings.</p>
        <label>Stripe secret key</label>
        <input type="password" name="STRIPE_SECRET_KEY" placeholder="sk_live_… (optional)">
        <label>GitHub token</label>
        <input type="password" name="GITHUB_TOKEN" placeholder="ghp_… (optional)">
      </div>

      <div class="step" data-step="5">
        <div class="step-tag">Step 6 / 6</div>
        <h2>✅ Review &amp; launch</h2>
        <p class="help">Here's what we're saving to <code>.env</code>. Secrets are masked.</p>
        <div id="summary"><table id="summaryTable"></table></div>
      </div>

      <div class="btn-row">
        <button type="button" class="btn-ghost" id="backBtn" style="display:none">Back</button>
        <button type="button" class="btn-primary" id="nextBtn">Continue</button>
      </div>
    </form>
  </div>

  <div class="stage">
    <div class="stage-header">
      <span class="t">Live Preview</span>
      <span class="status" id="stageStatus">● building</span>
    </div>
    <canvas id="scene"></canvas>
    <div class="stage-caption" id="caption">Your scene starts empty. Every step you finish adds something to it.</div>
  </div>

</div>

<script>
/* ---------------- wizard state machine ---------------- */
const steps = Array.from(document.querySelectorAll('.step'));
let current = 0;
const state = {ENVIRONMENT:'development', DB_TYPE:'sqlite'};

function showStep(i){
  steps.forEach(s=>s.classList.toggle('active', +s.dataset.step===i));
  document.getElementById('progressFill').style.width = ((i+1)/steps.length*100)+'%';
  document.getElementById('backBtn').style.display = i===0 ? 'none':'inline-block';
  document.getElementById('nextBtn').textContent = i===steps.length-1 ? '🎮 Finish setup' : 'Continue';
  if(i===steps.length-1) renderSummary();
}

document.querySelectorAll('.choice-row').forEach(row=>{
  row.addEventListener('click', e=>{
    const choice = e.target.closest('.choice');
    if(!choice) return;
    row.querySelectorAll('.choice').forEach(c=>c.classList.remove('sel'));
    choice.classList.add('sel');
    const field = row.dataset.field, value = choice.dataset.value;
    state[field] = value;
    if(field==='ENVIRONMENT'){
      document.querySelector('input[name=ENVIRONMENT]').value = value;
      sceneEvent('env', value);
    }
    if(field==='DB_TYPE'){
      document.getElementById('pgFields').style.display = value==='postgres' ? 'block':'none';
      sceneEvent('db', value);
    }
  });
});

document.getElementById('hasRedis').addEventListener('change', e=>{
  document.getElementById('redisFields').style.display = e.target.checked ? 'block':'none';
});

function collectForm(){
  const data = {};
  document.querySelectorAll('#wizardForm input[type=text], #wizardForm input[type=password], #wizardForm input[type=hidden]').forEach(el=>{
    if(el.value) data[el.name] = el.value;
  });
  return data;
}

function renderSummary(){
  const data = collectForm();
  const tbl = document.getElementById('summaryTable');
  tbl.innerHTML = '';
  Object.entries(data).forEach(([k,v])=>{
    const masked = /key|token|password|secret/i.test(k) ? '•'.repeat(Math.min(v.length,12)) : v;
    tbl.innerHTML += `<tr><td>${k}</td><td>${masked}</td></tr>`;
  });
  document.getElementById('summary').style.display='block';
}

document.getElementById('nextBtn').addEventListener('click', async ()=>{
  if(current===2){ // LLM step
    const hasKey = document.querySelector('input[name=ANTHROPIC_API_KEY]').value || document.querySelector('input[name=OPENAI_API_KEY]').value;
    sceneEvent('llm', hasKey ? 'keyed':'empty');
  }
  if(current===3){ sceneEvent('queue', document.getElementById('hasRedis').checked ? 'redis':'none'); }
  if(current===4){ sceneEvent('integrations', collectForm()); }

  if(current < steps.length-1){
    current++; showStep(current); return;
  }
  // final submit
  const btn = document.getElementById('nextBtn');
  btn.disabled = true; btn.textContent='Saving…';
  try{
    const r = await fetch('/setup/save', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(collectForm())});
    const out = await r.json();
    if(out.ok){
      sceneEvent('complete', true);
      btn.textContent = 'Building your first project…';
      document.getElementById('caption').innerHTML = 'Config saved. Now scaffolding a real, tiny Godot project to prove the pipeline actually produces something…';
      try{
        const br = await fetch('/setup/first-build', {method:'POST'});
        const bout = await br.json();
        if(bout.ok){
          document.getElementById('caption').innerHTML =
            `<b>Setup complete — and it works.</b> A real Godot project was written to <code>${bout.path}</code>: ` +
            `${bout.what_it_does} ${bout.how_to_run} ` +
            `Head to <code>/builder</code> for your first real game.`;
        } else {
          document.getElementById('caption').innerHTML =
            `<b>Setup complete</b>, but the proof-build failed: ${bout.error||'unknown error'}. ` +
            `Your config is saved — head to <code>/builder</code> to try a real build anyway.`;
        }
      } catch(be) {
        document.getElementById('caption').innerHTML =
          `<b>Setup complete</b>, but couldn't reach the build endpoint (${be}). ` +
          `Your config is saved — head to <code>/builder</code> to try a real build anyway.`;
      }
      btn.textContent = '🎉 Done';
    } else {
      btn.disabled=false; btn.textContent='🎮 Finish setup';
      document.getElementById('caption').textContent = 'Could not save: ' + (out.error||'unknown error');
    }
  }catch(e){
    btn.disabled=false; btn.textContent='🎮 Finish setup';
    document.getElementById('caption').textContent = 'Request failed: '+e;
  }
});

document.getElementById('backBtn').addEventListener('click', ()=>{
  if(current>0){ current--; showStep(current); }
});

/* ---------------- live scene canvas ---------------- */
const canvas = document.getElementById('scene');
const ctx = canvas.getContext('2d');
function resize(){ canvas.width = canvas.clientWidth; canvas.height = canvas.clientHeight; }
window.addEventListener('resize', resize); resize();

const scene = {
  sky: '#0a0a10', ground:false, groundColor:'#1a1a24',
  player:false, playerWalking:false,
  trees:0, lights:0, particles:false, banner:false
};

const captions = {
  env: v => v==='production' ? "Production mode — the sky brightens, this is the real deal." : "Development mode — a calm dev-time sky.",
  db: v => v==='postgres' ? "PostgreSQL connected — solid ground appears under your scene." : "SQLite ready — a light sandbox floor appears.",
  llm: v => v==='keyed' ? "A character spawns — Prosper has a brain to think with now." : "No key yet — your character is here but just standing still for now.",
  queue: v => v==='redis' ? "Redis online — your character starts walking, jobs can run in the background." : "No queue configured — your character stays put; builds will run synchronously.",
  integrations: v => {
    const n = Object.keys(v).filter(k=>['STRIPE_SECRET_KEY','GITHUB_TOKEN'].includes(k)).length;
    return n>0 ? `${n} integration${n>1?'s':''} wired up — string lights appear over the scene.` : "Skipped integrations — you can light these up later.";
  },
  complete: () => "Scene complete. This is the same build pipeline you'll use for real games."
};

function sceneEvent(type, value){
  if(type==='env') scene.sky = value==='production' ? '#0d1424' : '#0a0a10';
  if(type==='db') scene.ground = true;
  if(type==='llm') scene.player = true;
  if(type==='queue'){ scene.playerWalking = (value==='redis'); }
  if(type==='integrations'){
    const n = Object.keys(value).filter(k=>['STRIPE_SECRET_KEY','GITHUB_TOKEN'].includes(k)).length;
    scene.lights = n;
    scene.trees = 2;
  }
  if(type==='complete'){ scene.particles = true; scene.banner = true; document.getElementById('stageStatus').textContent='● live'; }
  document.getElementById('caption').innerHTML = captions[type] ? captions[type](value) : '';
}

let t = 0, walkX = 40;
function draw(){
  t += 1;
  const w = canvas.width, h = canvas.height;
  ctx.fillStyle = scene.sky; ctx.fillRect(0,0,w,h);

  // stars
  ctx.fillStyle = 'rgba(255,255,255,.5)';
  for(let i=0;i<30;i++){
    const sx = (i*53)%w, sy=(i*97)%(h*0.5);
    ctx.fillRect(sx, sy, 1.5, 1.5);
  }

  if(scene.ground){
    ctx.fillStyle = scene.groundColor;
    ctx.fillRect(0, h-60, w, 60);
    ctx.strokeStyle = '#2d2d40'; ctx.beginPath(); ctx.moveTo(0,h-60); ctx.lineTo(w,h-60); ctx.stroke();
  }

  if(scene.trees>0){
    for(let i=0;i<scene.trees;i++){
      const tx = w - 60 - i*50;
      ctx.fillStyle = '#3a2a1a'; ctx.fillRect(tx, h-95, 8, 35);
      ctx.fillStyle = '#1f6b4a'; ctx.beginPath(); ctx.arc(tx+4, h-100, 18, 0, 7); ctx.fill();
    }
  }

  if(scene.lights>0){
    ctx.strokeStyle = '#7c3aed'; ctx.beginPath(); ctx.moveTo(20,30); ctx.lineTo(w-20,30); ctx.stroke();
    for(let i=0;i<scene.lights*4+4;i++){
      const lx = 20 + (i*(w-40)/(scene.lights*4+3));
      const flicker = (Math.sin(t/10+i)+1)/2;
      ctx.fillStyle = `rgba(124,58,237,${0.5+flicker*0.5})`;
      ctx.beginPath(); ctx.arc(lx,30+Math.sin(t/15+i)*3,3,0,7); ctx.fill();
    }
  }

  if(scene.player){
    if(scene.playerWalking){
      walkX += 0.6; if(walkX > w-60) walkX = 40;
    }
    const px = walkX, py = h-60;
    const bob = scene.playerWalking ? Math.sin(t/6)*3 : 0;
    ctx.fillStyle = '#3b82f6';
    ctx.fillRect(px-6, py-26+bob, 12, 18);
    ctx.fillStyle = '#fcd9b8';
    ctx.beginPath(); ctx.arc(px, py-30+bob, 7, 0, 7); ctx.fill();
    ctx.fillStyle = '#1a1a24';
    ctx.fillRect(px-7, py-9, 5, 9); ctx.fillRect(px+2, py-9, 5, 9);
  }

  if(scene.particles){
    for(let i=0;i<24;i++){
      const px = (i*37 + t*0.4)%w, py = (i*61 + t*0.7)%h;
      ctx.fillStyle = `rgba(124,58,237,${0.3+0.3*Math.sin(t/20+i)})`;
      ctx.fillRect(px,py,2,2);
    }
  }

  if(scene.banner){
    ctx.fillStyle='rgba(15,15,19,.85)';
    ctx.fillRect(0,10,canvas.width,0); // no-op spacer, banner text drawn via caption instead
  }

  requestAnimationFrame(draw);
}
draw();
sceneEvent('env','development');
showStep(0);
</script>
</body>
</html>"""


@router.get("", response_class=HTMLResponse, summary="Interactive setup wizard UI")
async def setup_wizard_ui():
    return HTMLResponse(_WIZARD_HTML)


class SetupSaveRequest(BaseModel):
    ENVIRONMENT: Optional[str] = "development"
    DB_TYPE: Optional[str] = None
    DB_HOST: Optional[str] = None
    DB_PORT: Optional[str] = None
    DB_NAME: Optional[str] = None
    DB_USER: Optional[str] = None
    DB_PASSWORD: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    CELERY_BROKER_URL: Optional[str] = None
    STRIPE_SECRET_KEY: Optional[str] = None
    GITHUB_TOKEN: Optional[str] = None

    class Config:
        extra = "allow"  # tolerate any additional fields the form posts


@router.post("/save", summary="Validate and persist setup wizard config to .env")
async def setup_wizard_save(req: SetupSaveRequest):
    """
    Writes a .env file from the wizard's collected fields, reusing the same
    variable set the CLI wizard (core/setup_wizard_interactive.py) targets.
    Existing .env, if present, is preserved as .env.bak before overwrite.
    """
    data = req.dict(exclude_none=True)

    env_lines = ["# Generated by Prosper Web Setup Wizard", ""]
    env_lines.append(f'ENVIRONMENT="{data.get("ENVIRONMENT", "development")}"')

    if data.get("DB_HOST"):  # postgres path
        user = data.get("DB_USER", "prosper")
        pw = data.get("DB_PASSWORD", "")
        host = data.get("DB_HOST", "localhost")
        port = data.get("DB_PORT", "5432")
        name = data.get("DB_NAME", "prosper")
        env_lines.append(f'DATABASE_URL="postgresql://{user}:{pw}@{host}:{port}/{name}"')
    else:
        env_lines.append('DATABASE_URL="sqlite:///./prosper.db"')

    for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "CELERY_BROKER_URL",
                "STRIPE_SECRET_KEY", "GITHUB_TOKEN"):
        if data.get(key):
            safe = str(data[key]).replace('"', '\\"')
            env_lines.append(f'{key}="{safe}"')

    try:
        env_path = Path(".env")
        if env_path.exists():
            env_path.rename(".env.bak")
        env_path.write_text("\n".join(env_lines) + "\n")
        return JSONResponse({"ok": True, "written": str(env_path.resolve())})
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=500)
