"""Prosper 2B LoRA fine-tune on a Kaggle TPU (v5e-8 or v3-8), PyTorch/XLA SPMD, FSDP-style sharding over all chips.
Same data path as ../kernel/train.py (records, part-splitting of long answers, answer-only loss) with three changes the TPU needs:
fixed tensor shapes (every batch is padded to one of a few bucket lengths, so XLA compiles a handful of graphs, not one per batch),
a mask-based chunked loss (no boolean indexing, which has a dynamic shape), and a hand-written loop instead of Trainer.
UNTESTED ON A TPU when written (no TPU in the authoring environment): run with PROSPER_PREFLIGHT=1 first (one forward/backward per bucket,
prints tokens/s, trains nothing). The data and bucket logic has a CPU test: python train_tpu.py --selftest
"""
import glob, json, math, os, random, re, subprocess, sys, time

CFG = json.loads(r"""{"models": ["Qwen/Qwen3.5-2B-Base", "Qwen/Qwen3-1.7B-Base"], "train_file": "prosper-v2.train.jsonl", "val_file": "prosper-v2.val.jsonl",
"buckets": [2048, 4096, 8192], "max_len": 8192, "epochs": 2.0, "lr": 0.0002, "lora_r": 64, "micro_batch": 8, "grad_accum": 4, "warmup_frac": 0.03,
"grad_ckpt": true, "time_budget_h": 8.0, "save_every_steps": 25, "eval_rows": 60, "good_quality": ["good", "verified"],
"always_types": ["gate_failure", "git_fix"], "drop_types": ["gate_failure_unused"], "loss_chunk": 2048, "preflight": true}""")
T0 = time.time()
OUT = os.environ.get("PROSPER_OUT", "/kaggle/working")
DATA = os.environ.get("PROSPER_DATA_DIR", "/kaggle/input")
def log(*a): print(f"[{(time.time()-T0)/60:6.1f}m]", *a, flush=True)

# ----------------------------------------------------------------------------- data (pure python, tokenizer passed in)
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
    return m.get("quality") in CFG["good_quality"] or m["type"] in CFG["always_types"]     # 'verified' = integration rows that passed the current gate

def _prompt(ms, extra=""):
    body = list(ms[:-1])
    if extra: body[-1] = {"role": body[-1]["role"], "content": body[-1]["content"] + extra}
    return "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in body) + "<|im_start|>assistant\n"

def encode(ids, r, max_len):
    """ids: text -> token list. One example per record; an answer longer than the window is cut at file boundaries into parts."""
    ms = r["messages"]
    base = ids(_prompt(ms))
    if len(base) > max_len - 256: return []
    end = ids("<|im_end|>\n"); ans = ids(ms[-1]["content"])
    if len(base) + len(ans) + len(end) <= max_len:
        return [{"input_ids": base + ans + end, "labels": [-100] * len(base) + ans + end, "type": r["meta"]["type"]}]
    room = max_len - len(base) - len(end) - 40
    blocks = [ids(b) for b in re.split(r"(?=\n\n=== )", ms[-1]["content"]) if b]
    parts, cur = [], []
    for b in blocks:
        while len(b) > room:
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

def bucket_of(n, buckets):
    for b in buckets:
        if n <= b: return b
    return buckets[-1]

def make_batches(examples, micro, buckets, rnd):
    """Group examples by bucket so a batch pads to its bucket length only (fixed shapes, little padding), then shuffle the batches.
    A short last batch in a bucket is topped up with repeats so every batch has exactly `micro` rows (SPMD needs one row per chip)."""
    by = {}
    for e in examples: by.setdefault(bucket_of(len(e["input_ids"]), buckets), []).append(e)
    batches = []
    for b, es in by.items():
        rnd.shuffle(es)
        for i in range(0, len(es), micro):
            chunk = es[i:i + micro]
            while len(chunk) < micro: chunk.append(rnd.choice(es))
            batches.append((b, chunk))
    rnd.shuffle(batches)
    return batches

