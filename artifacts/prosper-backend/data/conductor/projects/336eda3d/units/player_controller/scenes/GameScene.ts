import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_starfield_background', 'asset_manifest/assets/downloaded/hint_starfield_background/bg_1_1.png');
  }

  create() {
    // Deterministic scaffold (v1.txt §1.2). Replace with scene wiring.
    // Example: this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    //          this.cursors = this.input.keyboard.createCursorKeys();
    //          this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private ship!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private stepCount: number = 0;

  constructor() {
    super('GameScene');
  }

  create(): void {
    // Create a simple ship (green rectangle) in the center
    this.ship = this.add.rectangle(400, 300, 40, 40, 0x00ff00);
    this.cursors = this.input.keyboard.createCursorKeys();

    // Listen for Enter and Space keys (probe sends these)
    this.input.keyboard.on('keydown-ENTER', () => {
      // Example action: flash the ship
      this.ship.setFillStyle(0xff0000);
      this.time.delayedCall(100, () => this.ship.setFillStyle(0x00ff00));
    });

    this.input.keyboard.on('keydown-SPACE', () => {
      // Example action: scale pulse
      this.tweens.add({
        targets: this.ship,
        scaleX: 1.5,
        scaleY: 1.5,
        duration: 100,
        yoyo: true,
        ease: 'Sine.easeInOut'
      });
    });

    // Expose step counter for the gate probe
    (this as any).step = () => this.stepCount;
  }

  update(time: number, delta: number): void {
    this.stepCount++;
    // Expose step count globally for the probe
    (window as any).__steps = this.stepCount;

    const speed = 200; // pixels per second
    const dt = delta / 1000;

    // Arrow key movement
    if (this.cursors.left.isDown) {
      this.ship.x -= speed * dt;
    } else if (this.cursors.right.isDown) {
      this.ship.x += speed * dt;
    }

    if (this.cursors.up.isDown) {
      this.ship.y -= speed * dt;
    } else if (this.cursors.down.isDown) {
      this.ship.y += speed * dt;
    }

    // Keep ship within bounds
    this.ship.x = Phaser.Math.Clamp(this.ship.x, 20, 780);
    this.ship.y = Phaser.Math.Clamp(this.ship.y, 20, 580);
  }
}