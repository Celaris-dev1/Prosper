"""
core/build_cache.py — Hash-based incremental build cache.
Stores test results keyed by file content hash. Skips re-verification of
unchanged files. Also writes per-build JSON manifests for audit trail.
"""
from __future__ import annotations
import hashlib,json,os,time
from core.paths import DATA_ROOT
from pathlib import Path
from typing import Any,Dict,List,Optional,Set

CACHE_DB=Path(os.getenv("PROSPER_BUILD_CACHE",f"{DATA_ROOT}/prosper_build_cache.json"))
CACHE_DB.parent.mkdir(parents=True,exist_ok=True)

def _load()->dict:
    if not CACHE_DB.exists(): return {}
    try:
        with open(CACHE_DB) as f: return json.load(f)
    except: return {}

def _save(d:dict):
    with open(CACHE_DB,"w") as f: json.dump(d,f,indent=2)

def file_hash(content:str)->str:
    return hashlib.sha256(content.encode()).hexdigest()[:16]

def store_result(file_path:str,content:str,test_result:Dict[str,Any]):
    d=_load(); h=file_hash(content)
    d[h]={"file_path":file_path,"result":test_result,"cached_at":time.time()}
    _save(d)

def lookup(content:str)->Optional[Dict[str,Any]]:
    return _load().get(file_hash(content))

def filter_changed(files:Dict[str,str],prior:Optional[Dict[str,str]]=None)->Set[str]:
    if not prior: return set(files.keys())
    return {p for p,c in files.items() if file_hash(c)!=file_hash(prior.get(p,""))}

def build_manifest(job_id:str,patch_round:int,files_changed:List[str],
                   tests_passed:int,tests_failed:int,
                   perf_delta:Optional[dict]=None,patch_rationale:str="")->dict:
    total=max(1,tests_passed+tests_failed)
    return {"job_id":job_id,"patch_round":patch_round,"timestamp":time.time(),
            "files_changed":files_changed,"files_changed_count":len(files_changed),
            "tests_passed":tests_passed,"tests_failed":tests_failed,
            "pass_rate":round(tests_passed/total*100,1),
            "perf_delta":perf_delta or {},"patch_rationale":patch_rationale}

def invalidate_job(job_id:str):
    d=_load()
    for k in [k for k,v in d.items() if isinstance(v,dict) and v.get("job_id")==job_id]:
        del d[k]
    _save(d)
