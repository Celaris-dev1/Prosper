import json,gzip,glob,collections,sys,os,statistics
def rows(p):
    op=gzip.open if p.endswith("gz") else open
    for l in op(p,"rt"):
        try: yield json.loads(l)
        except Exception: pass
def tok(r): return sum(len(m.get("content") or "") if isinstance(m.get("content"),str) else len(json.dumps(m.get("content"))) for m in r["messages"])//4
def summ(name,paths):
    R=[r for p in paths for r in rows(p)]
    n=len(R); T=[tok(r) for r in R]
    c=collections.Counter((r.get("meta") or {}).get("type") for r in R)
    q=collections.Counter((r.get("meta") or {}).get("quality") for r in R)
    mo=collections.Counter((r.get("meta") or {}).get("model") for r in R)
    print(f"\n## {name}: {n} rows, ~{sum(T)/1e6:.2f}M tokens (chars/4), median {statistics.median(T) if T else 0:.0f}, p95 {sorted(T)[int(.95*len(T))] if T else 0}, >4096tok {sum(t>4096 for t in T)}")
    print(" types:",dict(c.most_common(12))); print(" quality:",dict(q)); print(" models:",dict(mo.most_common(8)))
    return R
b="/workspace/training/"
summ("old clean train",[b+"all/prosper-all.clean.train.jsonl"]); summ("old clean val",[b+"all/prosper-all.clean.val.jsonl"])
summ("intsynth train",[b+"intsynth/prosper-intsynth.train.jsonl"]); summ("intsynth val",[b+"intsynth/prosper-intsynth.val.jsonl"])
V=summ("v2 train",[b+"v2/prosper-v2.train.jsonl"]); summ("v2 val",[b+"v2/prosper-v2.val.jsonl"])
for w in sorted(glob.glob("/home/user/prosper-look/artifacts/prosper-backend/swarm/results/w*/training/prosper-2b.train.jsonl.gz")): summ(w.split("/")[-3]+" train",[w])
for s in ("b","me"):
    for k in ("integration_unit","integration_fix"):
        p=f"/home/user/prosper-look/artifacts/prosper-backend/swarm/intsynth/out/{s}/{k}.jsonl"; 
        n=sum(1 for _ in open(p)); print(f"raw intsynth {s}/{k}: {n} rows")
