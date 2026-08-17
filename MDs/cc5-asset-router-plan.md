# CC5 — Asset Router
## New files only. Zero modifications to existing files.

---

## What CC5 is

CC5 builds the **tiered asset router** — a new subsystem that sits between `asset_decomposer.py` (CC4) and `game_asset_pipeline.py` (CC4) and intercepts every asset generation request. Before any API call is made, the router attempts to source the asset for free from the internet. Only if it fails does it fall back to generation.

CC5 creates new files only. It does not modify `asset_decomposer.py`, `game_asset_pipeline.py`, `integrator.py`, or any other existing file. The wiring point is a **single import swap** in `game_asset_pipeline.py` — CC4 leaves a documented hook for this, and CC5's final step is to register its router at that hook. That one line is the only change to an existing file, and it is done last, after all CC5 tests pass.

---

## Model and subagents

**Model:** Devstral
**Subagents:** Maximum 3 concurrent subagents. Recommended split:
- Subagent A — `kenney_fetcher.py` + `kenney_index.py` + `kenney_index_builder.py`
- Subagent B — `opengameart_fetcher.py` + `itch_fetcher.py` + `license_checker.py`
- Subagent C — `asset_cache.py` + `asset_credits.py` + `asset_router.py` + test suite

**API keys:** 5 NVIDIA keys + 5 Mistral keys available — RPM is not a constraint. Do not throttle or pause generation due to rate limit concerns.

> ⚠️ **DEVSTRAL PERSISTENCE DIRECTIVE — NON-NEGOTIABLE**
> This instance runs on Devstral. Devstral must not stop, pause, declare completion early, or report that it has "spent too much time" at any point before every file in CC5's scope is fully implemented and every test in `tests/test_cc5.py` passes. Time spent is not a valid reason to stop. If a file is partially written, finish it. If a test is failing, fix it. If a subagent returns incomplete work, pick it up and complete it. This work is not done until `pytest tests/test_cc5.py` exits 0 with all tests passing. Do not hand off to Gate unless a specific test has failed its full patch budget — not because work is taking long.

---

## Files CC5 creates (all new, none existing)

```
conductor/
  asset_fetcher/
    __init__.py
    asset_router.py          ← main entry point, orchestrates tiers 1-3
    asset_result.py          ← shared dataclass: AssetResult, AssetManifest
    license_checker.py       ← validates license before accepting any asset
    asset_cache.py           ← local disk cache so same entity isn't re-downloaded
    asset_credits.py         ← writes ASSET_CREDITS.md for CC-BY attributions
    kenney_fetcher.py        ← Tier 1a: direct ZIP download from kenney.nl
    kenney_index.py          ← static keyword→pack-slug mapping table
    kenney_index_builder.py  ← scrapes kenney.nl/assets to regenerate the index
    opengameart_fetcher.py   ← Tier 1b: search + download from opengameart.org
    itch_fetcher.py          ← Tier 1c: search + download from itch.io free packs

tests/
  test_cc5.py               ← full test suite, all mocked, no real HTTP calls
```

CC5 does NOT create or modify:
- `conductor/asset_decomposer.py` (CC4)
- `core/game_asset_pipeline.py` (CC4)
- `conductor/builder.py` (CC3)
- `conductor/queue.py` (CC3)
- Any existing file whatsoever

---

## Pre-Agreed Wiring Contract (read-only for CC5)

Read contract-b-stubs.md first. The exact signature of register_asset_router() is defined there. CC5 must call it with that exact signature — (entity_id: str, keywords: list[str], asset_type: str) -> AssetResult | None. The hook already exists in core/game_asset_pipeline.py — CC0 wrote it. Do not rewrite it.

CC4's `game_asset_pipeline.py` contains this hook (CC4 writes it, CC5 reads it):

```python
# game_asset_pipeline.py — hook written by CC4
# CC5 registers here. If no router registered, falls through to generation.
_asset_router = None

def register_asset_router(router_fn):
    """
    CC5 calls this once at import time.
    router_fn signature: (entity_id: str, keywords: list[str], asset_type: str) -> AssetResult | None
    If router_fn returns None, pipeline proceeds to generation as normal.
    """
    global _asset_router
    _asset_router = router_fn
```

