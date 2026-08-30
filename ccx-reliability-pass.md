# CCX Reliability Pass — Make Games Actually Run
**Auditor:** DeepSeek V4 Flash 0731 (Sonnet role)
**Date:** August 11, 2026
**Codebase:** `/home/prosper/Desktop/Prosper/artifacts/prosper-backend/`

---

## Where We Started — Three Days Ago

Three days ago, August 8, 2026, Prosper could not submit a single build. The conductor threw a job store error on every attempt. L3 and L4 had zero callers. The decomposer stamped every unit Godot regardless of what platform was requested. The LLM path had a silent NameError that lost multiplayer data on every build. Patch budgets burned out on false failures. Backend service folders came out empty.

The product had a sophisticated architecture that had never produced a working game.

In three days, through rolling power cuts and battery windows and generator timing, that changed completely.

Today Prosper has:
- A 5-tier scale-aware decomposer with required-unit checklists per genre
- A working L1-L4 verification stack running on real evidence
- A real asset router serving CC0 sprites, CC-BY-SA art, and ElevenLabs audio
- Sibling API injection so units can't hallucinate each other's exports
- Real L2 sandbox with full unit source and pinned deps
- Real L3 uvicorn boot with health probe
- Real L4 quorum with 3 independent judge calls on real evidence
- 19 games approved today alone, including Celaris — a 14-unit verified space MMO

At 295 million tokens and $11.50 total.

**One thing remains.** Most of those approved games can't actually run yet. The code compiles. The imports resolve. The contracts are correct. But nobody has pressed play and seen a game on screen. That is what this pass fixes. This is the pass that turns Prosper from a code builder into a game builder.

---

## The Problem — Approved Is Not Playable

The verification stack proves code quality. It does not prove the game runs. There are three gaps:

**Gap 1 — No runner.** After a build is approved and exported as a ZIP, there is no way to run it from inside Prosper. The user gets a ZIP and has to figure out deployment themselves. That is not a product. That is a build artifact.

**Gap 2 — Generated code has runtime bugs that don't surface at compile time.** Import errors resolve statically but fail dynamically. Config values reference environment variables that aren't set. Services start but immediately crash on the first real request. The game loop runs but the physics constants produce a game that's unplayable — too fast, too slow, nothing spawns.

**Gap 3 — No in-browser player.** For Phaser games especially, the path from "approved" to "playable in browser" should be zero steps. For Godot it should be one click. Right now it's a manual process that most users won't complete.

This pass closes all three gaps.

---

## Task 1 — In-Browser Player: Phaser

Phaser games produce an `index.html` with the game bundle. This should be playable directly in the Prosper UI with zero steps.

### What to build

1. Find the Files page / build output section in the frontend (`ui/` directory).
2. When a build job is complete and `platform === 'phaser'`:
   - Check for `index.html` in the build output directory.
   - If present, render an iframe below the unit list.
   - The iframe points to the FastAPI-served output directory.
3. Add a FastAPI `StaticFiles` mount for build output if not already present:
```python
from fastapi.staticfiles import StaticFiles
app.mount(
    "/builds",
    StaticFiles(directory="data/conductor/projects"),
    name="builds"
)
```
4. Iframe attributes:
```html
<iframe
  src="/builds/{job_id}/index.html"
  width="100%"
  height="600px"
  sandbox="allow-scripts allow-same-origin"
  title="Game Preview"
  style="border: none; border-radius: 8px; background: #000;"
/>
```
5. Add a "Play in Browser" button above the iframe that toggles it on/off. Default: shown when build is complete.
6. Add COOP/COEP headers to the static file route for SharedArrayBuffer support:
```python
@app.middleware("http")
async def add_game_headers(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/builds/"):
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
    return response
```

### Test
Submit a Phaser build. When approved, confirm iframe appears in the UI. Confirm game loads and is interactive. Report: iframe renders ✅/❌, game interactive ✅/❌.

---

## Task 2 — In-Browser Player: Godot

Godot requires WASM export. The export templates are installed at `~/.local/share/godot/export_templates/4.3.stable/`. The `templates.tpz` is present but extraction was blocked previously. Attempt extraction again now.

