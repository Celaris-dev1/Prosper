import Phaser from 'phaser';
import { GameEngine, Fruit, Bomb, Basket } from 'core_gameplay';
import { ScoreDisplay, GameOverScreen } from 'ui_system';

export default class GameScene extends Phaser.Scene {
  private engine: GameEngine;
  private basket: Basket;
  private scoreDisplay: ScoreDisplay;
  private gameOverScreen: GameOverScreen;
  private fruitGroup: Phaser.Physics.Arcade.Group;
  private bombGroup: Phaser.Physics.Arcade.Group;

  constructor() {
    super('GameScene');
  }

  create() {
    this.engine = new GameEngine();
    this.basket = new Basket(this, 400, 550);
    this.fruitGroup = this.physics.add.group();
    this.bombGroup = this.physics.add.group();

    this.scoreDisplay = new ScoreDisplay(this, 10, 10);
    this.gameOverScreen = new GameOverScreen(this);

    this.input.keyboard.on('keydown-LEFT', () => this.basket.moveLeft());
    this.input.keyboard.on('keydown-RIGHT', () => this.basket.moveRight());

    this.physics.add.collider(this.basket, this.fruitGroup, this.catchFruit, undefined, this);
    this.physics.add.collider(this.basket, this.bombGroup, this.hitBomb, undefined, this);

    this.time.addEvent({
      delay: 1000,
      callback: this.spawnItem,
      callbackScope: this,
      loop: true
    });
  }

  private spawnItem() {
    const x = Phaser.Math.Between(50, 750);
    const isFruit = Math.random() < 0.8;
    if (isFruit) {
      const fruit = new Fruit(this, x, 0);
      this.fruitGroup.add(fruit);
    } else {
      const bomb = new Bomb(this, x, 0);
      this.bombGroup.add(bomb);
    }
  }

  private catchFruit(_basket: any, fruit: any) {
    fruit.destroy();
    this.engine.addScore(10);
    this.scoreDisplay.updateScore(this.engine.getScore());
  }

  private hitBomb(_basket: any, bomb: any) {
    bomb.destroy();
    this.engine.gameOver();
    this.gameOverScreen.show(this.engine.getScore());
    this.scene.pause();
  }

  update(_time: number, _delta: number) {
    // Engine updates handled internally; no per-frame logic needed.
  }
}