import Phaser from 'phaser';

export default class LevelSystem {
    private scene: Phaser.Scene;
    private player!: Phaser.GameObjects.Rectangle;
    private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
    private currentLevel: number = 0;
    private checkpoints: Phaser.GameObjects.Rectangle[] = [];
    private respawnPoint: { x: number; y: number } = { x: 100, y: 300 };
    private groundLayer!: Phaser.Tilemaps.TilemapLayer;
    private map!: Phaser.Tilemaps.Tilemap;
    private exit!: Phaser.GameObjects.Rectangle;

    constructor(scene: Phaser.Scene) {
        this.scene = scene;
    }

    preload(): void {
        // Generate a simple tile texture
        const graphics = this.scene.make.graphics({ x: 0, y: 0, add: false });
        graphics.fillStyle(0x888888, 1);
        graphics.fillRect(0, 0, 32, 32);
        graphics.generateTexture('tiles', 32, 32);
        graphics.destroy();

        // Generate map data
        const mapData = this.generateMapData();
        this.scene.cache.tilemap.add('level1', new Phaser.Tilemaps.Parsers.Tiled.ParseJSON('level1', mapData));
    }

    create(): void {
        // Create tilemap
        this.map = this.scene.make.tilemap({ key: 'level1' });
        const tileset = this.map.addTilesetImage('tiles', 'tiles', 32, 32);
        if (!tileset) {
            throw new Error('Tileset not found');
        }
        this.groundLayer = this.map.createLayer('ground', tileset, 0, 0) as Phaser.Tilemaps.TilemapLayer;
        this.groundLayer.setCollisionByProperty({ collides: true });

        // Create player
        this.player = this.scene.add.rectangle(100, 300, 32, 32, 0xff0000);
        this.scene.physics.add.existing(this.player);
        const body = this.player.body as Phaser.Physics.Arcade.Body;
        body.setCollideWorldBounds(true);
        body.setGravityY(300);

        // Add collider between player and ground
        this.scene.physics.add.collider(this.player, this.groundLayer);

        // Set camera bounds
        this.scene.cameras.main.setBounds(0, 0, this.map.widthInPixels, this.map.heightInPixels);
        this.scene.cameras.main.startFollow(this.player);

        // Create checkpoints
        this.createCheckpoints();

        // Create exit
        this.exit = this.scene.add.rectangle(this.map.widthInPixels - 50, 300, 32, 32, 0x00ff00);
        this.scene.physics.add.existing(this.exit);
        (this.exit.body as Phaser.Physics.Arcade.Body).setAllowGravity(false);

        // Input
        this.cursors = this.scene.input.keyboard!.createCursorKeys();

        // Overlap for exit
        this.scene.physics.add.overlap(this.player, this.exit, () => this.nextLevel());
    }

    update(time: number, delta: number): void {
        const body = this.player.body as Phaser.Physics.Arcade.Body;
        const speed = 200;
        if (this.cursors.left.isDown) {
            body.setVelocityX(-speed);
        } else if (this.cursors.right.isDown) {
            body.setVelocityX(speed);
        } else {
            body.setVelocityX(0);
        }

        // Jump with up arrow
        if (this.cursors.up.isDown && body.blocked.down) {
            body.setVelocityY(-300);
        }

        // Check checkpoint overlaps
        this.checkpoints.forEach(cp => {
            if (Phaser.Geom.Intersects.RectangleToRectangle(this.player.getBounds(), cp.getBounds())) {
                this.respawnPoint = { x: cp.x, y: cp.y };
                // Visual feedback
                cp.setFillStyle(0x00ff00);
            }
        });
    }

    private createCheckpoints(): void {
        // Place checkpoints at certain positions
        const positions = [
            { x: 200, y: 300 },
            { x: 400, y: 300 },
            { x: 600, y: 300 }
        ];
        positions.forEach(pos => {
            const cp = this.scene.add.rectangle(pos.x, pos.y, 16, 32, 0xffff00);
            this.scene.physics.add.existing(cp);
            (cp.body as Phaser.Physics.Arcade.Body).setAllowGravity(false);
            this.checkpoints.push(cp);
        });
    }

    private nextLevel(): void {
        this.currentLevel++;
        // For now, just restart scene or go to next level
        this.scene.scene.restart();
    }

    private generateMapData(): any {
        // Generate a simple 20x10 tilemap with ground at bottom
        const width = 20;
        const height = 10;
        const groundY = height - 2;
        const mapData = {
            width: width,
            height: height,
            tilewidth: 32,
            tileheight: 32,
            orientation: 'orthogonal',
            renderorder: 'right-down',
            layers: [
                {
                    name: 'ground',
                    type: 'tilelayer',
                    width: width,
                    height: height,
                    data: []
                }
            ],
            tilesets: [
                {
                    firstgid: 1,
                    name: 'tiles',
                    tilewidth: 32,
                    tileheight: 32,
                    tilecount: 1,
                    columns: 1,
                    image: '',
                    imagewidth: 32,
                    imageheight: 32,
                    margin: 0,
                    spacing: 0,
                    tiles: [
                        {
                            id: 0,
                            properties: [
                                { name: 'collides', type: 'bool', value: true }
                            ]
                        }
                    ]
                }
            ]
        };
        // Fill data: 0 for empty, 1 for ground
        for (let y = 0; y < height; y++) {
            for (let x = 0; x < width; x++) {
                if (y >= groundY) {
                    mapData.layers[0].data.push(1);
                } else {
                    mapData.layers[0].data.push(0);
                }
            }
        }
        return mapData;
    }
}