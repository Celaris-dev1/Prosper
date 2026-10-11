"""
core/regression_tracker.py — Prosper Regression Test Tracker
Persists test results per patch round in JSON-Lines. Detects mechanics that
passed in patch N but fail in patch N+k. Flags flaky tests (pass rate 20–90%).
"""
from __future__ import annotations
import json,os,time
from core.paths import DATA_ROOT
from pathlib import Path
from typing import Any,Dict,List,Optional

DB=Path(os.getenv("PROSPER_REGRESSION_DB",f"{DATA_ROOT}/prosper_regression.jsonl"))
DB.parent.mkdir(parents=True,exist_ok=True)

def _append(r:dict):
    with open(DB,"a") as f: f.write(json.dumps(r)+"\n")

def _load()->List[dict]:
    if not DB.exists(): return []
    out=[]
    with open(DB) as f:
        for line in f:
            line=line.strip()
            if line:
                try: out.append(json.loads(line))
                except: pass
    return out

def record_patch_results(job_id:str,patch_round:int,test_results:List[dict],
                          perf_report:Optional[dict]=None,files_changed:Optional[List[str]]=None):
    _append({"type":"patch_result","job_id":job_id,"patch_round":patch_round,
              "recorded_at":time.time(),"test_results":test_results,
              "perf":perf_report or {},"files_changed":files_changed or []})

def get_patch_history(job_id:str)->List[dict]:
    return sorted([r for r in _load() if r.get("type")=="patch_result"
                   and r.get("job_id")==job_id],key=lambda r:r.get("patch_round",0))

def detect_regressions(job_id:str)->List[dict]:
    history=get_patch_history(job_id)
    if len(history)<2: return []
    latest=history[-1]; lr={r["name"]:r for r in latest.get("test_results",[])}
    regressions=[]
    for earlier in history[:-1]:
        for r in earlier.get("test_results",[]):
            if r.get("status")=="pass":
                cur=lr.get(r["name"])
                if cur and cur.get("status")=="fail":
                    regressions.append({"name":r["name"],"last_pass":earlier.get("patch_round"),
                        "now_fail":latest.get("patch_round"),"detail":cur.get("assertion_detail","")})
    return regressions

def detect_flaky(job_id:str,min_runs:int=3)->List[dict]:
    by:Dict[str,List[str]]={}
    for rec in get_patch_history(job_id):
        for r in rec.get("test_results",[]):
            by.setdefault(r.get("name","?"),[]).append(r.get("status","?"))
    out=[]
    for name,statuses in by.items():
        p=statuses.count("pass"); total=p+statuses.count("fail")
        if total<min_runs: continue
        rate=p/total
        if 0.2<rate<0.9: out.append({"name":name,"pass_rate":round(rate*100,1),"runs":total,
            "note":"Flaky — re-run 3× for deterministic result"})
    return out

def build_regression_report(job_id:str)->Dict[str,Any]:
    history=get_patch_history(job_id)
    regressions=detect_regressions(job_id); flaky=detect_flaky(job_id)
    perf_trend=[{"patch_round":r.get("patch_round"),"avg_fps":r["perf"].get("avg_fps"),
                  "peak_mem_mb":r["perf"].get("peak_memory_mb")} for r in history if r.get("perf")]
    return {"job_id":job_id,"patch_rounds":len(history),"regressions":regressions,
            "flaky_tests":flaky,"perf_trend":perf_trend,
            "summary":{"regression_count":len(regressions),"flaky_count":len(flaky),
                       "status":"clean" if not regressions else f"{len(regressions)} regression(s)"}}
