import Phaser from 'phaser';
import { PlayerController } from './PlayerController.js';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Ground
    this.ground = this.add.rectangle(400, 550, 800, 100, 0x00aa00);
    this.physics.add.existing(this.ground, true); // static body

    // Player
    this.player = this.add.rectangle(100, 300, 32, 48, 0x66ccff);
    this.physics.add.existing(this.player);
    this.player.body.setCollideWorldBounds(true);
    this.player.body.setGravityY(800);
    this.player.body.setMaxVelocityY(600);

    // Collider between player and ground
    this.physics.add.collider(this.player, this.ground);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Player controller
    this.playerController = new PlayerController(this, this.player);

    // Camera follow
    this.cameras.main.startFollow(this.player);
    this.cameras.main.setBounds(0, 0, 800, 600);
  }

  update(_time: number, _delta: number) {
    this.playerController.update(this.cursors, delta);
  }

  

  

  

  constructor() {
    super('GameScene');
  }
}