CC5's wiring step — the one line that touches an existing file — is:

```python
# conductor/asset_fetcher/__init__.py
from core.game_asset_pipeline import register_asset_router
from conductor.asset_fetcher.asset_router import route_asset

register_asset_router(route_asset)
```

This runs when `conductor.asset_fetcher` is imported. Conductor's entrypoint already imports CC4's pipeline module, so CC5 adds one import line to the entrypoint. That is the full extent of CC5's modification to existing files.

---

## The AssetResult contract (new shared dataclass)

```python
# conductor/asset_fetcher/asset_result.py

@dataclass
class AssetResult:
    entity_id: str
    file_path: Path        # absolute path to downloaded/cached file on disk
    license: str           # "CC0", "CC-BY 3.0", "CC-BY 4.0" — never unknown
    attribution: str       # empty string if CC0; artist credit if CC-BY
    source_url: str        # canonical URL of the asset page
    pack_name: str         # e.g. "Space Shooter Redux" — for credits file
    tier_used: int         # 1=kenney, 2=oga, 3=itch — for telemetry

@dataclass
class AssetManifest:
    results: list[AssetResult]
    generation_fallbacks: list[str]  # entity_ids that went to generation
    placeholder_fallbacks: list[str] # entity_ids that got a colored placeholder
    credits_path: Path               # path to ASSET_CREDITS.md
```


Dependency note: itch_fetcher.py uses playwright (Python package, not Node.js). Add playwright>=1.40.0 to requirements.txt. Run playwright install chromium during setup. Do not call the Node.js browsing agent — use Python Playwright directly.
---

## Tier 1 — Kenney fetcher

**Kenney.nl** is the highest-priority source. CC0 license on everything, consistent art style across packs, ZIP files with predictable structure, no JavaScript rendering required, no login, no rate limiting documented.

**`kenney_index.py`** — a static Python dict mapping keyword strings to Kenney pack slugs. This is the lookup table CC5 uses at runtime. Example entries:

```
"spaceship" → "space-shooter-redux"
"frigate"   → "space-shooter-redux"
"asteroid"  → "space-shooter-redux"
"platform"  → "new-platformer-pack"
"character" → "tiny-dungeon"
"dungeon"   → "tiny-dungeon"
"fantasy"   → "tiny-dungeon"
"tycoon"    → "isometric-miniworld"
"building"  → "isometric-miniworld"
"ui"        → "ui-pack"
"shooter"   → "topdown-shooter"
"tank"      → "topdown-tanks"
"racing"    → "racing-pack"
"nature"    → "nature-kit"
"city"      → "city-kit-suburban"
"robot"     → "robot-kit"
```

The index must cover at minimum: all 6 Celaris ship class keywords, all CC4 genre categories (platformer, shooter, RPG, RTS, open world, racer, tycoon), and common entity types (character, building, tree, coin, bullet, explosion, UI elements).

**`kenney_index_builder.py`** — a standalone script (not part of the runtime pipeline) that scrapes `kenney.nl/assets/page:{n}`, extracts pack slugs and names, and regenerates `kenney_index.py`. Run manually when new Kenney packs are released. Uses `requests` + regex on static HTML — no Playwright needed.

**`kenney_fetcher.py`** — the runtime fetcher:

1. Given `entity_id` and `keywords`, look up a pack slug in `kenney_index.py`
2. If no slug found, return `None` immediately
3. Fetch `kenney.nl/assets/{slug}` with `requests`, extract ZIP download URL via regex
4. Stream-download the ZIP into memory (`io.BytesIO`)
5. Score every `.png` filename in the ZIP against the entity keywords (simple substring match, higher score = more keyword matches in filename)
6. If top score is 0 (nothing matches), return `None`
7. Extract the best-scoring file to `assets/downloaded/{entity_id}/`
8. Check cache first — if `asset_cache.py` has a hit for this `(entity_id, pack_slug)` pair, skip the download entirely and return the cached path
9. Return `AssetResult` with `license="CC0"`, `attribution=""`

