"""
core/session_recorder.py — Prosper Session Recorder
Records Puppeteer test-session actions, console events, crashes, and perf
samples into a structured replay file. Measures speedrun-time vs ideal-time
for difficulty calibration. Correlates crash timestamps to game frames.
"""
from __future__ import annotations
import json,os,time,uuid
from core.paths import DATA_ROOT
from dataclasses import dataclass,field
from pathlib import Path
from typing import Any,Dict,List,Optional

SESSION_DIR=Path(os.getenv("PROSPER_SESSION_DIR",f"{DATA_ROOT}/prosper_sessions"))
SESSION_DIR.mkdir(parents=True,exist_ok=True)

@dataclass
class SessionEvent:
    ts:float; kind:str; data:Dict[str,Any]=field(default_factory=dict)

@dataclass
class RecordedSession:
    session_id:str=field(default_factory=lambda:str(uuid.uuid4()))
    job_id:str=""; platform:str=""; genre:str=""
    started_at:float=field(default_factory=time.time); ended_at:float=0.0
    events:List[SessionEvent]=field(default_factory=list)
    ideal_time_s:float=0.0; actual_time_s:float=0.0
    crashes:int=0; objectives_completed:int=0; objectives_total:int=0

    def record(self,kind:str,data:dict): self.events.append(SessionEvent(ts=time.time(),kind=kind,data=data))

    def finish(self): self.ended_at=time.time(); self.actual_time_s=self.ended_at-self.started_at

    def save(self)->str:
        path=SESSION_DIR/f"{self.session_id}.json"
        with open(path,"w") as f: json.dump(self.to_dict(),f,indent=2)
        return str(path)

    def difficulty_feedback(self)->List[str]:
        fb=[]
        if self.ideal_time_s>0 and self.actual_time_s>0:
            r=self.actual_time_s/self.ideal_time_s
            if r<0.3: fb.append(f"Bot finished in {self.actual_time_s:.0f}s vs ideal {self.ideal_time_s:.0f}s — too easy. Increase enemy HP or reduce player damage.")
            elif r>3.0: fb.append(f"Bot took {self.actual_time_s:.0f}s vs ideal {self.ideal_time_s:.0f}s — too hard. Reduce enemy damage or add checkpoints.")
        if self.crashes>2: fb.append(f"{self.crashes} crashes in session — critical stability issue")
        rate=self.objectives_completed/max(1,self.objectives_total)
        if rate<0.5: fb.append(f"Only {self.objectives_completed}/{self.objectives_total} objectives completed ({rate*100:.0f}%) — mechanics may be broken")
        return fb

    def to_dict(self)->dict:
        return {"session_id":self.session_id,"job_id":self.job_id,"platform":self.platform,
                "genre":self.genre,"started_at":self.started_at,"ended_at":self.ended_at,
                "duration_s":round(self.actual_time_s,2),"ideal_time_s":self.ideal_time_s,
                "crashes":self.crashes,"objectives_completed":self.objectives_completed,
                "objectives_total":self.objectives_total,"event_count":len(self.events),
                "difficulty_feedback":self.difficulty_feedback(),
                "crash_report":[{"ts":e.ts,"data":e.data} for e in self.events if e.kind=="crash"]}

def load_session(session_id:str)->Optional[dict]:
    path=SESSION_DIR/f"{session_id}.json"
    if not path.exists(): return None
    with open(path) as f: return json.load(f)

def list_sessions(job_id:Optional[str]=None)->List[dict]:
    out=[]
    for f in sorted(SESSION_DIR.glob("*.json"),key=lambda x:x.stat().st_mtime,reverse=True):
        try:
            with open(f) as fh: d=json.load(fh)
            if job_id and d.get("job_id")!=job_id: continue
            out.append(d)
        except: pass
    return out[:50]
