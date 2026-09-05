import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_player_sprite', 'asset_manifest/assets/downloaded/hint_player_sprite/Walk_1.gif');
    this.load.image('hint_bullet_sprite', 'asset_manifest/assets/downloaded/hint_bullet_sprite/preview.gif');
    this.load.image('hint_background_starfield', 'asset_manifest/assets/downloaded/hint_background_starfield/bg_1_1.png');
  }

  create() {
        // Create player
        this.player = this.add.rectangle(400, 550, 50, 50, 0x66ccff);
        this.physics.add.existing(this.player);
        (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

        // Input
        this.cursors = this.input.keyboard.createCursorKeys();
        this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

        // Bullets group
        this.bullets = this.physics.add.group();

        // Camera follow
        this.cameras.main.startFollow(this.player, true, 0.1, 0.1);
        this.cameras.main.setBounds(0, 0, 800, 600);
    }

  update(_time: number, _delta: number) {
        // Movement
        const speed = 300;
        let velocityX = 0;
        if (this.cursors.left.isDown) {
            velocityX = -speed;
        } else if (this.cursors.right.isDown) {
            velocityX = speed;
        }
        (this.player.body as Phaser.Physics.Arcade.Body).setVelocityX(velocityX);

        // Update state
        if (velocityX !== 0) {
            this.playerState = 'moving';
        } else {
            this.playerState = 'idle';
        }

        // Firing
        if (this.spaceKey.isDown && _time > this.lastFired + this.fireRate) {
            this.fireBullet();
            this.lastFired = _time;
            this.playerState = 'firing';
        }

        // Animation FSM (simple)
        this.updateAnimation();
    }

    private player!: Phaser.GameObjects.Rectangle;
    private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
    private spaceKey!: Phaser.Input.Keyboard.Key;
    private bullets!: Phaser.GameObjects.Group;
    private lastFired = 0;
    private fireRate = 200; // ms
    private playerState = 'idle'; // 'idle' | 'moving' | 'firing'

    constructor() {
        super('GameScene');
    }

    

    

    

    private fireBullet() {
        const bullet = this.add.rectangle(this.player.x, this.player.y - 30, 5, 15, 0xffff00);
        this.physics.add.existing(bullet);
        (bullet.body as Phaser.Physics.Arcade.Body).setVelocityY(-500);
        this.bullets.add(bullet);
    }

    private updateAnimation() {
        // Could change sprite texture or tint based on state
        // For now, just change color
        switch (this.playerState) {
            case 'idle':
                this.player.setFillStyle(0x66ccff);
                break;
            case 'moving':
                this.player.setFillStyle(0x66ffcc);
                break;
            case 'firing':
                this.player.setFillStyle(0xff66cc);
                break;
        }
    }
}