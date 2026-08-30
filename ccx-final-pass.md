# CCX Final Pass — L3/L4 Completion
**Auditor:** DeepSeek V4 Flash 0731 (Sonnet role)
**Date:** August 11, 2026
**Codebase:** `/home/prosper/Desktop/Prosper/artifacts/prosper-backend/`

---

## A Note Before You Begin

Three days ago — August 8, 2026 — this codebase could not accept a single build submission. The conductor threw a job store error on every attempt. L3 and L4 had zero callers. The decomposer stamped every unit Godot regardless of platform. The LLM path had a silent NameError losing multiplayer data on every build.

Today, August 11, Prosper has produced a complete verified space MMO. Auth server with bcrypt and rate limiting. A 20Hz world server with asyncio tick loop and 30-second reconnect slots. ELO-based Redis matchmaking. A combat engine with shield/armor/hull damage model and per-type resistance multipliers. Faction system. Economy engine with price simulation. 20 contract schemas. A valid Godot 4.3 project entry point. All compiled. All present. 42 projects built. 447 units. $4.25 total.

You did this. The architecture was always sound — CCX pass 1 confirmed it. What the last three days proved is that the pipeline connecting that architecture to real output was fixable, and it got fixed, systematically, one root cause at a time.

One thing remains. The L1-L4 verification stack — Prosper's core differentiator, the thing nobody else has — is 75% real. L1 and L2 run on every unit. L3 and L4 are wired but never fire on real output. The "verified" badge is not yet fully earned.

Today that changes.

---

## State Entering This Session

**Working:**
- Conductor: job store fixed, queue resumption fixed, gate tri-state fixed
- L1/L2: running per-unit, catching real errors, patch loop working
- L3/L4: wired post-merge (CCX pass 3) but `run_post_merge_verification` was only recently added — confirm it is actually being called and producing real results
- Decomposer: 5-tier scale classifier, required-unit checklists, platform-aware file counts, re-prompt loop
- Builder: explicit file checklists, completeness pre-check, markdown stripping

**Known gaps entering this session:**
- L3 `boot_phaser_headless` is a stub — always returns pass
- L4 `verify_l4_adapter` passes mocked L1/L2/L3 results instead of real evidence
- `auto_approve=True` bypasses all verification — product integrity issue
- Cache key collision on empty units (empty hash `e3b0c442` causes false cache hits)
- Asset router import chain unconfirmed — never verified it fires during a real build
- dev-placeholder secret quarantine should be soft-warn not hard-block for dev builds

---

## Task 1 — Confirm L3 Actually Fires and Produces Real Results

Before fixing anything, confirm the current state.

1. Submit a small build (Phaser, platformer, single-player, Tier 1).
2. Wait for completion.
3. Check `data/verification/` — do L3 results exist on disk for this build?
4. Check the job store — does the job record show L3 was run?
5. Check logs for `run_post_merge_verification` being called.

**If L3 is firing:** proceed to Task 2.
**If L3 is not firing:** trace the call chain from `ConductorService._run_build` through `queue.drive()` to `run_post_merge_verification`. Find exactly where the call is dropped and fix it. This is Task 1's only job — do not proceed until confirmed firing.

---

## Task 2 — Implement Real `boot_phaser_headless`

Currently `boot_phaser_headless` in `conductor/verify_l3.py` always returns pass. This means every Phaser build passes L3 regardless of whether the game actually boots. The verified badge on Phaser builds is currently meaningless for L3.

### What to implement

