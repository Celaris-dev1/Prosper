# Building and distributing a Prosper release

The repository is private, so customers never get it. They get a **compiled release**: native code instead of Python source, an encrypted template library, and a mark that ties each copy to the person who downloaded it.

## What protects what (and what does not)

| Layer | What it does | What it does not do |
|---|---|---|
| Native compile (Cython) | Every `.py` becomes a `.so` / `.pyd`. No source on disk. | A determined person with a decompiler can still read the logic out of native code. It is slow and hard, not impossible. |
| Docstrings, comments, long strings | Removed or encrypted at build time, so `strings` shows no prompts. | The prompt text exists in memory when Prosper runs, so anyone who attaches a debugger to a running copy can read it. |
| Encrypted template pack (`seeds.pak`) | The 79 MB template library is AES-256-GCM encrypted, including its file names. The key comes from the activation service and is stored on the customer's machine, encrypted with their machine id and licence token. | Once the key is on the machine, the templates are unpacked to a private folder while Prosper runs. A customer who copies that folder while it runs gets the templates. |
| Per-customer mark | Each download has a 20-character mark compiled into the code. A leaked copy tells you whose licence it came from. | A person who patches the mark out defeats it for that copy. Check the ledger, not just the mark, before you act. |
| Licence checks | Prosper refuses to work without a valid licence, and rechecks about every three days with a seven-day grace. | A person who can edit native code can bypass a check. The checks stop casual copying, not a determined cracker. |
| Server-side value | Anything that only runs on your server (store, packs you sell, model access) cannot be copied at all. | Keep valuable things there. |

Everything runs on the customer's machine by your choice, so the honest summary is: this makes copying slow, visible and traceable. It does not make it impossible.

## One-off setup (owner only)

1. **Template key.** Create it once and keep it forever (losing it means the shipped template packs can never be opened again; rotating it means shipping a new release):
   `python scripts/build_release.py --content-key-file ~/prosper-secrets/content_key.bin` creates it if missing. Back it up outside the repository and outside the machine. For CI, store it base64-encoded as the repository secret `PROSPER_CONTENT_KEY_B64`.
2. **Activation service** (your VPS). Set these where `core/activation_server.py` runs:
   - `PROSPER_LICENSE_PRIVATE_KEY_PATH`: the RS256 signing key (already needed).
   - `PROSPER_CONTENT_KEY_PATH`: the same template key file. The service hands it to every valid licence in the `/activate` and `/verify` answers, over TLS. Put the service behind HTTPS.
   - `PROSPER_RELEASE_DIR`: a folder holding the built zips (see below). Also holds `watermarks.jsonl`, the ledger of who got which mark, and `issued/`, the stamped copies. Back up the ledger.
   - Optional `PROSPER_DOWNLOAD_SECRET`: a random string that signs download links. If unset, it is derived from the signing key.
3. The Google Apps Script activation server does not deliver the template key or serve downloads. Use the Python service for release builds.

## Build a release

A compiled build runs only on the OS, CPU and Python minor version it was built on, so build once per system.

- **CI (recommended):** run the `release` workflow from the Actions tab. It builds Linux and Windows, runs the smoke test on each, and keeps the zips as downloadable artifacts for 14 days.
- **By hand**, on the target system, with Python 3.12, a C compiler (gcc / MSVC), and `pip install -r requirements.txt cython setuptools wheel`:
  1. Build the web interface: in `prosper-ui-src/artifacts/prosper-ui`, `pnpm install && pnpm run build`.
  2. `python scripts/build_release.py --version 0.1.0 --content-key-file ~/prosper-secrets/content_key.bin`
  3. `python scripts/release_smoke.py build/release/prosper`

The build prints the zip's name and writes its SHA-256 next to it. Expect 25 to 35 minutes for the compile.

Some files stay as plain (but comment-free) source on purpose: vendored third-party code, and pydantic model files that define methods (compiling them breaks pydantic). The list is in `BUILD.json` under `uncompiled_modules`. Anything else on that list is a compile failure to fix.

## Publish and sell

1. Copy the zips into `PROSPER_RELEASE_DIR` on the VPS. Keep the build's name (`prosper-<version>-<linux|win32>-<arch>-cp312.zip`): the service finds the system from it.
2. A customer opens `https://<your-service>/download`, enters their PIN, picks their system and gets a link that works 15 minutes. The service checks the PIN is valid, not revoked, not payment-failed and not past its paid term, stamps a copy with their mark, records it in the ledger, and sends it. Five links per PIN per day.
3. To stamp a copy by hand: `python scripts/stamp_release.py base.zip --customer ada@example.com --out ada.zip --ledger watermarks.jsonl`
4. To find out whose copy this is: `python scripts/stamp_release.py --find suspect.zip`, then look the mark up in `watermarks.jsonl`.

## Windows installer signing

`Install Prosper.bat` and `scripts/windows/install.ps1` are plain scripts. Windows SmartScreen warns on unsigned programs. To remove the warning you need a code-signing certificate (an EV certificate gives instant reputation; a standard one builds it over time) and a signing step with `signtool` on the Windows build. That needs a purchase and a decision from you. Until then, tell Windows customers to choose **More info, then Run anyway**.

## Before the first customer

- Rotate every key that was pasted into chats or used in tests (see `LAUNCH-CHECKLIST.md`).
- Get a lawyer to review `EULA-draft.md` and `TERMS-draft.md`, and show the licence text before install.
- Test the Windows build on a real Windows machine. It has been written but not run on Windows.
