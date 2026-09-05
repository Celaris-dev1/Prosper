import Phaser from 'phaser';

export class HUD extends Phaser.Scene {  preload() {
    this.load.image('hint_wall_tile', 'assets/downloaded/hint_wall_tile/walls_x.png');
    this.load.image('hint_floor_tile', 'assets/downloaded/hint_floor_tile/Tiled%20Floor%20Texture_0.png');
    this.load.image('hint_exit_door', 'assets/downloaded/hint_exit_door/exit_1.png');
  }

  create() {
    this.startTime = this.time.now;
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '16px', color: '#fff' });
    this.timerText = this.add.text(10, 30, 'Time: 0', { fontSize: '16px', color: '#fff' });

    // Listen for events emitted by the main game scene
    this.game.events.on('scoreChanged', (score: number) => {
      this.scoreText.setText(`Score: ${score}`);
    });
    this.game.events.on('timerUpdate', (seconds: number) => {
      this.timerText.setText(`Time: ${seconds}`);
    });
  }

  update(_time: number, _delta: number) {
    const elapsed = Math.floor((this.time.now - this.startTime) / 1000);
    this.timerText.setText(`Time: ${elapsed}`);
  }

  private scoreText!: Phaser.GameObjects.Text;
  private timerText!: Phaser.GameObjects.Text;
  private startTime!: number;

  constructor() {
    super({ key: 'HUD', active: true });
  }

  

  
}