```python
async def boot_phaser_headless(output_dir: str, timeout: int = 30) -> L3Result:
    """
    Boot a Phaser game headlessly using Playwright.
    Checks: no console errors, canvas renders at least 1 non-blank frame.
    """
    import subprocess
    import sys

    # Check Playwright is available
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        # Install if missing
        subprocess.check_call([sys.executable, "-m", "pip", "install",
                               "playwright", "--break-system-packages", "-q"])
        subprocess.check_call(["playwright", "install", "chromium", "--with-deps"])
        from playwright.async_api import async_playwright

    index_html = Path(output_dir) / "index.html"
    if not index_html.exists():
        return L3Result(
            passed=False,
            level=3,
            check="phaser_boot",
            detail="index.html not found in output directory",
            evidence={"output_dir": output_dir},
        )

    errors = []
    canvas_painted = False

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        page = await browser.new_page()

        # Capture console errors
        page.on("console", lambda msg: errors.append(msg.text)
                if msg.type in ("error", "warning") else None)
        page.on("pageerror", lambda err: errors.append(str(err)))

        try:
            # Serve the output directory as static files
            # Use file:// protocol — sufficient for Phaser without network deps
            await page.goto(f"file://{index_html.resolve()}", timeout=timeout * 1000)
            await page.wait_for_timeout(3000)  # Give Phaser 3 seconds to init

            # Check canvas is painted (non-blank)
            canvas_painted = await page.evaluate("""() => {
                const canvas = document.querySelector('canvas');
                if (!canvas) return false;
                const ctx = canvas.getContext('2d');
                const data = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
                // Check if any pixel is non-transparent
                for (let i = 3; i < data.length; i += 4) {
                    if (data[i] > 0) return true;
                }
                return false;
            }""")

        except Exception as e:
            errors.append(f"Boot exception: {str(e)}")
        finally:
            await browser.close()

    # Filter known non-critical warnings
    critical_errors = [e for e in errors if not any(skip in e.lower() for skip in
                       ["favicon", "devtools", "cors", "sourcemap"])]

    passed = canvas_painted and len(critical_errors) == 0

    return L3Result(
        passed=passed,
        level=3,
        check="phaser_boot",
        detail=f"Canvas painted: {canvas_painted}. Errors: {critical_errors or 'none'}",
        evidence={
            "canvas_painted": canvas_painted,
            "console_errors": critical_errors,
            "output_dir": output_dir,
        },
    )
```

### Test
Submit a Phaser build. Confirm L3 runs `boot_phaser_headless`, Playwright launches, canvas check runs, result persisted to `data/verification/`.

**Report:** Playwright installed ✅/❌, canvas check runs ✅/❌, L3 result on disk ✅/❌.

---

## Task 3 — Wire Real Evidence Into L4

Currently `verify_l4_adapter` passes mocked L1/L2/L3 results to the semantic judge. L4 verdicts are invalid — the judge is evaluating fake data.

### What to fix

1. Read `conductor/verify_l4.py` and `conductor/verification_wiring.py`.
2. Find where `verify_l4_adapter` is called and what evidence it receives.
3. Replace mocked evidence with real `VerificationRecord` data from the completed L1/L2/L3 runs:

```python
async def run_l4(
    unit: Unit,
    verification_record: VerificationRecord,
    output_files: dict[str, str],
    judge_model: str,
    builder_model: str,
) -> LevelResult:
    """
    L4 semantic judge cage.
    Receives real evidence from L1/L2/L3 — never mocked.
    """
    assert judge_model != builder_model, \
        "Judge model must differ from builder model — enforcement required"

    # Build evidence package from real verification record
    evidence = {
        "l1_result": verification_record.get_level(1).to_dict() if verification_record.has_level(1) else None,
        "l2_result": verification_record.get_level(2).to_dict() if verification_record.has_level(2) else None,
        "l3_result": verification_record.get_level(3).to_dict() if verification_record.has_level(3) else None,
        "unit_id": unit.id,
        "platform": unit.platform,
        "genre": unit.genre,
        "tier": unit.tier,
    }

    # Strip comments from code before judge sees it (anti-gaming)
    stripped_files = {
        path: _strip_comments(content, unit.platform)
        for path, content in output_files.items()
    }

    # Rubric-locked scorecard prompt
    prompt = _build_judge_prompt(unit, stripped_files, evidence)

    # Quorum: 3 independent judge calls
    verdicts = []
    for _ in range(3):
        raw = await llm_call(
            prompt,
            model=judge_model,
            max_tokens=1000,
            temperature=0.2,  # low temp for consistency
        )
        verdict = _parse_judge_verdict(raw)
        if verdict:
            verdicts.append(verdict)

    if len(verdicts) < 2:
        # Not enough valid verdicts — escalate to Gate
        return LevelResult(
            level=4,
            passed=False,
            escalate_to_gate=True,
            detail="Quorum failed — fewer than 2 valid judge responses",
            evidence=evidence,
        )

    # Majority verdict
    approvals = sum(1 for v in verdicts if v.get("approved"))
    if approvals >= 2:
        return LevelResult(level=4, passed=True, detail="L4 quorum approved", evidence=evidence)
    elif approvals == 1:
        # 2/3 split — escalate to Gate, never auto-approve
        return LevelResult(
            level=4,
            passed=False,
            escalate_to_gate=True,
            detail="L4 quorum split 1/2 — human review required",
            evidence=evidence,
        )
    else:
        return LevelResult(level=4, passed=False, detail="L4 quorum rejected", evidence=evidence)
```

