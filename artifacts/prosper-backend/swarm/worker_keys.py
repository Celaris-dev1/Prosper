#!/usr/bin/env python3
"""Turn key environment variables into a Prosper worker's provider setup. Prints names and counts, never keys.

Variables (comma-separated lists; leave out what you do not have):
  MISTRAL_KEYS  NVIDIA_KEYS  GROQ_KEYS  GOOGLE_KEYS  HF_KEYS  KIOS_KEYS  NARA_KEYS  VOIDAI_KEYS  VYCE_KEYS   one provider entry per key
  TOKENMIX_KEYS   keys for Jules (the repair agent); rotated per session
  RIVER_KEYS      River AI keys (DeepSeek-V4.1-Flash): generation, and the integration unit's strong chain
  A2A_KEYS        a2agent keys (glm-5.3-flash, low reasoning): Jules repair, JULES_MODEL=a2a/glm-5.3-flash JULES_KEY_PREFIX=A2A
  HCN_KEY         the integration unit's stronger model

Writes ~/.prosper/providers.json (mode 600) and appends the Jules/hcn keys to artifacts/prosper-backend/.env (gitignored).
"""
import json
import os
import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
POOL = [  # env var, entry prefix, base url, model, concurrent calls per key, prompt-token cap (0 = none)
    ("RIVER_KEYS", "river", "https://api.river.ai/v1", "deepseek-ai/DeepSeek-V4.1-Flash", 8, 0),
    ("MISTRAL_KEYS", "mistral", "https://api.mistral.ai/v1", "codestral-latest", 2, 0),
    ("NVIDIA_KEYS", "nvidia", "https://integrate.api.nvidia.com/v1", "z-ai/glm-5.3", 3, 0),
    ("GOOGLE_KEYS", "google", "https://generativelanguage.googleapis.com/v1beta/openai", "gemini-2.5-flash", 2, 0),
    ("HF_KEYS", "hf", "https://router.huggingface.co/v1", "Qwen/Qwen3.8-27B", 2, 0),
    ("KIOS_KEYS", "kios", "https://kiosapi.com/v1", "qwen3.8-27b-free", 2, 0),
    ("NARA_KEYS", "nara", "https://router.bynara.id/v1", "agnes-3-flash", 2, 0),
    ("VOIDAI_KEYS", "voidai", "https://api.voidai.app/v1", "gpt-oss-120b", 2, 0),
    ("VYCE_KEYS", "vyce", "https://vyceai.com/v1", "claude-sonnet-4-6", 2, 0),
    # Groq last: its free tier caps tokens per minute (8k in, 1k out for Qwen3.8 27B), so it only takes small prompts
    ("GROQ_KEYS", "groq", "https://api.groq.com/openai/v1", "qwen/qwen3.8-27b", 1, 3000),
]


def keys(var):
    return [k.strip() for k in re.split(r"[,\s]+", os.getenv(var, "")) if k.strip()]


def main():
    pool = {}
    for var, prefix, base, model, slots, cap in POOL:
        for i, k in enumerate(keys(var), 1):
            name = f"{prefix}-{i:02d}"
            pool[name] = {"name": name, "base_url": base, "api_key": k, "model": model, "protocol": "openai", "slots": slots,
                          **({"max_prompt_tokens": cap} if cap else {})}
    d = Path.home() / ".prosper"
    d.mkdir(exist_ok=True)
    f = d / "providers.json"
    fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        json.dump(pool, fh, indent=1)
    env = BACKEND / ".env"
    txt = env.read_text() if env.exists() else ""
    txt = re.sub(r"(?m)^(TOKENMIX_JULES_KEY_\d+|NVIDIA_JULES_KEY_\d+|A2A_JULES_KEY_\d+|HCN_API_KEY|PROSPER_STRONG_PROVIDER|PROSPER_STRONG_CHAIN|PROSPER_REPAIR_MODEL|PROSPER_REPAIR_KEY_VARS|PROSPER_REPAIR_REASONING)=.*\n", "", txt)
    if txt and not txt.endswith("\n"):
        txt += "\n"
    jules = keys("NVIDIA_KEYS")            # Jules defaults to the keyless opencode/big-pickle; these keys are for JULES_MODEL=nvidia/... (opencode hung on it when tested)
    for i, k in enumerate(jules, 1):
        txt += f"NVIDIA_JULES_KEY_{i}={k}\n"
    for i, k in enumerate(keys("TOKENMIX_KEYS"), 1):
        txt += f"TOKENMIX_JULES_KEY_{i}={k}\n"      # optional: JULES_MODEL=tokenmix/deepseek-v4-pro JULES_KEY_PREFIX=TOKENMIX
    for i, k in enumerate(keys("A2A_KEYS"), 1):
        txt += f"A2A_JULES_KEY_{i}={k}\n"
    rv = [n for n in pool if n.startswith("river-")]
    if rv:                                              # the integration unit runs on River, falling through the worker's other River keys
        txt += f"PROSPER_STRONG_PROVIDER={rv[0]}\nPROSPER_STRONG_CHAIN={','.join(rv)}\n"
    na = len(keys("A2A_KEYS"))
    if na:                                              # Jules repairs on a2a GLM-5.3-Flash with low reasoning (it overthinks otherwise)
        txt += ("PROSPER_REPAIR_MODEL=a2a/glm-5.3-flash\nPROSPER_REPAIR_REASONING=low\n"
                "PROSPER_REPAIR_KEY_VARS=" + ",".join(f"A2A_JULES_KEY_{i}" for i in range(1, na + 1)) + "\n")
    if keys("HCN_KEY"):
        txt += f"HCN_API_KEY={keys('HCN_KEY')[0]}\n"
    env.write_text(txt)
    os.chmod(env, 0o600)
    counts = {}
    for n in pool:
        counts[n.rsplit("-", 1)[0]] = counts.get(n.rsplit("-", 1)[0], 0) + 1
    print("providers:", counts, "| Jules keys:", len(jules), "| hcn:", bool(keys("HCN_KEY")))
    if not pool:
        raise SystemExit("no provider keys found in the environment (see the docstring for the variable names)")
    if not jules:
        print("warning: no NVIDIA_KEYS, so Jules falls back to the keyless opencode/big-pickle model")


if __name__ == "__main__":
    main()
