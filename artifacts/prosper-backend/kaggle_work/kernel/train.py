
import glob, json, math, os, random, re, subprocess, sys, time
os.environ["CUDA_VISIBLE_DEVICES"] = "0"; os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"            # one GPU: Trainer would wrap the model in DataParallel across the two T4s, which breaks the LoRA/loss path
CFG = json.loads(r"""{"models": ["Qwen/Qwen3.5-2B-Base", "Qwen/Qwen3.5-0.8B-Base"], "quant": false, "fp32": false, "epochs": 3.0, "min_epochs": 1.0, "max_len": 4096, "train_file": "prosper-all.clean.train.jsonl", "val_file": "prosper-all.clean.val.jsonl", "lora_r": 64, "lr": 0.0002, "grad_accum": 8, "time_budget_h": 10.5, "drop_types": [], "always_types": ["gate_failure", "git_fix"], "assistant_prefix": "", "eval_rows": 60, "n_samples": 6, "gen_tokens": 1200}""")
T0 = time.time()
OUT = os.environ.get("PROSPER_OUT", "/kaggle/working")
DATA = os.environ.get("PROSPER_DATA_DIR", "/kaggle/input")
SMOKE = bool(os.environ.get("PROSPER_SMOKE"))
def log(*a): print(f"[{(time.time()-T0)/60:6.1f}m]", *a, flush=True)

if not SMOKE:
    subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "torchao"])                      # Kaggle's torchao is too old for current peft/transformers
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "peft", "accelerate", "bitsandbytes", "datasets"])
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "flash-linear-attention"])      # fast kernels for hybrid layers; optional

import torch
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
    if m["type"] == "repair" and m.get("outcome") == "fixed": return True      # a repair that made the gate pass
    return m.get("quality") in ("good", "verified") or m["type"] in CFG["always_types"]      # "verified" = integration rows; "good" alone silently dropped all of them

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
                                                          bnb_4bit_compute_dtype=torch.float16), device_map={"": 0}, dtype=torch.float16)
    else: kw.update(dtype=torch.float32 if CFG.get("fp32") else torch.float16, device_map={"": 0})     # fp32 weights + fp16 autocast: Granite overflows in pure fp16
    try: model = AutoModelForCausalLM.from_pretrained(name, **kw)
    except Exception as e:                                         # some releases register only the multimodal class
        log("causal-LM load failed, trying image-text-to-text:", str(e)[:160])
        from transformers import AutoModelForImageTextToText
        model = AutoModelForImageTextToText.from_pretrained(name, **kw)
    if not SMOKE and CFG["quant"]: model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    elif not SMOKE: model.gradient_checkpointing_enable(); model.enable_input_require_grads()
    model.config.use_cache = False
    lc = LoraConfig(r=CFG["lora_r"], lora_alpha=CFG["lora_r"] * 2, lora_dropout=0.05, target_modules="all-linear", task_type="CAUSAL_LM")
    model = get_peft_model(model, lc)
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
    return model(input_ids=input_ids, attention_mask=attention_mask, labels=labels).loss

class LMTrainer(Trainer):
    def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
        loss = lm_loss(model, inputs["input_ids"], inputs["labels"], inputs["attention_mask"])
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
        if time.time() - T0 > budget: control.should_training_stop = True; control.should_save = True; log("time budget reached, stopping")
        return control

steps_cap = CFG.get("smoke_steps") if SMOKE else None
import inspect
steps_total = max(1, math.ceil(len(tr) * epochs / CFG["grad_accum"]))
akw = dict(
    output_dir=f"{OUT}/ckpt", num_train_epochs=epochs, per_device_train_batch_size=1, per_device_eval_batch_size=1,
    gradient_accumulation_steps=CFG["grad_accum"], learning_rate=CFG["lr"], lr_scheduler_type="cosine", warmup_steps=max(1, int(0.03 * steps_total)),
    weight_decay=0.0, logging_steps=5, save_steps=100, save_total_limit=2, fp16=not SMOKE, bf16=False, gradient_checkpointing=not SMOKE,
    report_to="none", remove_unused_columns=False, max_steps=steps_cap or -1, optim="adamw_torch", dataloader_num_workers=0,
    eval_strategy="no", use_cpu=SMOKE)
ok = inspect.signature(TrainingArguments.__init__).parameters
args = TrainingArguments(**{k: v for k, v in akw.items() if k in ok})                # transformers renames arguments between releases
trainer = LMTrainer(model=model, args=args, train_dataset=DS(tr), eval_dataset=DS(va[:CFG["eval_rows"]]),
                  data_collator=lambda b: collate(b, tok.pad_token_id), callbacks=[Stop()])
res = trainer.train()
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
           "train_loss": res.training_loss, "eval": ev, "minutes": (time.time() - T0) / 60, "config": CFG}, open(f"{OUT}/report.json", "w"), indent=1)
log("done")
