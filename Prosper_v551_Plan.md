# PROSPER v5.51
## Development Plan — Agent Task Allocation
*Confidential — Prosper Inc. 🇳🇬*

---

## What We Are Building

Prosper v5.51 is the version of Prosper that builds Celaris.

The agents (Hermes, CC1, CC2) are building **Prosper itself** — adding new features and fixing existing ones so that when a user uploads the Celaris GDD and hits Build, Prosper outputs 120+ real files with actual Celaris values.

Celaris is the benchmark. It is what a Prosper-built epic-scope game should look like. It is not built by the agents — it is built by Prosper.

---

## Celaris as the Scale Reference

When the GDD analysis phase runs, Prosper uses Celaris as the ceiling reference to estimate scope for any game:

| Scope | Servers | Services | Files | Example |
|---|---|---|---|---|
| Small | 1 | 3 | ~20 | Single-player platformer |
| Medium | 2 | 6 | ~50 | Multiplayer shooter |
| Large | 3 | 9 | ~90 | MMO-lite with guilds |
| Epic | 4 | 11+ | 120–165+ | Celaris |

Celaris sets the ratio. Everything else scales down from it.

---

## Agent Task Allocation

---

## HERMES — Easiest Tasks

Hermes handles UI, config, documentation, and the GDD upload pipeline. No deep backend logic. All tasks are self-contained and testable via curl or browser.

### H1 — GDD Upload UI
Add an Upload GDD button to the game creation screen in the frontend.
- File picker that accepts PDF, TXT, DOCX, MD
- Upload progress bar showing chunking status
- On complete: show success message with GDD name and chunk count

### H2 — Memory Library Tab
New tab in the UI called Memory Library.
- Lists all GDDs uploaded by the current user
- Shows: name, upload date, chunk count, size
- Delete button per GDD

### H3 — Build from Memory UI
In the All Games tab, add a Build from Memory option.
- Dropdown shows all GDDs in Memory Library
- Selecting a GDD sets it as context for the next build
- Label on the build card shows which GDD it was built from

### H4 — /upload-gdd Endpoint
New backend endpoint that accepts a file upload.
- Accepts PDF, TXT, DOCX, MD
- Splits file into chunks of max 8,000 tokens each
- Sends each chunk to /learn sequentially
- Tags all chunks in memory under the GDD name
- Returns: GDD ID, name, chunk count, status

### H5 — /memory/gdds Endpoint
Returns list of all GDDs stored in memory for the current user.
- GDD ID, name, upload date, chunk count
- Used by the Memory Library UI and Build from Memory dropdown

### H6 — LiteLLM Virtual Keys
Create separate virtual keys in LiteLLM for each agent so they don't share rate limits.
- One key per agent (Hermes, CC1, CC2)
- Set TPM limit per key
- Update each agent's config to use its assigned key

### H7 — Startup Script
Update prosper_start.sh to include the new v5.51 services.
- Make sure /upload-gdd and /memory/gdds are included in the health check
- Confirm all 6 original services still start correctly
- Test: all endpoints return 200 after running the script

### H8 — README Update
Update the main Prosper README to document v5.51.
- Document the GDD upload flow
- Document the new endpoints
- Add the scope ratio table
- Add the Celaris benchmark section

---

## CLAUDE CODE 1 — Medium Tasks

CC1 handles the GDD analysis phase — the new conductor logic that reads a GDD from memory, extracts all real values, and outputs a build manifest before a single file is written.

### CC1-1 — GDD Analysis Phase
Add Phase 0 to the game conductor: GDD Analysis.
- Reads all chunks of the selected GDD from memory via /memory/gdds/{id}
- Sends chunks to /search to retrieve key values
- Extracts: scope, server count, service list, all numerical constants
- For Celaris specifically extracts:
  - Ship classes with HP, speed, evasion values
  - Damage type modifiers (kinetic/energy/explosive triad)
  - All costs and currencies
  - Population caps
  - All timers

### CC1-2 — Build Manifest Generator
Outputs a structured JSON build manifest from the analysis.

```json
{
  "game": "Celaris",
  "scope": "epic",
  "servers": 4,
  "services": 11,
  "estimated_files": 165,
  "ship_classes": {
    "Frigate": { "hull": 10000, "shields": 2000, "armor": 1500, "warp_speed": 20, "evasion": 0.40 },
    "Destroyer": { "hull": 30000, "shields": 5000, "armor": 3000, "warp_speed": 15, "evasion": 0.30 },
    "Cruiser": { "hull": 50000, "shields": 15000, "armor": 10000, "warp_speed": 10, "evasion": 0.20 },
    "Battleship": { "hull": 400000, "shields": 120000, "armor": 80000, "warp_speed": 5, "evasion": 0.10 },
    "Carrier": { "hull": 300000, "shields": 180000, "armor": 120000, "warp_speed": 4, "evasion": 0.05 },
    "MotherShip": { "hull": 2500000, "shields": 750000, "armor": 500000, "warp_speed": 2, "evasion": 0.01 }
  },
  "damage_modifiers": {
    "Kinetic": { "Shield": 1.5, "Armor": 0.5, "Hull": 1.0 },
    "Energy": { "Shield": 0.5, "Armor": 1.5, "Hull": 1.0 },
    "Explosive": { "Shield": 1.0, "Armor": 1.0, "Hull": 1.0 }
  },
  "timers": {
    "shield_regen_delay": 5000,
    "city_surrender": 3600000,
    "shield_recharge": 10800000,
    "mothership_cooldown": 1209600000,
    "warp_spool_min": 5000,
    "warp_spool_max": 30000,
    "cold_start_min": 10000,
    "cold_start_max": 20000
  },
  "costs": {
    "BasicCrate": 100,
    "RareCrate": 200,
    "LegendaryCrate": 500,
    "MysticCrate": 1000,
    "EliteCrate": 2800,
    "OrbitalMissile": 100,
    "PortableShieldMin": 1000,
    "PortableShieldMax": 2000
  },
  "population_caps": {
    "Nation": 10000,
    "Coalition": 2000,
    "Community": 100,
    "Squad": 20,
    "MotherShipActors": 40000
  }
}
```