def collate(chunk, length, pad):
    ids = [e["input_ids"] + [pad] * (length - len(e["input_ids"])) for e in chunk]
    lab = [e["labels"] + [-100] * (length - len(e["labels"])) for e in chunk]
    att = [[1] * len(e["input_ids"]) + [0] * (length - len(e["input_ids"])) for e in chunk]
    return ids, lab, att

def selftest():
    tok = lambda t: [ord(c) % 250 + 1 for c in t][::3]               # stub tokenizer: deterministic, ~3x shorter than characters
    recs = [{"meta": {"type": "unit_build", "quality": "good"}, "messages": [{"role": "user", "content": "x" * n}, {"role": "assistant", "content": "\n\n=== a.ts ===\n" + "y" * m}]}
            for n, m in [(30, 60), (300, 900), (900, 6000), (600, 30000)]]
    recs.append({"meta": {"type": "integration_unit", "quality": "verified"}, "messages": [{"role": "user", "content": "u"}, {"role": "assistant", "content": "a"}]})
    recs.append({"meta": {"type": "unit_build", "quality": "failed"}, "messages": [{"role": "user", "content": "u"}, {"role": "assistant", "content": "a"}]})
    kept = [r for r in recs if keep(r)]; assert len(kept) == 5, len(kept)                      # verified kept, failed dropped
    ex = [e for r in kept for e in encode(tok, r, 2048)]
    assert all(len(e["input_ids"]) <= 2048 and len(e["input_ids"]) == len(e["labels"]) for e in ex)
    assert any(len(e["input_ids"]) > 1500 for e in ex)
    bs = make_batches(ex, 8, CFG["buckets"], random.Random(0))
    for b, chunk in bs:
        ids, lab, att = collate(chunk, b, 0)
        assert len(chunk) == 8 and all(len(x) == b for x in ids) and all(len(x) == b for x in lab) and all(len(x) == b for x in att)
        assert all(sum(1 for l in row if l != -100) > 0 for row in lab), "a row with no answer tokens"
    print("selftest ok:", len(ex), "examples,", len(bs), "batches, buckets", sorted({b for b, _ in bs}))

