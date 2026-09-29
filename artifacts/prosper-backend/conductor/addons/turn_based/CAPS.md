# Turn-Based Family Add-On Capabilities & Events

## Capabilities (`ctx.host.provide({...})` in setup)

All capabilities listed here must be provided by the glue in setup().
Add-ons read them with `host.cap('name')`.

| name | type | meaning |
|------|------|---------|
| `scene` | `Phaser.Scene` | Active GameScene; for sprites/tweens/graphics/particles. |
| `state` | `Record<string, any>` | Shared ctx.state: at least `{ score, fight }` and any add-on-persistent keys. |
| `width` | `number` | Scene width in px. |
| `height` | `number` | Scene height in px. |
| `addScore` | `(n: number) => void` | Add score points. |
| `player` | `PlayerInfo` | Player status: `{ hp, maxHp, block, energy, maxEnergy }` — each may be a number or a `() => number` getter (add-ons accept both), plus optional `getHp()`/`getMaxHp()`. The glue updates this live each turn; add-ons mutate via `hurtPlayer`/`healPlayer`. |
| `hurtPlayer` | `(amount: number) => void` | Hurt the player by `amount` (positive = damage). |
| `healPlayer` | `(amount: number) => void` | Heal the player by `amount`. |
| `gainBlock` | `(amount: number) => void` | Give the player block for this turn. |
| `gainEnergy` | `(amount: number) => void` | Give the player energy this turn. |
| `maxEnergy` | `number` | Base max energy per turn (e.g. 3). |
| `battle` | `BattleInfo` | `{ fight: number, totalFights: number, phase: TurnPhase, enemy: EnemyInfo, turnNumber: number }`. `EnemyInfo`: `{ id, health, maxHealth, intent, intentValue, texture, isBoss, pips }`. The glue keeps `enemy` current; add-ons may inspect but should not mutate directly (use `setEnemyIntent`, `dealEnemyDamage`). |
| `setEnemyIntent` | `(intent: IntentType, value: number) => void` | Override the current enemy's intent + value for one turn. |
| `dealEnemyDamage` | `(damage: number) => void` | Deal direct damage to the current enemy (bypasses intent). |
| `setEnemyHp` | `(hp: number, maxHp?: number) => void` | Set the current enemy's HP directly (for boss phase changes / multi-phase). |
| `enemySprite` | `Phaser.GameObjects.Image` | The sprite the glue renders for the enemy (for hit flashes, tint, scale, entrance effects). |
| `enemies` | `Phaser.Physics.Arcade.Group | Phaser.GameObjects.Container[]` | Enemy sprite group (may contain multiple sprites for summons). |
| `deck` | `DeckInfo` | `{ size: number, drawPile: number, discardPile: number, addToDeck(cardDef: CardDef): void, shuffle(): void }`. |
| `setEnemySpec` | `(factory: (fightIndex: number, isBoss: boolean) => EnemySpec \| null) => void` | Add-ons CALL this to register an enemy-spec factory (they pass a function, not a spec object). The glue keeps the latest registered factory, and each time it starts a fight it calls `factory(fightIndex, isBoss)`; a non-null result `{ id, health, maxHealth, pips, texture, isBoss, tint, name }` replaces the default enemy for that fight, `null` keeps the default. |
| `setTotalFights` | `(n: number) => void` | Set how many fights the run has (updates `battle.totalFights` and the win check). |
| `startFight` | `(fightIndex: number) => void` | Start a specific fight (1-based index) — used to jump to elite/boss/content. |
| `endTurn` | `() => void` | End the current turn (player → enemy turn). |
| `startPlayerTurn` | `() => void` | Force-start the player's turn (draw cards, reset energy). |
| `isPlayerTurn` | `boolean` | True if it's currently the player's select phase. |
| `turnPhase` | `TurnPhase` | Current turn phase: 'player_select' | 'enemy_turn' | 'reward' | 'victory' | 'defeat'. |
| `hud` | `HudInfo` | `{ showEnemyHp(): void, showIntent(intent, value): void, showPhaseBanner(text, color?): void, hidePhaseBanner(): void, updateStats(...): void }`. |
| `enemyDefeated` | `boolean` | True once the current enemy is dead (set before defeat event). |
| `playerWon` | `boolean` | True once the player has won the run. |
| `playerLost` | `boolean` | True once the player has lost. |
| `turnNumber` | `number` | Current turn number within the fight. |

## Events (`ctx.host.on('event', ...args)`)

| event | args | emitted when |
|-------|------|--------------|
| `fight_start` | `(fightIndex: number, isBoss: boolean)` | A new fight begins (after glue draws enemy + setup, before player input). |
| `turn_start` | `(phase: 'player' \| 'enemy', turnNumber: number)` | Player or enemy turn begins. |
| `turn_end` | `(phase: 'player' \| 'enemy', turnNumber: number)` | Player or enemy turn ends. |
| `card_played` | `(cardId: string, cost: number, type: string, value: number, isAttack: boolean)` | Player plays a card from hand. |
| `enemy_hurt` | `(damage: number, newHp: number, maxHp: number)` | Enemy takes damage. |
| `enemy_heal` | `(amount: number, newHp: number, maxHp: number)` | Enemy heals HP. |
| `enemy_buff` | `(buff: string, amount: number)` | Enemy gains a buff (strength, block, etc.). |
| `player_hurt` | `(amount: number, newHp: number, maxHp: number)` | Player takes damage. |
| `player_heal` | `(amount: number, newHp: number, maxHp: number)` | Player heals HP. |
| `enemy_defeated` | `(fightIndex: number, isBoss: boolean)` | The current enemy's HP reaches 0. |
| `reward_offered` | `(choices: { card: CardDef; label: string }[])` | Reward draft is shown after a non-boss fight. |
| `reward_selected` | `(index: number, card: CardDef)` | Player picks a reward card. |
| `level_won` | `(score: number)` | Run completed (all fights defeated). |
| `level_lost` | `(score: number)` | Run failed (player HP to 0). |
| `enemy_spawned` | `(enemyId: string, hp: number, maxHp: number)` | A new enemy appears (for summons/minions). |
