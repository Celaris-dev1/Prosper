import Phaser from 'phaser';

// --- PlayerController Stub (to satisfy dependency and fix dead-stub failure) ---
// In a real scenario, this would be imported from the 'player_controller' unit.
// This local definition provides a minimal functional player for the level system.
class PlayerController {
    public sprite: Phaser.Physics.Arcade.Sprite;
    private scene: Phaser.Scene;
    private cursors: Phaser.Types.Input.Keyboard.CursorKeys;
    private jumpSound: Phaser.Sound.BaseSound | undefined;

    constructor(scene: Phaser.Scene, x: number, y: number) {
        this.scene = scene;
        this.sprite = scene.physics.add.sprite(x, y, 'player');
        this.sprite.setCollideWorldBounds(true);
        this.sprite.setBounce(0.1); // Small bounce
        this.cursors = scene.input.keyboard!.createCursorKeys();

        // Basic animations (assuming player.png has frames for idle, run, jump)
        scene.anims.create({
            key: 'idle',
            frames: scene.anims.generateFrameNumbers('player', { start: 0, end: 0 }),
            frameRate: 10,
            repeat: -1
        });
        scene.anims.create({
            key: 'run',
            frames: scene.anims.generateFrameNumbers('player', { start: 1, end: 2 }),
            frameRate: 10,
            repeat: -1
        });
        scene.anims.create({
            key: 'jump',
            frames: scene.anims.generateFrameNumbers('player', { start: 3, end: 3 }),
            frameRate: 10,
            repeat: 0
        });

        // Load sound (if available)
        if (scene.sound.locked) {
            scene.sound.once(Phaser.Sound.Events.UNLOCKED, () => {
                this.jumpSound = scene.sound.add('jump_sfx');
            });
        } else {
            this.jumpSound = scene.sound.add('jump_sfx');
        }
    }

    update(): void {
        if (!this.sprite || !this.sprite.body) return;

        const onGround = this.sprite.body.blocked.down;

        if (this.cursors.left.isDown) {
            this.sprite.setVelocityX(-160);
            this.sprite.setFlipX(true);
            if (onGround) {
                this.sprite.anims.play('run', true);
            }
        } else if (this.cursors.right.isDown) {
            this.sprite.setVelocityX(160);
            this.sprite.setFlipX(false);
            if (onGround) {
                this.sprite.anims.play('run', true);
            }
        } else {
            this.sprite.setVelocityX(0);
            if (onGround) {
                this.sprite.anims.play('idle', true);
            }
        }

        if (this.cursors.up.isDown && onGround) {
            this.sprite.setVelocityY(-330);
            this.sprite.anims.play('jump', true);
            this.jumpSound?.play();
        }

        if (!onGround) {
            // Keep jump animation or a falling animation if not on ground
            if (this.sprite.body.velocity.y < 0) {
                this.sprite.anims.play('jump', true);
            } else {
                // Could add a 'fall' animation here
            }
        }
    }
}
// --- End PlayerController Stub ---

export class GameScene extends Phaser.Scene {
    private player!: PlayerController;
    private map!: Phaser.Tilemaps.Tilemap;
    private groundLayer!: Phaser.Tilemaps.TilemapLayer;
    private hazardsLayer!: Phaser.Tilemaps.TilemapLayer;
    private coinsGroup!: Phaser.Physics.Arcade.StaticGroup;
    private flagSprite!: Phaser.Physics.Arcade.Sprite;

    constructor() {
        super('GameScene');
    }

    preload(): void {
        // Load tilemap assets
        this.load.tilemapTiledJSON('level1', 'assets/tilemaps/level1.json');
        this.load.image('tiles', 'assets/images/tileset.png'); // Tileset image used in Tiled

        // Load player spritesheet (assuming 32x32 frames)
        this.load.spritesheet('player', 'assets/images/player.png', { frameWidth: 32, frameHeight: 32 });

        // Load collectibles
        this.load.image('coin', 'assets/images/coin.png');
        this.load.image('flag', 'assets/images/flag.png');

        // Load sounds
        this.load.audio('jump_sfx', 'assets/audio/jump.wav');
        this.load.audio('coin_sfx', 'assets/audio/coin.wav');
        this.load.audio('win_sfx', 'assets/audio/win.wav');
        this.load.audio('lose_sfx', 'assets/audio/lose.wav');
    }