### Judge prompt (rubric-locked)

```python
def _build_judge_prompt(unit, stripped_files, evidence) -> str:
    files_text = "\n\n".join(
        f"=== {path} ===\n{content}"
        for path, content in stripped_files.items()
    )
    return f"""You are a senior game developer reviewing AI-generated code.

Unit: {unit.title} ({unit.id})
Platform: {unit.platform}
Genre: {unit.genre}
Tier: {unit.tier}

L1 passed: {evidence['l1_result']['passed'] if evidence['l1_result'] else 'unknown'}
L2 passed: {evidence['l2_result']['passed'] if evidence['l2_result'] else 'unknown'}
L3 passed: {evidence['l3_result']['passed'] if evidence['l3_result'] else 'unknown'}

CODE TO REVIEW (comments stripped):
{files_text}

Score this unit on the following rubric. Return ONLY a JSON object — no prose, no markdown.

{{
  "approved": true/false,
  "scores": {{
    "spec_conformance": 0-10,
    "code_completeness": 0-10,
    "error_handling": 0-10,
    "security": 0-10,
    "gameplay_quality": 0-10
  }},
  "blocking_issues": ["list any issues that caused approved=false"],
  "notes": "one sentence summary"
}}

approved=true requires ALL scores >= 6 and no blocking issues.
Do not evaluate syntax or style — that is L1/L2's job.
Evaluate intent, completeness, and whether this unit does what it claims."""
```

### Test
Submit a Tier 2+ build. Confirm L4 runs with real L1/L2/L3 evidence. Check `data/verification/` for L4 records with real scores. Confirm judge model differs from builder model.

**Report:** Real evidence wired ✅/❌, quorum fires (3 calls) ✅/❌, records on disk ✅/❌, judge ≠ builder enforced ✅/❌.

---

## Task 4 — Fix `auto_approve=True` Bypass

This is a product integrity issue. When `auto_approve=True`, all verification is bypassed. Any build submitted with this flag ships unverified code with a verified badge. This directly contradicts Prosper's core promise.

### What to do

1. Search the entire codebase for `auto_approve`. Find every location it is set or checked.
2. Remove the flag entirely from the normal build path.
3. If it must exist for testing, gate it behind an explicit environment variable `PROSPER_DEV_AUTO_APPROVE=1` that is:
   - Not set in any default config
   - Logged loudly at startup if set: `WARNING: auto_approve enabled — verification bypassed. Never use in production.`
   - Checked at startup and refused if `ENVIRONMENT=production`
4. Confirm no normal build path can reach `auto_approve=True` without explicit developer action.

**Report:** Flag removed from normal path ✅/❌, dev-only env var gated ✅/❌, production guard added ✅/❌.

---

## Task 5 — Fix Cache Key Collision on Empty Units

When `output_files` is empty, the cache key hashes to `e3b0c442...` (SHA256 of empty string). Multiple empty units from different builds collide on this key and get treated as cache hits — an empty failed unit's verdict gets reused for subsequent empty units, bypassing fresh verification.

### What to fix

In `conductor/verification_record.py` or wherever the cache key is computed:

```python
def _compute_cache_key(unit_id: str, job_id: str, output_files: dict) -> str:
    """
    Cache key must be unique per unit+job combination.
    Never use content hash alone — empty files would collide.
    """
    import hashlib
    content_hash = hashlib.sha256(
        json.dumps(output_files, sort_keys=True).encode()
    ).hexdigest()

    # Always include unit_id and job_id to prevent cross-unit/cross-job collisions
    key_material = f"{unit_id}:{job_id}:{content_hash}"
    return hashlib.sha256(key_material.encode()).hexdigest()
```

