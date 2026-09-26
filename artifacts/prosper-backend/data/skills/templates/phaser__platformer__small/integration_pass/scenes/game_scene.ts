import Phaser from 'phaser';
import {
  GAME_HEIGHT, PLAYER, SCORE, SCENE_KEYS, REGISTRY, TILE, RunResult,
} from '../../core_config/systems/core/config';
import { LEVEL_1 } from '../../level_system/systems/level/level_data';
import { buildLevel, oneWayProcess, BuiltLevel } from '../../level_system/systems/level/level_builder';
import { Parallax } from '../../level_system/systems/level/parallax';
import { Player } from '../../player_controller/systems/player/player';
import { CoinField } from '../../collectibles_system/systems/collectibles/coins';
import { EnemySquad } from '../../combat_system/systems/combat/enemies';
import { Hud } from '../../hud_ui_system/systems/hud/hud';

// Gameplay: wires level, player, coins, enemies and HUD together and owns
// the run state (score, lives, win/lose).
export class GameScene extends Phaser.Scene {
  private level!: BuiltLevel;
  private parallax!: Parallax;
  private player!: Player;
  private coins!: CoinField;
  private enemies!: EnemySquad;
  private hud!: Hud;
  private score = 0;
  private lives: number = PLAYER.START_LIVES;
  private startedAt = 0;
  private finished = false;
  private paused = false;

  constructor() {
    super(SCENE_KEYS.GAME);
  }

  create(): void {
    this.score = 0;
    this.lives = PLAYER.START_LIVES;
    this.finished = false;
    this.paused = false;
    this.startedAt = this.time.now;

    this.parallax = new Parallax(this);
    this.level = buildLevel(this, LEVEL_1);
    const { worldWidth, worldHeight } = this.level;
    this.physics.world.setBounds(0, 0, worldWidth, worldHeight + TILE * 4);
    this.physics.world.checkCollision.down = false;   // falling into a pit leaves the world

    this.player = new Player(this, this.level.spawn.x, this.level.spawn.y);
    // Walls at both ends of the world; the bottom stays open for pits.
    this.player.sprite.setCollideWorldBounds(true);
    this.physics.add.collider(this.player.sprite, this.level.solids);
    this.physics.add.collider(this.player.sprite, this.level.oneWay, undefined, oneWayProcess, this);

    this.coins = new CoinField(this, LEVEL_1.coins, (pts) => this.addScore(pts));
    this.coins.attach(this.player.sprite);

    this.enemies = new EnemySquad(this, LEVEL_1.enemies, LEVEL_1.groundRow);
    this.enemies.attach(this.player, this.level.solids, this.level.spikes, {
      onStomp: (pts) => this.addScore(pts),
      onPlayerHurt: () => this.loseLife(),
    });

    this.physics.add.overlap(this.player.sprite, this.level.goal, () => this.finish(true));

    const cam = this.cameras.main;
    cam.setBounds(0, 0, worldWidth, worldHeight);
    cam.startFollow(this.player.sprite, true, 0.12, 0.12);
    cam.setDeadzone(160, 120);
    cam.fadeIn(300);

    this.hud = new Hud(this, PLAYER.START_LIVES, this.coins.total);
    this.hud.setLives(this.lives);
    this.hud.flashBanner(LEVEL_1.name, 1400);

    this.input.keyboard!.on('keydown-P', () => this.togglePause());
    this.input.keyboard!.on('keydown-ESC', () => this.togglePause());
  }

  update(time: number): void {
    if (this.finished || this.paused) return;
    this.player.update(time);
    this.enemies.update();
    this.parallax.update();

    const standingOnSpike = this.physics.overlap(this.player.sprite, this.level.spikes);
    this.player.rememberSafeSpot(!standingOnSpike && this.isOverSolidGround());

    if (this.player.sprite.y > this.level.worldHeight + TILE) {
      this.loseLife();
      if (!this.finished) this.player.respawn();
    }
  }

  // Safe respawn point: standing on the GROUND (not a floating platform —
  // respawning up there can drop the player straight back into a pit) with
  // solid ground under both feet, away from ledge edges.
  private isOverSolidGround(): boolean {
    const b = this.player.body;
    if (Math.abs(b.bottom - LEVEL_1.groundRow * TILE) > 2) return false;
    const col = (x: number) => Math.floor(x / TILE);
    const onGround = (c: number) => LEVEL_1.ground.some((s) => c >= s.from + 1 && c < s.to - 1);
    return onGround(col(b.left)) && onGround(col(b.right));
  }

  private addScore(points: number): void {
    this.score += points;
    this.hud.setScore(this.score);
    this.hud.setCoins(this.coins.collected);
  }

  private loseLife(): void {
    if (this.finished) return;
    this.lives -= 1;
    this.hud.setLives(this.lives);
    this.cameras.main.shake(150, 0.006);
    if (this.lives <= 0) this.finish(false);
  }

  private togglePause(): void {
    if (this.finished) return;
    this.paused = !this.paused;
    if (this.paused) this.physics.pause(); else this.physics.resume();
    this.hud.showBanner(this.paused ? 'PAUSED\nP to resume' : null);
  }

  private finish(won: boolean): void {
    if (this.finished) return;
    this.finished = true;
    if (won) {
      this.score += SCORE.GOAL_BONUS + this.lives * SCORE.LIFE_BONUS;
      this.hud.setScore(this.score);
      this.player.body.setVelocity(0, 0).setAcceleration(0, 0);
      this.hud.showBanner('LEVEL COMPLETE!');
    } else {
      this.hud.showBanner('GAME OVER');
    }
    this.physics.pause();
    const result: RunResult = {
      won,
      score: this.score,
      coins: this.coins.collected,
      totalCoins: this.coins.total,
      stomps: this.enemies.stomps,
      timeMs: this.time.now - this.startedAt,
    };
    this.registry.set(REGISTRY.LAST_RESULT, result);
    this.time.delayedCall(1300, () => {
      this.cameras.main.fadeOut(300, 0, 0, 0);
      this.cameras.main.once('camerafadeoutcomplete', () => this.scene.start(SCENE_KEYS.GAME_OVER));
    });
  }

  // Exposed for automated play-testing.
  get debugState() {
    return { score: this.score, lives: this.lives, coins: this.coins.collected, x: this.player.sprite.x, finished: this.finished };
  }

  static readonly VIEW_HEIGHT = GAME_HEIGHT;
}
