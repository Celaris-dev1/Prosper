// TypeScript file for Player Controller logic
class PlayerController {
    private game: Phaser.Game;
    private player: Phaser.GameObjects.Sprite; // Placeholder, will be integrated with scene
    private camera: Phaser.Cameras.Scene2D.BaseCamera; // Placeholder

    constructor(game: Phaser.Game) {
        this.game = game;
        this.initPlayer();
        this.handleInput();
        this.configureCamera();
    }

    private initPlayer(): void {
        // TO BE INTEGRATED WITH GameScene
        // this.player = this.game.scene.get('GameScene').add.sprite(100, 100, 'playerSprite');
    }

    private handleInput(): void {
        this.game.input.keyboard.on('keydown_W', () => {
            // Move player up
            console.log('Move Up');
            // this.player.setVelocityY(-200);
        });
        this.game.input.keyboard.on('keydown_S', () => {
            // Move player down
            console.log('Move Down');
            // this.player.setVelocityY(200);
        });
        this.game.input.keyboard.on('keydown_A', () => {
            // Move player left
            console.log('Move Left');
            // this.player.setVelocityX(-200);
        });
        this.game.input.keyboard.on('keydown_D', () => {
            // Move player right
            console.log('Move Right');
            // this.player.setVelocityX(200);
        });
    }

    private configureCamera(): void {
        // TO BE INTEGRATED WITH SCENE CAMERA
        // this.camera = this.game.scene.get('GameScene').cameras.main;
        // this.camera.follow(this.player);
    }
}

export { PlayerController };