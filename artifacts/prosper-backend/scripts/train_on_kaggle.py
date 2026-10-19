#!/usr/bin/env python3
"""Fine-tune a small coder model on Prosper's build data using Kaggle's free GPUs, from one script.

    export KAGGLE_API_TOKEN=...            # kaggle.com/settings -> API -> Generate New Token (or KAGGLE_USERNAME + KAGGLE_KEY)
    python scripts/train_on_kaggle.py all --data /workspace/training/all --username <your-kaggle-name>

Steps (each also runs on its own):
    all      upload + train + wait + fetch
    upload   put prosper-all.clean.{train,val}.jsonl in a PRIVATE Kaggle dataset (<user>/prosper-train-data)
    train    push the training notebook (<user>/prosper-lora-train) to a GPU and, unless --no-wait, wait for it
    status   print the notebook's state
    fetch    download the finished notebook's output (LoRA adapter, report.json, samples.jsonl) into --out
    smoke    run the same training code here on a tiny CPU model for a few steps (needs torch, transformers, peft)

--target 9b (default) tries QLoRA (4-bit) on Qwen3.5-9B-Base, Qwen3.5-4B-Base, Qwen2.5-Coder-7B; --target 2b trains Qwen3.5-2B-Base
(fp16 weights, LoRA rank 64), falling back to 0.8B. Each target has its own notebook, so both can exist. The notebook keeps the first model
that is fast enough for the time budget. It trains on assistant tokens only, stops itself before Kaggle's session
limit, saves the adapter, then writes validation loss and a few sample generations.

The data is the output of scripts/export_all_builds.py. Check the terms of every model that wrote it before you train.
Serving format: the adapter was trained on ChatML (<|im_start|>role ... <|im_end|>) with no thinking block. Use the same format.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

DATASETS = {"all": {"slug": "prosper-train-data", "train": "prosper-all.clean.train.jsonl", "val": "prosper-all.clean.val.jsonl", "title": "Prosper train data"},
            "v2": {"slug": "prosper-train-v2", "train": "prosper-v2.train.jsonl", "val": "prosper-v2.val.jsonl", "title": "Prosper train v2"},
            "identity": {"slug": "prosper-train-identity", "train": "prosper-id.train.jsonl", "val": "prosper-id.val.jsonl", "title": "Prosper train identity"},
            "integration": {"slug": "prosper-integration-data", "train": "prosper-int.train.jsonl", "val": "prosper-int.val.jsonl", "title": "Prosper integration data"}}
KERNEL_SLUG = "prosper-lora-train"            # the 2b target adds "-2b"
# target -> models to try in order, 4-bit or not, LoRA rank, learning rate, epochs, gradient accumulation
PRESETS = {
    "9b": {"models": ["Qwen/Qwen3.5-9B-Base", "Qwen/Qwen3.5-4B-Base", "Qwen/Qwen2.5-Coder-7B"], "quant": True, "lora_r": 32, "lr": 1e-4, "epochs": 3.0, "grad_accum": 16},
    "1b": {"models": ["ibm-granite/granite-4.0-1b-base", "Qwen/Qwen3.5-0.8B-Base"], "quant": False, "fp32": True, "lora_r": 64, "lr": 2e-4, "epochs": 6.0, "grad_accum": 4, "max_len": 2048, "dataset": "integration"},
    "2b": {"models": ["Qwen/Qwen3.5-2B-Base", "Qwen/Qwen3.5-0.8B-Base"], "quant": False, "lora_r": 64, "lr": 2e-4, "epochs": 4.0, "grad_accum": 8},
}
DONE = ("COMPLETE", "ERROR", "CANCEL", "FAILED")

# ── The notebook. __CONFIG__ is replaced with the run settings. Runs on Kaggle (or locally with `smoke`). ─────────────────────────
KERNEL_SRC = r'''
import glob, json, math, os, random, re, subprocess, sys, time
WORLD = int(os.environ.get("WORLD_SIZE", "1")); RANK = int(os.environ.get("RANK", "0")); LRANK = int(os.environ.get("LOCAL_RANK", "0"))
if WORLD == 1: os.environ["CUDA_VISIBLE_DEVICES"] = "0"                                             # single process: one GPU. Two T4s run as two DDP processes, one GPU each (the launcher in train.py)
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
CFG = json.loads(r"""__CONFIG__""")
if os.environ.get("PROSPER_MAXLEN"): CFG["max_len"] = min(CFG["max_len"], int(os.environ["PROSPER_MAXLEN"]))     # the launcher shrinks the window after an out-of-memory crash
T0 = time.time()
OUT = os.environ.get("PROSPER_OUT", "/kaggle/working")
DATA = os.environ.get("PROSPER_DATA_DIR", "/kaggle/input")
SMOKE = bool(os.environ.get("PROSPER_SMOKE"))
def log(*a):
    if RANK == 0: print(f"[{(time.time()-T0)/60:6.1f}m]", *a, flush=True)

if not SMOKE and WORLD == 1 and not os.environ.get("PROSPER_PIPPED"):
    subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "torchao"])                      # Kaggle's torchao is too old for current peft/transformers
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "peft", "accelerate", "bitsandbytes", "datasets"])
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "flash-linear-attention"])      # fast kernels for hybrid layers; optional

import torch
if WORLD > 1:
    import torch.distributed as dist
    torch.cuda.set_device(LRANK); dist.init_process_group("nccl", device_id=torch.device("cuda", LRANK))
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, Trainer, TrainerCallback, TrainingArguments
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

def find(name):
    hits = sorted(glob.glob(f"{DATA}/**/{name}", recursive=True))
    if not hits: raise SystemExit(f"missing {name} under {DATA}")
    return hits[0]

def load(path):
    with open(path) as f: return [json.loads(l) for l in f if l.strip()]

def keep(r):
    m = r["meta"]
    if m["type"] in CFG["drop_types"]: return False
    return m.get("quality") == "good" or m["type"] in CFG["always_types"]

train_raw = [r for r in load(find(CFG["train_file"])) if keep(r)]
val_raw = [r for r in load(find(CFG["val_file"])) if keep(r)]
log("records", len(train_raw), "train", len(val_raw), "val")

def _prompt(ms, extra=""):
    body = list(ms[:-1])
    if extra: body[-1] = {"role": body[-1]["role"], "content": body[-1]["content"] + extra}
    return "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in body) + "<|im_start|>assistant\n" + CFG["assistant_prefix"]

def encode(tok, r, max_len):
    """One example per record. An answer longer than the window is cut at file boundaries into parts (a long file is cut by tokens),
    each part with the same prompt plus a 'part i of n' line, so nothing is thrown away."""
    ms = r["messages"]; ids = lambda t: tok(t, add_special_tokens=False)["input_ids"]
    base = ids(_prompt(ms))
    if len(base) > max_len - 256: return []                       # prompt alone fills the window
    end = ids("<|im_end|>\n"); ans = ids(ms[-1]["content"])
    if len(base) + len(ans) + len(end) <= max_len:
        return [{"input_ids": base + ans + end, "labels": [-100] * len(base) + ans + end, "type": r["meta"]["type"]}]
    room = max_len - len(base) - len(end) - 40
    blocks = [ids(b) for b in re.split(r"(?=\n\n=== )", ms[-1]["content"]) if b]
    parts, cur = [], []
    for b in blocks:
        while len(b) > room:                                       # one file larger than the window
            if cur: parts.append(cur); cur = []
            parts.append(b[:room]); b = b[room:]
        if len(cur) + len(b) > room: parts.append(cur); cur = []
        cur = cur + b
    if cur: parts.append(cur)
    out = []
    for i, part in enumerate(parts):
        pr = ids(_prompt(ms, f"\n\n[Part {i+1} of {len(parts)}" + ("; the earlier parts are already written]" if i else "]")))
        out.append({"input_ids": (pr + part + end)[:max_len], "labels": ([-100] * len(pr) + part + end)[:max_len], "type": r["meta"]["type"]})
    return out

class DS(torch.utils.data.Dataset):
    def __init__(self, rows): self.rows = rows
    def __len__(self): return len(self.rows)
    def __getitem__(self, i): return {k: self.rows[i][k] for k in ("input_ids", "labels")}

def collate(batch, pad):
    n = max(len(b["input_ids"]) for b in batch)
    ids = torch.full((len(batch), n), pad); lab = torch.full((len(batch), n), -100); att = torch.zeros((len(batch), n), dtype=torch.long)
    for i, b in enumerate(batch):
        k = len(b["input_ids"]); ids[i, :k] = torch.tensor(b["input_ids"]); lab[i, :k] = torch.tensor(b["labels"]); att[i, :k] = 1
    return {"input_ids": ids, "labels": lab, "attention_mask": att}

def build(name):
    tok = AutoTokenizer.from_pretrained(name, trust_remote_code=True)
    if tok.pad_token_id is None: tok.pad_token = tok.eos_token
    kw = dict(trust_remote_code=True)
    if SMOKE: kw["dtype"] = torch.float32
    elif CFG["quant"]:
        kw.update(quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                                                          bnb_4bit_compute_dtype=torch.float16), device_map={"": LRANK}, dtype=torch.float16)
    else: kw.update(dtype=torch.float32 if CFG.get("fp32") else torch.float16, device_map={"": LRANK})     # fp32 weights + fp16 autocast: Granite overflows in pure fp16
    try: model = AutoModelForCausalLM.from_pretrained(name, **kw)
    except Exception as e:                                         # some releases register only the multimodal class
        log("causal-LM load failed, trying image-text-to-text:", str(e)[:160])
        from transformers import AutoModelForImageTextToText
        model = AutoModelForImageTextToText.from_pretrained(name, **kw)
    if not SMOKE and CFG["quant"]: model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    elif not SMOKE: model.gradient_checkpointing_enable(); model.enable_input_require_grads()
    model.config.use_cache = False
    lc = LoraConfig(r=CFG["lora_r"], lora_alpha=CFG["lora_r"] * 2, lora_dropout=0.05, target_modules="all-linear", task_type="CAUSAL_LM")
    if CFG.get("init_adapter"):                                    # a short top-up: keep training the adapter of an earlier run
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, os.path.dirname(glob.glob("/kaggle/input/**/adapter_config.json", recursive=True)[0]), is_trainable=True)
    else: model = get_peft_model(model, lc)
    for _, prm in model.named_parameters():
        if prm.requires_grad: prm.data = prm.data.float()           # fp16 training needs fp32 trainable weights
    return tok, model

import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint
_FAST = {"ok": True}

def lm_loss(model, input_ids, labels, attention_mask):
    """Cross-entropy on the answer tokens only, with the vocabulary projection done in chunks. The stock loss builds the full
    (tokens x vocabulary) logits for every position, several GB for a 150k-250k vocabulary, which ran a 16 GB T4 out of memory."""
    if _FAST["ok"]:
        try:
            model = getattr(model, "module", model)
            base = model.get_base_model() if hasattr(model, "get_base_model") else model
            inner, head = base.model, base.lm_head
            scale = float(getattr(base.config, "logits_scaling", None) or getattr(getattr(base.config, "text_config", None), "logits_scaling", None) or 1.0)
            h = inner(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state[:, :-1]
            y = labels[:, 1:]; keep = y != -100
            h, y = h[keep], y[keep]
            tot = h.new_zeros((), dtype=torch.float32)
            for i in range(0, h.shape[0], 1024):
                tot = tot + checkpoint(lambda a, b: F.cross_entropy((head(a) / scale).float(), b, reduction="sum"), h[i:i+1024], y[i:i+1024], use_reentrant=False)
            return tot / max(1, int(keep.sum()))
        except (AttributeError, TypeError) as e:
            log("chunked loss unavailable, using the stock loss:", type(e).__name__, str(e)[:120]); _FAST["ok"] = False
    return _ORIG["fwd"](input_ids=input_ids, attention_mask=attention_mask, labels=labels).loss
_ORIG = {}

class LMTrainer(Trainer):
    def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
        loss = model(input_ids=inputs["input_ids"], labels=inputs["labels"], attention_mask=inputs["attention_mask"])["loss"]    # goes through DDP.forward, so the gradients are synced
        return (loss, None) if return_outputs else loss

def probe(tok, model, rows, steps=6):
    """Tokens per second of a real forward+backward on typical rows. NaN loss or an exception means this model will not do."""
    rows = sorted(rows, key=lambda r: len(r["input_ids"]))
    mid = rows[len(rows) // 2: len(rows) // 2 + 2] or rows[:2]
    dev = next(model.parameters()).device
    model.train(); toks = 0; t = None
    for i in range(steps):
        if i == 2: torch.cuda.synchronize() if torch.cuda.is_available() else None; t = time.time(); toks = 0
        b = {k: v.to(dev) for k, v in collate([{"input_ids": r["input_ids"], "labels": r["labels"]} for r in mid], tok.pad_token_id).items()}
        loss = lm_loss(model, b["input_ids"], b["labels"], b["attention_mask"])
        if not torch.isfinite(loss): raise RuntimeError("loss is NaN/inf")
        loss.backward(); toks += int(b["attention_mask"].sum())
    model.zero_grad(set_to_none=True)
    if torch.cuda.is_available(): torch.cuda.synchronize()
    return toks / max(time.time() - t, 1e-6)

budget = CFG["time_budget_h"] * 3600
chosen = None
for ML in (CFG["max_len"], CFG["max_len"] // 2):                       # a smaller window is the last resort when memory runs out
    for name in CFG["models"]:
        try:
            log("trying", name, "window", ML)
            tok, model = build(name)
            tr = [e for r in train_raw for e in encode(tok, r, ML)]
            va = [e for r in val_raw for e in encode(tok, r, ML)]
            n_tok = sum(len(e["input_ids"]) for e in tr)
            tps = probe(tok, model, tr)
            if WORLD > 1:
                t_ = torch.tensor([tps], device=f"cuda:{LRANK}"); dist.all_reduce(t_, op=dist.ReduceOp.MIN); tps = float(t_) * WORLD * 0.9     # slowest card, times the cards, minus sync overhead
            epochs = min(CFG["epochs"], 0.85 * budget * tps / n_tok)
            log(f"{name}: {tps:.0f} tok/s, {n_tok/1e6:.2f}M train tokens ({len(tr)} rows) -> {epochs:.2f} epochs fit the budget")
            if epochs >= CFG["min_epochs"] or SMOKE:
                chosen = (name, tok, model, tr, va, n_tok, tps, epochs); break
        except Exception as e:                                                   # OOM, missing kernel, unsupported architecture, NaN
            log("skip", name, type(e).__name__, str(e)[:300])
        model = None; torch.cuda.empty_cache() if torch.cuda.is_available() else None
    if chosen: break
if not chosen: raise SystemExit("no candidate model was fast enough; raise time_budget_h or lower max_len")
name, tok, model, tr, va, n_tok, tps, epochs = chosen

class Stop(TrainerCallback):
    def on_step_end(self, args, state, control, **kw):
        over = time.time() - T0 > budget
        if WORLD > 1:
            t_ = torch.tensor([1.0 if over else 0.0], device=f"cuda:{LRANK}"); dist.all_reduce(t_, op=dist.ReduceOp.MAX); over = bool(t_.item())
        if over: control.should_training_stop = True; control.should_save = True; log("time budget reached, stopping")
        return control

_ORIG["fwd"] = model.forward
def _fwd(input_ids=None, labels=None, attention_mask=None, **kw): return {"loss": lm_loss(model, input_ids, labels, attention_mask)}
if WORLD > 1: model.forward = _fwd                                  # DDP.forward must return the loss itself: the chunked loss bypasses the stock forward
steps_cap = CFG.get("smoke_steps") if SMOKE else None
import inspect
GA = max(1, CFG["grad_accum"] // WORLD)                                # same effective batch as one card
steps_total = max(1, math.ceil(len(tr) * epochs / (GA * WORLD)))
akw = dict(
    output_dir=f"{OUT}/ckpt", num_train_epochs=epochs, per_device_train_batch_size=1, per_device_eval_batch_size=1,
    gradient_accumulation_steps=GA, learning_rate=CFG["lr"], lr_scheduler_type="cosine", warmup_steps=max(1, int(0.03 * steps_total)),
    weight_decay=0.0, logging_steps=5, save_steps=100, save_total_limit=2, fp16=not SMOKE, bf16=False, gradient_checkpointing=not SMOKE,
    report_to="none", remove_unused_columns=False, max_steps=steps_cap or -1, optim="adamw_torch", dataloader_num_workers=0,
    eval_strategy="no", use_cpu=SMOKE, ddp_find_unused_parameters=False, ddp_timeout=900, gradient_checkpointing_kwargs={"use_reentrant": False})
ok = inspect.signature(TrainingArguments.__init__).parameters
args = TrainingArguments(**{k: v for k, v in akw.items() if k in ok})                # transformers renames arguments between releases
trainer = LMTrainer(model=model, args=args, train_dataset=DS(tr), eval_dataset=DS(va[:CFG["eval_rows"]]),
                  data_collator=lambda b: collate(b, tok.pad_token_id), callbacks=[Stop()])
_ck = sorted(glob.glob(f"{OUT}/ckpt/checkpoint-*"), key=lambda d: int(d.rsplit("-", 1)[1])) if os.environ.get("PROSPER_RESUME") else []
if _ck: log("resuming from", _ck[-1])
res = trainer.train(resume_from_checkpoint=_ck[-1] if _ck else None)
if WORLD > 1:
    dist.barrier(); model.forward = _ORIG["fwd"]
    if RANK != 0: dist.destroy_process_group(); sys.exit(0)
model.save_pretrained(f"{OUT}/adapter"); tok.save_pretrained(f"{OUT}/adapter")
log("adapter saved")

ev = {}
try:                                                                  # Trainer.evaluate() needs outputs from compute_loss; a plain loop over the same loss does not
    model.eval(); ls = []
    with torch.no_grad():
        for r in va[:CFG["eval_rows"]]:
            b = collate([r], tok.pad_token_id)
            ls.append(float(lm_loss(model, b["input_ids"].to(next(model.parameters()).device), b["labels"].to(next(model.parameters()).device),
                                    b["attention_mask"].to(next(model.parameters()).device))))
    ev = {"eval_loss": sum(ls) / max(1, len(ls)), "eval_rows": len(ls)}; log("eval", ev)
except Exception as e: log("eval failed", type(e).__name__, str(e)[:200])

samples = []
model.eval(); model.config.use_cache = True
for r in [r for r in val_raw if r["meta"]["type"] in ("unit_build", "seed_part", "integration_unit", "integration_fix", "integration_repair")][:CFG["n_samples"]]:
    try:
        ms = r["messages"]
        p = "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in ms[:-1]) + "<|im_start|>assistant\n" + CFG["assistant_prefix"]
        ids = tok(p, return_tensors="pt", add_special_tokens=False).to(next(model.parameters()).device)
        if ids["input_ids"].shape[1] > ML - 128: continue
        with torch.no_grad():
            out = model.generate(**ids, max_new_tokens=CFG["gen_tokens"], do_sample=False, pad_token_id=tok.pad_token_id)
        samples.append({"meta": r["meta"], "prompt_tail": ms[-2]["content"][-600:], "generated": tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=False),
                        "reference": ms[-1]["content"][:4000]})
    except Exception as e: log("sample failed", type(e).__name__, str(e)[:200])
with open(f"{OUT}/samples.jsonl", "w") as f:
    for s in samples: f.write(json.dumps(s) + "\n")
json.dump({"model": name, "tokens_per_s": tps, "train_tokens": n_tok, "epochs_planned": epochs, "train_rows": len(tr), "val_rows": len(va),
           "train_loss": res.training_loss, "eval": ev, "minutes": (time.time() - T0) / 60, "gpus": WORLD, "config": CFG}, open(f"{OUT}/report.json", "w"), indent=1)
log("done")
'''


def sh(cmd, check=True, capture=False):
    print("$", " ".join(cmd) if isinstance(cmd, list) else cmd, flush=True)
    r = subprocess.run(cmd, check=False, text=True, capture_output=capture)
    if check and r.returncode:
        sys.exit(f"command failed ({r.returncode}): {r.stderr if capture else ''}")
    return r


def kaggle_bin() -> str:
    exe = shutil.which("kaggle")
    if not exe:
        sh([sys.executable, "-m", "pip", "install", "-q", "kaggle"])
        exe = shutil.which("kaggle") or str(Path(sys.executable).parent / "kaggle")
    return exe


def check_auth() -> None:
    have = (os.getenv("KAGGLE_API_TOKEN") or (os.getenv("KAGGLE_USERNAME") and os.getenv("KAGGLE_KEY"))
            or (Path.home() / ".kaggle" / "access_token").exists() or (Path.home() / ".kaggle" / "kaggle.json").exists())
    if not have:
        sys.exit("No Kaggle credentials. Create a token at kaggle.com/settings (API section) and run:\n  export KAGGLE_API_TOKEN=<token>\n"
                 "or set KAGGLE_USERNAME and KAGGLE_KEY.")


def username(args) -> str:
    u = args.username or os.getenv("KAGGLE_USERNAME")
    if not u:
        r = subprocess.run([kaggle_bin(), "config", "view"], capture_output=True, text=True)
        m = re.search(r"username:\s*(\S+)", r.stdout)
        u = m.group(1) if m else None
    if not u:
        sys.exit("Pass --username <your kaggle name> (or set KAGGLE_USERNAME).")
    return u


def pick(args, key):
    v = getattr(args, key.replace("-", "_"), None)
    return PRESETS[args.target][key] if v is None else v


def dataset(args) -> str:
    return args.dataset or PRESETS[args.target].get("dataset", "all")


def data_slug(args) -> str:
    return DATASETS[dataset(args)]["slug"]


def slug(args) -> str:
    return KERNEL_SLUG + ("" if args.target == "9b" else "-" + args.target) + ("-int" if dataset(args) == "integration" and args.target != "1b" else "")


def config(args) -> dict:
    return {"models": [args.model] if args.model else PRESETS[args.target]["models"], "quant": PRESETS[args.target]["quant"], "fp32": PRESETS[args.target].get("fp32", False),
            "epochs": pick(args, "epochs"), "min_epochs": args.min_epochs, "max_len": args.max_len or PRESETS[args.target].get("max_len", 4096), "train_file": DATASETS[dataset(args)]["train"],
            "val_file": DATASETS[dataset(args)]["val"], "lora_r": pick(args, "lora_r"),
            "lr": pick(args, "lr"), "grad_accum": pick(args, "grad_accum"), "time_budget_h": args.time_budget_h,
            "init_adapter": bool(getattr(args, "init_adapter", None)), "drop_types": [], "always_types": ["gate_failure", "git_fix"], "assistant_prefix": "", "eval_rows": 60, "n_samples": 6, "gen_tokens": 1200}


LAUNCHER = r'''
import os, subprocess, sys
OUT = "/kaggle/working"
TRAIN = __TRAIN__
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "torchao"])
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "peft", "accelerate", "bitsandbytes", "datasets"])
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "flash-linear-attention"])
open(f"{OUT}/prosper_train.py", "w").write(TRAIN)
env = dict(os.environ, PROSPER_PIPPED="1")
n = len([l for l in subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.splitlines() if l.startswith("GPU")])
print(f"launcher: {n} GPU(s) visible", flush=True)
def run(cmd, **extra):
    resume = {"PROSPER_RESUME": "1"} if os.path.isdir(f"{OUT}/ckpt") and os.listdir(f"{OUT}/ckpt") else {}
    return subprocess.run(cmd, env=dict(env, **resume, **extra))
def done(): return os.path.exists(f"{OUT}/report.json")
if n >= 2:
    for attempt in range(2):                                          # a hang or crash resumes from the last saved checkpoint
        r = run([sys.executable, "-m", "torch.distributed.run", "--nproc_per_node=2", f"{OUT}/prosper_train.py"])
        print(f"two-GPU run {attempt + 1}:", "finished" if r.returncode == 0 and done() else f"FAILED (exit {r.returncode})", flush=True)
        if r.returncode == 0 and done(): sys.exit(0)
for ml in ("4096", "2048", "1536"):                                   # one GPU, resuming, with a smaller window after each memory crash
    r = run([sys.executable, f"{OUT}/prosper_train.py"], PROSPER_MAXLEN=ml)
    print("one-GPU run, window", ml, "exit", r.returncode, flush=True)
    if r.returncode == 0 and done(): sys.exit(0)
sys.exit(1)
'''


def write_kernel_src(dest: Path, cfg: dict, launcher: bool = False) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    p = dest / "train.py"
    src = KERNEL_SRC.replace("__CONFIG__", json.dumps(cfg))
    p.write_text(LAUNCHER.replace("__TRAIN__", repr(src)) if launcher else src)
    return p


def cmd_upload(args) -> None:
    check_auth()
    k, user = kaggle_bin(), username(args)
    data = Path(args.data)
    stage = Path(args.work) / "dataset"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    for n in (DATASETS[dataset(args)]["train"], DATASETS[dataset(args)]["val"]):
        if not (data / n).is_file():
            sys.exit(f"{data / n} missing: run scripts/export_all_builds.py" + (" and scripts/export_integration.py" if dataset(args) == "integration" else "") + " first")
        shutil.copy2(data / n, stage / n)
    (stage / "dataset-metadata.json").write_text(json.dumps(
        {"title": DATASETS[dataset(args)]["title"], "id": f"{user}/{data_slug(args)}", "licenses": [{"name": "other"}]}))
    exists = subprocess.run([k, "datasets", "files", f"{user}/{data_slug(args)}"], capture_output=True, text=True).returncode == 0
    if args.dry_run:
        print("dry run: would", "version" if exists else "create", f"{user}/{data_slug(args)} from {stage}")
        return
    if exists:
        sh([k, "datasets", "version", "-p", str(stage), "-m", time.strftime("export %Y-%m-%d %H:%M")])
    else:
        sh([k, "datasets", "create", "-p", str(stage)])               # private by default
    print(f"dataset: https://www.kaggle.com/datasets/{user}/{data_slug(args)}")


def cmd_train(args) -> None:
    check_auth()
    k, user = kaggle_bin(), username(args)
    kd = Path(args.work) / "kernel"
    shutil.rmtree(kd, ignore_errors=True)
    write_kernel_src(kd, config(args), launcher=True)
    (kd / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{user}/{slug(args)}", "title": "Prosper LoRA train" + ("" if args.target == "9b" else " " + args.target), "code_file": "train.py", "language": "python", "kernel_type": "script",
        "is_private": "true", "enable_gpu": "true", "enable_tpu": "false", "enable_internet": "true", "dataset_sources": [f"{user}/{data_slug(args)}"] + ([f"{user}/{args.init_adapter}"] if args.init_adapter else []),
        "competition_sources": [], "kernel_sources": [], "model_sources": []}, indent=1))
    if args.dry_run:
        print("dry run: kernel written to", kd)
        return
    while True:                                                    # the CLI exits 0 on a refused push, so read its text
        r = sh([k, "kernels", "push", "-p", str(kd), "--accelerator", args.accelerator], check=False, capture=True)
        text = (r.stdout or "") + (r.stderr or "")
        print(text.strip())
        if "error" not in text.lower() and r.returncode == 0:
            break
        if args.wait_slot and "session count" in text:
            print("both free GPU slots are busy; trying again in 2 minutes", flush=True)
            time.sleep(120)
            continue
        sys.exit("push failed (Kaggle allows 2 GPU notebooks at a time; use --wait-slot to queue)")
    print(f"notebook: https://www.kaggle.com/code/{user}/{slug(args)}")
    if not args.no_wait:
        wait(args)


def state(args) -> str:
    r = subprocess.run([kaggle_bin(), "kernels", "status", f"{username(args)}/{slug(args)}"], capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


def wait(args) -> str:
    last = ""
    while True:
        s = state(args)
        if s != last:
            print(time.strftime("%H:%M:%S"), s, flush=True)
            last = s
        if any(d in s.upper() for d in DONE):
            if "COMPLETE" not in s.upper():
                print("the notebook did not complete; open it on Kaggle for the log")
            return s
        time.sleep(args.poll)


def cmd_fetch(args) -> None:
    check_auth()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    sh([kaggle_bin(), "kernels", "output", f"{username(args)}/{slug(args)}", "-p", str(out)])
    rep = out / "report.json"
    if rep.is_file():
        d = json.loads(rep.read_text())
        print(json.dumps({k: d.get(k) for k in ("model", "tokens_per_s", "train_tokens", "epochs_planned", "train_loss", "eval", "minutes")}, indent=1))
    print("adapter:", out / "adapter")


def cmd_smoke(args) -> None:
    """Run the notebook code here on a tiny model so formatting, masking and the loop are checked before a GPU is used."""
    cfg = config(args)
    cfg.update(models=[args.smoke_model], max_len=2048, grad_accum=2, epochs=1, min_epochs=0, time_budget_h=0.2, smoke_steps=4,
               eval_rows=4, n_samples=1, gen_tokens=32)
    work = Path(args.work) / "smoke"
    shutil.rmtree(work, ignore_errors=True)
    src = write_kernel_src(work, cfg)
    env = dict(os.environ, PROSPER_SMOKE="1", PROSPER_OUT=str(work / "out"), PROSPER_DATA_DIR=str(Path(args.data)))
    (work / "out").mkdir()
    r = subprocess.run([sys.executable, str(src)], env=env)
    sys.exit(r.returncode)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", nargs="?", default="all", choices=["all", "upload", "train", "status", "fetch", "smoke"])
    ap.add_argument("--data", default="/workspace/training/all", help="folder with prosper-all.clean.{train,val}.jsonl")
    ap.add_argument("--username", help="Kaggle username (default: KAGGLE_USERNAME or the credentials file)")
    ap.add_argument("--work", default="./kaggle_work")
    ap.add_argument("--out", default="./kaggle_out")
    ap.add_argument("--accelerator", default="NvidiaTeslaT4", help="e.g. NvidiaTeslaT4, NvidiaL4, NvidiaTeslaA100, NvidiaH100, NvidiaRtxPro6000 (some need access)")
    ap.add_argument("--target", choices=sorted(PRESETS), default="9b", help="9b: Qwen3.5-9B with 4-bit LoRA; 2b: Qwen3.5-2B; 1b: Granite 4.0 1B, a specialist for integration units (LoRA on fp16 weights)")
    ap.add_argument("--dataset", choices=sorted(DATASETS), help="all: every good record; integration: only integration units (scripts/export_integration.py). 1b defaults to integration")
    ap.add_argument("--model", help="force one model instead of the fallback list")
    ap.add_argument("--epochs", type=float)
    ap.add_argument("--min-epochs", type=float, default=1.0, help="skip a model that cannot do this many epochs in the budget")
    ap.add_argument("--max-len", type=int, help="training window; longer answers are split into parts, not cut")
    ap.add_argument("--lora-r", type=int)
    ap.add_argument("--lr", type=float)
    ap.add_argument("--init-adapter", help="Kaggle dataset slug of an earlier adapter (e.g. prosper-adapter-2bv2) to keep training instead of starting a new LoRA; the dataset needs adapter_config.json")
    ap.add_argument("--grad-accum", type=int)
    ap.add_argument("--time-budget-h", type=float, default=10.5, help="Kaggle sessions end near 12 h; the notebook stops itself earlier")
    ap.add_argument("--poll", type=int, default=90)
    ap.add_argument("--no-wait", action="store_true")
    ap.add_argument("--wait-slot", action="store_true", help="if Kaggle's 2 GPU slots are busy, retry the push every 2 minutes")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--smoke-model", default="trl-internal-testing/tiny-Qwen2ForCausalLM-2.5")
    args = ap.parse_args()
    {"upload": cmd_upload, "train": cmd_train, "fetch": cmd_fetch, "smoke": cmd_smoke,
     "status": lambda a: print(state(a))}.get(args.step, lambda a: (cmd_upload(a), cmd_train(a), None if a.no_wait or a.dry_run else cmd_fetch(a)))(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
