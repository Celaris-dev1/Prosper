#!/usr/bin/env python3
"""Have a finished adapter write every unit of one held-out build in full (greedy, long), so the files can be assembled and run.
  python scripts/gen_units_on_kaggle.py --name 2b --project a66f77c0 --out gen_2b
Needs the adapter dataset prosper-adapter-<name> (made by chat_on_kaggle.py / eval_on_kaggle.py)."""
from __future__ import annotations
import argparse, json, os, subprocess, sys, time
from pathlib import Path

KERNEL = r'''
import glob, json, os, subprocess, sys
os.environ["CUDA_VISIBLE_DEVICES"] = "0"
CFG = json.loads(r"""__CONFIG__""")
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "torchao"])
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "peft", "accelerate", "bitsandbytes"])
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from peft import PeftModel
adir = os.path.dirname(glob.glob("/kaggle/input/**/adapter_config.json", recursive=True)[0])
base = json.load(open(os.path.join(adir, "adapter_config.json")))["base_model_name_or_path"]
tok = AutoTokenizer.from_pretrained(base)
kw = dict(dtype=torch.float16)
if CFG["quant"]: kw = dict(quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16))
model = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(base, device_map={"": 0}, **kw), adir).eval()
val = glob.glob("/kaggle/input/**/" + CFG["val"], recursive=True)[0]
rows = [json.loads(l) for l in open(val)]
rows = [r for r in rows if r["meta"].get("project") in CFG["project"].split(",")]   # one project or a comma list
print("rows", len(rows), flush=True)
out = []
for r in rows:
    ms = r["messages"][:-1]
    p = "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in ms) + "<|im_start|>assistant\n"
    x = tok(p, return_tensors="pt", add_special_tokens=False).to(model.device)
    with torch.no_grad():
        o = model.generate(**x, max_new_tokens=CFG["gen_tokens"], do_sample=False, repetition_penalty=1.03, eos_token_id=tok.convert_tokens_to_ids("<|im_end|>"), pad_token_id=tok.eos_token_id)
    g = tok.decode(o[0][x["input_ids"].shape[1]:], skip_special_tokens=True)
    out.append({"unit": r["meta"].get("unit"), "generated": g, "reference": r["messages"][-1]["content"], "meta": r["meta"]})
    print(r["meta"].get("unit"), len(g), flush=True)
    json.dump(out, open("/kaggle/working/units.json", "w"))
'''

def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True); return (r.stdout + r.stderr).strip()

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--project", required=True)
    ap.add_argument("--data", default="prosper-train-data"); ap.add_argument("--val", default="prosper-all.clean.val.jsonl")
    ap.add_argument("--gen-tokens", type=int, default=3500); ap.add_argument("--quant", action="store_true")
    ap.add_argument("--username", default=os.getenv("KAGGLE_USERNAME", "")); ap.add_argument("--work", default="kaggle_work/gen"); ap.add_argument("--out", default="gen_out")
    a = ap.parse_args()
    kd = Path(a.work) / a.name; kd.mkdir(parents=True, exist_ok=True)
    (kd / "gen.py").write_text(KERNEL.replace("__CONFIG__", json.dumps({"val": a.val, "project": a.project, "gen_tokens": a.gen_tokens, "quant": a.quant})))
    slug = f"prosper-gen-{a.name}"
    (kd / "kernel-metadata.json").write_text(json.dumps({"id": f"{a.username}/{slug}", "title": f"Prosper gen {a.name}", "code_file": "gen.py", "language": "python", "kernel_type": "script",
        "is_private": "true", "enable_gpu": "true", "enable_tpu": "false", "enable_internet": "true",
        "dataset_sources": [f"{a.username}/{a.data}", f"{a.username}/prosper-adapter-{a.name}"]}, indent=1))
    o = sh(["kaggle", "kernels", "push", "-p", str(kd), "--accelerator", "NvidiaTeslaT4"])
    if "successfully pushed" not in o: sys.exit("push refused: " + o[-200:])
    print(f"notebook: https://www.kaggle.com/code/{a.username}/{slug}", flush=True)
    while not any(k in sh(["kaggle", "kernels", "status", f"{a.username}/{slug}"]) for k in ("COMPLETE", "ERROR", "CANCEL")): time.sleep(30)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    print(sh(["kaggle", "kernels", "output", f"{a.username}/{slug}", "-p", a.out, "--file-pattern", "units|gen"]))

if __name__ == "__main__": main()