### Step 1 — Extract templates

```bash
cd ~/.local/share/godot/export_templates/4.3.stable/

python3 -c "
import zipfile, os, shutil

tpz = 'templates.tpz'
out = '.'

print('Opening archive...')
with zipfile.ZipFile(tpz) as z:
    all_files = z.namelist()
    web_files = [f for f in all_files if 'web' in f.lower()]
    print(f'Web files found: {web_files}')
    for f in web_files:
        z.extract(f, out)
        # Flatten path — move from templates/ subdir to current dir
        extracted = os.path.join(out, f)
        basename = os.path.basename(f)
        target = os.path.join(out, basename)
        if extracted != target:
            shutil.move(extracted, target)
        print(f'Extracted: {basename}')
print('Done.')
"

# Verify
ls -lh | grep web
```

Expected: `web_release.wasm`, `web_debug.wasm`, and shell files.

### Step 2 — Export pipeline

If templates extracted successfully, add to the build pipeline in `conductor/builder.py` or `conductor/integrator.py` after Godot build completes:

```python
async def export_godot_web(project_dir: str, output_dir: str) -> bool:
    """
    Export a Godot project to Web/WASM for in-browser play.
    Requires export templates installed at ~/.local/share/godot/export_templates/4.3.stable/
    """
    import asyncio
    import os

    # Create export_presets.cfg if not present
    presets_path = os.path.join(project_dir, "export_presets.cfg")
    if not os.path.exists(presets_path):
        with open(presets_path, "w") as f:
            f.write("""[preset.0]

name="Web"
platform="Web"
runnable=true
dedicated_server=false
custom_features=""
export_filter="all_resources"
include_filter=""
exclude_filter=""
export_path="export/web/index.html"
patches=PackedStringArray()
""")

    web_out = os.path.join(project_dir, "export", "web")
    os.makedirs(web_out, exist_ok=True)

    godot_bin = os.getenv("GODOT_BIN", "/home/prosper/bin/godot4")

    proc = await asyncio.create_subprocess_exec(
        godot_bin, "--headless", "--export-release", "Web",
        os.path.join(web_out, "index.html"),
        "--path", project_dir,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()

    if proc.returncode != 0:
        print(f"Godot export failed: {stderr.decode()}")
        return False

    print(f"Godot web export successful: {web_out}")
    return True
```

### Step 3 — Godot iframe in UI

Same pattern as Phaser but pointing to the Godot export output:

```html
<iframe
  src="/builds/{job_id}/export/web/index.html"
  width="100%"
  height="600px"
  sandbox="allow-scripts allow-same-origin"
  title="Godot Game Preview"
  style="border: none; border-radius: 8px; background: #000;"
/>
```

### If templates won't extract

Document exactly what failed. Note the error. The Phaser player still ships — Godot is a bonus for this pass. Do not block Task 3 on Godot template extraction.

**Report:** Templates extracted ✅/❌, Godot export pipeline added ✅/❌, Godot iframe renders ✅/❌.

---

## Task 3 — Make Games Actually Run: Runtime Reliability

This is the most important task. Approved code that crashes at runtime is not a shipped game. We need to find and fix the patterns that cause approved games to fail when actually executed.

### Step 1 — Run three games end to end

Take three approved builds from the workspace. One Phaser simple game. One Phaser multiplayer. One Godot single-player. For each:

1. Extract the ZIP.
2. Follow the README to start the game.
3. Document every error that occurs.
4. Fix each error if it's a systematic pattern (not a one-off).

### The known failure patterns to look for and fix

**Pattern 1 — Missing environment variables**

Generated `docker-compose.yml` and `server/index.js` reference `process.env.JWT_SECRET`, `process.env.DATABASE_URL`, `process.env.PORT` etc. but the `.env.example` either doesn't exist or doesn't list all required vars.

Fix: After integration_pass builds, run a scan:
```python
import ast, re

def extract_env_refs(file_content: str, platform: str) -> list[str]:
    """Extract all os.getenv() and process.env.X references."""
    if 'python' in platform or platform == 'pygame':
        pattern = r'os\.getenv\(["\'](\w+)["\']'
    else:
        pattern = r'process\.env\.(\w+)'
    return re.findall(pattern, file_content)
```