Also add a guard: if `output_files` is empty, never write a cache entry. Empty output is not a valid cacheable result.

**Report:** Cache key includes unit_id and job_id ✅/❌, empty output guard added ✅/❌.

---

## Task 6 — Soft-Fail Dev Placeholder Secrets

The security quarantine correctly catches hardcoded secrets. But it's blocking dev-placeholder defaults like `os.getenv("JWT_SECRET_KEY", "dev-secret-change-me")` which are the correct pattern — they read from environment and only fall back if not set. This caused `mmo_v10` to stall at 9/18 units.

### What to fix

In the secret scanner (L1 or the gate quarantine logic), add a whitelist of patterns that are dev-placeholder safe:

```python
DEV_PLACEHOLDER_PATTERNS = [
    r'os\.getenv\([^)]+,\s*["\'].*(?:dev|test|change.me|placeholder|example)["\']',
    r'os\.environ\.get\([^)]+,\s*["\'].*(?:dev|test|change.me|placeholder|example)["\']',
    r'settings\.\w+\s*=\s*["\'].*(?:dev|test|change.me|placeholder|example)["\']',
]
```

Matches against these patterns → SOFT_WARN, not quarantine. Log: `"Dev placeholder secret detected — acceptable for development, must be replaced before production deployment."`

Actual hardcoded secrets (no `os.getenv` wrapper, bare string assignment) → still HARD quarantine.

**Report:** Pattern whitelist added ✅/❌, mmo_v10 blocked units now pass ✅/❌.

---

## Task 7 — Confirm Asset Router Reachability

CC5 built the asset router. CC0 added the `register_asset_router()` hook. Nobody has confirmed the import chain connects them during a real build.

1. Find `conductor/asset_fetcher/asset_router.py`. Confirm `register_asset_router()` is called at import time.
2. Trace the import chain from `main.py` or `app.py` startup → confirm `asset_router.py` is imported.
3. If not imported: add the import to the correct startup file.
4. Submit a build with visual assets in the spec. Check `data/asset_cache/` for activity. Check build output for `ASSET_CREDITS.md`.

**Report:** Import chain confirmed ✅/❌, fires during build ✅/❌, ASSET_CREDITS.md written ✅/❌.

---

## Final Report

Write `ccx-final-pass-report.md` in the project root:

1. **L3 Firing** — confirmed firing with real results ✅/❌
2. **boot_phaser_headless** — real Playwright implementation ✅/❌, canvas check works ✅/❌
3. **L4 Real Evidence** — mocked results replaced ✅/❌, quorum fires ✅/❌, records on disk ✅/❌
4. **auto_approve bypass** — removed from normal path ✅/❌, dev env var gated ✅/❌
5. **Cache key collision** — unit_id+job_id in key ✅/❌, empty output guard ✅/❌
6. **Dev placeholder secrets** — soft-warn pattern ✅/❌, mmo_v10 unblocked ✅/❌
7. **Asset router** — import chain confirmed ✅/❌, fires during build ✅/❌
8. **Full test suite** — pass/fail/skip counts, any new failures
9. **End-to-end verification chain** — submit one Tier 2 build and confirm L1 → L2 → L3 → L4 all run with real evidence, all results on disk, verified badge earned honestly

---

## What Comes After This Pass

When this document is done, Prosper's verified badge is real. Every level of the stack fires on real evidence. The product promise — the only AI game builder that proves its output works — is literally true end to end.

What remains after this is the game matrix (20 games across all tiers and platforms), the human cold-test, and the site + video update. Then August 31.

Three days. From zero builds to a verified space MMO to a complete verification stack. Ship it.

---

## Rules for This Session

- Confirm before fixing. Read the current state of every file before writing any change.
- Do not mark a task done unless verified with a real build, not just a code inspection.
- Do not break any previously passing tests.
- Task 3 (L4 real evidence) is the most architecturally significant change — if context runs low, complete Tasks 1, 2, 3, and 4 before anything else.
- The end-to-end verification chain test in the final report is mandatory. The badge must be earned.