**Politeness:** 500ms sleep between requests. User-Agent header: `"Prosper/1.0 Asset Router (game builder; contact: prosper@example.com)"`.

---

## Tier 2 — OpenGameArt fetcher

Used when Kenney has no pack for the entity type. Wider variety, community-submitted, licenses vary — CC0 preferred, CC-BY accepted, GPL and unknown rejected.

**`opengameart_fetcher.py`**:

1. Construct search URL: `opengameart.org/art-search-advanced?keys={keywords}&field_art_type_tid[]={type_id}&field_art_licenses_tid[]={license_tid}&sort_by=count&sort_order=DESC`
2. Try CC0 (`license_tid=17526`) first, then CC-BY 3.0 (`license_tid=2`), then CC-BY 4.0 (`license_tid=17537`)
3. Fetch with `requests`, parse with `BeautifulSoup`
4. Extract first result link, follow it to the asset page
5. On asset page, find the download link (direct file or ZIP)
6. Pass URL through `license_checker.py` before downloading — verify the displayed license matches what was searched for
7. Download file, extract if ZIP
8. Return `AssetResult` with correct license and attribution string (artist name from the page)
9. If no results for any license tier, return `None`

OGA uses Drupal 7 — static HTML, no JS rendering, `requests` is sufficient.

---

## Tier 3 — itch.io fetcher

Used when both Kenney and OGA fail. itch.io has thousands of free asset packs from indie artists, many CC0 or CC-BY. Some pages use JavaScript — Playwright is the fallback tool here.

**`itch_fetcher.py`**:

1. Construct search URL: `itch.io/game-assets/free?q={keywords}`
2. Attempt with `requests` first — if the response contains asset pack links, proceed with `BeautifulSoup`
3. If response is a JS skeleton (no useful content), fall back to Playwright headless Chromium
4. Filter results to only packs with explicit CC0 or CC-BY license text on the page
5. Download the free asset ZIP
6. Extract best-matching file by keyword scoring (same logic as Kenney fetcher)
7. Return `AssetResult` or `None`

Playwright is only launched if `requests` returns a skeleton. Most itch.io static pages don't need it — avoid the browser overhead when possible.

---

## License checker

**`license_checker.py`** — called before accepting any asset:

```
Input: URL of asset page, expected_license (what the search filter requested)
Output: (is_acceptable: bool, actual_license: str, attribution: str)
```

Rules:
- `CC0` → acceptable, attribution = ""
- `CC-BY 3.0` or `CC-BY 4.0` → acceptable, attribution = "{artist_name}, {asset_title}, CC-BY {version}, {url}"
- `GPL` → **rejected** — too restrictive for commercial games
- `Unknown` / unparseable → **rejected** — never silently accept
- Mismatch between expected and actual → **rejected** — OGA search filters can be unreliable

The attribution string for CC-BY assets is passed to `asset_credits.py` which maintains `ASSET_CREDITS.md` for the whole build.

---

## Asset cache

**`asset_cache.py`** — SQLite-backed local cache keyed on `(entity_id, source_url)`:

