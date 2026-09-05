import Phaser from 'phaser';

export class GameUI extends Phaser.Scene {  preload() {
    this.load.image('hint_player_paddle', 'asset_manifest/assets/downloaded/hint_player_paddle/glasspaddle2.png');
    this.load.image('hint_brick_set', 'asset_manifest/assets/downloaded/hint_brick_set/Brick_01.png');
    this.load.image('hint_background', 'asset_manifest/assets/downloaded/hint_background/bg5.jpg');
    this.load.image('hint_powerup', 'asset_manifest/assets/downloaded/hint_powerup/Power_template_1.png');
  }

  create() {
    // Initialize score and lives from the registry (set by core gameplay)
    const initialScore = this.registry.get('score') ?? 0;
    const initialLives = this.registry.get('lives') ?? 3;

    this.scoreText = this.add.text(10, 10, `Score: ${initialScore}`, {
      fontFamily: 'Arial',
      fontSize: '20px',
      color: '#ffffff'
    }).setDepth(10);

    this.livesText = this.add.text(10, 40, `Lives: ${initialLives}`, {
      fontFamily: 'Arial',
      fontSize: '20px',
      color: '#ffaaaa'
    }).setDepth(10);

    this.gameOverText = this.add.text(this.cameras.main.centerX, this.cameras.main.centerY,
      'GAME OVER\nPress SPACE to Restart', {
        fontFamily: 'Arial',
        fontSize: '32px',
        color: '#ff4444',
        align: 'center'
      }).setOrigin(0.5).setDepth(20).setVisible(false);

    this.cursors = this.input.keyboard.createCursorKeys();

    // Listen for core gameplay updates via the registry
    this.registry.events.on('changedata', (parent: any, key: string, data: any) => {
      if (key === 'score') {
        this.scoreText.setText(`Score: ${data}`);
      } else if (key === 'lives') {
        this.livesText.setText(`Lives: ${data}`);
      } else if (key === 'gameOver') {
        this.gameOver = !!data;
        this.gameOverText.setVisible(this.gameOver);
      }
    });
  }

  update(_time: number, _delta: number) {
    // Simple UI poll: if game over, allow restart with SPACE
    if (this.gameOver) {
      if (Phaser.Input.Keyboard.JustDown(this.cursors.space!)) {
        // Reset registry flags and restart the main gameplay scene
        this.registry.set('score', 0);
        this.registry.set('lives', 3);
        this.registry.set('gameOver', false);
        this.scene.stop('GameUI');
        this.scene.start('GameUI'); // restart UI; core gameplay will be restarted elsewhere
      }
      return;
    }

    // Example: flash lives text when low
    const lives = this.registry.get('lives') ?? 3;
    if (lives <= 1) {
      const t = Math.sin(_time / 200) * 0.5 + 0.5;
      this.livesText.setAlpha(t);
    } else {
      this.livesText.setAlpha(1);
    }
  }

  private scoreText!: Phaser.GameObjects.Text;
  private livesText!: Phaser.GameObjects.Text;
  private gameOverText!: Phaser.GameObjects.Text;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private gameOver: boolean = false;

  constructor() {
    super('GameUI');
  }

  

  

  
}