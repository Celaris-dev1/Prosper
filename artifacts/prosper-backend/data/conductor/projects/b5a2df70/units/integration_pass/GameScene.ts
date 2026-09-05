import Phaser from 'phaser';
import { Player } from '../core_gameplay';
import { FallingBlock } from '../core_gameplay';
import { ScoreDisplay } from '../ui_system';
import { GameOverScreen } from '../ui_system';
import { AssetKeys } from '../asset_manifest';
import { DesignConfig } from '../design_subagent';

export class GameScene extends Phaser.Scene {  preload() {
    // Generate textures for player and block
    const playerTexture = this.textures.createCanvas(AssetKeys.PLAYER, 32, 32);
    const playerCtx = playerTexture.getContext();
    playerCtx.fillStyle = DesignConfig.playerColor;
    playerCtx.fillRect(0, 0, 32, 32);
    playerTexture.refresh();

    const blockTexture = this.textures.createCanvas(AssetKeys.BLOCK, 32, 32);
    const blockCtx = blockTexture.getContext();
    blockCtx.fillStyle = DesignConfig.blockColor;
    blockCtx.fillRect(0, 0, 32, 32);
    blockTexture.refresh();
  }

  create() {
    this.physics.world.setBounds(0, 0, this.scale.width, this.scale.height);
    this.player = new Player(this, this.scale.width / 2, this.scale.height - 50);
    this.blocks = this.physics.add.group();
    this.scoreDisplay = new ScoreDisplay(this, 10, 10);
    this.gameOverScreen = new GameOverScreen(this);
    this.gameOverScreen.hide();
    this.cursors = this.input.keyboard.createCursorKeys();

    this.physics.add.overlap(this.player, this.blocks, this.handleCollision, undefined, this);

    this.startGame();
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Move player left/right
    const speed = 300;
    if (this.cursors.left.isDown) {
      this.player.setVelocityX(-speed);
    } else if (this.cursors.right.isDown) {
      this.player.setVelocityX(speed);
    } else {
      this.player.setVelocityX(0);
    }

    // Spawn falling blocks at intervals
    this.spawnTimer += delta;
    if (this.spawnTimer >= this.spawnInterval) {
      this.spawnTimer -= this.spawnInterval;
      this.spawnBlock();
    }

    // Increment score over time
    this.score += delta * 0.01;
    this.scoreDisplay.setScore(Math.floor(this.score));
  }

  private player!: Player;
  private blocks!: Phaser.Physics.Arcade.Group;
  private score = 0;
  private scoreDisplay!: ScoreDisplay;
  private gameOverScreen!: GameOverScreen;
  private gameOver = false;
  private spawnTimer = 0;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private spawnInterval = 1000; // ms

  constructor() {
    super('GameScene');
  }

  

  

  

  private spawnBlock() {
    const x = Phaser.Math.Between(16, this.scale.width - 16);
    const block = new FallingBlock(this, x, -16);
    block.setVelocityY(200);
    this.blocks.add(block);
  }

  private handleCollision(
    player: Phaser.GameObjects.GameObject,
    block: Phaser.GameObjects.GameObject
  ) {
    this.gameOver();
  }

  private startGame() {
    this.score = 0;
    this.gameOver = false;
    this.blocks.clear(true, true);
    this.spawnTimer = 0;
    this.gameOverScreen.hide();
    this.player.setPosition(this.scale.width / 2, this.scale.height - 50);
    this.player.setVelocity(0, 0);
  }

  private gameOver() {
    this.gameOver = true;
    this.player.setVelocity(0, 0);
    this.gameOverScreen.show();
    this.gameOverScreen.onRestart(() => this.startGame());
  }
}