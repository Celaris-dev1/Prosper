package api

// dashboardHTML is the embedded MERGE control panel (v0.1: vanilla, no deps).
const dashboardHTML = `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MERGE — sovereign coding platform</title>
<style>
:root{--bg:#0a0a0c;--panel:#121216;--border:#232329;--text:#e8e6e3;--dim:#8a8f98;--accent:#6ee7b7;--orange:#ff6a00;--red:#ff5c5c}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--text);font:14px/1.5 ui-monospace,Menlo,monospace;padding:24px;max-width:1100px;margin:0 auto}
h1{font-size:20px;margin-bottom:4px}h1 span{color:var(--accent)}
.sub{color:var(--dim);font-size:12px;margin-bottom:20px}
.card{background:var(--panel);border:1px solid var(--border);border-radius:10px;padding:16px;margin-bottom:14px}
.card h2{font-size:12px;text-transform:uppercase;letter-spacing:.1em;color:var(--dim);margin-bottom:10px}
textarea,input{width:100%;background:#0c0c0f;border:1px solid var(--border);border-radius:6px;color:var(--text);padding:10px;font:inherit}
textarea:focus,input:focus{border-color:var(--accent)}
button{background:var(--accent);color:#0a0a0c;border:0;border-radius:6px;padding:9px 18px;font:inherit;font-weight:600;cursor:pointer;margin-top:8px}
button.sec{background:transparent;color:var(--text);border:1px solid var(--border)}
.row{display:flex;gap:10px;margin-top:8px}
.row input{margin:0}
#events{max-height:300px;overflow-y:auto;font-size:12px;margin-top:10px}
.ev{padding:6px 10px;border-left:2px solid var(--border);margin-bottom:4px;background:#0c0c0f;border-radius:4px}
.ev.gate{border-color:var(--orange)}.ev.done{border-color:var(--accent)}.ev.err{border-color:var(--red)}
.kv{display:flex;gap:24px;flex-wrap:wrap;margin-top:8px}
.kv div .v{font-size:22px;font-weight:700}.kv div .k{font-size:10px;color:var(--dim);text-transform:uppercase}
pre{white-space:pre-wrap;word-break:break-word;font-size:12px;color:var(--dim)}
a{color:var(--accent)}
</style></head><body>
<h1>◉ MERGE <span>— sovereign coding platform</span></h1>
<div class="sub">plan-then-execute agents · quality gate · cascade router · everything local-first</div>

<div class="card"><h2>agent task</h2>
<textarea id="prompt" rows="2" placeholder="e.g. create a Go function that reverses a string in utils/reverse.go with tests"></textarea>
<div class="row">
<label style="display:flex;align-items:center;gap:6px;color:var(--dim);font-size:12px"><input type="checkbox" id="approve" style="width:auto"> auto-approve plan</label>
<input id="workdir" placeholder="work dir (default: MERGE_REPO)" style="flex:1">
<button onclick="runTask()">execute</button>
</div>
<div id="events"></div>
<div id="gateReport"></div>
</div>

<div class="card"><h2>chat</h2>
<div class="row"><input id="chatIn" placeholder="ask about the indexed repo…"><button onclick="doChat()">send</button></div>
<pre id="chatOut"></pre>
</div>

<div class="card"><h2>router</h2>
<div class="row"><input id="routePrompt" placeholder="prompt to classify…"><button class="sec" onclick="doRoute()">route</button></div>
<pre id="routeOut"></pre>
</div>

<div class="card"><h2>system</h2>
<div class="kv" id="stats">loading…</div>
<pre id="providers" style="margin-top:10px"></pre>
</div>

<script>
async function j(url, opts){const r = await fetch(url,{headers:{'content-type':'application/json'},...opts});return r.json()}
function esc(s){return String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}
function addEv(type, text){const d=document.createElement('div');d.className='ev '+(type==='complete'?'done':type==='error'?'err':type==='gate_result'?'gate':'');d.innerHTML='<b>'+esc(type)+'</b> '+esc(text).slice(0,400);document.getElementById('events').prepend(d)}

async function runTask(){
  document.getElementById('events').innerHTML='';
  document.getElementById('gateReport').innerHTML='';
  const body={prompt:document.getElementById('prompt').value,approve:document.getElementById('approve').checked};
  const wd=document.getElementById('workdir').value.trim();
  if(wd) body.work_dir=wd;
  const res=await fetch('/api/v1/tasks',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)});
  const j=await res.json();
  if(j.needs_approval){
    addEv('plan','plan received — approving automatically for demo…');
    const r2=await fetch('/api/v1/tasks/'+j.task.id+'/approve',{method:'POST'});
    const j2=await r2.json();
    renderTask(j2);
  } else if(j.task){ renderTask(j.task); }
  else addEv('error',JSON.stringify(j));
}
function renderTask(t){
  if(!t)return;
  addEv('complete', t.summary||t.status+' — '+t.output_action+' (risk '+(t.risk_score??'-').toFixed?.(2)+')');
  if(t.gate_summary) document.getElementById('gateReport').innerHTML='<pre>'+esc(t.gate_summary)+'</pre>';
}
async function doChat(){
  const q=document.getElementById('chatIn').value;if(!q)return;
  document.getElementById('chatOut').textContent='thinking…';
  const j=await j('/api/v1/chat',{method:'POST',body:JSON.stringify({messages:[{role:'user',content:q}]})});
  document.getElementById('chatOut').textContent=j.content?('['+j.provider+' · '+j.latency_ms+'ms]\n'+j.content):('error: '+j.error);
}
async function doRoute(){
  const p=document.getElementById('routePrompt').value;if(!p)return;
  const j=await j('/api/v1/router/route',{method:'POST',body:JSON.stringify({prompt:p,task_type:'',context_tokens:8000,budget_remaining_usd:100})});
  document.getElementById('routeOut').textContent=JSON.stringify(j,null,1);
}
async function loadStats(){
  const st=await j('/api/v1/context/status');
  document.getElementById('stats').innerHTML=
    '<div><div class="v">'+(st.chunks??0)+'</div><div class="k">chunks</div></div>'+
    '<div><div class="v">'+(st.files??0)+'</div><div class="k">files</div></div>'+
    '<div><div class="v">'+(st.duration_ms??0)+'ms</div><div class="k">index time</div></div>';
  const p=await j('/api/v1/providers');
  document.getElementById('providers').textContent='providers: '+(p||[]).map(x=>x.name).join(' → ');
}
loadStats();
</script></body></html>`
