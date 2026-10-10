"""The page a customer opens to get Prosper: type the licence PIN, pick a system, download. Served by the activation service at /download."""
PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Download Prosper</title>
<style>
:root{--bg:hsl(222 47% 5%);--card:hsl(222 47% 8%);--bd:hsl(217 33% 16%);--fg:hsl(210 40% 96%);--mut:hsl(215 20% 65%);--pri:hsl(221 83% 53%);--bad:#f87171;--ok:#4ade80}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;display:grid;place-items:center;min-height:100vh;padding:24px 16px}
main{width:100%;max-width:440px;background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:28px}
h1{font-size:22px;margin:0 0 4px}p{color:var(--mut);margin:0 0 18px}label{display:block;font-size:13px;color:var(--mut);margin:14px 0 6px}
input,select{width:100%;padding:11px 12px;background:var(--bg);color:var(--fg);border:1px solid var(--bd);border-radius:8px;font:inherit;letter-spacing:.06em}
button{margin-top:18px;width:100%;padding:12px;border:0;border-radius:8px;background:var(--pri);color:#fff;font:600 15px inherit;cursor:pointer}button:disabled{opacity:.5}
.msg{margin-top:14px;min-height:20px;font-size:14px}.bad{color:var(--bad)}.ok{color:var(--ok)}small{display:block;margin-top:16px;color:var(--mut);font-size:12px}
</style></head><body><main>
<h1>Download Prosper</h1><p>Enter the licence PIN from your purchase email.</p>
<label for="pin">Licence PIN</label><input id="pin" placeholder="XXXX-XXXX-XXXX" autocomplete="off" spellcheck="false">
<label for="pf">Your system</label><select id="pf"><option value="linux">Linux</option><option value="windows">Windows</option><option value="macos">macOS</option></select>
<button id="go">Get my download</button><div id="msg" class="msg" role="status"></div>
<small>The link works for 15 minutes. Each download is marked with your licence. Do not share it: your PIN is tied to your seats.</small>
</main><script>
const $=id=>document.getElementById(id),m=(t,c)=>{$("msg").textContent=t;$("msg").className="msg "+(c||"")};
$("go").onclick=async()=>{const b=$("go");b.disabled=true;m("Checking your licence...");
try{const r=await fetch("/download/link",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({pin:$("pin").value,platform:$("pf").value})});
const j=await r.json();if(!r.ok){m(j.detail||"Something went wrong.","bad")}else{m("Starting your download: "+j.filename,"ok");location.href=j.url}}
catch(e){m("Could not reach the server.","bad")}b.disabled=false};
$("pin").addEventListener("keydown",e=>{if(e.key==="Enter")$("go").click()});
</script></body></html>"""