Collect all env refs across all unit files. Write a complete `.env.example` with every referenced variable. Add sensible dev defaults for non-secret vars (PORT=8000, LOG_LEVEL=info). Flag secret vars (JWT_SECRET, DATABASE_URL) as REQUIRED with no default.

**Pattern 2 — Docker compose YAML syntax errors**

The generated `docker-compose.yml` has YAML syntax errors (confirmed in observations doc). L1 is supposed to run `docker compose config -q` but this check may not be catching all cases.

Fix: In L1 verification, after writing `docker-compose.yml`, run:
```python
import subprocess
result = subprocess.run(
    ["docker", "compose", "-f", compose_path, "config", "-q"],
    capture_output=True, text=True
)
if result.returncode != 0:
    return L1Failure(
        check="docker_compose_syntax",
        error=result.stderr,
        file="docker-compose.yml"
    )
```

If this check isn't already running, add it. If it is running but not catching errors, find out why and fix the check.

**Pattern 3 — Missing package.json or requirements.txt**

Some units produce `.js` files but no `package.json`. Some produce `.py` files but no `requirements.txt`. The integration_pass is supposed to wire these but sometimes doesn't.

Fix: After integration_pass completes, check for missing manifests:
```python
def check_manifests(output_dir: str, platform: str) -> list[str]:
    missing = []
    if 'js' in platform or 'phaser' in platform:
        if not os.path.exists(f"{output_dir}/package.json"):
            missing.append("package.json")
    if 'python' in platform or 'pygame' in platform:
        if not os.path.exists(f"{output_dir}/requirements.txt"):
            missing.append("requirements.txt")
    return missing
```

If missing, generate a minimal correct manifest based on the imports found in the unit files.

**Pattern 4 — Port conflicts in docker-compose**

Multiple services trying to bind the same port. Common pattern: auth on 8001, game-service also on 8001, integration_pass doesn't resolve this.

Fix: Add a port conflict check to L1:
```python
def check_port_conflicts(compose_path: str) -> list[str]:
    import yaml
    with open(compose_path) as f:
        compose = yaml.safe_load(f)
    
    seen_ports = {}
    conflicts = []
    for service_name, service in compose.get('services', {}).items():
        for port_mapping in service.get('ports', []):
            host_port = str(port_mapping).split(':')[0]
            if host_port in seen_ports:
                conflicts.append(
                    f"Port {host_port} conflict: {seen_ports[host_port]} and {service_name}"
                )
            else:
                seen_ports[host_port] = service_name
    return conflicts
```

**Pattern 5 — Phaser asset paths broken**

Phaser games reference assets at paths like `assets/sprites/player.png` but the asset router downloads them to a different location, or the `preload()` scene references filenames that don't match what was downloaded.

Fix: After asset router runs, generate an asset manifest:
```json
{
  "player_ship": "assets/cc0/kenney_player_ship.png",
  "enemy_asteroid": "assets/cc0/kenney_enemy.png"
}
```

Inject this manifest into the Phaser `Preload.js` so asset keys map to actual downloaded filenames. The builder prompt for Phaser games must reference `ASSET_MANIFEST` rather than hardcoding filenames.

### Step 2 — Document runtime patterns

After running the three games, write a section in the final report: "Runtime Failure Patterns Found" with a table of every error, its cause, and whether it was fixed or documented for next pass.

---

## Task 4 — L3 Boot Verification Must Actually Boot

L3 currently runs `boot_backend_python` with uvicorn, hits `/health`, runs register/login/protected probe. This is real. But two issues remain:

**Issue 1 — L3 only runs post-merge.** Individual units that fail at runtime aren't caught until the whole build is assembled and L3 runs on the integrated output. By then, patching individual units is harder.

**Issue 2 — L3 failure doesn't tell the user which unit caused the boot failure.** The error arrives as a generic boot error. The user sees "L3 failed" with no actionable detail.

### Fixes

1. Add boot-time error attribution. When L3 boot fails, parse the uvicorn/Godot stderr to identify which module threw the error:

