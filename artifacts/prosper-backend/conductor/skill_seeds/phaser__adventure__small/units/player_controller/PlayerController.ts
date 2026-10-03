import Phaser from 'phaser';

export interface PlayerControllerOptions {
  scene: Phaser.Scene;
  x: number;
  y: number;
  speed?: number;
  tileSize?: number;
  onAttack?: () => void;
}

export class PlayerController {
  readonly sprite: Phaser.Physics.Arcade.Sprite;
  readonly cursors: Phaser.Types.Input.Keyboard.CursorKeys;
  readonly keys: Record<'W' | 'A' | 'S' | 'D' | 'SPACE', Phaser.Input.Keyboard.Key>;
  readonly attackGroup: Phaser.Physics.Arcade.Group;
  maxHealth: number = 10; // 5 hearts = 10 half-hearts (the glue sets it from the maxHealth knob)
  health: number = 10;
  invulnerableUntil: number = 0;
  hurtInvulnMs: number = 900; // time after a hit when contact does no damage: long enough that a player who has not reacted yet is not shredded
  direction: 'up' | 'down' | 'left' | 'right' = 'down';
  score: number = 0;
  coins: number = 0;
  hasKey: boolean = false;

  private readonly scene: Phaser.Scene;
  private readonly speed: number;
  private readonly tileSize: number;
  private readonly onAttack?: () => void;
  private attackCooldown: number = 0;
  private destroyed: boolean = false;

  constructor(options: PlayerControllerOptions) {
    const keyboard = options.scene.input.keyboard;
    if (!keyboard) {
      throw new Error('PlayerController requires an active keyboard input plugin.');
    }
    if (!options.scene.textures.exists('player_character')) {
      throw new Error('The player_character texture must be loaded before creating PlayerController.');
    }

    this.scene = options.scene;
    this.speed = options.speed ?? 160;
    this.tileSize = options.tileSize ?? 48;
    this.onAttack = options.onAttack;

    this.sprite = options.scene.physics.add.sprite(options.x, options.y, 'player_character').setDepth(10);
    const playerScale = (this.tileSize / 16) * 0.85;
    this.sprite.setScale(playerScale);
    this.sprite.setCollideWorldBounds(true);
    this.sprite.setBodySize(this.tileSize * 0.8, this.tileSize * 0.8, true);

    this.cursors = keyboard.createCursorKeys();
    this.keys = keyboard.addKeys('W,A,S,D,SPACE') as Record<'W' | 'A' | 'S' | 'D' | 'SPACE', Phaser.Input.Keyboard.Key>;

    this.attackGroup = options.scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false,
    });

    options.scene.cameras.main.startFollow(this.sprite, true, 0.15, 0.15);
  }

  update(delta: number): void {
    if (this.destroyed || !this.sprite.active) return;

    const left = this.cursors.left?.isDown || this.keys.A.isDown;
    const right = this.cursors.right?.isDown || this.keys.D.isDown;
    const up = this.cursors.up?.isDown || this.keys.W.isDown;
    const down = this.cursors.down?.isDown || this.keys.S.isDown;

    const dir = new Phaser.Math.Vector2(
      Number(right) - Number(left),
      Number(down) - Number(up),
    );

    if (dir.lengthSq() > 0) {
      dir.normalize();
      this.sprite.setVelocity(dir.x * this.speed, dir.y * this.speed);
      if (Math.abs(dir.x) > Math.abs(dir.y)) {
        this.direction = dir.x > 0 ? 'right' : 'left';
      } else {
        this.direction = dir.y > 0 ? 'down' : 'up';
      }
    } else {
      this.sprite.setVelocity(0, 0);
    }

    if (this.attackCooldown > 0) {
      this.attackCooldown -= delta;
    }

    // Attack input: Space or mouse click
    if (this.attackCooldown <= 0 && (this.keys.SPACE.isDown || this.scene.input.activePointer?.isDown)) {
      this.attack();
    }
  }

  attack(): void {
    if (this.attackCooldown > 0) return;
    if (this.onAttack) this.onAttack();

    this.attackCooldown = 250;

    const offset = this.tileSize * 0.6;
    let dx = 0, dy = 0;
    switch (this.direction) {
      case 'up': dy = -offset; break;
      case 'down': dy = offset; break;
      case 'left': dx = -offset; break;
      case 'right': dx = offset; break;
    }

    if (!this.scene.textures.exists('sword')) {
      this.scene.sound.play('sfx_sword', { volume: 0.4 });
      return;
    }

    const sword = this.scene.physics.add.sprite(
      this.sprite.x + dx,
      this.sprite.y + dy,
      'sword',
    ).setDepth(11);
    sword.setScale((this.tileSize / 16) * 0.8);
    sword.setVelocity(dx * 2, dy * 2);
    sword.setData('lifetime', 150);

    this.attackGroup.add(sword);
    this.scene.sound.play('sfx_sword', { volume: 0.4 });
  }

  takeDamage(amount: number = 1): boolean {
    if (this.scene.time.now < this.invulnerableUntil) return false;
    this.health = Math.max(0, this.health - amount);
    this.invulnerableUntil = this.scene.time.now + this.hurtInvulnMs;
    this.sprite.setTint(0xff7777);
    this.scene.time.delayedCall(500, () => this.sprite.clearTint());
    return this.health <= 0;
  }

  heal(amount: number): void {
    this.health = Math.min(this.maxHealth, this.health + amount);
  }

  addScore(points: number): void {
    this.score += points;
  }

  addCoin(): void {
    this.coins += 1;
    this.score += 10;
  }

  pickupKey(): void {
    this.hasKey = true;
  }

  destroy(): void {
    if (this.destroyed) return;
    this.destroyed = true;
    this.sprite.destroy();
    this.attackGroup.destroy(true);
  }
}