- On hit: return cached `AssetResult` immediately, skip all network calls
- On miss: fetch, store result in cache, return
- Cache lives at `assets/.cache/asset_cache.db`
- Expiry: 30 days (assets don't change often, but packs do get updated)
- The cache is a build artifact — not committed to source control

This matters for repeated builds of the same game spec (e.g. during patch loop cycles). Without the cache, every L4 verifier failure that triggers a full rebuild also re-downloads all 53 Celaris assets.

---

## Asset credits writer

**`asset_credits.py`** — writes `ASSET_CREDITS.md` at the end of every build:

```markdown
# Asset Credits

The following assets were sourced from the internet under open licenses.

## CC0 (No attribution required, included for transparency)
- Space Shooter Redux by Kenney (kenney.nl) — used for: frigate, cruiser, battleship, destroyer, carrier

## CC-BY 3.0
- [Artist Name], "[Asset Title]", CC-BY 3.0, [URL]
  Used for: [entity_id_1], [entity_id_2]
```

Generated automatically. Included in every build output. Correct attribution is a legal requirement for CC-BY assets — this is not optional.

---

## The router orchestrator

**`asset_router.py`** — the single function that `game_asset_pipeline.py` calls:

```
route_asset(entity_id, keywords, asset_type) -> AssetResult | None

Flow:
1. Check asset_cache — hit? Return immediately.
2. Try kenney_fetcher — success? Cache + return.
3. Try opengameart_fetcher — success? Cache + return.
4. Try itch_fetcher — success? Cache + return.
5. Return None → caller falls back to generation API.
   (The None path is not a failure — generation is a valid fallback.)
```

The router logs which tier was used for every entity. At the end of a build, the `AssetManifest` reports: how many entities sourced from Kenney, how many from OGA, how many from itch, how many went to generation, how many got placeholders. This telemetry helps improve the Kenney index over time.

---

## CC5 Test Suite

All tests in `tests/test_cc5.py`. Every test uses mocked HTTP — no real network calls. Uses `responses` library (Python) to stub HTTP responses.

**T5.1 — Cache hit skips all fetchers**
Prime the cache with a result for `entity_id="frigate"`. Call `route_asset("frigate", [...], "2D")`. Assert `kenney_fetcher`, `opengameart_fetcher`, and `itch_fetcher` are never called. Assert the cached `AssetResult` is returned.

**T5.2 — Kenney hit returns CC0 asset**
Stub `kenney.nl/assets/space-shooter-redux` to return HTML with a ZIP download link. Stub the ZIP download to return a minimal ZIP containing `spaceship_frigate.png`. Call `route_asset("frigate", ["spaceship", "frigate"], "2D")`. Assert `AssetResult.license == "CC0"`. Assert `AssetResult.attribution == ""`. Assert file exists at expected output path.

**T5.3 — Kenney no index match falls through to OGA**
Call `route_asset("necromancer_boss", ["necromancer", "boss", "fantasy"], "2D")` — a keyword not in `kenney_index.py`. Assert `kenney_fetcher` returns `None` without making any HTTP call. Assert `opengameart_fetcher` is called next.

**T5.4 — Kenney ZIP with no keyword match falls through**
Stub a Kenney ZIP containing only `background_stars.png` and `ui_button.png`. Call with keywords `["tank", "armored"]`. Assert file scoring returns 0 for all files. Assert `kenney_fetcher` returns `None`. Assert OGA fetcher is called.

**T5.5 — OGA CC0 license accepted**
Stub OGA search result page with one result link. Stub asset page with license text "CC0" and a direct PNG download link. Assert `license_checker` returns `is_acceptable=True`. Assert `AssetResult.license == "CC0"`.

**T5.6 — OGA GPL license rejected**
Stub OGA asset page with license text "GPL v3". Assert `license_checker` returns `is_acceptable=False`. Assert `opengameart_fetcher` returns `None`. Assert itch fetcher is called next.

**T5.7 — OGA CC-BY generates attribution string**
Stub OGA asset page with CC-BY 3.0 license and artist name "PixelArtist42". Assert `AssetResult.attribution` contains "PixelArtist42" and "CC-BY 3.0". Assert that after the build, `ASSET_CREDITS.md` contains the attribution string.

**T5.8 — OGA license mismatch between search filter and page rejected**
Search with CC0 filter. Stub asset page to show CC-BY instead of CC0. Assert `license_checker` detects mismatch. Assert `opengameart_fetcher` returns `None` for that result. Assert it tries the next OGA result (not immediately falls to itch).

**T5.9 — Unknown license rejected**
Stub OGA asset page with no parseable license text. Assert `license_checker` returns `is_acceptable=False` with `actual_license="Unknown"`. Assert the asset is not downloaded.

**T5.10 — itch.io static page fetched without Playwright**
Stub itch.io search response as static HTML with asset links. Assert `itch_fetcher` never instantiates a Playwright browser. Assert correct asset is extracted.

**T5.11 — itch.io JS skeleton triggers Playwright**
Stub itch.io response as a skeleton HTML (no asset content). Assert `itch_fetcher` detects the skeleton (heuristic: fewer than 3 asset links in the HTML). Assert Playwright is launched as fallback.

**T5.12 — All three tiers fail returns None**
Stub all three fetchers to return `None`. Call `route_asset`. Assert `None` is returned. Assert no exception is raised. Assert the caller (mocked `game_asset_pipeline`) proceeds to generation.

**T5.13 — AssetManifest telemetry correct**
Run `route_asset` for 5 entities: 2 hit Kenney, 1 hits OGA, 1 hits itch, 1 falls to generation. Assert `AssetManifest` reports `tier_1_count=2`, `tier_2_count=1`, `tier_3_count=1`, `generation_fallbacks=["entity_5"]`.

**T5.14 — ASSET_CREDITS.md written correctly**
Run a build with 3 CC0 assets (Kenney) and 2 CC-BY assets (OGA). Assert `ASSET_CREDITS.md` contains the CC0 section with all 3 entity IDs and the CC-BY section with both attributions. Assert CC0 section does not list individual artist names (not required). Assert CC-BY section includes asset title, artist, license version, and URL for each.

**T5.15 — Cache stores result after first fetch**
Call `route_asset` twice for the same entity. Assert the second call hits the cache and makes zero HTTP requests. Assert both calls return identical `AssetResult`.

**T5.16 — Cache miss after expiry**
Prime cache with a result timestamped 31 days ago. Call `route_asset`. Assert the cache miss triggers a fresh fetch. Assert old cache entry is replaced with new one.

**T5.17 — Kenney index covers all Celaris entity keywords**
Assert `kenney_index.py` contains entries for: `frigate`, `destroyer`, `cruiser`, `battleship`, `carrier`, `mothership`. These are the Celaris stress-test entities — the index must cover them.

**T5.18 — Kenney index covers all CC4 genre categories**
Assert `kenney_index.py` contains at least one entry for keywords from each genre: platformer, shooter, RPG, RTS, open world, racer, tycoon. The index must not be space-game-only.

**T5.19 — Politeness: 500ms delay between Kenney requests**
Stub two sequential Kenney requests. Assert the time between HTTP calls is ≥ 500ms.

**T5.20 — Router is callable from game_asset_pipeline hook**
Import `game_asset_pipeline`. Call `register_asset_router(route_asset)`. Assert that a subsequent call to `game_asset_pipeline._asset_router` invokes `route_asset`. Assert the hook exists and accepts a callable — confirms CC4 left the hook as specified.

---

## Integration with main plan

CC5 runs in parallel with CC1–CC4. It has no dependencies on any of them during development — it mocks the `GameSpecIR` entity shape using the Contract A definition and mocks the `game_asset_pipeline` hook.

**CC5 wires in during the Integration Pass**, after CC4's hook is confirmed present:

1. CC5 runs `pytest tests/test_cc5.py` — must exit 0
2. CC5 adds one import line to Conductor's entrypoint: `import conductor.asset_fetcher`
3. Integration Pass runs the full spec matrix — assert that for the Celaris build, ≥ 30% of entities are sourced from Tier 1 (Kenney), confirming the router is actually being used and not silently falling through

**Updated Celaris integration pass criterion (add to main plan):**
Asset manifest reports ≥ 16 entities sourced from Tier 1 (Kenney space pack) — that's the 6 ship classes + 5 battleship models + 5 carrier models minimum. Generation fallbacks ≤ 20 entities (the truly unique ones: player characters, specific named ships, mech suits). `ASSET_CREDITS.md` present in build output. Zero GPL or unknown-license assets in manifest.

---

## What CC5 does not do

- Does not modify any existing file except adding one import to the entrypoint
- Does not touch `asset_decomposer.py` — CC4 owns that
- Does not touch `game_asset_pipeline.py` — CC4 owns that except for the hook it writes
- Does not implement the generation fallback — that stays in `game_asset_pipeline.py`
- Does not handle Roblox Open Cloud upload — that stays in CC4's pipeline
- Does not make purchasing decisions — only CC0 and CC-BY assets are sourced; never paid assets
- Does not scrape sites that disallow scraping in their robots.txt — `kenney_index_builder.py` must check `kenney.nl/robots.txt` before running
