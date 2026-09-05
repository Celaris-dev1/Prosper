import * as Phaser from 'phaser';
import { CombatManager } from './systems/combat/combat';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_enemy_hazard', 'assets/downloaded/hint_enemy_hazard/nightraiderfixed.png');
    this.load.image('hint_platform_tile', 'assets/downloaded/hint_platform_tile/platform-fortified.png');
    this.load.image('hint_background_sky', 'assets/downloaded/hint_background_sky/tilesetOpenGameBackground_3.png');
  }

  create() {
    this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.combatManager = new CombatManager(this, {
      player: this.player,
      onDamage: (damage: number) => {
        this.lives -= damage;
        if (this.lives <= 0) {
          this.gameOver = true;
          this.scene.restart();
        }
      }
    });
    this.score = 0;
    this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Player movement
    const speed = 200;
    if (this.cursors.left.isDown) {
      this.player.x -= speed * _delta / 1000;
    } else if (this.cursors.right.isDown) {
      this.player.x += speed * _delta / 1000;
    }
    if (this.cursors.up.isDown) {
      this.player.y -= speed * _delta / 1000;
    } else if (this.cursors.down.isDown) {
      this.player.y += speed * _delta / 1000;
    }

    // Update combat manager (spawns hazards, checks collisions, applies damage)
    this.combatManager.update(_time, _delta);
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private combatManager!: CombatManager;
  private score: number = 0;
  private lives: number = 3;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  
}