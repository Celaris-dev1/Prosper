# Playable games

Every game Prosper ships as a seed template, with its folder name and genre type. Folders live in `artifacts/prosper-backend/conductor/skill_seeds/`. Each game comes in sizes (small, medium, large); a bigger size adds systems on top of the smaller one.

**State** is what the repository records today: *play-gated* means the browser play gate (a real headless run) passed for that seed (see `Docs/templates/README.md`).

Total: 46 seed folders.

## 2D games (Phaser)

| Folder | Game | Genre type | Size | State |
|---|---|---|---|---|
| `phaser__adventure__small` | Dungeon Delve | adventure | small | play-gated |
| `phaser__breakout__medium` | Brick Break | breakout | medium | play-gated |
| `phaser__breakout__small` | Brick Break | breakout | small | play-gated |
| `phaser__card_game__small` | Blade & Deck | card game | small | play-gated |
| `phaser__management__small` | Tiny Tycoon | management | small | play-gated |
| `phaser__narrative_ui__small` | Lighthouse Night | narrative ui | small | play-gated |
| `phaser__physics__small` | Crate Toppler | physics | small | play-gated |
| `phaser__platformer__medium` | Crystal Caverns | platformer | medium | play-gated |
| `phaser__platformer__small` | Coin Runner | platformer | small | play-gated |
| `phaser__puzzle__small` | Gem Cascade | puzzle | small | play-gated |
| `phaser__racing__small` | Turbo Circuit | racing | small | play-gated |
| `phaser__rpg_battle__small` | Dungeon Party | rpg battle | small | play-gated |
| `phaser__runner__medium` | Dash Runner | runner | medium | play-gated |
| `phaser__runner__small` | Dash Runner | runner | small | play-gated |
| `phaser__shooter__small` | Star Lancer | shooter | small | play-gated |
| `phaser__survivors__medium` | Last Light | survivors | medium | play-gated |
| `phaser__survivors__small` | Last Light | survivors | small | play-gated |
| `phaser__tower_defense__small` | Bastion Road | tower defense | small | play-gated |
| `phaser__twinstick__medium` | Neon Siege | twinstick | medium | play-gated |
| `phaser__twinstick__small` | Neon Siege | twinstick | small | play-gated |

## 3D games (three.js)

| Folder | Game | Genre type | Size | State |
|---|---|---|---|---|
| `threejs__arena_3d__large` | Ion Arena | arena 3d | large | play-gated |
| `threejs__arena_3d__medium` | Ion Arena | arena 3d | medium | play-gated |
| `threejs__arena_3d__small` | Ion Arena | arena 3d | small | play-gated |
| `threejs__city_builder__large` | Hexhaven | city builder | large | play-gated |
| `threejs__city_builder__medium` | Hexhaven | city builder | medium | play-gated |
| `threejs__city_builder__small` | Hexhaven | city builder | small | play-gated |
| `threejs__dungeon_3d__large` | Crypt Delve | dungeon 3d | large | logic-tested, play gate not recorded |
| `threejs__dungeon_3d__medium` | Crypt Delve | dungeon 3d | medium | logic-tested, play gate not recorded |
| `threejs__dungeon_3d__small` | Crypt Delve | dungeon 3d | small | logic-tested, play gate not recorded |
| `threejs__platformer_3d__large` | Sky Hop | platformer 3d | large | play-gated |
| `threejs__platformer_3d__medium` | Sky Hop | platformer 3d | medium | play-gated |
| `threejs__platformer_3d__small` | Sky Hop | platformer 3d | small | play-gated |
| `threejs__racing_3d__large` | Neon Circuit | racing 3d | large | play-gated |
| `threejs__racing_3d__medium` | Neon Circuit | racing 3d | medium | play-gated |
| `threejs__racing_3d__small` | Neon Circuit | racing 3d | small | play-gated |
| `threejs__space_trader__large` | Starlane | space trader | large | play-gated |
| `threejs__space_trader__medium` | Starlane | space trader | medium | play-gated |
| `threejs__space_trader__small` | Starlane | space trader | small | play-gated |
| `threejs__strategy_3d__large` | Bastion Rush | strategy 3d | large | play-gated |
| `threejs__strategy_3d__medium` | Bastion Rush | strategy 3d | medium | play-gated |
| `threejs__strategy_3d__small` | Bastion Rush | strategy 3d | small | play-gated |
| `threejs__survival_3d__large` | Wilds Watch | survival 3d | large | logic-tested, play gate not recorded |
| `threejs__survival_3d__medium` | Wilds Watch | survival 3d | medium | logic-tested, play gate not recorded |
| `threejs__survival_3d__small` | Wilds Watch | survival 3d | small | logic-tested, play gate not recorded |

## Godot

| Folder | Game | Genre type | Size | State |
|---|---|---|---|---|
| `godot__arena_3d__small` | - | arena 3d | small | failing (Godot play gate) |

## Roblox

| Folder | Game | Genre type | Size | State |
|---|---|---|---|---|
| `roblox__arena_3d__small` | - | arena 3d | small | not browser-playable (Roblox Studio) |

## Built end to end by the pipeline (not seeds)

Games the pipeline wrote from a plain description, with no seed, during the pre-launch benchmark (2026-10-04). Project folders are in `/workspace/projects/<id>` on the build machine.

| Project id | Game | Genre type | Engine | Result |
|---|---|---|---|---|
| `4e810095` | Pipeline Test Runner 2 | runner | Phaser | playable, 0 repair rounds, published |
| `89b7ff5b` | Bench Match3 (Gem Match) | puzzle (match-3) | Phaser | playable, 2 repair rounds, published |
| `fbfd1352` | Bench Survivors | survivors | Phaser | playable, 1 repair round, published |
| `57687628` | Bench Tower Defense | tower defense | Phaser | playable, 1 repair round, published |
| `f8cd4168` | Bench Breakout Plus | breakout | Phaser | playable, 1 repair round, published |
| `a66f77c0` | Bench Space Trader | space trader 3D | three.js | playable, 3 repair rounds, published |
| `9d530858` | Bench Space Trader v2 | space trader 3D | three.js | playable, 2 repair rounds, published |
| `3eac79a2` | Bench Platformer 3D | platformer 3D | three.js | playable, 9 repair rounds, published (duplicate HUD, fix pushed) |
| `227fdaa9` | Pipeline Test Racer | racing 3D | three.js | playable, 2 repair rounds, published |
| `b7b32866` | Bench Arena 3D | arena 3D | three.js | not playable: integration unit fails the import contract |

Final results, reliability numbers, provider findings and the pipeline bugs found are in `Docs/BENCHMARK-prelaunch.md`.