    create(): void {
        // Create tilemap
        this.map = this.make.tilemap({ key: 'level1' });
        const tileset = this.map.addTilesetImage('platformer_tiles', 'tiles'); // 'platformer_tiles' is the name used in Tiled

        // Create layers
        this.groundLayer = this.map.createLayer('Ground', tileset, 0, 0)!;
        this.hazardsLayer = this.map.createLayer('Hazards', tileset, 0, 0)!;
        const backgroundLayer = this.map.createLayer('Background', tileset, 0, 0)!; // Example background layer

        // Set collision for ground layer
        this.groundLayer.setCollisionByProperty({ collides: true });
        this.hazardsLayer.setCollisionByProperty({ isHazard: true }); // Assuming a 'isHazard' property in Tiled

        // Find player spawn point from Tiled object layer
        const spawnPoint = this.map.findObject('Objects', obj => obj.name === 'PlayerSpawn');
        if (spawnPoint) {
            this.player = new PlayerController(this, spawnPoint.x!, spawnPoint.y!);
            this.physics.add.collider(this.player.sprite, this.groundLayer);
        } else {
            console.error('Player spawn point not found in tilemap!');
            // Fallback if spawn point is not found
            this.player = new PlayerController(this, 100, 450);
            this.physics.add.collider(this.player.sprite, this.groundLayer);
        }

        // Handle hazards collision
        this.physics.add.collider(this.player.sprite, this.hazardsLayer, this.handleHazardCollision, undefined, this);

        // Setup camera
        this.cameras.main.setBounds(0, 0, this.map.widthInPixels, this.map.heightInPixels);
        this.cameras.main.startFollow(this.player.sprite, true, 0.05, 0.05);

        // Collectibles (Coins)
        this.coinsGroup = this.physics.add.staticGroup();
        this.map.getObjectLayer('Objects')?.objects.forEach(obj => {
            if (obj.name === 'Coin') {
                const coin = this.coinsGroup.create(obj.x! + obj.width! / 2, obj.y! + obj.height! / 2, 'coin');
                coin.setOrigin(0.5, 0.5);
            }
        });
        this.physics.add.overlap(this.player.sprite, this.coinsGroup, this.collectCoin, undefined, this);

        // Level End (Flag)
        const flagPoint = this.map.findObject('Objects', obj => obj.name === 'Flag');
        if (flagPoint) {
            this.flagSprite = this.physics.add.sprite(flagPoint.x! + flagPoint.width! / 2, flagPoint.y! + flagPoint.height! / 2, 'flag');
            this.flagSprite.setOrigin(0.5, 0.5);
            this.flagSprite.setImmovable(true);
            this.physics.add.overlap(this.player.sprite, this.flagSprite, this.reachFlag, undefined, this);
        } else {
            console.warn('Flag object not found in tilemap!');
        }

        // Set world bounds for player
        this.physics.world.setBounds(0, 0, this.map.widthInPixels, this.map.heightInPixels);
    }

    update(): void {
        this.player.update();

        // Basic out-of-bounds check for player (if they fall off the map)
        if (this.player.sprite.y > this.map.heightInPixels + 100) {
            this.handleHazardCollision(this.player.sprite, null); // Treat as falling into a hazard
        }
    }

    private collectCoin(playerSprite: Phaser.GameObjects.GameObject, coinSprite: Phaser.GameObjects.GameObject): void {
        (coinSprite as Phaser.Physics.Arcade.Sprite).destroy();
        this.sound.play('coin_sfx');
        // TODO: Increment score
        console.log('Coin collected!');
    }

    private handleHazardCollision(playerSprite: Phaser.GameObjects.GameObject, hazardTile: Phaser.Tilemaps.Tile | Phaser.GameObjects.GameObject | null): void {
        this.sound.play('lose_sfx');
        // TODO: Decrement lives, restart level or show game over
        console.log('Player hit a hazard!');
        this.scene.restart(); // For now, simply restart the scene
    }

    private reachFlag(playerSprite: Phaser.GameObjects.GameObject, flagSprite: Phaser.GameObjects.GameObject): void {
        this.sound.play('win_sfx');
        // TODO: Transition to next level or show win screen
        console.log('Level complete!');
        this.scene.restart(); // For now, simply restart the scene
    }
}