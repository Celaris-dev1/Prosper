// The buy page. Plain HTML + fetch(); talks to this same Worker.
export function buyPage() {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Buy Prosper</title><style>
:root{--bg:#fafaf7;--fg:#1b1d1c;--mut:#666d69;--card:#fff;--line:#dcdfda;--acc:#0b6b57;--acc2:#fff;--bad:#a4261f}
@media (prefers-color-scheme:dark){:root{--bg:#121413;--fg:#ecefec;--mut:#9aa39e;--card:#1a1d1c;--line:#2c312f;--acc:#3fc3a4;--acc2:#06241d;--bad:#ff8a80}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,sans-serif;padding:24px 16px}
main{max-width:520px;margin:0 auto;display:grid;gap:16px}h1{margin:0;font-size:1.6rem}p{margin:0;color:var(--mut)}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;display:grid;gap:12px}
label{display:grid;gap:4px;font-size:.9rem;color:var(--mut)}input,select{font:inherit;color:var(--fg);background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:10px}
.row{display:grid;grid-template-columns:1fr 1fr;gap:12px}button{font:inherit;font-weight:600;border:0;border-radius:8px;padding:12px;background:var(--acc);color:var(--acc2);cursor:pointer}
button.alt{background:transparent;color:var(--acc);border:1px solid var(--acc)}code{font:600 1.05rem ui-monospace,monospace;overflow-wrap:anywhere;color:var(--fg)}
.err{color:var(--bad)}dl{display:grid;grid-template-columns:auto 1fr;gap:4px 12px;margin:0}dt{color:var(--mut)}dd{margin:0;overflow-wrap:anywhere}[hidden]{display:none}
</style></head><body><main>
<h1>Buy Prosper</h1><p id="sub">Pay once per term. Your PIN is emailed to you.</p>
<form class="card" id="f">
<label>Plan<select id="tier"></select></label>
<div class="row"><label>Term<select id="term"><option value="month">Month</option><option value="year">Year (10 months' price)</option></select></label>
<label>Email<input id="email" type="email" required autocomplete="email"></label></div>
<label>Renewing? Enter your PIN (optional)<input id="renew" autocomplete="off" placeholder="XXXX-XXXX-XXXX"></label>
<div class="row"><button type="button" id="bank">Pay by bank transfer</button><button type="button" id="card" class="alt" hidden>Pay by card</button></div>
<p class="err" id="err"></p></form>
<section class="card" id="pay" hidden><b>Send exactly this amount</b>
<dl><dt>Amount</dt><dd><code id="amt"></code></dd><dt>Account name</dt><dd id="holder"></dd><dt>Account number</dt><dd id="acct"></dd>
<dt>Routing</dt><dd id="route"></dd><dt>Bank</dt><dd id="bname"></dd></dl>
<p>The cents identify your payment, so send the exact amount. Your PIN arrives by email within a few minutes of the transfer. This page updates itself.</p>
<p id="state"></p></section>
</main><script>
const $=(i)=>document.getElementById(i);let info;
fetch('/info').then(r=>r.json()).then(d=>{info=d;const s=$('tier');
for(const k of Object.keys(d.plans)){const o=document.createElement('option');o.value=k;o.textContent=k[0].toUpperCase()+k.slice(1)+' - $'+d.plans[k].month_usd+'/month';s.appendChild(o)}
$('card').hidden=!d.card;if(!d.configured)$('err').textContent='Bank details are not set up yet.'});
function body(){return{tier:$('tier').value,term:$('term').value,email:$('email').value.trim(),renew_pin:$('renew').value.trim()}}
async function post(p){const r=await fetch(p,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body())});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Error');return d}
$('bank').onclick=async()=>{$('err').textContent='';if(!$('f').reportValidity())return;
try{const d=await post('/orders');const a=info.account;$('amt').textContent='$'+d.order.amount_usd;$('holder').textContent=a.account_holder;$('acct').textContent=a.account_number+' ('+a.account_type+')';
$('route').textContent=a.ach_routing;$('bname').textContent=a.bank_name;$('pay').hidden=false;watch(d.order.id)}catch(e){$('err').textContent=e.message}};
$('card').onclick=async()=>{$('err').textContent='';if(!$('f').reportValidity())return;try{const d=await post('/orders/card');location.href=d.url}catch(e){$('err').textContent=e.message}};
function watch(id){const t=setInterval(async()=>{try{const d=await (await fetch('/orders/'+id)).json();
if(d.status==='paid'){clearInterval(t);$('state').textContent='Paid. Check your email for your PIN.'}else if(d.status==='expired'){clearInterval(t);$('state').textContent='This order expired. Start a new one.'}else $('state').textContent='Waiting for your transfer...'}catch{}},8000)}
</script></body></html>`;
}
