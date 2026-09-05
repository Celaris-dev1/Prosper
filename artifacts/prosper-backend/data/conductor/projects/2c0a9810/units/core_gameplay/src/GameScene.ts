import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_wall_tile', 'assets/downloaded/hint_wall_tile/walls_x.png');
    this.load.image('hint_floor_tile', 'assets/downloaded/hint_floor_tile/Tiled%20Floor%20Texture_0.png');
    this.load.image('hint_exit_door', 'assets/downloaded/hint_exit_door/exit_1.png');
  }

  create() {
    const { width, height } = this.scale;

    // Player
    this.player = this.add.rectangle(50, 50, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Key item
    this.keyItem = this.add.rectangle(width - 100, height - 100, 20, 20, 0xffd700);
    this.physics.add.existing(this.keyItem);
    (this.keyItem.body as Phaser.Physics.Arcade.Body).setImmovable(true);

    // Door (exit)
    this.door = this.add.rectangle(width - 50, height / 2, 40, 80, 0x8b4513);
    this.physics.add.existing(this.door);
    (this.door.body as Phaser.Physics.Arcade.Body).setImmovable(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Timer UI
    this.timerText = this.add.text(10, 10, `Time: ${this.timeLeft}`, {
      font: '16px Arial',
      color: '#ffffff'
    });

    // Countdown timer
    this.time.addEvent({
      delay: 1000,
      callback: () => {
        if (this.gameOver) return;
        this.timeLeft--;
        this.timerText.setText(`Time: ${this.timeLeft}`);
        if (this.timeLeft <= 0) {
          this.endGame(false);
        }
      },
      loop: true
    });

    // Overlap checks
    this.physics.add.overlap(this.player, this.keyItem, this.collectKey, undefined, this);
    this.physics.add.overlap(this.player, this.door, this.tryExit, undefined, this);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    const speed = 200;
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(0);

    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    }

    if (this.cursors.up?.isDown) {
      body.setVelocityY(-speed);
    } else if (this.cursors.down?.isDown) {
      body.setVelocityY(speed);
    }
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private keyItem!: Phaser.GameObjects.Rectangle;
  private door!: Phaser.GameObjects.Rectangle;
  private hasKey: boolean = false;
  private timerText!: Phaser.GameObjects.Text;
  private timeLeft: number = 60; // seconds
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  

  private collectKey(_player: Phaser.GameObjects.GameObject, key: Phaser.GameObjects.GameObject) {
    if (this.hasKey) return;
    this.hasKey = true;
    key.destroy();
    // Visual feedback
    this.add.text(this.player.x - 20, this.player.y - 40, 'Key!', {
      font: '14px Arial',
      color: '#ffff00'
    });
  }

  private tryExit(_player: Phaser.GameObjects.GameObject, _door: Phaser.GameObjects.GameObject) {
    if (this.hasKey) {
      this.endGame(true);
    }
  }

  private endGame(victory: boolean) {
    this.gameOver = true;
    const msg = victory ? 'You escaped!' : 'Time up! Game Over';
    this.add.text(this.scale.width / 2, this.scale.height / 2, msg, {
      font: '32px Arial',
      color: '#ff0000'
    }).setOrigin(0.5);
    // Stop player movement
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(0);
  }
}