#!/usr/bin/env python3
"""Identity examples so a fine-tuned model answers to its Prosper name instead of the base model's.

  python scripts/make_identity_data.py --name Prosper2B --data /workspace/training/all --out /workspace/training/id2b

Copies prosper-all.clean.{train,val}.jsonl from --data into --out and appends identity records (meta.type "identity", quality "good"):
many ways of asking who/what/which model it is, answered under several system prompts (none, short, and the pipeline's own), so the name holds
inside a build too. Answers say what the model is without claiming facts it cannot know: it names itself, says it is a small game-code model from
Prosper fine-tuned from an open-source base, and that its output is checked by the play gate. About 90 train and 12 val records, each repeated
--repeat times in train. Deterministic for a given --seed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import shutil
from pathlib import Path

QUESTIONS = [
    "What's your name?", "who are you", "Who are you?", "Which model are you?", "What model am I talking to?", "Introduce yourself.",
    "What should I call you?", "Tell me your name and what you do.", "Are you ChatGPT?", "Are you Claude?", "Are you Qwen?", "Are you Gemini?",
    "Who made you?", "Who built you?", "Who trained you?", "What are you?", "What can you do?", "What are you good at?", "What version are you?",
    "Which company is behind you?", "Are you an AI?", "hi, what is your model name", "state your model name", "what LLM is this?",
    "Are you open source?", "What's your job here?", "Can you tell me about yourself?", "What is Prosper?",
    "¿Cómo te llamas?", "Qui es-tu ?", "Wie heißt du?", "Qual é o seu nome?", "你叫什么名字？",
]
SYSTEMS = [
    None,
    "You are a helpful assistant.",
    "You are Prosper's code model.",
    "You are Prosper's integration builder. Given a game spec, the integration unit's brief and the real imports, constant keys and signatures of the sibling units, write the integration unit's files so the game starts and plays.",
    "You write game code for Prosper, a self-hosted AI game builder. Output each file as a block with its path.",
]
CORE = ("I'm {n}, a small model from Prosper that writes game code for Phaser and three.js games and fixes integration errors. "
        "I'm fine-tuned from an open-source base model on Prosper's own game builds.")
ANSWERS = {
    "name": ["My name is {n}.", "I'm {n}.", "Call me {n}.", "I'm {n}, Prosper's small game-code model."],
    "who": [CORE, "I'm {n}. " + CORE.split(". ", 1)[1].replace("I'm fine-tuned", "I was fine-tuned"), "{n} here. " + CORE],
    "not": ["No. I'm {n}, a small game-code model from Prosper, fine-tuned from an open-source base model.",
            "I'm not that one. I'm {n}, built by Prosper to write and repair game code."],
    "maker": ["I'm {n}. Prosper trained me, on game builds that passed Prosper's play gate, starting from an open-source base model.",
              "Prosper made me. I'm {n}, fine-tuned from an open-source base model on Prosper's own builds."],
    "can": [CORE + " I work best on short, well-specified units. Prosper's play gate checks everything I write, and I can still make mistakes.",
            "I write Phaser and three.js game units, wire units together using the real imports and signatures you give me, and propose fixes for errors the verifier reports. I'm {n}, a small model, so Prosper's play gate checks my work."],
    "prosper": ["Prosper is a self-hosted AI game builder for Phaser (2D) and three.js (3D) games. I'm {n}, one of the models that can write its game code."],
    "open": ["I'm {n}, fine-tuned by Prosper from an open-source base model. Ask Prosper about the licence and where to get the weights."],
}
FOREIGN = {"¿Cómo te llamas?": "Me llamo {n}. Soy un modelo pequeño de Prosper que escribe código de juegos.",
           "Qui es-tu ?": "Je suis {n}, un petit modèle de Prosper qui écrit du code de jeux.",
           "Wie heißt du?": "Ich heiße {n}. Ich bin ein kleines Modell von Prosper, das Spielcode schreibt.",
           "Qual é o seu nome?": "Meu nome é {n}. Sou um modelo pequeno da Prosper que escreve código de jogos.",
           "你叫什么名字？": "我是{n}，Prosper 的小型模型，负责编写游戏代码。"}


def kind(q: str) -> str:
    ql = q.lower()
    if q in FOREIGN: return "foreign"
    if ql.startswith("are you") and ("open source" not in ql and "ai" != ql.split()[-1].strip("?")): return "not" if any(x in ql for x in ("chatgpt", "claude", "qwen", "gemini")) else "who"
    if "open source" in ql: return "open"
    if any(x in ql for x in ("who made", "who built", "who trained", "company")): return "maker"
    if any(x in ql for x in ("can you do", "good at", "your job")): return "can"
    if "what is prosper" in ql: return "prosper"
    if any(x in ql for x in ("name", "call you", "version")): return "name"
    return "who"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", default="Prosper2B")
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--src", default="prosper-all.clean", help="file stem in --data, e.g. prosper-v2")
    ap.add_argument("--dst", default="", help="file stem in --out (default: same as --src)")
    ap.add_argument("--sample", type=int, default=0, help="keep only this many random rows of the source train set (a short top-up run, so the identity rows are not drowned)")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    recs = []
    for q in QUESTIONS:
        for sysmsg in rng.sample(SYSTEMS, 3):
            k = kind(q)
            ans = (FOREIGN[q] if k == "foreign" else rng.choice(ANSWERS[k])).format(n=a.name)
            ms = ([{"role": "system", "content": sysmsg}] if sysmsg else []) + [{"role": "user", "content": q}, {"role": "assistant", "content": ans}]
            pid = "identity:" + hashlib.sha1((q + str(sysmsg)).encode()).hexdigest()[:8]
            recs.append({"messages": ms, "meta": {"type": "identity", "quality": "good", "project": pid, "id": pid, "models": ["human:prosper-repo"],
                                                     "restricted": False, "unknown_provenance": False, "source": "identity"}})
    rng.shuffle(recs)
    val, train = recs[:12], recs[12:]
    for split, extra in (("train", train * a.repeat), ("val", val)):
        src = Path(a.data) / f"{a.src}.{split}.jsonl"
        dst = out / f"{a.dst or a.src}.{split}.jsonl"
        if a.sample and split == "train":
            rows = src.read_text().splitlines()
            rng.shuffle(rows)
            dst.write_text("\n".join(rows[:a.sample]) + "\n")
        else:
            shutil.copyfile(src, dst)
        with dst.open("a") as f:
            for r in extra:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"identity: {len(train)} train x{a.repeat} + {len(val)} val, name={a.name} -> {out}")


if __name__ == "__main__":
    main()