# ----------------------------------------------------------------------------- training (needs torch, torch_xla, transformers, peft)
def main():
    PREFLIGHT = bool(os.environ.get("PROSPER_PREFLIGHT")) or bool(CFG.get("preflight"))      # first run proves the TPU path; set "preflight": false for the real run
    if PREFLIGHT:
        import faulthandler; faulthandler.dump_traceback_later(1500, exit=True)       # a hung preflight ends after 25 min with every thread's stack in the log, instead of running for hours unseen
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "torch==2.9.0", "torch_xla==2.9.0", "libtpu==0.0.21.1"])      # the [tpu] extra pins libtpu 0.0.21, which PyPI does not carry; 0.0.21.1 is the nearest   # Kaggle's TPU image has JAX, not torch_xla
    log("torch_xla install exit code", r.returncode)
    subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "torchaudio", "torchvision", "torchao"])   # torchao 0.10 is too old for current transformers/peft     # built for the image's old torch; the swap to 2.9.0 broke their native library and transformers imports torchaudio
    for pkg in ("transformers", "peft", "accelerate"): subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", pkg])
    os.environ["PJRT_DEVICE"] = "TPU"                                   # torch_xla falls back to CPU unless told (the first run saw 1 CPU device)
    import torch, torch.nn.functional as F
    import torch_xla.core.xla_model as xm, torch_xla.runtime as xr, torch_xla.distributed.spmd as xs
    from torch_xla.distributed.spmd import Mesh
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import LoraConfig, get_peft_model
    xr.use_spmd(); n_dev = xr.global_runtime_device_count(); dev = xm.xla_device()
    mesh = Mesh(list(range(n_dev)), (n_dev,), ("fsdp",)); log("devices", n_dev, "micro_batch", CFG["micro_batch"])
    assert CFG["micro_batch"] % n_dev == 0, "micro_batch must be a multiple of the chip count"

    def build(name):
        tok = AutoTokenizer.from_pretrained(name, trust_remote_code=True)
        if tok.pad_token_id is None: tok.pad_token = tok.eos_token
        model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16, trust_remote_code=True)
        model.config.use_cache = False
        if CFG["grad_ckpt"]: model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        model.enable_input_require_grads()
        model = get_peft_model(model, LoraConfig(r=CFG["lora_r"], lora_alpha=2 * CFG["lora_r"], lora_dropout=0.05, target_modules="all-linear", task_type="CAUSAL_LM"))
        for p in model.parameters():
            if p.requires_grad: p.data = p.data.float()                 # LoRA weights in fp32, base in bf16
        model = model.to(dev)
        for n, p in model.named_parameters():                           # FSDP-style: shard every big base weight along dim 0 across chips
            if p.ndim >= 2 and not p.requires_grad and p.shape[0] % n_dev == 0: xs.mark_sharding(p, mesh, ("fsdp",) + (None,) * (p.ndim - 1))
        return tok, model

    def lm_loss(model, ids, lab, att):
        """Answer-token cross-entropy, vocabulary projection in fixed-size chunks, no dynamic shapes."""
        m = getattr(model, "module", model); base = m.get_base_model() if hasattr(m, "get_base_model") else m
        h = base.model(input_ids=ids, attention_mask=att).last_hidden_state[:, :-1]
        y = lab[:, 1:]; h = h.reshape(-1, h.shape[-1]); y = y.reshape(-1)
        scale = float(getattr(base.config, "logits_scaling", None) or getattr(getattr(base.config, "text_config", None), "logits_scaling", None) or 1.0)
        n = h.shape[0]; ck = CFG["loss_chunk"]; pad = (-n) % ck
        if pad: h = F.pad(h, (0, 0, 0, pad)); y = F.pad(y, (0, pad), value=-100)
        tot = torch.zeros((), dtype=torch.float32, device=h.device)
        from torch.utils.checkpoint import checkpoint
        for i in range(0, h.shape[0], ck):
            tot = tot + checkpoint(lambda a, b: F.cross_entropy((base.lm_head(a) / scale).float(), b, ignore_index=-100, reduction="sum"), h[i:i+ck], y[i:i+ck], use_reentrant=False)
        return tot / (y != -100).sum().clamp(min=1)

    def to_dev(chunk, length, pad):
        ids, lab, att = collate(chunk, length, pad)
        t = [torch.tensor(x, device=dev) for x in (ids, lab, att)]
        for x in t: xs.mark_sharding(x, mesh, ("fsdp", None))
        return t

    train_raw = [r for r in load(find(CFG["train_file"])) if keep(r)]; val_raw = [r for r in load(find(CFG["val_file"])) if keep(r)]
    log("records", len(train_raw), "train", len(val_raw), "val")
    chosen = None
    for name in CFG["models"]:
        try:
            log("loading", name); tok, model = build(name)
            ids = lambda t: tok(t, add_special_tokens=False)["input_ids"]
            tr = [e for r in train_raw for e in encode(ids, r, CFG["max_len"])]; va = [e for r in val_raw for e in encode(ids, r, CFG["max_len"])]
            n_tok = sum(len(e["input_ids"]) for e in tr); log(f"{len(tr)} train examples, {n_tok/1e6:.2f}M tokens (exact), {len(va)} val examples")
            rnd = random.Random(7); tps = {}
            for b in CFG["buckets"]:                                     # one fwd/bwd per bucket: proves it compiles and measures speed
                ex = [e for e in tr if bucket_of(len(e["input_ids"]), CFG["buckets"]) == b][:CFG["micro_batch"]]
                if not ex: continue
                while len(ex) < CFG["micro_batch"]: ex.append(rnd.choice(ex))
                i_, l_, a_ = to_dev(ex, b, tok.pad_token_id)
                for k in range(3):
                    if k == 1: xm.wait_device_ops(); t0 = time.time()
                    loss = lm_loss(model, i_, l_, a_); assert torch.isfinite(loss.cpu()), "loss is NaN/inf"; loss.backward(); xm.mark_step()
                model.zero_grad(set_to_none=True); xm.wait_device_ops()
                tps[b] = 2 * CFG["micro_batch"] * b / max(time.time() - t0, 1e-6); log(f"bucket {b}: {tps[b]:.0f} padded tok/s, loss {float(loss.cpu()):.3f}")
            chosen = (name, tok, model, tr, va, n_tok, tps); break
        except Exception as e:
            log("skip", name, type(e).__name__, str(e)[:400]); model = None
    if not chosen: raise SystemExit("no candidate model ran on this TPU; see the log above")
    name, tok, model, tr, va, n_tok, tps = chosen
    if PREFLIGHT: log("preflight done, nothing trained"); json.dump({"model": name, "tokens_per_s": tps, "train_tokens": n_tok}, open(f"{OUT}/preflight.json", "w")); return

    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=CFG["lr"], weight_decay=0.0)
    rnd = random.Random(7); steps_per_epoch = math.ceil(len(make_batches(tr, CFG["micro_batch"], CFG["buckets"], random.Random(0))) / CFG["grad_accum"])
    total = max(1, int(steps_per_epoch * CFG["epochs"])); warm = max(1, int(CFG["warmup_frac"] * total)); budget = CFG["time_budget_h"] * 3600
    log(f"{steps_per_epoch} steps/epoch, {total} steps total, budget {CFG['time_budget_h']} h")
    step, micro, hist = 0, 0, []
    model.train()
    def save(tag):
        model.save_pretrained(f"{OUT}/adapter_{tag}"); tok.save_pretrained(f"{OUT}/adapter_{tag}")
    done = False
    for ep in range(math.ceil(CFG["epochs"])):
        for b, chunk in make_batches(tr, CFG["micro_batch"], CFG["buckets"], rnd):
            i_, l_, a_ = to_dev(chunk, b, tok.pad_token_id)
            loss = lm_loss(model, i_, l_, a_) / CFG["grad_accum"]; loss.backward(); micro += 1
            if micro % CFG["grad_accum"]: xm.mark_step(); continue
            lr = CFG["lr"] * (step + 1) / warm if step < warm else CFG["lr"] * 0.5 * (1 + math.cos(math.pi * (step - warm) / max(1, total - warm)))
            for g in opt.param_groups: g["lr"] = lr
            torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); opt.zero_grad(set_to_none=True); xm.mark_step(); step += 1
            if step % 5 == 0:
                l = float(loss.cpu()) * CFG["grad_accum"]; hist.append((step, l)); log(f"step {step}/{total} loss {l:.4f} lr {lr:.2e}")
            if step % CFG["save_every_steps"] == 0: save("last")
            if step >= total or time.time() - T0 > budget: done = True; break
        if done: break
    save("final"); log("adapter saved")
    model.eval(); ls = []
    with torch.no_grad():
        for b, chunk in make_batches(va[:CFG["eval_rows"]], CFG["micro_batch"], CFG["buckets"], random.Random(0)):
            i_, l_, a_ = to_dev(chunk, b, tok.pad_token_id); ls.append(float(lm_loss(model, i_, l_, a_).cpu()))
    ev = {"eval_loss": sum(ls) / max(1, len(ls)), "eval_batches": len(ls)}; log("eval", ev)
    json.dump({"model": name, "train_tokens": n_tok, "train_rows": len(tr), "steps": step, "loss_curve": hist, "eval": ev, "tokens_per_s": tps,
               "minutes": (time.time() - T0) / 60, "config": CFG}, open(f"{OUT}/report.json", "w"), indent=1)
    log("done. Generation samples are not made on the TPU: load adapter_final on a GPU/CPU and run the benchmark.")

if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    else: main()
