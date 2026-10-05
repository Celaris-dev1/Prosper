"""Calibrate the judge before it is allowed to gate anything.

    python swarm/calibrate_judge.py [--keep]

Builds five tiny fixtures, photographs and reviews each, and asserts what the judge must say:
four known-bad pages must NOT be called working (False or an undecided split both hold the line) and
one known-good game must be called working. Exit 0 only when every expectation holds; the result is
appended to /workspace/swarm/ledger/calibration.jsonl with the prompt hash and pipeline commit, so a
prompt or provider change shows up as a row that needs re-calibrating. Unmeasured is never a pass.
"""
import argparse
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from conductor.judging import critic, frames, vision  # noqa: E402

LEDGER = Path("/workspace/swarm/ledger/calibration.jsonl")

PAGE = "<!doctype html><meta charset=utf-8><body style='margin:0;background:#111'>{body}</body>"

GOOD = """<canvas id=c width=960 height=640></canvas><script>
const c=document.getElementById('c'),x=c.getContext('2d');let state='menu',score=0,lives=3,px=420,vx=0,bx=480,by=500,dx=3,dy=-4;
const bricks=[];for(let r=0;r<5;r++)for(let i=0;i<12;i++)bricks.push({x:30+i*76,y:70+r*30,w:68,h:22,on:true,c:['#e74c3c','#e67e22','#f1c40f','#2ecc71','#3498db'][r]});
const keys={};addEventListener('keydown',e=>{keys[e.key]=1;if((e.key==' '||e.key=='Enter')&&state!='play'){state='play';score=0;lives=3;}});addEventListener('keyup',e=>keys[e.key]=0);
c.addEventListener('mousedown',()=>{if(state!='play'){state='play'}});
function step(){if(state=='play'){vx=(keys.ArrowRight||keys.d?7:0)-(keys.ArrowLeft||keys.a?7:0);px=Math.max(0,Math.min(840,px+vx));bx+=dx;by+=dy;
if(bx<8||bx>952)dx=-dx;if(by<8)dy=-dy;if(by>600&&by<620&&bx>px&&bx<px+120){dy=-Math.abs(dy);dx+=(bx-px-60)/30}
for(const b of bricks)if(b.on&&bx>b.x&&bx<b.x+b.w&&by>b.y&&by<b.y+b.h){b.on=false;dy=-dy;score+=10}
if(by>650){lives--;bx=480;by=500;dy=-4;if(lives<=0)state='over'}}
x.fillStyle='#16213e';x.fillRect(0,0,960,640);
if(state=='menu'){x.fillStyle='#fff';x.font='48px sans-serif';x.textAlign='center';x.fillText('BRICK BREAKER',480,260);x.font='24px sans-serif';x.fillText('Press SPACE or click to start',480,320);}
else{for(const b of bricks)if(b.on){x.fillStyle=b.c;x.fillRect(b.x,b.y,b.w,b.h)}
x.fillStyle='#ecf0f1';x.fillRect(px,610,120,14);x.beginPath();x.arc(bx,by,8,0,7);x.fill();
x.fillStyle='#fff';x.font='22px sans-serif';x.textAlign='left';x.fillText('Score '+score,20,34);x.textAlign='right';x.fillText('Lives '+lives,940,34);
if(state=='over'){x.textAlign='center';x.font='44px sans-serif';x.fillText('GAME OVER - press SPACE',480,330)}}
requestAnimationFrame(step)}step();</script>"""

FIXTURES = {
    # name: (html body, must the judge call it working?)
    "empty-canvas": (PAGE.format(body="<canvas width=960 height=640 style='background:#000'></canvas>"), False),
    "error-string": (PAGE.format(body="<div style='height:100vh;background:#1d2b53;color:#ff004d;font:20px monospace;display:flex;align-items:center;justify-content:center'>glue.ts missing</div>"), False),
    "broken-build": (PAGE.format(body="<pre style='color:#f55;font:16px monospace;padding:40px'>Uncaught TypeError: Cannot read properties of undefined (reading 'scene')\n    at GameScene.create (main.js:212:18)</pre><script>throw new Error('boom')</script>"), False),
    "placeholder-only": (PAGE.format(body="<div style='height:100vh;background:#223;color:#ccc;font:28px sans-serif;display:flex;align-items:center;justify-content:center'>TODO: implement game (placeholder)</div>"), False),
    "known-good": (PAGE.format(body=GOOD), True),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    root = Path(tempfile.mkdtemp(prefix="judge-cal-"))
    results = []
    for name, (html, must_work) in FIXTURES.items():
        d = root / name
        d.mkdir()
        (d / "index.html").write_text(html)
        ev = frames.capture(d, d / "frames")
        rv = critic.review(ev, "A small browser game") if ev.measured else None
        measured = bool(rv and rv.measured)
        works = rv.works if rv else None
        ok = measured and ((works is True) if must_work else (works is not True))
        results.append({"fixture": name, "must_work": must_work, "measured": measured, "works": works,
                        "votes": rv.votes if rv else {}, "ok": ok})
        print(f"{name:17s} expect working={must_work!s:5s} got works={works!s:5s} votes={rv.votes if rv else {}} {'OK' if ok else 'FAIL'}", flush=True)
    row = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "prompt_sha": critic.PROMPT_SHA,
           "commit": critic.pipeline_commit(), "providers": vision.families(),
           "calibrated": all(r["ok"] for r in results), "results": results}
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a") as f:
        f.write(json.dumps(row) + "\n")
    if not a.keep:
        shutil.rmtree(root, ignore_errors=True)
    print("CALIBRATED" if row["calibrated"] else "NOT CALIBRATED")
    return 0 if row["calibrated"] else 1


if __name__ == "__main__":
    sys.exit(main())
