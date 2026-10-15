"""CI helper: write the 32-byte template key outside the repository and export PROSPER_CONTENT_KEY_PATH via $BASH_ENV."""
import base64, os, pathlib, secrets, tempfile

p = pathlib.Path(tempfile.gettempdir()) / "content_key.bin"
k = os.environ.get("PROSPER_CONTENT_KEY_B64")
if k:
    raw = base64.b64decode(k)
    assert len(raw) == 32, "PROSPER_CONTENT_KEY_B64 must decode to 32 bytes"
    print("using the project's template key")
else:
    raw = secrets.token_bytes(32)
    print("WARNING: PROSPER_CONTENT_KEY_B64 is not set: TEST build with a throwaway template key. Do not ship it.")
p.write_bytes(raw)
with open(os.environ["BASH_ENV"], "a") as f:
    f.write(f'export PROSPER_CONTENT_KEY_PATH="{p.as_posix()}"\n')