### CC1-3 — constants.js Injector
After the manifest is generated, the conductor injects a constants file into every service before writing any logic files.
- Reads values from manifest
- Generates constants.js per service with correct values
- No magic numbers anywhere in generated code
- Every value is traceable to the GDD

### CC1-4 — Scope Router
Logic that reads the scope field from the manifest and routes to the correct build template.
- small → 1 server template
- medium → 2 server template
- large → 3 server template
- epic → 4 server template (Celaris reference)

### CC1-5 — File Count Enforcement
After a build completes, verify file count matches the scope ratio.
- Epic scope must produce 120+ files minimum
- If under target: log which services produced fewer files than expected and retry those services
- Report: expected vs actual file count per service

---

## CLAUDE CODE 2 — Hardest Tasks

CC2 handles the most complex backend work — fixing broken endpoints, improving the conductor output quality, and making the game builds actually richer and more complete.

### CC2-1 — Fix Roblox 405
The Roblox build endpoint returns 405. Find the cause and fix it.
- Check routes registration in main.py
- Check HTTP method on the Roblox conductor endpoint
- Fix and verify with a test build

### CC2-2 — Multi-File System Generation
Currently each system generates 1 file. CC2 changes the conductor to generate 5 files per system minimum:
- `index.js` — main logic
- `constants.js` — all numerical values from manifest
- `handlers.js` — event and message handlers
- `schema.js` — data structures
- `tests/[service].test.js` — basic test coverage

This takes output from 11 files to 55+ files minimum, scaling to 165+ for epic scope.

### CC2-3 — GDD Context Injection
When the conductor builds each system, it passes the relevant GDD chunk as context so the generated code contains real values not generic ones.
- Combat service gets the combat mechanics chunk
- Movement service gets the travel and navigation chunk
- Nation service gets the nations and politics chunk
- Each service generates with actual values from the GDD

### CC2-4 — /memory/gdds/{id} Endpoint
Retrieves all chunks for a specific GDD from memory and returns them in order.
- Used by CC1's analysis phase
- Used by conductor during build for context injection
- Returns chunks in correct sequence with metadata

### CC2-5 — Docker Compose Generator
Improve the docker-compose.yml generator to produce a complete multi-server config.
- 4 services for epic scope (one per server)
- Correct port mappings per service
- Environment variable references
- Volume mounts for databases
- Health checks per service

### CC2-6 — Build Quality Test
After every build, Prosper runs a quality check:
- File count vs expected ratio
- constants.js exists in every service
- No placeholder strings like YOUR_VALUE_HERE or undefined remaining
- docker-compose.yml is valid
- README.md was generated
- Report: pass/fail with specific failures listed

### CC2-7 — Gemma Chunking for /upload-gdd
When /upload-gdd receives a file, it needs to chunk it intelligently not arbitrarily.
- Split on section boundaries (headers, double newlines) not mid-sentence
- Each chunk tagged with section name for smarter /search retrieval
- Max 8,000 tokens per chunk, min 500 tokens
- Store chunk order so conductor can retrieve in sequence

---

## Execution Order

1. Start all three agents simultaneously
2. Hermes finishes H4 and H5 first — endpoints needed by CC1 and CC2
3. CC1 starts analysis phase once /memory/gdds/{id} is available from CC2-4
4. CC2 works on Roblox fix and multi-file generation independently
5. CC1 finishes manifest generator and hands schema to CC2 for context injection
6. CC2 completes context injection using manifest values
7. Hermes finishes UI while CC1 and CC2 finish backend
8. All done: upload Celaris GDD, build, verify 120+ files with real values

---

## Definition of Done

Prosper v5.51 is complete when:
- [ ] Celaris GDD can be uploaded through the UI without payload errors
- [ ] GDD is chunked and stored in memory via Gemma /learn
- [ ] Analysis phase produces a build manifest with real Celaris values
- [ ] constants.js is generated per service with correct values from manifest
- [ ] A Celaris build produces 120+ files minimum
- [ ] No placeholder values in generated code
- [ ] docker-compose.yml covers all 4 servers
- [ ] Roblox 405 is fixed
- [ ] Build quality check passes
- [ ] All 24 original test phases still passing

---

## Asset Integration (When Keys Are Added)

### 3D Models
- Ship meshes per class and blueprint variant
- Module meshes per rarity tier
- City and base structures
- Planet types

### Music
- Ambient galaxy, combat, victory, metropolis, warp travel themes

### SFX
- Weapons, ship systems, UI events

---

## v6 and v7 Roadmap

**v6.0 — Prosper Launches Games**
- Deploy tab in UI
- docker-compose up on generated files
- Health check, seed data, live dashboard

**v7.0 — Prosper Hosts Games**
- Cloud infrastructure management
- Auto-scaling, matchmaking, session management
- Revenue sharing on in-game currency

---

## Notes — Add More Here

