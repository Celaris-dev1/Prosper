# Prosper in the market: competitors, advantages, risks, and a $25/month self-hosted price

Researched 2026-10-04. Prosper facts come from this repo and tonight's benchmark; market facts come from the web and are linked. Several comparison pages are written by competitors (Ludo, Summer Engine, Cinevva, Rosebud), so treat their rankings as marketing and their prices as the useful part. Market-size forecasts disagree by 3x between reports ($6.1B vs $21B for 2034), so none are used below.

## 1. What Prosper is, in one paragraph

A self-hosted pipeline that turns a text prompt into a finished, licensed, playable game: Phaser for 2D and three.js for 3D, built by an LLM from checked templates, merged, gated by a real headless play test, and repaired by an agent (Jules) when the gate fails. It ships with built-in assets (Kenney CC0 kits, Poly Haven CC0, licence records per file) and can generate gap-filler art and 3D props on the user's own CPU. The user brings their own LLM keys and owns the code.

Evidence so far (benchmark, 8 builds): all 4 Phaser builds ended playable and the owner played each one; 1 of 4 three.js builds is playable; none passed the gate first try (repairs took about 17–25 min each). See `Docs/BENCHMARK-prelaunch.md` once written.

## 2. Competitors

| Product | Price | What you get | Ownership | Where it is weak |
|---|---|---|---|---|
| [Rosebud AI](https://rosebud.ai/pricing) | Free; $10–15 Indie; $30 "10x" (commercial rights, code export); $50 Pro | Prompt to browser game, 2D/3D/voxel, hosting, remix community, Steam export (May 2026) | Hosted; code export only on higher tiers ([Ludo comparison](https://ludo.ai/compare/best-ai-game-makers)) | Platform-hosted, credit-metered, commercial rights cost extra |
| [Astrocade](https://nilo.io/articles/what-is-astrocade-ai) | Free, creator payouts | Social game platform; sources disagree on size (20M+ users per [36Kr](https://eu.36kr.com/en/p/3959108438719624), about 5M monthly active users and 75,000 creator games per [another review](https://www.toolworthy.ai/blog/best-ai-game-maker)); $56M round reported May 2026 | Locked to the platform | No code export, mostly 2D, lock-in by design |
| [Cinevva](https://app.cinevva.com/guides/ai-game-generators-2026) | Free tier, paid plans | Playable 2D and three.js 3D in the browser, text-to-3D, images, music | Downloadable | Its own guide says 3D reliability "remains challenging" |
| [Summer Engine](https://www.summerengine.com/blog/best-ai-game-engine) | Free; $20 Pro; $60; $200 | Godot-compatible AI editor, ships to Steam, mobile, web; models included, no key to manage | Full | Young product; it is an editor you drive, not a one-shot generator |
| [GDevelop AI](https://ludo.ai/compare/best-ai-game-makers) | Free (40 credits a month) | Open-source no-code engine with AI assistant | Full | AI is an assistant inside a no-code editor |
| [Unity AI](https://www.buildfastwithai.com/blogs/unity-ai-open-beta-guide-2026) | $10 a month for 1,000 credits (Personal) | In-editor assistant: C# scripts, scenes, placeholder assets; third-party models through its AI Gateway | Standard Unity terms | Needs Unity knowledge; assistant, not a generator |
| [Roblox Assistant + Cube](https://about.roblox.com/newsroom/2026/02/accelerating-creation-powered-roblox-cube-foundation-model) | Free | Agentic assistant, text-to-3D, "4D" objects that work in game | Roblox platform | Platform-locked; Prosper's Roblox support is only a seed |
| Cursor/Claude Code + Godot or Unity | $20 + free engine | Anything, if you can code | Full | No art or audio, needs real coding skill |
| [Ludo.ai](https://ludo.ai/compare/best-ai-game-makers) | $15–50 | Sprites, 3D models, audio, video; MCP for Cursor/Claude | Commercial use on the $50 tier | Assets only, no playable game |
| Bolt / Lovable / Replit | [$20–25](https://www.superblocks.com/blog/bolt-new-alternative) | General web app builders | Code export | Not game-aware: no gate, assets, or game templates |
| Cline / Kilo / OpenHands | Free, bring your own key | [Open-source coding agents](https://www.openhands.dev/blog/claude-code-alternatives) | Full | General purpose; the BYOK + optional paid-inference model is the norm |

Other names seen: Gameer (visual novels, $1.99), SEELE, Nilo, Buildbox 4, Bitmagic (waitlist), Playabl, Makko, Jabali.

## 3. Is Prosper's 3D the best? (deep dive)

**No, and nobody has shown that anyone's is.** There is no independent benchmark of prompt-to-3D-game tools. Every ranking found was written by a vendor (Ludo, Summer Engine, Cinevva, Nilo, SEELE), so the claims below are what competitors say, not measured results. What can be said is where Prosper's 3D stands against what those competitors claim, and where it is weakest.

### 3.1 What competitors claim about 3D

| Product | 3D claim | Stated limits |
|---|---|---|
| [Rosebud](https://nilo.io/articles/rosebud-ai-3d-game-comparison) | 3D and voxel web games on three.js | "Moderate" 3D; a reported 2,500-line code ceiling that makes the AI lose earlier code on complex projects; no real 3D physics; no polygon control; browser-only on the free tier (competitor-written review) |
| [Cinevva](https://app.cinevva.com/guides/ai-game-generators-2026) | Genuinely 3D on a three.js engine, text-to-3D, skyboxes, CC0 libraries, shareable link, downloadable | Its own guide: 3D reliability "remains challenging" |
| [Nilo](https://nilo.io/articles/best-rosebud-ai-alternatives-2026) | WebGPU engine, text and sketch to 3D via Meshy and Tripo, auto-rigging, Roblox/Unity export | Free tier is small (1K "Bits" a month) |
| [SEELE](https://www.seeles.ai/resources/blogs/ai-game-maker-complete-guide-2026) | 3D from one prompt, 1K-300K triangle models, 4K textures, rigging, Unity C# and three.js export | Its own guide: complex logic needs 5-10 iteration rounds, networking needs manual work, export quality unvalidated |
| [Bitmagic](https://www.toolworthy.ai/blog/best-ai-game-maker) | Prompt to 3D worlds with characters, NPCs, missions, multiplayer | Earliest stage, rougher than mature 2D tools, free with no paid tier yet, export unconfirmed |
| [Roblox Cube + Assistant](https://about.roblox.com/newsroom/2026/02/accelerating-creation-powered-roblox-cube-foundation-model) | 1.8B-parameter text-to-3D, "4D" objects that work in game (a generated car you can drive), agentic assistant with playtesting | Only inside Roblox |
| [Meshy / Tripo / Hunyuan3D / TRELLIS](https://www.3daistudio.com/blog/best-3d-model-generation-apis-2026) | Asset generators, not games: about $0.10-0.30 a model; Tripo from about $10 a month, Meshy Pro $20; a 1,331-vote artist benchmark preferred Meshy-6 over Tripo 3.1 by 63.8 percent; TRELLIS.2 and Hunyuan3D 2.1 are reported to beat both on quality | No game logic |

Pattern: the 3D claims are broad, the stated limits are about reliability, logic depth and networking, and the strongest 3D art comes from separate asset generators, not from the game builders.

### 3.2 Where Prosper's 3D really is

Two different things share the name "3D", and they score very differently.

1. **The template catalogue (strong).** Six three.js families (arena, third-person dungeon, racing, platformer, survival co-op, strategy/tower defense) plus Space Trader and city builder, on one vendored runtime (game shell, instancing, audio, input, touch controls), with knobs, add-ons (power-ups, overdrive, ghost lap, item boxes, double jump, speedrun timer), online multiplayer for the arena, a performance budget, and screenshot baselines. Each template passes a real browser play gate, and the last full regression had 44 playable templates. Licences are recorded per file. Few competitors claim this much verified, shippable 3D structure.
2. **Prompt-to-new-3D-game through the LLM pipeline (weak today).** In tonight's benchmark one of four three.js builds ended playable (Space Trader). The other three (Platformer 3D, Arena 3D, Racer) were still failing the gate. Failures traced to pipeline bugs, now fixed in the repo but not yet re-verified in a full build: the integration unit invented members the class never had, the merger started a game twice and drew a boot-failure screen, and the browser's favicon request counted as a game error. Space Trader's first build also took a cassette player as the ship (fixed by the Kenney kit tier, not re-verified).
3. **Visuals (weak today).** Hero art comes from Kenney CC0 kits, which are clean and consistent but low-poly and recognisable. Generated props are lumpy and parked for v0.1.1. Nobody should expect Meshy-6 or Roblox Cube quality from this pipeline; the honest comparison is "Kenney kit look".
4. **Speed (weak).** A repaired 3D build took 30-40 minutes in the benchmark; competitors advertise minutes.

### 3.3 Verdict on "best"

- **Best verified 3D structure and ownership for a self-hosted tool:** plausibly yes, because of the catalogue, gate, licences and code ownership. Plausible, not proven: no one has run the comparison.
- **Best 3D from a prompt:** no. Today Prosper loses to claims from Roblox (platform-only), SEELE and Nilo (marketing-level, unvalidated), and its own 3D pass rate is one in four.
- **Best 3D art:** no, and it should not claim to be. Its answer is licensed kits and optional generation, not state-of-the-art meshes.
- **How to find out:** run the same five prompts (a racer, an arena shooter, a platformer, a space trader, a dungeon) through Rosebud, Cinevva, SEELE, Nilo and Prosper, record time to playable, whether it plays, and the code-export terms. That is a one-day experiment and the only way to turn this section from claims into evidence.

## 4. Where $25 a month sits

- The consumer AI-builder band is $10–30 (Rosebud $10–30, Summer Engine $20, Unity AI $10, Cursor and Replit $20, Lovable and Bolt $25). **$25 is in the middle**, so the price alone is neither a barrier nor a signal.
- Those products include the model usage. Prosper does not: the user also pays an LLM provider. That is the real price a buyer compares.
- Rough cost to the user, from tonight's usage log (it covers pipeline calls only, not the repair agent, and estimates tokens from characters): a 2D build used about 0.15–0.18M tokens, a 3D build 0.3–0.8M. At an assumed blended $3–6 per million tokens that is roughly $1–3 for a 2D build and $2–6 for a 3D build, before Jules. Replace the assumption with the real price of the model a buyer uses; free tiers (xkiro, NVIDIA) ran out or throttled during the benchmark.
- So a user making 20 games a month spends about $25 plus $20–80 in API cost. Rosebud's $30 plan has no extra bill, which is a point in its favour for casual buyers and against Prosper's price.
- Self-hosting is the lever: no credits that run out mid-project, no platform that owns the output, no 14-day trial of someone else's cloud. Open-source agents set the expectation that a self-hosted tool is free or one-time ([coding-agent market](https://ssojet.com/blog/open-source-ai-coding-agents)), so $25 a month has to be justified by what the pipeline guarantees (gate, assets, licences, repair), not by the code itself.

## 5. Advantages that are real today

1. **Ownership and no lock-in.** Full code, runs on the user's machine and keys. Rosebud gates code export behind its top tier and Astrocade has none.
2. **Quality gate and repair loop.** Every build is played by a headless browser before it is called done, and a repair agent fixes failures. Most competitors show a result and leave the user to find out. (Cinevva itself says 3D reliability is hard.)
3. **Licence proof for assets.** CC0 kits and Poly Haven with a record per file, generated assets with provenance, and a licence policy that refuses non-commercial models. This matters because buyers sell their games (section 6).
4. **Built-in, genre-matched assets.** Kenney kits mapped to genres, with generation only for gaps.
5. **Real engines, real output.** Phaser and three.js, not a locked runtime.
6. **Templates, add-ons, multiplayer for 3D, knobs.** 40+ playable templates in the catalogue (last full regress: 44 playable).

## 6. Risks

**Product**
- **First-try pass rate is zero and repairs take 17–25 minutes.** Competitors show a game in minutes. This is the largest gap against a buyer's expectation.
- **3D is weak.** One of four 3D builds is playable; the rest were still failing gates. Weak 3D art is visible to every buyer.
- **Asset fit.** Breakout Plus used space-shooter sprites and Space Trader's first build had a cassette player as its ship (fixed in the pipeline, not yet re-verified in a full build). Generated 3D props are still lumpy (parked for v0.1.1).
- **Setup on other people's machines.** Python, Node, Chromium and Playwright, the OpenCode CLI for Jules, optional CPU torch plus a few GB of weights. Untested outside this sandbox.
- **Free-tier fragility.** The benchmark ran into daily quotas, 429s, 500s and a 20-minute hang. A buyer on a free key will see the same.

**Market**
- **Platforms with distribution beat tools.** Astrocade has 20M users and Roblox has Cube and an audience. A self-hosted tool has neither and must sell on ownership.
- **Well-funded or free alternatives.** Summer Engine, GDevelop and Unity AI cover the "real engine, real ownership" pitch at $0–20, and Cursor plus a free engine covers it for developers.
- **Retention is unproven for the whole category.** An investment-trend article notes that AI game creation still needs evidence it produces retention, not just playable prototypes ([Crunchbase coverage](https://news.crunchbase.com/venture/2026-global-gaming-startup-funding-up-ai-meshy-decart/)). Prosper has no user data yet.
- **The model providers can move into this space.** Unity and Roblox already ship assistants; a general coding agent gets better at games every quarter.

**Legal and platform** (see [this summary](https://blog.promise.legal/ai-game-assets-copyright-steam-disclosure-2026/); not legal advice)
- Purely AI-generated output is not copyrightable in the US, so a buyer cannot exclusively own generated sprites or models. The code and arrangement may be protected where there is human authorship. Prosper's docs should say so plainly.
- Steam (updated January 2026) requires disclosing AI-generated content that ships in the game; AI coding tools used only in development are exempt. Google Play requires visible AI labels (April 2026) and Apple has consent rules. Prosper should tell users which of their builds contain generated assets, using the provenance records it already keeps.
- Model licences: SDXS is OpenRAIL++ (use-restricted, output unencumbered), TripoSR is MIT, Kenney and Poly Haven are CC0. Keep the licence policy in the gate.

## 7. Positioning that fits the evidence

- **Do not compete on speed or on "type a prompt, play in seconds".** Rosebud and Cinevva win that, and Prosper's repair loop takes minutes.
- **Compete on "a finished, licensed, owned game, verified by a real play test, on your machine".** Target indie developers, jam participants, and educators who sell or publish what they make, and who care about licences and code ownership. Over 70% of indie developers already use AI tools ([market note](https://market.us/report/ai-game-generator-market/)), and indies are a quarter of Steam revenue.
- **Start with Phaser (2D)**, where 4 of 4 builds are playable, and label 3D as beta until it passes consistently.
- **Pricing.** $25 a month is defensible only if the buyer sees the value of the gate and licences. Consider a lower entry (a one-time licence or a $10–15 tier for 2D) and a clear note that LLM costs are separate. Test with the beta group instead of guessing.

## 8. What to measure in the beta (the missing evidence)

1. Time to a playable game and pass rate by genre, on testers' own machines and keys.
2. Install failures per tester, and the top three reasons.
3. Cost per build in tokens and dollars, with the model each tester used.
4. How many testers build a second and a third game in the first week (retention).
5. Willingness to pay: ask at the end of week one, $15 vs $25 vs one-time.
6. Whether testers publish what they make (itch.io, Steam) and what disclosure problems they hit.

## 9. Not verified

- Competitor prices and features come from search results and their own sites, one day old at most; plans change monthly.
- The cost estimate uses an assumed token price and a partial usage log.
- No user interviews, no demand data for Prosper specifically.
- No head-to-head test of any competitor's 3D against Prosper's has been run; every 3D comparison cited was written by a vendor.
