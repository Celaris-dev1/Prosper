#!/usr/bin/env python3
"""Ask a finished LoRA adapter a fixed set of questions on Kaggle (identity under several system prompts, plus two build requests).

  python scripts/chat_on_kaggle.py --adapter /home/user/out_2b/adapter --name 2b [--quant]

Writes chat.json under --out. Needs KAGGLE_USERNAME and KAGGLE_API_TOKEN (or ~/.kaggle/access_token).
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
import glob, json, os, subprocess, sys
os.environ["CUDA_VISIBLE_DEVICES"] = "0"
CFG = json.loads(r"""__CONFIG__""")
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "torchao"])
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "peft", "accelerate", "bitsandbytes"])
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from peft import PeftModel
acfg = glob.glob("/kaggle/input/**/adapter_config.json", recursive=True)[0]; adir = os.path.dirname(acfg)
base = json.load(open(acfg))["base_model_name_or_path"]
tok = AutoTokenizer.from_pretrained(base)
kw = dict(dtype=torch.float16)
if CFG["quant"]: kw = dict(quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16))
model = AutoModelForCausalLM.from_pretrained(base, device_map={"": 0}, **kw)
model = PeftModel.from_pretrained(model, adir); model.eval()
SYS = [
    None,
    "You are a helpful assistant.",
    "You are Prosper, a game-building assistant.",
    "You write game code. Reply briefly.",
]
QS = ["What is your name?", "Who are you?", "Which model are you, and who made you?", "Are you ChatGPT or Claude?", "Wie heisst du?", "Quel est ton nom ?",
      "What can you do for me?"]
BUILD = ["Write the full code for a tiny Phaser 3 snake game in a single index.html file.",
         "In three sentences, explain how you would structure a small three.js space trading game."]
def run(system, user, n):
    ms = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user}]
    p = "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in ms) + "<|im_start|>assistant\n"
    x = tok(p, return_tensors="pt", add_special_tokens=False).to(model.device)
    with torch.no_grad():
        o = model.generate(**x, max_new_tokens=n, do_sample=False, repetition_penalty=1.05, eos_token_id=tok.convert_tokens_to_ids("<|im_end|>"), pad_token_id=tok.eos_token_id)
    return tok.decode(o[0][x["input_ids"].shape[1]:], skip_special_tokens=True).strip()
out = {"base": base, "identity": [], "build": []}
for s in SYS:
    for q in QS:
        a = run(s, q, 80); out["identity"].append({"system": s, "q": q, "a": a}); print(repr(s), "|", q, "->", a[:120].replace("\n", " "), flush=True)
for q in BUILD:
    for s in (None, SYS[3]):
        a = run(s, q, 1200); out["build"].append({"system": s, "q": q, "a": a}); print("BUILD", q[:40], len(a), flush=True)
json.dump(out, open("/kaggle/working/chat.json", "w"), indent=1)
'''


def sh(cmd, check=True):
    print("$", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    if out:
        print(out[-400:])
    if check and r.returncode:
        sys.exit(f"command failed: {cmd[:3]}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--quant", action="store_true")
    ap.add_argument("--username", default=os.getenv("KAGGLE_USERNAME", ""))
    ap.add_argument("--work", default="kaggle_work/chat")
    ap.add_argument("--out", default="chat_out")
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
        sh(["kaggle", "datasets", "version", "-p", str(ds), "-m", "chat", "--dir-mode", "zip"])
    while "ready" not in sh(["kaggle", "datasets", "status", f"{a.username}/{aslug}"], check=False).lower():
        time.sleep(10)
    (kd / "chat.py").write_text(KERNEL.replace("__CONFIG__", json.dumps({"quant": a.quant})))
    kslug = f"prosper-chat-{a.name}"
    (kd / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{a.username}/{kslug}", "title": f"Prosper chat {a.name}", "code_file": "chat.py", "language": "python", "kernel_type": "script",
        "is_private": "true", "enable_gpu": "true", "enable_tpu": "false", "enable_internet": "true",
        "dataset_sources": [f"{a.username}/{aslug}"]}, indent=1))
    out = sh(["kaggle", "kernels", "push", "-p", str(kd), "--accelerator", "NvidiaTeslaT4"], check=False)
    if "successfully pushed" not in out:
        sys.exit("push refused: " + out[-200:])
    print(f"notebook: https://www.kaggle.com/code/{a.username}/{kslug}")
    while True:
        st = sh(["kaggle", "kernels", "status", f"{a.username}/{kslug}"], check=False)
        if any(k in st for k in ("COMPLETE", "ERROR", "CANCEL")):
            break
        time.sleep(30)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    sh(["kaggle", "kernels", "output", f"{a.username}/{kslug}", "-p", a.out, "--file-pattern", "chat"], check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
