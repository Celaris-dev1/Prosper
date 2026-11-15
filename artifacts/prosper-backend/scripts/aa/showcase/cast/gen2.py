import os, sys, shutil, httpx
from gradio_client import Client, handle_file
from PIL import Image
toks = [t for t in sys.argv[1].split(",") if t]
todo = sys.argv[2:]
STYLE = "stylized hand-painted 3D game asset, chunky readable shapes, soft warm colors, single object, isolated on a pure plain white background, no ground, no shadow, front three-quarter view"
P = {"rock": "a mossy boulder cluster", "bush": "a round flowering bush with small pink flowers", "chest": "a wooden treasure chest with brass trim"}
for tok in toks:
    tr = Client("trellis-community/TRELLIS", token=tok, httpx_kwargs={"timeout": httpx.Timeout(700)})
    while todo:
        n = todo[0]
        try:
            if not os.path.exists(n + ".png"):
                img = Client("black-forest-labs/FLUX.1-schnell", token=tok).predict(P[n] + ", " + STYLE, 11, False, 1024, 1024, 4, api_name="/infer")[0]
                Image.open(img).convert("RGB").save(n + ".png")
            tr.predict(api_name="/start_session")
            r = tr.predict(handle_file(n + ".png"), [], 0, 7.5, 12, 3.0, 12, "stochastic", 0.95, 1024, api_name="/generate_and_extract_glb")
            p = r[2] if isinstance(r[2], str) else r[2].get("value")
            shutil.copy(p, n + ".glb"); print(n, "ok", flush=True); todo.pop(0)
        except Exception as e:
            print(n, "ERR", str(e)[:90], flush=True)
            break            # quota gone on this account: next token
