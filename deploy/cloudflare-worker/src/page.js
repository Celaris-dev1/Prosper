// The buy page. Plain HTML + fetch(); talks to this same Worker. Styled with the same tokens as the main site (prolu.indevs.in).
export function buyPage() {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Buy Prosper</title><meta name="theme-color" content="#000000"><meta name="robots" content="noindex">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 32 32%27%3E%3Crect width=%2732%27 height=%2732%27 rx=%278%27 fill=%27%23000%27/%3E%3Cpath d=%27M11 25V7h6.5a6 6 0 0 1 0 12H11%27 fill=%27none%27 stroke=%27%236E86FF%27 stroke-width=%273%27/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Zalando+Sans:wght@300;400;500;600&family=Geist+Mono:wght@400;500&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
<style>
:root{color-scheme:dark;--bg:#000;--panel:#07080B;--raised:#0E1015;--line:#1C1F26;--line-2:#2A2E38;--text:#F2F3F5;--text-2:#A8ADB8;--muted:#6B7180;
--blue:#6E86FF;--blue-hi:#8A9DFF;--blue-rgb:110,134,255;--green:#5BD38A;--red:#FF6B7A;
--sans:"Zalando Sans",system-ui,-apple-system,"Segoe UI",sans-serif;--serif:"Newsreader",Georgia,serif;--mono:"Geist Mono",ui-monospace,Menlo,monospace}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--text);font:17px/1.55 var(--sans);-webkit-font-smoothing:antialiased;min-height:100vh;
background-image:radial-gradient(60% 40% at 50% 0,rgba(var(--blue-rgb),.16),transparent 70%)}
p{margin:0}a{color:inherit}h1,h2{margin:0;font-weight:500;letter-spacing:-.045em;line-height:1.02;text-wrap:balance}
:focus-visible{outline:2px solid var(--blue);outline-offset:3px;border-radius:8px}
.bar{display:flex;align-items:center;justify-content:space-between;gap:16px;height:64px;padding-inline:max(18px,env(safe-area-inset-left))}
.word{font-weight:300;font-size:1.5rem;letter-spacing:.14em;text-decoration:none;line-height:1}
.back{font:400 .86rem var(--mono);color:var(--text-2);text-decoration:none}.back:hover{color:var(--text)}
main{max-width:560px;margin:0 auto;padding:40px 20px 80px;display:grid;gap:28px}
.badge{justify-self:start;font:400 .8rem var(--mono);padding:5px 12px;border-radius:999px;border:1px solid rgba(var(--blue-rgb),.5);background:rgba(26,35,102,.45)}
h1{font-size:clamp(2.4rem,9vw,3.6rem)}h1 em{font-family:var(--serif);font-style:italic;font-weight:400;letter-spacing:-.025em;color:#C9D1FF}
.lead{color:var(--text-2);font-family:var(--serif);font-size:1.15rem}
.card{border:1px solid var(--line);border-radius:22px;background:var(--panel);padding:24px;display:grid;gap:18px;min-width:0}
label{display:grid;gap:7px;font:400 .78rem var(--mono);color:var(--muted);text-transform:uppercase;letter-spacing:.06em}
input,select{font:400 1rem var(--sans);color:var(--text);background:#000;border:1px solid var(--line);border-radius:12px;padding:13px 14px;width:100%;min-width:0;text-transform:none;letter-spacing:0}
input::placeholder{color:var(--muted)}input:focus,select:focus{outline:none;border-color:rgba(var(--blue-rgb),.7)}
.row{display:grid;grid-template-columns:1fr 1fr;gap:14px}@media(max-width:480px){.row{grid-template-columns:1fr}}
.total{display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:14px 16px;border-radius:12px;background:#000;border:1px solid var(--line)}
.total span{font:400 .78rem var(--mono);color:var(--muted);text-transform:uppercase;letter-spacing:.06em}.total b{font-weight:500;font-size:1.6rem;letter-spacing:-.03em}
.btns{display:grid;gap:10px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:10px;font:500 .92rem var(--mono);padding:14px 20px;border-radius:10px;border:1px solid transparent;cursor:pointer;color:var(--text);width:100%}
.btn-blue{background:var(--blue);color:#fff;box-shadow:0 0 0 1px rgba(255,255,255,.12) inset,0 10px 40px -10px rgba(var(--blue-rgb),.9)}.btn-blue:hover{background:var(--blue-hi)}
.btn-dark{background:#0C0D10;border-color:var(--line-2)}.btn-dark:hover{border-color:#3C4250;background:#121419}
.btn:disabled{opacity:.55;cursor:default}
.err{color:var(--red);font:400 .86rem/1.5 var(--mono);min-height:1.3em}
.sec{font:400 .78rem var(--mono);color:var(--muted);text-transform:uppercase;letter-spacing:.06em}
.rows{display:grid;gap:10px}
.kv{display:grid;grid-template-columns:1fr auto;gap:12px;align-items:center;padding:12px 14px;border-radius:12px;background:#000;border:1px solid var(--line)}
.kv div{display:grid;gap:2px;min-width:0}.kv small{font:400 .72rem var(--mono);color:var(--muted);text-transform:uppercase;letter-spacing:.06em}.kv b{font-weight:500;overflow-wrap:anywhere}
.kv.big b{font-size:1.5rem;letter-spacing:-.02em}
.cp{font:400 .78rem var(--mono);color:var(--text-2);background:none;border:1px solid var(--line-2);border-radius:8px;padding:6px 10px;cursor:pointer}.cp:hover{color:var(--text);border-color:#3C4250}
.note{font:400 .84rem/1.65 var(--mono);color:var(--text-2);padding:14px 16px;border:1px solid rgba(var(--blue-rgb),.4);background:rgba(26,35,102,.3);border-radius:12px}
.state{font:400 .86rem var(--mono);color:var(--text-2)}.state.ok{color:var(--green)}
[hidden]{display:none!important}
</style></head><body>
<div class="bar"><a class="word" href="https://prolu.indevs.in/">PROSPER</a><a class="back" href="https://prolu.indevs.in/">&larr; Back to site</a></div>
<main>
<span class="badge">Licence PIN</span>
<div><h1>Buy <em>Prosper</em></h1><p class="lead" style="margin-top:14px">Download first, buy your PIN when you are ready to activate. It is emailed to you as soon as the payment arrives.</p></div>
<form class="card" id="f" novalidate>
<label>Plan<select id="tier"></select></label>
<div class="row"><label>Term<select id="term"><option value="month">Monthly</option><option value="year">Yearly (2 months free)</option></select></label>
<label>Email<input id="email" type="email" required autocomplete="email" placeholder="you@example.com"></label></div>
<label>Renewing? Your PIN<input id="renew" autocomplete="off" placeholder="XXXX-XXXX-XXXX"></label>
<div class="total"><span>Total</span><b id="total">$25</b></div>
<div class="btns"><button type="button" class="btn btn-blue" id="card" hidden>Pay by card</button><button type="button" class="btn btn-dark" id="bank">Pay by bank transfer (USD)</button></div>
<p class="err" id="err" role="alert"></p>
</form>
<section class="card" id="pay" hidden>
<div class="sec">Bank transfer</div>
<div class="kv big"><div><small>Send exactly</small><b id="amt"></b></div><button class="cp" data-c="amt" type="button">Copy</button></div>
<div class="rows" id="acct"></div>
<p class="note">The cents identify your payment, so send the exact amount. Your PIN is emailed to you after the transfer arrives. This page updates by itself.</p>
<p class="state" id="state">Waiting for your transfer...</p>
</section>
<section class="card" id="lf" hidden>
<div class="sec">Launch offer</div>
<p class="lead" id="lfn" style="margin:0"></p>
<div class="row"><label>Launch code<input id="lcode" autocomplete="off"></label><label>Email<input id="lemail" type="email" autocomplete="email" placeholder="you@example.com"></label></div>
<div class="btns"><button type="button" class="btn btn-blue" id="lgo">Claim free PIN</button></div>
<p class="err" id="lerr" role="alert"></p><p class="state ok" id="lok"></p>
</section>
</main><script>
const $=(i)=>document.getElementById(i);let info;
const money=(n)=>'$'+(Number.isInteger(n)?n:n.toFixed(2));
function total(){if(!info)return;const p=info.plans[$('tier').value];if(p)$('total').textContent=money($('term').value==='year'?p.year_usd:p.month_usd)}
fetch('/info').then(r=>r.json()).then(d=>{info=d;const s=$('tier');
for(const k of Object.keys(d.plans)){const o=document.createElement('option');o.value=k;o.textContent=k[0].toUpperCase()+k.slice(1);s.appendChild(o)}
$('card').hidden=!d.card;if(!d.configured&&!d.card)$('err').textContent='Payments are not set up yet. Please check back soon.';total()});
$('tier').onchange=$('term').onchange=total;
fetch('/launch/info').then(r=>r.json()).then(d=>{if(d.cap>0){$('lf').hidden=false;$('lfn').textContent=d.left>0?'First '+d.cap+' people: '+d.days+' days free. '+d.left+' spots left. No payment details needed.':'The launch offer is full.'}});
$('lgo').onclick=async()=>{$('lerr').textContent='';$('lok').textContent='';const r=await fetch('/launch/claim',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({code:$('lcode').value,email:$('lemail').value})});const j=await r.json().catch(()=>({}));
if(r.ok)$('lok').textContent='Your PIN: '+j.pin+' (also emailed). Free for '+j.days+' days from now.';else $('lerr').textContent=j.detail||j.error||'Could not claim.'};
function body(){return{tier:$('tier').value,term:$('term').value,email:$('email').value.trim(),renew_pin:$('renew').value.trim()}}
async function post(p){const r=await fetch(p,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body())});let d={};try{d=await r.json()}catch{}if(!r.ok)throw new Error(d.detail||'Something went wrong. Please try again.');return d}
function busy(on){$('bank').disabled=$('card').disabled=on}
function ok(){$('err').textContent='';if(!$('f').reportValidity())return false;return true}
$('bank').onclick=async()=>{if(!ok())return;busy(true);
try{const d=await post('/orders');const a=d.account;$('amt').textContent='$'+d.order.amount_usd;
const rows=[['Account holder',a.account_holder],['Account number',a.account_number],['Account type',a.account_type],['ACH routing',a.ach_routing],['Bank name',a.bank_name]];
$('acct').innerHTML='';for(const [k,v] of rows){if(!v)continue;const e=document.createElement('div');e.className='kv';e.innerHTML='<div><small></small><b></b></div><button class="cp" type="button">Copy</button>';
e.querySelector('small').textContent=k;e.querySelector('b').textContent=v;e.querySelector('button').onclick=(ev)=>cp(v,ev.target);$('acct').appendChild(e)}
$('pay').hidden=false;$('pay').scrollIntoView({behavior:'smooth'});watch(d.order.id)}catch(e){$('err').textContent=e.message}busy(false)};
$('card').onclick=async()=>{if(!ok())return;busy(true);try{const d=await post('/orders/card');location.href=d.url}catch(e){$('err').textContent=e.message;busy(false)}};
document.querySelector('[data-c=amt]').onclick=(ev)=>cp($('amt').textContent.replace('$',''),ev.target);
function cp(t,b){const done=()=>{const o=b.textContent;b.textContent='Copied';setTimeout(()=>b.textContent=o,1200)};
try{navigator.clipboard.writeText(t).then(done,()=>{})}catch{}}
function watch(id){const t=setInterval(async()=>{try{const d=await (await fetch('/orders/'+id)).json();const s=$('state');
if(d.status==='paid'){clearInterval(t);s.className='state ok';s.textContent='Paid. Check your email for your PIN.'}
else if(d.status==='expired'){clearInterval(t);s.textContent='This order expired. Start a new one.'}}catch{}},8000)}
</script></body></html>`;
}
