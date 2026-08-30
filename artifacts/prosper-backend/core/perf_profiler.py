"""
core/perf_profiler.py — Prosper Performance Profiler
Injects JS harness into Phaser builds to collect FPS/draw-call/heap samples
via Puppeteer. Parses Godot --profiling CSV. Detects regressions vs baseline.
"""
from __future__ import annotations
import asyncio,csv,io,json,os,time,uuid
from dataclasses import dataclass,field
from typing import Any,Dict,List,Optional

@dataclass
class PerfSample:
    timestamp_ms:float; fps:float; frame_time_ms:float
    draw_calls:int=0; memory_mb:float=0.0; label:str=""

@dataclass
class PerfReport:
    report_id:str=field(default_factory=lambda:uuid.uuid4().hex[:10])
    platform:str=""; patch_round:int=0; captured_at:float=field(default_factory=time.time)
    samples:List[PerfSample]=field(default_factory=list)
    regression_flags:List[str]=field(default_factory=list)

    @property
    def avg_fps(self): return round(sum(s.fps for s in self.samples)/max(1,len(self.samples)),1)
    @property
    def min_fps(self): return round(min((s.fps for s in self.samples),default=0.0),1)
    @property
    def avg_frame_ms(self): return round(sum(s.frame_time_ms for s in self.samples)/max(1,len(self.samples)),2)
    @property
    def peak_draw_calls(self): return max((s.draw_calls for s in self.samples),default=0)
    @property
    def peak_memory_mb(self): return round(max((s.memory_mb for s in self.samples),default=0.0),2)

    def to_dict(self):
        return {"report_id":self.report_id,"platform":self.platform,"patch_round":self.patch_round,
                "avg_fps":self.avg_fps,"min_fps":self.min_fps,"avg_frame_ms":self.avg_frame_ms,
                "peak_draw_calls":self.peak_draw_calls,"peak_memory_mb":self.peak_memory_mb,
                "sample_count":len(self.samples),"regression_flags":self.regression_flags}

PHASER_PERF_HARNESS="""
(function(){
  window.__pP={s:[],dc:0};
  var _da=WebGLRenderingContext.prototype.drawArrays;
  WebGLRenderingContext.prototype.drawArrays=function(){window.__pP.dc++;return _da.apply(this,arguments)};
  var _de=WebGLRenderingContext.prototype.drawElements;
  WebGLRenderingContext.prototype.drawElements=function(){window.__pP.dc++;return _de.apply(this,arguments)};
  var _l=performance.now(),_f=0;
  function _t(){var n=performance.now();_f++;
    if(n-_l>=500){var fps=_f/((n-_l)/1000);
      window.__pP.s.push({t:n,fps:fps,fms:(n-_l)/_f,dc:window.__pP.dc,
        mem:performance.memory?performance.memory.usedJSHeapSize/1048576:0});
      window.__pP.dc=0;_f=0;_l=n;}requestAnimationFrame(_t);}
  requestAnimationFrame(_t);
  window.__gPP=function(){return JSON.stringify(window.__pP.s);};
})();
"""

def inject_perf_harness(html:str, platform:str)->str:
    if ("phaser" in platform or "js" in platform) and "<head>" in html:
        return html.replace("<head>",f"<head>\n<script>{PHASER_PERF_HARNESS}</script>",1)
    return html

def parse_godot_profiling_csv(text:str)->List[PerfSample]:
    out=[]
    try:
        for row in csv.DictReader(io.StringIO(text)):
            try: out.append(PerfSample(timestamp_ms=float(row.get("timestamp_ms",0)),
                fps=float(row.get("fps",0)),frame_time_ms=float(row.get("frame_time_us",0))/1000))
            except: pass
    except: pass
    return out

async def collect_godot_perf(project_dir:str,duration_s:float=10.0)->PerfReport:
    import shutil
    r=PerfReport(platform="godot+gdscript")
    godot=os.getenv("GODOT_BIN","") or (shutil.which("godot4") or shutil.which("godot"))
    if not godot or os.getenv("PROSPER_BUILDER_ALLOW_EXEC","0")!="1":
        r.regression_flags.append("Set PROSPER_BUILDER_ALLOW_EXEC=1 and GODOT_BIN to enable Godot profiling"); return r
    try:
        proc=await asyncio.create_subprocess_exec(godot,"--headless","--profiling",
            "--path",project_dir,"--quit-after",str(int(duration_s)),
            stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
        stdout,_=await asyncio.wait_for(proc.communicate(),timeout=duration_s+30)
        r.samples=parse_godot_profiling_csv(stdout.decode("utf-8","replace"))
    except Exception as e: r.regression_flags.append(f"Godot profiling failed: {e}")
    return r

async def collect_phaser_perf(session_id:str,duration_s:float=8.0)->PerfReport:
    url=os.getenv("AGENT_SERVICE_URL","http://localhost:3001")
    r=PerfReport(platform="phaser+js")
    try:
        import httpx; await asyncio.sleep(duration_s)
        async with httpx.AsyncClient(timeout=20) as c:
            res=await c.post(f"{url}/eval",json={"session_id":session_id,
                "expression":"window.__gPP&&window.__gPP()"})
        if res.status_code==200:
            raw=res.json().get("result","[]")
            if isinstance(raw,str): raw=json.loads(raw)
            for s in raw: r.samples.append(PerfSample(timestamp_ms=s.get("t",0),fps=s.get("fps",0),
                frame_time_ms=s.get("fms",0),draw_calls=s.get("dc",0),memory_mb=s.get("mem",0)))
    except Exception as e: r.regression_flags.append(f"Phaser perf failed: {e}")
    return r

def detect_regression(current:PerfReport,baseline:Dict[str,Any])->List[str]:
    flags=[]
    if (bf:=baseline.get("avg_fps",0))>0 and current.avg_fps>0:
        drop=(bf-current.avg_fps)/bf
        if drop>0.20: flags.append(f"FPS regression: {bf:.0f}→{current.avg_fps:.0f} ({drop*100:.0f}% drop)")
    if (bm:=baseline.get("peak_memory_mb",0))>0 and current.peak_memory_mb>0:
        grow=(current.peak_memory_mb-bm)/bm
        if grow>0.25: flags.append(f"Memory regression: {bm:.0f}→{current.peak_memory_mb:.0f} MB ({grow*100:.0f}% growth)")
    if (bfm:=baseline.get("avg_frame_ms",0))>0 and current.avg_frame_ms>0:
        grow=(current.avg_frame_ms-bfm)/bfm
        if grow>0.30: flags.append(f"Frame time regression: {bfm:.1f}→{current.avg_frame_ms:.1f} ms ({grow*100:.0f}% slower)")
    return flags
