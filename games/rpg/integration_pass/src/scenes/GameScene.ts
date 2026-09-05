import Phaser from 'phaser';
import { PlayerController } from '../player_controller';
import { EnemyAI } from '../enemy_ai';
import { CombatSystem } from '../combat_system';
import { validateBalance } from '../balance_validator';
import { assets } from '../asset_manifest';

export class GameScene extends Phaser.Scene {  preload() {
    // Load assets from manifest
    assets.forEach(asset => {
      if (asset.type === 'image') {
        this.load.image(asset.key, asset.url);
      } else if (asset.type === 'audio') {
        this.load.audio(asset.key, asset.url);
      }
    });
  }

  create() {
    // Validate balance (example)
    validateBalance({ playerDamage: 10, enemyHealth: 20 });

    // Create player
    this.player = new PlayerController(this, 100, 300);
    this.player.create();

    // Create combat system
    this.combat = new CombatSystem(this, this.player);

    // Spawn some enemies
    for (let i = 0; i < 5; i++) {
      const enemy = new EnemyAI(this, 200 + i * 100, 200);
      enemy.create();
      this.enemies.push(enemy);
    }

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Score text
    this.score = 0;
    this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Update player
    this.player.update(_time, _delta, this.cursors);

    // Update enemies
    this.enemies.forEach(enemy => enemy.update(_time, _delta, this.player));

    // Check combat
    this.combat.update(_time, _delta, this.enemies);

    // Check game over condition
    if (this.player.health <= 0) {
      this.gameOver = true;
      this.scene.restart();
    }
  }

  private player!: PlayerController;
  private enemies: EnemyAI[] = [];
  private combat!: CombatSystem;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score = 0;
  private gameOver = false;

  constructor() {
    super('GameScene');
  }

  

  

  
}