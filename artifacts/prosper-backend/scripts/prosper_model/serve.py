#!/usr/bin/env python3
"""Serve the Prosper model (a LoRA adapter on Qwen3.5-2B-Base) as an OpenAI-style endpoint on this computer.

  python scripts/prosper_model/serve.py --adapter ~/prosper-model/adapter [--port 8081] [--cpu]

Needs a GPU with about 6 GB free (a CPU works but answers slowly) and: pip install torch transformers peft accelerate.
Then register it once in Prosper: POST /api/providers/prosper-local (Settings, AI keys, "Prosper model (local)").
Endpoints: GET /health, GET /v1/models, POST /v1/chat/completions (no streaming). Answers use the ChatML format the model was trained on.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path
from typing import Callable, List

from fastapi import FastAPI
from pydantic import BaseModel

MODEL_NAME = "prosper-2b"


def chatml(messages: List[dict]) -> str:
    return "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages) + "<|im_start|>assistant\n"


class ChatRequest(BaseModel):
    model: str = MODEL_NAME
    messages: List[dict]
    max_tokens: int = 3500
    temperature: float = 0.0


def make_app(generate: Callable[[str, int, float], tuple]) -> FastAPI:
    """`generate(prompt, max_new_tokens, temperature) -> (text, prompt_tokens, completion_tokens)`; injected so tests need no GPU."""
    app = FastAPI(title="Prosper model")

    @app.get("/health")
    def health():
        return {"ok": True, "model": MODEL_NAME}

    @app.get("/v1/models")
    def models():
        return {"object": "list", "data": [{"id": MODEL_NAME, "object": "model", "owned_by": "prosper"}]}

    @app.post("/v1/chat/completions")
    def chat(req: ChatRequest):
        text, pt, ct = generate(chatml(req.messages), max(1, min(req.max_tokens, 8192)), req.temperature)
        return {"id": f"chatcmpl-{int(time.time() * 1000)}", "object": "chat.completion", "created": int(time.time()), "model": MODEL_NAME,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": pt, "completion_tokens": ct, "total_tokens": pt + ct}}

    return app


def load_generator(adapter: Path, cpu: bool) -> Callable[[str, int, float], tuple]:
    try:
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as e:
        raise SystemExit(f"missing {e.name}: pip install torch transformers peft accelerate")
    base = json.loads((adapter / "adapter_config.json").read_text())["base_model_name_or_path"]
    device = "cpu" if cpu or not torch.cuda.is_available() else "cuda"
    tok = AutoTokenizer.from_pretrained(base)
    model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.float32 if device == "cpu" else torch.float16).to(device)
    model = PeftModel.from_pretrained(model, str(adapter)).eval()
    end = tok.convert_tokens_to_ids("<|im_end|>")
    print(f"loaded {base} + adapter on {device}", flush=True)

    def generate(prompt: str, max_new: int, temperature: float) -> tuple:
        x = tok(prompt, return_tensors="pt", add_special_tokens=False).to(device)
        kw = dict(do_sample=True, temperature=temperature) if temperature > 0 else dict(do_sample=False)
        with torch.no_grad():
            o = model.generate(**x, max_new_tokens=max_new, repetition_penalty=1.03, eos_token_id=end, pad_token_id=tok.eos_token_id, **kw)
        new = o[0][x["input_ids"].shape[1]:]
        return tok.decode(new, skip_special_tokens=True), int(x["input_ids"].shape[1]), int(new.shape[0])

    return generate


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--adapter", required=True, help="folder with adapter_config.json and adapter_model.safetensors")
    ap.add_argument("--port", type=int, default=int(os.getenv("PROSPER_MODEL_PORT", "8081")))
    ap.add_argument("--cpu", action="store_true")
    a = ap.parse_args()
    import uvicorn
    uvicorn.run(make_app(load_generator(Path(a.adapter).expanduser(), a.cpu)), host="127.0.0.1", port=a.port)


if __name__ == "__main__":
    main()
