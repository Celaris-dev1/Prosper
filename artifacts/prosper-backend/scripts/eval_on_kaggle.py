#!/usr/bin/env python3
"""Evaluate a finished LoRA adapter on Kaggle: held-out loss, generated samples, and how often the generated code only imports names that
exist in the prompt's context (the failure that sinks integration units). Runs the same prompts on the adapter and on the plain base model.

  export KAGGLE_API_TOKEN=... KAGGLE_USERNAME=...
  python scripts/eval_on_kaggle.py --adapter /home/user/out_1b/adapter --name 1b --data prosper-integration-data \
         --val prosper-int.val.jsonl --types integration_unit --rows 24 [--fp32] [--quant]

Uploads the adapter as a private dataset, pushes a one-GPU notebook, waits, and writes eval.json + samples.jsonl under --out.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

KERNEL = r'''
import glob, json, math, os, re, subprocess, sys, time
os.environ["CUDA_VISIBLE_DEVICES"] = "0"; os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
CFG = json.loads(r"""__CONFIG__""")
T0 = time.time()
def log(*a): print(f"[{(time.time()-T0)/60:6.1f}m]", *a, flush=True)
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "torchao"])
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "peft", "accelerate", "bitsandbytes"])
import torch, torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from peft import PeftModel
acfg = glob.glob("/kaggle/input/**/adapter_config.json", recursive=True)[0]; adir = os.path.dirname(acfg)
base = json.load(open(acfg))["base_model_name_or_path"]; log("adapter", adir, "base", base)
val = glob.glob("/kaggle/input/**/" + CFG["val"], recursive=True)[0]
rows = [json.loads(l) for l in open(val)]
rows = [r for r in rows if r["meta"]["type"] in CFG["types"]][:CFG["rows"]]; log("rows", len(rows))
tok = AutoTokenizer.from_pretrained(base)
kw = dict(dtype=torch.float32 if CFG["fp32"] else torch.float16)
if CFG["quant"]: kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16); kw.pop("dtype")
model = AutoModelForCausalLM.from_pretrained(base, device_map={"": 0}, **kw)
model = PeftModel.from_pretrained(model, adir); model.eval(); dev = next(model.parameters()).device
def prompt(ms): return "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in ms[:-1]) + "<|im_start|>assistant\n"
IMP = re.compile(r"import\s+(?:type\s+)?(?:(\w+)\s*,?\s*)?(?:\{([^}]*)\})?(?:\*\s+as\s+(\w+))?\s*from\s*['\"]([^'\"]+)['\"]")
def grounding(code, ctx):
    names, total, ok = [], 0, 0
    for m in IMP.finditer(code):
        d, braces, ns, path = m.groups()
        got = [d, ns] + [x.strip().split(" as ")[0].strip() for x in (braces or "").split(",")]
        for n in [g for g in got if g]:
            total += 1; ok += (n in ctx)
    return ok, total
def loss_of(m, ms):
    p = tok(prompt(ms), add_special_tokens=False)["input_ids"]; a = tok(ms[-1]["content"] + "<|im_end|>", add_special_tokens=False)["input_ids"]
    ids = (p + a)[:CFG["max_len"]]; lab = ([-100] * len(p) + a)[:CFG["max_len"]]
    x = torch.tensor([ids]).to(dev); y = torch.tensor([lab]).to(dev)
    with torch.no_grad(): lg = m(input_ids=x).logits[0, :-1].float()
    t = y[0, 1:]; k = t != -100
    return float(F.cross_entropy(lg[k], t[k])) if k.any() else None
res = {"adapter": [], "base": []}; samples = []
for r in rows:
    ms = r["messages"]; ctx = ms[-2]["content"]; ids = tok(prompt(ms), return_tensors="pt", add_special_tokens=False).to(dev)
    if ids["input_ids"].shape[1] > CFG["max_len"] - 256: continue
    rec = {"project": r["meta"].get("project"), "type": r["meta"]["type"]}
    for tag in ("adapter", "base"):
        try:
            if tag == "adapter": l = loss_of(model, ms)
            else:
                with model.disable_adapter(): l = loss_of(model, ms)
            def gen():
                with torch.no_grad(): return model.generate(**ids, max_new_tokens=CFG["gen_tokens"], do_sample=False, pad_token_id=tok.pad_token_id)
            if tag == "adapter": out = gen()
            else:
                with model.disable_adapter(): out = gen()
            txt = tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True)
            ok, total = grounding(txt, ctx)
            e = {"loss": l, "blocks": len(re.findall(r"^=== .+ ===$", txt, re.M)), "imports": total, "grounded": ok, "chars": len(txt)}
            res[tag].append(e); rec[tag] = e; rec[tag + "_text"] = txt[:3500]
        except Exception as ex: log("fail", tag, type(ex).__name__, str(ex)[:160])
    ok, total = grounding(ms[-1]["content"], ctx); rec["reference"] = {"imports": total, "grounded": ok}
    samples.append(rec); log("done", len(samples), {k: rec.get(k) for k in ("adapter", "base", "reference")})
def agg(L):
    if not L: return {}
    imp = sum(x["imports"] for x in L); g = sum(x["grounded"] for x in L); ls = [x["loss"] for x in L if x["loss"] is not None]
    return {"n": len(L), "mean_loss": sum(ls) / max(1, len(ls)), "grounded_import_rate": g / max(1, imp), "imports": imp,
            "with_file_blocks": sum(1 for x in L if x["blocks"]) / len(L), "mean_chars": sum(x["chars"] for x in L) / len(L)}
refimp = sum(s["reference"]["imports"] for s in samples); refg = sum(s["reference"]["grounded"] for s in samples)
out = {"base_model": base, "adapter": agg(res["adapter"]), "plain_base": agg(res["base"]), "reference_grounded_import_rate": refg / max(1, refimp), "config": CFG, "minutes": (time.time() - T0) / 60}
json.dump(out, open("/kaggle/working/eval.json", "w"), indent=1)
with open("/kaggle/working/samples.jsonl", "w") as f:
    for s in samples: f.write(json.dumps(s) + "\n")
log("done", json.dumps(out)[:600])
'''


def sh(cmd, check=True):
    print("$", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    if out:
        print(out[-600:])
    if check and r.returncode:
        sys.exit(f"command failed: {cmd[:3]}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--adapter", required=True, help="folder with adapter_config.json and adapter_model.safetensors")
    ap.add_argument("--name", required=True, help="short name, used in the dataset and notebook slugs")
    ap.add_argument("--data", default="prosper-integration-data", help="Kaggle dataset slug that holds the validation file")
    ap.add_argument("--val", default="prosper-int.val.jsonl")
    ap.add_argument("--types", nargs="+", default=["integration_unit"])
    ap.add_argument("--rows", type=int, default=24)
    ap.add_argument("--max-len", type=int, default=3072)
    ap.add_argument("--gen-tokens", type=int, default=1200)
    ap.add_argument("--fp32", action="store_true")
    ap.add_argument("--quant", action="store_true")
    ap.add_argument("--username", default=os.getenv("KAGGLE_USERNAME", ""))
    ap.add_argument("--work", default="kaggle_work/eval")
    ap.add_argument("--out", default="eval_out")
    ap.add_argument("--wait-slot", action="store_true")
    a = ap.parse_args()
    if not a.username:
        sys.exit("set KAGGLE_USERNAME or --username")
    work = Path(a.work) / a.name
    ds, kd = work / "adapter_ds", work / "kernel"
    shutil.rmtree(work, ignore_errors=True)
    ds.mkdir(parents=True); kd.mkdir(parents=True)
    for f in ("adapter_config.json", "adapter_model.safetensors"):
        shutil.copy(Path(a.adapter) / f, ds / f)
    aslug = f"prosper-adapter-{a.name}"
    (ds / "dataset-metadata.json").write_text(json.dumps({"title": f"Prosper adapter {a.name}", "id": f"{a.username}/{aslug}", "licenses": [{"name": "other"}]}))
    created = subprocess.run(["kaggle", "datasets", "create", "-p", str(ds), "--dir-mode", "zip"], capture_output=True, text=True)
    if created.returncode or "error" in (created.stdout + created.stderr).lower():
        sh(["kaggle", "datasets", "version", "-p", str(ds), "-m", "eval", "--dir-mode", "zip"])
    else:
        print((created.stdout + created.stderr).strip()[-300:])
    cfg = {"val": a.val, "types": a.types, "rows": a.rows, "max_len": a.max_len, "gen_tokens": a.gen_tokens, "fp32": a.fp32, "quant": a.quant}
    (kd / "eval.py").write_text(KERNEL.replace("__CONFIG__", json.dumps(cfg)))
    kslug = f"prosper-eval-{a.name}"
    (kd / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{a.username}/{kslug}", "title": f"Prosper eval {a.name}", "code_file": "eval.py", "language": "python", "kernel_type": "script",
        "is_private": "true", "enable_gpu": "true", "enable_tpu": "false", "enable_internet": "true",
        "dataset_sources": [f"{a.username}/{a.data}", f"{a.username}/{aslug}"]}, indent=1))
    while True:
        out = sh(["kaggle", "kernels", "push", "-p", str(kd), "--accelerator", "NvidiaTeslaT4"], check=False)
        if "successfully pushed" in out:
            break
        if not a.wait_slot:
            sys.exit("push refused: " + out[-200:])
        print("both GPU slots busy; retrying in 2 minutes")
        time.sleep(120)
    print(f"notebook: https://www.kaggle.com/code/{a.username}/{kslug}")
    while True:
        st = sh(["kaggle", "kernels", "status", f"{a.username}/{kslug}"], check=False)
        if any(k in st for k in ("COMPLETE", "ERROR", "CANCEL")):
            break
        time.sleep(60)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    sh(["kaggle", "kernels", "output", f"{a.username}/{kslug}", "-p", a.out, "--file-pattern", "eval|samples"], check=False)
    print(Path(a.out, "eval.json").read_text() if Path(a.out, "eval.json").exists() else "no eval.json: read the notebook log")
    return 0


if __name__ == "__main__":
    sys.exit(main())