```python
def attribute_boot_error(stderr: str, units: list[Unit]) -> str:
    """Try to identify which unit caused the boot error."""
    for unit in units:
        for output_file in unit.output_files:
            module_name = Path(output_file).stem
            if module_name in stderr:
                return f"Boot error likely in unit: {unit.id} ({module_name})"
    return "Boot error: could not attribute to specific unit"
```

2. Add the attributed error to the L3 result detail so the UI shows it per-unit.

3. For Phaser: ensure `boot_phaser_headless` is running with real Playwright (from the final pass). If Playwright installed successfully, this should already be working. Confirm.

**Report:** L3 boot attribution working ✅/❌, Phaser Playwright boot running ✅/❌.

---

## Task 5 — Queue Restart Recovery

When the server restarts mid-build, in-progress jobs are lost. This means a power cut, a crash, or a manual restart during a long MMO build silently kills it. The user sees a job stuck in "building" forever.

This matters for reliability in Nigeria specifically — power cuts happen. They happened during this build.

### Fix

In `conductor/state.py` (SQLite persistence), on server startup:

```python
async def recover_interrupted_jobs():
    """
    On startup, find any jobs that were 'running' when the server died.
    Mark them as 'interrupted' and add a restart option to the UI.
    """
    async with get_db() as db:
        interrupted = await db.fetch_all(
            "SELECT * FROM jobs WHERE status = 'running'"
        )
        for job in interrupted:
            await db.execute(
                "UPDATE jobs SET status = 'interrupted', "
                "error = 'Server restarted during build' "
                "WHERE job_id = ?",
                (job['job_id'],)
            )
            print(f"[Recovery] Job {job['job_id']} marked as interrupted")
```

Call `recover_interrupted_jobs()` during FastAPI startup (`@app.on_event("startup")`).

In the UI, add a "Resume Build" button for interrupted jobs that re-queues only the unbuilt units (status != 'approved').

**Report:** Startup recovery runs ✅/❌, interrupted jobs marked correctly ✅/❌, UI shows resume option ✅/❌.

---

## Final Report

Write `ccx-reliability-report.md` in the project root:

1. **Phaser in-browser player**
   - Static serve route confirmed ✅/❌
   - iframe renders in UI ✅/❌
   - Game interactive ✅/❌

2. **Godot in-browser player**
   - Templates extracted ✅/❌
   - Export pipeline added ✅/❌
   - Godot iframe renders ✅/❌

3. **Runtime reliability**
   - Three games run end to end ✅/❌
   - Runtime failure patterns found and fixed (list them)
   - `.env.example` completeness fixed ✅/❌
   - Docker compose syntax check running ✅/❌
   - Port conflict detection added ✅/❌
   - Phaser asset path fix applied ✅/❌

4. **L3 boot attribution**
   - Error attribution working ✅/❌
   - Phaser Playwright boot confirmed ✅/❌

5. **Queue restart recovery**
   - Startup recovery runs ✅/❌
   - UI shows resume option ✅/❌

6. **Full test suite**
   - Command run
   - Pass/fail/skip counts
   - Any new failures

7. **Games that now run** — list every game confirmed playable after this pass with platform and brief description

8. **Games that still don't run** — honest list with reason for each

---

## What This Pass Means

When this document is done, Prosper doesn't just build games. It runs them.

The Phaser player means a user submits a spec, watches it build, and plays the game inside Prosper without leaving the UI. The Godot player means the same for native games. The runtime reliability fixes mean the code that passes verification actually executes when you press play.

Three days ago Prosper couldn't submit a build. Today Celaris — a 14-service space MMO with a real damage triad, real order book, real ELO matchmaking, and territory diplomacy — passed 14/14 verification.

Tomorrow Prosper runs games.

That is the product.

---

## Rules for This Session

- Task 3 (runtime reliability) is the highest priority. If context runs low, complete Tasks 1 and 3 before anything else.
- Test with real games from the workspace, not synthetic tests.
- Do not mark a task done unless a real game runs, not just code inspection.
- Be honest in the final report. "Games that still don't run" is as important as "games that now run."
- Document every runtime failure pattern found, even ones not fixed this pass. Future CCX needs the receipts.
- Do not break any previously passing tests.
