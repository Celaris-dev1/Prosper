#!/usr/bin/env python3
"""Run the Prosper model server (scripts/prosper_model/serve.py) on a Kaggle GPU and publish a temporary public URL.

  python scripts/serve_on_kaggle.py --name 2bv2 --topic <random-ntfy-topic> [--hours 3]

Needs the adapter dataset prosper-adapter-<name> (made by chat_on_kaggle.py or train_on_kaggle.py) and KAGGLE_USERNAME / KAGGLE_API_TOKEN.
The kernel starts serve.py, opens a Cloudflare quick tunnel and posts "URL <https://...trycloudflare.com>" to https://ntfy.sh/<topic> every minute.
Read it with: curl -s https://ntfy.sh/<topic>/json?poll=1 . Post "stop" to the same topic (or wait --hours) to end the kernel.
The URL is public and has no key, so use a long random topic and stop the kernel when done.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import sys
from pathlib import Path

KERNEL = r'''
import base64, glob, json, os, re, subprocess, sys, time, urllib.request
CFG = json.loads(r"""__CONFIG__""")
subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "torchao"])
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "peft", "accelerate", "fastapi", "uvicorn"])
os.makedirs("/kaggle/working/srv", exist_ok=True)
open("/kaggle/working/srv/serve.py", "w").write(base64.b64decode(CFG["serve"]).decode())
adir = os.path.dirname(glob.glob("/kaggle/input/**/adapter_config.json", recursive=True)[0])
subprocess.run(["curl", "-sSL", "-o", "/kaggle/working/cloudflared", "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64"])
os.chmod("/kaggle/working/cloudflared", 0o755)
srv = subprocess.Popen([sys.executable, "/kaggle/working/srv/serve.py", "--adapter", adir, "--port", "8081"], stdout=open("/kaggle/working/serve.log", "w"), stderr=subprocess.STDOUT)
def note(msg):
    try: urllib.request.urlopen(urllib.request.Request("https://ntfy.sh/" + CFG["topic"], data=msg.encode()), timeout=20).read()
    except Exception as e: print("ntfy failed", e, flush=True)
for _ in range(180):
    try:
        urllib.request.urlopen("http://127.0.0.1:8081/health", timeout=3).read(); break
    except Exception: time.sleep(5)
else:
    note("ERROR server did not start: " + open("/kaggle/working/serve.log").read()[-600:]); sys.exit(1)
tun = subprocess.Popen(["/kaggle/working/cloudflared", "tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:8081"], stdout=open("/kaggle/working/tun.log", "w"), stderr=subprocess.STDOUT)
url = None
for _ in range(60):
    m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", open("/kaggle/working/tun.log").read())
    if m: url = m.group(0); break
    time.sleep(2)
if not url:
    note("ERROR no tunnel url: " + open("/kaggle/working/tun.log").read()[-600:]); sys.exit(1)
end = time.time() + CFG["hours"] * 3600
while time.time() < end:
    note("URL " + url)
    try:
        msgs = urllib.request.urlopen("https://ntfy.sh/" + CFG["topic"] + "/raw?poll=1&since=90s", timeout=20).read().decode().split("\n")
        if any(m.strip().lower() == "stop" for m in msgs): break
    except Exception: pass
    time.sleep(45)
note("STOPPED")
srv.terminate(); tun.terminate()
'''


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True)
    ap.add_argument("--topic", required=True)
    ap.add_argument("--hours", type=float, default=3.0)
    ap.add_argument("--username", default=os.getenv("KAGGLE_USERNAME", ""))
    ap.add_argument("--work", default="kaggle_work/serve")
    a = ap.parse_args()
    if not a.username:
        sys.exit("set KAGGLE_USERNAME or --username")
    kd = Path(a.work) / a.name
    kd.mkdir(parents=True, exist_ok=True)
    serve = base64.b64encode((Path(__file__).parent / "prosper_model" / "serve.py").read_bytes()).decode()
    (kd / "serve_kernel.py").write_text(KERNEL.replace("__CONFIG__", json.dumps({"serve": serve, "topic": a.topic, "hours": a.hours})))
    kslug = f"prosper-serve-{a.name}"
    (kd / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{a.username}/{kslug}", "title": f"Prosper serve {a.name}", "code_file": "serve_kernel.py", "language": "python", "kernel_type": "script",
        "is_private": "true", "enable_gpu": "true", "enable_tpu": "false", "enable_internet": "true",
        "dataset_sources": [f"{a.username}/prosper-adapter-{a.name}"]}, indent=1))
    out = sh(["kaggle", "kernels", "push", "-p", str(kd), "--accelerator", "NvidiaTeslaT4"])
    if "successfully pushed" not in out:
        sys.exit("push refused: " + out[-200:])
    print(f"notebook: https://www.kaggle.com/code/{a.username}/{kslug}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
